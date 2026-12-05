# DDL Radar — Project Instructions

## Stack

- Frontend: semantic HTML5, CSS3, vanilla JavaScript (ES2022), SVG radar, no framework.
- Backend: FastAPI (Python 3.13) + SQLite, served from the same origin as the frontend.
- Tests: pytest + FastAPI TestClient.
- Storage: SQLite database at `data/ddl_radar.db` (created at runtime, git-ignored).
- MCP: `mcp-server-fetch` configured under `mcp.fetch`, and Context7 under `mcp.context7` in `opencode.json`.
- Guardrails: OpenCode `permissions` asks before edits and shell commands; deny rules block `Remove-Item *`, `rm -rf *`, `rm -fr *`, and `.env` edits.
- No task data is stored in `localStorage` after the v1 backend migration.

## Architecture

```text
backend/
  main.py       FastAPI app, API routes, static file serving, 503 handler
  repository.py SQL queries and aggregation (data-access layer)
  db.py         SQLite schema and connection helpers
  schemas.py    Pydantic request/response models
web/
  index.html    application shell
  styles.css    visual system and responsive layout
  app.js        UI state and orchestration
  api.js        JSON API client
  filters.js    search, course, and overdue filter helpers
  time.js       status buckets, duration and date formatting
  items.js      payload normalisation, sort/filter/urgency pipeline
  courses.js    course summary aggregation and canonical course names
  ui.js         setText, form errors, motion and editable-target helpers
  toast.js      toast visibility, timer, and undo-button controller
  dashboard.js  next-card, stats and today readouts
  radar.js      radar rendering and geometry helpers
  cards.js      deadline card rendering and status styling
  events.js     form, filter, delete, and keyboard event wiring
  empty-state.js filtered empty-state copy lookup
  stats.html    semester statistics page
  stats.js      statistics page script
tests/
  test_api.py   API behavior and validation
  test_units.py pure helpers and schema tests
  test_rules.py project-rule and config compliance checks
  test_db.py    schema, connection and concurrent-writer tests
  test_repository.py data-access layer tests
  test_time_module.py / test_items_module.py / test_ui_module.py
  test_courses_module.py / test_dashboard_module.py / test_stats_module.py
  test_empty_state_module.py empty-state copy matrix
  test_api_module.py frontend API client 503 mapping
  test_toast_module.py toast controller behaviour
  test_modules.py module exports and radar geometry
  test_urgency_consistency.py frontend/backend urgency boundary parity
  e2e/
    test_user_flow.py      HTTP end-to-end flow
    overdue.e2e.spec.js    9 browser cases (auto-detected browser) and XSS check
.opencode/
  skills/add-feature/SKILL.md   reusable feature workflow
  plugins/guard.ts              program-level dangerous-command fallback
  agents/code-reviewer.md       read-only review subagent
.agents/skills/                 installed superpowers lifecycle skills
data/           runtime SQLite database (ignored)
```

Frontend load order in `index.html`:
`filters.js` → `api.js` → `time.js` → `courses.js` → `items.js` → `ui.js` → `toast.js` → `dashboard.js` → `radar.js` → `cards.js` → `events.js` → `empty-state.js` → `app.js`.
The stats page loads `api.js` → `ui.js` → `stats.js`.

MCP setup lives in `opencode.json`; its Python dependency is pinned in
`requirements-mcp.txt`.

## Common commands

```powershell
# Install dependencies
python -m pip install -r requirements.txt
python -m pip install -r requirements-mcp.txt   # fetch MCP server

# Run the application (API + frontend on one port)
python -m uvicorn backend.main:app --reload --port 8000

# Run the full test suite
python -m pytest -q

# Run the HTTP and browser end-to-end tests
python -m pytest -q tests/e2e
node tests/e2e/overdue.e2e.spec.js   # auto-detects Edge/Chrome/Chromium

# Reload OpenCode config and verify the MCP servers
opencode reload
opencode mcp list

# Check uncommitted changes
git status --short

# Review recent commits
git log --oneline
```

## Checkable conventions

1. **API scope:** Every JSON endpoint starts with `/api`; static frontend files are served outside that prefix.
2. **Input validation:** Every write endpoint uses a Pydantic schema. A blank title/course, a non-positive or out-of-iCalendar-range `due`, or unknown fields must return HTTP 422.
3. **Safe rendering:** User-provided titles and course names are only inserted with `textContent` or `setAttribute`; they must not be concatenated into `innerHTML`.
4. **Test gate:** Any API behavior change includes at least one automated test, and `python -m pytest -q` must pass before committing.
5. **Data ownership:** Deadlines are created/read/deleted through `/api/deadlines` and persisted in SQLite. The frontend must not use `localStorage` as the task store.
6. **Commits:** Use conventional prefixes (`feat:`, `fix:`, `test:`, `docs:`, `chore:`) and keep each commit focused.
7. **MCP:** Use the configured `fetch` server for external web reads and `context7` for current library docs; do not replace a required MCP call with `curl` or `webfetch`.
8. **Program guard:** The `permissions` ask rules and the destructive-command deny rules in `opencode.json` are mandatory. Do not bypass them by renaming or obfuscating commands; test guard behavior only against disposable paths.

## Definition of done for backend work

- The app opens at `/` and the API is available under `/api`.
- Create, list, and delete deadlines work after a page reload.
- `python -m pytest -q` is green (currently 155 tests).
- The browser console has no uncaught errors.
- No user input is rendered as raw HTML; the browser E2E suite covers an XSS title.
- Database failures return 503 with a readable message instead of a bare 500.
- `opencode mcp list` shows the `fetch` and `context7` servers connected.
- A denied destructive command is blocked before the shell starts.

## Additional project rules

`RULES.md` contains the security and testing rules loaded by OpenCode through
`opencode.json`. Read it before changing the backend or the render path.
