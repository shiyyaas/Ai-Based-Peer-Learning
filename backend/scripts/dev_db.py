"""Create, migrate and seed the CampusBridge database.

Usage (local development):

    python -m scripts.dev_db --reset          # drop, create, migrate, seed
    python -m scripts.dev_db --migrate        # apply pending migrations only

The script applies ``supabase/local/auth_shim.sql`` first when the target is a
plain PostgreSQL server (detected by the absence of the ``auth`` schema). On a
hosted Supabase database the shim is skipped because Auth owns that schema.

Migrations are the single source of truth: every ``.sql`` file in
``supabase/migrations`` is applied in filename order inside its own
transaction, and applied versions are recorded in ``public.schema_migrations``.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "supabase" / "migrations"
LOCAL_SHIM = ROOT / "supabase" / "local" / "auth_shim.sql"
SEED = ROOT / "supabase" / "seed"

TRACKING_TABLE = """
create table if not exists public.schema_migrations (
  version text primary key,
  checksum text not null,
  applied_at timestamptz not null default now()
)
"""


def admin_url() -> str:
    return os.environ.get("DATABASE_URL", "postgresql://postgres@127.0.0.1:5433/campusbridge")


def with_database(url: str, name: str) -> str:
    """Swap the database path, keeping host, port and query parameters."""
    base, _, tail = url.rpartition("/")
    _, separator, query = tail.partition("?")
    return f"{base}/{name}{separator}{query}"


def connect(url: str, autocommit: bool = True) -> psycopg.Connection:
    return psycopg.connect(url, autocommit=autocommit)


def ensure_database(url: str, reset: bool) -> None:
    name = url.rsplit("/", 1)[-1].split("?")[0]
    admin = with_database(url, "postgres")
    with connect(admin) as conn, conn.cursor() as cur:
        cur.execute("select 1 from pg_database where datname = %s", (name,))
        exists = cur.fetchone() is not None
        if exists and reset:
            cur.execute(
                "select pg_terminate_backend(pid) from pg_stat_activity "
                "where datname = %s and pid <> pg_backend_pid()",
                (name,),
            )
            cur.execute(f'drop database "{name}"')
            exists = False
        if not exists:
            cur.execute(f'create database "{name}"')
            print(f"created database {name}")


def schema_exists(url: str, schema: str) -> bool:
    with connect(url) as conn, conn.cursor() as cur:
        cur.execute("select 1 from information_schema.schemata where schema_name = %s", (schema,))
        return cur.fetchone() is not None


def apply_sql(conn: psycopg.Connection, sql: str, label: str) -> None:
    with conn.cursor() as cur:
        cur.execute(sql)
    print(f"applied {label}")


def migrate(url: str) -> None:
    files = sorted(MIGRATIONS.glob("*.sql"))
    if not files:
        raise SystemExit("no migrations found")
    with connect(url, autocommit=False) as conn:
        with conn.cursor() as cur:
            cur.execute(TRACKING_TABLE)
        conn.commit()

    if not schema_exists(url, "auth"):
        apply_sql(connect(url), LOCAL_SHIM.read_text(), "auth shim (local)")
    else:
        print("auth schema present: assuming Supabase, skipping shim")

    with connect(url, autocommit=False) as conn, conn.cursor() as cur:
        cur.execute("select version, checksum from public.schema_migrations")
        applied = dict(cur.fetchall())
        for path in files:
            version = path.name
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            if applied.get(version) == checksum:
                continue
            if version in applied:
                raise SystemExit(f"{version} changed after being applied; add a new migration instead")
            cur.execute(path.read_text())
            cur.execute(
                "insert into public.schema_migrations (version, checksum) values (%s, %s)",
                (version, checksum),
            )
            conn.commit()
            print(f"applied {version}")


def seed(url: str, include_demo: bool) -> None:
    files = sorted(SEED.glob("*.sql"))
    with connect(url, autocommit=False) as conn, conn.cursor() as cur:
        for path in files:
            if "demo" in path.name and not include_demo:
                continue
            cur.execute(path.read_text())
            conn.commit()
            print(f"seeded {path.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=admin_url(), help="target DATABASE_URL")
    parser.add_argument("--reset", action="store_true", help="drop and recreate the database")
    parser.add_argument("--migrate", action="store_true", help="apply migrations only")
    parser.add_argument("--seed", action="store_true", help="apply supabase/seed/*.sql")
    parser.add_argument("--demo", action="store_true", help="include demo students when seeding")
    parser.add_argument("--no-seed", action="store_true", help="skip seeding on --reset")
    args = parser.parse_args()

    ensure_database(args.url, args.reset)
    migrate(args.url)
    if args.seed or (args.reset and not args.no_seed):
        seed(args.url, args.demo)
    with connect(args.url) as conn, conn.cursor() as cur:
        cur.execute("select count(*) from public.schema_migrations")
        print(f"schema_migrations: {cur.fetchone()[0]} applied")
    print("database ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
