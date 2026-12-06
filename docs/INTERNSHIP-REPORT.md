# 软件工程课程项目实习报告

## DDL Radar：课程截止日期雷达

---

**姓名：** ____________________  
**学号：** ____________________  
**班级：** ____________________  
**指导教师：** ____________________  
**完成日期：** 2026 年 12 月 5 日

---

## 摘要

本项目以“学生同时管理多门课程截止日期”为真实场景，开发了 DDL Radar。应用把每门课程映射为雷达图的一个扇区，把截止时间映射为圆点到圆心的距离，并用同心环表示 24 小时、3 天、7 天和 14 天。项目从单页 localStorage 版本开始，逐步升级为 FastAPI + SQLite 前后端应用，增加课程筛选、只看逾期、学期统计、iCalendar 导出和可分享的 AI 开发配置。

开发过程使用 OpenCode 与 DeepSeek 模型辅助，采用测试驱动开发、代码审查、端到端验证和可分享 Skill/Agent/MCP/Plugin 机制。最终项目当前包含 155 项 pytest 测试、3 项 HTTP E2E 和 9 项浏览器 E2E；最近一次 AI 评估得分为 **85.4/100**。

**关键词：** Vibe Coding；FastAPI；SQLite；TDD；OpenCode；AI 评估

---

## 一、项目背景、需求分析与系统设计

### 1.1 项目背景

学生通常同时面对多门课程，DDL 分散在通知群、教学平台和课程文档中。普通待办清单只能显示“有哪些任务”，不能直观回答“哪门课最紧急、风险集中在哪”。DDL Radar 的目标是把时间风险变成可视化的课程雷达，并用真实后端保证数据持久化。

### 1.2 用户与使用场景

目标用户是需要在电脑上管理课程作业的学生。典型流程是：

1. 输入课程、任务标题和截止时间；
2. 在雷达图上看到任务落在哪门课的哪个日期环；
3. 用搜索、课程筛选和“只看逾期”缩小范围；
4. 在统计页检查学期任务总量和紧急度分布；
5. 导出 iCalendar 到系统日历。

### 1.3 功能需求

| 类别 | 功能 |
| --- | --- |
| 基础 | 添加、删除、6 秒撤销、按截止时间排序 |
| 风险提示 | 逾期、24 小时内、3 天内、待办分档 |
| 检索 | 关键词搜索、课程筛选、只看逾期 |
| 可视化 | 课程扇区、剩余时间半径、日期同心环、扫描动画 |
| 数据 | FastAPI + SQLite 持久化，刷新不丢数据 |
| 扩展 | 学期统计页、iCalendar 导出 |
| 安全 | Pydantic 校验、XSS 安全渲染、危险命令拒绝 |

### 1.4 系统设计

系统采用同源架构：

```text
浏览器 index.html / stats.html
  filters.js / api.js / time.js / courses.js / items.js
  dashboard.js / radar.js / cards.js / events.js / app.js
                 │ fetch /api/*
                 ▼
FastAPI main.py → repository.py → SQLite
        schemas.py 负责输入校验
```

后端分为路由、数据访问、数据库连接和 Pydantic 模型；前端按纯函数、视图、事件和状态编排拆分。详细设计见 `docs/DESIGN.md`。

### 1.5 关键取舍

- 选择 FastAPI + SQLite，而不是继续 localStorage，因为任务需要跨刷新持久化和服务端聚合；
- 选择物理删除 + 客户端撤销快照，而不是软删除，以保持查询简单；
- 统计聚合放在 `repository.py`，避免统计页和首页各算一套；
- 前端不引入框架和构建步骤，保持低运行门槛；
- 对数据库错误返回 503 和中文提示，而不是裸 500。

---

## 二、开发过程与 AI 机制

### 2.1 开发阶段

| 阶段 | 主要产出 |
| --- | --- |
| v0 | 单页 HTML/CSS/JS，添加、删除、排序、临期高亮、搜索和课程雷达 |
| v1 | FastAPI + SQLite 后端、API 测试、`AGENTS.md`、`RULES.md`、Plan 文档 |
| v2 | 课程筛选、`add-feature` Skill、`code-reviewer` 子代理、MCP 和权限护栏 |
| v3–v4 | 逾期筛选、HTTP E2E、浏览器 E2E、前后端模块拆分 |
| v5 | 学期统计、iCalendar、可分享工具包、自动化 PR 检查 |
| 期末 | superpowers 生命周期证据、Plugin、AI 评估和实习报告 |

### 2.2 AI 编程机制的使用

| 机制 | 项目中的实际使用 |
| --- | --- |
| 记忆文件 | `AGENTS.md` 记录技术栈、目录、命令和可检查约定 |
| Rules | `RULES.md` 与 `opencode.json` 的 `instructions` 约束安全渲染、测试门禁和数据源 |
| Skills | `add-feature` 固定“复述需求 → 失败测试 → 实现 → 验证 → 提交”流程；superpowers 技能覆盖 brainstorm/plan/TDD/debug/review/verification/finishing |
| Subagent | `code-reviewer` 只读审查提交，按必须修改/建议/做得好输出 |
| MCP | `fetch` 读取本机 API，`context7` 查询最新官方文档 |
| Plugin | `.opencode/plugins/guard.ts` 在工具执行前兜底拦截危险命令和 `.env` 修改 |
| 权限 | `opencode.json` 的 `permissions` 对编辑和 shell 默认询问，危险命令和 `.env` 直接拒绝 |

### 2.3 superpowers 生命周期

本项目安装了 `obra/superpowers` 的 7 个技能：

```text
brainstorming
writing-plans
test-driven-development
systematic-debugging
requesting-code-review
verification-before-completion
finishing-a-development-branch
```

对应产出：

- 需求与设计：`docs/superpowers/2026-12-05-brainstorming.md`
- 实施计划：`docs/superpowers/plans/2026-12-05-final-delivery.md`
- 调试记录：`docs/superpowers/debugging/2026-12-05-ical-boundary.md`
- 审查记录：`docs/superpowers/reviews/2026-12-05-code-review.md`
- 完成前验证：`docs/superpowers/verification/2026-12-05-final.md`
- 收尾记录：`docs/superpowers/finishing/2026-12-05-branch.md`

### 2.4 TDD 流程

开发中遵循：

1. 先写能描述新行为的测试；
2. 运行并确认测试失败；
3. 实现最小改动；
4. 重新运行测试；
5. 全量测试通过后提交。

Git 历史中保留成对的测试与实现提交，例如：

- `6db8abe test: cover iCalendar due timestamp boundaries`
- `caea84c fix: reject out-of-range iCalendar due timestamps`
- `c811011 test: expand unit, HTTP and browser end-to-end coverage`
- `fbd2fa9 fix(dashboard): guard missing stat elements and extract title prefix`

---

## 三、TDD 实践与测试结果

### 3.1 测试分层

| 层次 | 覆盖内容 |
| --- | --- |
| API | 创建、列表、排序、删除、422、404、课程、统计、iCalendar |
| 单元 | 时间分档、过滤、课程聚合、空状态、Toast、API 503 映射 |
| 数据层 | SQLite schema、连接、并发写入、聚合查询 |
| 模块 | 前端模块导出、雷达几何、前后端紧急度一致性 |
| HTTP E2E | 真实 uvicorn：创建 → 列表 → 课程 → 统计 → ICS → 页面 → 删除 |
| 浏览器 E2E | 添加、XSS、组合筛选、排序、删除撤销、统计、刷新、导出、校验恢复 |

### 3.2 最终结果

```text
python -m pytest -q
155 passed
```

```text
python -m pytest -q tests/e2e
3 passed
```

浏览器 E2E：

```text
9 项浏览器测试复跑全部通过
```

第一次浏览器复跑时统计页曾出现一次等待超时；复跑 9/9 通过，失败记录保留在 `artifacts/superpowers-final-browser.txt`，没有隐藏。

### 3.3 边界和安全

- `due` 限制为正整数且不超过 iCalendar 可表示上限；
- 导出历史越界记录时跳过并记录 warning；
- 用户标题/课程只能通过 `textContent` 或 `setAttribute` 渲染；
- `.env` 编辑和危险删除命令在程序层拒绝；
- 数据库错误返回 503，不返回裸 500。

---

## 四、AI 评估报告摘要

### 4.1 最新评分

最近一次完整评估为 **aieval run 014**：

| 项目 | 结果 |
| --- | ---: |
| 总分 | **85.4 / 100** |
| 不含答辩 | 85.3 |
| 答辩 | 27 / 30 |
| 置信度 | 高 |

| 维度 | 分数 |
| --- | ---: |
| 工作量 | 72.8 |
| Vibe Coding 技能 | 84.2 |
| 软件开发质量 | 91.0 |
| 产品完成度与规模 | 93.3 |
| 主导与理解 | 89.0 |

### 4.2 评分变化

从早期 **63.3** 提升到 **85.4**，主要改进包括：

- 模块拆分为 filters/time/items/courses/dashboard/radar/cards/events 等；
- 增加前端模块测试、HTTP E2E 和浏览器 E2E；
- 增加 repository 层和 503 错误处理；
- 增加统计页刷新/重试、空状态和异常保护；
- 修复 iCalendar 极端时间戳和证据包 UTF-16 缺失；
- 完成证据归档和验收清单。

### 4.3 评估报告建议

下一轮优先改进：

1. 将实际动手时长从 126.6 分钟提升到 180 分钟以上；
2. 将有效对话轮次从 45 提升到 51；
3. 将反复迭代的模块数从 6 提升到 11；
4. 补真实同学安装证据（L6 的 GitHub 平台 PR 已完成）；
5. 进一步拆分 app.js 和统一前端模块风格。

完整报告：`.aieval/runs/014/report.md`

---

## 五、使用说明

```powershell
cd C:\Users\16999\ddl-radar
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload --port 8000
```

打开 <http://127.0.0.1:8000>，统计页为 `/stats`，API 文档为 `/docs`。

主要命令：

```powershell
python -m pytest -q
python -m pytest -q tests/e2e
node tests/e2e/overdue.e2e.spec.js
```

项目结构、API、测试分层和模块边界见 `README.md`、`docs/DESIGN.md`、`docs/TESTING.md`。

---

## 六、总结与体会

这个项目让我体会到，Vibe Coding 的重点不是把一句需求丢给 AI，而是把目标、约束、验收方式和证据固定下来。Skill 让重复流程可复用，Subagent 让审查有独立上下文，MCP 让 AI 能查真实文档，权限和插件则把危险操作放到程序层拦截；而测试、E2E、AI 评估和验收清单负责回答“它真的能运行吗”。

项目仍有明确不足：L5 的真人同学安装仍属于独立干净环境验证，部分前端模块还可以继续拆分，浏览器 E2E 出现过一次统计页等待超时。L6 已推送到公开 GitHub 仓库并创建真实 PR，GitHub Actions 的 PR Check 通过。后续应优先补齐真实同学安装证据、稳定统计页测试，并继续把状态编排与视图分离。

---

## 附录：关键产出

- `AGENTS.md`、`RULES.md`、`opencode.json`
- `.opencode/skills/add-feature/SKILL.md`
- `.opencode/agents/code-reviewer.md`
- `.opencode/plugins/guard.ts`
- `docs/DESIGN.md`、`PLAN.md`、`docs/TESTING.md`
- `docs/superpowers/`
- `docs/evidence/`
- `.aieval/runs/014/report.md`
- `DDL-Radar-实习报告.docx` / `.pdf`
