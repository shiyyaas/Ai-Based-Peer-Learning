"""Application shell: settings, middleware, routers, health and lifespan."""

from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import errors
from app.config import Settings, get_settings
from app.db import Database
from app.realtime import RealtimeHub
from app.routers import (
    admin,
    auth,
    catalogue,
    connections,
    me,
    messages,
    peers,
    reports,
    snapshot,
)

log = logging.getLogger("campusbridge")
logging.basicConfig(
    level=logging.INFO,
    format='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","msg":"%(message)s"}',
)


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    cfg.validate_runtime()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = Database(cfg.database_url, max_size=cfg.database_pool_size)
        db.open()
        app.state.db = db
        app.state.settings = cfg
        app.state.realtime = RealtimeHub(cfg.database_url)
        await app.state.realtime.start()
        with db.service() as cur:
            cur.execute("select public.expire_stale_requests()")
            cur.fetchall()
        log.info("started %s (env=%s auth=%s)", cfg.app_name, cfg.env, cfg.auth_provider)
        try:
            yield
        finally:
            await app.state.realtime.stop()
            db.close()

    app = FastAPI(
        title=cfg.app_name,
        version="1.0.0",
        description=(
            "CampusBridge connects students for reciprocal peer learning and recommends "
            "higher-education programmes. Eligibility is evaluated only against published "
            "requirements and is never an admission guarantee."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/openapi.json",
    )
    app.state.settings = cfg
    errors.install(app)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-Id"],
        max_age=600,
    )

    @app.middleware("http")
    async def observability(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-Id"] = request_id
        log.info(
            "%s %s -> %s %.1fms rid=%s",
            request.method, request.url.path, response.status_code, duration_ms, request_id,
        )
        return response

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):  # pragma: no cover - safety net
        log.exception("unhandled error rid=%s", getattr(request.state, "request_id", ""))
        return JSONResponse(
            status_code=500,
            content=errors.error_body(
                "internal_error", "Something went wrong on our side.",
                None, getattr(request.state, "request_id", ""),
            ),
        )

    prefix = cfg.api_prefix
    for module in (auth, me, peers, connections, messages, catalogue, reports, admin, snapshot):
        app.include_router(module.router, prefix=prefix)

    from app.routers.messages import websocket_endpoint

    app.websocket(prefix + "/realtime")(websocket_endpoint)

    @app.get("/healthz", tags=["health"])
    def healthz() -> dict:
        return {"status": "ok"}

    @app.get("/readyz", tags=["health"])
    def readyz(request: Request) -> JSONResponse:
        try:
            request.app.state.db.ping()
            return JSONResponse({"status": "ready", "database": "up"})
        except Exception:
            return JSONResponse({"status": "unavailable", "database": "down"}, status_code=503)

    @app.get(prefix + "/health", tags=["health"])
    def api_health() -> dict:
        return {
            "status": "ok",
            "environment": cfg.env,
            "authProvider": cfg.auth_provider,
            "version": app.version,
        }

    return app


app = create_app()
