"""Student safety reports and the reference options used by forms."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from psycopg import Cursor

from app.db import Principal
from app.deps import current_principal, user_db
from app.errors import invalid, not_found
from app.repositories import catalogue as catalogue_repo
from app.repositories import peers as peer_repo
from app.schemas.common import ApiModel

router = APIRouter(tags=["safety"])

# Mirrors the check constraint in migration 03 and the report form, so every
# category the UI offers is accepted here and stored.
CATEGORIES = [
    "Harassment",
    "Commercial spam",
    "Inaccurate profile",
    "Unsolicited messaging",
    "Academic dishonesty",
    "Impersonation",
    "Inappropriate content",
    "Other",
]


class ReportIn(ApiModel):
    peer_id: str
    category: str
    context: str = ""
    details: str


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportIn,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    if payload.category not in CATEGORIES:
        raise invalid("Choose a valid report category.")
    if len(payload.details.strip()) < 5:
        raise invalid("Describe what happened.")
    if not peer_repo.peer_can_be_contacted(cur, principal.id, payload.peer_id):
        raise not_found("Student")
    cur.execute(
        "insert into public.reports (reporter_id, reported_id, category, context, details) "
        "values (%s, %s, %s, %s, %s) returning id",
        (principal.id, payload.peer_id, payload.category, payload.context[:200],
         payload.details.strip()),
    )
    return {"id": str(cur.fetchone()["id"]), "message": "Report submitted for review."}


@router.get("/me/reports")
def my_reports(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    cur.execute(
        "select r.*, p.display_name as peer_name from public.reports r "
        "join public.profiles p on p.id = r.reported_id "
        "where r.reporter_id = %s order by r.created_at desc",
        (principal.id,),
    )
    rows = cur.fetchall()
    return {
        "items": [
            {
                "id": str(row["id"]),
                "peer": str(row["reported_id"]),
                "peerName": row["peer_name"],
                "category": row["category"],
                "context": row["context"],
                "text": row["details"],
                "status": row["status"].replace("_", " ").title(),
                "date": row["created_at"].date().isoformat(),
                "notes": row["resolution_notes"],
            }
            for row in rows
        ]
    }


@router.get("/meta/options")
def options(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    cur.execute("select name, category, scope from public.subjects order by category, name")
    subjects = [
        {"name": r["name"], "category": r["category"], "scope": r["scope"]} for r in cur.fetchall()
    ]
    cur.execute("select name from public.languages order by name")
    languages = [r["name"] for r in cur.fetchall()]
    cur.execute("select label from public.availability_slots order by sort_order")
    slots = [r["label"] for r in cur.fetchall()]
    return {
        "subjects": subjects,
        "languages": languages,
        "slots": slots,
        "districts": catalogue_repo.districts(cur),
        "fields": catalogue_repo.fields(cur),
        "institutionTypes": [
            "Public university", "Deemed university", "Autonomous college",
            "Affiliated college", "Polytechnic / Institute",
        ],
        "levels": ["Undergraduate", "Integrated Masters", "Postgraduate", "Diploma"],
        "qualifications": [
            "Higher Secondary Certificate (10+2)",
            "A-Levels / Upper Secondary",
            "International Baccalaureate",
            "BTEC Level 3",
            "Bachelor's degree",
        ],
        "streams": ["Science & Mathematics", "Commerce & Economics", "Humanities & Arts"],
        "formats": ["Online or campus library", "Online only", "In-person on campus"],
        "visibility": ["All students", "My university only", "Hidden from peer search"],
        "levelsOfStudy": ["Beginner", "Intermediate", "Advanced"],
        "reportCategories": CATEGORIES,
    }
