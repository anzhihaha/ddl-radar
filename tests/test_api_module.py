from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = "node"


def run_api(source: str) -> str:
    """Evaluate assertions against web/api.js with a stubbed fetch in Node."""
    script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const window = {{}};
        let fetchImpl = async () => {{
          throw new Error('fetch stub not configured');
        }};
        const context = {{
          window,
          console,
          fetch: (...args) => fetchImpl(...args),
        }};
        vm.createContext(context);
        vm.runInContext(fs.readFileSync('web/api.js', 'utf8'), context);
        const api = window.DDLRadarApi;
        if (!api) throw new Error('window.DDLRadarApi missing');
        (async () => {{
        {source}
        }})().catch((error) => {{
          console.error(error);
          process.exit(1);
        }});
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


def test_api_maps_503_to_a_readable_message() -> None:
    run_api(
        """
        let calls = 0;
        fetchImpl = async (path) => {
          calls += 1;
          if (path !== '/api/stats') {
            throw new Error('unexpected path ' + path);
          }
          return {
            ok: false,
            status: 503,
            json: async () => ({ detail: '数据库暂时不可用，请稍后再试。' }),
          };
        };

        let error;
        try {
          await api.fetchStats();
        } catch (caught) {
          error = caught;
        }

        if (!error) throw new Error('expected fetchStats to reject');
        if (error.status !== 503) throw new Error('status ' + error.status);
        if (error.message !== '服务暂时不可用，请稍后重试') {
          throw new Error('message ' + error.message);
        }
        if (calls !== 1) throw new Error('calls ' + calls);
        console.log('api 503 ok');
        """
    )


def test_api_keeps_non_503_error_details() -> None:
    run_api(
        """
        fetchImpl = async () => ({
          ok: false,
          status: 400,
          json: async () => ({ detail: '标题不能为空' }),
        });

        let error;
        try {
          await api.fetchStats();
        } catch (caught) {
          error = caught;
        }

        if (!error) throw new Error('expected fetchStats to reject');
        if (error.status !== 400) throw new Error('status ' + error.status);
        if (error.message !== '标题不能为空') {
          throw new Error('message ' + error.message);
        }
        console.log('api 400 detail ok');
        """
    )
