"""One-call workspace snapshot for the single-page client.

The frontend renders eight screens from the same workspace state. Fetching it
in one request keeps the browser consistent (no partially applied updates) and
avoids a burst of parallel calls on every navigation. Each section is produced
by the same service used by its dedicated endpoint, so nothing is computed
twice in a different way.
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends
from psycopg import Cursor

from app.db import Principal
from app.formatting import clock
from app.deps import current_principal, user_db
from app.repositories import admin as admin_repo
from app.repositories import messaging as messaging_repo
from app.repositories import peers as peer_repo
from app.repositories import profiles as profile_repo
from app.routers.messages import MESSAGE_PAGE_SIZE
from app.services import catalogue_service, peer_service, profile_service
from app.services.profile_service import account_dto, academic_dto


def action_day(value) -> str:
    """moderation_actions arrive as JSON, so timestamps are ISO strings."""
    return value[:10] if isinstance(value, str) else value.date().isoformat()


router = APIRouter(tags=["workspace"])

PEER_FIELDS = ("peerName", "peerAvatar", "peerCourse")


def _request_row(row: dict, viewer_id: str) -> dict:
    return {
        "id": str(row["id"]),
        "peer": str(row["peer_id"]),
        "peerName": row["peer_name"],
        "sender": "me" if str(row["sender_id"]) == viewer_id else "peer",
        "status": {"pending": "Pending", "accepted": "Accepted", "declined": "Declined",
                   "cancelled": "Cancelled", "expired": "Expired"}.get(
                       row["status"], row["status"].title()),
        "subject": row["subject"],
        "text": row["message"],
        "date": row["created_at"].date().isoformat(),
        "owner": viewer_id,
        "programme": row.get("programme") or None,
    }


@router.get("/snapshot")
def snapshot(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    account, academic = profile_service.get_me(cur, principal)
    discovery = peer_service.discover(cur, principal, limit=100)

    # Invitations past their deadline must not reach the client as Pending; the
    # workspace snapshot is where most students see their request list.
    cur.execute("select public.expire_stale_requests()")
    connection_rows = peer_repo.list_connections(cur, principal.id)
    connections = [_request_row(row, principal.id) for row in connection_rows]

    conversation_rows = messaging_repo.list_conversations(cur, principal.id)
    # A peer discovered beyond the first 100 must remain available in requests
    # and messages. Only include profiles the existing peer-detail policy permits.
    known = {item["profile"]["id"] for item in discovery["items"]}
    participants = {row["peer"] for row in connections}
    participants.update(str(row["peer_id"]) for row in conversation_rows)
    for peer_id in sorted(participants - known):
        if peer_repo.peer_row(cur, principal.id, peer_id):
            discovery["items"].append(peer_service.peer_detail(cur, principal, peer_id))
    messages: list[dict] = []
    conversations = []
    for conversation in conversation_rows:
        conversations.append({
            "id": str(conversation["id"]),
            "peer": str(conversation["peer_id"]),
            "peerName": conversation["peer_name"],
            "unread": int(conversation.get("unread") or 0),
            "lastMessage": conversation.get("last_body") or "",
            "lastMessageAt": conversation["last_at"].isoformat() if conversation.get("last_at") else None,
        })
        # One page per conversation: the same 50 newest messages the thread view
        # opens with, so the snapshot and the conversation agree.
        for message in messaging_repo.list_messages(
            cur, str(conversation["id"]), limit=MESSAGE_PAGE_SIZE
        ):
            messages.append({
                "id": str(message["id"]),
                "peer": str(conversation["peer_id"]),
                "owner": principal.id,
                "fromMe": str(message["sender_id"]) == principal.id,
                "text": message["body"],
                "time": clock(message["created_at"]),
                "createdAt": message["created_at"].isoformat(),
            })

    if principal.role == "admin":
        report_rows = admin_repo.report_rows(cur)
        reports = [
            {
                "id": str(row["id"]),
                "peer": str(row["reported_id"]),
                "peerName": row["reported_name"],
                "reporter": row["reporter_name"],
                "category": row["category"],
                "context": row["context"],
                "text": row["details"],
                "date": row["created_at"].date().isoformat(),
                "notes": row["resolution_notes"],
                "status": row["status"].replace("_", " ").title(),
                "history": [
                    f"{action_day(action['at'])} — {action['action'].title()} · {action['notes']}"
                    for action in row["actions"]
                ],
            }
            for row in report_rows
        ]
        records = catalogue_service.catalogue_snapshot(
            cur, academic, include_unpublished=True
        )["records"]
        cur.execute("select id from public.profiles where status <> 'active' and deleted_at is null")
        restricted = [str(row["id"]) for row in cur.fetchall()]
        stats = admin_repo.summary(cur)
    else:
        cur.execute(
            "select id, reported_id, category, context, details, status, created_at, resolution_notes "
            "from public.reports where reporter_id = %s order by created_at desc",
            (principal.id,),
        )
        reports = [
            {
                "id": str(row["id"]),
                "peer": str(row["reported_id"]),
                "category": row["category"],
                "context": row["context"],
                "text": row["details"],
                "date": row["created_at"].date().isoformat(),
                "notes": row["resolution_notes"],
                "status": row["status"].replace("_", " ").title(),
                "history": ["Report submitted"],
            }
            for row in cur.fetchall()
        ]
        records = catalogue_service.catalogue_snapshot(cur, academic)["records"]
        restricted = []
        stats = None

    return {
        "account": account,
        "academic": academic,
        "peers": discovery["items"],
        "peerExplanation": discovery["explanation"],
        "coldStart": discovery["coldStart"],
        "requests": connections,
        "conversations": conversations,
        "messages": messages,
        "reports": reports,
        "records": records,
        "restricted": restricted,
        "subjects": profile_repo.subject_list(cur),
        "stats": stats,
        "unread": messaging_repo.unread_total(cur, principal.id),
        "generatedAt": datetime.now().isoformat(),
    }
