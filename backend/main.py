from __future__ import annotations

import logging
import sqlite3
import time
import uuid
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .db import DEFAULT_DB_PATH, connect, init_db, list_course_counts
from .schemas import (
    MAX_ICAL_TIMESTAMP_MS,
    CourseSummary,
    DeadlineCreate,
    DeadlineOut,
    StatsOut,
)

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "web"
logger = logging.getLogger(__name__)


def get_connection(request: Request) -> Iterator[sqlite3.Connection]:
    connection = connect(request.app.state.db_path)
    try:
        yield connection
    finally:
        connection.close()


Connection = Annotated[sqlite3.Connection, Depends(get_connection)]


def row_to_deadline(row: sqlite3.Row) -> DeadlineOut:
    return DeadlineOut(
        id=row["id"],
        title=row["title"],
        course=row["course"],
        due=row["due"],
        createdAt=row["created_at"],
    )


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


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(
        title="DDL Radar API",
        version="1.0.0",
        description="Deadline and course tracking API for DDL Radar.",
    )
    database_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    app.state.db_path = database_path
    init_db(database_path)

    @app.get("/api/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/deadlines", response_model=list[DeadlineOut], tags=["deadlines"])
    def list_deadlines(connection: Connection) -> list[DeadlineOut]:
        rows = connection.execute(
            """
            SELECT id, title, course, due, created_at
            FROM deadlines
            ORDER BY due ASC, created_at ASC
            """
        ).fetchall()
        return [row_to_deadline(row) for row in rows]

    @app.get("/api/courses", response_model=list[CourseSummary], tags=["courses"])
    def list_courses(connection: Connection) -> list[CourseSummary]:
        rows = list_course_counts(connection)
        return [
            CourseSummary(name=row["name"], count=row["count"])
            for row in rows
        ]

    @app.get("/api/export.ics", tags=["export"])
    def export_ics(connection: Connection) -> Response:
        """Export all still-open deadlines as a valid iCalendar feed."""
        rows = connection.execute(
            """
            SELECT id, title, course, due
            FROM deadlines
            ORDER BY due ASC, created_at ASC
            """
        ).fetchall()
        stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//DDL Radar//DDL Radar v2//ZH",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
            "X-WR-CALNAME:DDL Radar",
        ]
        for row in rows:
            try:
                dtstart = format_ical_utc(row["due"])
            except (ValueError, OverflowError):
                logger.warning(
                    "Skipping deadline %s with out-of-range due %s",
                    row["id"],
                    row["due"],
                )
                continue
            lines.extend(
                [
                    "BEGIN:VEVENT",
                    f"UID:{row['id']}@ddl-radar",
                    f"DTSTAMP:{stamp}",
                    f"DTSTART:{dtstart}",
                    f"SUMMARY:{escape_ical_text(row['title'])}",
                    f"DESCRIPTION:课程：{escape_ical_text(row['course'])}",
                    "END:VEVENT",
                ]
            )
        lines.append("END:VCALENDAR")
        calendar = "\r\n".join(fold_ical_line(line) for line in lines) + "\r\n"
        return Response(
            content=calendar,
            media_type="text/calendar; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="ddl-radar.ics"'
            },
        )

    @app.get("/api/stats", response_model=StatsOut, tags=["stats"])
    def semester_stats(connection: Connection) -> StatsOut:
        now = int(time.time() * 1000)
        day = 24 * 60 * 60 * 1000
        rows = connection.execute(
            "SELECT course, due FROM deadlines"
        ).fetchall()
        overdue = sum(1 for row in rows if row["due"] <= now)
        critical = sum(1 for row in rows if now < row["due"] <= now + day)
        soon = sum(1 for row in rows if now + day < row["due"] <= now + 3 * day)
        safe = sum(1 for row in rows if row["due"] > now + 3 * day)
        course_rows = list_course_counts(connection)
        return StatsOut(
            total=len(rows),
            overdue=overdue,
            critical=critical,
            soon=soon,
            safe=safe,
            by_course=[
                CourseSummary(name=row["name"], count=row["count"])
                for row in course_rows
            ],
        )

    @app.get("/stats", include_in_schema=False)
    def stats_page() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "stats.html")

    @app.post(
        "/api/deadlines",
        response_model=DeadlineOut,
        status_code=201,
        tags=["deadlines"],
    )
    def create_deadline(
        payload: DeadlineCreate, connection: Connection
    ) -> DeadlineOut:
        record = {
            "id": str(uuid.uuid4()),
            "title": payload.title,
            "course": payload.course,
            "due": payload.due,
            "created_at": int(time.time() * 1000),
        }
        connection.execute(
            """
            INSERT INTO deadlines (id, title, course, due, created_at)
            VALUES (:id, :title, :course, :due, :created_at)
            """,
            record,
        )
        connection.commit()
        return DeadlineOut(
            id=record["id"],
            title=record["title"],
            course=record["course"],
            due=record["due"],
            createdAt=record["created_at"],
        )

    @app.delete(
        "/api/deadlines/{deadline_id}",
        status_code=204,
        response_class=Response,
        tags=["deadlines"],
    )
    def delete_deadline(deadline_id: str, connection: Connection) -> Response:
        cursor = connection.execute(
            "DELETE FROM deadlines WHERE id = ?", (deadline_id,)
        )
        connection.commit()

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Deadline not found")

        return Response(status_code=204)

    # API routes are registered before this mount, so /api/* remains JSON.
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()
