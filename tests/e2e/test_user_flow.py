from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def live_server(tmp_path_factory):
    port = free_port()
    db_path = tmp_path_factory.mktemp("e2e") / "ddl-radar-e2e.db"
    env = os.environ.copy()
    env["DDL_RADAR_DB"] = str(db_path)
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            try:
                if httpx.get(f"{base}/api/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.2)
        else:
            raise RuntimeError("E2E server did not become ready")
        yield base
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def test_complete_user_flow_from_http_to_pages(live_server):
    """Add tasks, aggregate them, export calendar, and open the stats page."""
    now = int(time.time() * 1000)
    overdue = httpx.post(
        f"{live_server}/api/deadlines",
        json={
            "title": "E2E 逾期任务",
            "course": "E2E课程",
            "due": now - 60_000,
        },
        timeout=5,
    )
    assert overdue.status_code == 201

    future = httpx.post(
        f"{live_server}/api/deadlines",
        json={
            "title": "E2E 未来任务",
            "course": "E2E课程",
            "due": now + 10 * 24 * 60 * 60 * 1000,
        },
        timeout=5,
    )
    assert future.status_code == 201

    listing = httpx.get(f"{live_server}/api/deadlines", timeout=5)
    assert listing.status_code == 200
    assert len(listing.json()) == 2

    courses = httpx.get(f"{live_server}/api/courses", timeout=5)
    assert courses.json() == [{"name": "E2E课程", "count": 2}]

    stats = httpx.get(f"{live_server}/api/stats", timeout=5)
    assert stats.status_code == 200
    assert stats.json()["total"] == 2
    assert stats.json()["overdue"] == 1
    assert stats.json()["safe"] == 1
    assert stats.json()["by_course"] == [{"name": "E2E课程", "count": 2}]

    calendar = httpx.get(f"{live_server}/api/export.ics", timeout=5)
    assert calendar.status_code == 200
    assert calendar.headers["content-type"].startswith("text/calendar")
    assert calendar.text.count("BEGIN:VEVENT") == 2

    stats_page = httpx.get(f"{live_server}/stats", timeout=5)
    assert stats_page.status_code == 200
    assert "学期统计" in stats_page.text
    assert "stats.js" in stats_page.text
    stats_script = httpx.get(f"{live_server}/stats.js", timeout=5).text
    api_script = httpx.get(f"{live_server}/api.js", timeout=5).text
    assert "fetchStats" in stats_script
    assert 'const STATS_API = "/api/stats";' in api_script

    home = httpx.get(f"{live_server}/", timeout=5)
    assert home.status_code == 200
    assert 'id="overdueFilter"' in home.text
    assert 'id="courseFilter"' in home.text

    deleted = httpx.delete(
        f"{live_server}/api/deadlines/{overdue.json()['id']}", timeout=5
    )
    assert deleted.status_code == 204
    assert len(httpx.get(f"{live_server}/api/deadlines", timeout=5).json()) == 1


def test_course_groups_merge_case_and_whitespace(live_server):
    """The course filter and statistics share one case-insensitive grouping."""
    for title, course in (
        ("OS 作业一", "OS"),
        ("OS 作业二", "os"),
        ("OS 作业三", "  OS  "),
    ):
        response = httpx.post(
            f"{live_server}/api/deadlines",
            json={
                "title": title,
                "course": course,
                "due": int(time.time() * 1000) + 5 * 24 * 60 * 60 * 1000,
            },
            timeout=5,
        )
        assert response.status_code == 201

    courses = httpx.get(f"{live_server}/api/courses", timeout=5).json()
    matching = [
        entry for entry in courses if entry["name"].strip().lower() == "os"
    ]
    assert matching == [{"name": "OS", "count": 3}]

    stats = httpx.get(f"{live_server}/api/stats", timeout=5).json()
    assert stats["by_course"] == courses
    assert stats["total"] == sum(entry["count"] for entry in courses)


def test_invalid_payloads_are_rejected_and_missing_delete_is_404(live_server):
    """Validation and not-found paths stay stable over a real HTTP server."""
    invalid_payloads = [
        {"title": "", "course": "OS", "due": 1_800_000_000_000},
        {"title": "任务", "course": "OS", "due": 0},
        {"title": "任务", "course": "OS", "due": 1_800_000_000_000, "extra": 1},
    ]
    for payload in invalid_payloads:
        response = httpx.post(
            f"{live_server}/api/deadlines", json=payload, timeout=5
        )
        assert response.status_code == 422, payload

    missing = httpx.delete(
        f"{live_server}/api/deadlines/does-not-exist", timeout=5
    )
    assert missing.status_code == 404
