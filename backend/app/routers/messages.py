"""Conversations, messages and the websocket gateway."""

from __future__ import annotations

import asyncio
import contextlib
import json
import uuid

from fastapi import APIRouter, Depends, Query, Request, WebSocket, WebSocketDisconnect, status
from psycopg import Cursor

from app.config import Settings
from app.db import Principal
from app.deps import (
    client_key,
    current_principal,
    limiter,
    service_db,
    settings_dep,
    user_db,
)
from app.errors import AppError
from app.repositories import messaging as repo
from app.schemas.common import ApiModel, MessageOut
from app.security import decode_token
from app.services import messaging_service
from app import tickets

router = APIRouter(tags=["messages"])

# The page size the thread view opens with, shared with the workspace snapshot
# so both show the same slice of a conversation.
MESSAGE_PAGE_SIZE = 50


class MessageIn(ApiModel):
    body: str
    client_id: str | None = None


@router.get("/conversations")
def list_conversations(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return {
        "items": messaging_service.list_conversations(cur, principal),
        "unread": repo.unread_total(cur, principal.id),
    }


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return messaging_service.get_conversation(cur, principal, conversation_id)


@router.get("/conversations/{conversation_id}/messages")
def list_messages(
    conversation_id: str,
    limit: int = Query(default=MESSAGE_PAGE_SIZE, ge=1, le=200),
    before: str | None = Query(default=None),
    beforeId: str | None = Query(default=None),  # noqa: N803 - matches the client contract
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return messaging_service.list_messages(
        cur, principal, conversation_id, limit=limit, before=before, before_id=beforeId
    )


@router.post("/conversations/{conversation_id}/messages", status_code=status.HTTP_201_CREATED)
def send_message(
    conversation_id: str,
    payload: MessageIn,
    principal: Principal = Depends(current_principal),
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(user_db),
) -> dict:
    limiter.check(f"message:{principal.id}", settings.message_rate_limit,
                  settings.rate_limit_window_seconds)
    if payload.client_id:
        try:
            uuid.UUID(payload.client_id)
        except ValueError as exc:
            raise AppError("invalid_request", "clientId must be a UUID.", 422) from exc
    return messaging_service.send_message(
        cur, principal, conversation_id, payload.body, payload.client_id
    )


@router.post("/conversations/{conversation_id}/read", response_model=None)
def mark_read(
    conversation_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return messaging_service.mark_read(cur, principal, conversation_id)


@router.post("/realtime/ticket")
def socket_ticket(
    request: Request,
    principal: Principal = Depends(current_principal),
    settings: Settings = Depends(settings_dep),
) -> dict:
    """Exchange an access token for a single-use websocket ticket."""
    limiter.check(client_key(request, "ticket"), settings.ticket_rate_limit,
                  settings.rate_limit_window_seconds)
    return {"ticket": tickets.issue(principal.id), "expiresIn": tickets.TICKET_TTL_SECONDS}


async def websocket_endpoint(websocket: WebSocket) -> None:
    """Authenticated realtime stream.

    The browser cannot set an Authorization header on a websocket, so it first
    posts its access token to /realtime/ticket and connects with the
    returned one-time ticket. A raw ``token`` parameter is still accepted in
    development only, for tools that cannot make the extra call.
    """
    settings = websocket.app.state.settings
    ticket = websocket.query_params.get("ticket", "")
    profile_id = tickets.redeem(ticket) if ticket else None
    if profile_id is None and settings.is_dev and websocket.query_params.get("token"):
        try:
            profile_id = str(decode_token(settings, websocket.query_params["token"])["sub"])
        except AppError:
            profile_id = None
    if profile_id is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # The REST dependency checks this on every request; the socket must not
    # outlive a suspension or deletion just because its token is still valid.
    with websocket.app.state.db.service() as cur:
        cur.execute("select status, deleted_at from public.profiles where id = %s", (profile_id,))
        row = cur.fetchone()
    if not row or row["deleted_at"] is not None or row["status"] != "active":
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    hub = websocket.app.state.realtime
    await websocket.accept()
    queue = hub.subscribe(profile_id)
    try:
        await websocket.send_json({"type": "ready"})
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=25)
                await websocket.send_json(event)
            except TimeoutError:
                await websocket.send_json({"type": "ping"})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        hub.unsubscribe(profile_id, queue)
        with contextlib.suppress(Exception):
            await websocket.close()


@router.get("/dev/outbox")
def dev_outbox(
    settings: Settings = Depends(settings_dep),
    cur: Cursor = Depends(service_db),
) -> dict:
    """Last development emails. Disabled outside development.

    Email is never exposed to the `authenticated` role through RLS, so this
    endpoint reads with the service role and only exists when ``dev_mode`` is on.
    """
    if not settings.is_dev:
        raise AppError("not_found", "Not found.", 404)
    cur.execute(
        "select id, recipient, subject, body, created_at from public.email_outbox "
        "order by created_at desc limit 20"
    )
    return {"items": cur.fetchall()}
