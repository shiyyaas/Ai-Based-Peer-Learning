"""Presentation helpers shared by the snapshot and message DTOs."""

from __future__ import annotations

from datetime import datetime


def clock(value: datetime | None) -> str:
    """Local 12-hour clock label, e.g. ``9:05 AM``."""
    if not value:
        return ""
    return value.astimezone().strftime("%-I:%M %p")
