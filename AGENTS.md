# DDL Radar — Project Instructions

## Stack

- Frontend: semantic HTML5, CSS3, vanilla JavaScript (ES2022), SVG radar, no framework.
- Backend: FastAPI (Python 3.13) + SQLite, served from the same origin as the frontend.
- Tests: pytest + FastAPI TestClient.
- Storage: SQLite database at `data/ddl_radar.db` (created at runtime, git-ignored).
- No task data is stored in `localStorage` after the v1 backend migration.

## Architecture

```text
backend/
  main.py       FastAPI app, API routes, static file serving
  db.py         SQLite schema and connection helpers
  schemas.py    Pydantic request/response models
web/
  index.html    application shell
  styles.css    visual system and responsive layout
  app.js        UI, radar rendering, API client, state
tests/
  test_api.py   API behavior and validation
  test_rules.py project-rule compliance checks
data/           runtime SQLite database (ignored)
```

## Common commands

```powershell
# Install dependencies
python -m pip install -r requirements.txt

# Run the application (API + frontend on one port)
python -m uvicorn backend.main:app --reload --port 8000

# Run the full test suite
python -m pytest -q

# Check uncommitted changes
git status --short

# Review recent commits
git log --oneline
```

## Checkable conventions

1. **API scope:** Every JSON endpoint starts with `/api`; static frontend files are served outside that prefix.
2. **Input validation:** Every write endpoint uses a Pydantic schema. A blank title/course, a non-positive `due`, or unknown fields must return HTTP 422.
3. **Safe rendering:** User-provided titles and course names are only inserted with `textContent` or `setAttribute`; they must not be concatenated into `innerHTML`.
4. **Test gate:** Any API behavior change includes at least one automated test, and `python -m pytest -q` must pass before committing.
5. **Data ownership:** Deadlines are created/read/deleted through `/api/deadlines` and persisted in SQLite. The frontend must not use `localStorage` as the task store.
6. **Commits:** Use conventional prefixes (`feat:`, `fix:`, `test:`, `docs:`, `chore:`) and keep each commit focused.

## Definition of done for backend work

- The app opens at `/` and the API is available under `/api`.
- Create, list, and delete deadlines work after a page reload.
- `python -m pytest -q` is green.
- The browser console has no uncaught errors.
- No user input is rendered as raw HTML.

## Additional project rules

`RULES.md` contains the security and testing rules loaded by OpenCode through
`opencode.json`. Read it before changing the backend or the render path.
