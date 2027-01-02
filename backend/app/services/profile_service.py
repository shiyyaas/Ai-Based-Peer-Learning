"""Profile mapping and update rules."""

from __future__ import annotations

from decimal import Decimal

from psycopg import Cursor

from app.db import Principal
from app.errors import AppError, invalid
from app.repositories import profiles as repo
from app.services.avatar import normalize_avatar
from app.schemas.profile import (
    LEVEL_FROM_DB,
    LEVEL_TO_DB,
    ROLE_FROM_DB,
    ROLE_TO_DB,
    VISIBILITY_FROM_DB,
    VISIBILITY_TO_DB,
    AcademicIn,
    ProfileUpdate,
)

PROFILE_COLUMNS = {
    "name": "display_name",
    "school": "school",
    "course": "course",
    "year": "year_of_study",
    "bio": "bio",
    "language": "language",
    "slot": "preferred_slot",
    "format": "preferred_format",
}


def profile_dto(row: dict, *, include_private: bool = False) -> dict:
    """Map a profile row to the frontend's profile shape."""
    subjects = [
        {
            "name": item["name"],
            "role": ROLE_FROM_DB[item["role"]],
            "level": LEVEL_FROM_DB[item["level"]],
        }
        for item in (row.get("subjects") or [])
    ]
    dto = {
        "id": str(row["id"]),
        "name": row["display_name"],
        "photo": row.get("avatar"),
        "school": row.get("school") or "",
        "course": row.get("course") or "",
        "year": row.get("year_of_study") or "",
        "bio": row.get("bio") or "",
        "subjects": subjects,
        "availability": [str(slot) for slot in (row.get("availability") or [])],
        "language": row.get("language") or "English",
        "slot": row.get("preferred_slot") or "",
        "format": row.get("preferred_format") or "",
        "visibility": VISIBILITY_FROM_DB.get(row.get("visibility"), "All students"),
        "programme": None,
        "role": row.get("role", "student"),
        "setup": bool(row.get("onboarding_complete")),
    }
    if include_private:
        dto |= {
            "email": row.get("email"),
            "saved": [str(x) for x in (row.get("saved") or [])],
            "blocked": [
                {"id": str(x["id"]), "name": x["name"]}
                for x in (row.get("blocked") or [])
            ],
        }
    return dto


def account_dto(row: dict) -> dict:
    return profile_dto(row, include_private=True)


def _decimal(value: float | str | None) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except Exception as exc:  # pragma: no cover - guarded by pydantic
        raise invalid("Enter a number.") from exc


def academic_dto(row: dict | None) -> dict:
    if not row:
        return {
            "qualification": "", "stream": "", "marks": "", "subjects": "", "exam": "",
            "level": "", "course": "", "interest": "", "district": "", "budget": "", "type": "",
        }
    def text(value: object) -> str:
        return "" if value is None else str(value)

    def number(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, Decimal):
            return str(value.quantize(Decimal("1")) if value == value.to_integral_value() else value.normalize())
        return str(value).removesuffix(".0")

    return {
        "qualification": text(row.get("qualification")),
        "stream": text(row.get("stream")),
        "marks": number(row.get("marks")),
        "subjects": text(row.get("subjects")),
        "exam": text(row.get("exam")),
        "level": text(row.get("level")),
        "course": text(row.get("course_interest")),
        "interest": text(row.get("course_interest")),
        "district": text(row.get("district")),
        "budget": number(row.get("budget")),
        "type": text(row.get("institution_type")),
    }


def get_me(cur: Cursor, principal: Principal) -> tuple[dict, dict]:
    row = repo.get_profile(cur, principal.id)
    if not row:
        raise AppError("profile_missing", "Your profile could not be loaded.", 404)
    return account_dto(row), academic_dto(repo.get_academic(cur, principal.id))


def update_profile(cur: Cursor, principal: Principal, payload: ProfileUpdate) -> tuple[dict, dict]:
    values: dict = {}
    if "photo" in payload.model_fields_set:
        try:
            values["avatar"] = normalize_avatar(payload.photo) if payload.photo is not None else None
        except ValueError as exc:
            raise invalid(str(exc), {"field": "photo"}) from exc
    for field, column in PROFILE_COLUMNS.items():
        value = getattr(payload, field)
        if value is not None:
            values[column] = value
    if payload.visibility is not None:
        values["visibility"] = VISIBILITY_TO_DB[payload.visibility]
    if payload.setup is not None:
        values["onboarding_complete"] = payload.setup

    if payload.subjects is not None:
        if not payload.subjects:
            raise invalid("Choose at least one subject to teach or learn.")
        known = repo.subject_names(cur)
        for entry in payload.subjects:
            if entry.name.strip().lower() not in known:
                raise invalid(f"'{entry.name}' is not a recognised subject.", {"field": "subjects"})
        repo.replace_subjects(
            cur,
            principal.id,
            [
                {"name": entry.name, "role": ROLE_TO_DB[entry.role], "level": LEVEL_TO_DB[entry.level]}
                for entry in payload.subjects
            ],
        )

    # Matching reads profile_availability, so the visible "preferred slot" is
    # derived from the saved slots instead of being edited independently.
    if payload.availability is not None:
        repo.replace_availability(cur, principal.id, payload.availability)
        values["preferred_slot"] = payload.availability[0] if payload.availability else ""
    elif payload.slot is not None:
        # A single visible slot is the first entry of the same relation, so it is
        # mirrored there; otherwise changing the schedule would not affect
        # matching at all.
        if payload.slot.strip():
            repo.replace_availability(cur, principal.id, [payload.slot])
        else:
            values["preferred_slot"] = ""

    if payload.skills is not None:
        repo.replace_skills(
            cur,
            principal.id,
            [{"name": s.name, "level": LEVEL_TO_DB[s.level]} for s in payload.skills],
        )
    if payload.goals is not None:
        repo.replace_goals(cur, principal.id, [g.strip() for g in payload.goals if g.strip()])

    # Completing onboarding requires at least one subject and a display name.
    if values.get("onboarding_complete"):
        row = repo.get_profile(cur, principal.id)
        has_subject = bool(row and row.get("subjects"))
        if not has_subject and payload.subjects is None:
            raise invalid("Add at least one subject before finishing onboarding.")

    row = repo.update_profile(cur, principal.id, values)
    return account_dto(row), academic_dto(repo.get_academic(cur, principal.id))


def save_academic(cur: Cursor, principal: Principal, payload: AcademicIn) -> dict:
    values = {
        "qualification": payload.qualification,
        "stream": payload.stream,
        "marks": _decimal(payload.marks),
        "subjects": payload.subjects,
        "exam": payload.exam,
        "level": payload.level,
        "course_interest": payload.course,
        "district": payload.district,
        "budget": _decimal(payload.budget),
        "institution_type": payload.type,
    }
    return academic_dto(repo.upsert_academic(cur, principal.id, values))
