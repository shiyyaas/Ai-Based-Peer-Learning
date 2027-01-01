"""Authentication: local identity provider and Supabase delegation.

Two modes share one contract:

* ``AUTH_PROVIDER=local`` keeps credentials in the local ``auth.users`` table
  (the same table Supabase Auth owns) and issues HS256 tokens. This is what the
  test-suite and offline development run against.
* ``AUTH_PROVIDER=supabase`` forwards registration, password resets and deletion
  to the Supabase Auth admin API and verifies the JWTs Supabase issues. The
  application still owns the profile row, created by the `handle_new_user`
  trigger.

Either way the API is the only door the browser uses, so the token format and
the error responses stay identical.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx
from psycopg import Cursor
from psycopg.types.json import Jsonb

from app.config import Settings
from app.errors import AppError, conflict, invalid
from app.repositories import profiles as profile_repo
from app.schemas.auth import RegisterIn
from app.security import (
    create_access_token,
    hash_password,
    new_token,
    token_digest,
    verify_password,
)
from app.services.profile_service import academic_dto, account_dto


class SupabaseAuth:
    """Minimal Supabase Auth admin client (called with the service key)."""

    def __init__(self, settings: Settings) -> None:
        if not settings.supabase_url or not settings.supabase_service_key:
            raise AppError("server_misconfigured", "Supabase Auth is not configured.", 500)
        self.base = settings.supabase_url.rstrip("/")
        self.headers = {
            "apikey": settings.supabase_service_key,
            "Authorization": f"Bearer {settings.supabase_service_key}",
        }

    def create_user(self, email: str, password: str, name: str) -> str:
        response = httpx.post(
            f"{self.base}/auth/v1/admin/users",
            headers=self.headers,
            json={
                "email": email,
                "password": password,
                "email_confirm": False,
                "user_metadata": {"display_name": name},
            },
            timeout=15,
        )
        if response.status_code >= 400:
            body = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
            message = body.get("msg") or body.get("message") or "Registration failed."
            raise AppError("registration_failed", message, 400)
        return response.json()["id"]

    def delete_user(self, user_id: str) -> None:
        httpx.delete(
            f"{self.base}/auth/v1/admin/users/{user_id}", headers=self.headers, timeout=15
        )

    def set_password(self, user_id: str, password: str) -> None:
        response = httpx.put(
            f"{self.base}/auth/v1/admin/users/{user_id}",
            headers=self.headers,
            json={"password": password, "email_confirm": True},
            timeout=15,
        )
        if response.status_code >= 400:
            raise AppError("password_update_failed", "Could not update the password.", 400)


def _local_user(cur: Cursor, email: str) -> dict | None:
    cur.execute("select * from auth.users where lower(email) = lower(%s)", (email,))
    return cur.fetchone()


def _store_token(cur: Cursor, profile_id: str, kind: str, ttl_minutes: int) -> str:
    token = new_token()
    cur.execute(
        "insert into public.auth_tokens (profile_id, kind, token_hash, expires_at) "
        "values (%s, %s::public.token_kind, %s, now() + make_interval(mins => %s))",
        (profile_id, kind, token_digest(token), ttl_minutes),
    )
    return token


def _send(cur: Cursor, settings: Settings, recipient: str, subject: str, body: str) -> None:
    cur.execute(
        "insert into public.email_outbox (recipient, subject, body) values (%s, %s, %s)",
        (recipient, subject, body),
    )


def _issue(cur: Cursor, settings: Settings, profile_id: str, email: str, role: str,
           user_agent: str = "") -> dict:
    access, expires_in = create_access_token(
        settings, user_id=profile_id, email=email, role=role
    )
    refresh = new_token(48)
    cur.execute(
        "insert into public.refresh_tokens (profile_id, token_hash, user_agent, expires_at) "
        "values (%s, %s, %s, now() + make_interval(days => %s))",
        (profile_id, token_digest(refresh), user_agent[:200], settings.refresh_token_days),
    )
    return {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": expires_in,
        "profile_id": profile_id,
    }


def register(cur: Cursor, settings: Settings, payload: RegisterIn) -> dict:
    email = payload.email.lower()
    cur.execute("select 1 from public.profiles where lower(email) = %s", (email,))
    if cur.fetchone():
        raise conflict("An account with this email already exists.")

    if settings.auth_provider == "supabase":
        profile_id = SupabaseAuth(settings).create_user(email, payload.password, payload.name)
    else:
        cur.execute(
            "insert into auth.users (email, encrypted_password, raw_user_meta_data) "
            "values (%s, %s, %s) returning id",
            (email, hash_password(payload.password), Jsonb({"display_name": payload.name})),
        )
        profile_id = str(cur.fetchone()["id"])

    row = profile_repo.get_profile(cur, profile_id)
    if not row:
        raise AppError("registration_failed", "The profile could not be created.", 500)

    verify_token = None
    if settings.require_email_verification:
        verify_token = _store_token(cur, profile_id, "verify_email", 24 * 60)
        _send(
            cur, settings, email, "Verify your CampusBridge email",
            f"Open {settings.frontend_url}/verify?token={verify_token} to confirm your email.",
        )
    elif settings.auth_provider == "local":
        cur.execute("update auth.users set email_confirmed_at = now() where id = %s", (profile_id,))

    result = {
        "user": account_dto(row),
        "requires_verification": settings.require_email_verification,
        "message": (
            "Check your email to verify the account."
            if settings.require_email_verification
            else "Account created."
        ),
        "dev_verification_token": verify_token if settings.is_dev else None,
    }
    if not settings.require_email_verification:
        result["tokens"] = _issue(cur, settings, profile_id, email, row["role"])
    return result


def login(cur: Cursor, settings: Settings, email: str, password: str, user_agent: str = "") -> dict:
    if settings.auth_provider == "supabase":
        return _supabase_login(settings, email, password, user_agent)

    user = _local_user(cur, email)
    if not user or not verify_password(password, user.get("encrypted_password")):
        raise AppError("invalid_credentials", "Email or password is incorrect.", 401)
    if settings.require_email_verification and not user.get("email_confirmed_at"):
        raise AppError("email_unverified", "Verify your email address before signing in.", 403)

    cur.execute("update auth.users set last_sign_in_at = now() where id = %s", (user["id"],))
    row = profile_repo.get_profile(cur, str(user["id"]))
    if not row:
        raise AppError("account_missing", "This account has no profile.", 403)
    if row["status"] in ("restricted", "suspended"):
        raise AppError("account_restricted", "This account is restricted. Contact support.", 403)
    return _issue(cur, settings, str(user["id"]), row["email"], row["role"], user_agent)


def _supabase_login(settings: Settings, email: str, password: str, user_agent: str) -> dict:
    response = httpx.post(
        f"{settings.supabase_url.rstrip('/')}/auth/v1/token",
        params={"grant_type": "password"},
        headers={"apikey": settings.supabase_anon_key},
        json={"email": email, "password": password},
        timeout=15,
    )
    if response.status_code >= 400:
        raise AppError("invalid_credentials", "Email or password is incorrect.", 401)
    body = response.json()
    return {
        "access_token": body["access_token"],
        "refresh_token": body["refresh_token"],
        "expires_in": body.get("expires_in", 3600),
    }


def refresh(cur: Cursor, settings: Settings, token: str) -> dict:
    cur.execute(
        """
        select rt.id, rt.profile_id, rt.expires_at, rt.revoked_at, p.email, p.role, p.status
        from public.refresh_tokens rt join public.profiles p on p.id = rt.profile_id
        where rt.token_hash = %s
        """,
        (token_digest(token),),
    )
    row = cur.fetchone()
    if not row or row["revoked_at"] is not None:
        raise AppError("invalid_token", "This session is no longer valid.", 401)
    if row["expires_at"] < datetime.now(timezone.utc):
        raise AppError("token_expired", "This session has expired. Sign in again.", 401)
    if row["status"] in ("restricted", "suspended", "deactivated"):
        raise AppError("account_inactive", "This account is not active.", 403)
    cur.execute("update public.refresh_tokens set revoked_at = now() where id = %s", (row["id"],))
    return _issue(cur, settings, str(row["profile_id"]), row["email"], row["role"])


def logout(cur: Cursor, token: str) -> None:
    cur.execute(
        "update public.refresh_tokens set revoked_at = now() "
        "where token_hash = %s and revoked_at is null",
        (token_digest(token),),
    )


def forgot_password(cur: Cursor, settings: Settings, email: str) -> None:
    row = profile_repo.get_profile_by_email(cur, email)
    if not row:
        return  # never reveal whether an address exists
    token = _store_token(cur, str(row["id"]), "reset_password", 60)
    _send(
        cur, settings, email, "Reset your CampusBridge password",
        f"Open {settings.frontend_url}/recover?token={token} to choose a new password. "
        "The link expires in 60 minutes.",
    )


def reset_password(cur: Cursor, settings: Settings, token: str, password: str) -> None:
    cur.execute(
        "select * from public.auth_tokens where token_hash = %s and kind = 'reset_password' "
        "and used_at is null and expires_at > now()",
        (token_digest(token),),
    )
    record = cur.fetchone()
    if not record:
        raise AppError("invalid_token", "This reset link is invalid or has expired.", 400)
    profile_id = str(record["profile_id"])
    if settings.auth_provider == "supabase":
        SupabaseAuth(settings).set_password(profile_id, password)
    else:
        cur.execute("update auth.users set encrypted_password = %s, email_confirmed_at = coalesce(email_confirmed_at, now()) "
                    "where id = %s", (hash_password(password), profile_id))
    cur.execute("update public.auth_tokens set used_at = now() where id = %s", (record["id"],))
    cur.execute("update public.refresh_tokens set revoked_at = now() "
                "where profile_id = %s and revoked_at is null", (profile_id,))


def verify_email(cur: Cursor, settings: Settings, token: str) -> str:
    cur.execute(
        "select * from public.auth_tokens where token_hash = %s and kind = 'verify_email' "
        "and used_at is null and expires_at > now()",
        (token_digest(token),),
    )
    record = cur.fetchone()
    if not record:
        raise AppError("invalid_token", "This verification link is invalid or has expired.", 400)
    profile_id = str(record["profile_id"])
    cur.execute("update auth.users set email_confirmed_at = now() where id = %s", (profile_id,))
    cur.execute("update public.auth_tokens set used_at = now() where id = %s", (record["id"],))
    return profile_id


def resend_verification(cur: Cursor, settings: Settings, profile_id: str, email: str) -> None:
    cur.execute(
        "select email_confirmed_at from auth.users where id = %s", (profile_id,)
    )
    row = cur.fetchone()
    if row and row["email_confirmed_at"]:
        return
    token = _store_token(cur, profile_id, "verify_email", 24 * 60)
    _send(cur, settings, email, "Verify your CampusBridge email",
          f"Open {settings.frontend_url}/verify?token={token} to confirm your email.")


def change_password(cur: Cursor, settings: Settings, profile_id: str, current: str,
                    new: str) -> None:
    user = _local_user_by_id(cur, profile_id)
    if not user:
        raise AppError("account_missing", "This account no longer exists.", 404)
    if settings.auth_provider == "local" and not verify_password(current, user.get("encrypted_password")):
        raise AppError("invalid_credentials", "Current password is incorrect.", 400)
    if verify_password(new, user.get("encrypted_password")):
        raise invalid("Choose a password you have not used before.")
    if settings.auth_provider == "supabase":
        SupabaseAuth(settings).set_password(profile_id, new)
    else:
        cur.execute("update auth.users set encrypted_password = %s where id = %s",
                    (hash_password(new), profile_id))
    cur.execute("update public.refresh_tokens set revoked_at = now() "
                "where profile_id = %s and revoked_at is null", (profile_id,))


def _local_user_by_id(cur: Cursor, profile_id: str) -> dict | None:
    cur.execute("select * from auth.users where id = %s", (profile_id,))
    return cur.fetchone()


def delete_account(cur: Cursor, settings: Settings, profile_id: str, password: str) -> None:
    user = _local_user_by_id(cur, profile_id)
    if settings.auth_provider == "local":
        if not user or not verify_password(password, user.get("encrypted_password")):
            raise AppError("invalid_credentials", "Password is incorrect.", 400)
        # Tombstone the credential row: the profile row stays for moderation
        # history, but it is anonymised and can no longer sign in.
        cur.execute(
            "update auth.users set email = %s, encrypted_password = null, "
            "raw_user_meta_data = '{}'::jsonb where id = %s",
            (f"deleted+{profile_id}@deleted.invalid", profile_id),
        )
    else:
        SupabaseAuth(settings).delete_user(profile_id)
    cur.execute(
        """
        update public.profiles
           set email = concat('deleted+', id, '@deleted.invalid'),
               display_name = 'Deleted student',
               bio = '', school = '', course = '', year_of_study = '', avatar = null,
               status = 'deactivated', deleted_at = now(), onboarding_complete = false,
               visibility = 'hidden'
         where id = %s
        """,
        (profile_id,),
    )
    cur.execute("delete from public.student_academic where profile_id = %s", (profile_id,))
    cur.execute("update public.refresh_tokens set revoked_at = now() "
                "where profile_id = %s and revoked_at is null", (profile_id,))
    cur.execute(
        "delete from public.connection_requests where status = 'pending' "
        "and (sender_id = %s or recipient_id = %s)",
        (profile_id, profile_id),
    )


def session_payload(cur: Cursor, profile_id: str) -> dict:
    row = profile_repo.get_profile(cur, profile_id)
    if not row:
        raise AppError("profile_missing", "Your profile could not be loaded.", 404)
    return {"account": account_dto(row), "academic": academic_dto(profile_repo.get_academic(cur, profile_id))}


def purge_stale_tokens(cur: Cursor) -> int:
    cur.execute("delete from public.auth_tokens where expires_at < now() - interval '7 days'")
    cur.execute(
        "delete from public.refresh_tokens where expires_at < now() - interval '7 days' "
        "or (revoked_at is not null and revoked_at < now() - interval '30 days')"
    )
    cur.execute("select count(*) as n from public.refresh_tokens where revoked_at is null")
    return cur.fetchone()["n"]
