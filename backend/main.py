from __future__ import annotations

import logging
import sqlite3
import time
import uuid
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .db import DEFAULT_DB_PATH, connect, init_db
from . import repository
from .ical import escape_ical_text, fold_ical_line, format_ical_utc
from .schemas import (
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


def create_app(db_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(
        title="DDL Radar API",
        version="1.0.0",
        description="Deadline and course tracking API for DDL Radar.",
    )
    database_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    app.state.db_path = database_path
    init_db(database_path)

    @app.exception_handler(sqlite3.Error)
    async def database_error_handler(
        request: Request, exc: sqlite3.Error
    ) -> JSONResponse:
        """Turn SQLite failures into a stable JSON response instead of a 500."""
        logger.exception(
            "Database error while handling %s %s",
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=503,
            content={"detail": "数据库暂时不可用，请稍后再试。"},
        )

    @app.get("/api/health", tags=["system"])
    def health(connection: Connection) -> dict[str, str]:
        connection.execute("SELECT 1")
        return {"status": "ok"}

    @app.get("/api/deadlines", response_model=list[DeadlineOut], tags=["deadlines"])
    def list_deadlines(connection: Connection) -> list[DeadlineOut]:
        rows = repository.list_deadlines(connection)
        return [row_to_deadline(row) for row in rows]

    @app.get("/api/courses", response_model=list[CourseSummary], tags=["courses"])
    def list_courses(connection: Connection) -> list[CourseSummary]:
        rows = repository.list_courses(connection)
        return [
            CourseSummary(name=row["name"], count=row["count"])
            for row in rows
        ]

    @app.get("/api/export.ics", tags=["export"])
    def export_ics(connection: Connection) -> Response:
        """Export all still-open deadlines as a valid iCalendar feed."""
        rows = repository.list_deadlines(connection)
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
        summary = repository.semester_stats(
            connection, int(time.time() * 1000)
        )
        return StatsOut(
            total=summary["total"],
            overdue=summary["overdue"],
            critical=summary["critical"],
            soon=summary["soon"],
            safe=summary["safe"],
            by_course=[
                CourseSummary(name=row["name"], count=row["count"])
                for row in summary["by_course"]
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
        repository.create_deadline(connection, record)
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
        if not repository.delete_deadline(connection, deadline_id):
            raise HTTPException(status_code=404, detail="Deadline not found")

        return Response(status_code=204)

    # API routes are registered before this mount, so /api/* remains JSON.
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()
