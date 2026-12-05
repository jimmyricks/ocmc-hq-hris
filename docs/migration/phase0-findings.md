# Phase 0 findings

Date: 2026-12-06. Source plan: `~/.devin/plans/plan-95ad3d573d4bed91.md`.

## Baseline (before any change)

- Test command: `TEST_DATABASE_URL=sqlite+aiosqlite:////tmp/baseline_test.db .venv/bin/python -m pytest -q`
- Result: **20 failed, 297 passed, 7 skipped**. The suite was already red before this migration.
- Failure groups:
  - Payroll and planner tests hit SQLite unique constraints (`payroll_period.start_date, end_date`, `core_roles.name`). These look like shared-state leakage in the SQLite test database.
  - Some payroll tests rely on a Postgres-only trigger (`payroll-locked tasks are immutable`), so they can't pass on SQLite.
  - `'draft'` vs `'pending'` assertions in `project_tasks` tests. `task.json` defaults `status` to `pending`, but the working tree has uncommitted model changes. Not investigated further; it's outside this plan's scope.
- Pytest gate for later phases: the 20 failures must not grow. New tests must pass.

## Alembic drift (live `oc_hq`, Postgres)

- `alembic current`: `20261213_drop_out_of_scope (head)`.
- `alembic check` reports drift, so it is not clean:
  - Removed index `ix_assistant_conversations_expires`.
  - `assistant_pending_actions`: index `ix_assistant_pending_owner_conversation` changed, and column `consumed_at` removed.
  - Removed index `ix_core_workflows_scope`.
  - `payroll_period.status` NOT NULL in model but nullable in DB; `payroll_period.pay_date` the reverse.
  - Index `ix_task_payroll_status_period` removed; index `ix_task_payslip_id` added.
  - `task_type.submission_mode` nullability mismatch.
- The live database was not modified.
- Exit criterion "alembic check clean" is **not met**. A fresh baseline migration (plan task 0.1) is not created yet. It would replace 31 migration files and needs your decision first. See "Decisions needed".

## Answers to plan section 0.3

1. **Does `api/system/auth.py` use `rbac` content or only entity names?**
   Only entity names and `in_sidebar`, plus a row-scope flag. In the admin branch (`_permission_map_for_user`, about line 182) it iterates `MetaRegistry.list_all()` and sets every flag to True, `in_sidebar` from the entity, and `row_scope = [ROW_SCOPE_ALL]`. The non-admin branch reads `EntityPermission` rows. `rbac` content is not used.

2. **Where is field `readonly` enforced?**
   - Write schema generation excludes readonly fields (`app/meta/schema_factory.py`, `_is_write_excluded`).
   - Validation in `entity_crud.py` only returns errors. It does not return the validated object, so a readonly field in the request body is still stored unless something removes it. I found no such stripping in `entity_crud.py` or the entity services.
   - For tasks, `workspace_id` is enforced in `modules/project_tasks/services.py` (about lines 149-151): a mismatch raises `BadRequestError`, and the value is overwritten with the project's workspace.
   - `import_export.py` skips readonly fields, which is a UI/import hint, not a security control.
   - **Not verified by a test.** Phase 1.4 needs a test that sends a value for a protected field to the generic update route and checks what is stored.

3. **What else reads `entity_contract.py`'s `rbac` capabilities?**
   Nothing. `EntityContract.get_core_capabilities` has no callers outside its own definition. The `rbac` data it would read is effectively dead.

4. **Is there other auth, permission, or scope code that imports `MetaRegistry`?**
   Yes, and it matters:
   - `app/application/services/access_control/row_scope_service.py`: `get_owner_field` (lines 76 and 158). Owner field comes from JSON `owner_field`, default `created_by`.
   - `app/api/system/auth.py`: admin permission map (see answer 1).
   - `app/api/features/comments.py`: existence check only.
   - `app/api/system/admin/permissions.py`: lists entity names.
   - `app/application/services/workflows/workflow_progress_service.py`: labels and title field.
   - Route-level checks use `rbac_service` and the `Role` / `EntityPermission` tables, not the registry.

## Seed and JSON: a contradiction with plan section 1.1

- `app/core/seeds/permissions.py` does **not** read any JSON. The permission matrix is hardcoded in Python (`OPERATIONAL_ENTITIES`, `ADMIN_ENTITIES`, `PAYROLL_ENTITIES`, and the `_FULL`/`_CRUD`/`_READ`/`_NONE`/`_PAYROLL_OPS` presets). The comment about "each entity's declared rbac block" describes intent, not code.
- The plan's 1.1 step "change the seed to read the code map instead of JSON" therefore has nothing to change in the seed.
- The JSON `rbac` blocks do **not** match the seeded matrix. Mechanical comparison for the nine `project_tasks` entities found 21 differences (script output below). Examples:
  - `task`: JSON gives `Employee` read + create. Seed gives `Employee` read only.
  - `project_member` and `task_link`: JSON gives `ProjectManager` delete. Seed gives no delete.
  - `Technician` and `Viewer` exist in the seed but are absent from every JSON `rbac` block.
- Runtime behavior is defined by the seed. So the code map in 1.1 must be built from the **seeded matrix**, not from the JSON. Building it from JSON would change who can do what.
- **Stop-and-report condition met.** Decision needed (see below).

Comparison script output (run against `tests/fixtures/permissions_snapshot.json`):

```
project/Technician: JSON=<absent> seed=grants(read, create, update)
project/Viewer: JSON=<absent> seed=grants(read)
project_member/ProjectManager: JSON=[create, delete, read, update] seed=[create, read, update]
project_member/Technician / Viewer: JSON=<absent> seed=grants (read / read, create, update)
task/Employee: JSON=[create, read] seed=[read]
task/Technician / Viewer: JSON=<absent> seed=grants
task_approval, task_assignment, task_category, task_submission (Technician/Viewer): JSON=<absent> seed=grants
task_link/ProjectManager: JSON=[create, delete, read, update] seed=[create, read, update]
task_link/Technician / Viewer: JSON=<absent> seed=grants
task_type/Technician / Viewer: JSON=<absent> seed=grants(read)
21 drift items
```

## Snapshots (plan section 0.2): done

- `tests/fixtures/permissions_snapshot.json`: 7 roles (Administrator, Employee, HR, ProjectManager, SystemManager, Technician, Viewer), 146 `EntityPermission` rows, sorted deterministically.
- `tests/fixtures/login_permissions_<role>.json`: one per role. Each stores the whole login response minus token keys (`access_token`, `refresh_token`, `token_type`, `expires_in`). The plan asked for the permissions payload; storing the full response is stricter and also covers `sidebar` and `workspace_context`.
- Generated by `tests/api/test_permission_snapshots.py`. Each run uses its own temporary SQLite database. Regenerate with `UPDATE_SNAPSHOTS=1`. Verified deterministic across two compare runs.
- Snapshot tests: 2 passed.

## Tooling (plan section 0.5): done

- `query_counter` fixture added to `tests/conftest.py`. It records every statement on the test engine via `before_cursor_execute`.

## Remaining Phase 0 items

- 0.1 fresh Alembic baseline and seed script: **not done** (needs decision).
- 0.4 `project_tasks` inventory: see `docs/migration/project-tasks-json-inventory.md`.
- Phase 0 exit criteria: "baseline migration applies to empty DB" and "alembic check clean" are **not met**. "pytest green" is **not met** because of the 20 pre-existing failures.

## Decisions needed before Phase 1

1. **Code map source.** Build the 1.1 map from the seeded matrix (preserves behavior, the plan's gate), or from the JSON `rbac` blocks (matches the stated intent, changes live permissions). I recommend the seeded matrix, then reviewing the 21 differences one by one.
2. **Fresh baseline.** Replace the 31 migration files with one baseline, or keep history and fix the drift with a new migration? The second keeps existing databases working. The first matches the plan but needs every existing DB recreated.
3. **Pre-existing failing tests.** Fix them first (Phase 0 exit needs a green suite), or document them as known and continue?
4. **Uncommitted work.** The working tree has many uncommitted changes, including `project_tasks` models and services. Phase branches and commits would need to avoid those files, or you'd need to commit them first.
5. **`task_type` scope.** `task_type.json` belongs to the `project_tasks` module, but the plan's entity list leaves it out. Include it in Phase 2?
