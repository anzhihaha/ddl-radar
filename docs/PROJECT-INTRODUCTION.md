# DDL Radar 项目简介

DDL Radar 是一个把课程截止日期变成“雷达”的本地 Web 应用：每门课是一个扇区，DDL 越接近当前时间，圆点越靠近圆心。项目从单页静态版本逐步长成 FastAPI + SQLite 前后端应用。

## 技术栈

- 前端：语义化 HTML5、CSS3、原生 JavaScript、SVG 雷达，无框架。
- 后端：FastAPI + SQLite，前后端同源运行。
- 测试：pytest + FastAPI TestClient。
- AI 开发环境：OpenCode 2.0.30，项目配置在 `.opencode/` 和 `opencode.json`。

## 功能

- 添加、删除（6 秒撤销）DDL；
- 截止时间升序/降序、24 小时/3 天/逾期高亮；
- 关键词搜索、课程下拉筛选、课程雷达扫描动画；
- 学期统计 `/stats`：总数、逾期、24 小时、3 天、待办与各课程数量；
- iCalendar 导出 `/api/export.ics`；
- 后端 SQLite 持久化，刷新页面不丢数据。

## 快速开始

```powershell
cd C:\Users\16999\ddl-radar
python -m pip install -r requirements.txt
python -m pip install -r requirements-mcp.txt
python -m uvicorn backend.main:app --reload --port 8000
```

打开 <http://127.0.0.1:8000>；API 文档在 `/docs`。

## 测试

```powershell
python -m pytest -q
```

## 目录

```text
backend/       FastAPI 路由、SQLite schema、Pydantic 模型
web/           页面、样式、API 客户端、筛选、雷达、卡片、事件、统计页
tests/         API、规则、HTTP E2E 与浏览器 E2E
.opencode/     add-feature Skill、code-reviewer 子代理
opencode.json  指令、permission/permissions、MCP fetch 与 context7
scripts/       本地 PR 检查
.github/       PR 测试流水线
```

## 给新同学

先看 `AGENTS.md` 和 `RULES.md`，再读 `backend/main.py`、`web/app.js` 和 `tests/test_api.py`。修改 API 时先写失败测试，最后运行全量测试；不要将用户输入拼进 `innerHTML`，也不要把任务数据存到 `localStorage`。
