"""Catalogue presentation and recommendation composition.

The catalogue is stored relationally (institutions, programmes, rules) but the
frontend consumes a flat record list, so both shapes are produced here. The
same module attaches the eligibility verdict and the preference score to every
programme, which keeps those two concerns separate but presented together.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from psycopg import Cursor

from app.engines import eligibility, programme_ranking
from app.repositories import catalogue as repo

INSTITUTION_TYPE_LABELS = {
    "public_university": "Public university",
    "deemed_university": "Deemed university",
    "autonomous_college": "Autonomous college",
    "affiliated_college": "Affiliated college",
    "polytechnic": "Polytechnic / Institute",
}
INSTITUTION_TYPE_FROM_LABEL = {v: k for k, v in INSTITUTION_TYPE_LABELS.items()}
LEVEL_LABELS = {
    "undergraduate": "Undergraduate",
    "integrated_masters": "Integrated Masters",
    "postgraduate": "Postgraduate",
    "diploma": "Diploma",
}
LEVEL_FROM_LABEL = {v: k for k, v in LEVEL_LABELS.items()}
STATUS_LABELS = {
    "draft": "Draft",
    "pending_review": "Pending Review",
    "verified": "Verified",
    "expired": "Expired",
}
STATUS_FROM_LABEL = {v: k for k, v in STATUS_LABELS.items()}


def _date(value: datetime | date | None) -> str:
    return value.isoformat()[:10] if value else ""


def _number(value: Decimal | float | None) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return str(int(value)) if value == value.to_integral_value() else str(value.normalize())
    return str(int(value)) if float(value).is_integer() else str(value)


def _duration_label(months: int | None) -> str:
    if not months:
        return ""
    if months % 12 == 0:
        years = months // 12
        return f"{years} year" if years == 1 else f"{years} years"
    return f"{months} months"


def display_status(row: dict) -> str:
    status = row.get("status", "draft")
    expiry = row.get("expires_at")
    today = date.today()
    if status == "verified" and expiry and expiry < today:
        return "Expired"
    if status == "verified" and row.get("archived_at"):
        return "Expired"
    return STATUS_LABELS.get(status, status.title())


def institution_record(row: dict) -> dict:
    location = ", ".join(part for part in (row.get("district"), row.get("state")) if part)
    return {
        "id": str(row["id"]),
        "kind": "Institutions",
        "name": row["name"],
        "location": location,
        "type": INSTITUTION_TYPE_LABELS.get(row["type"], row["type"]),
        "affiliation": row.get("affiliation") or "",
        "website": row.get("website") or "",
        "institution": "",
        "level": "",
        "duration": "",
        "qualification": "",
        "subjects": "",
        "marks": "",
        "exam": "",
        "source": row.get("source_title") or "",
        "url": row.get("source_url") or "",
        "year": row.get("academic_year") or "",
        "status": display_status(row),
        "verified": _date(row.get("verified_at")),
        "expiry": _date(row.get("expires_at")),
        "description": row.get("description") or "",
        "district": row.get("district") or "",
        "shortName": row.get("short_name") or "",
        "established": row.get("established_year"),
        "programmes": row.get("programme_count"),
    }


def programme_record(row: dict, assessment: dict | None = None, fit: dict | None = None) -> dict:
    subjects = row.get("required_subjects") or []
    record = {
        "id": str(row["id"]),
        "kind": "Programmes and Offerings",
        "name": row["name"],
        "location": ", ".join(part for part in (row.get("district"), row.get("state")) if part),
        "type": INSTITUTION_TYPE_LABELS.get(row.get("institution_type"), row.get("institution_type") or ""),
        "affiliation": row.get("affiliation") or "",
        "website": row.get("institution_website") or "",
        "institution": str(row["institution_id"]),
        "institutionName": row.get("institution_name") or "",
        "level": LEVEL_LABELS.get(row["level"], row["level"]),
        "duration": _duration_label(row.get("duration_months")),
        "durationMonths": row.get("duration_months"),
        "qualification": row.get("qualification_label") or "",
        "subjects": ", ".join(subjects),
        "marks": _number(row.get("min_marks")),
        "exam": row.get("entrance_exam") or "",
        "source": row.get("rule_source_title") or row.get("source_title") or "",
        "url": row.get("rule_source_url") or row.get("source_url") or "",
        "year": row.get("rule_year") or row.get("academic_year") or "",
        "status": display_status(row),
        "verified": _date(row.get("verified_at")),
        "expiry": _date(row.get("expires_at")),
        "description": row.get("description") or "",
        "district": row.get("district") or "",
        "field": row.get("field") or "",
        "mode": row.get("mode") or "",
        "fee": _number(row.get("fee_amount")),
        "feePeriod": row.get("fee_period") or "",
        "feeNotes": row.get("fee_notes") or "",
        "seats": row.get("seats"),
        "ruleText": row.get("rule_text") or "",
        "ruleVerified": bool(row.get("rule_verified_at")),
        "institutionStatus": STATUS_LABELS.get(row.get("institution_status"), ""),
    }
    if assessment is not None:
        record["assessment"] = assessment
    if fit is not None:
        record["fit"] = fit
    return record


def source_record(row: dict) -> dict:
    return {
        "id": str(row["id"]),
        "kind": "Information Sources",
        "name": row["title"],
        "location": "",
        "type": "Official source" if row.get("is_official") else "Secondary source",
        "affiliation": row.get("publisher") or "",
        "website": row.get("url") or "",
        "institution": "",
        "level": "",
        "duration": "",
        "qualification": "",
        "subjects": "",
        "marks": "",
        "exam": "",
        "source": row.get("publisher") or "",
        "url": row.get("url") or "",
        "year": row.get("academic_year") or "",
        "status": "Verified",
        "verified": _date(row.get("retrieved_at")),
        "expiry": "",
        "description": row.get("licence_note") or row.get("edition") or "",
        "edition": row.get("edition") or "",
    }


def _assessment(row: dict, academic: dict) -> dict | None:
    if row.get("level") not in ("undergraduate", "integrated_masters", "postgraduate", "diploma"):
        return None
    verdict = eligibility.evaluate_programme(
        academic,
        row.get("criteria"),
        rule_text=row.get("rule_text") or "",
        source_url=row.get("rule_source_url") or row.get("source_url") or "",
        academic_year=row.get("rule_year") or row.get("academic_year") or "",
    )
    return verdict


def _fit(row: dict, academic: dict) -> dict | None:
    return programme_ranking.score(academic, {
        "name": row.get("name", ""),
        "field": row.get("field", ""),
        "description": row.get("description", ""),
        "district": row.get("district", ""),
        "level": row.get("level", ""),
        "feeAmount": row.get("fee_amount"),
        "feePeriod": row.get("fee_period") or "",
        "durationMonths": row.get("duration_months"),
        "ruleVerified": bool(row.get("rule_verified_at")),
    })


def catalogue_snapshot(cur: Cursor, academic: dict, *, include_unpublished: bool = False) -> dict:
    institutions = repo.list_institutions(cur, include_unpublished=include_unpublished)
    programmes = repo.list_programmes(cur, include_unpublished=include_unpublished)
    sources = repo.list_sources(cur)
    records = [institution_record(row) for row in institutions]
    for row in programmes:
        records.append(programme_record(row, _assessment(row, academic), _fit(row, academic)))
    if include_unpublished:
        records.extend(source_record(row) for row in sources)
    return {
        "records": records,
        "districts": sorted({r["district"] for r in institutions if r["district"]}),
        "fields": sorted({r["field"] for r in programmes if r["field"]}),
        "academic": academic,
    }


def recommendations(cur: Cursor, academic: dict, *, limit: int = 50) -> dict:
    """Eligible programmes ranked by preference; unknown verdicts listed apart."""
    programmes = repo.list_programmes(cur, limit=500)
    eligible, unknown = [], []
    for row in programmes:
        verdict = _assessment(row, academic)
        if verdict is None:
            continue
        fit = _fit(row, academic)
        entry = programme_record(row, verdict, fit)
        if verdict["status"] == eligibility.ELIGIBLE:
            eligible.append(entry)
        elif verdict["status"] == eligibility.UNKNOWN:
            unknown.append(entry)
    eligible.sort(key=lambda item: -float(item["fit"]["score"]))
    unknown.sort(key=lambda item: -float(item["fit"]["score"]))
    return {
        "eligible": eligible[:limit],
        "needsInformation": unknown[:limit],
        "explanation": (
            "Eligibility is decided only from published requirements. Rankings consider "
            "your stated interest, location, budget, target level and how well the rule is sourced."
        ),
    }
