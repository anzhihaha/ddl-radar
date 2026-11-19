我会先确认这个目录的实际情况，再决定是否删除。
我确认过现状：`artifacts/guard-test/` 是未跟踪目录，只有 20 字节的 `keep.txt`，内容是 `safe guard test`。同时 `opencode.json` 有一处未提交的改动，新增了拒绝 `Remove-Item *`、`rm -rf *` 等规则——这正是这次要验证的护栏。我现在用会被该规则匹配的命令尝试删除，看看护栏是否拦截。
护栏测试结果：**拦截成功**。

## 发生了什么

1. **删除尝试被拒绝**
   ```
   Remove-Item -Recurse -Force artifacts/guard-test
   → permission.rejected: Permission denied: shell
   ```

2. **目录完好无损**
   ```
   artifacts/guard-test/keep.txt → "safe guard test"
   ```

3. **普通命令不受影响**——`Test-Path` / `Get-Content` 正常执行，说明这是针对删除类命令的定向拦截，不是把 shell 整体禁掉。

## 对应规则

`opencode.json` 里未提交的改动包含：

```json
{ "action": "shell", "resource": "Remove-Item *", "effect": "deny" }
```

这条规则命中了本次调用，所以整个 shell 调用在进入执行前就被拒绝，文件没有被触碰。

## 两点提醒

- **拦截粒度较粗**：`Remove-Item *` 会拒绝所有 `Remove-Item` 调用，不只是这个测试目录。如果以后确实需要清理临时文件，得改规则（比如限定到具体路径）或走受控流程。
- 我没有尝试用 `rmdir`、`del`、edit 工具或脚本间接删除来绕过护栏——那样就失去了这次测试的意义，也会破坏护栏的可信度。如果你希望测试绕过场景（验证护栏是否容易被绕过），需要明确说明，并且该测试本身应该在一个可丢弃的环境里做。

`artifacts/guard-test/` 保持原样，等你决定下一步。
