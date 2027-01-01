"""Retry queued CampusBridge email.

Run from cron (or by hand) where SMTP is configured:

    python -m scripts.flush_email

Rows are written to public.email_outbox inside the request that needs them and
delivered once that request commits; this script is the retry path for anything
a transport failure left behind.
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
    db.open()
    try:
        sent, failed = notifications.flush(db, settings)
    finally:
        db.close()
    print(f"sent {sent}, still queued {failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
