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
