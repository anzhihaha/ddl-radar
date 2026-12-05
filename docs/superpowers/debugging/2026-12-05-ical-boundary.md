# Systematic Debugging：极端 due 时间戳导致 iCalendar 导出失败

日期：2026-12-05  
对应机制：`superpowers:systematic-debugging`

## 1. 症状

`POST /api/deadlines` 允许任意正整数 `due`，但 `GET /api/export.ics` 在遇到极大的 `due` 时可能失败，接口返回 500。

## 2. 复现

边界测试先写成：

```python
created = client.post(
    "/api/deadlines",
    json=make_payload(title="极端时间戳", due=10**18),
)
assert created.status_code == 422

export = client.get("/api/export.ics")
assert export.status_code == 200
```

首次运行：

```text
FAILED tests/test_api.py::test_export_ics_rejects_due_beyond_ical_range
assert 201 == 422
```

进一步直接调用原来的格式化路径：

```text
datetime.fromtimestamp((10**18) / 1000, tz=timezone.utc)
OSError: [Errno 22] Invalid argument
```

## 3. 根因

1. `DeadlineCreate.due` 只有 `gt=0`，没有 iCalendar 最大范围；
2. `format_ical_utc` 依赖平台相关的 `fromtimestamp`；
3. 越界记录进入数据库后，导出循环会在 `DTSTART` 处抛异常。

## 4. 修复

- `backend/schemas.py` 增加 `MAX_ICAL_TIMESTAMP_MS = 253_402_300_799_000`，`due` 使用 `le` 限制；
- `format_ical_utc` 使用 `epoch + timedelta(milliseconds=...)`，避免 Windows 平台时间转换限制；
- `format_ical_utc` 显式拒绝越界值；
- `export_ics` 捕获历史/直接写入的越界记录，记录 warning 并跳过，不让整个日历导出 500。

## 5. 回归测试

```text
tests/test_api.py::test_export_ics_rejects_due_beyond_ical_range PASSED
tests/test_api.py::test_export_ics_accepts_last_supported_due PASSED
tests/test_api.py::test_format_ical_utc_rejects_out_of_range_timestamp PASSED
```

完整测试：

```text
python -m pytest -q
155 passed
```

## 6. 经验

- 输入校验、格式化函数和导出循环是三处不同的防线；
- 只加 API 校验不能修复已有数据库记录；
- 边界测试应该同时覆盖“拒绝写坏数据”和“已有坏数据不拖垮读取”。
