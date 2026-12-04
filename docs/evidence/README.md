# 证据文件

这些文件随 Git 提交，便于老师在仓库内直接核对；`artifacts/` 仍然是本地完整输出目录，已被 `.gitignore` 排除。

| 文件 | 用途 |
| --- | --- |
| `pytest-output.txt` | `python -m pytest -q`（137 项）与 `python -m pytest -q tests/e2e`（3 项）的实际输出 |
| `browser-e2e-output.txt` | `node tests/e2e/overdue.e2e.spec.js` 的 9 项浏览器用例实际输出 |
| `git-log.txt` | 当前提交历史 |
| `opencode-mcp-list.txt` | `opencode mcp list` 显示 context7 与 fetch 均 connected |
| `l4-mcp-call.jsonl` | 2026-11-19 通过 fetch MCP 读取 `/api/courses` 的原始事件 |
| `l4-guard-call.jsonl` | 危险 Remove-Item 在 shell 启动前被拒绝、测试文件仍存在的原始事件 |
| `l3-code-review-head-final.md` | code-reviewer 子代理对 dd55e0d 的审查结论（含必须修改/建议/做得好） |
| `l3-review-response-20261119.md` | 对上述审查的采纳/未采纳处理 |
| `l5-kit-reinstall.txt` | 按修正后的 kit README 在干净项目重新安装后的 27 passed |
| `l5-kit-install-trigger.jsonl` | 干净项目 `ddl-kit-test` 中首条工具调用为 `skill:add-feature` 的原始事件 |
| `l7-context7-call.jsonl` | 2026-11-19 通过 Context7 查询 FastAPI lifespan 的原始事件 |
