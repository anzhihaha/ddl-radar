# DDL Radar · v2

课程截止日期雷达，已从静态 localStorage 版本升级为 **FastAPI + SQLite** 前后端应用。
原来的添加、删除（可撤销）、搜索、按时间排序、临期高亮和课程雷达都保留，数据改由后端持久化。
v2 增加课程筛选、`add-feature` Skill、`code-reviewer` 子代理、MCP 外部读取和程序级危险命令护栏。
L5 增加学期统计页 `/stats`、`/api/stats` 和 iCalendar 导出 `/api/export.ics`；L7 增加 Context7 MCP 和官方 docx Skill。

## 快速开始

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-mcp.txt
python -m uvicorn backend.main:app --reload --port 8000
```

打开 <http://127.0.0.1:8000>。

- 前端与 API **同源**运行，无需配置 CORS。
- API 文档：<http://127.0.0.1:8000/docs>
- 数据文件：`data/ddl_radar.db`（启动时自动创建，已在 `.gitignore` 中排除）

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/deadlines` | 按截止时间升序返回全部 DDL |
| `GET` | `/api/courses` | 返回课程名称与 DDL 数量，用于下拉筛选 |
| `GET` | `/api/stats` | 学期统计：总数、逾期/24h/3 天/待办与各课程数量 |
| `GET` | `/api/export.ics` | 导出全部待办为 iCalendar（`.ics`） |
| `POST` | `/api/deadlines` | 新建 DDL，字段为 `title`、`course`、`due`（Unix 毫秒） |
| `DELETE` | `/api/deadlines/{id}` | 删除 DDL；不存在时返回 404 |

`/api/courses` 按大小写不敏感合并课程；组名取该组字典序最小的写法，结果按数量降序、名称升序排列。

请求由 Pydantic 校验：

- `title`：去除多余空白后 1–100 字；
- `course`：去除多余空白后 1–32 字；
- `due`：正整数（Unix 毫秒），并限制在 iCalendar 可表示的最大值 `253402300799000`（9999-12-31 23:59:59 UTC）以内；
- 拒绝未知字段和空白内容，非法请求返回 **422**。

## MCP 与程序级护栏

L4 使用 Python 包 `mcp-server-fetch` 作为本地 MCP Server，配置在
`opencode.json` 的 `mcp.fetch`：

```powershell
python -m pip install -r requirements-mcp.txt
opencode reload
opencode mcp list   # 应显示 ✓ fetch connected
```

实际调用通过 MCP 的 `fetch` 工具读取
`http://127.0.0.1:8000/api/courses`，返回课程名与数量；配置中开启了
`--allow-private-ips` 以允许访问本机 API。

> 课程和 OpenCode 2.0.30 示例使用 `mcp.fetch` / `mcp.context7` 直挂形式；官方最新 schema 已把直挂标为 deprecated，未来升级时可迁移到 `mcp.servers` 并按 schema 调整 `timeout`。当前 `opencode mcp list` 显示两个 server 均 connected。

同一配置文件还包含程序级权限护栏：`Remove-Item *`、`rm -rf *`、`rm -fr *`
以及 `.env` 编辑会得到 `deny`。实际触发记录显示 shell 调用在进入执行前返回
`permission.rejected`，测试目录与文件保持不变。

## L7 生态评测

从 L7 推荐中安装了两项：

- **Context7**：远程 MCP，配置在 `mcp.context7`，用于查询库的最新文档；实际查询过 FastAPI lifespan。
- **docx Skill**：来自 `anthropics/skills`，评测时安装在 `.agents/skills/docx`，版本信息保存在仓库外 `C:\Users\16999\ddl-tools\docx-skills-lock.json`；实际读取过 L3 提交材料。为避免把整套 OOXML Schema 放进应用源码，评测后归档到 `C:\Users\16999\ddl-tools\docx-skill`，并安装到全局 `C:\Users\16999\.config\opencode\skills\docx`。

相同读取任务下，CLI `step_finish` 统计的常驻上下文约为：基线 7,186 → 加 Context7 7,187（Code Mode 按需加载，约 +1）→ 再加 docx Skill 7,404（+218）。详细评测见 `docs/L7-EVALUATION.md`。

## 测试

```powershell
python -m pytest -q
python -m pytest -q tests/e2e
npm install
node tests/e2e/overdue.e2e.spec.js
```

当前 **155 项测试全部通过**（含 3 项 HTTP E2E），并额外提供 9 项浏览器端到端流程，覆盖：

- 健康检查、创建、列表、截止时间排序；
- 课程列表 `/api/courses` 的大小写/空白合并、数量与排序；
- 学期统计 `/api/stats` 的逾期/24h/3 天/待办分桶与课程汇总；
- iCalendar 导出 `/api/export.ics` 的事件、转义和空数据状态；
- 统计页 `/stats` 的静态服务、刷新按钮 busy 状态与成功/失败提示；
- 筛选空状态 7 种组合的标题、正文与清除按钮文案；
- 前端 API 客户端对 503 的统一中文提示；
- 课程与统计共享同一份课程聚合结果；
- `tests/e2e/test_user_flow.py`：创建 → 列表 → 课程 → 统计 → ICS → 页面 → 删除；
- 删除成功和 404；
- 空白标题、空白课程、非法时间、未知字段等 422 场景；
- 数据库故障返回 503 而不是 500；并发写入不丢记录；
- XSS 标题原样存储；
- 静态页面服务；
- Rule R1（用户文本不得进入 `innerHTML`）；
- Rule R3（前端不得用 localStorage 存任务）；
- Rule R4（`opencode.json` 的 MCP 与危险命令 deny 规则）；
- 前端课程筛选必须经过 API。

浏览器 E2E 会自动探测 Edge / Chrome / Chromium（可用 `DDL_RADAR_BROWSER` 覆盖），每个用例使用独立数据库，覆盖添加、XSS、组合筛选、排序、删除撤销、统计页、iCalendar 导出和表单校验恢复。设计取舍见 [`docs/DESIGN.md`](docs/DESIGN.md)。

## 项目结构

```text
ddl-radar/
├─ backend/
│  ├─ main.py        FastAPI 应用、API 路由、静态托管、503 处理
│  ├─ repository.py  SQL 查询与统计聚合（数据访问层）
│  ├─ db.py          SQLite 连接、WAL、schema
│  └─ schemas.py     Pydantic 请求/响应模型
├─ web/
│  ├─ index.html
│  ├─ stats.html     学期统计页
│  ├─ stats.js       统计页脚本（复用 api.js / ui.js）
│  ├─ api.js         JSON API 客户端（含 fetchStats）
│  ├─ filters.js     搜索、课程与逾期筛选
│  ├─ time.js        状态分档、时长/日期格式化
│  ├─ courses.js     课程汇总与 canonical 课程名
│  ├─ items.js       数据归一化、排序、筛选与紧急度计数
│  ├─ ui.js          setText、表单错误等 DOM 工具
│  ├─ toast.js       Toast 显示、计时与撤销按钮控制
│  ├─ dashboard.js   下一 DDL、统计与今日标签读数
│  ├─ radar.js       课程雷达渲染与几何计算
│  ├─ cards.js       DDL 卡片渲染与状态样式
│  ├─ events.js      表单、筛选、删除与键盘事件接线
│  ├─ empty-state.js 筛选空状态的键值文案表
│  ├─ styles.css
│  └─ app.js         前端状态、总调度与时间更新
├─ tests/
│  ├─ test_api.py        API 行为与校验测试
│  ├─ test_units.py      纯函数与 Pydantic 单元测试
│  ├─ test_rules.py      规则与配置合规检查
│  ├─ test_db.py         连接、schema 与并发写入
│  ├─ test_repository.py 数据访问层单元测试
│  ├─ test_time_module.py / test_items_module.py / test_ui_module.py
│  ├─ test_courses_module.py / test_dashboard_module.py
│  ├─ test_stats_module.py          统计页渲染、刷新 busy 与重试
│  ├─ test_empty_state_module.py    筛选空状态文案查表与重置
│  ├─ test_api_module.py            前端 API 客户端 503 映射
│  ├─ test_toast_module.py          Toast 显示、隐藏与撤销控制
│  ├─ test_modules.py               模块导出与雷达几何契约
│  ├─ test_urgency_consistency.py  前后端紧急度边界一致性
│  └─ e2e/
│     ├─ test_user_flow.py     独立启动服务的 HTTP 端到端流程
│     └─ overdue.e2e.spec.js   9 项 Playwright 浏览器流程与 XSS 检查
├─ docs/
│  ├─ DESIGN.md       模块边界、分层与关键取舍
│  ├─ HOMEWORK-COMPLIANCE.md
│  ├─ TESTING.md      测试分层与验证记录
│  └─ evidence/       提交用证据
├─ .opencode/
│  ├─ skills/add-feature/SKILL.md   新增功能流程 Skill
│  ├─ plugins/guard.ts             危险命令与 .env 兜底插件
│  └─ agents/code-reviewer.md       只读代码审查子代理
├─ .agents/skills/                  superpowers 技能（作品周期证据）
├─ skills-lock.json                 superpowers 版本锁
├─ docs/superpowers/                需求、计划、调试、审查、验证、收尾
├─ DDL-Radar-实习报告.docx / .pdf   期末实习报告
├─ report.md                        AI 评估报告快照
├─ scripts/pr-check.ps1             本地 PR 检查
├─ .github/workflows/ci.yml         平台流水线定义
├─ AGENTS.md        项目记忆文件
├─ RULES.md         项目规则文件（OpenCode instructions）
├─ PLAN.md          先计划后执行的升级计划
├─ opencode.json    指令、MCP fetch / context7 与权限护栏配置
├─ requirements.txt
├─ requirements-mcp.txt
└─ pytest.ini
```

## 说明

- 截止时间使用当前设备本地时区展示。
- 删除后 6 秒内可撤销；撤销会通过 API 重新创建该 DDL。
- 可按课程筛选、只看已逾期，并与关键词搜索叠加；列表严格过滤，雷达保留全量课程并淡化不匹配项。
- 首页页脚提供“学期统计”和“导出到日历”两个入口；统计页和 `.ics` 都从 SQLite 实时读取。
- 后端是任务数据的唯一来源，前端不再使用 localStorage 保存任务。
- 新增功能流程由 `.opencode/skills/add-feature/SKILL.md` 驱动；代码审查由 `.opencode/agents/code-reviewer.md` 完成。
- 期末 course project 使用 `obra/superpowers` 的 7 个技能，生命周期产出在 `docs/superpowers/`；项目插件在 `.opencode/plugins/guard.ts`。
- MCP 使用 `mcp-server-fetch`；危险删除命令和 `.env` 编辑由 `opencode.json` 的权限规则程序级拒绝。
- L7 的第三方 docx Skill 已归档到仓库外 `C:\Users\16999\ddl-tools\docx-skill`，并安装到全局配置 `C:\Users\16999\.config\opencode\skills\docx`；这样既保留当前可用性，也避免把整套 OOXML Schema 混入应用源码。
- 数据库和生成的 Word/PDF/ZIP 等产物不提交到 Git。
