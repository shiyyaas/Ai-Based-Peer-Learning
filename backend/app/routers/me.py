"""Current student's profile, academic background, blocks and saved choices."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from psycopg import Cursor

from app.db import Principal
from app.deps import current_principal, user_db
from app.errors import not_found
from app.repositories import catalogue as catalogue_repo
from app.repositories import profiles as repo
from app.schemas.profile import AcademicIn, ProfileUpdate
from app.services import catalogue_service, profile_service

router = APIRouter(tags=["profile"])


@router.get("/me")
def get_me(principal: Principal = Depends(current_principal), cur: Cursor = Depends(user_db)) -> dict:
    account, academic = profile_service.get_me(cur, principal)
    return {"account": account, "academic": academic}


@router.patch("/me")
def update_me(
    payload: ProfileUpdate,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    account, academic = profile_service.update_profile(cur, principal, payload)
    return {"account": account, "academic": academic, "message": "Changes saved."}


@router.put("/me/academic")
def update_academic(
    payload: AcademicIn,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    academic = profile_service.save_academic(cur, principal, payload)
    return {"academic": academic, "message": "Academic preferences saved."}


@router.get("/me/export")
def export_me(principal: Principal = Depends(current_principal), cur: Cursor = Depends(user_db)) -> dict:
    account, academic = profile_service.get_me(cur, principal)
    cur.execute(
        "select id, peer_id, status, created_at from ("
        " select c.id, case when c.sender_id = %s then c.recipient_id else c.sender_id end as peer_id,"
        " c.status, c.created_at from public.connection_requests c"
        " where c.sender_id = %s or c.recipient_id = %s) s order by created_at desc",
        (principal.id, principal.id, principal.id),
    )
    connections = [
        {"id": str(r["id"]), "peerId": str(r["peer_id"]), "status": r["status"],
         "createdAt": r["created_at"].isoformat()}
        for r in cur.fetchall()
    ]
    cur.execute("select * from public.student_academic where profile_id = %s", (principal.id,))
    academic_row = cur.fetchone() or {}
    return {
        "exportedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "account": account,
        "academic": academic,
        "academicRaw": {k: v for k, v in academic_row.items() if k != "profile_id"},
        "connections": connections,
        "savedProgrammeIds": repo.list_saved(cur, principal.id),
        "note": "Messages and moderation records are retained separately and are not part of this export.",
    }


@router.post("/me/blocks/{peer_id}")
def block_peer(
    peer_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    if peer_id == principal.id:
        raise not_found("Student")
    cur.execute("select public.can_view_profile(%s) as visible", (peer_id,))
    if not cur.fetchone()["visible"]:
        raise not_found("Student")
    # Close only the pending request between these two students. The caller is
    # the recipient on a request the peer sent (so the row is declined) and the
    # sender on one they sent (so it is cancelled); the RLS update policy allows
    # exactly those two transitions.
    cur.execute(
        "update public.connection_requests "
        "set status = case when sender_id = %(me)s then 'cancelled' else 'declined' end "
        "::public.request_status "
        "where status = 'pending' "
        "and ((sender_id = %(me)s and recipient_id = %(peer)s) "
        "or (sender_id = %(peer)s and recipient_id = %(me)s))",
        {"me": principal.id, "peer": peer_id},
    )
    repo.block(cur, principal.id, peer_id)
    return {"message": "Peer blocked."}


@router.delete("/me/blocks/{peer_id}")
def unblock_peer(
    peer_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    repo.unblock(cur, principal.id, peer_id)
    return {"message": "Peer unblocked."}


@router.get("/me/saved")
def saved(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    ids = repo.list_saved(cur, principal.id)
    rows = catalogue_repo.list_programmes_by_ids(cur, ids) if ids else []
    order = {programme_id: index for index, programme_id in enumerate(ids)}
    rows.sort(key=lambda row: order.get(str(row["id"]), 999))
    _, academic = profile_service.get_me(cur, principal)
    return {
        "items": [
            catalogue_service.programme_record(
                row,
                catalogue_service._assessment(row, academic),
                catalogue_service._fit(row, academic),
            )
            for row in rows
        ]
    }


@router.put("/me/saved")
def reorder_saved(
    payload: dict,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    ids = [str(i) for i in payload.get("ids", [])]
    repo.reorder_saved(cur, principal.id, ids)
    return {"message": "Preference list saved.", "ids": repo.list_saved(cur, principal.id)}


@router.post("/me/saved/{programme_id}")
def save_programme(
    programme_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    row = catalogue_repo.get_programme(cur, programme_id)
    if not row:
        raise not_found("Programme")
    _, academic = profile_service.get_me(cur, principal)
    verdict = catalogue_service._assessment(row, academic)
    if verdict and verdict["status"] != "Eligible":
        raise not_found("Programme")
    repo.save_programme(cur, principal.id, programme_id)
    return {"message": "Choice saved.", "ids": repo.list_saved(cur, principal.id)}


@router.delete("/me/saved/{programme_id}")
def unsave_programme(
    programme_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    ids = [i for i in repo.list_saved(cur, principal.id) if i != programme_id]
    repo.reorder_saved(cur, principal.id, ids)
    return {"message": "Removed from saved choices.", "ids": ids}
