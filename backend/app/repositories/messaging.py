"""SQL for conversations, messages and read state."""

from __future__ import annotations

from psycopg import Cursor

CONVERSATION_SQL = """
select
  conv.id, conv.request_id, conv.created_at, conv.last_message_at,
  other.profile_id as peer_id,
  p.display_name as peer_name, p.avatar as peer_avatar, p.course as peer_course,
  me.last_read_at,
  last.body as last_body, last.created_at as last_at, last.sender_id as last_sender,
  coalesce(unread.n, 0) as unread
from public.conversations conv
join public.conversation_members me
  on me.conversation_id = conv.id and me.profile_id = %(viewer)s
join public.conversation_members other
  on other.conversation_id = conv.id and other.profile_id <> %(viewer)s
left join lateral (select * from public.peer_card(other.profile_id)) p on true
left join lateral (
  select m.body, m.created_at, m.sender_id
  from public.messages m
  where m.conversation_id = conv.id and m.deleted_at is null
  order by m.created_at desc limit 1
) last on true
left join lateral (
  select count(*) as n from public.messages m
  where m.conversation_id = conv.id and m.sender_id <> %(viewer)s
    and (me.last_read_at is null or m.created_at > me.last_read_at)
) unread on true
order by coalesce(conv.last_message_at, conv.created_at) desc
"""


def list_conversations(cur: Cursor, viewer_id: str) -> list[dict]:
    cur.execute(CONVERSATION_SQL, {"viewer": viewer_id})
    return cur.fetchall()


def get_conversation(cur: Cursor, viewer_id: str, conversation_id: str) -> dict | None:
    sql = CONVERSATION_SQL.replace(
        "order by coalesce(conv.last_message_at, conv.created_at) desc", ""
    )
    cur.execute(sql + " where conv.id = %(conversation)s",
                {"viewer": viewer_id, "conversation": conversation_id})
    return cur.fetchone()


def conversation_by_request(cur: Cursor, request_id: str) -> dict | None:
    cur.execute("select * from public.conversations where request_id = %s", (request_id,))
    return cur.fetchone()


MESSAGE_SQL = """
select m.id, m.conversation_id, m.sender_id, m.body, m.created_at, m.deleted_at,
       p.display_name as sender_name, p.avatar as sender_avatar
from public.messages m
left join lateral (select * from public.peer_card(m.sender_id)) p on true
where m.conversation_id = %(conversation)s and m.deleted_at is null
"""


def list_messages(cur: Cursor, conversation_id: str, *, limit: int = 100,
                  before: str | None = None, before_id: str | None = None) -> list[dict]:
    sql = MESSAGE_SQL
    params: dict = {"conversation": conversation_id, "limit": limit}
    if before and before_id:
        # Row-wise comparison keeps messages that share the boundary timestamp
        # from being skipped between pages.
        sql += " and (m.created_at, m.id) < (%(before)s, %(before_id)s)"
        params["before"] = before
        params["before_id"] = before_id
    elif before:
        sql += " and m.created_at < %(before)s"
        params["before"] = before
    sql += " order by m.created_at desc, m.id desc limit %(limit)s"
    cur.execute(sql, params)
    return list(reversed(cur.fetchall()))


def create_message(cur: Cursor, conversation_id: str, sender_id: str, body: str,
                   client_id: str | None = None) -> dict:
    cur.execute(
        """
        insert into public.messages (conversation_id, sender_id, body, client_id)
        values (%s, %s, %s, %s)
        on conflict (conversation_id, client_id) where client_id is not null do nothing
        returning id, conversation_id, sender_id, body, created_at
        """,
        (conversation_id, sender_id, body, client_id),
    )
    row = cur.fetchone()
    if row is None and client_id:
        cur.execute(
            "select id, conversation_id, sender_id, body, created_at from public.messages "
            "where conversation_id = %s and client_id = %s",
            (conversation_id, client_id),
        )
        row = cur.fetchone()
    return row


def mark_read(cur: Cursor, conversation_id: str, viewer_id: str) -> None:
    cur.execute(
        "update public.conversation_members set last_read_at = now() "
        "where conversation_id = %s and profile_id = %s",
        (conversation_id, viewer_id),
    )


def member_ids(cur: Cursor, conversation_id: str) -> list[str]:
    cur.execute("select profile_id from public.conversation_members where conversation_id = %s",
                (conversation_id,))
    return [str(r["profile_id"]) for r in cur.fetchall()]


def unread_total(cur: Cursor, viewer_id: str) -> int:
    cur.execute(
        """
        select coalesce(sum(unread.n), 0)::int as total
        from public.conversation_members me
        join lateral (
          select count(*) as n from public.messages m
          where m.conversation_id = me.conversation_id
            and m.sender_id <> me.profile_id
            and (me.last_read_at is null or m.created_at > me.last_read_at)
        ) unread on true
        where me.profile_id = %s
        """,
        (viewer_id,),
    )
    return cur.fetchone()["total"]
