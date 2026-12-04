from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_time(source: str) -> str:
    """Evaluate assertions against web/time.js in a bare Node VM context."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const context = {{ window, console }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/time.js', 'utf8'), context);
        const t = window.DDLRadarTime;
        if (!t) throw new Error('window.DDLRadarTime missing');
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


def test_time_module_exports_shared_helpers() -> None:
    run_time(
        """
        for (const name of ['pad2', 'getStatus', 'describeDuration',
                            'getRelativeLabel', 'getRemainingLabel',
                            'formatClock', 'formatLongCountdown',
                            'formatDateTimeLabel', 'formatTodayLabel',
                            'getDefaultDueValue', 'toLocalInputValue']) {
          if (typeof t[name] !== 'function') throw new Error(name + ' missing');
        }
        if (t.DAY_MS !== 86400000) throw new Error('DAY_MS mismatch');
        console.log('exports ok');
        """
    )


def test_pad2_pads_single_digits() -> None:
    run_time(
        """
        if (t.pad2(3) !== '03' || t.pad2(12) !== '12') throw new Error('pad2 mismatch');
        console.log('pad2 ok');
        """
    )


def test_status_boundaries_are_shared() -> None:
    run_time(
        """
        const now = 1_000_000;
        if (t.getStatus(now, now) !== 'overdue') throw new Error('due now should be overdue');
        if (t.getStatus(now + 1, now) !== 'critical') throw new Error('1ms should be critical');
        if (t.getStatus(now + t.DAY_MS, now) !== 'critical') throw new Error('24h should be critical');
        if (t.getStatus(now + t.DAY_MS + 1, now) !== 'soon') throw new Error('24h+1 should be soon');
        if (t.getStatus(now + 3 * t.DAY_MS, now) !== 'soon') throw new Error('3d should be soon');
        if (t.getStatus(now + 3 * t.DAY_MS + 1, now) !== 'safe') throw new Error('3d+1 should be safe');
        console.log('status ok');
        """
    )


def test_describe_duration_formats_days_hours_and_minutes() -> None:
    run_time(
        """
        if (t.describeDuration(30_000) !== '不到 1 分钟') throw new Error('sub-minute');
        if (t.describeDuration(5 * 60_000) !== '5 分钟') throw new Error('minutes');
        if (t.describeDuration(90 * 60_000) !== '1 小时 30 分') throw new Error('hours');
        if (t.describeDuration(26 * 60 * 60_000) !== '1 天 2 小时') throw new Error('days');
        console.log('duration ok');
        """
    )


def test_relative_labels_distinguish_overdue_and_remaining() -> None:
    run_time(
        """
        const now = 1_800_000_000_000;
        if (t.getRelativeLabel(now - 30_000, now, 'overdue') !== '刚刚逾期') throw new Error('fresh overdue');
        if (t.getRelativeLabel(now - 2 * 60 * 60_000, now, 'overdue') !== '已逾期 2 小时') throw new Error('older overdue');
        if (t.getRelativeLabel(now + 30_000, now, 'critical') !== '只剩不到 1 分钟') throw new Error('sub-minute remaining');
        if (t.getRelativeLabel(now + 2 * 60 * 60_000, now, 'critical') !== '只剩 2 小时') throw new Error('critical remaining');
        if (t.getRelativeLabel(now + 5 * t.DAY_MS, now, 'safe') !== '还有 5 天') throw new Error('safe remaining');
        console.log('relative ok');
        """
    )


def test_format_clock_uses_hh_mm_ss() -> None:
    run_time(
        """
        if (t.formatClock(3_661_000) !== '01:01:01') throw new Error('clock mismatch');
        if (t.formatClock(-5) !== '00:00:00') throw new Error('clock should clamp');
        console.log('clock ok');
        """
    )


def test_format_long_countdown_includes_days() -> None:
    run_time(
        """
        if (t.formatLongCountdown(90_061_000) !== '1天 01:01') throw new Error('countdown mismatch');
        console.log('countdown ok');
        """
    )


def test_format_date_time_label_hides_current_year() -> None:
    run_time(
        """
        const due = new Date(2026, 0, 5, 8, 5).getTime();
        const now = new Date(2026, 5, 1, 12, 0).getTime();
        const label = t.formatDateTimeLabel(due, now);
        if (label !== '1月5日 周一 · 08:05') throw new Error('label mismatch: ' + label);
        console.log('date label ok');
        """
    )


def test_format_date_time_label_shows_other_year() -> None:
    run_time(
        """
        const due = new Date(2027, 0, 5, 8, 5).getTime();
        const now = new Date(2026, 5, 1, 12, 0).getTime();
        const label = t.formatDateTimeLabel(due, now);
        if (!label.startsWith('2027年1月5日')) throw new Error('year prefix missing: ' + label);
        console.log('year label ok');
        """
    )


def test_format_today_label_uses_dots() -> None:
    run_time(
        """
        const label = t.formatTodayLabel(new Date(2026, 10, 19, 9, 0).getTime());
        if (label !== '2026.11.19 / 周四') throw new Error('today label: ' + label);
        console.log('today ok');
        """
    )


def test_default_due_defaults_to_tomorrow_2359() -> None:
    run_time(
        """
        const value = t.getDefaultDueValue(new Date(2026, 2, 1, 10, 30));
        if (value !== '2026-03-02T23:59') throw new Error('default due: ' + value);
        console.log('default due ok');
        """
    )


def test_local_input_value_round_trips_a_timestamp() -> None:
    run_time(
        """
        const stamp = new Date(2026, 10, 19, 16, 41).getTime();
        if (t.toLocalInputValue(stamp) !== '2026-11-19T16:41') throw new Error('input value');
        console.log('input value ok');
        """
    )


def test_remaining_label_keeps_radar_wording() -> None:
    run_time(
        """
        const now = 1_800_000_000_000;
        if (t.getRemainingLabel(now - 10_000, now) !== '刚刚逾期') throw new Error('fresh');
        if (t.getRemainingLabel(now + 2 * 60 * 60_000, now) !== '剩 2 小时') throw new Error('remaining');
        console.log('remaining ok');
        """
    )
