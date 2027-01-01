"""SQL for administration, moderation and the audit trail."""

from __future__ import annotations

from psycopg import Cursor


def summary(cur: Cursor) -> dict:
    cur.execute(
        """
        select
          (select count(*) from public.profiles where role = 'student' and deleted_at is null) as students,
          (select count(*) from public.profiles where role = 'admin' and deleted_at is null) as admins,
          (select count(*) from public.profiles where status = 'restricted' and deleted_at is null) as restricted,
          (select count(*) from public.institutions where status = 'verified') as verified_institutions,
          (select count(*) from public.institutions where status = 'pending_review') as pending_institutions,
          (select count(*) from public.programmes where status = 'verified') as verified_programmes,
          (select count(*) from public.programmes where status = 'pending_review') as pending_programmes,
          (select count(*) from public.programmes
             where status = 'verified' and expires_at is not null and expires_at < current_date) as expired_programmes,
          (select count(*) from public.data_sources) as sources,
          (select count(*) from public.reports where status = 'pending') as pending_reports,
          (select count(*) from public.reports where status = 'in_review') as in_review_reports,
          (select count(*) from public.connection_requests where status = 'accepted') as accepted_connections,
          (select count(*) from public.messages where deleted_at is null) as messages
        """
    )
    return cur.fetchone()


def report_rows(cur: Cursor, status: str | None = None, query: str = "") -> list[dict]:
    sql = """
        select r.*,
               reporter.display_name as reporter_name, reporter.email as reporter_email,
               reported.display_name as reported_name, reported.email as reported_email,
               reported.status as reported_status,
               coalesce((
                 select json_agg(json_build_object(
                          'action', ma.action, 'notes', ma.notes,
                          'at', ma.created_at, 'admin', a.display_name)
                          order by ma.created_at)
                 from public.moderation_actions ma
                 left join public.profiles a on a.id = ma.admin_id
                 where ma.report_id = r.id
               ), '[]'::json) as actions
        from public.reports r
        join public.profiles reporter on reporter.id = r.reporter_id
        join public.profiles reported on reported.id = r.reported_id
        where 1 = 1
    """
    params: dict = {}
    if status:
        sql += " and r.status = %(status)s::public.report_status"
        params["status"] = status
    if query:
        sql += (" and (reporter.display_name ilike '%%' || %(query)s || '%%'"
                " or reported.display_name ilike '%%' || %(query)s || '%%'"
                " or r.category ilike '%%' || %(query)s || '%%')")
        params["query"] = query
    sql += " order by r.created_at desc limit 200"
    cur.execute(sql, params)
    return cur.fetchall()


def get_report(cur: Cursor, report_id: str) -> dict | None:
    cur.execute("select * from public.reports where id = %s", (report_id,))
    return cur.fetchone()


def update_report(cur: Cursor, report_id: str, *, status: str, notes: str) -> None:
    cur.execute(
        "update public.reports set status = %s::public.report_status, resolution_notes = %s, "
        "resolved_at = case when %s in ('resolved', 'dismissed') then now() else null end "
        "where id = %s",
        (status, notes, status, report_id),
    )


def add_moderation_action(cur: Cursor, report_id: str, admin_id: str, action: str,
                          notes: str) -> None:
    cur.execute(
        "insert into public.moderation_actions (report_id, admin_id, action, notes) "
        "values (%s, %s, %s::public.moderation_action_kind, %s)",
        (report_id, admin_id, action, notes),
    )


def set_user_status(cur: Cursor, profile_id: str, status: str) -> None:
    cur.execute("update public.profiles set status = %s::public.account_status where id = %s",
                (status, profile_id))


def users(cur: Cursor, query: str = "", limit: int = 100) -> list[dict]:
    sql = """
        select p.id, p.display_name, p.email, p.role, p.status, p.school, p.course,
               p.visibility, p.created_at, p.last_seen_at,
               (select count(*) from public.reports r where r.reported_id = p.id) as reports_against
        from public.profiles p
        where p.deleted_at is null
    """
    params: dict = {"limit": limit}
    if query:
        sql += " and (p.display_name ilike '%%' || %(query)s || '%%' or p.email ilike '%%' || %(query)s || '%%')"
        params["query"] = query
    sql += " order by p.created_at desc limit %(limit)s"
    cur.execute(sql, params)
    return cur.fetchall()


def audit_rows(cur: Cursor, limit: int = 100) -> list[dict]:
    cur.execute(
        "select * from public.audit_log order by created_at desc limit %s", (limit,)
    )
    return cur.fetchall()
