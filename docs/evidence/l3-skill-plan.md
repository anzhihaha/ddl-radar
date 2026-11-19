## 需求复述

在清单工具栏新增一个「只看逾期」快捷开关（`due <= now`），与「课程筛选」「关键词搜索」「时间排序」叠加生效；列表只显示逾期项，雷达图同步反映筛选结果。**本次是纯前端改动**：`GET /api/deadlines` 仍返回全量数据，筛选在浏览器内完成，与现有课程筛选/搜索的实现方式一致。不改 SQLite、不新增接口。

---

## 一、交互与语义决策

1. **控件位置**：`web/index.html` 的 `.board-tools`（第 163–198 行）中，依次放置「课程下拉 → 只看逾期 → 搜索框 → 排序」。
2. **控件形态**：`<button type="button" aria-pressed="false">`，带一个小圆点和数量徽标（如 `只看逾期 · 3`），复用现有 36px / 10px 圆角的工具栏视觉。
3. **雷达图"一致"的语义**：沿用本项目已有规则——**列表严格过滤，雷达保留全量课程扇区，把不匹配的圆点和课程标签淡化**（`is-muted`）。这样既能看到逾期项在全景中的位置，又不会因扇区突然消失导致布局跳动。
4. **计数**：徽标显示全局逾期数（随 `tick()` 每秒刷新）；列表标题沿用现有 `可见数 / 总数 个目标`。
5. **空状态**：筛选后为 0 时显示「没有逾期的 DDL」及针对性文案，按钮为「取消逾期筛选」/「清除全部筛选」。

---

## 二、执行步骤（严格 test-first）

### Step 0 — 先写失败测试

在 `tests/test_rules.py` 追加一个静态守卫测试（与现有 course/search 管道测试同风格），断言：

- `state` 中存在 `overdueOnly: false`；
- 存在 `matchesOverdueFilter(item, now)` 且 `getVisibleItems` 调用它；
- 原有两条精确断言**保持不变**（`const filteredByCourse = state.courseFilter`、`filteredByCourse.filter((item) => matchesSearch(item, tokens))`），逾期筛选作为其后的第三段管道；
- 存在 `els.overdueFilter.addEventListener("click"`、`aria-pressed` 同步、`clearAllFilters` 重置 `state.overdueOnly`。

运行：

```powershell
python -m pytest -q tests/test_rules.py
```

确认新测试因标记不存在而**先变红**，记录失败原因。

> 说明：本项目没有 jsdom / Playwright，`test_rules.py` 就是既定的前端规则守卫层；行为验证放到第 5 步浏览器实测。API 未改动，故不新增 `test_api.py` 用例。

### Step 1 — HTML 结构

`web/index.html`：在课程下拉与搜索框之间加入按钮与计数徽标，补齐 `aria-pressed`、`aria-label`。所有文案写死在 HTML，不涉及用户数据。

### Step 2 — 前端状态与过滤管道（`web/app.js`）

- `state` 增 `overdueOnly: false`；`els` 增按钮与计数节点引用。
- 新增 `matchesOverdueFilter(item, now)`：`!state.overdueOnly || item.due <= now`（与 `getStatus` 的 `remaining <= 0` 边界完全一致）。
- `render()` 中 `getVisibleItems()` 改为传入同一个 `now`，保证列表、雷达、计数基于同一时刻。
- `getVisibleItems(now)`：保留原有 course → search 两段（不动被测试断言的字面量），末尾追加逾期段。
- `hasActiveFilter` 纳入 `state.overdueOnly`，使列表计数、空状态、排序按钮禁用逻辑自动正确。
- 空状态分支补齐组合文案：逾期+课程、逾期+搜索、三者叠加、仅逾期。
- `clearAllFilters()` 同时清空 `overdueOnly` 与 `aria-pressed`；`clearSearch()` 只清搜索（保持各筛选独立）。
- `handleAdd()` 成功后与现有逻辑一致地清空全部筛选（新增项未必逾期，否则会被隐藏）。
- `locateDeadline()` 的"找不到卡片就清筛选"条件加入 `state.overdueOnly`，点击淡化圆点仍能定位。
- `renderRadar()`：`hasOverdueFilter` 参与 `groupHasMatch` 与圆点 `is-muted` 判定。
- `tick()`：每秒更新徽标数量；用"逾期 id 签名"比对，仅当**逾期集合发生变化**且开关开启时才整体 `render()`，避免每秒重建 DOM 造成 hover/焦点丢失。
- `deleteItem()` 键盘焦点回落条件从"仅搜索"扩展为"存在任一筛选"，避免筛选态下焦点落到隐藏的添加按钮。

### Step 3 — 样式（`web/styles.css`）

- 新增 `.overdue-toggle`，复用 `.course-select` / `.sort-button` 的尺寸、边框、背景、字号与过渡；增加 `[aria-pressed="true"]` 激活态（强调色描边 + 轻色底 + 实心小圆点）。
- 计数徽标用 `var(--font-mono)`、`tabular-nums`。
- 响应式：在 `max-width: 860px` / `760px` / `620px` 的 `.board-tools` 段落里补 `order` 与 `flex`，保证 620px 下为「搜索独占一行 → 课程 + 逾期 + 排序」且不溢出。

### Step 4 — 文档

`README.md`：功能列表与「说明」一节补一句：支持「只看逾期」快捷筛选，可与课程、关键词叠加，雷达保留全量扇区并淡化非逾期项。接口表无需改动。

### Step 5 — 全量测试与浏览器验证

```powershell
python -m pytest -q
python -m uvicorn backend.main:app --reload --port 8000
```

浏览器手动验证清单：

1. 通过 API 造出「已逾期 / 24h 内 / 远期」+ 两门课的数据，刷新后在 `/` 看到全部。
2. 开「只看逾期」→ 列表只剩逾期项，计数为 `n / total`，按钮 `aria-pressed="true"`。
3. 再叠加课程与关键词，确认是交集；空结果文案正确，「清除全部筛选」一键恢复。
4. 雷达：非逾期圆点与无逾期项的课程标签淡化，扇区布局不跳动；点淡化圆点能清筛选并滚动定位到卡片。
5. 停在开启状态等待 1 秒级时间流逝：新逾期项自动进入列表（不整页闪烁）。
6. 新建一条 DDL：筛选被清空，新项可见；删除/撤销、排序仍正常。
7. 刷新页面数据仍来自 SQLite；console 无未捕获错误。
8. 标题输入 `<script>alert(1)</script>` 仍按纯文本显示（R1）。

### Step 6 — 提交

```powershell
git diff --check
git add web tests README.md
git commit -m "feat: add overdue-only quick filter"
```

提交说明按三行总结：改动文件、新增测试、手动验证方式。

---

## 三、边界情况（实现时逐条覆盖）

- `due === now` 视为逾期，与状态徽标一致。
- 开关开启时删除唯一逾期项 → 列表进入"没有逾期的 DDL"空状态，徽标归 0，不自动关闭开关。
- 撤销删除的项若已逾期，会重新出现在筛选结果中。
- 排序方向对筛选结果继续生效（先排序后过滤，沿用现状）。
- 不改 `innerHTML` 白名单、不引入 localStorage（R1/R3 由现有测试继续守护）。

## 四、明确不做

- 不新增 `/api/deadlines?overdue=` 之类的服务端筛选（当前数据量小，且会触发新的 API 测试与路由约定）。
- 不把顶部统计卡「已逾期」做成第二个入口（可作为后续独立需求）。
- 不改动雷达的全局统计文案（与课程/搜索筛选的现状保持一致）。

一个待你确认的点：雷达图我按**"保留全量、淡化非逾期"**来做（与现有筛选一致）；如果你希望逾期模式下**只渲染逾期圆点、隐藏无逾期课程的扇区**，我可以改成方案 B。确认后请切换到 Build 模式，我再落地代码。
