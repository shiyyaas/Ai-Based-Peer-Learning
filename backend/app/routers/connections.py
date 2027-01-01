"""Connection request workflow.

Rules enforced here and again by RLS:

* one live request per pair (unique partial index),
* only the recipient can accept or decline, only the sender can cancel,
* a blocked, hidden or restricted student cannot be invited,
* accepting creates the conversation in a database trigger.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from psycopg import Cursor

from app.db import Principal
from app.deps import current_principal, user_db
from app.errors import AppError, conflict, forbidden, invalid, not_found
from app.repositories import peers as repo
from app.schemas.common import ApiModel, ConnectionActionOut, MessageOut
from app.services import messaging_service

router = APIRouter(prefix="/connections", tags=["connections"])

STATUS_LABELS = {
    "pending": "Pending",
    "accepted": "Accepted",
    "declined": "Declined",
    "cancelled": "Cancelled",
    "expired": "Expired",
}


class ConnectionIn(ApiModel):
    recipient_id: str
    subject: str
    message: str
    programme: str | None = None


def _view(row: dict, viewer_id: str) -> dict:
    return {
        "id": str(row["id"]),
        "peer": str(row["peer_id"]),
        "peerName": row["peer_name"],
        "peerAvatar": row.get("peer_avatar"),
        "peerCourse": row.get("peer_course"),
        "subject": row["subject"],
        "text": row["message"],
        "programme": row.get("programme") or None,
        "status": STATUS_LABELS.get(row["status"], row["status"].title()),
        "sender": "me" if str(row["sender_id"]) == viewer_id else "peer",
        "date": row["created_at"].date().isoformat(),
        "expiresAt": row["expires_at"].isoformat() if row.get("expires_at") else None,
    }


@router.get("")
def list_connections(
    status: str | None = Query(default=None),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    cur.execute("select public.expire_stale_requests()")
    if status and status.lower() not in STATUS_LABELS:
        raise invalid("Unknown connection status.")
    rows = repo.list_connections(cur, principal.id, status.lower() if status else None)
    return {"items": [_view(row, principal.id) for row in rows]}


@router.post("", status_code=201)
def create_connection(
    payload: ConnectionIn,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    if payload.recipient_id == principal.id:
        raise invalid("You cannot send a request to yourself.")
    subject = payload.subject.strip()
    message = payload.message.strip()
    if not subject:
        raise invalid("Choose the subject you want help with.")
    if len(message) < 5:
        raise invalid("Write a short message so the student knows what you need.")
    if not repo.peer_can_be_contacted(cur, principal.id, payload.recipient_id):
        raise not_found("Student")
    if repo.find_live_connection(cur, principal.id, payload.recipient_id):
        raise conflict("You already have a pending or accepted connection with this student.")

    row = repo.create_connection(
        cur, principal.id, payload.recipient_id, subject, message, payload.programme or ""
    )
    full = repo.get_connection(cur, str(row["id"]), principal.id)
    return {"item": _view(full, principal.id), "message": "Request sent."}


@router.post("/{connection_id}/{action}", response_model=ConnectionActionOut)
def respond(
    connection_id: str,
    action: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    if action not in {"accept", "decline", "cancel"}:
        raise invalid("Unknown action.")
    row = repo.get_connection(cur, connection_id, principal.id)
    if not row:
        raise not_found("Connection request")
    if row["status"] != "pending":
        raise conflict("This request is no longer pending.")
    is_recipient = str(row["recipient_id"]) == principal.id

    if action == "cancel":
        if is_recipient:
            raise forbidden("Only the sender can cancel this request.")
        if not repo.set_status(cur, connection_id, "cancelled"):
            raise conflict("This request is no longer pending.")
        return {"message": "Request cancelled."}

    if not is_recipient:
        raise forbidden("Only the recipient can respond to this request.")

    if action == "accept":
        # The conditional update decides the race: if another request (or the
        # expiry job) already moved this row, nothing is overwritten.
        if not repo.set_status(cur, connection_id, "accepted"):
            raise conflict("This request is no longer pending.")
        conversation = messaging_service.conversation_for_request(cur, principal.id, connection_id)
        return {"message": "Request accepted.", "conversationId": conversation}
    if not repo.set_status(cur, connection_id, "declined"):
        raise conflict("This request is no longer pending.")
    return {"message": "Request declined."}
