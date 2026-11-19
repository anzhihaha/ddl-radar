# L3 code review 处理记录

审查对象：`19e1e7b feat: add course filter and course list API`  
审查方式：OpenCode 新会话调用 `code-reviewer` 只读子代理  
审查时测试：24 passed  
修复提交：`c9f582d fix: address course filter review findings`  
后续：L4 增加配置守卫测试，当前完整测试集 **27 passed**

## 必须修改

| # | 意见 | 处理 | 原因 / 证据 |
| --- | --- | --- | --- |
| 1 | `GROUP BY course COLLATE NOCASE` 的裸 `course` 列取值不确定 | 采纳 | 改为 `MIN(course) AS name`，并增加大小写/空白合并测试 |
| 2 | `COLLATE NOCASE` 分组语义没有测试 | 采纳 | 新增 `test_list_courses_groups_case_and_whitespace_variants` |

## 建议

| # | 意见 | 处理 | 原因 / 证据 |
| --- | --- | --- | --- |
| 1 | 静态规则断言约束力不足 | 采纳 | 增加 `matchesCourseFilter`、搜索管道与 change 监听断言 |
| 2 | `typeof entry === "object"` 未防 `null` | 采纳 | 加入 `entry !== null` 守卫 |
| 3 | `refreshCourseSummaries` 旧响应可能覆盖新列表 | 采纳 | 使用递增 `courseSummariesRequestId` 丢弃过期响应 |
| 4 | 新增 DDL 时静默清空课程筛选 | 保留 | 有意为之：确保新任务立即可见；代码中已加注释说明 |
| 5 | “清除筛选”实际会清掉关键词 | 采纳 | 改为“清除全部筛选” |
| 6 | `label for` 与 `aria-label` 冗余；缺 disabled 样式 | 采纳 | 移除冗余 `aria-label`，补 `:disabled` 样式 |
| 7 | 非匹配分支未复位 `searchEmptyHeading` | 采纳 | 在 else 分支复位标题 |
| 8 | `visibleCourseCount` 重复赋值 | 采纳 | 删除 `render()` 中的重复赋值 |

## 结论

审查代理原结论为“可以合并；唯一希望合入前处理的是 `/api/courses` 组名确定性和测试”。两条必须修改均已处理，其余建议除“新增时清空筛选”外均采纳。修复后全量测试通过，工作区保持可提交状态。
