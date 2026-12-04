from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"
DAY_MS = 24 * 60 * 60 * 1000

# Inclusive 24h / 3d edges plus the first millisecond after each.
BOUNDARY_OFFSETS = [0, DAY_MS, DAY_MS + 1, 3 * DAY_MS, 3 * DAY_MS + 1]


def run_items(source: str) -> str:
    """Evaluate assertions against time.js + filters.js + items.js in a Node VM."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const context = {{ window, console }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/time.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/filters.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/items.js', 'utf8'), context);
        const items = window.DDLRadarItems;
        if (!items) throw new Error('window.DDLRadarItems missing');
        {source}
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
    return result.stdout


def test_items_module_exports_domain_helpers() -> None:
    run_items(
        """
        for (const name of ['normalizeApiItem', 'getSearchTokens', 'sortItems',
                            'filterItems', 'countUrgency']) {
          if (typeof items[name] !== 'function') throw new Error(name + ' missing');
        }
        console.log('exports ok');
        """
    )


def test_normalize_api_item_coerces_id_and_default_course() -> None:
    run_items(
        """
        const item = items.normalizeApiItem({ id: 7, title: '实验', due: '1800000000000', createdAt: 5 });
        if (item.id !== '7') throw new Error('id should be a string');
        if (item.course !== '未分类') throw new Error('course default missing');
        if (item.due !== 1800000000000) throw new Error('due should be numeric');
        console.log('normalize ok');
        """
    )


def test_normalize_api_item_rejects_malformed_payloads() -> None:
    run_items(
        """
        if (items.normalizeApiItem(null) !== null) throw new Error('null should be rejected');
        if (items.normalizeApiItem({ id: 1, title: 'x' }) !== null) throw new Error('missing due should be rejected');
        if (items.normalizeApiItem({ id: 1, title: 'x', due: 'abc' }) !== null) throw new Error('non numeric due should be rejected');
        console.log('reject ok');
        """
    )


def test_normalize_api_item_falls_back_to_current_time_for_created_at() -> None:
    run_items(
        """
        const before = Date.now();
        const item = items.normalizeApiItem({ id: 1, title: 'x', due: 1 });
        if (!(item.createdAt >= before)) throw new Error('createdAt fallback missing');
        console.log('createdAt ok');
        """
    )


def test_sort_items_orders_by_due_then_created_at() -> None:
    run_items(
        """
        const source = [
          { id: 'b', due: 20, createdAt: 1 },
          { id: 'a', due: 10, createdAt: 2 },
          { id: 'c', due: 20, createdAt: 0 },
        ];
        const asc = items.sortItems(source, 'asc').map((item) => item.id).join('');
        const desc = items.sortItems(source, 'desc').map((item) => item.id).join('');
        if (asc !== 'acb') throw new Error('asc wrong: ' + asc);
        if (desc !== 'cba') throw new Error('desc wrong: ' + desc);
        if (source[0].id !== 'b') throw new Error('source should not be mutated');
        console.log('sort ok');
        """
    )


def test_filter_items_combines_course_overdue_and_search() -> None:
    run_items(
        """
        const now = 1_000_000;
        const source = [
          { id: '1', title: '实验报告', course: '数据结构', due: now - 1, createdAt: 1 },
          { id: '2', title: '实验报告', course: 'C语言', due: now - 1, createdAt: 1 },
          { id: '3', title: '课程设计', course: '数据结构', due: now + 100, createdAt: 1 },
        ];
        const byCourse = items.filterItems(source, { courseFilter: '数据结构' }).map((item) => item.id);
        if (byCourse.join('') !== '13') throw new Error('course filter: ' + byCourse);

        const overdue = items.filterItems(source, { overdueOnly: true, now }).map((item) => item.id);
        if (overdue.join('') !== '12') throw new Error('overdue filter: ' + overdue);

        const search = items.filterItems(source, { query: '实验 数据' }).map((item) => item.id);
        if (search.join('') !== '1') throw new Error('search filter: ' + search);

        const combined = items.filterItems(source, {
          query: '实验', courseFilter: '数据结构', overdueOnly: true, now,
        }).map((item) => item.id);
        if (combined.join('') !== '1') throw new Error('combined filter: ' + combined);
        console.log('filter ok');
        """
    )


def test_count_urgency_buckets_every_item_once() -> None:
    run_items(
        """
        const now = 10 * 86400000;
        const counts = items.countUrgency([
          { due: now - 1 },
          { due: now + 1 },
          { due: now + 86400000 },
          { due: now + 2 * 86400000 },
          { due: now + 5 * 86400000 },
        ], now);
        if (counts.overdue !== 1) throw new Error('overdue ' + counts.overdue);
        if (counts.critical !== 2) throw new Error('critical ' + counts.critical);
        if (counts.soon !== 1) throw new Error('soon ' + counts.soon);
        if (counts.safe !== 1) throw new Error('safe ' + counts.safe);
        if (counts.total !== 5) throw new Error('total ' + counts.total);
        console.log('urgency ok');
        """
    )


@pytest.mark.parametrize("offset", BOUNDARY_OFFSETS)
def test_count_urgency_matches_get_status_at_boundaries(offset: int) -> None:
    """countUrgency must bucket exactly as time.getStatus does at every edge."""
    run_items(
        f"""
        const now = 1_000_000;
        const due = now + {offset};
        const status = window.DDLRadarTime.getStatus(due, now);
        const counts = items.countUrgency([{{ due }}], now);
        if (counts[status] !== 1) {{
          throw new Error('countUrgency disagrees with getStatus at offset {offset}: '
            + status + ' ' + JSON.stringify(counts));
        }}
        const bucketed = counts.overdue + counts.critical + counts.soon + counts.safe;
        if (bucketed !== 1) {{
          throw new Error('expected exactly one bucket at offset {offset}: '
            + JSON.stringify(counts));
        }}
        console.log('parity ok {offset}');
        """
    )


def test_count_urgency_reads_boundaries_from_time_module() -> None:
    """Changing time.js boundaries must change countUrgency (no local copies)."""
    run_items(
        """
        const now = 1_000_000;
        const t = window.DDLRadarTime;
        t.STATUS_BOUNDARIES.critical = 1_000;
        t.STATUS_BOUNDARIES.soon = 2_000;

        const counts = items.countUrgency([
          { due: now + 1_500 },
          { due: now + 2_000 },
          { due: now + 2_001 },
        ], now);
        if (counts.critical !== 0) throw new Error('critical ' + counts.critical);
        if (counts.soon !== 2) throw new Error('soon ' + counts.soon);
        if (counts.safe !== 1) throw new Error('safe ' + counts.safe);
        console.log('shared boundaries ok');
        """
    )
