"""Administration and moderation endpoints."""

from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Query
from psycopg import Cursor
from psycopg.types.json import Jsonb
from pydantic import model_validator

from app.db import Principal
from app.deps import admin_principal, user_db
from app.errors import invalid, not_found
from app.repositories import admin as repo
from app.repositories import catalogue as catalogue_repo
from app.schemas.common import ApiModel
from app.services import admin_service
from app.services import catalogue_service as view

router = APIRouter(prefix="/admin", tags=["administration"], dependencies=[Depends(admin_principal)])


class RecordIn(ApiModel):
    id: str | None = None
    kind: str
    name: str
    location: str = ""
    type: str = ""
    affiliation: str = ""
    website: str = ""
    institution: str = ""
    level: str = ""
    duration: str = ""
    qualification: str = ""
    subjects: str = ""
    marks: str = ""
    exam: str = ""
    source: str = ""
    url: str = ""
    year: str = ""
    status: str = "Draft"
    verified: str = ""
    expiry: str = ""
    description: str = ""
    field: str = ""
    fee: float | str | None = None
    fee_period: str = ""
    fee_notes: str = ""
    seats: str = ""
    rule_text: str = ""
    licence_note: str = ""
    short_name: str = ""
    established: str = ""
    publisher: str = ""
    criteria: dict | None = None
    mode: str = ""
    institution_name: str = ""

    @model_validator(mode="before")
    @classmethod
    def _blank_instead_of_null(cls, data):
        """The editor sends null for unset numeric fields such as tuition fee."""
        if not isinstance(data, dict):
            return data
        keep = {"id", "criteria"}
        return {k: ("" if v is None and k not in keep else v) for k, v in data.items()}


class TransitionIn(ApiModel):
    action: str
    notes: str = ""


class DecisionIn(ApiModel):
    status: str
    notes: str = ""
    restrict: bool = False


class UserStatusIn(ApiModel):
    status: str
    reason: str = ""


def _records(cur: Cursor, *, include_unpublished: bool = True) -> list[dict]:
    institutions = catalogue_repo.list_institutions(cur, include_unpublished=include_unpublished)
    programmes = catalogue_repo.list_programmes(cur, include_unpublished=include_unpublished)
    sources = catalogue_repo.list_sources(cur)
    records = [view.institution_record(row) for row in institutions]
    records += [view.programme_record(row) for row in programmes]
    records += [view.source_record(row) for row in sources]
    return records


@router.get("/summary")
def summary(principal: Principal = Depends(admin_principal), cur: Cursor = Depends(user_db)) -> dict:
    data = repo.summary(cur)
    data["audit"] = [
        {
            "id": row["id"], "actor": row["actor_email"], "action": row["action"],
            "entity": row["entity"], "entityId": row["entity_id"],
            "at": row["created_at"].isoformat(),
        }
        for row in repo.audit_rows(cur, limit=8)
    ]
    return data


@router.get("/records")
def records(
    kind: str = Query(default=""),
    status: str = Query(default=""),
    q: str = Query(default=""),
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    items = _records(cur)
    if kind:
        items = [item for item in items if item["kind"] == kind]
    if status:
        items = [item for item in items if item["status"] == status]
    if q:
        needle = q.lower()
        items = [
            item for item in items
            if needle in item["name"].lower() or needle in (item["location"] or "").lower()
            or needle in (item["institutionName"] if "institutionName" in item else "").lower()
        ]
    return {"items": items, "total": len(items)}


@router.get("/records/{record_id}")
def record(
    record_id: str,
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    for item in _records(cur):
        if item["id"] == record_id:
            entity = "institution" if item["kind"] == "Institutions" else "programme"
            events = catalogue_repo.verification_events(cur, entity, record_id)
            item["verificationEvents"] = [
                {
                    "status": e["status"], "notes": e["notes"],
                    "at": e["created_at"].isoformat(),
                }
                for e in events
            ]
            return item
    raise not_found("Record")


@router.post("/records", status_code=201)
def save_record(
    payload: RecordIn,
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    saved = admin_service.save_record(cur, principal.id, payload.model_dump())
    item = next((r for r in _records(cur) if r["id"] == saved["id"]), saved)
    return {"record": item, "message": f"Record saved as {saved['status']}."}


@router.post("/records/{record_id}/transition")
def transition(
    record_id: str,
    payload: TransitionIn,
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return admin_service.transition(cur, principal.id, record_id, payload.action, payload.notes)


@router.get("/sources")
def sources(principal: Principal = Depends(admin_principal), cur: Cursor = Depends(user_db)) -> dict:
    return {"items": [view.source_record(row) for row in catalogue_repo.list_sources(cur)]}


@router.get("/reports")
def reports(
    status: str = Query(default=""),
    q: str = Query(default=""),
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    mapping = {"Pending": "pending", "In Review": "in_review", "Resolved": "resolved",
               "Dismissed": "dismissed"}
    rows = repo.report_rows(cur, mapping.get(status, status or None), q)
    return {
        "items": [
            {
                "id": str(row["id"]),
                "peer": str(row["reported_id"]),
                "peerName": row["reported_name"],
                "reporter": str(row["reporter_id"]),
                "reporterName": row["reporter_name"],
                "category": row["category"],
                "context": row["context"],
                "text": row["details"],
                "date": row["created_at"].date().isoformat(),
                "notes": row["resolution_notes"],
                "status": row["status"].replace("_", " ").title(),
                "reportedStatus": row["reported_status"],
                "history": [
                    f"{_day(action.get('at'))} — {str(action.get('action') or '').title()} · "
                    f"{action.get('notes') or ''}"
                    for action in row["actions"]
                ],
            }
            for row in rows
        ]
    }


@router.post("/reports/{report_id}/decision")
def decide(
    report_id: str,
    payload: DecisionIn,
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return admin_service.decide_report(
        cur, principal.id, report_id, status=payload.status, notes=payload.notes,
        restrict=payload.restrict,
    )


@router.get("/users")
def users(
    q: str = Query(default=""),
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return {
        "items": [
            {
                "id": str(row["id"]), "name": row["display_name"], "email": row["email"],
                "role": row["role"], "status": row["status"], "school": row["school"],
                "course": row["course"], "reportsAgainst": row["reports_against"],
                "createdAt": row["created_at"].isoformat(),
            }
            for row in repo.users(cur, q)
        ]
    }


def _day(value: object) -> str:
    """Moderation history arrives as jsonb, so timestamps are ISO strings."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value or "")[:10]


@router.post("/users/{profile_id}/status")
def set_status(
    profile_id: str,
    payload: UserStatusIn,
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    if payload.status not in ("active", "restricted", "suspended"):
        raise invalid("Unknown account status.")
    if profile_id == principal.id:
        raise invalid("You cannot change your own account status.")
    repo.set_user_status(cur, profile_id, payload.status)
    cur.execute("select public.record_audit(%s, 'user.status', 'profile', %s, null, %s)",
                (principal.id, profile_id,
                 Jsonb({"status": payload.status, "reason": payload.reason})))
    return {"message": f"Account marked {payload.status}."}


@router.get("/audit")
def audit(
    limit: int = Query(default=100, ge=1, le=500),
    principal: Principal = Depends(admin_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    return {
        "items": [
            {
                "id": row["id"], "actor": row["actor_email"], "action": row["action"],
                "entity": row["entity"], "entityId": row["entity_id"],
                "before": row["before"], "after": row["after"],
                "at": row["created_at"].isoformat(),
            }
            for row in repo.audit_rows(cur, limit)
        ]
    }
