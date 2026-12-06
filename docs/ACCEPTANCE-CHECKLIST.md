# 本次变更验收清单

更新时间：2026-12-05
范围：前端模块化（time / items / courses / dashboard / ui / toast / empty-state）、`stats.js` 复用 API 客户端、后端 repository 分层、数据库故障 503、单元与浏览器 E2E 扩充、设计与测试文档。

状态说明：

- **通过**：命令已实际执行并得到成功结果。
- **未通过**：已实际执行，结果不满足验收条件。
- **未验证**：缺少当前环境条件，或需要重新评估/外部账号。

## A. 代码与测试

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| A1 | 完整 pytest | `python -m pytest -q` | `155 passed` | 通过 |
| A2 | HTTP 端到端 | `python -m pytest -q tests/e2e` | `3 passed` | 通过 |
| A3 | 浏览器端到端 | `node tests/e2e/overdue.e2e.spec.js` | `9 passed` | 通过 |
| A4 | 前端纯逻辑单测 | `python -m pytest tests/test_time_module.py tests/test_items_module.py tests/test_courses_module.py tests/test_dashboard_module.py tests/test_stats_module.py tests/test_ui_module.py tests/test_empty_state_module.py tests/test_api_module.py tests/test_toast_module.py tests/test_modules.py -q` | 74 项通过（包含在 A1） | 通过 |
| A5 | 数据访问层单测 | `python -m pytest tests/test_db.py tests/test_repository.py -q` | 14 项通过（包含在 A1） | 通过 |
| A6 | 数据库故障处理 | `python -m pytest tests/test_api.py::test_database_failures_return_503_instead_of_500 -q` | 返回 503 与中文提示 | 通过 |
| A7 | 前端模块加载顺序 | `python -m pytest tests/test_rules.py::test_frontend_modules_are_loaded_in_dependency_order -q` | 通过 | 通过 |
| A8 | 后端接口兼容 | 仅把 SQL 移入 `repository.py`；未修改 API 路径与请求/响应字段 | 现有 API 测试通过 | 通过 |

## B. `/stats` 页面显示

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| B1 | 统计页总数/逾期 | `node tests/e2e/overdue.e2e.spec.js` 第 6 个用例 | `total=2`、`overdue=1`、`soon/safe=0 / 1` | 通过 |
| B2 | 课程汇总 | 同上 | `#courseStats` 显示统计课程 | 通过 |
| B3 | 统计页复用 API 客户端 | `python -m pytest tests/test_rules.py::test_stats_page_reuses_the_shared_api_client -q` | `fetch(` 不再出现在 `stats.js` | 通过 |
| B4 | 空数据与错误提示 | 页面保留空状态文案与 `statsError` 区域 | 代码检查通过 | 通过 |

## C. 证据文件与提交包

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| C1 | pytest 输出已更新 | `docs/evidence/pytest-output.txt` | 155 passed + 3 passed | 通过 |
| C2 | 浏览器 E2E 输出已更新 | `docs/evidence/browser-e2e-output.txt` | 9 passed | 通过 |
| C3 | 设计文档可核对 | `docs/DESIGN.md` | 模块边界、分层、关键取舍 | 通过 |
| C4 | 测试说明与数量一致 | `docs/TESTING.md`、`README.md` | 155 / 3 / 9 | 通过 |
| C5 | aieval 评分包 | `.aieval/` | 需重新 `pack → prepare → 评判 → finalize → bundle`，见 D1 | 未验证 |

## D. 尚未验证 / 外部条件

| # | 检查项 | 原因 | 状态 |
| --- | --- | --- | --- |
| D1 | 新 aieval 评分包 | 代码与测试变化后，旧包的 `package_hash` 已不匹配，必须重新打包和评判 | 未验证 |
| D2 | L5 真人同学安装 | 当前证据是 `ddl-kit-test` 干净项目验收，不是真人同学 | 未验证 |
| D3 | L6 GitCode/GitHub 平台 PR | 已推送到 `https://github.com/anzhihaha/ddl-radar`，真实 PR `#1` 的 GitHub Actions PR Check 通过 | 通过 |
| D4 | 非本机浏览器 | 浏览器路径已自动探测，但本次只在 Edge 上实际运行 | 部分验证 |

## 当前结论

**代码分层、纯逻辑单测、HTTP/浏览器 E2E、数据库故障处理和文档均通过。**
需要外部条件或重新评估的项集中在 D1、D2、D4，不影响应用本身运行；D3 已用真实 GitHub 仓库和 PR 完成。
