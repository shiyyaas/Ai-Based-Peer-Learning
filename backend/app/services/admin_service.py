"""Catalogue administration: validation, writes, lifecycle and audit.

The editor in the admin UI posts one flat record (the same shape the catalogue
screens read). This service validates it, splits it across the relational
tables, records a verification event and writes an audit entry. Lifecycle is
explicit: a record must be submitted for review before it can be verified, and
verification requires a source, an HTTPS URL, an academic year and a future
expiry date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from psycopg import Cursor
from psycopg.types.json import Jsonb

from app.errors import forbidden, invalid, not_found
from app.repositories import admin as admin_repo
from app.repositories import catalogue as repo
from app.services import catalogue_service as view


def _https(url: str) -> bool:
    return url.startswith("https://") and "." in url[8:]


def _location(value: str) -> tuple[str, str]:
    parts = [p.strip() for p in (value or "").split(",") if p.strip()]
    if not parts:
        return "", "Kerala"
    return parts[0], parts[1] if len(parts) > 1 else "Kerala"


def _duration(value: str) -> int | None:
    digits = "".join(ch for ch in (value or "").split(" ")[0] if ch.isdigit())
    if not digits:
        return None
    number = int(digits)
    return number * 12 if "year" in (value or "").lower() else number


def _float(value: object) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", "").replace("₹", "").strip())
    except ValueError as exc:
        raise invalid("Enter a number where one is expected.") from exc


def _criteria(payload: dict) -> dict:
    if isinstance(payload.get("criteria"), dict) and payload["criteria"]:
        return payload["criteria"]
    criteria: dict = {}
    qualification = payload.get("qualification") or ""
    if qualification:
        key = key_from_label(qualification)
        if key:
            criteria["qualification"] = [key]
    subjects = [s.strip() for s in (payload.get("subjects") or "").split(",") if s.strip()]
    if subjects:
        criteria["subjects_all"] = subjects
    marks = _float(payload.get("marks"))
    if marks is not None:
        criteria["min_marks"] = marks
    exam = (payload.get("exam") or "").strip()
    if exam and exam.lower() not in ("none", "not required"):
        criteria["exam"] = {"name": exam}
    return criteria


QUALIFICATION_BY_KEY = {
    "higher_secondary": "Higher Secondary Certificate (10+2)",
    "a_levels": "A-Levels / Upper Secondary",
    "ib": "International Baccalaureate",
    "btec": "BTEC Level 3",
    "bachelors": "Bachelor's degree",
}


def key_from_label(label: str) -> str | None:
    from app.engines.eligibility import qualification_key

    return qualification_key(label)


def _source_id(cur: Cursor, payload: dict, actor: str) -> str | None:
    title = (payload.get("source") or "").strip()
    url = (payload.get("url") or "").strip()
    if not title or not _https(url):
        return None
    publisher = (payload.get("publisher") or payload.get("affiliation")
                 or payload.get("institution_name") or "CampusBridge catalogue").strip()
    row = repo.create_source(cur, {
        "title": title[:200], "publisher": publisher[:120], "url": url,
        "edition": payload.get("edition") or "", "academic_year": payload.get("year") or "",
        "retrieved_at": date.today(), "sha256": None,
        "licence_note": payload.get("licence_note") or "", "is_official": True,
    })
    return str(row["id"])


def validate(payload: dict, *, existing: dict | None, parent: dict | None) -> None:
    name = (payload.get("name") or "").strip()
    if not name:
        raise invalid("Enter a record name.")
    status = payload.get("status") or "Draft"
    if status in ("Draft", "Expired"):
        return
    if not (payload.get("source") or "").strip():
        raise invalid("Provide an information source before publication.")
    if not _https((payload.get("url") or "").strip()):
        raise invalid("The source URL must be an HTTPS address.")
    if not (payload.get("year") or "").strip():
        raise invalid("Provide the academic year.")
    expiry = payload.get("expiry") or ""
    if not expiry:
        raise invalid("Provide a verification expiry date.")
    if expiry < date.today().isoformat():
        raise invalid("The expiry date must be in the future.")
    if payload["kind"] == "Institutions":
        if not (payload.get("location") or "").strip():
            raise invalid("Enter a location.")
        if not _https((payload.get("website") or "").strip()):
            raise invalid("The institution website must be an HTTPS address.")
    if payload["kind"] == "Programmes and Offerings":
        if parent is None:
            raise invalid("Select an institution for this programme.")
        if status == "Verified" and parent["status"] != "verified":
            raise invalid("Verify the institution before publishing its programmes.")
        if not (payload.get("duration") or "").strip():
            raise invalid("Enter the programme duration.")
        if not [s for s in (payload.get("subjects") or "").split(",") if s.strip()]:
            raise invalid("List the required subjects.")
        if not (payload.get("qualification") or "").strip():
            raise invalid("Choose the accepted qualification.")
        if not (payload.get("level") or "").strip():
            raise invalid("Choose the study level.")
        marks = _float(payload.get("marks"))
        if marks is not None and not 0 <= marks <= 100:
            raise invalid("Minimum marks must be between 0 and 100.")
    # Verification is a reviewed transition, never a value that can be typed
    # into the save form. A new record must be created as Draft or Pending
    # Review and promoted through POST /admin/records/{id}/transition.
    if status == "Verified" and (existing is None or existing["status"] != "pending_review"):
        raise invalid("Submit the record for review before verifying it.")


def save_record(cur: Cursor, actor_id: str, payload: dict) -> dict:
    kind = payload.get("kind")
    if kind not in ("Institutions", "Programmes and Offerings", "Information Sources"):
        raise invalid("Unknown record type.")
    record_id = payload.get("id") or ""
    existing = None
    parent = None
    if record_id:
        existing = repo.get_institution(cur, record_id) if kind == "Institutions" else (
            repo.get_programme(cur, record_id) if kind == "Programmes and Offerings" else None
        )
        if existing is None:
            raise not_found("Record")
    if kind == "Programmes and Offerings":
        institution_id = payload.get("institution") or ""
        parent = repo.get_institution(cur, institution_id) if institution_id else None

    validate(payload, existing=existing, parent=parent)

    if kind == "Information Sources":
        raise invalid("Information sources are created from the source fields of a record.")

    status = view.STATUS_FROM_LABEL.get(payload.get("status") or "Draft", "draft")
    verified_at = existing.get("verified_at") if existing else None
    if status == "verified":
        verified_at = datetime.now()
    source_id = _source_id(cur, payload, actor_id)
    expiry = payload.get("expiry") or None
    district, state = _location(payload.get("location", ""))

    if kind == "Institutions":
        values = {
            "name": payload["name"].strip(),
            "short_name": (payload.get("short_name") or "")[:40],
            "type": view.INSTITUTION_TYPE_FROM_LABEL.get(payload.get("type") or "",
                                                        "affiliated_college"),
            "district": district or "Unknown",
            "state": state,
            "website": payload.get("website") or "",
            "affiliation": payload.get("affiliation") or "",
            "established_year": int(payload["established"]) if payload.get("established") else None,
            "description": payload.get("description") or "",
            "status": status,
            "source_id": source_id or (existing or {}).get("source_id"),
            "academic_year": payload.get("year") or "",
            "verified_at": verified_at,
            "expires_at": expiry,
            "created_by": actor_id,
        }
        row = repo.update_institution(cur, record_id, values) if existing else repo.create_institution(cur, values)
        entity = "institution"
    else:
        level = view.LEVEL_FROM_LABEL.get(payload.get("level") or "", "undergraduate")
        fee = _float(payload.get("fee"))
        values = {
            "institution_id": str(parent["id"]),
            "name": payload["name"].strip(),
            "level": level,
            "field": payload.get("field") or "",
            "duration_months": _duration(payload.get("duration", "")),
            "mode": payload.get("mode") or "full_time",
            "fee_amount": fee,
            "fee_period": payload.get("fee_period") or "per year",
            "fee_notes": payload.get("fee_notes") or "",
            "seats": int(payload["seats"]) if payload.get("seats") else None,
            "description": payload.get("description") or "",
            "status": status,
            "source_id": source_id or (existing or {}).get("source_id"),
            "academic_year": payload.get("year") or "",
            "verified_at": verified_at,
            "expires_at": expiry,
            "created_by": actor_id,
        }
        row = repo.update_programme(cur, record_id, values) if existing else repo.create_programme(cur, values)
        entity = "programme"
        rule = {
            "academic_year": payload.get("year") or "",
            "criteria": Jsonb(_criteria(payload)),
            "rule_text": payload.get("rule_text") or "",
            "qualification_label": payload.get("qualification") or "",
            "required_subjects": [s.strip() for s in (payload.get("subjects") or "").split(",")
                                  if s.strip()],
            "min_marks": _float(payload.get("marks")),
            "entrance_exam": (payload.get("exam") or "").strip(),
            "source_id": source_id or (existing or {}).get("source_id"),
            "verified_at": datetime.now() if status == "verified" else None,
        }
        if rule["academic_year"]:
            repo.upsert_rule(cur, str(row["id"]), rule)

    action = "record.updated" if existing else "record.created"
    cur.execute(
        "select public.record_audit(%s, %s, %s, %s, %s, %s)",
        (actor_id, action, entity, str(row["id"]),
         None if not existing else Jsonb(_audit_snapshot(existing)),
         Jsonb(_audit_snapshot(row))),
    )
    repo.add_verification_event(
        cur, entity=entity, entity_id=str(row["id"]), status=status,
        notes=f"Saved as {view.STATUS_LABELS.get(status, status)}", source_id=source_id,
        actor_id=actor_id,
    )
    return payload | {"id": str(row["id"]), "status": view.STATUS_LABELS[status]}


def _audit_snapshot(row: dict) -> dict:
    return {
        key: (value.isoformat() if isinstance(value, (datetime, date)) else str(value))
        for key, value in row.items()
        if key in ("name", "status", "district", "website", "academic_year", "expires_at")
    }


ACTION_LABELS = {
    "submit": "submitted for review",
    "verify": "verified",
    "expire": "expired",
    "archive": "archived",
    "reopen": "reopened",
}

TRANSITIONS = {
    "submit": "pending_review",
    "verify": "verified",
    "expire": "expired",
    "archive": "expired",
    "reopen": "draft",
}


def transition(cur: Cursor, actor_id: str, record_id: str, action: str, notes: str = "") -> dict:
    if action not in TRANSITIONS:
        raise invalid("Unknown transition.")
    row = repo.get_institution(cur, record_id)
    entity = "institution"
    if not row:
        row = repo.get_programme(cur, record_id)
        entity = "programme"
    if not row:
        raise not_found("Record")

    target = TRANSITIONS[action]
    current = row["status"]
    if action == "verify":
        if current != "pending_review":
            raise invalid("Only a record under review can be verified.")
        if not row.get("source_id"):
            raise invalid("Attach an information source before verifying.")
        if not row.get("expires_at") or row["expires_at"] < date.today():
            raise invalid("Set a future expiry date before verifying.")
        if entity == "programme":
            parent = repo.get_institution(cur, str(row["institution_id"]))
            if not parent or parent["status"] != "verified":
                raise invalid("Verify the institution before its programmes.")
            # Draft saves deliberately skip the publication checks, so they run
            # again here against what was actually stored.
            if not row.get("duration_months"):
                raise invalid("Enter the programme duration before verifying.")
            if not row.get("required_subjects"):
                raise invalid("List the required subjects before verifying.")
            if not row.get("qualification_label"):
                raise invalid("Choose the accepted qualification before verifying.")
    if action in ("submit", "verify") and current == "expired":
        raise invalid("Reopen the record before submitting it again.")

    values = {
        "status": target,
        "verified_at": datetime.now() if target == "verified" else row.get("verified_at"),
        "expires_at": row.get("expires_at"),
        "archived_at": (
            None if action == "reopen"
            else datetime.now() if action == "archive"
            else row.get("archived_at")
        ),
    }
    if action == "verify" and not values["expires_at"]:
        values["expires_at"] = date.today() + timedelta(days=365)
    table = "institutions" if entity == "institution" else "programmes"
    assignments = ", ".join(f"{key} = %({key})s" for key in values)
    cur.execute(f"update public.{table} set {assignments} where id = %(id)s",
                {**values, "id": record_id})
    if entity == "programme" and target == "verified":
        repo.mark_rule_verified(cur, record_id, row.get("academic_year") or "")
    repo.add_verification_event(cur, entity=entity, entity_id=record_id, status=target,
                                notes=notes or f"{action} by administrator",
                                source_id=row.get("source_id"), actor_id=actor_id)
    cur.execute("select public.record_audit(%s, %s, %s, %s, %s, %s)",
                (actor_id, f"record.{action}", entity, record_id,
                 Jsonb({"status": current}), Jsonb({"status": target, "notes": notes})))
    return {
        "id": record_id,
        "status": view.STATUS_LABELS[target],
        "message": f"Record {ACTION_LABELS[action]}.",
    }


def decide_report(cur: Cursor, actor_id: str, report_id: str, *, status: str, notes: str,
                  restrict: bool) -> dict:
    report = admin_repo.get_report(cur, report_id)
    if not report:
        raise not_found("Report")
    if actor_id in (str(report["reporter_id"]), str(report["reported_id"])):
        raise forbidden("A moderator cannot decide a report they are part of.")
    mapping = {"In Review": "in_review", "Resolved": "resolved", "Dismissed": "dismissed"}
    if status not in mapping:
        raise invalid("Choose a valid decision.")
    if len(notes.strip()) < 3:
        raise invalid("Add a short moderator note.")
    admin_repo.update_report(cur, report_id, status=mapping[status], notes=notes.strip())
    admin_repo.add_moderation_action(
        cur, report_id, actor_id,
        "resolve" if status == "Resolved" else "dismiss" if status == "Dismissed" else "note",
        notes.strip(),
    )
    if restrict:
        admin_repo.set_user_status(cur, str(report["reported_id"]), "restricted")
        admin_repo.add_moderation_action(cur, report_id, actor_id, "restrict",
                                         notes.strip() or "Account restricted")
    cur.execute("select public.record_audit(%s, %s, 'report', %s, %s, %s)",
                (actor_id, "report.decision", report_id,
                 Jsonb({"status": report["status"]}),
                 Jsonb({"status": mapping[status], "restrict": restrict, "notes": notes})))
    return {
        "message": "Moderation decision saved.",
        "status": status,
        "restricted": bool(restrict),
    }
