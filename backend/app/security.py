"""Password hashing, JWT handling and Supabase token verification."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from jwt import PyJWKClient

from app.config import Settings
from app.errors import AppError

PASSWORD_MIN = 8
# bcrypt hashes at most 72 bytes of input and raises on anything longer, so the
# ceiling is measured in bytes rather than characters.
PASSWORD_MAX_BYTES = 72


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("ascii")


def verify_password(password: str, hashed: str | None) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("ascii"))
    except ValueError:
        return False


def password_problem(password: str) -> str | None:
    """Return a human-readable reason when the password is too weak."""
    if len(password) < PASSWORD_MIN:
        return f"Use at least {PASSWORD_MIN} characters."
    if len(password.encode("utf-8")) > PASSWORD_MAX_BYTES:
        return f"Use at most {PASSWORD_MAX_BYTES} bytes of text."
    if not any(c.isupper() for c in password):
        return "Include at least one uppercase letter."
    if not any(c.isdigit() for c in password):
        return "Include at least one number."
    return None


def create_access_token(settings: Settings, *, user_id: str, email: str, role: str) -> tuple[str, int]:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "app_role": role,
        "aud": "authenticated",
        "iss": settings.jwt_issuer,
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, settings.access_token_minutes * 60


def decode_token(settings: Settings, token: str) -> dict:
    try:
        if settings.auth_provider == "supabase" and settings.supabase_url:
            payload = _decode_supabase(settings, token)
        else:
            payload = jwt.decode(
                token,
                settings.jwt_secret,
                algorithms=[settings.jwt_algorithm],
                audience="authenticated",
                issuer=settings.jwt_issuer,
            )
    except jwt.ExpiredSignatureError as exc:
        raise AppError("token_expired", "Your session has expired. Sign in again.", 401) from exc
    except jwt.PyJWTError as exc:
        raise AppError("invalid_token", "The session token is not valid.", 401) from exc
    if not payload.get("sub"):
        raise AppError("invalid_token", "The session token has no subject.", 401)
    return payload


@lru_cache(maxsize=4)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url)


def _decode_supabase(settings: Settings, token: str) -> dict:
    if settings.supabase_jwt_secret:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
    if not settings.supabase_jwks_url:
        raise AppError("server_misconfigured", "Supabase JWKS URL is not configured.", 500)
    key = _jwks_client(settings.supabase_jwks_url).get_signing_key_from_jwt(token)
    return jwt.decode(token, key.key, algorithms=["RS256", "ES256"], audience="authenticated")


def new_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equal(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
