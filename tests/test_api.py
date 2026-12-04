from __future__ import annotations

import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app, format_ical_utc
from backend.schemas import MAX_ICAL_TIMESTAMP_MS


@pytest.fixture()
def client(tmp_path):
    app = create_app(tmp_path / "test.db")
    with TestClient(app) as test_client:
        yield test_client


def make_payload(**overrides):
    payload = {
        "title": "数据结构实验",
        "course": "数据结构",
        "due": 1_800_000_000_000,
    }
    payload.update(overrides)
    return payload


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_list_deadline(client):
    response = client.post("/api/deadlines", json=make_payload())
    assert response.status_code == 201
    created = response.json()
    assert created["title"] == "数据结构实验"
    assert created["course"] == "数据结构"
    assert created["due"] == 1_800_000_000_000
    assert isinstance(created["id"], str)
    assert created["createdAt"] > 0

    listing = client.get("/api/deadlines")
    assert listing.status_code == 200
    assert listing.json() == [created]


def test_list_is_sorted_by_due_then_creation(client):
    later = client.post(
        "/api/deadlines",
        json=make_payload(title="晚一点", due=2_000),
    ).json()
    earlier = client.post(
        "/api/deadlines",
        json=make_payload(title="早一点", due=1_000),
    ).json()

    listing = client.get("/api/deadlines").json()
    assert [item["id"] for item in listing] == [earlier["id"], later["id"]]


def test_title_and_course_are_normalized(client):
    response = client.post(
        "/api/deadlines",
        json=make_payload(title="  Lab   4 报告 ", course="  数据结构  "),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Lab 4 报告"
    assert body["course"] == "数据结构"


@pytest.mark.parametrize(
    "payload",
    [
        {"course": "数据结构", "due": 1_000},
        {"title": "", "course": "数据结构", "due": 1_000},
        {"title": "   ", "course": "数据结构", "due": 1_000},
        {"title": "实验", "course": "   ", "due": 1_000},
        {"title": "实验", "course": "数据结构", "due": 0},
        {"title": "实验", "course": "数据结构", "due": -1},
        {"title": "实验", "course": "数据结构", "due": "not-a-number"},
        {
            "title": "实验",
            "course": "数据结构",
            "due": 1_000,
            "unexpected": "nope",
        },
        {
            "title": "x" * 101,
            "course": "数据结构",
            "due": 1_000,
        },
        {
            "title": "实验",
            "course": "x" * 33,
            "due": 1_000,
        },
    ],
)
def test_invalid_payload_is_rejected(client, payload):
    response = client.post("/api/deadlines", json=payload)
    assert response.status_code == 422
    assert client.get("/api/deadlines").json() == []


def test_delete_deadline_and_missing_404(client):
    created = client.post("/api/deadlines", json=make_payload()).json()

    deleted = client.delete(f"/api/deadlines/{created['id']}")
    assert deleted.status_code == 204
    assert client.get("/api/deadlines").json() == []

    missing = client.delete("/api/deadlines/does-not-exist")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Deadline not found"


def test_list_courses_empty(client):
    response = client.get("/api/courses")
    assert response.status_code == 200
    assert response.json() == []


def test_list_courses_returns_counts_and_is_sorted(client):
    client.post("/api/deadlines", json=make_payload(title="实验一", course="数据结构"))
    client.post("/api/deadlines", json=make_payload(title="实验二", course="数据结构"))
    client.post("/api/deadlines", json=make_payload(title="C 作业", course="C语言"))
    client.post("/api/deadlines", json=make_payload(title="计原作业", course="计算机原理"))

    response = client.get("/api/courses")
    assert response.status_code == 200
    assert response.json() == [
        {"name": "数据结构", "count": 2},
        {"name": "C语言", "count": 1},
        {"name": "计算机原理", "count": 1},
    ]


def test_list_courses_groups_case_and_whitespace_variants(client):
    for title, course in (
        ("C 作业 1", "C语言"),
        ("C 作业 2", "c语言"),
        ("C 作业 3", "  C语言  "),
        ("实验一", "数据结构"),
        ("实验二", " 数据结构 "),
    ):
        response = client.post(
            "/api/deadlines", json=make_payload(title=title, course=course)
        )
        assert response.status_code == 201

    response = client.get("/api/courses")
    assert response.status_code == 200
    assert response.json() == [
        {"name": "C语言", "count": 3},
        {"name": "数据结构", "count": 2},
    ]


def test_deleting_last_deadline_removes_course(client):
    created = client.post(
        "/api/deadlines", json=make_payload(course="大学英语")
    ).json()

    assert client.get("/api/courses").json() == [{"name": "大学英语", "count": 1}]
    assert client.delete(f"/api/deadlines/{created['id']}").status_code == 204
    assert client.get("/api/courses").json() == []


def test_export_ics_contains_events_and_escapes_text(client):
    created = client.post(
        "/api/deadlines",
        json=make_payload(
            title="复习,考试;准备",
            course="数据结构",
            due=1_800_000_000_000,
        ),
    ).json()

    response = client.get("/api/export.ics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/calendar")
    assert response.headers["content-disposition"] == (
        'attachment; filename="ddl-radar.ics"'
    )

    text = response.text
    assert text.startswith("BEGIN:VCALENDAR\r\n")
    assert text.endswith("END:VCALENDAR\r\n")
    assert text.count("BEGIN:VEVENT") == 1
    assert f"UID:{created['id']}@ddl-radar" in text
    assert "DTSTART:20270115T080000Z" in text
    assert "SUMMARY:复习\\,考试\\;准备" in text
    assert "DESCRIPTION:课程：数据结构" in text


def test_export_ics_without_deadlines_is_still_valid(client):
    response = client.get("/api/export.ics")
    assert response.status_code == 200
    assert "BEGIN:VCALENDAR" in response.text
    assert "END:VCALENDAR" in response.text
    assert "BEGIN:VEVENT" not in response.text


def test_export_ics_orders_events_by_due(client):
    for title, due in (("later", 1_800_000_100_000), ("earlier", 1_800_000_000_000)):
        assert client.post(
            "/api/deadlines",
            json=make_payload(title=title, due=due),
        ).status_code == 201

    text = client.get("/api/export.ics").text
    assert text.index("SUMMARY:earlier") < text.index("SUMMARY:later")
    assert text.count("BEGIN:VEVENT") == 2


def test_export_ics_rejects_due_beyond_ical_range(client):
    """An out-of-range due must fail validation before iCalendar formatting."""
    extreme_due = 10**18
    created = client.post(
        "/api/deadlines",
        json=make_payload(title="极端时间戳", due=extreme_due),
    )
    assert created.status_code == 422

    export = client.get("/api/export.ics")
    assert export.status_code == 200
    assert "BEGIN:VEVENT" not in export.text


def test_export_ics_accepts_last_supported_due(client):
    """The inclusive upper boundary must still produce a valid event."""
    created = client.post(
        "/api/deadlines",
        json=make_payload(title="最大时间戳", due=MAX_ICAL_TIMESTAMP_MS),
    )
    assert created.status_code == 201

    export = client.get("/api/export.ics")
    assert export.status_code == 200
    assert "DTSTART:99991231T235959Z" in export.text


def test_format_ical_utc_rejects_out_of_range_timestamp():
    """The formatter itself guards legacy/directly inserted out-of-range values."""
    assert format_ical_utc(MAX_ICAL_TIMESTAMP_MS) == "99991231T235959Z"
    with pytest.raises(ValueError):
        format_ical_utc(MAX_ICAL_TIMESTAMP_MS + 1)


def test_stats_empty_state(client):
    response = client.get("/api/stats")
    assert response.status_code == 200
    assert response.json() == {
        "total": 0,
        "overdue": 0,
        "critical": 0,
        "soon": 0,
        "safe": 0,
        "by_course": [],
    }


def test_stats_counts_statuses_and_courses(client):
    now = int(time.time() * 1000)
    day = 24 * 60 * 60 * 1000
    payloads = [
        ("过期任务", "数据结构", now - 1),
        ("24 小时任务", "数据结构", now + 60 * 60 * 1000),
        ("三天内任务", "C语言", now + 2 * day),
        ("远期任务", "C语言", now + 10 * day),
    ]
    for title, course, due in payloads:
        response = client.post(
            "/api/deadlines",
            json=make_payload(title=title, course=course, due=due),
        )
        assert response.status_code == 201

    stats = client.get("/api/stats")
    assert stats.status_code == 200
    assert stats.json() == {
        "total": 4,
        "overdue": 1,
        "critical": 1,
        "soon": 1,
        "safe": 1,
        "by_course": [
            {"name": "C语言", "count": 2},
            {"name": "数据结构", "count": 2},
        ],
    }


def test_stats_all_overdue_has_no_safe_bucket(client):
    now = int(time.time() * 1000)
    for title in ("逾期一", "逾期二"):
        assert client.post(
            "/api/deadlines",
            json=make_payload(title=title, due=now - 1000),
        ).status_code == 201

    stats = client.get("/api/stats").json()
    assert stats["total"] == 2
    assert stats["overdue"] == 2
    assert stats["critical"] == 0
    assert stats["soon"] == 0
    assert stats["safe"] == 0


def test_stats_page_is_served(client):
    response = client.get("/stats")
    assert response.status_code == 200
    assert "学期统计" in response.text
    assert "stats.js" in response.text
    stats_script = client.get("/stats.js").text
    api_script = client.get("/api.js").text
    assert "fetchStats" in stats_script
    assert 'const STATS_API = "/api/stats";' in api_script


def test_courses_and_stats_share_course_counts(client):
    for title, course in (
        ("A", "数据结构"),
        ("B", "数据结构"),
        ("C", "C语言"),
    ):
        assert client.post(
            "/api/deadlines",
            json=make_payload(title=title, course=course),
        ).status_code == 201

    courses = client.get("/api/courses").json()
    stats = client.get("/api/stats").json()
    assert stats["by_course"] == courses
    assert stats["total"] == sum(item["count"] for item in courses)


def test_static_frontend_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "DDL Radar" in response.text
    assert "<main>" in response.text


def test_html_title_is_stored_and_returned_verbatim(client):
    title = "安全测试 <script>alert(1)</script>"
    response = client.post("/api/deadlines", json=make_payload(title=title))

    assert response.status_code == 201
    assert response.json()["title"] == title
    assert client.get("/api/deadlines").json()[0]["title"] == title


def test_database_failures_return_503_instead_of_500(client, monkeypatch):
    def broken_connect(path):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr("backend.main.connect", broken_connect)

    response = client.get("/api/deadlines")

    assert response.status_code == 503
    assert "数据库" in response.json()["detail"]
