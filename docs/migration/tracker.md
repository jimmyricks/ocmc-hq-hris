---
date_created: 2026-12-07
date_modified: 2026-12-08
title: Backend migration tracker
description: Status of the move from the metadata-driven entity layer to explicit modules, with the open queue in order
---

# Backend migration tracker

Source of truth for migration status. The phase plan itself lives outside the repo; this file records what is actually done.

Last full suite run: 449 passed, 7 skipped (default order and random order) (PostgreSQL `oc_hq_test`).

## Done

| Item | Commit | Notes |
|---|---|---|
| Phase 0 guardrails: snapshots, inventory, query fixture, baseline | earlier | See `phase0-findings.md`, `project-tasks-baseline.md` |
| 1.1 Permissions in code (`core/permissions.py`) | earlier | Seed parity gate not run as an exact check |
| 1.2 Owner field as model attribute | earlier | |
| 1.3 Login permissions and permission path free of `MetaRegistry` | `7357792` | Admin and custom roles covered; grep check returns nothing |
| A Single permission source | `6d7619a` | `effective_permissions()` used by route checks and login payload. HR snapshot: `user_task_rate` removed (old route check always denied it) |
| 0 Shared superuser definition | `b10db04` | `is_superuser_role()` used by `is_system_admin_user` and `CurrentUser` |
| B Hybrid roles | `c53d0b9` | Built-in roles read-only in admin API (403). Custom roles editable and reach payload and route checks |
| C Catalog coverage test | `30adc0e` | Ten code-map resources added to the catalog (planner, api_key, framework). Test enforces coverage |
| 1.4 Read-only fields dropped on generic writes | `1cee1bb` | |
| 1.5 Default-deny route guard | earlier | Allowlist in `api/public_routes.py` |
| 1.3b Navigation config (`core/navigation.py`) filtered by effective permissions | this commit | `/api/meta` and login sidebar read it. Admin matrix still reads the catalog until item 6 |
| 1.6 Role tests for remaining auth endpoints | this commit | Refresh, validate, boot, logout, and admin password change per role; password change revokes the target session |
| Six job and log entity definitions removed | `418f709` | |
| Project_tasks definitions moved into code (`modules/project_tasks/catalog.py`) | `e78e24a` | Still read by the old registry |

## Open, in order

1. **1.7 Explicit identity routes. BLOCKED (2026-12-08).** Findings:
   - Explicit user and role routes already exist (`/api/admin/users`, `/api/admin/roles`). The frontend calls no generic `user`, `role`, `employee`, or `workspace` route.
   - `user.json` and `role.json` cannot be removed yet. The registry still serves 37 modules (documents, search, timeline, favorites, attendance, email, import/export). They go only when the registry is removed in Phase 3.
   - Employee has no registry entity and no explicit route. Decision needed: is there an employee model to migrate, or is it a field on user?
   - Two test files still call generic routes for setup: `tests/api/test_project_task_api_20260723.py` (user, workspace) and `tests/api/test_workspaces.py` (user, role, workspace). Rewrite them to DB fixtures.
   - Next step: rewrite those two test files to fixtures, then resolve the employee question.
2. **Phase 2 finish.** Project_tasks: task types, categories, members, submissions, and links still on generic routes. Frontend `client.ts` and generated types (`openapi-fetch`, `openapi-typescript` are installed). Remove `task.json` once the roughly 20 test files using the generic `task` route move to fixtures. Replace the "Frappe-like" rule in `docs/DEVIN.md`.
3. **Roadmap modules, one at a time.** Remaining identity pieces, collaboration_audit, utils and assistant, procurement and inventory, payroll last.
4. **Remove generated-copy mechanism.** Delete `core/entity_catalog.py` and its generator once `/api/meta` and the admin matrix read the explicit navigation and permission sources. Must happen before the generic layer is deleted.
5. **Phase 3.** Remove `api/entries/` (generic routes), `app/entities/`, `app/meta/registry.py`, `schema_cache.py`, `.schema_cache/`. Keep one explicit audit-log endpoint.
6. **Phase 4 docs.** `docs/erd/ERD.md`; broken link in `backend/app/application/docs/README.md`.

## Open decisions and known issues

- **Department in admin sidebar.** Shown (group HR). Kept by decision.
- **Sidebar order.** Two modules swapped order from registry iteration. Kept by decision.
- **Live `oc_hq` database.** Migrated to `b3e9a1c7d2f4`. Backup at `backend/backups/oc_hq_pre_migration_2026-12-07.dump`.
- **Login roles changed to codes.** The `roles` field now sends role codes (for example `administrator`), not display names. The plan's rule 6 says the payload shape must not change. Needs an explicit yes or a revert.
- **Browser auth smoke test not run.** Login, reload, refresh, and logout have only been checked by types, build, and backend tests.
- **Snapshot flake (investigated).** `test_login_payload_snapshot_per_role` failed once in a full run after the catalog change. Not reproduced in 30 isolated runs, or in two random-order full runs. Fixed the unordered reads it could depend on (role list in the test, custom-role permission rows) and added a byte-identical sign-in test. Recurrence would be new evidence.
- **Git branch.** Commits are on `migration/phase-1`, 27 ahead of `main`. `main` has none of them. An earlier status message said `main`; that was wrong. Decide whether to merge, or to keep the branch.
- **Original plan file.** `~/.devin/plans/plan-95ad3d573d4bed91.md` still exists outside the repo. Superseded by this file. Deleting it needs confirmation.
