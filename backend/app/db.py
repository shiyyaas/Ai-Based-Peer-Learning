"""Database access.

Two kinds of session exist:

* ``Database.session(principal)`` opens a transaction, switches to the
  ``authenticated`` role and publishes the caller's JWT claims. Every query in
  that transaction is therefore filtered by the Row Level Security policies, so
  the API cannot accidentally read another student's rows.
* ``Database.service()`` uses the privileged role for authentication internals
  (creating Supabase users, one-time tokens, the outbox) where no end-user
  identity exists yet.

Connections come from a psycopg pool; a session always commits on clean exit
and rolls back on any exception.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Iterator

from psycopg import Connection, Cursor
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool


class Principal:
    """The authenticated caller, as far as the database needs to know."""

    __slots__ = ("id", "email", "role")

    def __init__(self, id: str, email: str, role: str) -> None:
        self.id = id
        self.email = email
        self.role = role

    def claims(self) -> dict:
        return {
            "sub": self.id,
            "email": self.email,
            "role": "authenticated",
            "aud": "authenticated",
            "app_role": self.role,
        }


class Database:
    def __init__(self, url: str, *, min_size: int = 1, max_size: int = 10) -> None:
        self._pool = ConnectionPool(
            url,
            min_size=min_size,
            max_size=max_size,
            open=False,
            kwargs={"row_factory": dict_row, "autocommit": False},
            timeout=10,
        )

    def open(self) -> None:
        self._pool.open(wait=True, timeout=15)

    def close(self) -> None:
        self._pool.close()

    @contextlib.contextmanager
    def service(self) -> Iterator[Cursor]:
        """Privileged session. Only for authentication internals."""
        with self._pool.connection() as conn:
            with conn.transaction():
                yield conn.cursor()

    @contextlib.contextmanager
    def session(self, principal: Principal | None) -> Iterator[Cursor]:
        """User-scoped session with RLS claims applied for the transaction."""
        with self._pool.connection() as conn:
            with conn.transaction():
                cur = conn.cursor()
                if principal is None:
                    cur.execute("set local role anon")
                    cur.execute("select set_config('request.jwt.claims', %s, true)",
                                (json.dumps({"role": "anon"}),))
                else:
                    cur.execute("set local role authenticated")
                    cur.execute("select set_config('request.jwt.claims', %s, true)",
                                (json.dumps(principal.claims()),))
                try:
                    yield cur
                finally:
                    cur.close()

    def ping(self) -> bool:
        with self._pool.connection() as conn:
            with conn.cursor() as cur:
                cur.execute("select 1")
                return cur.fetchone() is not None


def raw_connection(url: str) -> Connection:
    """A plain connection, used by scripts and tests."""
    return Connection.connect(url, row_factory=dict_row)
