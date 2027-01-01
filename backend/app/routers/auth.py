"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from psycopg import Cursor

from app.config import Settings
from app.db import Principal
from app.deps import (
    admin_principal,
    client_key,
    current_principal,
    limiter,
    service_db,
    settings_dep,
    user_db,
)
from app.repositories import profiles as profile_repo
from app.schemas.auth import (
    ChangePasswordIn,
    RegisterOut,
    DeleteAccountIn,
    EmailIn,
    LoginIn,
    RefreshIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    VerifyEmailIn,
)
from app.schemas.common import MessageOut
from app.services import auth_service
from app.services.profile_service import academic_dto, account_dto


def _token_response(cur: Cursor, service: Cursor, tokens: dict, profile_id: str) -> dict:
    row = profile_repo.get_profile(service, profile_id) if profile_id else None
    tokens["user"] = account_dto(row) if row else None
    tokens["academic"] = (
        academic_dto(profile_repo.get_academic(service, profile_id)) if profile_id else None
    )
    return tokens

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=RegisterOut)
def register(
    payload: RegisterIn,
    request: Request,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    limiter.check(client_key(request, "register"), settings.register_rate_limit,
                  settings.rate_limit_window_seconds)
    result = auth_service.register(cur, settings, payload)
    tokens = result.pop("tokens", None)
    if tokens:
        tokens.pop("profile_id", None)
        tokens["user"] = result["user"]
        tokens["academic"] = academic_dto(
            profile_repo.get_academic(cur, result["user"]["id"])
        )
        result["tokens"] = tokens
    return result


@router.post("/login", response_model=TokenOut)
def login(
    payload: LoginIn,
    request: Request,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    limiter.check(client_key(request, "login"), settings.login_rate_limit,
                  settings.rate_limit_window_seconds)
    tokens = auth_service.login(
        cur, settings, payload.email.lower(), payload.password,
        request.headers.get("user-agent", ""),
    )
    return _token_response(cur, cur, tokens, tokens.pop("profile_id", ""))


@router.post("/refresh", response_model=TokenOut)
def refresh(
    payload: RefreshIn,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    tokens = auth_service.refresh(cur, settings, payload.refresh_token)
    return _token_response(cur, cur, tokens, tokens.pop("profile_id", ""))


@router.post("/logout", response_model=MessageOut)
def logout(payload: RefreshIn, cur: Cursor = Depends(service_db)) -> dict:
    auth_service.logout(cur, payload.refresh_token)
    return {"message": "Signed out."}


@router.get("/session")
def session(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return auth_service.session_payload(cur, principal.id)


@router.post("/verify-email", response_model=MessageOut)
def verify_email(
    payload: VerifyEmailIn,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    auth_service.verify_email(cur, settings, payload.token)
    return {"message": "Email verified. You can sign in now."}


@router.post("/resend-verification", response_model=MessageOut,
             status_code=status.HTTP_202_ACCEPTED)
def resend_verification(
    payload: EmailIn,
    request: Request,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    # Pre-authentication by design: an unverified student has no session yet.
    limiter.check(client_key(request, "resend"), settings.register_rate_limit,
                  settings.rate_limit_window_seconds)
    auth_service.resend_verification(cur, settings, payload.email.lower())
    return {"message": "If that address needs verification, a link has been sent."}


@router.post("/forgot-password", response_model=MessageOut, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: EmailIn,
    request: Request,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    limiter.check(client_key(request, "forgot"), settings.register_rate_limit,
                  settings.rate_limit_window_seconds)
    auth_service.forgot_password(cur, settings, payload.email.lower())
    return {"message": "If an account exists for that address, a reset link has been sent."}


@router.post("/reset-password", response_model=MessageOut)
def reset_password(
    payload: ResetPasswordIn,
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    auth_service.reset_password(cur, settings, payload.token, payload.password)
    return {"message": "Password updated. Sign in with the new password."}


@router.post("/change-password", response_model=MessageOut)
def change_password(
    payload: ChangePasswordIn,
    principal: Principal = Depends(current_principal),
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    auth_service.change_password(
        cur, settings, principal.id, payload.current_password, payload.new_password
    )
    return {"message": "Password updated. Sign in again on other devices."}


@router.post("/account/delete", response_model=MessageOut)
def delete_account(
    payload: DeleteAccountIn,
    principal: Principal = Depends(current_principal),
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    auth_service.delete_account(cur, settings, principal.id, payload.password)
    return {"message": "Account deleted."}

