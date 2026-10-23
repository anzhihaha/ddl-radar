# DDL Radar v1 — Backend Upgrade Plan

> This plan was written before implementation. The final Word submission includes a
> copy of this plan and the review changes that were incorporated.

## Goal

Upgrade the static localStorage version of DDL Radar to a real client/server
application while preserving the existing visual design and all user-facing
features: add, delete + undo, search, time sorting, deadline highlighting, and the
course radar.

## Scope

### Backend

- FastAPI application that serves both the JSON API and the static frontend.
- SQLite persistence at `data/ddl_radar.db`.
- API:
  - `GET /api/health` — health probe.
  - `GET /api/deadlines` — list records ordered by deadline.
  - `POST /api/deadlines` — create a record with Pydantic validation.
  - `DELETE /api/deadlines/{id}` — delete a record, 404 if missing.
- Pydantic request model:
  - `title`: required, trimmed, 1–100 characters.
  - `course`: required, trimmed, 1–32 characters.
  - `due`: required positive Unix timestamp in milliseconds.
  - Unknown fields rejected.
- SQLite schema with an index on `due`.
- Record response shape matches the existing frontend:
  `{ id, title, course, due, createdAt }`.

### Frontend

- Move static assets into `web/` and serve them through FastAPI at `/`.
- Load records from `GET /api/deadlines` on startup.
- Create records via `POST /api/deadlines`.
- Delete records via `DELETE /api/deadlines/{id}`.
- Keep the undo experience: remember the deleted record in memory and recreate it
  via `POST /api/deadlines` if the user presses undo.
- Keep search, sorting, countdowns, status highlighting, the course radar, and
  the existing responsive visual design.
- Replace the “saved in this browser” copy with backend connection status.
- Show a clear error toast when the API is unavailable.

### Tests

- Use pytest + FastAPI TestClient and a temporary SQLite database per test.
- Cover:
  1. health endpoint;
  2. create + list;
  3. ordering by due;
  4. validation failures (blank title, blank course, bad timestamp, unknown field);
  5. delete + 404 for a missing record;
  6. static index served;
  7. rule check: no task data in localStorage;
  8. rule check: user strings are not interpolated into `innerHTML`;
  9. an HTML/script title is stored and returned verbatim.
- Target: `python -m pytest -q` passes before the implementation commit.

### Git

At least three meaningful commits:

1. baseline import;
2. memory/rules/plan;
3. FastAPI backend;
4. frontend API integration;
5. tests and rule checks;
6. final documentation/artifacts.

## Non-goals

- Authentication and multi-user accounts.
- Cloud deployment.
- Editing/deadline completion (not part of the v0 scope).
- Soft-delete in the database; undo is a small client-side convenience and can
  recreate the record.

## Acceptance criteria

- `python -m uvicorn backend.main:app --port 8000` serves the UI and API.
- Adding a deadline survives a full page refresh.
- Deleting a deadline removes it from SQLite.
- Invalid payloads return 422 rather than corrupting or accepting data.
- `python -m pytest -q` is green.
- The browser console has no uncaught errors.
- The security rule is demonstrated with an HTML/script task title.

## Plan review changes (incorporated before coding)

1. **Keep one origin:** FastAPI should serve the frontend as well as the API. This
   avoids CORS configuration and keeps the assignment easy to run with one port.
2. **Keep undo simple:** Do not add soft-delete columns or a restore endpoint.
   Recreate a deleted item with a normal POST after an explicit undo. This keeps the
   API small and testable.
3. **Test negative paths:** Add 422 validation tests and a 404 delete test, not just
   the happy path.
4. **Make the rule enforceable:** Add a static test for the safe-rendering rule and
   a source check for localStorage, so the rule is not only prose.
5. **Do not commit runtime data:** Ignore the SQLite database and generated
   deliverables in git; commit source, tests, memory, rules, and documentation.

## Execution order

```text
1. Commit v0 baseline
2. Add AGENTS.md, RULES.md, opencode.json, PLAN.md
3. Implement backend + SQLite + static hosting
4. Migrate frontend from localStorage to API
5. Add tests + rule checks
6. Run app and tests in a real browser
7. Capture test screenshot and git history
8. Generate the Word submission document
```
