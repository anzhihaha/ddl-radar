# L3 code-reviewer 新审查处理（2026-11-19）

审查对象：`dd55e0d fix: align OpenCode config and homework checks with course`  
审查代理：`.opencode/agents/code-reviewer.md`  
原始结论：`docs/evidence/l3-code-review-head-final.md`

## 采纳

1. **权限配置从已废弃的 `permission` 键改为 `permissions` 有序规则**  
   已把 `edit:*`、`shell:*` 的 `ask` 规则放入 `permissions` 数组，并保留后面的 `allow` 与 `deny` 规则；`tests/test_rules.py` 改为断言实际规则数组。重新运行 `opencode mcp list` 显示 context7 / fetch 均 connected；危险 `Remove-Item` 仍返回 `Permission denied: shell`。

2. **删除“必须没有 mcp.servers”的负向断言**  
   测试不再把某一种 schema 写法锁死；当前保留课程 PDF 与 OpenCode 2.0.30 示例使用的 `mcp.fetch` / `mcp.context7` 直挂形式，并在 README 增加“最新 schema 将直挂标为 deprecated，升级时迁移”的说明。

3. **README 不再引用仓库中不存在的 `.agents` / `skills-lock.json`**  
   改为说明评测时安装位置、仓库外归档位置和全局安装位置。

4. **把可核验证据复制到随 Git 提交的 `docs/evidence/`**  
   `pytest-output.txt`、`git-log.txt`、MCP 列表、MCP 调用、guard 触发、Context7 调用和本次审查结论都已放入 `docs/evidence/`；`artifacts/` 仍作为本地完整目录。

5. **XSS 载荷改为会执行的 `img onerror`**  
   浏览器 E2E 现在使用 `<b>XSS 安全测试</b><img src=x onerror="window.__xss = 1">`，同时断言没有 `b`/`img` 子元素且 `window.__xss` 未被设置，比单纯的 `<script>` 更有区分力。

## 未采纳

1. **没有把 MCP 改回 `mcp.servers`**  
   课程 PDF 的 L4/L7 页面和当前 OpenCode 2.0.30 实际运行都使用 `mcp.fetch` / `mcp.context7` 直挂形式；改回后还需要把 timeout 改成对象，且当前运行验证会中断。README 已记录 schema 的 deprecated 提示，作为未来迁移项。

2. **没有为此单独拆一次提交**  
   本次审查发生在作业材料修正阶段，配置、测试和文档是一组相互依赖的变更；已在提交信息中说明范围，后续文档补充单独提交。
