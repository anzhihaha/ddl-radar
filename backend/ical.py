"""RFC 5545 formatting helpers used by the iCalendar export."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .schemas import MAX_ICAL_TIMESTAMP_MS


def escape_ical_text(value: str) -> str:
    """Escape text values for RFC 5545 TEXT properties."""
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def format_ical_utc(timestamp_ms: int) -> str:
    """Format milliseconds since the Unix epoch without OS localtime limits."""
    if not 0 <= timestamp_ms <= MAX_ICAL_TIMESTAMP_MS:
        raise ValueError("timestamp is outside the iCalendar date range")
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (
        (epoch + timedelta(milliseconds=timestamp_ms))
        .strftime("%Y%m%dT%H%M%SZ")
    )


def fold_ical_line(line: str, limit: int = 75) -> str:
    """Fold a long iCalendar content line without splitting UTF-8 characters."""
    if len(line.encode("utf-8")) <= limit:
        return line
    chunks = []
    current = ""
    for char in line:
        candidate = current + char
        if current and len(candidate.encode("utf-8")) > limit:
            chunks.append(current)
            current = char
        else:
            current = candidate
    if current:
        chunks.append(current)
    return "\r\n ".join(chunks)
