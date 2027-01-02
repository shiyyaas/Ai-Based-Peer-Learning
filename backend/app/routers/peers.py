"""Peer discovery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from psycopg import Cursor

from app.db import Principal
from app.deps import current_principal, user_db
from app.services import peer_service

router = APIRouter(prefix="/peers", tags=["peers"])


@router.get("")
def list_peers(
    q: str = Query(default="", max_length=80),
    subject: str = Query(default="", max_length=80),
    mode: str = Query(default="all", pattern="^(all|mutual|helper|help)$"),
    level: str = Query(default="", max_length=80),
    language: str = Query(default="", max_length=80),
    slot: str = Query(default="", max_length=80),
    format: str = Query(default="", max_length=80),
    programme: str = Query(default="", max_length=80),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    """Ranked, explainable peer recommendations.

    Hard filters run first (visibility, blocks, restricted accounts), then the
    reciprocal scorer orders what remains and explains each result.
    """
    return peer_service.discover(
        cur, principal, query=q, subject=subject, mode=mode, level=level, language=language,
        slot=slot, format=format, programme=programme, limit=limit, offset=offset
    )


@router.get("/{peer_id}")
def get_peer(
    peer_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return peer_service.peer_detail(cur, principal, peer_id)
