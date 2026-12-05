---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Tuesday - Global Task Types and Employee Rates
description: December 1 global task-type catalog with per-employee rates, schema keys, and cutover
---

# Tuesday, December 1, 2026 - Global Task Types and Employee Rates

**Feature goal:** Task types are one global catalog shared by every
workspace. Pay comes from the employee's rate for a task type, so one task type
can pay employee A one rate and employee B another. HR adds task types to an
employee on the Employees page and sets their rates. A missing rate blocks
approval and payroll. Assigning a task to an employee who isn't set up for its
type is covered by Thursday's record.

**Status (Dec 5, updated):** Backend, migrations, payroll rules, and the
Employees and Task Types pages are implemented. Migrations through
`20261212_task_assignment_flag` are applied to the real `oc_hq` database.
Employee task-type setup and removal were checked in the browser on a scratch
copy. The task-screen assignment filter is built but not yet browser-verified
(see checkpoint and open decisions).

- Task types are one global catalog. Workspaces no longer own task types.
- The rate is per employee per task type, with no workspace in the key. A task
  type has no default or base rate, and nothing falls back to one.
- Only HR and system administrators manage rates and task types. Supervisors
  ask an administrator to add a task type.
- A missing rate blocks **approval and payroll**. Assignment is blocked unless
  the employee is marked **Assigned** for that task type (see Thursday).
- Each employee's task types are explicit: an `is_assigned` flag on their rate
  row. Employees start with no task types.
- Duplicate task types that differ only by name case or submission mode are
  merged into one global type. Link mode wins over text mode ("Always link").
  Singleton text types keep their text mode, because they have no duplicate.
- Approval-time pay snapshots and prior payroll are never rewritten.
- Migration validation runs on a copy of the project database before the real
  one is changed.
- The remaining task-type frontend (Wednesday, Dec 2 slice) is recorded as a
  planning record for this week. Its checkpoint is not a completion claim.

## Decisions (agreed Dec 5, current)

- **Task-based flag:** kept as the employee's pay-type label. It does not
  control DTR. DTR follows the monthly flag only.
- **Supervisors:** no task-type or rate management for now. HR and system
  administrators only. Supervisors ask an administrator to add a task type.
- **Out-of-scope flag:** removed (migration `20261213_drop_out_of_scope`).
- **Assignment rights:** unchanged. Supervisors and project managers can assign.
- **Eligible task assignment:** moved to a new Thursday, Dec 3 day file in this
  sprint (see `04-thu-eligible-task-assignment.md`).

- **Test failures:** the payslip-closing test now creates its function in the
  test setup. The artist feed counts approved or closed tasks as complete, not
  "done". Both tests pass.
- **Record Type dropdown and the Map Existing Records card** on Admin →
  Workspaces are removed, with their backend endpoints. See the Thursday record.

## Assignments and what happened

- **Product/UX:** Decisions recorded above. No product owner review was
  recorded beyond the answers given in the planning session.
- **Backend/API:** Done.
  - `task_type` has no `workspace_id` and no `unit_rate`. Composite FK
    `fk_task_task_type_workspace` is dropped; `task.task_type_id` references
    `task_type(id)` only.
  - `user_task_rate` has no `workspace_id`; unique on `(user_id, task_type_id)`.
  - Migration `20261208_global_task_types` (after `20261207_done_tasks_to_approved`)
    writes `task_type_id_map` (old ID to global ID, plus workspace) and snapshot
    tables `task_type_pre_global` and `user_task_rate_pre_global` for rollback.
  - Legacy type rows that locked payroll tasks still reference are kept with
    `superseded_by` set to the global type. The trigger `task_payroll_locked`
    forbids changing a locked task, so those tasks keep their historical type.
    The catalog hides superseded rows.
  - Payroll rate resolution reads only the employee rate. Missing rate raises
    `Set this employee's rate for this task type before approving the work`.
  - Supervisors can list, set, and delete rates only for employees in their
    supervised workspaces. HR and system admins have full scope.
  - Startup schema guard now expects `task_type.superseded_by` instead of
    `workspace_id`.
- **Frontend/UI:** Tuesday's pages were built as `/payroll/tasks-rates` and
  `/payroll/employee-rates`. They now live at `/payroll/task-types` and
  `/employees`, with redirects from the old paths. The task-type form was
  folded into Tuesday because the page cannot submit removed fields otherwise.
  Remaining surfaces are on the Dec 2 slice.
- **Integration/review:** Done on the scratch copy, see checkpoint.

## Migration validation (scratch copy of `oc_hq`)

- Source: `pg_dump` of `oc_hq` taken before any change, restored into
  `oc_hq_rates_check`. The original database was only read.
- Before: 25 task types across 4 workspaces (plus unassigned rows), 40 employee
  rates on the `workspace-one-heart` types, 12 tasks, 4 of them payroll-locked.
- Upgrade: 13 live task types, 9 legacy rows kept for locked-task history,
  40 rates on live types, 0 tasks without a type, 3 approved submissions with
  their approved amounts unchanged.
- Downgrade: restored 25 task types, 5 unassigned-workspace types, 40 rates,
  and the composite FK. Locked tasks pointed back at their original type rows.
- Re-upgrade: same result as the first upgrade.
- The first upgrade attempt failed on the locked-task trigger, which is why the
  legacy-row path exists. The failed transaction rolled back and the counts
  were unchanged.
- Duplicates: 5 merged names in this database, all in link mode. No
  submission-mode conflict existed, so no text-to-link merge happened. Unit and
  approval-rule mismatches would have stopped the migration; none occurred.

## Changes after the planning session (Dec 5)

- **Pay changes need no reason.** The reason field was removed from the profile
  API and the Employees page. Changes are still written to the audit log.
- **Only HR and system administrators** can manage employee rates and task
  types. Workspace supervisors have no rate or task-type editing. ProjectManager
  is read-only on task types. Supervisors ask an administrator to add one.
- **Payslip snapshots rewritten** from `employment_type` to `is_monthly` and
  `is_task_based` (migration `20261210`, 4 payslips). The immutability trigger
  was disabled only for that rewrite.
- **Cutover** (migration `20261211`): all employee task-type rows were cleared,
  and the three rollback snapshot tables from `20261208` were dropped. That
  makes `20261208` impossible to downgrade. Restore from a dump instead.
- **Assignment flag** (migration `20261212`): `user_task_rate.is_assigned`.
  Assigning a task requires an assigned row for its type. The new endpoint
  `GET /api/project-tasks/eligibility` lists assigned pairs for the task screen.
- **Payroll** lists every approved task for every employee, regardless of pay
  type. HR chooses which to include. The task-based flag no longer changes which
  tasks are listed.
- **DTR** applies only to monthly employees (`is_monthly`). Task-based-only
  employees have no DTR, no absence deductions, and no base pay. This was already
  the behaviour and is covered by an existing test.
- **Employees page:** the full task-type list was replaced by an **Add task
  type** dropdown and a compact list of assigned types, each with a rate and a
  remove button.
- **Task Types page** moved to `/task-types` (the sidebar and the old-route
  redirect point there).

### Test evidence (Dec 5, after these changes)

- Backend suite on a fresh Postgres test database: 313 passed. Two failures
  predate this work: `test_payslip_approval_closes_every_run_task...` (the test
  database does not create the `reject_locked_task_update` trigger) and
  `test_artist_feed_only_contains_opted_in_public_work` (an uncommitted change
  removed `done` as a progress state).
- `svelte-check`: 0 errors, 0 warnings.
- Browser (scratch copy): added Caption at 42.50 for an employee, saved, and
  saw it stored as assigned. Removed it and saved, leaving no rows. Not yet run
  in the browser: the task-screen assignee and type filtering.

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Browser 404 for `GET /api/payroll/periods/tasks-rates` | Reproduced as a stale-build mismatch: this route is not registered in the checked-in backend, and the checked-in client calls `/api/payroll/task-types`, which returns 200 for an HR or supervisor session. Browser network capture was not obtained. | Route table and live request on the scratch backend. |
| Catalog: one row per task type with employee-rate count | Pass (API) | `GET /api/payroll/task-types` returned 9 live types with counts (for example Caption 8, Areglo 0). |
| Supervisor sets rate for employee in own workspace | Pass (API) | `POST /api/payroll/rates` returned 200 for a One Heart employee. |
| Unauthorized supervisor edit fails | Pass (API) | Same supervisor, employee in Bahandi Entertainment: 403 "You can only manage rates for employees in your supervised workspaces". |
| Duplicate rate rejected | Pass (API) | 409 "An employee rate already exists for this task type". |
| HR can set rate for any employee | Pass (API) | `hr.admin` POST returned 200 for the outside employee. |
| Same task type, two employees, different rates | Pass (data) | On the scratch copy, Caption has 8 rates with 8 distinct values; Areglo has 2 rates with 2 distinct values (from the API checks). |
| Missing rate blocks approval | Pass (test) | `test_workspace_task_workflows` raised `Set this employee's rate...` before the test set a rate; passes after setting one. |
| Approved task/payslip keeps its amount | Pass (test) | `test_approved_pay_keeps_its_snapshot_after_employee_rate_edit`: approval stores 100.00, a later rate edit to 250.00 leaves the submission at 100.00. Migration kept the 3 approved snapshots. |
| Rollback restores every old task type ID | Pass (scratch copy) | Downgrade restored all 25 original IDs and their workspaces. |
| Schema guard and startup | Pass | Startup on migrated scratch copy after the guard update. |
| Browser UI journey (catalog, editor, save) | Not verified by agent | Browser tool did not attach to a page in this session. Preview opened for the user; see the scratch-copy login below. |
| Backend test suite | 307 passed, 2 failed (Postgres test DB) | Both failures predate this change: `test_payslip_approval_closes_every_run_task...` needs a trigger function that the prepared test DB does not create; `test_artist_feed_only_contains_opted_in_public_work` expects `done` to count as progress, but an uncommitted change removed it. |
| Frontend type check | 0 errors | `svelte-check` only. `npm run build` was not run, per instruction. |

**Scratch-copy login for the UI check:** database `oc_hq_rates_check` on
localhost:5432, backend on 127.0.0.1:8005, frontend on 127.0.0.1:5173. Test
passwords were set only on that disposable copy for `admin`, `hr.admin`, and
`supervisor.oneheart`. Do not reuse them against the real database.

## Deviations from the approved plan

1. The task-type form moved into Tuesday, not Wednesday. The page could not
   submit removed fields otherwise.
2. Locked payroll tasks keep their original type row (`superseded_by`). The plan
   said to repoint every duplicate; the trigger makes that impossible without
   rewriting payroll history.
3. Supervisor scope for employee rates was added. The plan listed it, but the
   previous code allowed only HR and admins.
4. The workspace admin's task-type mapping option was removed from the
   mapping view, so it no longer reads the removed field.
5. `frontend/src/lib/api/generated.ts` was regenerated with `pnpm run api:generate`.
   The diff is large (about 6,000 lines) because the committed file was already
   out of date with the backend, including endpoints from earlier uncommitted
   work. Review it as a separate change.
6. Generic create/update/delete of `task_type` still uses the existing RBAC
   (ProjectManager create and update). The catalog is now global, so any user
   with that permission can edit a shared type. Decide whether that is intended.

## Carryover

- Browser check of the task-screen filter (assignee and type). Closed on Dec 5
  (Thursday's checkpoint and Friday closeout).
- Browser check of `/task-types` after the move. Closed on Dec 5 (Friday closeout,
  step 2c).
- Automated test for the Employees add and remove flow. Still open.
- Decide the rollback question: restore-from-dump is the only way back past
  `20261211`.

[Monday](01-mon-contracts-and-hr-ui.md) | [Week overview](INDEX.md) |
[Wednesday](03-wed-task-type-frontend.md)
