from __future__ import annotations

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.db import connect, init_db, list_course_counts


def insert(connection, title="DDL", course="数据结构", due=1_800_000_000_000):
    connection.execute(
        """
        INSERT INTO deadlines (id, title, course, due, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (f"{course}-{title}", title, course, due, 1_700_000_000_000),
    )
    connection.commit()


def test_init_db_creates_nested_parent_directory(tmp_path):
    db_path = tmp_path / "nested" / "state" / "ddl.db"

    init_db(db_path)

    assert db_path.is_file()


def test_init_db_creates_deadlines_table_and_index(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        indexes = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
    finally:
        connection.close()

    assert "deadlines" in tables
    assert "idx_deadlines_due" in indexes


def test_init_db_is_idempotent(tmp_path):
    db_path = tmp_path / "ddl.db"

    init_db(db_path)
    init_db(db_path)

    connection = connect(db_path)
    try:
        count = connection.execute("SELECT COUNT(*) AS n FROM deadlines").fetchone()[
            "n"
        ]
    finally:
        connection.close()

    assert count == 0


def test_connect_sets_row_factory_and_busy_timeout(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        assert connection.row_factory is sqlite3.Row
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
    finally:
        connection.close()


def test_schema_rejects_blank_title(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO deadlines (id, title, course, due, created_at)
                VALUES ('x', '', '数据结构', 1, 1)
                """
            )
    finally:
        connection.close()


def test_schema_rejects_non_positive_due(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                """
                INSERT INTO deadlines (id, title, course, due, created_at)
                VALUES ('x', 'DDL', '数据结构', 0, 1)
                """
            )
    finally:
        connection.close()


def test_list_course_counts_groups_names_case_insensitively(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        insert(connection, title="A", course="数据结构")
        insert(connection, title="B", course="数据结构")
        insert(connection, title="C", course="C语言")
        insert(connection, title="D", course="c语言")
        rows = list_course_counts(connection)
    finally:
        connection.close()

    assert [(row["name"], row["count"]) for row in rows] == [
        ("C语言", 2),
        ("数据结构", 2),
    ]


def test_list_course_counts_orders_by_count_then_name(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    connection = connect(db_path)
    try:
        insert(connection, title="A", course="乙")
        insert(connection, title="B", course="乙")
        insert(connection, title="C", course="甲")
        insert(connection, title="D", course="甲")
        insert(connection, title="E", course="丙")
        rows = list_course_counts(connection)
    finally:
        connection.close()

    assert [(row["name"], row["count"]) for row in rows] == [
        ("乙", 2),
        ("甲", 2),
        ("丙", 1),
    ]


def test_concurrent_writers_keep_every_row(tmp_path):
    db_path = tmp_path / "ddl.db"
    init_db(db_path)

    def write(index):
        connection = connect(db_path)
        try:
            connection.execute(
                """
                INSERT INTO deadlines (id, title, course, due, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (f"id-{index}", f"并发 {index}", "并发课程", 1_800_000_000_000, index),
            )
            connection.commit()
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(write, range(24)))

    connection = connect(db_path)
    try:
        count = connection.execute("SELECT COUNT(*) AS n FROM deadlines").fetchone()[
            "n"
        ]
    finally:
        connection.close()

    assert count == 24
