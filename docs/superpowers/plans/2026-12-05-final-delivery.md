# Final Course Project Delivery Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在已有 DDL Radar 实现上补齐期末 course project 的证据、机制使用和实习报告。

**Architecture:** 保留 FastAPI + SQLite 同源架构；不重写业务，只补生命周期产出、插件机制、验证证据和报告。

**Tech Stack:** Python 3.13, FastAPI, SQLite, vanilla JS, pytest, Playwright, OpenCode, superpowers skills.

**Spec:** `docs/superpowers/2026-12-05-brainstorming.md`、`docs/DESIGN.md`

## Global Constraints

- 不伪造聊天、测试、分数或截图；所有结果必须能由仓库或命令复现。
- 不改变现有 API 路径与字段；新增行为必须有测试。
- 用户输入不得进入 `innerHTML`；任务数据只由 SQLite 持久化。
- 所有最终验证命令必须在当前工作区重新执行。

## Review Focus

- 155 项测试是否仍在当前工作区通过；
- 浏览器 E2E 是否仍然通过；
- superpowers 技能是否实际安装并出现在 `.agents/skills/`；
- plugin 是否真实放入 `.opencode/plugins/`；
- 报告中的 85.2 分是否对应真实 aieval run 013。

---

### Task 1: 安装 superpowers 技能

**Files:**
- Create: `.agents/skills/brainstorming/SKILL.md` 等
- Create: `skills-lock.json`

- [x] 使用 `npx skills add obra/superpowers --skill ... -a opencode --copy -y`
- [x] 确认 `.agents/skills/` 下出现 7 个技能
- [x] 记录来源和 commit 到 `skills-lock.json`

### Task 2: 补齐生命周期文档

**Files:**
- Create: `docs/superpowers/2026-12-05-brainstorming.md`
- Create: `docs/superpowers/plans/2026-12-05-final-delivery.md`
- Create: `docs/superpowers/debugging/2026-12-05-ical-boundary.md`
- Create: `docs/superpowers/reviews/2026-12-05-code-review.md`
- Create: `docs/superpowers/verification/2026-12-05-final.md`

- [x] 需求与设计
- [x] 实施计划
- [x] 调试记录
- [x] 代码审查
- [x] 完成前验证

### Task 3: 增加实际 plugin

**Files:**
- Create: `.opencode/plugins/guard.ts`
- Create: `docs/PLUGIN.md`

- [x] 把危险命令和 `.env` 编辑的兜底逻辑放入项目插件
- [x] 与 `opencode.json` 权限规则同时保留
- [x] 说明它不替代权限引擎，只是第二层防线

### Task 4: 生成实习报告

**Files:**
- Create: `DDL-Radar-实习报告.docx`
- Create: `DDL-Radar-实习报告.pdf`

- [x] 按通用学校报告结构写项目背景、需求、设计
- [x] 写开发周期和 AI 机制
- [x] 写 TDD 与测试结果
- [x] 写 AI 评估报告摘要（run 013，85.2）
- [x] 写总结体会
- [x] 导出 Word/PDF

### Task 5: 验证与收尾

- [ ] `python -m pytest -q`
- [ ] `python -m pytest -q tests/e2e`
- [ ] `node tests/e2e/overdue.e2e.spec.js`
- [ ] `git diff --check`
- [ ] 提交并确认工作区状态

## 当前状态

Task 1–4 已执行；Task 5 的最后验证在 `docs/superpowers/verification/2026-12-05-final.md` 中记录。
