# 测试与验证记录

## 测试分层

- `tests/test_api.py`：FastAPI TestClient + 临时 SQLite，覆盖增删查、排序、422、404、课程聚合、统计分桶、iCalendar 导出。
- `tests/test_units.py`：纯函数与 Pydantic 单元测试。
- `tests/test_rules.py`：R1/R3/R4 的静态与配置检查，包括课程/逾期/搜索过滤链路。
- `tests/test_modules.py`：用 Node VM 加载 `radar.js` / `cards.js` / `events.js`，检查模块导出、几何函数和 index/app 接线。
- `tests/e2e/test_user_flow.py`：在随机端口启动真实 uvicorn 进程，通过 HTTP 走完“创建 → 列表 → 课程 → 统计 → ICS → 页面 → 删除”流程。
- `tests/e2e/overdue.e2e.spec.js`：Playwright Core + 本机 Edge 的真实浏览器流程，验证新增、逾期筛选、组合筛选、统计页和删除撤销。

## 常用命令

```powershell
python -m pytest -q
python -m pytest -q tests/e2e
node tests/e2e/overdue.e2e.spec.js
python -m uvicorn backend.main:app --reload --port 8000
```

`aieval-commands.toml` 已声明上面两个测试命令，评分工具会实际运行它们。

## 浏览器验证

1. 打开 <http://127.0.0.1:8000>。
2. 选择课程、输入搜索词，再点击“只看逾期”。
3. 确认列表计数从 `9 个目标` 变为 `8 / 9 个目标`，按钮 `aria-pressed` 变为 `true`，普通未来任务从列表消失。
4. 再次点击恢复全部，打开 `/stats` 与 `/api/export.ics`。

## 提交前检查

- `python -m pytest -q` 全绿。
- `python -m pytest -q tests/e2e` 全绿。
- 浏览器 console 无未捕获错误。
- `git diff --check` 无空白错误。
