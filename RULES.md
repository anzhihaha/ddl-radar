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

## R4 — Program-enforced destructive-operation guard

**Rule:** `opencode.json` must keep the `permissions` ask rules for edits and
shell commands, plus the deny rules for `Remove-Item *`, `rm -rf *`, `rm -fr *`,
and `.env` edits. These rules must be enforced by OpenCode's permission engine,
not only written in project memory.

**Why:** `AGENTS.md` and `RULES.md` are model-facing guidance. A deny rule is
evaluated by the tool runner before the shell starts, so it protects against
accidental or prompt-induced destructive commands even when the model does not
read the rule.

**How to verify:**

- Inspect the `permissions` array in `opencode.json`.
- Run `opencode reload`, then `opencode mcp list` to load the project config.
- Attempt `Remove-Item -Path .\artifacts\guard-test -Recurse -Force`; the tool
  must return `permission.rejected`, and `artifacts/guard-test/keep.txt` must
  remain.
- `tests/test_rules.py` parses `opencode.json` and checks that the guard and the
  fetch MCP server are still configured.
