from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = Path(
    os.environ.get("DDL_RADAR_DB", str(ROOT / "data" / "ddl_radar.db"))
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS deadlines (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 100),
    course TEXT NOT NULL CHECK (length(course) BETWEEN 1 AND 32),
    due INTEGER NOT NULL CHECK (due > 0),
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_deadlines_due
    ON deadlines (due ASC, created_at ASC);
"""


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the parent directory and the deadlines table if needed."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(SCHEMA)


def connect(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(Path(db_path), timeout=5)
    connection.row_factory = sqlite3.Row
    # Wait for an in-flight writer instead of failing immediately when the
    # statistics page and a create request overlap.
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def list_course_counts(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return deterministic per-course totals shared by courses and stats."""
    return connection.execute(
        """
        SELECT MIN(course) AS name, COUNT(*) AS count
        FROM deadlines
        GROUP BY course COLLATE NOCASE
        ORDER BY count DESC, name COLLATE NOCASE ASC, name ASC
        """
    ).fetchall()
