# DDL Radar 设计与架构说明

更新时间：2026-12-05
范围：从 v0 静态页面升级到 FastAPI + SQLite 之后的前端模块化、后端分层与测试策略。

本文记录**模块边界、关键取舍和替代方案**，方便后续维护者（或 AI 工具）在不破坏现有约定的前提下继续迭代。

## 1. 目标与约束

- 单用户本地应用：不需要登录、多租户或分布式部署。
- 前端零框架、零构建：直接由 FastAPI 托管静态文件，降低运行门槛。
- 数据必须跨刷新持久化，且不能再用浏览器 `localStorage` 存任务。
- 关键路径（添加、删除/撤销、筛选、统计、日历导出）要有自动化测试覆盖。
- 危险命令与密钥不进代码；用户输入不得进入 `innerHTML`。

## 2. 总体架构

```text
┌───────────────────────────── 浏览器（同源） ─────────────────────────────┐
│ index.html / stats.html                                                   │
│   filters.js  api.js  time.js  courses.js  items.js  ui.js  toast.js      │
│   dashboard.js  radar.js  cards.js  events.js  empty-state.js  app.js     │
│   stats.html: api.js  ui.js  stats.js                                     │
│                     │ fetch(JSON)                                         │
└─────────────────────┼─────────────────────────────────────────────────────┘
                      ▼
┌──────────────────────────── FastAPI ──────────────────────────────────────┐
│ main.py       路由、请求/响应模型、静态托管、503 错误处理                   │
│ repository.py SQL 查询与聚合（deadlines、课程汇总、学期统计）               │
│ db.py         连接、WAL、busy_timeout、schema                            │
│ schemas.py    Pydantic 输入校验与输出模型                                 │
└──────────────────────────────┬───────────────────────────────────────────┘
                               ▼
                     data/ddl_radar.db（SQLite）
```

同源部署意味着不需要 CORS，也不需要在前端配置 API 地址；`/api/*` 在静态文件挂载之前注册，因此不会被 `StaticFiles` 吞掉。

## 3. 前端模块边界

| 文件 | 职责 | 依赖 |
| --- | --- | --- |
| `web/filters.js` | 课程/关键词/逾期三个纯过滤谓词 | 无 |
| `web/time.js` | 状态分档、时长与日期格式化、默认截止时间 | 无（纯函数） |
| `web/items.js` | API 数据归一化、排序、三滤镜组合与紧急度计数 | `filters.js`、`time.js` |
| `web/courses.js` | 课程汇总与 canonical 课程名 | `filters.js` |
| `web/dashboard.js` | 下一 DDL、统计数字与今日标签读数 | 由 `app.js` 注入上下文 |
| `web/ui.js` | `setText`、表单错误、减少动画偏好、可编辑目标判断 | DOM |
| `web/toast.js` | Toast 显示、计时、撤销按钮与可见状态 | DOM、`window` 定时器 |
| `web/api.js` | JSON 请求封装、错误消息、503 统一提示、`fetchStats` | `fetch` |
| `web/radar.js` | 课程扇区几何、圆点布局与雷达 DOM | `time.js` 常量 |
| `web/cards.js` | 单张 DDL 卡片渲染与状态样式 | `time.js` |
| `web/events.js` | 表单、筛选、删除、键盘事件接线 | 由 `app.js` 注入上下文 |
| `web/empty-state.js` | 筛选空状态的键值文案表与重置文案 | 无（纯查表） |
| `web/app.js` | 状态、编排、渲染调度、删除撤销 | 以上模块 |
| `web/stats.js` | 统计页渲染、百分比与刷新控制 | `api.js`、`ui.js` |

设计原则：

1. **纯逻辑下沉**：时间、过滤、排序、归一化都不碰 DOM，便于用 Node VM 直接做单元测试。
2. **显式上下文**：`radar.js`、`cards.js`、`events.js` 不直接读全局状态，而是通过 `setContext()` / `bindEvents(ctx)` 接收依赖，避免隐式耦合。
3. **单一数据源**：任务只存在 SQLite；前端只缓存一次请求结果，刷新后重新拉取。
4. **状态阈值只定义一次**：前端分档统一走 `time.js` 的 `getStatus` / `STATUS_BOUNDARIES`，列表、雷达和统计不再各写一套；后端 `repository.py` 的同值常量由 `tests/test_urgency_consistency.py` 锁定跨端一致。

## 4. 后端分层

- `main.py` 只做路由与协议转换：校验由 `schemas.py` 完成，SQL 由 `repository.py` 完成。
- `repository.py` 暴露语义化函数：`list_deadlines`、`create_deadline`、`delete_deadline`、`list_courses`、`semester_stats`。
- `db.py` 负责连接参数：`journal_mode = WAL`、`busy_timeout = 5000`、`row_factory = sqlite3.Row`。
- 依赖注入：`create_app(db_path)` 允许测试使用临时数据库；`get_connection` 每个请求打开/关闭连接。

数据库错误（磁盘损坏、锁超时等）由 `sqlite3.Error` 处理器统一转成 **503 + 中文提示**，而不是裸 500。

## 5. 关键取舍

### 5.1 SQLite + 同源 FastAPI，而不是继续 localStorage

- 备选 A：继续用 `localStorage`，零后端。
- 备选 B：独立前端 + 独立后端，配 CORS。
- 选择：FastAPI 直接托管静态文件，SQLite 单文件存储。
- 理由：保留“打开即用”的体验，同时得到真正的持久化、可查询聚合和可测试 API；同源省掉 CORS 与部署配置。

### 5.2 删除 + 6 秒撤销，而不是软删除

- 备选 A：`deleted_at` 软删除，列表默认过滤。
- 备选 B：立即物理删除，前端保留一份快照用于撤销。
- 选择：B。撤销时用同一份字段重新 `POST`，得到新 id。
- 理由：数据模型保持简单，查询不需要到处带 `WHERE deleted_at IS NULL`；代价是撤销后 id 变化，但当前 UI 不依赖稳定 id。

### 5.3 统计聚合放在 repository，而不是前端二次计算

- 备选 A：前端拉全量列表后自己分桶（v0 做法）。
- 备选 B：`/api/stats` 在服务端用 SQL 聚合。
- 选择：B，并让 `/api/courses` 与 `/api/stats` 复用 `list_course_counts()`。
- 理由：统计页与首页看到的是同一份数据；课程分组的大小写/空白规则只实现一次，测试只需覆盖一个入口。

### 5.4 前端拆成 time/items/courses/dashboard/ui，而不是继续堆在 app.js

- 备选 A：保留单文件 `app.js`，靠注释分区。
- 备选 B：按“纯函数 / 视图 / 事件”拆模块。
- 选择：B。`time.js`、`courses.js`、`items.js`、`dashboard.js`、`ui.js`、`toast.js`、`empty-state.js` 负责可复用逻辑，`app.js` 只保留状态与编排。
- 理由：这些逻辑是测试重点，拆出来后可以用 Node VM 在没有浏览器的情况下验证；同时把 `stats.js` 从“自己写 fetch + 自己写 setText”改为复用 `api.js` / `ui.js`，消除重复实现。

### 5.5 错误处理：统一 503，而不是让异常冒泡

- 备选 A：让 SQLite 异常直接 500，前端显示“请求失败（500）”。
- 备选 B：捕获 `sqlite3.Error`，返回 503 与可读提示。
- 选择：B。`api.js` 将 503 统一映射为“服务暂时不可用，请稍后重试”；其他状态优先透出后端 `detail`。
- 理由：数据库暂时不可用是可恢复状态，503 语义正确，也便于测试断言。

## 6. 关键数据流

**创建**：`events.js` 提交 → `app.js` 校验/规范化 → `api.createRemoteDeadline` → `POST /api/deadlines` → `repository.create_deadline` → SQLite → 前端插入状态并重绘雷达。

**筛选**：`app.js` 收集 `query / courseFilter / overdueOnly` → `items.sortItems` → `items.filterItems`（课程 → 逾期 → 关键词）→ 渲染卡片；雷达保留全部课程，只淡化不匹配项。

**统计**：`stats.js` → `api.fetchStats` → `GET /api/stats` → `repository.semester_stats` → 逾期/24h/3 天/待办分桶 + 课程汇总。

**导出**：`GET /api/export.ics` → `repository.list_deadlines` → RFC 5545 转义、75 字节折行、越界时间戳跳过。

## 7. 可测试性设计

- `create_app(db_path)` 注入临时数据库，测试之间互不影响。
- `repository.py` / `db.py` 可脱离 HTTP 直接用 sqlite3 测试。
- 前端纯逻辑模块可在 Node `vm` 中加载，用 `assert` 验证边界；`empty-state.js` 的文案矩阵、`stats.js` 的百分比/刷新状态、`api.js` 的 503 映射和 `radar.js` 的几何函数都有独立单测。
- `api.js` 的单测通过 `fetch` stub 模拟 503 和非 503 响应，不依赖真实后端。
- 浏览器 E2E 每个用例使用独立数据库与独立 uvicorn 进程，浏览器路径自动探测（Edge → Chrome → Chromium），不写死某一台机器。
- HTTP E2E 通过真实端口验证“创建 → 列表 → 课程 → 统计 → ICS → 页面 → 删除”。

## 8. 扩展点

- 新增筛选条件：在 `filters.js` 增加谓词，在 `items.filterItems` 组合，在 `events.js` 接线。
- 新增 API：在 `schemas.py` 定义模型，在 `repository.py` 写查询，在 `main.py` 只做路由。
- 新增统计维度：扩展 `repository.semester_stats` 的返回字段，同步 `StatsOut` 与 `stats.js`。
- 新增页面：放在 `web/`，由 `StaticFiles` 自动托管；如需独立入口，参考 `/stats` 的显式路由。
