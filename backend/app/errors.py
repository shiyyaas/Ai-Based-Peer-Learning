"""Consistent error responses for the whole API."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    """An expected failure with a stable machine-readable code."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


def error_body(code: str, message: str, details: Any = None, request_id: str = "") -> dict:
    body: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details is not None:
        body["error"]["details"] = details
    if request_id:
        body["error"]["requestId"] = request_id
    return body


def not_found(what: str = "Resource") -> AppError:
    return AppError("not_found", f"{what} not found.", status.HTTP_404_NOT_FOUND)


def forbidden(message: str = "You do not have access to this resource.") -> AppError:
    return AppError("forbidden", message, status.HTTP_403_FORBIDDEN)


def conflict(message: str, details: Any = None) -> AppError:
    return AppError("conflict", message, status.HTTP_409_CONFLICT, details)


def invalid(message: str, details: Any = None) -> AppError:
    return AppError("invalid_request", message, status.HTTP_422_UNPROCESSABLE_ENTITY, details)


def install(app: FastAPI) -> None:
    from psycopg import errors as db_errors

    @app.exception_handler(db_errors.IntegrityError)
    async def handle_integrity(request: Request, exc: Exception) -> JSONResponse:
        sqlstate = getattr(exc, "sqlstate", "") or ""
        if sqlstate == "23505":
            error = conflict("A record with these details already exists.")
        else:
            error = invalid("Some values are not accepted by the database constraints.")
        return JSONResponse(
            status_code=error.status_code,
            content=error_body(
                error.code, error.message, None, getattr(request.state, "request_id", "")
            ),
        )

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(exc.code, exc.message, exc.details, getattr(request.state, "request_id", "")),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=error_body(
                "validation_error",
                "The request contains invalid fields.",
                details,
                getattr(request.state, "request_id", ""),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(
                "http_error", message, None, getattr(request.state, "request_id", "")
            ),
            headers=getattr(exc, "headers", None),
        )
