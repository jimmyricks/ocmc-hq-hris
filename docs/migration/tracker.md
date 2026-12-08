---
date_created: 2026-12-07
date_modified: 2026-12-08
title: Backend migration tracker
description: Status of the move from the metadata-driven entity layer to explicit modules, with the open queue in order
---

# Backend migration tracker

Source of truth for migration status. The phase plan itself lives outside the repo; this file records what is actually done.

Last full suite run: 416 passed, 7 skipped (PostgreSQL `oc_hq_test`).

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
| Six job and log entity definitions removed | `418f709` | |
| Project_tasks definitions moved into code (`modules/project_tasks/catalog.py`) | `e78e24a` | Still read by the old registry |

## Open, in order

1. **1.3b Navigation config.** Hand-written `core/navigation.py`, filtered by `effective_permissions()`. Replaces the generated copy in `core/entity_catalog.py` for `/api/meta` and the sidebar. Not started.
2. **1.6 Role tests, remaining auth endpoints.** Token refresh, logout, password change, and session revocation need allowed and denied cases per role. Covered so far: sign-in, session identity, admin user list, task and payroll-settings access, project create, built-in edits.
3. **1.7 Explicit identity routes.** Users, roles, employees, and workspaces. Generic `user` and `role` routes and their JSON removed once nothing reads them. Admin user and role routes already exist.
4. **Phase 2 finish.** Project_tasks: task types, categories, members, submissions, and links still on generic routes. Frontend `client.ts` and generated types (`openapi-fetch`, `openapi-typescript` are installed). Remove `task.json` once the roughly 20 test files using the generic `task` route move to fixtures. Replace the "Frappe-like" rule in `docs/DEVIN.md`.
5. **Roadmap modules, one at a time.** Remaining identity pieces, collaboration_audit, utils and assistant, procurement and inventory, payroll last.
6. **Remove generated-copy mechanism.** Delete `core/entity_catalog.py` and its generator once `/api/meta` and the admin matrix read the explicit navigation and permission sources. Must happen before the generic layer is deleted.
7. **Phase 3.** Remove `api/entries/` (generic routes), `app/entities/`, `app/meta/registry.py`, `schema_cache.py`, `.schema_cache/`. Keep one explicit audit-log endpoint.
8. **Phase 4 docs.** `docs/erd/ERD.md`; broken link in `backend/app/application/docs/README.md`.

## Open decisions and known issues

- **Department in admin sidebar.** Shown (group HR). Kept by decision.
- **Sidebar order.** Two modules swapped order from registry iteration. Kept by decision.
- **Live `oc_hq` database.** Migrated to `b3e9a1c7d2f4`. Backup at `backend/backups/oc_hq_pre_migration_2026-12-07.dump`.
- **Login roles changed to codes.** The `roles` field now sends role codes (for example `administrator`), not display names. The plan's rule 6 says the payload shape must not change. Needs an explicit yes or a revert.
- **Browser auth smoke test not run.** Login, reload, refresh, and logout have only been checked by types, build, and backend tests.
- **Unexplained single failure.** `test_login_payload_snapshot_per_role` failed once in a full run after the catalog change. It did not reproduce on re-run, and the fixtures match the committed versions. Watch for recurrence.
- **Git process.** Work is committed on `main`, one commit per item, not one branch per phase as the plan asks.
- **Original plan file.** `~/.devin/plans/plan-95ad3d573d4bed91.md` still exists outside the repo. Superseded by this file. Deleting it needs confirmation.
