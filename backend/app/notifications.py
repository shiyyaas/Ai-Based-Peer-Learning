"""Outgoing email: enqueue with the request, then deliver.

Every message is written to ``public.email_outbox`` inside the caller's
transaction, so a mail cannot be lost when a request rolls back. Delivery then
happens through SMTP when it is configured; without SMTP the row simply stays
queued, which is what development and the demo rely on.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from psycopg import Cursor

from app.config import Settings
from app.db import Database

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 5

# Set when a request queued mail, so the request can flush it once its
# transaction has committed. Sending inside the transaction would hand out a
# link whose auth_tokens row a later rollback deletes. A plain module flag is
# deliberate: FastAPI runs the two halves of a sync dependency in different
# threadpool context copies, so a ContextVar set while handling the request is
# invisible afterwards.
_queued = False


def mark_queued() -> None:
    global _queued
    _queued = True


def take_queued() -> bool:
    global _queued
    queued, _queued = _queued, False
    return queued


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
