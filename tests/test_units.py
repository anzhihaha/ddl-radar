from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.main import escape_ical_text, fold_ical_line, format_ical_utc
from backend.schemas import MAX_ICAL_TIMESTAMP_MS, DeadlineCreate


def test_escape_ical_text_handles_reserved_characters():
    assert escape_ical_text("复习,考试;准备\\下一行") == (
        "复习\\,考试\\;准备\\\\下一行"
    )


def test_escape_ical_text_handles_newlines():
    assert escape_ical_text("第一行\n第二行") == "第一行\\n第二行"


def test_format_ical_utc_is_utc():
    assert format_ical_utc(1_800_000_000_000) == "20270115T080000Z"


def test_fold_ical_line_handles_long_utf8_values():
    folded = fold_ical_line("SUMMARY:" + "长" * 60)
    assert "\r\n " in folded
    assert all(len(line.encode("utf-8")) <= 76 for line in folded.split("\r\n"))


def test_deadline_create_normalizes_whitespace():
    payload = DeadlineCreate(
        title="  数据结构   实验  ",
        course="  数据结构  ",
        due=1_800_000_000_000,
    )
    assert payload.title == "数据结构 实验"
    assert payload.course == "数据结构"


def test_deadline_create_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        DeadlineCreate(
            title="实验",
            course="数据结构",
            due=1_800_000_000_000,
            unexpected="nope",
        )


def test_escape_ical_text_leaves_plain_text_unchanged():
    assert escape_ical_text("DDL Radar 实验报告") == "DDL Radar 实验报告"


def test_format_ical_utc_accepts_lower_boundary():
    assert format_ical_utc(0) == "19700101T000000Z"


def test_format_ical_utc_accepts_upper_boundary():
    assert format_ical_utc(MAX_ICAL_TIMESTAMP_MS) == "99991231T235959Z"


@pytest.mark.parametrize("timestamp", [-1, MAX_ICAL_TIMESTAMP_MS + 1])
def test_format_ical_utc_rejects_out_of_range(timestamp):
    with pytest.raises(ValueError):
        format_ical_utc(timestamp)


def test_fold_ical_line_keeps_short_lines_intact():
    assert fold_ical_line("SUMMARY:DDL Radar") == "SUMMARY:DDL Radar"


def test_deadline_create_rejects_whitespace_only_title():
    with pytest.raises(ValidationError):
        DeadlineCreate(title="   ", course="数据结构", due=1_800_000_000_000)


def test_deadline_create_accepts_maximum_timestamp():
    payload = DeadlineCreate(
        title="最远的 DDL",
        course="数据结构",
        due=MAX_ICAL_TIMESTAMP_MS,
    )
    assert payload.due == MAX_ICAL_TIMESTAMP_MS


def test_deadline_create_rejects_zero_due():
    with pytest.raises(ValidationError):
        DeadlineCreate(title="实验", course="数据结构", due=0)
