"""Reusable database helpers for the backend test-suite."""

from __future__ import annotations

import contextlib
import json
import os
from collections.abc import Iterator
from typing import Any

import psycopg
from psycopg.rows import dict_row

DEFAULT_URL = "postgresql://postgres@127.0.0.1:5433/campusbridge_test"


def database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_URL)


def connect(url: str | None = None, *, autocommit: bool = True) -> psycopg.Connection:
    return psycopg.connect(url or database_url(), autocommit=autocommit, row_factory=dict_row)


@contextlib.contextmanager
def as_profile(url: str | None = None, profile_id: str | None = None,
               role: str = "authenticated", commit: bool = False) -> Iterator[psycopg.Cursor]:
    """Open a transaction that pretends to be a signed-in student.

    This is exactly what PostgREST does for a Supabase client: switch to the
    `authenticated` role and publish the JWT claims through session settings.
    """
    conn = connect(url, autocommit=False)
    try:
        with conn.cursor() as cur:
            claims = {"role": role, "aud": "authenticated"}
            if profile_id:
                claims["sub"] = profile_id
            cur.execute("set local role " + role)
            cur.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))
            yield cur
        if commit:
            conn.commit()
        else:
            conn.rollback()
    finally:
        conn.close()


@contextlib.contextmanager
def as_anon(url: str | None = None) -> Iterator[psycopg.Cursor]:
    conn = connect(url, autocommit=False)
    try:
        with conn.cursor() as cur:
            cur.execute("set local role anon")
            cur.execute("select set_config('request.jwt.claims', '{\"role\":\"anon\"}', true)")
            yield cur
        conn.rollback()
    finally:
        conn.close()


def fetch(cur: psycopg.Cursor, sql: str, params: tuple[Any, ...] = ()) -> list[dict]:
    cur.execute(sql, params)
    return cur.fetchall()


def fetchone(cur: psycopg.Cursor, sql: str, params: tuple[Any, ...] = ()) -> dict | None:
    cur.execute(sql, params)
    return cur.fetchone()


def value(cur: psycopg.Cursor, sql: str, params: tuple[Any, ...] = ()) -> Any:
    cur.execute(sql, params)
    row = cur.fetchone()
    return next(iter(row.values())) if row else None


DATA_TABLES = [
    "moderation_actions",
    "reports",
    "messages",
    "conversation_members",
    "conversations",
    "connection_requests",
    "saved_programmes",
    "eligibility_rules",
    "verification_events",
    "programmes",
    "institutions",
    "data_sources",
    "audit_log",
    "auth_tokens",
    "refresh_tokens",
    "email_outbox",
    "blocks",
    "learning_goals",
    "profile_availability",
    "profile_skills",
    "profile_subjects",
    "student_academic",
    "profiles",
]


def truncate_all(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute("truncate " + ", ".join(f"public.{t}" for t in DATA_TABLES) + " restart identity cascade")
        cur.execute("truncate auth.users cascade")
