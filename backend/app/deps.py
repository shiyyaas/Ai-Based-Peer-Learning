"""Request-scoped dependencies: authentication, database sessions, rate limits."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Iterator
from threading import Lock

from fastapi import Depends, Request
from psycopg import Cursor

from app import notifications
from app.config import Settings, get_settings
from app.db import Database, Principal
from app.errors import AppError, forbidden
from app.repositories import profiles as profile_repo
from app.security import decode_token


def database(request: Request) -> Database:
    return request.app.state.db


def settings_dep() -> Settings:
    return get_settings()


def bearer_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise AppError("unauthenticated", "Sign in to continue.", 401)
    return token.strip()


def current_principal(
    request: Request,
    token: str = Depends(bearer_token),
) -> Principal:
    settings = get_settings()
    payload = decode_token(settings, token)
    user_id = payload["sub"]
    with database(request).service() as cur:
        row = profile_repo.get_identity(cur, user_id)
    if not row:
        raise AppError("unauthenticated", "This account no longer exists.", 401)
    if row["deleted_at"] is not None or row["status"] in ("deactivated", "suspended"):
        raise AppError("account_inactive", "This account is not active.", 403)
    principal = Principal(id=str(row["id"]), email=row["email"], role=row["role"])
    request.state.principal = principal
    return principal


def optional_principal(request: Request) -> Principal | None:
    """Anonymous access helper for public catalogue routes."""
    header = request.headers.get("authorization", "")
    if not header:
        return None
    try:
        return current_principal(request, bearer_token(request))
    except AppError:
        return None


def user_db(
    request: Request,
    principal: Principal = Depends(current_principal),
) -> Iterator[Cursor]:
    with database(request).session(principal) as cur:
        yield cur


def public_db(request: Request) -> Iterator[Cursor]:
    with database(request).session(None) as cur:
        yield cur


def service_db(request: Request) -> Iterator[Cursor]:
    with database(request).service() as cur:
        yield cur
    if notifications.take_queued():
        # The transaction above has committed, so any link handed out by this
        # request now points at a row that exists.
        notifications.flush(database(request), get_settings())


def admin_principal(principal: Principal = Depends(current_principal)) -> Principal:
    if principal.role != "admin":
        raise forbidden("Administrator access is required.")
    return principal


class RateLimiter:
    """In-process sliding-window limiter for sensitive endpoints.

    A single-process deployment is assumed, which matches the project's
    scope. Behind several API replicas this would move to Redis; the interface
    is intentionally small so the swap is mechanical.
    """

    # Idle keys are dropped once they would no longer block a request, so a
    # flood of distinct client addresses cannot grow this map without bound.
    SWEEP_EVERY = 1024

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()
        self._checks = 0

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        with self._lock:
            # Timestamps must be appended in the order they are taken, so the
            # clock is read inside the lock.
            now = time.monotonic()
            self._checks += 1
            if self._checks % self.SWEEP_EVERY == 0:
                self._sweep(now, window_seconds)
            bucket = self._hits[key]
            while bucket and bucket[0] < now - window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = int(window_seconds - (now - bucket[0])) + 1
                raise AppError(
                    "rate_limited",
                    "Too many attempts. Try again shortly.",
                    429,
                    {"retryAfterSeconds": retry},
                )
            bucket.append(now)

    def _sweep(self, now: float, window_seconds: int) -> None:
        stale = [
            key
            for key, bucket in self._hits.items()
            if not bucket or max(bucket) < now - window_seconds
        ]
        for key in stale:
            del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def client_key(request: Request, scope: str) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    return f"{scope}:{ip}"
