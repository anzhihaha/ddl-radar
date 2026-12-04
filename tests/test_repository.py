from __future__ import annotations

import time

import pytest

from backend import repository
from backend.db import connect, init_db


@pytest.fixture()
def connection(tmp_path):
    db_path = tmp_path / "repo.db"
    init_db(db_path)
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def add(connection, title, course="数据结构", due=None):
    repository.create_deadline(
        connection,
        {
            "id": f"id-{title}",
            "title": title,
            "course": course,
            "due": due if due is not None else 1_800_000_000_000,
            "created_at": 1_700_000_000_000,
        },
    )


def test_list_deadlines_orders_by_due_then_created_at(connection):
    add(connection, "晚", due=2_000)
    add(connection, "早", due=1_000)

    rows = repository.list_deadlines(connection)

    assert [row["title"] for row in rows] == ["早", "晚"]


def test_delete_deadline_reports_whether_a_row_was_removed(connection):
    add(connection, "要删除")

    assert repository.delete_deadline(connection, "id-要删除") is True
    assert repository.delete_deadline(connection, "id-要删除") is False
    assert repository.list_deadlines(connection) == []


def test_semester_stats_buckets_every_deadline(connection):
    now = 10 * 24 * 60 * 60 * 1000
    add(connection, "逾期", due=now - 1)
    add(connection, "24h", due=now + 1)
    add(connection, "3d", due=now + 2 * 24 * 60 * 60 * 1000)
    add(connection, "待办", due=now + 10 * 24 * 60 * 60 * 1000)

    summary = repository.semester_stats(connection, now)

    assert summary["total"] == 4
    assert summary["overdue"] == 1
    assert summary["critical"] == 1
    assert summary["soon"] == 1
    assert summary["safe"] == 1
    assert [(row["name"], row["count"]) for row in summary["by_course"]] == [
        ("数据结构", 4)
    ]


def test_courses_and_stats_share_one_grouping(connection):
    add(connection, "A", course="OS")
    add(connection, "B", course="os")

    courses = repository.list_courses(connection)
    summary = repository.semester_stats(connection, int(time.time() * 1000))

    assert [(row["name"], row["count"]) for row in courses] == [("OS", 2)]
    assert [(row["name"], row["count"]) for row in summary["by_course"]] == [
        ("OS", 2)
    ]


def test_list_due_dates_only_selects_the_due_column(connection):
    add(connection, "A")

    rows = repository.list_due_dates(connection)

    assert rows[0].keys() == ["due"]
