"""Data-access layer for DDL Radar.

Keeping SQL in one module makes the API handlers read as routing code and gives
the database queries a single place to evolve (schema, indexes, aggregation).
"""

from __future__ import annotations

import sqlite3

from .db import list_course_counts

DEADLINE_COLUMNS = "id, title, course, due, created_at"

# Urgency boundaries used by the statistics aggregation. They mirror
# STATUS_BOUNDARIES in web/time.js (critical = 24h, soon = 3d); the
# frontend/backend parity is locked by tests/test_urgency_consistency.py.
URGENCY_CRITICAL_MS = 24 * 60 * 60 * 1000
URGENCY_SOON_MS = 3 * URGENCY_CRITICAL_MS


def list_deadlines(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return every deadline ordered by due time, then creation time."""
    return connection.execute(
        f"""
        SELECT {DEADLINE_COLUMNS}
        FROM deadlines
        ORDER BY due ASC, created_at ASC
        """
    ).fetchall()


def list_due_dates(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return the due timestamps used by the statistics aggregation."""
    return connection.execute("SELECT due FROM deadlines").fetchall()


def list_courses(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return per-course totals shared by /api/courses and /api/stats."""
    return list_course_counts(connection)


def create_deadline(connection: sqlite3.Connection, record: dict) -> None:
    """Insert one deadline and commit it."""
    connection.execute(
        """
        INSERT INTO deadlines (id, title, course, due, created_at)
        VALUES (:id, :title, :course, :due, :created_at)
        """,
        record,
    )
    connection.commit()


def delete_deadline(connection: sqlite3.Connection, deadline_id: str) -> bool:
    """Delete one deadline; return whether a row was actually removed."""
    cursor = connection.execute(
        "DELETE FROM deadlines WHERE id = ?", (deadline_id,)
    )
    connection.commit()
    return cursor.rowcount > 0


def semester_stats(connection: sqlite3.Connection, now_ms: int) -> dict:
    """Bucket all deadlines by urgency for the statistics page."""
    rows = list_due_dates(connection)
    counts = {"overdue": 0, "critical": 0, "soon": 0, "safe": 0}

    for row in rows:
        remaining = row["due"] - now_ms
        if remaining <= 0:
            counts["overdue"] += 1
        elif remaining <= URGENCY_CRITICAL_MS:
            counts["critical"] += 1
        elif remaining <= URGENCY_SOON_MS:
            counts["soon"] += 1
        else:
            counts["safe"] += 1

    return {
        "total": len(rows),
        **counts,
        "by_course": list_courses(connection),
    }
