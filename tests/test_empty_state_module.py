from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_empty_state(source: str) -> str:
    """Evaluate assertions against web/empty-state.js in Node."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const context = {{ window, console }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/empty-state.js', 'utf8'), context);
        const emptyState = window.DDLRadarEmptyState;
        if (!emptyState) throw new Error('window.DDLRadarEmptyState missing');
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


CASES = [
    (
        "overdue-course-query",
        {"overdueOnly": True, "courseFilter": "数据结构", "query": "报告"},
        {
            "heading": "没有找到匹配的 DDL",
            "text": "课程「数据结构」中没有包含「报告」且已逾期的 DDL。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "overdue-course",
        {"overdueOnly": True, "courseFilter": "数据结构", "query": ""},
        {
            "heading": "这门课没有已逾期的 DDL",
            "text": "课程「数据结构」下还没有已逾期的 DDL。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "overdue-query",
        {"overdueOnly": True, "courseFilter": "", "query": "报告"},
        {
            "heading": "没有找到已逾期的 DDL",
            "text": "没有包含「报告」且已逾期的 DDL。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "overdue-only",
        {"overdueOnly": True, "courseFilter": "", "query": ""},
        {
            "heading": "目前没有已逾期的 DDL",
            "text": "所有 DDL 都还在截止时间之内。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "course-query",
        {"overdueOnly": False, "courseFilter": "数据结构", "query": "报告"},
        {
            "heading": "没有找到匹配的 DDL",
            "text": "课程「数据结构」中没有包含「报告」的 DDL。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "course-only",
        {"overdueOnly": False, "courseFilter": "数据结构", "query": ""},
        {
            "heading": "这门课暂时没有 DDL",
            "text": "课程「数据结构」下还没有 DDL。",
            "clearLabel": "清除全部筛选",
        },
    ),
    (
        "query-only",
        {"overdueOnly": False, "courseFilter": "", "query": "报告"},
        {
            "heading": "没有找到匹配的 DDL",
            "text": "没有找到包含「报告」的 DDL 或课程。换个关键词，或清空搜索。",
            "clearLabel": "清空搜索",
        },
    ),
]


@pytest.mark.parametrize(
    "case_id, filters, expected",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_empty_state_copy(case_id: str, filters: dict, expected: dict) -> None:
    run_empty_state(
        f"""
        const copy = emptyState.getEmptyStateCopy(
          {json.dumps(filters, ensure_ascii=False)}
        );
        const expected = {json.dumps(expected, ensure_ascii=False)};
        if (copy.heading !== expected.heading) {{
          throw new Error('heading: ' + JSON.stringify(copy.heading));
        }}
        if (copy.text !== expected.text) {{
          throw new Error('text: ' + JSON.stringify(copy.text));
        }}
        if (copy.clearLabel !== expected.clearLabel) {{
          throw new Error('clear label: ' + JSON.stringify(copy.clearLabel));
        }}
        console.log({json.dumps(case_id)} + ' ok');
        """
    )


def test_empty_state_copy_without_filters_resets_the_hidden_copy() -> None:
    run_empty_state(
        """
        const copy = emptyState.getEmptyStateCopy({});
        if (copy.heading !== '没有找到匹配的 DDL') {
          throw new Error('heading: ' + JSON.stringify(copy.heading));
        }
        if (copy.text !== '') {
          throw new Error('text: ' + JSON.stringify(copy.text));
        }
        if (copy.clearLabel !== '清空搜索') {
          throw new Error('clear label: ' + JSON.stringify(copy.clearLabel));
        }
        console.log('no filters ok');
        """
    )
