# 本次变更验收清单

更新时间：2026-11-19  
范围：前端模块拆分、iCalendar 极端时间戳处理、`docs/evidence` 与提交包证据完整性。

状态说明：

- **通过**：命令已实际执行并得到成功结果。
- **未通过**：已实际执行，结果不满足验收条件。
- **未验证**：缺少当前环境条件，或需要重新评估/外部账号。

## A. 代码与测试

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| A1 | 完整 pytest | `python -m pytest -q` | `52 passed in 8.22s` | 通过 |
| A2 | HTTP 端到端 | `python -m pytest -q tests/e2e` | `1 passed in 6.27s` | 通过 |
| A3 | 浏览器端到端 | `node tests/e2e/overdue.e2e.spec.js` | `E2E browser flow passed` | 通过 |
| A4 | 前端模块契约测试 | `python -m pytest tests/test_modules.py -q` | 4 项通过（包含在 A1） | 通过 |
| A5 | iCalendar 边界测试 | `python -m pytest tests/test_api.py::test_export_ics_rejects_due_beyond_ical_range tests/test_api.py::test_export_ics_accepts_last_supported_due tests/test_api.py::test_format_ical_utc_rejects_out_of_range_timestamp -q` | 3 项通过 | 通过 |
| A6 | 后端接口兼容 | 仅新增 `due` 上限校验与导出防御；未修改 API 路径、请求/响应字段 | 现有 API 测试通过 | 通过 |

## B. `/stats` 页面显示

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| B1 | 0 条 DDL | `node C:\Users\16999\AppData\Local\Temp\opencode\check_stats_states.js` | 总数 0，逾期/24h/3d/待办均为 0，显示空状态文案 | 通过 |
| B2 | 1 条 DDL | 同上 | 总数 1，24 小时内 1，`数据结构` 1 条 | 通过 |
| B3 | 多门课程 | 同上 | 总数 4；逾期/24h/3d/待办各 1；`C语言 2`、`Web安全 1`、`数据结构 1` | 通过 |
| B4 | 控制台资源 | 同上 | 仅 favicon 404；`/stats` 统计数据和 DOM 正常 | 通过（有非功能提示） |

## C. 证据文件与提交包

| # | 检查项 | 实际命令 | 结果 | 状态 |
| --- | --- | --- | --- | --- |
| C1 | `docs/evidence` 引用文件存在 | `python C:\Users\16999\AppData\Local\Temp\opencode\audit_evidence_refs.py` | 14/14 存在 | 通过 |
| C2 | 证据文件不是 UTF-16/二进制 | Python 字节检查 | `UTF16_OR_BINARY []` | 通过 |
| C3 | `package-check2` 包含全部引用 | 同上审计 | 14/14 存在 | 通过 |
| C4 | L1–L7 提交包包含全部引用 | `python C:\Users\16999\AppData\Local\Temp\opencode\audit_manual_zips.py` | 7 个包均为 `missing []` | 通过 |
| C5 | `docs/evidence` 测试输出是最新的 | `docs/evidence/pytest-output.txt` | 52 passed + 1 passed | 通过 |
| C6 | 旧 aieval 评分快照 | `.aieval/submission-ddl-radar-20261119-1609.zip` | 仍缺 7 个证据文件 | **未通过** |

## D. 尚未验证 / 外部条件

| # | 检查项 | 原因 | 状态 |
| --- | --- | --- | --- |
| D1 | 新 aieval 评分包 | 旧 zip 的 `package_hash` 与旧报告绑定；不能用塞文件的方式修复，需要重新 `pack → prepare → 评判 → finalize → bundle` | 未验证 |
| D2 | L5 真人同学安装 | 当前证据是 `ddl-kit-test` 干净项目验收，不是真人同学 | 未验证 |
| D3 | L6 GitCode/GitHub 平台 PR | 当前只有本地 bare remote 和本地 PR 检查，没有平台账号凭据 | 未验证 |
| D4 | 非 Edge 浏览器 | 当前浏览器 E2E 只使用本机 Edge | 未验证 |
| D5 | 工作区完全干净 | `.opencode/skills/aieval/` 和 `AIEVAL-README.md` 仍为未跟踪文件，属于评估工具 | 未验证/非业务代码 |

## 当前结论

**代码、/stats、证据仓库和 L1–L7 手动提交包均通过。**

仍未解决的是：**旧 aieval 评分快照没有重新评估，因此它内部仍缺 7 个证据文件**；这不是业务代码失败，而是评分包需要重建。
