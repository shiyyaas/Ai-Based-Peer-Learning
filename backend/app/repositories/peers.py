"""SQL for peer discovery and connection requests."""

from __future__ import annotations

from psycopg import Cursor

from app.repositories.profiles import PROFILE_SELECT

CANDIDATE_SQL = (
    "select p.*, cr.id as connection_id, cr.status as connection_status, "
    "cr.sender_id as connection_sender "
    "from ("
    + PROFILE_SELECT
    + """) p
    left join lateral (
      select c.id, c.status, c.sender_id, c.created_at
      from public.connection_requests c
      where (c.sender_id = %(viewer)s and c.recipient_id = p.id)
         or (c.recipient_id = %(viewer)s and c.sender_id = p.id)
      order by c.created_at desc
      limit 1
    ) cr on true
    where p.id <> %(viewer)s
      and p.deleted_at is null
      and p.onboarding_complete
      and p.status = 'active'
      and p.role = 'student'
      and (
        %(query)s = ''
        or p.display_name ilike '%%' || %(query)s || '%%'
        or p.course ilike '%%' || %(query)s || '%%'
        or p.school ilike '%%' || %(query)s || '%%'
        or exists (
          select 1 from public.profile_subjects ps
          join public.subjects s on s.id = ps.subject_id
          where ps.profile_id = p.id
            and s.name ilike '%%' || %(query)s || '%%'
        )
      )
      and (
        %(subject)s = ''
        or exists (
          select 1 from public.profile_subjects ps
          join public.subjects s on s.id = ps.subject_id
          where ps.profile_id = p.id and lower(s.name) = lower(%(subject)s)
        )
      )
    and (
      %(after_name)s::text is null
      or (p.display_name, p.id) > (%(after_name)s::text, %(after_id)s::uuid)
    )
    order by p.display_name, p.id
    limit %(limit)s
    """
)


def candidates(cur: Cursor, viewer_id: str, *, query: str = "", subject: str = "",
               limit: int = 100, after: tuple[str, str] | None = None) -> list[dict]:
    """One keyset page of candidate profiles, ordered by name then id.

    Keyset rather than OFFSET: a profile renamed between two calls cannot shift
    the window, so ranking never sees a candidate twice or misses one.
    """
    cur.execute(CANDIDATE_SQL, {
        "viewer": viewer_id, "query": query.strip(), "subject": subject.strip(),
        "limit": limit,
        "after_name": after[0] if after else None,
        "after_id": after[1] if after else None,
    })
    return cur.fetchall()


def peer_row(cur: Cursor, viewer_id: str, peer_id: str) -> dict | None:
    cur.execute(
        "select p.*, cr.id as connection_id, cr.status as connection_status, "
        "cr.sender_id as connection_sender "
        "from ("
        + PROFILE_SELECT
        + """) p
        left join lateral (
          select c.id, c.status, c.sender_id
          from public.connection_requests c
          where (c.sender_id = %(viewer)s and c.recipient_id = p.id)
             or (c.recipient_id = %(viewer)s and c.sender_id = p.id)
          order by c.created_at desc limit 1
        ) cr on true
        where p.id = %(peer)s and p.id <> %(viewer)s and p.deleted_at is null
          and p.onboarding_complete and p.status = 'active' and p.role = 'student'
        """,
        {"viewer": viewer_id, "peer": peer_id},
    )
    return cur.fetchone()


def my_blocks(cur: Cursor, viewer_id: str) -> set[str]:
    cur.execute("select blocked_id from public.blocks where blocker_id = %s", (viewer_id,))
    return {str(r["blocked_id"]) for r in cur.fetchall()}


CONNECTION_SQL = """
select
  c.id, c.sender_id, c.recipient_id, c.subject, c.message, c.programme, c.status,
  c.created_at, c.responded_at, c.expires_at,
  peer.id as peer_id,
  coalesce(p.display_name, 'Student') as peer_name,
  p.avatar as peer_avatar, p.school as peer_school, p.course as peer_course
from public.connection_requests c
-- A participant keeps seeing the other student's card even after that student
-- hides their profile from discovery; peer_card() enforces that rule.
left join lateral (
  select case when c.sender_id = %(viewer)s then c.recipient_id else c.sender_id end as id
) peer on true
left join lateral (select * from public.peer_card(peer.id)) p on true
where (c.sender_id = %(viewer)s or c.recipient_id = %(viewer)s)
"""


def list_connections(cur: Cursor, viewer_id: str, status: str | None = None) -> list[dict]:
    sql = CONNECTION_SQL
    params: dict = {"viewer": viewer_id}
    if status:
        sql += " and c.status = %(status)s"
        params["status"] = status
    sql += " order by c.created_at desc limit 200"
    cur.execute(sql, params)
    return cur.fetchall()


def get_connection(cur: Cursor, conn_id: str, viewer_id: str) -> dict | None:
    cur.execute(CONNECTION_SQL + " and c.id = %(id)s", {"viewer": viewer_id, "id": conn_id})
    return cur.fetchone()


def find_live_connection(cur: Cursor, a: str, b: str) -> dict | None:
    cur.execute(
        "select * from public.connection_requests "
        "where status in ('pending', 'accepted') "
        "and ((sender_id = %s and recipient_id = %s) or (sender_id = %s and recipient_id = %s))",
        (a, b, b, a),
    )
    return cur.fetchone()


def create_connection(cur: Cursor, sender: str, recipient: str, subject: str,
                      message: str, programme: str = "") -> dict:
    cur.execute(
        """
        insert into public.connection_requests (sender_id, recipient_id, subject, message, programme)
        values (%s, %s, %s, %s, %s)
        returning *
        """,
        (sender, recipient, subject, message, programme),
    )
    return cur.fetchone()


def set_status(cur: Cursor, conn_id: str, status: str, *, from_status: str = "pending") -> bool:
    """Move a request along one transition, atomically.

    Returns False when the row was no longer in ``from_status`` (a concurrent
    accept, decline or the expiry job won the race), so the caller can report a
    conflict instead of overwriting the winner. The deadline is part of the
    predicate: an expired invitation can never be accepted.
    """
    cur.execute(
        "update public.connection_requests set status = %s::public.request_status "
        "where id = %s and status = %s::public.request_status "
        "and (status <> 'pending' or expires_at > now())",
        (status, conn_id, from_status),
    )
    return cur.rowcount == 1


def peer_can_be_contacted(cur: Cursor, viewer_id: str, peer_id: str) -> bool:
    cur.execute("select public.can_view_profile(%s) as visible, public.are_blocked(%s, %s) as blocked",
                (peer_id, viewer_id, peer_id))
    row = cur.fetchone()
    return bool(row["visible"]) and not row["blocked"]


def my_connections_accepted(cur: Cursor, viewer_id: str) -> list[dict]:
    cur.execute(
        "select id, sender_id, recipient_id from public.connection_requests "
        "where status = 'accepted' and (sender_id = %s or recipient_id = %s)",
        (viewer_id, viewer_id),
    )
    return cur.fetchall()
