# Code Review 记录

日期：2026-12-05  
对应机制：`superpowers:requesting-code-review` / 项目 `code-reviewer` 子代理

## 审查对象

- 项目当前 `HEAD` 的 DDL Radar 实现
- 重点：后端校验、前端模块拆分、iCalendar 边界处理、测试与配置
- 参考：`docs/evidence/l3-code-review-head-final.md`、`docs/evidence/l3-review-response-20261119.md`

## 采纳的意见

1. **权限配置使用 `permissions` 有序规则**
   - 把 edit/shell 的 ask 规则放入 `permissions`，保留后续的 allow 和 deny；
   - 由 `tests/test_rules.py` 检查规则结构和权限护栏。

2. **不把单一 MCP schema 写法锁死**
   - 删除“必须没有 `mcp.servers`”的负向断言；
   - 当前使用课程 PDF 和 OpenCode 2.0.30 实际运行的 `mcp.fetch` / `mcp.context7`，README 记录未来迁移提示。

3. **XSS 浏览器测试使用可执行事件属性**
   - 测试标题包含 `<img src=x onerror="window.__xss = 1">`；
   - 断言没有 `b`/`img` 子元素，`window.__xss` 未被设置。

4. **证据进入可核验位置**
   - `docs/evidence` 文件转为 UTF-8；
   - 修复 PowerShell UTF-16 导致 `aieval pack` 把证据当二进制跳过的问题；
   - 14 个被引用文件在仓库、新的 aieval package 和 L1–L7 提交包中均有检查。

## 未采纳的意见

1. **不为 MCP 强行改回 `mcp.servers`**
   - 理由：课程材料和当前 OpenCode 2.0.30 运行使用直挂形式；改回会涉及 timeout 形状和运行验证，风险大于收益。
2. **不为了“拆提交”而改变已经相互依赖的修复组合**
   - 配置、测试和文档的修复属于同一组验证闭环；后续已用独立提交记录。

## 结论

审查发现的真实问题已收敛；当前 155 项 pytest、HTTP E2E 和浏览器 E2E 通过。  
仍需在最终报告中明确：L5 真人同学安装和 L6 平台 PR 属于外部条件，不能把本地验收说成真人/平台证据。
