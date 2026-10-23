# Project Rules

These rules are loaded by OpenCode as project instructions. They are intentionally
short and checkable.

## R1 — Safe user-content rendering

**Rule:** Deadline titles and course names must never be concatenated into
`innerHTML`. Render user-provided strings with `textContent`, or set attributes with
`setAttribute`/DOM APIs.

**Why:** The app accepts arbitrary text from the user. A title such as
`<script>alert(1)</script>` must be displayed literally, not executed.

**How to verify:**

- Search the UI source for `innerHTML` assignments; no assignment may interpolate
  `item.title`, `item.course`, or another user-controlled variable.
- Add a task whose title contains an HTML/script tag; the browser must show the text
  and must not execute it.
- `tests/test_rules.py` guards this rule with static checks.

## R2 — Test gate for API changes

**Rule:** Any change to API behavior must include at least one automated test.
`python -m pytest -q` must pass before a commit is made.

**Why:** The backend owns persistent data and validation; silent regressions are
unacceptable.

**How to verify:**

- The test suite covers create, list, delete, validation failures, and 404 behavior.
- The test command is run immediately before each implementation commit.
- A failing test must never be committed.

## R3 — Backend is the source of truth

**Rule:** Deadline data must be read from and written to `/api/deadlines`. Do not use
`localStorage` for task records in the v1 application.

**Why:** The assignment requires a real backend; keeping a second task store in the
browser would create divergent data and make refresh behavior ambiguous.

**How to verify:**

- `web/app.js` contains no task-data `localStorage` calls.
- `tests/test_rules.py` checks the frontend source for this.
- Reload the page after creating a task; it must still be present because the
  SQLite backend returned it.
