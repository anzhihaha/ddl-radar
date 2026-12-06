# L1–L7 课后作业对照表

> 依据：课程 PDF 的“课后作业 / 提交物”页面。  
> 更新时间：2026-12-06。当前验证状态：`python -m pytest -q` → **155 passed**；`python -m pytest -q tests/e2e` → **3 passed**；`node tests/e2e/overdue.e2e.spec.js` → **9 passed**。

## L1 — Vibe Coding 是什么

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 安装 OpenCode、连接模型、配置权限 | `opencode.json`：`permissions` 中 edit/shell 默认 ask，并保留危险命令 deny 规则 | 完成 |
| DDL 雷达 v0：添加、删除、排序、临期高亮、一个自选功能 | `提交材料.md`、`screenshots/01-basic.png`、`screenshots/02-radar-search.png`；自选功能为搜索 + 课程雷达 | 完成（历史 v0 材料） |
| 含 HTML 标签的安全检查并修复 | `tests/test_rules.py` 静态检查；`tests/e2e/overdue.e2e.spec.js` 新增浏览器 XSS 标题检查 | 完成 |
| 提示词记录，标出最有效/走偏的一句 | `提交材料.md` 第 2 节；`提交答案.txt` | 完成 |
| 提交物：2 张截图、权限配置、提示词、100 字说明 | 上述文件与 `opencode.json`；100 字说明在 `提交材料.md` 第 3 节 | 完成 |

## L2 — 让 AI 懂你的项目

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| `AGENTS.md`：技术栈、常用命令、至少 3 条可检查约定 | `AGENTS.md`，当前 8 条约定，并已更新前端模块与 E2E 命令 | 完成 |
| 用 Plan agent 先计划后执行，升级为后端版本并要求测试 | `PLAN.md`、`DDL-Radar-实训2提交材料.docx`；FastAPI + SQLite + pytest | 完成 |
| 至少一份规范文件，用 instructions 引入或按需读取，并验证遵守 | `RULES.md` + `opencode.json` 的 `instructions`；`tests/test_rules.py` 验证 R1/R3/R4 | 完成 |
| 至少 3 次有意义的 git 提交 | `git log --oneline` 远超 3 次；见 `docs/evidence/git-log.txt` | 完成 |
| 提交物：文件原文、AI 计划与修改意见、测试截图、git log | `DDL-Radar-实训2提交材料.docx`；测试输出见 `docs/evidence/pytest-output.txt`、`docs/evidence/browser-e2e-output.txt` | 完成（文档可重新导出） |

## L3 — Skill 与 Subagent

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 把重复流程写成 Skill，含 name/description/metadata | `.opencode/skills/add-feature/SKILL.md` | 完成 |
| 不点名 Skill，提新需求，验证自动触发 | `screenshots/l3-skill-trigger.png`；`docs/evidence/l3-skill-plan.md` | 完成 |
| 定义审查子代理，审查最近提交，说明采纳/不采纳 | `.opencode/agents/code-reviewer.md`；`docs/evidence/l3-code-review-head-final.md`、`l3-review-response-20261119.md`、L3 Word 附录 | 完成 |
| 提交物：Skill、子代理、触发截图、审查报告 | `DDL-Radar-L3提交材料.docx` / `.pdf` / `.zip` | 完成 |

## L4 — Hooks 与 MCP

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 接入 MCP Server，完成真实查询/网页操作 | `opencode.json` → `mcp.fetch`；2026-11-19 新会话实际调用 `fetch.fetch` 读取 `/api/courses`，见 `docs/evidence/l4-mcp-call.jsonl` | 完成 |
| 一条必须执行的规则（权限/formatter/插件） | `opencode.json` 的 `permissions` ask + deny 规则；`tests/test_rules.py` | 完成 |
| 故意触发规则，证明生效 | `screenshots/l4-guard-blocked.png`；`docs/evidence/l4-guard-result.md`；2026-11-19 新配置下再次触发，`docs/evidence/l4-guard-call.jsonl` 返回 `Permission denied: shell`，`keep.txt` 仍在 | 完成 |
| 100 字说明为什么适合程序执行 | `DDL-Radar-L4提交材料.docx` 表格；`RULES.md` R4 | 完成 |

## L5 — Plugin 与多 Agent

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 配置整理成可分享工具包（git 仓库 + 安装说明） | `C:\Users\16999\ddl-dev-kit`；README 安装路径已修正；`opencode.json` 已同步当前 MCP/permission 配置 | 完成 |
| 请同学安装并触发 Skill | 最新的 `C:\Users\16999\ddl-kit-final` 按 README 复制安装，`python -m pytest -q` → **155 passed**；2026-12-06 build 会话自动调用 `skill:add-feature`，见 `artifacts/l5-final-trigger-build.jsonl`；旧证据为 `screenshots/l5-kit-install.png`、`docs/evidence/l5-kit-install-trigger.jsonl`。这是干净项目验收环境，不是真人同学 | 已有证据（非真人） |
| 两个 worktree/分支并行开发，合并后测试通过 | `C:\Users\16999\ddl-ics`、`C:\Users\16999\ddl-stats`；合并提交 `a174dd8`、`7343de2` | 完成 |
| 100 字反思 | `docs/L5-REFLECTION.md` | 完成 |

## L6 — 上线自动化与总复盘

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 推到 GitCode 或习惯平台，配置 PR 自动检查 | 已推送到公开 GitHub 仓库：`https://github.com/anzhihaha/ddl-radar`；`.github/workflows/ci.yml` 配置 PR Check；GitHub Actions 在提交 `8754e99` 上 **completed / success** | 完成（真实平台） |
| PR 检查先失败后通过 | 真实 PR：`https://github.com/anzhihaha/ddl-radar/pull/1`；GitHub Actions：`https://github.com/anzhihaha/ddl-radar/actions/runs/47644259597` → **success**；本地检查：`artifacts/l6-final-pr-check.txt` → **155 passed**，**PR CHECK PASSED** | 完成 |
| 约 300 字课程总结 | `docs/L6-SUMMARY.md`；已更新到 v0–L7 阶段 | 完成 |
| 可选项目说明 | `docs/PROJECT-INTRODUCTION.md` | 完成 |

## L7 — 插件生态与推荐

| 作业要求 | 当前实现 / 证据 | 状态 |
| --- | --- | --- |
| 从推荐中挑两个插件/MCP/Skill，实际使用 | **Context7 MCP**：`docs/evidence/l7-context7-call.jsonl` 实际查询 FastAPI lifespan；**docx Skill**：`screenshots/l7-docx.png` 实际读取 L3 Word；当前安装在全局 `C:\Users\16999\.config\opencode\skills\docx` | 完成 |
| 记录装前装后上下文占用 | `docs/evidence/l7-context-measurements.json`：7,186 → 7,187 → 7,404 | 完成 |
| 读源码/配置，说明工具、钩子、命令 | `docs/L7-EVALUATION.md`；`screenshots/l7-context7.png`、`l7-docx.png` | 完成 |
| 约 300 字评测报告，含保留/停用结论 | `docs/L7-EVALUATION.md`；L7 Word / PDF | 完成 |
| 安装和使用截图、上下文对比 | `screenshots/l7-*`、`docs/evidence/opencode-mcp-list.txt` | 完成 |

## 之前已有证据与更严格要求

1. **L5 同学安装**：最新一次在 `ddl-kit-final` 干净项目按 README 安装、跑通 155 项测试，并在 build 会话自动触发 `skill:add-feature`（`artifacts/l5-final-trigger-build.jsonl`）；历史触发证据是 `screenshots/l5-kit-install.png`、`docs/evidence/l5-kit-install-trigger.jsonl` 和 `l5-kit-reinstall.txt`。它是干净项目验收环境，不是一位真人同学。如果老师明确要求真人，仍需找同学按 README 重做并截图。
2. **L6 平台推送**：已推送到 GitHub 公开仓库 `https://github.com/anzhihaha/ddl-radar`，并创建真实 PR `https://github.com/anzhihaha/ddl-radar/pull/1`；GitHub Actions 运行 `47644259597` 已完成且成功。本地复跑 `artifacts/l6-final-pr-check.txt` → 155 passed，`PR CHECK PASSED`；历史证据保留在 `screenshots/l6-pr-check.png`、`docs/evidence/pr-check-failed.txt`、`pr-check.txt`。
3. **L7 docx Skill 当前位置**：第三方 OOXML 整包不放进应用源码；评测时安装路径为 `.agents/skills/docx`，现在同时归档到 `C:\Users\16999\ddl-tools\docx-skill` 并安装到全局 `C:\Users\16999\.config\opencode\skills\docx`。如果老师要求项目目录内可见，可恢复 `.agents/skills/docx`，但会增加仓库体积。
