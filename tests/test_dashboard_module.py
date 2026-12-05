from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_dashboard(source: str) -> str:
    """Evaluate assertions against time.js + items.js + dashboard.js in Node."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        const document = {{ title: 'DDL Radar · 截止日期雷达' }};
        const context = {{ window, document, console }};
        vm.createContext(context);
        for (const file of ['web/time.js', 'web/filters.js', 'web/items.js', 'web/dashboard.js']) {{
          vm.runInContext(fs.readFileSync(file, 'utf8'), context);
        }}
        const dashboard = window.DDLRadarDashboard;
        if (!dashboard) throw new Error('window.DDLRadarDashboard missing');

        function makeEl() {{
          return {{
            textContent: '',
            dataset: {{}},
            disabled: false,
            writes: 0,
            attributes: {{}},
            setAttribute(name, value) {{
              this.attributes[name] = String(value);
            }},
            parentElement: {{ dataset: {{}} }},
          }};
        }}

        function makeCtx(items, overdueOnly = false) {{
          const els = {{
            nextCard: makeEl(),
            nextLabel: makeEl(),
            nextCountdown: makeEl(),
            nextName: makeEl(),
            nextWhen: makeEl(),
            signalText: makeEl(),
            statOpen: makeEl(),
            statUrgent: makeEl(),
            statOverdue: makeEl(),
            overdueFilterCount: makeEl(),
            overdueFilter: makeEl(),
            todayLabel: makeEl(),
          }};
          const setText = (el, value) => {{
            el.textContent = String(value);
            el.writes += 1;
          }};
          const time = window.DDLRadarTime;
          const setTitle = (title) => {{
            document.title = title;
          }};
          const ctx = {{
            els,
            state: {{ items, overdueOnly }},
            getStatus: time.getStatus,
            describeDuration: time.describeDuration,
            formatDateTimeLabel: time.formatDateTimeLabel,
            formatClock: time.formatClock,
            formatLongCountdown: time.formatLongCountdown,
            formatTodayLabel: time.formatTodayLabel,
            countUrgency: window.DDLRadarItems.countUrgency,
            setText,
            setTitle,
          }};
          return {{ ctx, els }};
        }}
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


def test_empty_list_shows_standby() -> None:
    run_dashboard(
        """
        const now = 1_000_000;
        const { ctx, els } = makeCtx([]);
        dashboard.setContext(ctx);
        dashboard.updateNextCard(now);

        if (els.nextCard.dataset.status !== 'empty') {
          throw new Error('status ' + els.nextCard.dataset.status);
        }
        if (els.nextLabel.textContent !== '下一个 DDL') {
          throw new Error('label ' + els.nextLabel.textContent);
        }
        if (els.nextCountdown.textContent !== 'STANDBY') {
          throw new Error('countdown ' + els.nextCountdown.textContent);
        }
        if (els.nextName.textContent !== '添加第一个 DDL，雷达开始扫描。') {
          throw new Error('name ' + els.nextName.textContent);
        }
        if (els.nextWhen.textContent !== '') {
          throw new Error('nextWhen should be empty');
        }
        if (els.signalText.textContent !== '待命') {
          throw new Error('signal ' + els.signalText.textContent);
        }
        console.log('empty ok');
        """
    )


def test_overdue_next_card_copy() -> None:
    run_dashboard(
        """
        const now = 10 * 86400000;
        const due = now - 2 * 60 * 60 * 1000;
        const { ctx, els } = makeCtx([
          { id: '1', title: '实验报告', course: '数据结构', due },
        ]);
        dashboard.setContext(ctx);
        dashboard.updateNextCard(now);

        if (els.nextCard.dataset.status !== 'overdue') {
          throw new Error('status ' + els.nextCard.dataset.status);
        }
        if (els.nextName.textContent !== '实验报告') {
          throw new Error('name ' + els.nextName.textContent);
        }
        if (els.nextLabel.textContent !== '最近的 DDL 已逾期') {
          throw new Error('label ' + els.nextLabel.textContent);
        }
        if (els.nextCountdown.textContent !== '逾期 2 小时') {
          throw new Error('countdown ' + els.nextCountdown.textContent);
        }
        if (els.signalText.textContent !== '已逾期') {
          throw new Error('signal ' + els.signalText.textContent);
        }
        if (!els.nextWhen.textContent.includes('数据结构')) {
          throw new Error('course missing from ' + els.nextWhen.textContent);
        }
        console.log('overdue ok');
        """
    )


def test_critical_next_card_uses_clock() -> None:
    run_dashboard(
        """
        const now = 10 * 86400000;
        const due = now + 30 * 60 * 1000;
        const { ctx, els } = makeCtx([
          { id: '1', title: '实验报告', course: '数据结构', due },
        ]);
        dashboard.setContext(ctx);
        dashboard.updateNextCard(now);

        if (els.nextCard.dataset.status !== 'critical') {
          throw new Error('status ' + els.nextCard.dataset.status);
        }
        if (els.nextLabel.textContent !== '距下一个 DDL') {
          throw new Error('label ' + els.nextLabel.textContent);
        }
        if (els.nextCountdown.textContent !== '00:30:00') {
          throw new Error('countdown ' + els.nextCountdown.textContent);
        }
        if (els.signalText.textContent !== '告急') {
          throw new Error('signal ' + els.signalText.textContent);
        }
        console.log('critical ok');
        """
    )


def test_soon_and_safe_next_card_copy() -> None:
    run_dashboard(
        """
        const now = 10 * 86400000;

        const soon = makeCtx([
          { id: 'soon', title: '近期', course: '数据结构', due: now + 2 * 86400000 },
        ]);
        dashboard.setContext(soon.ctx);
        dashboard.updateNextCard(now);
        if (soon.els.nextCard.dataset.status !== 'soon') {
          throw new Error('soon status ' + soon.els.nextCard.dataset.status);
        }
        if (soon.els.nextCountdown.textContent !== '2天 00:00') {
          throw new Error('soon countdown ' + soon.els.nextCountdown.textContent);
        }
        if (soon.els.signalText.textContent !== '临近') {
          throw new Error('soon signal ' + soon.els.signalText.textContent);
        }

        const safe = makeCtx([
          { id: 'safe', title: '远期', course: '数据结构', due: now + 10 * 86400000 },
        ]);
        dashboard.setContext(safe.ctx);
        dashboard.updateNextCard(now);
        if (safe.els.nextCard.dataset.status !== 'safe') {
          throw new Error('safe status ' + safe.els.nextCard.dataset.status);
        }
        if (safe.els.nextCountdown.textContent !== '10天 00:00') {
          throw new Error('safe countdown ' + safe.els.nextCountdown.textContent);
        }
        if (safe.els.signalText.textContent !== '扫描中') {
          throw new Error('safe signal ' + safe.els.signalText.textContent);
        }
        console.log('soon and safe ok');
        """
    )


def test_stats_numbers_title_prefixes_and_missing_elements() -> None:
    run_dashboard(
        """
        const now = 10 * 86400000;
        const items = [
          { id: 'overdue', title: 'a', course: 'x', due: now - 1 },
          { id: 'critical', title: 'b', course: 'x', due: now + 60 * 60 * 1000 },
          { id: 'soon', title: 'c', course: 'x', due: now + 2 * 86400000 },
          { id: 'safe', title: 'd', course: 'x', due: now + 10 * 86400000 },
        ];

        const titleCases = [
          [{ critical: 0, overdue: 0 }, 'DDL Radar · 截止日期雷达'],
          [{ critical: 1, overdue: 0 }, '(1) DDL Radar · 截止日期雷达'],
          [{ critical: 2, overdue: 1 }, '(3) DDL Radar · 截止日期雷达'],
        ];
        for (const [counts, expected] of titleCases) {
          const actual = dashboard.getRadarTitle(counts);
          if (actual !== expected) {
            throw new Error('title case ' + actual);
          }
        }

        const full = makeCtx(items);
        dashboard.setContext(full.ctx);
        dashboard.updateStats(now);

        if (full.els.statOpen.textContent !== '4') {
          throw new Error('open ' + full.els.statOpen.textContent);
        }
        if (full.els.statUrgent.textContent !== '1') {
          throw new Error('urgent ' + full.els.statUrgent.textContent);
        }
        if (full.els.statOverdue.textContent !== '1') {
          throw new Error('overdue ' + full.els.statOverdue.textContent);
        }
        if (full.els.overdueFilterCount.textContent !== '1') {
          throw new Error('filter count ' + full.els.overdueFilterCount.textContent);
        }
        if (full.els.overdueFilter.disabled !== false) {
          throw new Error('overdue filter should stay enabled');
        }
        if (full.els.overdueFilter.attributes['aria-pressed'] !== 'false') {
          throw new Error('aria-pressed ' + full.els.overdueFilter.attributes['aria-pressed']);
        }
        if (full.els.statUrgent.parentElement.dataset.active !== 'true') {
          throw new Error('urgent active missing');
        }
        if (full.els.statOverdue.parentElement.dataset.active !== 'true') {
          throw new Error('overdue active missing');
        }
        if (document.title !== '(2) DDL Radar · 截止日期雷达') {
          throw new Error('title ' + document.title);
        }

        const noAlerts = makeCtx([
          { id: 'safe', title: 'd', course: 'x', due: now + 10 * 86400000 },
        ]);
        dashboard.setContext(noAlerts.ctx);
        dashboard.updateStats(now);
        if (document.title !== 'DDL Radar · 截止日期雷达') {
          throw new Error('zero-alert title ' + document.title);
        }
        if (noAlerts.els.overdueFilter.disabled !== true) {
          throw new Error('zero-alert filter should be disabled');
        }

        const oneAlert = makeCtx([
          { id: 'critical', title: 'b', course: 'x', due: now + 60 * 60 * 1000 },
        ]);
        dashboard.setContext(oneAlert.ctx);
        dashboard.updateStats(now);
        if (document.title !== '(1) DDL Radar · 截止日期雷达') {
          throw new Error('one-alert title ' + document.title);
        }

        const missing = makeCtx(items);
        delete missing.els.overdueFilterCount;
        delete missing.els.overdueFilter;
        dashboard.setContext(missing.ctx);
        dashboard.updateStats(now);
        if (missing.els.statOverdue.textContent !== '1') {
          throw new Error('missing-element stats ' + missing.els.statOverdue.textContent);
        }
        if (document.title !== '(2) DDL Radar · 截止日期雷达') {
          throw new Error('missing-element title ' + document.title);
        }
        console.log('stats ok');
        """
    )


def test_overdue_filter_disabled_logic_when_no_overdue_items() -> None:
    run_dashboard(
        """
        const now = 10 * 86400000;
        const items = [
          { id: 'critical', title: 'a', course: 'x', due: now + 60 * 60 * 1000 },
          { id: 'safe', title: 'b', course: 'x', due: now + 10 * 86400000 },
        ];

        const off = makeCtx(items, false);
        dashboard.setContext(off.ctx);
        dashboard.updateStats(now);
        if (off.els.overdueFilterCount.textContent !== '0') {
          throw new Error('filter count ' + off.els.overdueFilterCount.textContent);
        }
        if (off.els.overdueFilter.disabled !== true) {
          throw new Error('filter should be disabled when no overdue items');
        }
        if (off.els.overdueFilter.attributes['aria-pressed'] !== 'false') {
          throw new Error('aria-pressed off ' + off.els.overdueFilter.attributes['aria-pressed']);
        }

        const on = makeCtx(items, true);
        dashboard.setContext(on.ctx);
        dashboard.updateStats(now);
        if (on.els.overdueFilter.disabled !== false) {
          throw new Error('filter should stay enabled while overdueOnly is active');
        }
        if (on.els.overdueFilter.attributes['aria-pressed'] !== 'true') {
          throw new Error('aria-pressed on ' + on.els.overdueFilter.attributes['aria-pressed']);
        }
        console.log('overdue filter disabled logic ok');
        """
    )


def test_today_label_is_written_once_per_day() -> None:
    run_dashboard(
        """
        const firstDay = new Date(2026, 11, 4, 9, 0, 0).getTime();
        const sameDayLater = new Date(2026, 11, 4, 18, 30, 0).getTime();
        const nextDay = new Date(2026, 11, 5, 9, 0, 0).getTime();
        const { ctx, els } = makeCtx([]);
        dashboard.setContext(ctx);

        dashboard.updateToday(firstDay);
        if (els.todayLabel.writes !== 1) {
          throw new Error('first write ' + els.todayLabel.writes);
        }
        const firstLabel = els.todayLabel.textContent;

        dashboard.updateToday(sameDayLater);
        if (els.todayLabel.writes !== 1) {
          throw new Error('same day wrote again: ' + els.todayLabel.writes);
        }
        if (els.todayLabel.textContent !== firstLabel) {
          throw new Error('label changed within one day');
        }

        dashboard.updateToday(nextDay);
        if (els.todayLabel.writes !== 2) {
          throw new Error('next day did not write: ' + els.todayLabel.writes);
        }

        const fresh = makeCtx([]);
        dashboard.setContext(fresh.ctx);
        dashboard.updateToday(nextDay);
        if (fresh.els.todayLabel.writes !== 1) {
          throw new Error('setContext did not reset today cache: '
            + fresh.els.todayLabel.writes);
        }
        console.log('today ok');
        """
    )
