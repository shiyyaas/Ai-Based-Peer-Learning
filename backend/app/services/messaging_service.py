"""Conversation and message service."""

from __future__ import annotations

from psycopg import Cursor

from app.db import Principal
from app.errors import forbidden, not_found
from app.formatting import clock
from app.repositories import messaging as repo


def conversation_for_request(cur: Cursor, viewer_id: str, request_id: str) -> str | None:
    row = repo.conversation_by_request(cur, request_id)
    if not row:
        return None
    detail = repo.get_conversation(cur, viewer_id, str(row["id"]))
    return str(detail["id"]) if detail else str(row["id"])


def list_conversations(cur: Cursor, principal: Principal) -> list[dict]:
    rows = repo.list_conversations(cur, principal.id)
    return [
        {
            "id": str(row["id"]),
            "peer": str(row["peer_id"]),
            "peerName": row["peer_name"],
            "peerAvatar": row.get("peer_avatar"),
            "peerCourse": row.get("peer_course"),
            "lastMessage": row.get("last_body") or "",
            "lastMessageAt": row["last_at"].isoformat() if row.get("last_at") else None,
            "lastFromMe": str(row.get("last_sender")) == principal.id if row.get("last_sender") else False,
            "unread": int(row.get("unread") or 0),
        }
        for row in rows
    ]


def get_conversation(cur: Cursor, principal: Principal, conversation_id: str) -> dict:
    row = repo.get_conversation(cur, principal.id, conversation_id)
    if not row:
        raise not_found("Conversation")
    return {
        "id": str(row["id"]),
        "peer": str(row["peer_id"]),
        "peerName": row["peer_name"],
        "peerAvatar": row.get("peer_avatar"),
        "peerCourse": row.get("peer_course"),
        "unread": int(row.get("unread") or 0),
    }


def list_messages(cur: Cursor, principal: Principal, conversation_id: str, *,
                  limit: int = 100, before: str | None = None,
                  before_id: str | None = None) -> dict:
    get_conversation(cur, principal, conversation_id)
    rows = repo.list_messages(cur, conversation_id, limit=limit, before=before,
                              before_id=before_id)
    return {
        "items": [
            {
                "id": str(row["id"]),
                "conversationId": str(row["conversation_id"]),
                "senderId": str(row["sender_id"]),
                "fromMe": str(row["sender_id"]) == principal.id,
                "senderName": row["sender_name"],
                "body": row["body"],
                "createdAt": row["created_at"].isoformat(),
                "time": clock(row["created_at"]),
            }
            for row in rows
        ]
    }


def send_message(cur: Cursor, principal: Principal, conversation_id: str, body: str,
                 client_id: str | None = None) -> dict:
    conversation = get_conversation(cur, principal, conversation_id)
    text = body.strip()
    if not text:
        raise forbidden("Write a message before sending.")
    row = repo.create_message(cur, conversation_id, principal.id, text, client_id)
    return {
        "item": {
            "id": str(row["id"]),
            "conversationId": str(row["conversation_id"]),
            "senderId": str(row["sender_id"]),
            "fromMe": True,
            "body": row["body"],
            "createdAt": row["created_at"].isoformat(),
        },
        "peer": conversation["peer"],
    }


def mark_read(cur: Cursor, principal: Principal, conversation_id: str) -> dict:
    get_conversation(cur, principal, conversation_id)
    repo.mark_read(cur, conversation_id, principal.id)
    return {"message": "Marked as read.", "unread": repo.unread_total(cur, principal.id)}
