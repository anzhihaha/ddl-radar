from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_SOURCE = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
RADAR_SOURCE = (ROOT / "web" / "radar.js").read_text(encoding="utf-8")
CARDS_SOURCE = (ROOT / "web" / "cards.js").read_text(encoding="utf-8")
EVENTS_SOURCE = (ROOT / "web" / "events.js").read_text(encoding="utf-8")
API_SOURCE = (ROOT / "web" / "api.js").read_text(encoding="utf-8")
TIME_SOURCE = (ROOT / "web" / "time.js").read_text(encoding="utf-8")
COURSES_SOURCE = (ROOT / "web" / "courses.js").read_text(encoding="utf-8")
ITEMS_SOURCE = (ROOT / "web" / "items.js").read_text(encoding="utf-8")
UI_SOURCE = (ROOT / "web" / "ui.js").read_text(encoding="utf-8")
TOAST_SOURCE = (ROOT / "web" / "toast.js").read_text(encoding="utf-8")
DASHBOARD_SOURCE = (ROOT / "web" / "dashboard.js").read_text(encoding="utf-8")
STATS_SOURCE = (ROOT / "web" / "stats.js").read_text(encoding="utf-8")
EMPTY_STATE_SOURCE = (ROOT / "web" / "empty-state.js").read_text(encoding="utf-8")
FRONTEND_SOURCE = "\n".join(
    [
        APP_SOURCE,
        RADAR_SOURCE,
        CARDS_SOURCE,
        EVENTS_SOURCE,
        API_SOURCE,
        TIME_SOURCE,
        COURSES_SOURCE,
        ITEMS_SOURCE,
        UI_SOURCE,
        TOAST_SOURCE,
        DASHBOARD_SOURCE,
        STATS_SOURCE,
        EMPTY_STATE_SOURCE,
    ]
)
INDEX_HTML = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
STATS_HTML = (ROOT / "web" / "stats.html").read_text(encoding="utf-8")
OPENCODE_CONFIG = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))


def test_frontend_does_not_use_local_storage_for_task_data():
    """R3: the backend SQLite database is the only task store."""
    assert "localStorage" not in FRONTEND_SOURCE
    assert "sessionStorage" not in FRONTEND_SOURCE


def test_user_controlled_text_is_not_written_with_innerhtml():
    """R1: user strings must use textContent, never innerHTML."""
    innerhtml_lines = [
        line.strip()
        for line in FRONTEND_SOURCE.splitlines()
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
                "ctx.els.radarChart.innerHTML",
            )
        ), f"Unexpected innerHTML use: {line}"

    assert "title.textContent = item.title" in CARDS_SOURCE
    assert "courseName.textContent = courseMeta.name" in CARDS_SOURCE
    assert "name.textContent = group.name" in RADAR_SOURCE


def test_frontend_loads_and_deletes_through_api():
    """R3: mutations and reads use the backend endpoints."""
    assert "fetchDeadlines()" in APP_SOURCE
    assert "createRemoteDeadline(" in APP_SOURCE
    assert "deleteRemoteDeadline(" in APP_SOURCE
    assert "persist(" not in APP_SOURCE


def test_frontend_loads_courses_through_api():
    """The course filter consumes the /api/courses endpoint."""
    assert 'const COURSES_API = "/api/courses";' in API_SOURCE
    assert "window.DDLRadarApi" in API_SOURCE
    assert "fetchCourses()" in APP_SOURCE
    assert "option.textContent" in APP_SOURCE


def test_course_filter_is_combined_with_search_in_the_visible_items_pipeline():
    """Course filtering feeds the same list pipeline as keyword search."""
    assert "if (courseFilter)" in ITEMS_SOURCE
    assert "result.filter((item) => matchesCourseFilter(item, courseFilter))" in ITEMS_SOURCE
    assert "result.filter((item) => matchesSearch(item, tokens))" in ITEMS_SOURCE
    assert "filterItems(sortedItems" in APP_SOURCE
    assert 'ctx.els.courseFilter.addEventListener("change"' in EVENTS_SOURCE
    assert "function clearAllFilters(" in APP_SOURCE


def test_overdue_filter_is_wired_into_the_visible_items_pipeline():
    """The overdue filter is combined with course and keyword filters."""
    assert 'id="overdueFilter"' in INDEX_HTML
    assert 'aria-pressed="false"' in INDEX_HTML
    assert "overdueOnly: false" in APP_SOURCE
    assert "matchesOverdueFilter(item, now, overdueOnly)" in ITEMS_SOURCE
    assert "filterItems(sortedItems" in APP_SOURCE
    assert 'ctx.els.overdueFilter.addEventListener("click"' in EVENTS_SOURCE
    assert "state.overdueOnly = false" in APP_SOURCE
    assert "els.overdueFilter.disabled" in DASHBOARD_SOURCE


def test_frontend_modules_are_loaded_in_dependency_order():
    """time/items/ui must load before the modules that consume them."""
    order = [
        "filters.js",
        "api.js",
        "time.js",
        "courses.js",
        "items.js",
        "ui.js",
        "toast.js",
        "dashboard.js",
        "radar.js",
        "cards.js",
        "events.js",
        "empty-state.js",
        "app.js",
    ]
    positions = [INDEX_HTML.index(f'src="{name}') for name in order]
    assert positions == sorted(positions)


def test_stats_page_reuses_the_shared_api_client():
    """The stats page must not keep its own fetch implementation."""
    assert "fetchStats()" in STATS_SOURCE
    assert "fetch(" not in STATS_SOURCE
    assert 'src="api.js' in STATS_HTML
    assert 'src="ui.js' in STATS_HTML


def test_opencode_config_keeps_mcp_and_program_guard():
    """R4: the fetch MCP and destructive-command denies stay configured."""
    permissions = OPENCODE_CONFIG["permissions"]
    denied_resources = {
        rule["resource"]
        for rule in permissions
        if rule["action"] == "shell" and rule["effect"] == "deny"
    }
    assert {"Remove-Item *", "rm -rf *", "rm -fr *"} <= denied_resources
    assert any(
        rule["action"] == "edit"
        and rule["effect"] == "deny"
        and rule["resource"].endswith(".env")
        for rule in permissions
    )

    fetch = OPENCODE_CONFIG["mcp"]["fetch"]
    assert fetch["type"] == "local"
    assert "mcp_server_fetch" in fetch["command"]
    assert "--allow-private-ips" in fetch["command"]


def test_opencode_uses_course_permission_ask_defaults():
    """L1/L4: editing and shell commands ask by default before running."""
    permissions = OPENCODE_CONFIG["permissions"]
    assert any(
        rule["action"] == "edit"
        and rule["resource"] == "*"
        and rule["effect"] == "ask"
        for rule in permissions
    )
    assert any(
        rule["action"] == "shell"
        and rule["resource"] == "*"
        and rule["effect"] == "ask"
        for rule in permissions
    )
    assert any(
        rule["action"] == "shell"
        and rule["resource"] == "git status*"
        and rule["effect"] == "allow"
        for rule in permissions
    )


def test_context7_is_configured_as_a_remote_mcp_server():
    """L7: Context7 is present under the course/OpenCode 2.0.30 mcp form."""
    context7 = OPENCODE_CONFIG["mcp"]["context7"]
    assert context7["type"] == "remote"
    assert context7["url"] == "https://mcp.context7.com/mcp"
