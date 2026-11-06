from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_SOURCE = (ROOT / "web" / "app.js").read_text(encoding="utf-8")


def test_frontend_does_not_use_local_storage_for_task_data():
    """R3: the backend SQLite database is the only task store."""
    assert "localStorage" not in APP_SOURCE
    assert "sessionStorage" not in APP_SOURCE


def test_user_controlled_text_is_not_written_with_innerhtml():
    """R1: user strings must use textContent, never innerHTML."""
    innerhtml_lines = [
        line.strip()
        for line in APP_SOURCE.splitlines()
        if "innerHTML" in line
    ]

    # Only static icon strings and the internally-built SVG chart may be allowed.
    assert innerhtml_lines
    for line in innerhtml_lines:
        assert any(
            marker in line
            for marker in (
                "CLOCK_ICON",
                "TRASH_ICON",
                "els.radarChart.innerHTML",
            )
        ), f"Unexpected innerHTML use: {line}"

    assert "title.textContent = item.title" in APP_SOURCE
    assert "courseName.textContent = courseMeta.name" in APP_SOURCE
    assert "name.textContent = group.name" in APP_SOURCE


def test_frontend_loads_and_deletes_through_api():
    """R3: mutations and reads use the backend endpoints."""
    assert 'fetchDeadlines()' in APP_SOURCE
    assert "createRemoteDeadline(" in APP_SOURCE
    assert "deleteRemoteDeadline(" in APP_SOURCE
    assert "persist(" not in APP_SOURCE


def test_frontend_loads_courses_through_api():
    """The course filter consumes the /api/courses endpoint."""
    assert 'const COURSES_API = "/api/courses";' in APP_SOURCE
    assert "fetchCourses()" in APP_SOURCE
    assert "option.textContent" in APP_SOURCE


def test_course_filter_is_combined_with_search_in_the_visible_items_pipeline():
    """Course filtering feeds the same list pipeline as keyword search."""
    assert "const filteredByCourse = state.courseFilter" in APP_SOURCE
    assert "sortedItems.filter((item) => matchesCourseFilter(item))" in APP_SOURCE
    assert "filteredByCourse.filter((item) => matchesSearch(item, tokens))" in APP_SOURCE
    assert 'els.courseFilter.addEventListener("change"' in APP_SOURCE
    assert "function clearAllFilters(" in APP_SOURCE
