# L6 课程总结

DDL Radar 从 v0 到现在经历了五个阶段。v0 是纯静态页面，数据存在 localStorage，完成添加、删除、排序和临期高亮；v1 把任务迁到 FastAPI + SQLite，前后端同源并补上 API 测试；v2 增加课程筛选、`add-feature` Skill、只读 `code-reviewer` 子代理、MCP 外部读取和程序级危险命令护栏；v3 增加逾期筛选、HTTP/浏览器 E2E 和安全渲染检查；L5 再增加学期统计 `/stats`、iCalendar 导出和可分享的 `ddl-dev-kit`，并用两个 worktree 并行开发后合并。L6 把项目推送到 GitHub 公开仓库 `anzhihaha/ddl-radar`，用 `demo/pr-check-final` 分支创建 Pull Request #1，并让 GitHub Actions 的 PR Check 自动跑通，L7 评测 Context7 MCP 与 docx Skill。最大的变化不是功能数量，而是每次改动都要先写测试、再验证、最后提交。

对我帮助最大的机制是 `add-feature` Skill 配合测试门禁。它把“复述需求→先写失败测试→实现→跑全量测试→浏览器验证→提交”固定成流程，减少了我反复向 AI 解释规则的次数；R2 测试门禁则保证课程筛选、统计、导出和 E2E 这些新功能没有破坏旧行为。权限规则和 MCP 也很重要，但它们更多是安全保障和外部能力，真正让开发稳定的是可复用的流程和能自动验证的测试。

如果继续迭代，我希望把统计页补上“完成状态”，让完成率有意义；同时给 GitHub Actions 增加更细的浏览器 E2E 任务。当前全量测试为 155 passed，浏览器 E2E 也通过，GitHub Actions 的 PR Check 已成功完成。
