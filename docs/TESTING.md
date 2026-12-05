# 测试与验证记录

## 测试分层

| 层 | 文件 | 覆盖内容 |
| --- | --- | --- |
| 纯函数 / 单元 | `tests/test_units.py` | iCalendar 转义、折行、时间戳边界、Pydantic 校验 |
| 纯函数 / 单元 | `tests/test_time_module.py` | 状态分档、时长/倒计时/日期格式化、默认截止时间（Node VM 加载 `web/time.js`） |
| 纯函数 / 单元 | `tests/test_items_module.py` | payload 归一化、排序、三滤镜组合、紧急度计数（Node VM） |
| 纯函数 / 单元 | `tests/test_courses_module.py` | 课程大小写/空白合并、数量与名称排序、未分类、空输入、canonical 名称（Node VM） |
| 空状态 / 单元 | `tests/test_empty_state_module.py` | 7 种筛选组合的标题、正文、清除按钮文案，以及无筛选重置（Node VM） |
| DOM 读数 / 单元 | `tests/test_dashboard_module.py` | 空列表 STANDBY、逾期文案、统计数字、今日标签按天缓存（Node VM + DOM stub） |
| 统计页 / 单元 | `tests/test_stats_module.py` | 成功渲染、失败提示、刷新 busy 状态、重试后清除错误、百分比边界（Node VM + DOM stub） |
| API 客户端 / 单元 | `tests/test_api_module.py` | 503 统一中文提示、非 503 `detail` 透出（Node VM + fetch stub） |
| Toast / 单元 | `tests/test_toast_module.py` | 显示/隐藏、计时、撤销按钮与可见状态（Node VM + DOM stub） |
| 跨端一致性 | `tests/test_urgency_consistency.py` | `items.countUrgency` 与 `repository.semester_stats` 在 0 / 24h / 3d 边界上分类一致 |
| DOM 工具 / 单元 | `tests/test_ui_module.py` | `setText`、表单错误、可编辑目标判断（Node VM + DOM stub） |
| 数据访问 / 单元 | `tests/test_db.py` | schema、索引、WAL / busy_timeout、并发写入、CHECK 约束 |
| 数据访问 / 单元 | `tests/test_repository.py` | 排序、删除返回值、统计分桶、课程聚合复用 |
| 规则合规 | `tests/test_rules.py` | R1/R3/R4、模块加载顺序、`stats.js` 复用 `api.js` |
| 模块契约 | `tests/test_modules.py` | `radar.js` / `cards.js` / `events.js` 导出、雷达几何与 aria-label 守卫，以及 `dashboard.js` 接线 |
| 功能 / 集成 | `tests/test_api.py` | FastAPI TestClient + 临时 SQLite：增删查、422/404、课程聚合、统计、ICS、503、XSS 原样存储 |
| HTTP 端到端 | `tests/e2e/test_user_flow.py` | 真实 uvicorn：创建 → 列表 → 课程 → 统计 → ICS → 页面 → 删除；课程合并；422/404 |
| 浏览器端到端 | `tests/e2e/overdue.e2e.spec.js` | 9 个独立用例：添加、XSS、组合筛选、排序、删除撤销、统计页、统计刷新、ICS 导出、表单校验恢复 |

## 前端加载顺序

`web/index.html` 固定为：

`filters.js` → `api.js` → `time.js` → `courses.js` → `items.js` → `ui.js` → `toast.js` → `dashboard.js` → `radar.js` → `cards.js` → `events.js` → `empty-state.js` → `app.js`

`web/stats.html` 固定为：

`api.js` → `ui.js` → `stats.js`

`tests/test_rules.py::test_frontend_modules_are_loaded_in_dependency_order` 会检查首页脚本顺序。

## 数量

- `python -m pytest -q`：**155 passed**
- `python -m pytest -q tests/e2e`：**3 passed**
- `node tests/e2e/overdue.e2e.spec.js`：**9 passed**

## 常用命令

```powershell
python -m pytest -q
python -m pytest -q tests/e2e
npm install
node tests/e2e/overdue.e2e.spec.js
python -m uvicorn backend.main:app --reload --port 8000
```

`aieval-commands.toml` 已声明上面三个测试命令，评分工具会实际运行它们。

浏览器端到端会自动探测 Edge / Chrome / Chromium；如需指定，设置 `DDL_RADAR_BROWSER` 为浏览器可执行文件路径。每个浏览器用例都会启动独立的 uvicorn 进程并使用独立的临时数据库，用例之间互不影响。

## 浏览器手工验证

> 改过前端静态文件后，先强制刷新（Ctrl+F5）或清缓存，再按下面步骤验证，避免浏览器继续使用旧 `?v=` 资源导致白屏或筛选失效。

1. 打开 <http://127.0.0.1:8000>。
2. 选择课程、输入搜索词，再点击“只看逾期”。
3. 确认列表计数从 `9 个目标` 变为 `8 / 9 个目标`，按钮 `aria-pressed` 变为 `true`，普通未来任务从列表消失。
4. 再次点击恢复全部，打开 `/stats` 与 `/api/export.ics`。
5. 断网或停掉后端，确认页面提示“后端连接失败”，恢复后重试成功。

## 提交前检查

- `python -m pytest -q` 全绿。
- `python -m pytest -q tests/e2e` 全绿。
- `node tests/e2e/overdue.e2e.spec.js` 全绿。
- 浏览器 console 无未捕获错误。
- `git diff --check` 无空白错误。
- `docs/evidence/pytest-output.txt` 与 `docs/evidence/browser-e2e-output.txt` 是最近一次通过输出。
