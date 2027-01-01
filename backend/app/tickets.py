"""Single-use, short-lived tickets for the realtime websocket.

The browser cannot set an Authorization header on a websocket handshake, and a
long-lived access token in the query string ends up in access logs and
telemetry. The client therefore exchanges its access token for a ticket that
works once and expires within a minute.
"""

from __future__ import annotations

import secrets
import threading
import time

TICKET_TTL_SECONDS = 60
MAX_TICKETS = 10_000

_lock = threading.Lock()
_tickets: dict[str, tuple[str, float]] = {}


def issue(profile_id: str) -> str:
    ticket = secrets.token_urlsafe(32)
    now = time.monotonic()
    with _lock:
        if len(_tickets) >= MAX_TICKETS:
            for key, (_, expiry) in list(_tickets.items()):
                if expiry <= now:
                    del _tickets[key]
        # Still full of live tickets: drop the ones closest to expiry so the map
        # stays bounded instead of growing with every request.
        while len(_tickets) >= MAX_TICKETS:
            del _tickets[min(_tickets, key=lambda key: _tickets[key][1])]
        _tickets[ticket] = (profile_id, now + TICKET_TTL_SECONDS)
    return ticket


def redeem(ticket: str) -> str | None:
    """Return the profile the ticket was issued to, and burn the ticket."""
    with _lock:
        entry = _tickets.pop(ticket, None)
    if not entry:
        return None
    profile_id, expiry = entry
    if expiry <= time.monotonic():
        return None
    return profile_id


def reset() -> None:
    with _lock:
        _tickets.clear()
