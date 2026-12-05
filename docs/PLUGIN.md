# 项目 Plugin：危险操作兜底

路径：`.opencode/plugins/guard.ts`

## 用途

在 OpenCode 的 `tool.execute.before` 事件中检查即将执行的 shell/file 工具：

- `rm -rf` 类命令；
- `Remove-Item -Recurse -Force`；
- 修改 `.env` 文件。

匹配时抛出错误，工具不会继续执行。

## 与权限规则的关系

`opencode.json` 的 `permissions` 是主护栏，在 shell 启动前执行 deny；  
`guard.ts` 是项目内的第二层防线，便于把同一个工具包分享给其他项目。

它不是用来替代权限引擎，也不能替代人工审查。插件和 MCP 都以当前用户身份运行，安装前需要阅读源码。

## 验证

- `opencode.json` 中仍保留 `Remove-Item *`、`rm -rf *`、`rm -fr *` 和 `.env` 的 deny 规则；
- `tests/test_rules.py` 检查这些配置；
- 历史触发证据：`docs/evidence/l4-guard-call.jsonl`。
