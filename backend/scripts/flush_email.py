"""Retry queued CampusBridge email.

Run from cron (or by hand) where SMTP is configured:

    python -m scripts.flush_email

Rows are written to public.email_outbox inside the request that needs them; a
transport failure leaves them queued with the error, so this is the only place
that needs to know about retries.
"""

from __future__ import annotations

from app import notifications
from app.config import get_settings
from app.db import Database


def main() -> int:
    settings = get_settings()
    if not notifications.configured(settings):
        print("SMTP_HOST is not set; nothing to deliver.")
        return 0
    db = Database(settings.database_url)
    sent = failed = 0
    try:
        with db.service() as cur:
            for row in notifications.pending(cur):
                if notifications.deliver(
                    cur, settings, str(row["id"]), row["recipient"],
                    row["subject"], row["body"],
                ):
                    sent += 1
                else:
                    failed += 1
    finally:
        db.close()
    print(f"sent {sent}, still queued {failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
