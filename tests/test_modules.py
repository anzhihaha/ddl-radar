from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_node(source: str) -> str:
    result = subprocess.run(
        [NODE, "-e", source],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return result.stdout


def test_radar_module_exports_renderer_and_geometry() -> None:
    """The radar module can load without a DOM and exposes its core API."""
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, document: {}, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/time.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/radar.js', 'utf8'), context);
        const api = window.DDLRadarRadar;
        if (!api) throw new Error('window.DDLRadarRadar missing');
        for (const name of ['renderRadar', 'getCourseGroups', 'radarPoint',
                            'resolveRadarDotOverlaps', 'updateRadarSummary']) {
          if (typeof api[name] !== 'function') throw new Error(name + ' missing');
        }
        const point = api.radarPoint(0, 0);
        if (point.x !== 200 || point.y !== 200) {
          throw new Error('radarPoint center mismatch: ' + JSON.stringify(point));
        }
        console.log('radar module ok');
        """
    )
    assert "radar module ok" in output


def test_radar_arc_path_handles_close_to_center_and_large_arc() -> None:
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/radar.js', 'utf8'), context);
        const api = window.DDLRadarRadar;

        const open = api.arcPath(0, Math.PI / 2, 100);
        const expectedOpen = 'M 300.00 200.00 A 100 100 0 0 1 200.00 300.00';
        if (open !== expectedOpen) {
          throw new Error('open arc: ' + open);
        }

        const explicitOpen = api.arcPath(0, Math.PI / 2, 100, {
          closeToCenter: false,
        });
        if (explicitOpen !== expectedOpen) {
          throw new Error('explicit open arc: ' + explicitOpen);
        }

        const closed = api.arcPath(0, Math.PI / 2, 100, {
          closeToCenter: true,
        });
        const expectedClosed =
          'M 200 200 L 300.00 200.00 A 100 100 0 0 1 200.00 300.00 Z';
        if (closed !== expectedClosed) {
          throw new Error('closed arc: ' + closed);
        }

        const largeArc = api.arcPath(0, Math.PI * 1.2, 100);
        const expectedLargeArc =
          'M 300.00 200.00 A 100 100 0 1 1 119.10 141.22';
        if (largeArc !== expectedLargeArc) {
          throw new Error('large arc: ' + largeArc);
        }

        const halfTurn = api.arcPath(0, Math.PI, 100);
        const expectedHalfTurn =
          'M 300.00 200.00 A 100 100 0 0 1 100.00 200.00';
        if (halfTurn !== expectedHalfTurn) {
          throw new Error('180-degree arc: ' + halfTurn);
        }

        console.log('radar arcPath ok');
        """
    )
    assert "radar arcPath ok" in output


def test_radar_radius_fractions_match_the_ring_boundaries() -> None:
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/radar.js', 'utf8'), context);
        const api = window.DDLRadarRadar;
        const day = 24 * 60 * 60 * 1000;
        const now = 1_000_000_000_000;
        api.setContext({ DAY_MS: day });

        const expectedRings = [
          ['24 小时', 1, 0.32],
          ['3 天', 3, 0.56],
          ['7 天', 7, 0.78],
          ['14 天', 14, 1],
        ];
        if (api.RADAR_RINGS.length !== expectedRings.length) {
          throw new Error('ring count: ' + api.RADAR_RINGS.length);
        }
        expectedRings.forEach(([label, days, fraction], index) => {
          const ring = api.RADAR_RINGS[index];
          if (ring.label !== label || ring.days !== days) {
            throw new Error('ring metadata: ' + JSON.stringify(ring));
          }
          if (ring.fraction !== fraction) {
            throw new Error(label + ' ring fraction: ' + ring.fraction);
          }
        });
        if (api.RADAR_RADIUS_FRACTIONS.min !== 0.07) {
          throw new Error('min fraction: ' + api.RADAR_RADIUS_FRACTIONS.min);
        }
        if (api.RADAR_RADIUS_FRACTIONS.max !== 1) {
          throw new Error('max fraction: ' + api.RADAR_RADIUS_FRACTIONS.max);
        }

        const boundaries = [
          ['0', 0, 0],
          ...expectedRings.map(([label, days, fraction]) => [
            label,
            days,
            fraction,
          ]),
        ];
        for (const [label, days, expected] of boundaries) {
          const actual = api.getRadarRadiusFraction(
            { due: now + days * day },
            now,
            0
          );
          if (actual !== expected) {
            throw new Error(label + ' boundary: ' + actual);
          }
        }

        const overdue = api.getRadarRadiusFraction({ due: now - 1 }, now, 0);
        if (overdue !== 0.07) {
          throw new Error('overdue floor: ' + overdue);
        }
        console.log('radar radius fractions ok');
        """
    )
    assert "radar radius fractions ok" in output


def test_radar_apply_status_only_rewrites_a_changed_aria_label() -> None:
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/time.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/radar.js', 'utf8'), context);
        const time = window.DDLRadarTime;
        const api = window.DDLRadarRadar;
        api.setContext({
          getStatus: time.getStatus,
          describeDuration: time.describeDuration,
        });

        const now = 1_000_000_000_000;
        const item = {
          id: 'item-1',
          title: '实验报告',
          course: '数据结构',
          due: now + 5 * 60 * 1000,
        };
        const dot = {
          dataset: {},
          attrs: {},
          writes: 0,
          classList: { toggle() {} },
          setAttribute(name, value) {
            this.writes += 1;
            this.attrs[name] = String(value);
          },
          getAttribute(name) {
            return Object.prototype.hasOwnProperty.call(this.attrs, name)
              ? this.attrs[name]
              : null;
          },
        };

        api.applyRadarDotStatus(dot, item, now);
        if (dot.writes !== 1) {
          throw new Error('first aria-label write: ' + dot.writes);
        }
        if (dot.attrs['aria-label'] !== '数据结构，实验报告，剩 5 分钟') {
          throw new Error('first label: ' + dot.attrs['aria-label']);
        }

        api.applyRadarDotStatus(dot, item, now);
        if (dot.writes !== 1) {
          throw new Error('unchanged label rewrote: ' + dot.writes);
        }

        api.applyRadarDotStatus(dot, item, now + 60 * 1000);
        if (dot.writes !== 2) {
          throw new Error('changed label was not rewritten: ' + dot.writes);
        }
        if (dot.attrs['aria-label'] !== '数据结构，实验报告，剩 4 分钟') {
          throw new Error('changed label: ' + dot.attrs['aria-label']);
        }

        console.log('radar aria label guard ok');
        """
    )
    assert "radar aria label guard ok" in output


def test_radar_time_label_boundaries() -> None:
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/time.js', 'utf8'), context);
        vm.runInContext(fs.readFileSync('web/radar.js', 'utf8'), context);
        const describeDuration = window.DDLRadarTime.describeDuration;
        const api = window.DDLRadarRadar;
        if (typeof api.getRadarTimeLabel !== 'function') {
          throw new Error('getRadarTimeLabel missing');
        }

        const now = 1_000_000_000_000;
        const minute = 60 * 1000;
        const cases = [
          ['now', now, '刚刚逾期'],
          ['1ms overdue', now - 1, '刚刚逾期'],
          ['59.999s overdue', now - 59_999, '刚刚逾期'],
          ['60s overdue', now - minute, '已逾期 1 分钟'],
          ['1ms future', now + 1, '剩不到 1 分钟'],
          ['59.999s future', now + 59_999, '剩不到 1 分钟'],
          ['60s future', now + minute, '剩 1 分钟'],
          ['1h future', now + 60 * minute, '剩 1 小时'],
          ['24h future', now + 24 * 60 * minute, '剩 1 天'],
        ];

        for (const [label, due, expected] of cases) {
          const actual = api.getRadarTimeLabel({ due }, now, describeDuration);
          if (actual !== expected) {
            throw new Error(label + ': ' + actual);
          }
        }
        console.log('radar time label boundaries ok');
        """
    )
    assert "radar time label boundaries ok" in output


def test_card_module_exports_card_renderers() -> None:
    """Card rendering is separated and callable with an explicit context."""
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, document: {}, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/cards.js', 'utf8'), context);
        const api = window.DDLRadarCards;
        if (!api) throw new Error('window.DDLRadarCards missing');
        for (const name of ['createCard', 'applyCardStatus']) {
          if (typeof api[name] !== 'function') throw new Error(name + ' missing');
        }
        console.log('card module ok');
        """
    )
    assert "card module ok" in output


def test_event_module_exports_binder() -> None:
    """Event wiring is separated and callable with an explicit context."""
    output = run_node(
        """
        const fs = require('fs');
        const vm = require('vm');
        const window = {};
        const context = { window, document: {}, console };
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/events.js', 'utf8'), context);
        const api = window.DDLRadarEvents;
        if (!api) throw new Error('window.DDLRadarEvents missing');
        if (typeof api.bindEvents !== 'function') throw new Error('bindEvents missing');
        console.log('event module ok');
        """
    )
    assert "event module ok" in output


def test_index_and_app_wire_the_new_modules() -> None:
    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert 'src="dashboard.js' in index
    assert 'src="radar.js' in index
    assert 'src="cards.js' in index
    assert 'src="events.js' in index
    assert "window.DDLRadarDashboard" in app
    assert "window.DDLRadarRadar" in app
    assert "window.DDLRadarCards" in app
    assert "window.DDLRadarEvents" in app
