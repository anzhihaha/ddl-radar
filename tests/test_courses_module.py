from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_courses(source: str) -> str:
    """Evaluate assertions against filters.js + courses.js in a Node VM."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const context = {{ window, console }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/filters.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/courses.js', 'utf8'), context);
        const courses = window.DDLRadarCourses;
        if (!courses) throw new Error('window.DDLRadarCourses missing');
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


def test_courses_module_exports_aggregation_helpers() -> None:
    run_courses(
        """
        for (const name of ['normalizeCourseSummaries',
                            'deriveCourseSummaries',
                            'getCanonicalCourseName']) {
          if (typeof courses[name] !== 'function') throw new Error(name + ' missing');
        }
        console.log('exports ok');
        """
    )


def test_normalize_course_summaries_merges_case_and_whitespace() -> None:
    run_courses(
        """
        const rows = courses.normalizeCourseSummaries([
          { name: '数据结构', count: 2 },
          { name: '  数据结构 ', count: 1 },
          { name: 'c语言', count: 1 },
          { name: 'C语言', count: 1 },
        ]);
        const byName = Object.fromEntries(rows.map((row) => [row.name, row.count]));
        if (byName['数据结构'] !== 3) throw new Error('merge failed: ' + JSON.stringify(rows));
        if (byName['c语言'] !== 2) throw new Error('case merge failed: ' + JSON.stringify(rows));
        if (rows.length !== 2) throw new Error('expected 2 courses: ' + JSON.stringify(rows));
        console.log('summaries merge ok');
        """
    )


def test_normalize_course_summaries_sorts_by_count_then_name() -> None:
    run_courses(
        """
        const rows = courses.normalizeCourseSummaries([
          { name: '乙', count: 2 },
          { name: '甲', count: 2 },
          { name: '丙', count: 5 },
        ]);
        const order = rows.map((row) => row.name).join(',');
        if (order !== '丙,甲,乙') throw new Error('order wrong: ' + order);
        console.log('order ok');
        """
    )


def test_derive_course_summaries_defaults_missing_course_to_uncategorized() -> None:
    run_courses(
        """
        const rows = courses.deriveCourseSummaries([
          { course: '' },
          {},
          { course: '数据结构' },
          { course: '数据结构' },
        ]);
        const byName = Object.fromEntries(rows.map((row) => [row.name, row.count]));
        if (byName['未分类'] !== 2) throw new Error('uncategorized failed: ' + JSON.stringify(rows));
        if (byName['数据结构'] !== 2) throw new Error('named course failed: ' + JSON.stringify(rows));
        console.log('uncategorized ok');
        """
    )


def test_empty_course_input_returns_empty_list() -> None:
    run_courses(
        """
        if (courses.normalizeCourseSummaries([]).length !== 0) throw new Error('normalize empty failed');
        if (courses.deriveCourseSummaries([]).length !== 0) throw new Error('derive empty failed');
        if (courses.normalizeCourseSummaries(null).length !== 0) throw new Error('non-array failed');
        console.log('empty ok');
        """
    )


def test_canonical_course_name_prefers_existing_spelling() -> None:
    run_courses(
        """
        const source = [{ course: '数据结构' }, { course: 'C语言' }];
        if (courses.getCanonicalCourseName(source, '数据结构  ') !== '数据结构') throw new Error('trim mismatch');
        if (courses.getCanonicalCourseName(source, 'c语言') !== 'C语言') throw new Error('case mismatch');
        if (courses.getCanonicalCourseName(source, ' 操作系统 ') !== '操作系统') throw new Error('new name mismatch');
        console.log('canonical ok');
        """
    )
