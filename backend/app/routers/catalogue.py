"""Higher-education catalogue and recommendations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from psycopg import Cursor

from app.db import Principal
from app.deps import current_principal, user_db
from app.errors import not_found
from app.repositories import catalogue as repo
from app.services import catalogue_service
from app.services.profile_service import get_me

router = APIRouter(tags=["higher education"])


@router.get("/catalogue")
def catalogue(
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    """Everything the student-facing catalogue screens need in one response."""
    _, academic = get_me(cur, principal)
    return catalogue_service.catalogue_snapshot(cur, academic)


@router.get("/institutions")
def institutions(
    q: str = Query(default="", max_length=80),
    district: str = Query(default="", max_length=80),
    type: str = Query(default="", max_length=60),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    kind = catalogue_service.INSTITUTION_TYPE_FROM_LABEL.get(type, "")
    rows = repo.list_institutions(cur, query=q, district=district, kind=kind)
    return {"items": [catalogue_service.institution_record(row) for row in rows]}


@router.get("/institutions/{institution_id}")
def institution(
    institution_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    row = repo.get_institution(cur, institution_id)
    if not row:
        raise not_found("Institution")
    _, academic = get_me(cur, principal)
    programmes = repo.list_programmes(cur, institution=institution_id)
    return {
        "institution": catalogue_service.institution_record(row),
        "programmes": [
            catalogue_service.programme_record(
                p, catalogue_service._assessment(p, academic), catalogue_service._fit(p, academic)
            )
            for p in programmes
        ],
    }


@router.get("/programmes")
def programmes(
    q: str = Query(default="", max_length=80),
    district: str = Query(default="", max_length=80),
    level: str = Query(default="", max_length=40),
    field: str = Query(default="", max_length=80),
    institution: str = Query(default="", max_length=40),
    max_fee: float | None = Query(default=None, ge=0),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    level_key = catalogue_service.LEVEL_FROM_LABEL.get(level, level)
    rows = repo.list_programmes(
        cur, query=q, district=district, level=level_key, field=field,
        institution=institution, max_fee=max_fee,
    )
    _, academic = get_me(cur, principal)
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


@router.get("/programmes/{programme_id}")
def programme(
    programme_id: str,
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    row = repo.get_programme(cur, programme_id)
    if not row:
        raise not_found("Programme")
    _, academic = get_me(cur, principal)
    parent = repo.get_institution(cur, str(row["institution_id"]))
    return {
        "programme": catalogue_service.programme_record(
            row,
            catalogue_service._assessment(row, academic),
            catalogue_service._fit(row, academic),
        ),
        "institution": catalogue_service.institution_record(parent) if parent else None,
    }


@router.get("/recommendations")
def recommendations(
    limit: int = Query(default=50, ge=1, le=100),
    principal: Principal = Depends(current_principal),
    cur: Cursor = Depends(user_db),
) -> dict:
    """Eligible programmes, ranked by preference. Ineligible ones are excluded."""
    _, academic = get_me(cur, principal)
    return catalogue_service.recommendations(cur, academic, limit=limit)
