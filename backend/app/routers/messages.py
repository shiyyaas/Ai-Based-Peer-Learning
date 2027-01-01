"""Conversations, messages and the websocket gateway."""

from __future__ import annotations

import asyncio
import contextlib
import json
import uuid

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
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

router = APIRouter(tags=["messages"])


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
    limit: int = Query(default=100, ge=1, le=200),
    before: str | None = Query(default=None),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return messaging_service.list_messages(
        cur, principal, conversation_id, limit=limit, before=before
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


async def websocket_endpoint(websocket: WebSocket) -> None:
    """Authenticated realtime stream.

    The browser cannot set an Authorization header on a websocket, so the
    access token travels as a query parameter over the same TLS connection. The
    socket is read-only: messages are sent through the REST endpoint, which
    keeps every write subject to the normal validation, rate limit and RLS path.
    """
    token = websocket.query_params.get("token", "")
    settings = websocket.app.state.settings
    try:
        payload = decode_token(settings, token)
    except AppError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    profile_id = str(payload["sub"])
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
