"""SQL for the higher-education catalogue and its provenance."""

from __future__ import annotations

from psycopg import Cursor
from psycopg.types.json import Jsonb


def _jsonb(value: object) -> Jsonb:
    return value if isinstance(value, Jsonb) else Jsonb(value)


INSTITUTION_SELECT = """
select i.*, s.title as source_title, s.url as source_url, s.publisher as source_publisher,
       s.academic_year as source_year
from public.institutions i
left join public.data_sources s on s.id = i.source_id
"""

PROGRAMME_SELECT = """
select pr.*, i.name as institution_name, i.district, i.state, i.type as institution_type,
       i.website as institution_website, i.affiliation, i.status as institution_status,
       s.title as source_title, s.url as source_url, s.publisher as source_publisher,
       r.id as rule_id, r.criteria, r.rule_text, r.qualification_label, r.required_subjects,
       r.min_marks, r.entrance_exam, r.academic_year as rule_year, r.verified_at as rule_verified_at,
       rs.url as rule_source_url, rs.title as rule_source_title
from public.programmes pr
join public.institutions i on i.id = pr.institution_id
left join public.data_sources s on s.id = pr.source_id
-- Exactly one rule per programme: the one for the programme's own academic
-- year, otherwise the most recently verified one. A plain join would return
-- the programme once per historical rule.
left join lateral (
  select er.*
  from public.eligibility_rules er
  where er.programme_id = pr.id
  order by (er.academic_year = pr.academic_year) desc,
           er.verified_at desc nulls last,
           er.academic_year desc
  limit 1
) r on true
left join public.data_sources rs on rs.id = r.source_id
"""


def list_institutions(cur: Cursor, *, query: str = "", district: str = "", kind: str = "",
                      include_unpublished: bool = False, limit: int = 300) -> list[dict]:
    sql = INSTITUTION_SELECT + " where 1 = 1"
    params: dict = {"limit": limit}
    if not include_unpublished:
        sql += " and i.status = 'verified' and i.archived_at is null"
    if query:
        sql += " and i.name ilike '%%' || %(query)s || '%%'"
        params["query"] = query
    if district:
        sql += " and i.district = %(district)s"
        params["district"] = district
    if kind:
        sql += " and i.type = %(kind)s::public.institution_type"
        params["kind"] = kind
    sql += " order by i.name limit %(limit)s"
    cur.execute(sql, params)
    return cur.fetchall()


def get_institution(cur: Cursor, institution_id: str) -> dict | None:
    cur.execute(INSTITUTION_SELECT + " where i.id = %s", (institution_id,))
    return cur.fetchone()


def list_programmes(cur: Cursor, *, query: str = "", district: str = "", level: str = "",
                    field: str = "", institution: str = "", max_fee: float | None = None,
                    include_unpublished: bool = False, limit: int = 300) -> list[dict]:
    sql = PROGRAMME_SELECT + " where 1 = 1"
    params: dict = {"limit": limit}
    if not include_unpublished:
        sql += (" and pr.status = 'verified' and pr.archived_at is null"
                " and i.status = 'verified' and i.archived_at is null")
    if query:
        sql += " and (pr.name ilike '%%' || %(query)s || '%%' or i.name ilike '%%' || %(query)s || '%%')"
        params["query"] = query
    if district:
        sql += " and i.district = %(district)s"
        params["district"] = district
    if level:
        sql += " and pr.level = %(level)s::public.programme_level"
        params["level"] = level
    if field:
        sql += " and pr.field = %(field)s"
        params["field"] = field
    if institution:
        sql += " and pr.institution_id = %(institution)s"
        params["institution"] = institution
    if max_fee is not None:
        sql += " and (pr.fee_amount is null or pr.fee_amount <= %(max_fee)s)"
        params["max_fee"] = max_fee
    sql += " order by i.name, pr.name limit %(limit)s"
    cur.execute(sql, params)
    return cur.fetchall()


def get_programme(cur: Cursor, programme_id: str) -> dict | None:
    cur.execute(PROGRAMME_SELECT + " where pr.id = %s", (programme_id,))
    return cur.fetchone()


def list_programmes_by_ids(cur: Cursor, ids: list[str]) -> list[dict]:
    if not ids:
        return []
    cur.execute(PROGRAMME_SELECT + " where pr.id = any(%s)", (ids,))
    return cur.fetchall()


def districts(cur: Cursor) -> list[str]:
    cur.execute(
        "select distinct district from public.institutions where status = 'verified' order by district"
    )
    return [r["district"] for r in cur.fetchall()]


def fields(cur: Cursor) -> list[str]:
    cur.execute("select distinct field from public.programmes where field <> '' order by field")
    return [r["field"] for r in cur.fetchall()]


def create_institution(cur: Cursor, values: dict) -> dict:
    cur.execute(
        """
        insert into public.institutions
          (name, short_name, type, district, state, website, affiliation, established_year,
           description, status, source_id, academic_year, verified_at, expires_at, created_by)
        values
          (%(name)s, %(short_name)s, %(type)s, %(district)s, %(state)s, %(website)s,
           %(affiliation)s, %(established_year)s, %(description)s, %(status)s, %(source_id)s,
           %(academic_year)s, %(verified_at)s, %(expires_at)s, %(created_by)s)
        returning *
        """,
        values,
    )
    return cur.fetchone()


def update_institution(cur: Cursor, institution_id: str, values: dict) -> dict:
    assignments = ", ".join(f"{key} = %({key})s" for key in values)
    cur.execute(
        f"update public.institutions set {assignments} where id = %(id)s returning *",
        {**values, "id": institution_id},
    )
    return cur.fetchone()


def create_programme(cur: Cursor, values: dict) -> dict:
    cur.execute(
        """
        insert into public.programmes
          (institution_id, name, level, field, duration_months, mode, fee_amount, fee_period,
           fee_notes, seats, description, status, source_id, academic_year, verified_at,
           expires_at, created_by)
        values
          (%(institution_id)s, %(name)s, %(level)s, %(field)s, %(duration_months)s, %(mode)s,
           %(fee_amount)s, %(fee_period)s, %(fee_notes)s, %(seats)s, %(description)s,
           %(status)s, %(source_id)s, %(academic_year)s, %(verified_at)s, %(expires_at)s,
           %(created_by)s)
        returning *
        """,
        values,
    )
    return cur.fetchone()


def update_programme(cur: Cursor, programme_id: str, values: dict) -> dict:
    assignments = ", ".join(f"{key} = %({key})s" for key in values)
    cur.execute(
        f"update public.programmes set {assignments} where id = %(id)s returning *",
        {**values, "id": programme_id},
    )
    return cur.fetchone()


def mark_rule_verified(cur: Cursor, programme_id: str, academic_year: str) -> None:
    cur.execute(
        """
        update public.eligibility_rules set verified_at = now()
        where programme_id = %s and academic_year = %s
        """,
        (programme_id, academic_year),
    )


def upsert_rule(cur: Cursor, programme_id: str, values: dict) -> dict:
    cur.execute(
        """
        insert into public.eligibility_rules
          (programme_id, academic_year, criteria, rule_text, qualification_label,
           required_subjects, min_marks, entrance_exam, source_id, verified_at)
        values
          (%(programme_id)s, %(academic_year)s, %(criteria)s, %(rule_text)s,
           %(qualification_label)s, %(required_subjects)s, %(min_marks)s, %(entrance_exam)s,
           %(source_id)s, %(verified_at)s)
        on conflict (programme_id, academic_year) do update set
          criteria = excluded.criteria,
          rule_text = excluded.rule_text,
          qualification_label = excluded.qualification_label,
          required_subjects = excluded.required_subjects,
          min_marks = excluded.min_marks,
          entrance_exam = excluded.entrance_exam,
          source_id = excluded.source_id,
          verified_at = excluded.verified_at
        returning *
        """,
        {**values, "programme_id": programme_id, "criteria": _jsonb(values["criteria"])},
    )
    return cur.fetchone()


def list_sources(cur: Cursor) -> list[dict]:
    cur.execute("select * from public.data_sources order by created_at desc")
    return cur.fetchall()


def create_source(cur: Cursor, values: dict) -> dict:
    cur.execute(
        """
        insert into public.data_sources
          (title, publisher, url, edition, academic_year, retrieved_at, sha256, licence_note, is_official)
        values (%(title)s, %(publisher)s, %(url)s, %(edition)s, %(academic_year)s,
                coalesce(%(retrieved_at)s, current_date), %(sha256)s, %(licence_note)s, %(is_official)s)
        on conflict (publisher, title, academic_year) do update set
          url = excluded.url, edition = excluded.edition, retrieved_at = excluded.retrieved_at,
          sha256 = excluded.sha256, licence_note = excluded.licence_note
        returning *
        """,
        values,
    )
    return cur.fetchone()


def verification_events(cur: Cursor, entity: str, entity_id: str) -> list[dict]:
    cur.execute(
        "select * from public.verification_events where entity = %s::public.verification_entity "
        "and entity_id = %s order by created_at desc",
        (entity, entity_id),
    )
    return cur.fetchall()


def add_verification_event(cur: Cursor, *, entity: str, entity_id: str, status: str,
                           notes: str, source_id: str | None, actor_id: str) -> dict:
    cur.execute(
        """
        insert into public.verification_events (entity, entity_id, status, notes, source_id, actor_id)
        values (%s::public.verification_entity, %s, %s::public.record_status, %s, %s, %s)
        returning *
        """,
        (entity, entity_id, status, notes, source_id, actor_id),
    )
    return cur.fetchone()


def programme_owner(cur: Cursor, programme_id: str) -> dict | None:
    cur.execute(
        "select pr.id, pr.status, pr.institution_id, i.status as institution_status "
        "from public.programmes pr join public.institutions i on i.id = pr.institution_id "
        "where pr.id = %s",
        (programme_id,),
    )
    return cur.fetchone()
