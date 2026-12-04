"""Cross-check the JS and Python urgency buckets at the shared boundaries.

The frontend keeps its thresholds in web/time.js (STATUS_BOUNDARIES) and the
backend keeps the same values in backend/repository.py.  They cannot share a
runtime constant, so this test pins the contract behaviourally: the list
counter and the statistics aggregation must classify the same five edge cases
identically.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from backend import repository
from backend.db import connect, init_db

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"

DAY_MS = 24 * 60 * 60 * 1000
NOW = 10 * DAY_MS
CATEGORIES = ("overdue", "critical", "soon", "safe")

# (due offset from now, expected bucket).  The 24h and 3d values are inclusive;
# one millisecond later must fall into the next bucket.
BOUNDARY_CASES = [
    (0, "overdue"),
    (DAY_MS, "critical"),
    (DAY_MS + 1, "soon"),
    (3 * DAY_MS, "soon"),
    (3 * DAY_MS + 1, "safe"),
]


def classify_in_node(offset: int) -> str:
    """Run countUrgency from web/items.js for a single due offset."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const context = {{ window, console }};
        vm.createContext(context);
        for (const file of ['web/time.js', 'web/filters.js', 'web/items.js']) {{
          vm.runInContext(fs.readFileSync(file, 'utf8'), context);
        }}
        const items = window.DDLRadarItems;
        if (!items) throw new Error('window.DDLRadarItems missing');
        const now = {NOW};
        const counts = items.countUrgency([{{ due: now + {offset} }}], now);
        const bucket = {list(CATEGORIES)!r}.find((name) => counts[name] === 1);
        if (!bucket) throw new Error('unbucketed: ' + JSON.stringify(counts));
        console.log(bucket);
    """
    result = subprocess.run(
        [NODE, "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return result.stdout.strip()


@pytest.mark.parametrize(("offset", "expected"), BOUNDARY_CASES)
def test_urgency_boundary_matches_between_frontend_and_backend(
    tmp_path, offset: int, expected: str
) -> None:
    db_path = tmp_path / "urgency.db"
    init_db(db_path)
    connection = connect(db_path)
    try:
        repository.create_deadline(
            connection,
            {
                "id": "boundary",
                "title": "边界",
                "course": "数据结构",
                "due": NOW + offset,
                "created_at": NOW - 1,
            },
        )
        summary = repository.semester_stats(connection, NOW)
    finally:
        connection.close()

    backend_buckets = [name for name in CATEGORIES if summary[name] == 1]
    frontend_bucket = classify_in_node(offset)

    assert summary["total"] == 1
    assert backend_buckets == [expected]
    assert frontend_bucket == expected
    assert frontend_bucket == backend_buckets[0]
