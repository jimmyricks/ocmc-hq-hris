---
date_created: 2026-12-07
date_modified: 2026-12-16
title: Agent Instructions
description: Project rules for AI agents: commands, testing, auth, backend, frontend, git
---

# Agent instructions for OC HQ

Project rules for AI agents working in this repository. Read `docs/DEVIN.md` for
documentation and architecture standards, and `docs/INDEX.md` for the map of
everything else.

## Project

OC HQ is an internal operations platform: projects and task management, payroll,
attendance, inventory, planner, and audit. It is a FastAPI and PostgreSQL backend
with a SvelteKit frontend.

Current architecture: the backend uses explicit SQLAlchemy models, hand-written
Pydantic v2 schemas, and one router per module. The metadata-driven generic
entity layer (JSON entity files, `MetaRegistry`, `/api/entity/...`) has been
removed. Follow the explicit-module pattern for all new code.

## Commands

Run everything from the stated directory. The backend uses its own virtualenv at
`backend/.venv`.

| Task | Command |
| --- | --- |
| Run both servers | `./start.sh` (backend on 8005, frontend on 5173) |
| Backend tests | `cd backend && TEST_DATABASE_URL=postgresql+asyncpg://localhost:5432/oc_hq_test .venv/bin/python -m pytest -q` |
| Install test tools | `cd backend && .venv/bin/python -m pip install -r requirements-dev.txt` (includes pytest-randomly; tests run in random order) |
| Apply migrations to a scratch DB | `cd backend && DATABASE_URL=postgresql+asyncpg://localhost:5432/<name>_test .venv/bin/alembic upgrade head` |
| Regenerate permission snapshots | `UPDATE_SNAPSHOTS=1 ...pytest tests/api/test_permission_snapshots.py`, then review the diff |
| Frontend type check | `cd frontend && npm run check` |
| Frontend production build | `cd frontend && npm run build` |
| Mobile dev server | `cd mobile && npx expo start` |
| Mobile type check / lint | `cd mobile && npx tsc --noEmit` / `npx expo lint` |
| Regenerate mobile API types | `cd mobile && npm run gen:api` (same OpenAPI source as the frontend) |

## Testing rules

- Tests run only against PostgreSQL. Never use SQLite. `TEST_DATABASE_URL` must
  name a database ending in `_test`, and the suite truncates every table before
  each test.
- Scratch database: `oc_hq_test` (at migration head). Do not run tests against
  the live `oc_hq` database.
- Run tests at milestone boundaries, as directed by the user. While a feature is
  in progress, run only the targeted test files.
- For bug fixes, write the failing test first when practical.
- Do not change a test's expected value to make it pass without saying so. If
  behavior changed on purpose, name the change in the summary.

## Auth and roles

Full reference: `docs/auth/README.md`. The rules that matter when coding:

- Authentication is by bearer access token (15-minute JWT, bound to a server-side
  session). The refresh token is an httponly cookie and is never returned in a
  response body or stored in JavaScript.
- Every route requires a signed-in user unless it is listed in
  `backend/app/api/public_routes.py`. Adding a public or self-authenticated route
  means adding it to that file and to the access test.
- Role checks use role codes (`administrator`, `project_manager`, `hr`,
  `employee`) from `app/core/roles.py`. Never compare
  display names. `SystemManager` is retired.
- Use `is_system_admin_user(current_user)` for admin checks. Administrators are
  superusers.
- Hash passwords with `hash_password` and verify with `verify_password` from
  `app/core/security.py`. Do not use `bcrypt` or `passlib` directly.
- Never return or write `hashed_password` through an API. Never log secrets, tokens,
  or passwords.

## Backend rules

- Business logic lives in `backend/app/modules/<module>/`. Route handlers stay
  thin: parse input, call a service, return a response.
- New code uses explicit SQLAlchemy models, Pydantic v2 schemas, and explicit
  routers. Do not add new entity JSON files or new metadata-driven behavior.
- Permissions and row scope are enforced in services, never only in the UI.
- State changes to payroll, approvals, or money need audit and ledger entries.
  Approved pay snapshots and payroll-locked records must not change.
- Migrations: add a new Alembic revision for every schema change. Never edit an
  applied revision. Check that `downgrade` works.

## Frontend rules

- The access token lives in memory only (`src/lib/auth`). Do not write tokens or
  refresh tokens to `localStorage`.
- Role comparisons use codes, not labels. Use `roleLabel()` to display a role.
- Quick-login shortcuts exist only in development builds (`dev`).
- For UI work, prefer clear labels and comfortably readable type. Avoid decorative
  numbering, eyebrow labels, and very small text.
- Component usage must follow the shadcn-svelte docs, available as markdown at
  `https://shadcn-svelte.com/docs/components/<name>.md` (index:
  `https://shadcn-svelte.com/llms.txt`). Fetch the relevant page before composing
  or restructuring a component — do not rely on memory. The project-local skill
  at `frontend/.agents/skills/shadcn-svelte/` supplements this.
- For web platform work (HTML, CSS, DOM APIs), search the guidance first:
  `.agents/skills/modern-web-guidance/SKILL.md`.
- Form validation standard: every `<form>` uses `novalidate` — browser
  validation tooltips are disabled app-wide. All input validation is inline:
  validate on submit with `createFormErrors()` from
  `src/lib/forms/validation.svelte.ts` (`requireText`, `requirePositiveNumber`,
  `requireUrl`, `applyZodIssues`) and render messages with the `FormError`
  component (`src/lib/components/form-error.svelte`) inside the field. Wire
  `data-invalid` on `Field.Field` and `aria-invalid` on the control. Never use
  a toast for input validation — toasts render below modal overlays. Toasts are
  for network/server failures only. Keep native attributes (`required`,
  `type`, `min`/`max`, `maxlength`) as semantic hints, but never rely on them
  to block submission — they are inert under `novalidate`.

## Git and destructive actions

- Do not commit or push unless the user asks.
- Never delete files, directories, database rows, or databases without explicit
  confirmation for that specific action. Describe what will be removed, then wait.
- Do not change the live `oc_hq` database (migrations, stamping, or data
  changes) without explicit confirmation.
- Do not edit `.env` secrets. Local-only settings may be added, and must be
  reported.

## Documentation

- Every markdown file starts with the frontmatter in `docs/DEVIN.md`. Update
  `date_modified` on each edit.
- Add new documents to `docs/INDEX.md`.
- Keep one source of truth. Link to it instead of copying it.

## Working style

- Verify before claiming: run the relevant check, then report what passed and
  what did not run.
- Say what was not verified, such as browser flows or the live database.
- Keep diffs small and focused. Do not add features or refactors the task did
  not ask for.
