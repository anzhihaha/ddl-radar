from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"

TEMPLATE = r"""
const fs = require('fs');
const vm = require('vm');
const window = {};

function makeNode(id) {
  const classes = new Set();
  return {
    id,
    isFragment: false,
    textContent: '',
    hidden: false,
    disabled: false,
    className: '',
    style: {},
    dataset: {},
    attributes: {},
    children: [],
    handlers: {},
    classList: {
      add(name) { classes.add(name); },
      remove(name) { classes.delete(name); },
      contains(name) { return classes.has(name); },
      toggle(name, force) {
        if (force === undefined) {
          if (classes.has(name)) classes.delete(name);
          else classes.add(name);
        } else if (force) {
          classes.add(name);
        } else {
          classes.delete(name);
        }
      },
    },
    setAttribute(name, value) { this.attributes[name] = String(value); },
    getAttribute(name) {
      return Object.prototype.hasOwnProperty.call(this.attributes, name)
        ? this.attributes[name]
        : null;
    },
    append(...children) { this.children.push(...children); },
    appendChild(child) { this.children.push(child); },
    replaceChildren(...children) {
      this.children = [];
      for (const child of children) {
        if (child && child.isFragment) this.children.push(...child.children);
        else if (child) this.children.push(child);
      }
    },
    addEventListener(name, handler) { this.handlers[name] = handler; },
    click() { if (this.handlers.click) this.handlers.click(); },
  };
}

const nodes = new Map();
function nodeFor(id) {
  if (!nodes.has(id)) nodes.set(id, makeNode(id));
  return nodes.get(id);
}

const document = {
  readyState: 'loading',
  listeners: {},
  querySelector(selector) { return nodeFor(selector.replace(/^#/, '')); },
  createElement() { return makeNode('element'); },
  createDocumentFragment() {
    const fragment = makeNode('fragment');
    fragment.isFragment = true;
    return fragment;
  },
  addEventListener(name, handler) { this.listeners[name] = handler; },
};

const consoleErrors = [];
const fakeConsole = {
  log: (...args) => process.stdout.write(args.join(' ') + '\n'),
  error: (...args) => consoleErrors.push(args),
};

let fetchStats = async () => ({
  total: 0, overdue: 0, critical: 0, soon: 0, safe: 0, by_course: [],
});
window.DDLRadarApi = { fetchStats: (...args) => fetchStats(...args) };
window.DDLRadarUi = {
  setText: (element, value) => { element.textContent = String(value); },
};

const context = { window, document, console: fakeConsole, setTimeout };
vm.createContext(context);
vm.runInContext(fs.readFileSync('web/stats.js', 'utf8'), context);

const statsApi = window.DDLRadarStats;
if (!statsApi) throw new Error('window.DDLRadarStats missing');

(async () => {
__TEST__
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
"""


def run_stats(source: str) -> str:
    script = TEMPLATE.replace("__TEST__", source)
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


def test_stats_success_renders_counts_and_clears_errors() -> None:
    run_stats(
        """
        fetchStats = async () => ({
          total: 3,
          overdue: 1,
          critical: 1,
          soon: 1,
          safe: 0,
          by_course: [{ name: '数据结构', count: 3 }],
        });

        const refreshError = document.querySelector('#statsRefreshError');
        refreshError.hidden = false;
        refreshError.textContent = '旧错误';

        await statsApi.loadStats();

        if (document.querySelector('#statTotal').textContent !== '3') {
          throw new Error('total ' + document.querySelector('#statTotal').textContent);
        }
        if (document.querySelector('#statOverdue').textContent !== '1') {
          throw new Error('overdue ' + document.querySelector('#statOverdue').textContent);
        }
        if (document.querySelector('#statCritical').textContent !== '1') {
          throw new Error('critical ' + document.querySelector('#statCritical').textContent);
        }
        if (document.querySelector('#statSoonSafe').textContent !== '1 / 0') {
          throw new Error('soon/safe ' + document.querySelector('#statSoonSafe').textContent);
        }
        if (document.querySelector('#courseStats').children.length !== 1) {
          throw new Error('course rows ' + document.querySelector('#courseStats').children.length);
        }
        if (document.querySelector('#statsError').textContent !== '') {
          throw new Error('stats error should be cleared');
        }
        if (refreshError.textContent !== '' || refreshError.hidden !== true) {
          throw new Error('refresh error should be cleared');
        }
        if (refreshError.classList.contains('is-visible')) {
          throw new Error('refresh error should not be visible');
        }
        console.log('stats success ok');
        """
    )


def test_compute_bar_percent_covers_zero_one_half_over_total_and_negative() -> None:
    run_stats(
        """
        const cases = [
          ['zero', 0, 4, 0],
          ['one', 1, 4, 25],
          ['half', 2, 4, 50],
          ['over total', 5, 4, 100],
          ['negative', -1, 4, 0],
          ['zero total', 1, 0, 0],
        ];

        for (const [label, value, total, expected] of cases) {
          const actual = statsApi.computeBarPercent(value, total);
          if (actual !== expected) {
            throw new Error(label + ': ' + actual);
          }
        }
        console.log('bar percent ok');
        """
    )


def test_stats_boot_runs_only_once_after_dom_ready() -> None:
    run_stats(
        """
        let calls = 0;
        fetchStats = async () => {
          calls += 1;
          return {
            total: 0, overdue: 0, critical: 0, soon: 0, safe: 0, by_course: [],
          };
        };

        const start = document.listeners.DOMContentLoaded;
        if (typeof start !== 'function') {
          throw new Error('DOMContentLoaded listener missing');
        }
        start();
        start();
        await new Promise((resolve) => setTimeout(resolve, 0));

        if (calls !== 1) {
          throw new Error('expected one stats request, got ' + calls);
        }
        if (document.querySelector('#statTotal').textContent !== '0') {
          throw new Error('total ' + document.querySelector('#statTotal').textContent);
        }
        console.log('boot once ok');
        """
    )


def test_initial_failure_shows_retry_and_button_recovers() -> None:
    run_stats(
        """
        fetchStats = async () => { throw new Error('后端挂了'); };

        const start = document.listeners.DOMContentLoaded;
        start();
        await new Promise((resolve) => setTimeout(resolve, 0));

        const error = document.querySelector('#statsError');
        const button = document.querySelector('#statsRefresh');
        if (!error.textContent.includes('后端挂了')) {
          throw new Error('initial error text ' + error.textContent);
        }
        if (!error.textContent.includes('刷新')) {
          throw new Error('initial error should suggest a retry');
        }
        if (!error.classList.contains('is-visible')) {
          throw new Error('initial error class missing');
        }
        if (button.disabled !== false) {
          throw new Error('refresh button should stay clickable after failure');
        }

        fetchStats = async () => ({
          total: 2, overdue: 0, critical: 0, soon: 0, safe: 2, by_course: [],
        });
        button.click();
        await new Promise((resolve) => setTimeout(resolve, 0));

        if (document.querySelector('#statTotal').textContent !== '2') {
          throw new Error('retry total ' + document.querySelector('#statTotal').textContent);
        }
        if (error.textContent !== '') {
          throw new Error('initial error should clear after retry, got ' + error.textContent);
        }
        if (button.disabled !== false) {
          throw new Error('refresh button should be re-enabled after retry');
        }
        console.log('initial retry ok');
        """
    )


def test_refresh_button_shows_busy_state_while_loading() -> None:
    run_stats(
        """
        let resolveFetch;
        fetchStats = () => new Promise((resolve) => {
          resolveFetch = resolve;
        });

        statsApi.bindRefresh();
        const button = document.querySelector('#statsRefresh');
        button.textContent = '刷新';
        button.click();

        if (button.disabled !== true) {
          throw new Error('button should be disabled during refresh');
        }
        if (button.attributes['aria-busy'] !== 'true') {
          throw new Error('aria-busy ' + button.attributes['aria-busy']);
        }
        if (button.textContent !== '刷新中…') {
          throw new Error('busy label ' + button.textContent);
        }

        resolveFetch({
          total: 0, overdue: 0, critical: 0, soon: 0, safe: 0, by_course: [],
        });
        await new Promise((resolve) => setTimeout(resolve, 0));

        if (button.disabled !== false) {
          throw new Error('button should be enabled after refresh');
        }
        if (button.attributes['aria-busy'] !== 'false') {
          throw new Error('aria-busy after refresh ' + button.attributes['aria-busy']);
        }
        if (button.textContent !== '刷新') {
          throw new Error('restored label ' + button.textContent);
        }
        console.log('refresh busy ok');
        """
    )


def test_stats_failure_shows_retry_error_and_success_clears_it() -> None:
    run_stats(
        """
        fetchStats = async () => { throw new Error('后端挂了'); };

        statsApi.bindRefresh();
        const button = document.querySelector('#statsRefresh');
        const refreshError = document.querySelector('#statsRefreshError');

        button.click();
        await new Promise((resolve) => setTimeout(resolve, 0));

        if (!refreshError.textContent.includes('后端挂了')) {
          throw new Error('error text ' + refreshError.textContent);
        }
        if (refreshError.hidden !== false) {
          throw new Error('refresh error should be visible');
        }
        if (!refreshError.classList.contains('is-visible')) {
          throw new Error('refresh error class missing');
        }
        if (button.disabled !== false) {
          throw new Error('refresh button should be re-enabled after failure');
        }
        if (consoleErrors.length !== 1) {
          throw new Error('expected one console error, got ' + consoleErrors.length);
        }

        fetchStats = async () => ({
          total: 0, overdue: 0, critical: 0, soon: 0, safe: 0, by_course: [],
        });
        button.click();
        await new Promise((resolve) => setTimeout(resolve, 0));

        if (refreshError.textContent !== '') {
          throw new Error('error text should be cleared, got ' + refreshError.textContent);
        }
        if (refreshError.hidden !== true) {
          throw new Error('refresh error should be hidden after success');
        }
        console.log('stats failure and retry ok');
        """
    )
