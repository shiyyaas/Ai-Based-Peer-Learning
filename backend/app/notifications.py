"""Outgoing email: enqueue with the request, then deliver off the request path.

Every message is written to ``public.email_outbox`` inside the caller's
transaction, so a mail cannot be lost when a request rolls back and no link is
handed out before the row that backs it commits. Delivery runs on a background
thread (or from ``scripts/flush_email.py``), because an unreachable SMTP host
must never hold a request open. Without SMTP the rows simply stay queued, which
is what development and the demo rely on.
"""

from __future__ import annotations

import contextlib
import logging
import queue
import smtplib
import threading
from email.message import EmailMessage

from psycopg import Cursor

from app.config import Settings
from app.db import Database

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5

# At most one flush is ever pending: a job drains the whole queue, so requests
# that arrive while it runs only need to know that a drain is already coming.
_jobs: queue.Queue = queue.Queue(maxsize=1)
_worker: threading.Thread | None = None
_worker_lock = threading.Lock()


def enqueue(cur: Cursor, recipient: str, subject: str, body: str) -> str:
    cur.execute(
        "insert into public.email_outbox (recipient, subject, body) "
        "values (%s, %s, %s) returning id",
        (recipient, subject, body),
    )
    return str(cur.fetchone()["id"])


def configured(settings: Settings) -> bool:
    return bool(settings.smtp_host)


def send(settings: Settings, recipient: str, subject: str, body: str) -> None:
    """Deliver one message, raising on any transport failure."""
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as client:
        if settings.smtp_starttls:
            client.starttls()
        if settings.smtp_username:
            client.login(settings.smtp_username, settings.smtp_password)
        client.send_message(message)


def deliver(cur: Cursor, settings: Settings, outbox_id: str, recipient: str,
            subject: str, body: str) -> bool:
    """Try to deliver a queued message and record the outcome.

    Returns True when the message was sent. Failures are stored rather than
    raised: registration must not fail because the mail server is down, and the
    row stays available for a retry.
    """
    if not configured(settings):
        return False
    try:
        send(settings, recipient, subject, body)
    except Exception as exc:  # transport errors are recorded, not propagated
        log.warning("email delivery failed for %s: %s", outbox_id, exc)
        cur.execute(
            "update public.email_outbox set attempts = attempts + 1, last_error = %s "
            "where id = %s",
            (str(exc)[:500], outbox_id),
        )
        return False
    cur.execute("update public.email_outbox set sent_at = now(), attempts = attempts + 1 "
                "where id = %s", (outbox_id,))
    return True


def pending(cur: Cursor, limit: int = 50) -> list[dict]:
    # SKIP LOCKED lets a cron run and a request-level flush work side by side
    # without either sending the same message twice.
    cur.execute(
        "select id, recipient, subject, body from public.email_outbox "
        "where sent_at is null and attempts < %s order by created_at limit %s "
        "for update skip locked",
        (MAX_ATTEMPTS, limit),
    )
    return cur.fetchall()


def flush(db: Database, settings: Settings, limit: int = 50) -> tuple[int, int]:
    """Deliver queued mail from a privileged session of its own."""
    if not configured(settings):
        return 0, 0
    sent = failed = 0
    with db.service() as cur:
        for row in pending(cur, limit):
            if deliver(cur, settings, str(row["id"]), row["recipient"],
                       row["subject"], row["body"]):
                sent += 1
            else:
                failed += 1
    return sent, failed


def _drain(db: Database, settings: Settings) -> None:
    try:
        while True:
            sent, failed = flush(db, settings)
            if sent == 0 or failed:
                # Nothing left, or the transport is failing: stop instead of
                # spinning against a dead SMTP host.
                break
    except Exception:  # a background drain must never kill the worker
        log.exception("mail flush failed")
    finally:
        _jobs.task_done()


def dispatch(db: Database, settings: Settings) -> None:
    """Start a background drain if one is not already queued.

    Called after a request commits, so the message it queued is visible. The
    request returns immediately: SMTP timeouts belong to the worker.
    """
    if not configured(settings):
        return
    global _worker
    with _worker_lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_work, name="mail-flush", daemon=True)
            _worker.start()
    with contextlib.suppress(queue.Full):
        _jobs.put_nowait((db, settings))


def _work() -> None:
    while True:
        db, settings = _jobs.get()
        _drain(db, settings)
