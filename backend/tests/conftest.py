"""Pytest fixtures: a migrated test database and a small seeded dataset.

The suite runs against a real PostgreSQL server. Point `TEST_DATABASE_URL` at
any database the current role may drop and recreate; the default matches the
local development server started by `scripts/dev_db.py`.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.security import hash_password  # noqa: E402

DEMO_PASSWORD = "DemoPass1"
DEMO_HASH = hash_password(DEMO_PASSWORD)

os.environ.setdefault("ENV", "test")
os.environ.setdefault("DEV_MODE", "true")
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-long-enough-0123456789")

from scripts import dev_db  # noqa: E402
from tests.support import connect, database_url, truncate_all  # noqa: E402


@pytest.fixture(scope="session")
def db_url() -> str:
    url = database_url()
    os.environ.setdefault("DATABASE_URL", url)
    dev_db.ensure_database(url, reset=True)
    dev_db.migrate(url)
    dev_db.seed(url, include_demo=False)
    return url


@pytest.fixture()
def seeded(db_url: str) -> dict:
    """Three students, one admin, a verified programme and a pending request."""
    conn = connect(db_url)
    truncate_all(conn)

    def add_user(email: str, name: str, **profile: object) -> str:
        uid = str(uuid.uuid4())
        with conn.cursor() as cur:
            cur.execute(
                "insert into auth.users (id, email, email_confirmed_at, encrypted_password, "
                "raw_user_meta_data) values (%s, %s, now(), %s, %s)",
                (uid, email, DEMO_HASH, Jsonb({"display_name": name})),
            )
            if profile:
                keys = ", ".join(f"{k} = %s" for k in profile)
                cur.execute(f"update public.profiles set {keys} where id = %s", (*profile.values(), uid))
        return uid

    alice = add_user("alice@example.test", "Alice Menon", school="St. Berchmans College",
                     course="BSc Computer Science", onboarding_complete=True,
                     visibility="all_students", bio="Third-year CS student")
    bob = add_user("bob@example.test", "Bob Nair", school="Mar Ivanios College",
                   course="BSc Mathematics", onboarding_complete=True,
                   visibility="all_students")
    carol = add_user("carol@example.test", "Carol Thomas", school="St. Berchmans College",
                     course="BSc Physics", onboarding_complete=True,
                     visibility="my_university")
    hidden = add_user("hidden@example.test", "Hidden Student", school="St. Berchmans College",
                      onboarding_complete=True, visibility="hidden")
    admin = add_user("admin@example.test", "Admin User", role="admin", onboarding_complete=True)

    with conn.cursor() as cur:
        # Subjects: Alice teaches Python, wants Data Structures; Bob the reverse.
        cur.execute("select id, name from public.subjects")
        subjects = {r["name"]: r["id"] for r in cur.fetchall()}
        cur.executemany(
            "insert into public.profile_subjects (profile_id, subject_id, role, level) "
            "values (%s, %s, %s, %s)",
            [
                (alice, subjects["Python Programming"], "teach", "advanced"),
                (alice, subjects["Data Structures"], "learn", "beginner"),
                (bob, subjects["Python Programming"], "learn", "beginner"),
                (bob, subjects["Data Structures"], "teach", "advanced"),
            ],
        )
        cur.execute(
            "insert into public.student_academic (profile_id, qualification, stream, marks, subjects) "
            "values (%s, %s, %s, %s, %s) on conflict (profile_id) do update set "
            "qualification = excluded.qualification, stream = excluded.stream, "
            "marks = excluded.marks, subjects = excluded.subjects",
            (alice, "Higher Secondary Certificate (10+2)", "Science & Mathematics", 88,
             "Mathematics, Computer Science, Physics"),
        )
        # Catalogue: one verified institution with a verified programme and rule,
        # plus a draft institution that must stay invisible.
        cur.execute(
            "insert into public.data_sources (title, publisher, url, academic_year) "
            "values ('UG CAP Prospectus 2026', 'Mahatma Gandhi University', "
            "'https://cap.mgu.ac.in/ugcap/docs/UG_Prospectus.pdf', '2026-27') returning id"
        )
        source = cur.fetchone()["id"]
        cur.execute(
            "insert into public.institutions (name, type, district, website, affiliation, status, "
            "source_id, academic_year, verified_at, expires_at) values "
            "('Test College', 'affiliated_college', 'Kottayam', 'https://example.edu', "
            "'Mahatma Gandhi University', 'verified', %s, '2026-27', now(), current_date + 200) returning id",
            (source,),
        )
        institution = cur.fetchone()["id"]
        cur.execute(
            "insert into public.programmes (institution_id, name, level, field, duration_months, "
            "fee_amount, status, source_id, academic_year, verified_at, expires_at) values "
            "(%s, 'BSc Computer Science', 'undergraduate', 'Computing', 36, 25000, 'verified', %s, "
            "'2026-27', now(), current_date + 200) returning id",
            (institution, source),
        )
        programme = cur.fetchone()["id"]
        cur.execute(
            "insert into public.eligibility_rules (programme_id, academic_year, criteria, rule_text, "
            "qualification_label, required_subjects, min_marks, source_id, verified_at) values "
            "(%s, '2026-27', %s, 'Pass in Higher Secondary with Mathematics and Physics', "
            "'Higher Secondary Certificate (10+2)', array['Mathematics','Physics'], 50, %s, now())",
            (programme, Jsonb({"qualification": ["higher_secondary"],
                              "subjects_all": ["Mathematics", "Physics"],
                              "min_marks": 50}), source),
        )
        cur.execute(
            "insert into public.institutions (name, type, district, website, status, academic_year) "
            "values ('Draft College', 'affiliated_college', 'Kochi', 'https://draft.example.edu', 'draft', '2026-27')"
        )
        cur.execute(
            "insert into public.connection_requests (sender_id, recipient_id, subject, message) "
            "values (%s, %s, 'Python Programming', 'Can you help me with recursion?') returning id",
            (alice, bob),
        )
        pending = cur.fetchone()["id"]

    yield {
        "url": db_url,
        "password": DEMO_PASSWORD,
        "alice": alice, "bob": bob, "carol": carol, "hidden": hidden, "admin": admin,
        "institution": institution, "programme": programme, "source": source, "request": pending,
    }
    truncate_all(conn)
    conn.close()


@pytest.fixture()
def client(seeded):
    """FastAPI test client wired to the seeded test database."""
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.deps import limiter

    os.environ["DATABASE_URL"] = seeded["url"]
    get_settings.cache_clear()
    limiter.reset()

    from app.main import create_app

    with TestClient(create_app(get_settings()), raise_server_exceptions=False) as test_client:
        limiter.reset()
        yield test_client


def login(client, email: str, password: str = DEMO_PASSWORD) -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}
