---
date_created: 2026-12-08
date_modified: 2026-12-08
title: Migration standing rules
description: Standing rules for every session of the backend migration off the generic entity layer. Re-read at the start of each session.
---

# Migration standing rules

Resume with: "Resume the migration per docs/migration/RULES.md and docs/migration/tracker.md."

Work directly in the main repository (`oc_hq`) on branch `main`. No worktrees, no feature branches.
Commit directly to `main` after each queue item. Stage by file name only. Never `git add -A`. `backend/.venv` and `.env` stay uncommitted.
If `main` breaks the app import, fix it before starting the next queue item.
Nothing deploys from `main` while the migration runs.

1. **Goal.** Remove the generic entity layer completely. End state: no `MetaRegistry`, `app.entities`, `schema_cache`, `.schema_cache`, generic `/api/entity` routes, entity JSON files, generated `entity_catalog`, or generic frontend entity helpers. Every module has explicit SQLAlchemy models, hand-written Pydantic v2 schemas (Base/Create/Update/Read/ListItem), one router, services for permission and row scope, `require_permission` by default, generated frontend types, and a `lib/api/<module>.ts` client.
2. **Decide for yourself.** Pick the option that is best long-term and consistent with `docs/DEVIN.md`. No stopgaps, "for now" shims, compatibility layers, TODOs, or temporary duplicate metadata. Log each non-obvious decision in `docs/migration/decisions.md` as one line (what, why). Do not ask the user.
3. **Tests during migration.** Do NOT run the full suite until the final step. Per module run only: (a) `python -c "import app.main"` from `backend`, (b) `alembic check`, (c) `npm run check`. Fix failures before moving on. A single targeted test may be run only to debug something actively being changed.
4. **No new test files** while migrating. Tests are handled in the final step.
5. **Payroll safety.** Before touching payroll code, write `scripts/payroll_baseline.py` seeding fixed inputs (full-time, part-time tasks-only, approved vs unapproved tasks, a locked period) and printing payslip results as JSON. Run it on OLD code, save output to `docs/migration/payroll_baseline.json`. After migrating payroll, run on new code and diff. Any difference is fixed in code, never by editing the baseline. Never modify stored payslip or payroll rows; never write an Alembic migration that rewrites them.
6. **Behavior is preserved** unless recorded in `decisions.md`. Approval, submission, and assignment transitions keep their exact rules; read existing logic before moving it into services.
7. **Employee data** stays as user fields (no employee table).
8. **Roles are hybrid.** Built-in roles come from `core/permissions.py` (read-only in admin); custom roles live in the DB. All permission decisions go through `effective_permissions()`.
9. **Commit** after each module or sub-item with a clear message, directly on `main`.
10. **Sessions are disposable.** Progress lives in git and `docs/migration/tracker.md`. Never stop to ask, never stop because a slice is "big", never stop to avoid sprawl. Work through `docs/migration/queue.md` top to bottom. Each queue item must finish and commit in one session. After finishing an item, check it off in `queue.md`, commit, and start the next. If context runs low: commit what you have, write the exact next step in `tracker.md`, and end. Never leave uncommitted work.
11. **Final reply** is at most 3 lines. Do not summarize unless the queue is empty.
12. **Hard stops** (the only reasons to stop and wait): data loss outside disposable dev data, or anything that would change how stored payroll amounts are computed in a way `payroll_baseline.json` cannot reconcile.
13. **DONE gate.** Create `docs/migration/DONE` only when every FINAL STEP exit check passes, containing the exit-check output. Never create it earlier.
14. **BLOCKER PROTOCOL.** A blocker is never a reason to stop or to ask the user. Resolve it with this procedure and log it in `docs/migration/decisions.md` in one line (blocker, options considered, choice, why).
    a. Establish the real requirement from the code: grep the frontend and backend for every use of the field, route, or behavior in question. What the UI and existing behavior actually need is the requirement; the wording of a rule is not.
    b. If a rule conflicts with a real requirement, narrow the rule to the smallest form that satisfies both (for example, "never writable by clients" instead of "never in responses"). Do not break the requirement, and do not abandon the rule's purpose.
    c. When two rules conflict, the higher one wins. Precedence: (1) stored payroll and payslip data is never modified, and payroll computation matches `payroll_baseline.json`; (2) security: least privilege, server-controlled fields never client-writable, `require_permission` by default; (3) existing UI and API behavior is preserved unless logged as intended; (4) long-term convention in `docs/DEVIN.md`; (5) speed and effort.
    d. Choose the option that is best long-term, not a shim. If two options are equal, choose the one with the smaller response surface and the stronger typing. Implement it fully in the same session.
    e. If a tool or environment fails (package manager, DB, generator, import cycle), diagnose the cause, try at least three different fixes, and pick the proper one. Do not skip the step. pnpm is the package manager. Use the disposable `oc_hq_test` database for migration checks. Never the live `oc_hq` database.
    f. Only stop for the rule 12 hard stops. "I need a decision from you" is not a valid stop; make the decision using this protocol.

## Work order

The ordered, checkable list is `docs/migration/queue.md`. The summary below mirrors it.

A. Finish `project_tasks` (explicit assignments, submissions, approvals; link titles joined in list query; frontend `lib/api/project-tasks.ts`; remove `summaries` key and `POST /tasks/summaries`; generated types; fix due_date bug; no `any` casts).
B. Remaining modules in order: rest of identity_hr and workspaces, collaboration_audit, utils/assistant, procurement and inventory, DTR, payroll last (rule 5).
C. Delete the generic layer (see rule 1 end state). Keep one small explicit audit-log endpoint. Login snapshot and seed read only from `core/permissions.py`.
D. Docs: replace the "Frappe-like" rule in `docs/DEVIN.md`; update `docs/erd/ERD.md`; fix `backend/app/application/docs/README.md`.

Final step: full suite once, triage failures, investigate 7 skips, role and transition tests, payroll baseline diff, exit checks, tracker update, then DONE (rule 13).

Exit checks (FINAL STEP): `grep -rn "MetaRegistry\|app.entities\|schema_cache" backend/app` has no lines; no entity JSON files remain; full pytest green in random order; `alembic check` clean; `npm run check` 0 errors; `npm run build` succeeds; the existing route-walking test passes.
