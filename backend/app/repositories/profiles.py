"""SQL access for profiles, academic background and learning preferences."""

from __future__ import annotations

from psycopg import Cursor
from psycopg.types.json import Jsonb

PROFILE_SELECT = """
select
  p.id, p.display_name, p.role, p.status, p.school, p.course, p.year_of_study,
  p.bio, p.avatar, p.language, p.preferred_slot, p.preferred_format, p.visibility,
  p.onboarding_complete, p.deleted_at, p.created_at, p.updated_at,
  coalesce((
    select json_agg(json_build_object('name', s.name, 'role', ps.role, 'level', ps.level)
                    order by s.name)
    from public.profile_subjects ps
    join public.subjects s on s.id = ps.subject_id
    where ps.profile_id = p.id
  ), '[]'::json) as subjects,
  coalesce((
    select json_agg(json_build_object('name', sk.name, 'level', sk.level) order by sk.name)
    from public.profile_skills sk where sk.profile_id = p.id
  ), '[]'::json) as skills,
  coalesce((
    select json_agg(sl.label order by sl.sort_order)
    from public.profile_availability pa
    join public.availability_slots sl on sl.id = pa.slot_id
    where pa.profile_id = p.id
  ), '[]'::json) as availability,
  coalesce((
    select json_agg(g.goal order by g.created_at) from public.learning_goals g
    where g.profile_id = p.id
  ), '[]'::json) as goals,
  coalesce((
    select json_agg(sp.programme_id order by sp.position, sp.created_at)
    from public.saved_programmes sp where sp.profile_id = p.id
  ), '[]'::json) as saved,
  coalesce(public.blocked_peers(p.id), '[]'::jsonb) as blocked,
  -- `email` is not readable through the profiles table (column privileges are
  -- revoked for the authenticated role); the helpers decide who may see it.
  case when p.id = public.current_profile_id() then public.own_email()
       else public.admin_email(p.id) end as email
from public.profiles p
"""


def get_identity(cur: Cursor, profile_id: str) -> dict | None:
    cur.execute("select id, email, role, status, deleted_at from public.profiles where id = %s",
                (profile_id,))
    return cur.fetchone()


def get_profile(cur: Cursor, profile_id: str) -> dict | None:
    cur.execute(PROFILE_SELECT + " where p.id = %s and p.deleted_at is null", (profile_id,))
    return cur.fetchone()


def get_profile_by_email(cur: Cursor, email: str) -> dict | None:
    cur.execute(PROFILE_SELECT + " where lower(p.email) = lower(%s) and p.deleted_at is null", (email,))
    return cur.fetchone()


def list_profiles(cur: Cursor, *, exclude: str, limit: int, offset: int = 0) -> list[dict]:
    """Every profile the caller is allowed to see, minus themselves.

    RLS applies here: the query returns only rows the policy permits, which is
    what makes peer discovery safe even though the API is a single service.
    """
    cur.execute(
        PROFILE_SELECT
        + """
        where p.id <> %s and p.deleted_at is null and p.onboarding_complete
        order by p.display_name
        limit %s offset %s
        """,
        (exclude, limit, offset),
    )
    return cur.fetchall()


def get_academic(cur: Cursor, profile_id: str) -> dict | None:
    cur.execute("select * from public.student_academic where profile_id = %s", (profile_id,))
    return cur.fetchone()


def upsert_academic(cur: Cursor, profile_id: str, values: dict) -> dict:
    cur.execute(
        """
        insert into public.student_academic
          (profile_id, qualification, stream, marks, subjects, exam, level, course_interest,
           district, budget, institution_type)
        values (%(profile_id)s, %(qualification)s, %(stream)s, %(marks)s, %(subjects)s, %(exam)s,
                %(level)s, %(course_interest)s, %(district)s, %(budget)s, %(institution_type)s)
        on conflict (profile_id) do update set
          qualification = excluded.qualification,
          stream = excluded.stream,
          marks = excluded.marks,
          subjects = excluded.subjects,
          exam = excluded.exam,
          level = excluded.level,
          course_interest = excluded.course_interest,
          district = excluded.district,
          budget = excluded.budget,
          institution_type = excluded.institution_type
        returning *
        """,
        {"profile_id": profile_id, **values},
    )
    return cur.fetchone()


def update_profile(cur: Cursor, profile_id: str, values: dict) -> dict | None:
    if not values:
        return get_profile(cur, profile_id)
    assignments = ", ".join(f"{key} = %({key})s" for key in values)
    cur.execute(
        f"update public.profiles set {assignments} where id = %(profile_id)s",
        {**values, "profile_id": profile_id},
    )
    return get_profile(cur, profile_id)


def replace_subjects(cur: Cursor, profile_id: str, entries: list[dict]) -> None:
    cur.execute("delete from public.profile_subjects where profile_id = %s", (profile_id,))
    for entry in entries:
        cur.execute(
            """
            insert into public.profile_subjects (profile_id, subject_id, role, level)
            select %s, id, %s, %s from public.subjects where lower(name) = lower(%s)
            on conflict do nothing
            """,
            (profile_id, entry["role"], entry["level"], entry["name"]),
        )


def replace_availability(cur: Cursor, profile_id: str, labels: list[str]) -> None:
    cur.execute("delete from public.profile_availability where profile_id = %s", (profile_id,))
    for label in labels:
        cur.execute(
            "insert into public.profile_availability (profile_id, slot_id) "
            "select %s, id from public.availability_slots where label = %s on conflict do nothing",
            (profile_id, label),
        )


def replace_skills(cur: Cursor, profile_id: str, skills: list[dict]) -> None:
    cur.execute("delete from public.profile_skills where profile_id = %s", (profile_id,))
    for skill in skills:
        cur.execute(
            "insert into public.profile_skills (profile_id, name, level) values (%s, %s, %s) "
            "on conflict do nothing",
            (profile_id, skill["name"], skill["level"]),
        )


def replace_goals(cur: Cursor, profile_id: str, goals: list[str]) -> None:
    cur.execute("delete from public.learning_goals where profile_id = %s", (profile_id,))
    for goal in goals:
        cur.execute("insert into public.learning_goals (profile_id, goal) values (%s, %s)",
                    (profile_id, goal))


def block(cur: Cursor, profile_id: str, blocked_id: str) -> None:
    cur.execute(
        "insert into public.blocks (blocker_id, blocked_id) values (%s, %s) on conflict do nothing",
        (profile_id, blocked_id),
    )


def unblock(cur: Cursor, profile_id: str, blocked_id: str) -> None:
    cur.execute("delete from public.blocks where blocker_id = %s and blocked_id = %s",
                (profile_id, blocked_id))


def list_saved(cur: Cursor, profile_id: str) -> list[str]:
    cur.execute(
        "select programme_id from public.saved_programmes where profile_id = %s "
        "order by position, created_at",
        (profile_id,),
    )
    return [str(r["programme_id"]) for r in cur.fetchall()]


def save_programme(cur: Cursor, profile_id: str, programme_id: str) -> None:
    cur.execute(
        """
        insert into public.saved_programmes (profile_id, programme_id, position)
        values (%s, %s, coalesce((select max(position) + 1 from public.saved_programmes
                                  where profile_id = %s), 0))
        on conflict (profile_id, programme_id) do nothing
        """,
        (profile_id, programme_id, profile_id),
    )


def reorder_saved(cur: Cursor, profile_id: str, ids: list[str]) -> None:
    cur.execute("delete from public.saved_programmes where profile_id = %s and not (programme_id = any(%s))",
                (profile_id, ids))
    for position, programme_id in enumerate(ids):
        cur.execute(
            "update public.saved_programmes set position = %s "
            "where profile_id = %s and programme_id = %s",
            (position, profile_id, programme_id),
        )


def subject_names(cur: Cursor) -> dict[str, int]:
    cur.execute("select id, name from public.subjects")
    return {r["name"].lower(): r["id"] for r in cur.fetchall()}


def subject_list(cur: Cursor) -> list[str]:
    cur.execute("select name from public.subjects order by name")
    return [row["name"] for row in cur.fetchall()]


def ensure_subject(cur: Cursor, name: str) -> int | None:
    cur.execute("select id from public.subjects where lower(name) = lower(%s)", (name,))
    row = cur.fetchone()
    return row["id"] if row else None


def count_active_students(cur: Cursor) -> int:
    cur.execute("select count(*) as n from public.profiles where role = 'student' and deleted_at is null")
    return cur.fetchone()["n"]


def set_avatar(cur: Cursor, profile_id: str, avatar: str | None) -> None:
    cur.execute("update public.profiles set avatar = %s where id = %s", (avatar, profile_id))


def jsonb(value: object) -> Jsonb:
    return Jsonb(value)
