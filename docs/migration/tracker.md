---
date_created: 2026-12-07
date_modified: 2026-12-08
title: Backend migration tracker
description: Status of the move from the metadata-driven entity layer to explicit modules, with the open queue in order
---

# Backend migration tracker

Source of truth for migration status. The phase plan itself lives outside the repo; this file records what is actually done.

## Resume point (`oc_hq`, branch `main`)

**MIGRATION COMPLETE.** `docs/migration/DONE` records the exit checks; the queue is fully checked except C-n (assistant tools, skipped by the user — known lazy-import break, logged in `decisions.md`). If new work resumes, start a new plan; do not reopen the migration queue.

Resume with: "Resume the migration per docs/migration/RULES.md and docs/migration/tracker.md."

Queue: `docs/migration/queue.md` (checked items are done). Decisions: `docs/migration/decisions.md`.

CURRENT STATE (FINAL, latest first):
- DONE: D1-D3 docs (`865af7c`), FINAL F1-F2 test triage (`a763a4a` — suite 530 passed), FINAL F3-F5 (`e25e480` — role/transition tests, payroll baseline identical, `docs/migration/DONE`). Exit checks all pass: no `MetaRegistry`/`app.entities`/`schema_cache` in `backend/app`, no entity JSON, full suite 660 passed / 0 skipped, `alembic check` clean, `npm run check` 0 errors, `npm run build` OK, route-walking test passes.
- OPEN (known, by decision): C-n assistant tools lazy-import deleted `app.api.entries` (skipped by user). `frontend/e2e/critical-flows.spec.ts` still calls `/api/entity` in its own code — test-only, not run in the migration.

CURRENT STATE (C run, latest first):
- DONE: C-m (one commit on `main`, no branch). The generic layer is gone: `app/meta`, `app/entities`, `forge.py`, framework contracts and entity JSON, `entity_catalog`, `EntityService`, `EntityRepository`, the document service family, `tree`, `fetch_from`, `base_entity_api`, the `modules/*/entities` packages, and `.schema_cache`. `/api/entity/*` and `/api/meta/reload` return 404. Live generic users were rewritten (`RECORD_MODELS`, `NAV_ITEMS`, explicit inserts, `NamingAppService.generate_id(naming, model)`). Frontend: dashboard, project close, and task-types pages are on explicit clients; the generic helpers are removed. New route: `DELETE /api/project-tasks/task-types/{id}`. Bug fixed (present at HEAD): `GET /api/project-tasks/my-tasks` returned 500. Decisions: `decisions.md` (C-m lines). Checks green: `import app.main`, `alembic check` (`oc_hq_test`), `npm run check` 0 errors, `gen:api` and `gen:api:check`, payroll baseline identical, uvicorn probes on `oc_hq_test`.
- C-m OPEN (carried into D and FINAL, not blocking): `frontend/e2e/critical-flows.spec.ts` still calls `/api/entity` in its own code (FINAL). Test files that import removed modules fail at collection (FINAL triage). Layer READMEs still mention `MetaRegistry` and the removed features (D3). The assistant tools (C-n, skipped) import the deleted `api.entries` lazily: a known break, logged in `decisions.md`.
- NEXT: D1-D3 (docs), then FINAL (full suite once, triage, skips, role and transition tests, payroll baseline diff already identical, exit checks, DONE).
- DONE on `main`: C-i `e2ff60b` (notifications), C-h `51bb246` (workflow package; generic workflow route deleted), C-g `1a9ea8b` (workflow services take models and names), C-f `f1fc5d0` (task-scoped progress and transition routes; task modal on `lib/api/workflow.ts`), C-e `40d6f43` (timeline), C-d `68ed324` (print), C-c `ccd8c53` (import/export), C-b `39196dd` (favorites; `core_favorite` dropped), C-a `cb8e3c8` (attachments; `core_attachment` dropped). Revisions: `e5b9c3a8d1f0`, `f2a8d4c1e7b5`. Live `oc_hq` is at `f2a8d4c1e7b5`. Dumps are in `backend/backups/` (git-ignored).
- DONE since: C-k (user activity: explicit service and typed routes; two MetaRegistry routes removed). C-j (search: projects and tasks, explicit service and typed router; see decisions.md).
- DONE since: C-l (comments: task-only explicit routes, `lib/api/comments.ts`).
- DECISION (user): C-m is ONE commit. Per RULES.md no feature branch: do the whole deletion directly on `main`, check import, `alembic check`, `svelte-check`, and `gen:api` at the end, then make a single commit. Do not commit partial C-m work. If the session ends mid-way, leave the tree as is, write the exact progress here, and resume from it (the uncommitted diff is the progress). Scope inventory at 3220cb5: 44 backend files import the generic layer (MetaRegistry, EntityRepository, EntityService, app.entities, get_entity_model); 12 entity JSON files; 11 modules in api/entries/; 1 frontend file calls /api/entity. C-n (assistant tools) is skipped by the user.
- C-m INVENTORY (backend files that still use the generic layer; the tree is clean, nothing deleted yet): app/api/app/audit_ledger.py, app/api/app/project_tasks.py, app/api/dependencies.py, app/api/entries/* (entity_actions, entity_audit, entity_children, entity_crud, entity_fetch_from, entity_list, entity_options, entity_prefill; entity_tree and validation_helpers have no generic import), app/api/features/assistant_tools.py (C-n, skipped), app/api/router.py, app/api/services/email.py, app/api/system/admin/ordering.py, app/api/system/meta.py, app/api/system/workflow/transitions.py, app/application/email_notifications/document_notify.py, app/application/services/documents/{document_query,document_service,link_title_service}.py, app/application/services/{entity_service,fetch_from_service,tree_service}.py, app/application/services/integrations/error_logger.py, app/application/services/notifications/email_notification_service.py, app/application/utils/doc_utils.py, app/core/framework/__init__.py, app/core/framework/contracts/module_contract.py, app/domain/protocols/entity_repository.py, app/entities/__init__.py, app/forge.py, app/infrastructure/database/repositories/{document_repository,entity_repository,fetch_from_repository,naming_repository,tree,workflow_repository}.py, app/infrastructure/logging/{email_logger,job_logger}.py, app/main.py, app/meta/{registry,schema_cache,schema_factory}.py, app/modules/project_tasks/services.py, app/modules/utils/services.py. Frontend: 1 file calls /api/entity. Entity JSON: 12 files.
- C-m PROGRESS (uncommitted on `main`, part of the single C-m commit): done: `app/main.py` no longer loads entities or core-model registration, and its OpenAPI expansion is removed (default FastAPI schema). `NamingMeta` moved from `meta/registry.py` to `application/services/documents/naming_service.py`. `email_logger` and `job_logger` use `EmailLog` and `ScheduledJobLog` directly. `error_logger` builds an explicit `NamingMeta(enabled, prefix="ERR", digits=5)` (same id format as the old `error_log.json`). Checks: import app.main OK, `alembic check` clean. Still open: 25 files use `MetaRegistry`, and 24 use the generic repository (`entity_repository`, `get_entity_model`, `EntityRepository`), including shared services: `document_service`, `document_query`, `link_title_service`, `tree`, `fetch_from_repository`, `workflow_repository`, `naming_repository`, `document_repository`, `project_tasks/services.py`, `api/dependencies.py`, `api/system/workflow/transitions.py`, `api/services/email.py`, `api/app/audit_ledger.py`, `api/app/project_tasks.py`.
- C-m UPDATE: the gen:api break is FIXED by removing the import-time `initialize_core_framework()` from `core/framework/__init__.py`. Now green (uncommitted): `import app.main` OK, `alembic check` clean, `svelte-check` 0 errors, `gen:api` and `gen:api:check` pass. NOT yet done: `registry`, `entity JSON`, `schema_cache`, `entity_catalog`, the 25 MetaRegistry users, `core/framework/contracts`, `core/loader.py`, frontend `/api/entity` caller, and the runtime (import-green does not prove request-time behavior; re-check with uvicorn probes).
- C-m STATE (older, superseded by UPDATE above): `api/entries/` deleted; the generic route includes and `_refuse_explicit_entities` removed from `api/router.py`; generic factories removed from `api/dependencies.py`. `import app.main` OK, `alembic check` clean. BROKEN: `gen:api` fails (exit 1): `scripts/export_openapi.py` imports `naming_service` first, which triggers `app/core/framework/__init__.py` auto-init (`initialize_core_framework()` at import), which loads entity JSON via `app.entities` and hits a circular import. Fix next: remove the import-time auto-init and `_register_core_entities` from `core/framework/__init__.py`; then `core/framework/contracts/*` (entity_contract, module_contract, initialization) and `core/loader.py` (2 uses) need the same treatment, since they only serve the entity layer. Also still open: `assistant_tools.py` imports `api.entries` lazily (C-n, skipped; log it as a known break).
- NEXT EXACT STEP: C-m (one commit, see DECISION above). Fix the gen:api break first (see C-m STATE). Then: `api/dependencies.py` (factories for the generic repo and entity service), then `app/infrastructure/database/repositories/workflow_repository.py` and the `document*` services they feed.
- OLD NEXT STEP (superseded): C-m (one commit, see DECISION above). Start with the startup path (`app/main.py`, `app/forge.py`, `app/core/framework/__init__.py`) and the logging modules, because everything else imports them. Then work outward. Keep the tree uncommitted until import, `alembic check`, `svelte-check`, and `gen:api` pass. Then commit once. The old next step, for reference: inventory in `api/entries/`, the first directory of the generic-layer deletion. Survey `api/entries/` first (entity_crud, entity_list, entity_actions, entity_audit, entity_children, entity_fetch_from, entity_options, entity_prefill, entity_tree, entity_workflow is gone). Note: `api/entries/entity_crud.py` and `entity_children.py` import `WorkflowAppService` and `DocumentAppService`, which other code still uses.
- PREVIOUS STEP (done): C-j (search). Survey done: `api/features/search.py` (`GET /api/features/search`) walks `MetaRegistry` and filters rows client-side (its own comment says "temporary"). No frontend caller. Next: pick the explicitly searchable entities (decision to log: projects by name, tasks by title, with row scope and `read` permission), write `app/modules/.../search` service and a typed router under `app/api/features/search.py`, and delete the `MetaRegistry` use there. No frontend files to move.
- Then, in order: C-k (user activity), C-l (comments), C-m (generic layer, one commit per directory), C-n (assistant tools), D, FINAL.
- Known breakage that is expected until FINAL: `tests/application/test_workflow_repository_reuse.py` imports `_workflow_state_field` from the deleted `entity_workflow.py`. Tests are not run until FINAL (rule 3).
- Not verified at runtime: signed-in task transitions and progress reads, signed-in notification subscribe and unsubscribe. Only 401 probes and import checks were run for those routes.
- Finding (from code, not reproduced): the generic task transition path resolved `workflow_state`, a read-only property on `Task`. The explicit task route passes `status`. Logged in decisions.md.

Commits this run: `efd29b5` RULES, `cab2a21` list rows (A0), `2926d97` tracker, `2e858bd` queue and DONE gate, `ef3c2dc` server-derived previous submission (A1), `57d6af8` decisions, `5ece71d` submission route gate (A2), `0c03b3d` link fallback joined in the list query (A3).
Checks on the latest code: `import app.main` OK, `alembic check` clean, `pnpm run check` 0 errors. Full suite NOT run (rule 3).

FULL SUITE RUN (current code, after B6 and B7 part 1): 535 passed, 48 failed, 7 skipped (`oc_hq_test`, random order, ~77s). Failing files: `test_role_access_matrix.py` (12, task list and update per role), `test_project_task_api_20260723.py` (12, generic calls), `test_project_task_contracts.py` (11), `test_pagination_contracts.py` (4, my-tasks and generic list), `test_project_task_query_budget.py` (1), `test_generic_identity_routes_removed.py` (1), `schemas/test_project_task_schema_contract.py` (3), `schemas/test_project_task_schema_fields.py` (1), `schemas/test_project_task_schemas.py` (1), `application/test_task_deliverables.py` (1), `epics/test_epic_workflow.py` (1). Triage not started. Likely causes: tests that call the generic `/api/entity` routes (C scope) and schema names changed in items A0–A6. Each must be checked: a test that asserts the generic route is rewritten for the explicit route; a real regression is fixed in code.
Legacy tables: `payroll_entry`, `payroll_line_item`, `invoice` are EMPTY in the live `oc_hq` and in `oc_hq_test` (count checked read-only). User authorized dropping them once migrated and rebuilt. No rows to migrate. Still to do: Alembic revision dropping them (with a working downgrade that recreates them), remove their models, legacy routes, `api/entries/payroll_write_guard.py` and catalog entries, then run the revision on `oc_hq_test` first.

LEGACY DROP DONE (this run): revision `d4e8a1f7b2c9` drops `invoice`, `payroll_line_item`, `payroll_entry`. Downgrade tested on `oc_hq_test` (down, up, `alembic check` clean). Applied to the LIVE `oc_hq` at the user's confirmation: head is `d4e8a1f7b2c9`, the three tables are absent, the pre-upgrade dump is `backend/backups/oc_hq_pre_legacy_drop_2026-12-08.dump` (git-ignored). Models, legacy routes, payroll service and core checks, catalog and permission entries, navigation, row-scope branches, and `api/entries/payroll_write_guard.py` are removed. `import app.main` OK.
OPEN after the drop:
  - Test files that import the removed models fail at collection: `tests/api/test_payroll_workspace_rates.py` (the large legacy PayrollEntry suite), `tests/epics/test_epic_workflow.py` (legacy payroll tests), `tests/api/test_payroll_run_lifecycle.py` (`PayrollEntry` import and legacy-route 409 checks), `tests/test_catalog_constants.py` (`Invoice`), `tests/infrastructure/test_startup_database_migrations.py` (table list). Retire legacy-only tests with a one-line reason in decisions.md. Keep canonical run tests.
  - Permission snapshot `tests/fixtures/permissions_snapshot.json` lists `payroll_entry` and `payroll_line_item`. Regenerate with `UPDATE_SNAPSHOTS=1` and review the diff.
  - Payroll baseline must be rerun and diffed after this change.

CURRENT STATE (after commit 22af452 and the permissions fix): B6, B7, and the legacy drop are DONE on `main`. Remaining: C, B4a, D, FINAL.
FULL SUITE (`oc_hq_test`, random order): 529 passed, 48 failed, 0 skipped. Failing: `test_role_access_matrix.py` 12, `test_project_task_api_20260723.py` 12, `test_project_task_contracts.py` 11, `test_pagination_contracts.py` 4, `schemas/` 5, `test_project_task_query_budget.py` 1, `test_generic_identity_routes_removed.py` 1, `application/test_task_deliverables.py` 1, `epics/test_epic_workflow.py` 1 (audit immutability through `/api/entity`).
C BLOCKER, DECISION NEEDED: `MetaRegistry` is used by 38 files, `EntityRepository`/`EntityService`/`get_entity_model` by 34, and `app.entities` by 9. The generic layer also powers user-facing system features: import/export, attachments, search, print, favorites, comments, timeline, the workflow engine, notifications, and job logging (`api/system/*`, `api/features/*`). Deleting the layer removes or rebuilds all of them. The migration rules say "explicit models per module", but they do not say which features survive. Decide per feature: rebuild explicitly, or remove.

C DECISION RECORDED (decisions.md). Work started: reachability checked and logged; no code removed yet. Remaining C work is listed in decisions.md (removal list and workflow rebuild scope). The removal needs an Alembic revision and row-count checks for each dropped table.

Next exact step (previous, still valid): resolve the C decision above, then C1 (delete the generic layer module by module, starting with `api/features` and `api/system`), then D and the failing tests. Baseline is `docs/migration/payroll_baseline.json` (script `backend/scripts/payroll_baseline.py`, committed `821c3a9`, saved before any payroll change). After each payroll edit, rerun the script and diff: it must be identical. Remaining B7 work, in order:
  1. `frontend/src/lib/payroll/api.ts`: move the typed routes (`/runs/*`, `/periods`, `/periods/{id}`, `/settings`, `/my-payslips`, `/employees`, `/employees/{id}/profile`, `/periods/{id}/mark-paid`, `/periods/{id}/approve`, `/periods/generate`) to `apiClient`, and alias `payroll/types.ts` to `components["schemas"]`. Remove `apiJSON` for those calls.
  2. `backend/app/api/app/payroll.py`: response models for rates (`/task-types`, `/rates*`, `/rate-options`), `/hr/summary`, `/hr/periods/overview`, `/hr/tasks`, `/hr/users/{id}/rates`. Legacy routes stay untyped (decisions.md).
  3. Then C, D, and the final step.
Done this run: B7 baseline (`821c3a9`); payroll period creation off the generic layer; 17 run routes and the period and settings routes typed (`payroll_runs.py`, `payroll.py`, `payroll/schemas.py`, `envelope.py` `DataOnly`).
- DONE on `main` since the last resume point: B3b (`7341175`), B5 inventory (`9307254`), B6 attendance (`5f03ac8`).
- B6 done: all 15 attendance routes declare response models (`DataEnvelope` and `ListPage`, so payload keys are unchanged). Request models moved to `identity_hr/schemas.py` as `*Write`. `lib/attendance/api.ts` is on `apiClient` with no casts, and `types.ts` aliases the generated schema.
- B6 checks: `import app.main` OK, `alembic check` clean (`oc_hq_test`), `npm run check` 0 errors, `test_attendance.py` 8 passed, round-trip of record and correction shapes identical.
- B6 side effect for B7: `payroll/types.ts` `PayrollAttendanceRecord` now aliases `AttendanceRecordWithCorrection`. Payroll's own calls and routes are untouched until B7. `payroll.py` calls the attendance handlers directly, so B7 must check those four imports.
- The full suite is the FINAL step (rule 3). It runs after C, because C deletes the generic layer the old tests call.

Blocking: none. The shared-tree attempt is preserved in history (`220da08`); `main` at `66b45ae` merged the phase 2 work and passes import, `alembic check`, `svelte-check`, and `start.sh` boot. Pre-merge tag: `pre-migration-main`.
Note: the `TEST_DATABASE_URL` for checks is `oc_hq_test`. `oc_hq`'s `.env` points at the live database; do not run migrations there without confirmation.
Decisions so far: `docs/migration/decisions.md`.

Branch: `migration/phase-2`, cut from `main` at `647c2f6` (Phase 1 merged).
Last full suite run: 527 passed, 7 skipped (random order, PostgreSQL `oc_hq_test`) at the start of Phase 2.

## Done

| Item | Commit | Notes |
|---|---|---|
| Phase 0 guardrails: snapshots, inventory, query fixture, baseline | earlier | See `phase0-findings.md`, `project-tasks-baseline.md` |
| 1.1 Permissions in code (`core/permissions.py`) | earlier | Seed parity gate not run as an exact check |
| 1.2 Owner field as model attribute | earlier | |
| 1.3 Login permissions and permission path free of `MetaRegistry` | `7357792` | Grep check returns nothing |
| A Single permission source (`effective_permissions()`) | `6d7619a` | Route checks and login payload both call it. HR snapshot: `user_task_rate` removed (old route check always denied it) |
| 0 Shared superuser definition (`is_superuser_role()`) | `b10db04` | |
| B Hybrid roles | `c53d0b9` | Built-in roles read-only in admin API (403); Administrator keeps its error envelope. Custom roles editable |
| C Catalog coverage test | `30adc0e` | Ten code-map resources added to the catalog, hidden from the sidebar |
| 1.3b Navigation config (`core/navigation.py`) | `c907b38` | `/api/meta` and login sidebar read it, filtered by effective permissions |
| 1.4 Read-only fields dropped on generic writes | `1cee1bb` | |
| 1.5 Default-deny route guard | earlier | Allowlist in `api/public_routes.py` |
| 1.6 Role tests for remaining auth endpoints | `2834b98` | Refresh, validate, boot, logout per role; only admins change passwords; admin password change revokes the session |
| Snapshot flake investigation | `fcbcc50` | Not reproduced in 30 isolated runs or two random-order runs. Deterministic reads and byte-identical sign-in test added |
| Identity setup in project-task and workspace tests use DB | `db59630` | |
| Generic routes unregistered for `user`, `role`, `workspace` | `97527ae` | `EXPLICIT_ENTITIES` in `core/permissions.py`, enforced in `api/router.py` |
| Six job and log entity definitions removed | `418f709` | |
| Project_tasks definitions moved into code (`modules/project_tasks/catalog.py`) | `e78e24a` | Still read by the old registry |
| Project create route (`POST /api/project-tasks/projects`) | `5839042`, `f023b62` | Role matrix covers it |

## Phase 1: CLOSED (2026-12-08, merge commit `647c2f6` on `main`)

Exit checks, run literally:

| Check | Result |
|---|---|
| a. grep `MetaRegistry\|app.entities` in auth, permissions, scope, role, dependencies, navigation | PASS (no lines) |
| b. Seed parity against `tests/fixtures/permissions_snapshot.json` | PASS (`test_seeded_permission_matrix_snapshot`) |
| c. Login payload per role, byte-identical sign-in | PASS (`test_login_payload_snapshot_per_role`, `test_login_payload_determinism`, 6 cases) |
| d. Payload vs `rbac_service` agreement, built-in roles and one custom role | PASS (`test_permission_source_agreement`, 7 cases) |
| e. Route walk: anonymous requests to every non-public route get 401 or 403 | PASS (`test_non_public_routes_reject_anonymous_requests`). Runtime check, not a static dependency scan |
| f. Generic `/api/entity` returns 404 for user, role, workspace | PASS (`test_generic_identity_routes_removed`, 4 cases) |
| g. Full pytest | PASS: 527 passed, 7 skipped |
| g. `alembic check` on `oc_hq_test` | PASS: "No new upgrade operations detected". Not run against live `oc_hq` |
| g. `npm run check` | PASS: 0 errors, 0 warnings |
| g. `npm run build` | PASS |

Random order: seeds 4444 and 5555 both pass.

**Deliberate deviation from plan rule 6:** the login `roles` field sends built-in role codes (for example `administrator`) instead of display names. Codes only: the field never carries database ids or permission internals.

**Unexplained flake:** `test_seeded_permission_matrix_snapshot` failed intermittently in an earlier random-order run. It was not reproduced afterward. If it recurs, save the `pytest-randomly` seed from the run output and report it before continuing.

**Not verified:** a browser smoke test of login, reload, refresh, and logout.

## Phase 2: project_tasks (branch `migration/phase-2`)

- Item 0 (tracker record): done in `7f9d7cc`.
- Item 1 (inventory): `docs/migration/project-tasks-json-inventory.md` checked mechanically: every field in `modules/project_tasks/catalog.py` (nine entities, 67 fields) is listed. No changes needed.
- Item 2 (schemas): **blocked**. My rewrite of `modules/project_tasks/schemas.py` (XBase/Create/Update/Read/ListItem for eight entities plus task_type) was overwritten at 19:16 by an uncommitted edit to the same file, and `api/app/project_tasks.py` is also modified. Neither change is mine in this session. Not reverted. Needs a decision: continue on top of that work, or pause the edits.
- Known mismatch for item 2: catalog default for `task.status` is `pending`; the model and tests use `draft`. Schemas must use `draft` (the decision recorded in Phase 0).

## Phase 2 worktree (clean rebuild)

- Clean worktree: `../repo-phase2`, branch `migration/phase-2-clean`, cut from `0c57f6d`. The earlier shared tree at `oc_hq` still holds another session's uncommitted edits and was not used.
- Test database for this worktree: `oc_hq_phase2_wt_test` (migrated to `b3e9a1c7d2f4`). `TEST_DATABASE_URL` must point here while working in this worktree.
- Branding isolation (fixed): the login snapshot test writes its own `branding.json` into a per-test directory, so it no longer reads the git-ignored `uploads/settings/branding.json`. Snapshot fixtures unchanged.
- Behavior change: unknown approval decision returns 422, not 400 (the decision is an enum). Frontend search: the only approve call sends `approved`, `rejected`, or `needs_revision`, and no code checks for 400.
- Full suite on this worktree: 579 passed, 7 skipped with random seeds 1111 and 2222. An earlier auto-seeded run (595240436) failed only on the branding file above.

## Phase 2 item 3: task list endpoint

- `GET /api/project-tasks/tasks` returns `TaskListPage`: `data` is `TaskListItem` (task fields plus `assignee_user_id`, `assignee_name`, and a nested `deliverable`). `summaries` is kept as a legacy key for the current frontend, and is removed with `POST /tasks/summaries` in the frontend item.
- Still open in item 3: link titles are fetched by a separate batched query inside `_build_task_summaries`, not joined directly. Not changed here.
- Tests: `tests/api/test_task_list_endpoint.py` (shape, 5 vs 50 constant query count, employee sees only assigned tasks, project manager sees own projects only).
- Full suite: 583 passed, 7 skipped (random seed 72971593).

## Phase 2 items 4 and 6 (fast-track run)

- Item 4 partly done (`e66bd2a`): explicit routes for task types, task categories, project members, and task links. Role tests for these routes are not written (no new suites in this run). Link titles are still a separate batched query.
- Item 6 done: indexes `c2a7f4e9d1b3` (task project, status, due date; task assignment user). Query count 13 for 5 and 50 tasks. See `project-tasks-perf.md`.
- Full suite: 583 passed, 7 skipped (random seed 954544095).
- **Not done:** items 5, 7, and 8. Item 5 needs about 47 generic calls in `test_project_task_api_20260723.py` rewritten; several of those tests check the generic routes themselves, so the rewrite changes what they assert. Item 7 (frontend client, summaries removal, types) and item 8 (generic route cleanup, JSON deletion check, DEVIN.md) are not started.

## Open, in order

1. **1.7 Explicit identity routes. DONE (see Phase 1 above).**
   - Done: generic routes unregistered for user, role, workspace. Explicit routes exist: `/api/admin/users`, `/api/admin/roles`, `/api/workspaces/...`.
   - Employee: no model, table, or route exists in code, the baseline migration, or the live database. Payroll `employee_id` references `core_users.id`. Employees are treated as user fields.
   - `user.json` and `role.json` stay until the registry is removed (Phase 3). The registry still serves 37 modules.
   - 1.7a done: typed schemas for user, role, and workspace (`app/api/schemas/user.py`, `role.py`, `envelope.py`, `app/modules/workspaces/schemas.py`). Admin user and role routes take typed bodies (invalid bodies return 422) and declare `response_model`. Workspace list and update declare `response_model`. No WorkspaceCreate: the API has no create route. `is_superuser` stays on user Create and Update (admin-only). `UserUpdate.role_ids` now defaults to unset, so updates that omit it keep roles; before, they cleared them.
   - 1.7b done: `tests/api/test_identity_role_matrix.py` covers every user, role, and workspace endpoint for each built-in role. Custom role rename and delete work. Row scope: non-admins cannot switch to unassigned workspaces, cannot edit their own user record, and see only their visible workspaces. Schema: invalid bodies return 422, client-supplied ids and codes are ignored, and no response contains a password or hash.
   - 1.7c done: user, role, and identity-workspace calls live in `src/lib/api/users.ts`, `roles.ts`, and `workspaces.ts`, using `apiClient` (`src/lib/api/client.ts`) and types from `src/lib/api/schema.d.ts` (`npm run gen:api`). Planner calls remain in `src/lib/workspaces/api.ts`. `lib/users/api.ts` and `generated.ts` are gone; `typed-client.ts` is now `client.ts`.
2. **Phase 2 finish.** Project_tasks: task types, categories, members, submissions, and links still on generic routes. Project and task setup in `test_project_task_api_20260723.py` (47 generic calls) waits for those explicit routes. Frontend `client.ts` and generated types (`openapi-fetch` and `openapi-typescript` installed). Remove `task.json` once the test files that use the generic `task` route move to fixtures. Replace the "Frappe-like" rule in `docs/DEVIN.md`.
3. **Roadmap modules, one at a time.** Remaining identity pieces, collaboration_audit, utils and assistant, procurement and inventory, payroll last.
4. **Remove generated-copy mechanism.** Delete `core/entity_catalog.py`. The admin permission matrix still reads it; move it to `core/navigation.py` and the permission map first.
5. **Phase 3.** Remove `api/entries/` (generic routes), `app/entities/`, `app/meta/registry.py`, `schema_cache.py`, `.schema_cache/`. Keep one explicit audit-log endpoint. Delete `user.json` and `role.json` here.
6. **Phase 4 docs.** `docs/erd/ERD.md`; broken link in `backend/app/application/docs/README.md`.

## Open decisions and known issues

- **Department in admin sidebar.** Shown (group HR). Kept by decision.
- **Sidebar order.** Two modules swapped order from registry iteration. Kept by decision.
- **Live `oc_hq` database.** Migrated to `b3e9a1c7d2f4`. Backup at `backend/backups/oc_hq_pre_migration_2026-12-07.dump`.
- **Login roles changed to codes.** The `roles` field now sends role codes (for example `administrator`), not display names. The plan's rule 6 says the payload shape must not change. Needs an explicit yes or a revert.
- **Browser auth smoke test not run.** Login, reload, refresh, and logout have only been checked by types, build, and backend tests.
- **Branch.** Commits are on `migration/phase-1`, not `main`. Decide whether to merge, or to keep the branch.
- **Original plan file.** `~/.devin/plans/plan-95ad3d573d4bed91.md` still exists outside the repo. Superseded by this file. Deleting it needs confirmation.
