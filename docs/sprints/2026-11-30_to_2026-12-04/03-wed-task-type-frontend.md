---
date_created: 2026-12-05
date_modified: 2026-12-05
title: Wednesday - Task Type Frontend Revision (Retro Planning Record)
description: Remaining task-type UI after Tuesday's global catalog, labelled as a Dec 2 planning record
---

# Wednesday, December 2, 2026 - Task Type Frontend Revision

**Record type:** Retro planning record. This day was not scheduled in the
original sprint. It is recorded here at the owner's request as a Wednesday of
this week, dated December 2. The code changes for items 1 through 9 were made
on December 5. The walkthrough was run in the browser on December 5, against
the dev database (`oc_hq`, `hr.admin` / `supervisor.oneheart` / `employee.oneheart.2`).
Results are in the checkpoint below.

**Feature goal:** Every task-type surface in the app uses the global catalog.
A user picking a task type sees each type once. No screen shows a workspace
default rate. Legacy duplicate rows from the migration never appear as choices.

**Depends on:** [Tuesday](02-tue-shared-task-rates.md). Tuesday's backend,
migration, catalog page, and employee-rate page are in place on the scratch copy.

## Scope

Already done on Tuesday, not repeated here: the catalog page and its form,
the per-employee rate editor, and the workspace admin mapping option.

Done on Dec 5:

1. **Task-type picker** (`task-detail-modal.svelte`): the rate display is removed.
   Each type shows once by name.
2. **Task-manager types** (`task-manager/types.ts`): `unit_rate` removed from `TaskType`.
3. **Reference cache** (`ref-cache.ts`): no change needed. It reads the generic
   task-type list, which now excludes superseded rows (item 4).
4. **Generic task-type list** (backend): `RowScopeService.apply_scope_to_query`
   filters `task_type.superseded_by IS NULL`.
5. **Workspace types** (`workspaces/api.ts`): `task_types` removed from the unmapped shape.
6. **Admin workspaces page**: the task-type mapping option and its types are
   removed. The record-type control keeps the Project option.
7. **Generated API types**: `pnpm run api:generate` was run. See Tuesday's
   deviation 5 for the diff size. `npm run build` was not run.
8. **Payroll entry dialog**: checked with a grep. It has no removed-field references.
9. **Backend test**: `test_approved_pay_keeps_its_snapshot_after_employee_rate_edit`
   passes.

Dec 5 follow-ups (verified in the browser):

- Legacy superseded Caption rows do not appear in the task-type picker or the
  Employees "Add task type" list (nine live types, each once).
- The admin Workspaces page has no Map Existing Records card and no Record
  Type control. The decision is closed: removed.
- The task-screen assignee and type filter is verified by Thursday's walkthrough.
- The artist feed counts `done` as complete, along with `approved` and `closed`.
  This is the answer to Open decision 1 in the week index.

## Assignments

- **Product/UX (provisional):** Confirm the wording of the approval-blocked
  message shown in the task view.
- **Backend/API (provisional):** Item 4 and item 9.
- **Frontend/UI (provisional):** Items 1, 2, 3, 5, 6, 7, and 8.
- **Integration/review:** Walk the picker and approval journey on the scratch
  copy as a supervisor and as HR.

## Walkthrough (planned)

1. As a project manager, open a task in a One Heart project and open its task
   type picker. Each type appears once, with no rate shown and no legacy duplicate.
2. As a supervisor, approve a submission whose assignee has no rate for the
   type. The UI shows the API's message and the task stays unapproved.
3. Set the missing rate on the Employees page, approve again, and confirm the
   approved amount is saved on the submission.
4. As HR, open the same employee's rate and change it. The approved amount
   from step 3 does not change.

## End-of-day checkpoint (to fill in when run)

Pass or fail for each walkthrough step, with the UI action, the API status,
and the approved amount before and after the rate edit. Record any failure as
a blocker rather than closing it here.

| Step | Result | Evidence |
| --- | --- | --- |
| 1. Picker shows each live type once | Pass (browser, Dec 5) | Task detail Task Type list, unfiltered: Class, Mixing and Mastering, Recording, Areglo, other, Pitch Deck, Caption, Poster, Reel. Caption appears once. No rate shown. Employees "Add task type" also lists nine types. |
| 2. Approval blocked with a clear message | Pass (browser + API, Dec 5) | `supervisor.oneheart` clicked Approve on "QA Wed step2 caption", submission by Earl (no Caption row). Toast: "Set this employee's rate for this task type before approving the work". DB: submission `submitted`, task `for_approval`, no approved amount. |
| 3. Rate set, approval saves the amount | Pass (browser + DB, Dec 5) | `hr.admin` set Earl's Caption rate to 250.00 on Employees. Supervisor approved in the Review Submission dialog. DB: `approved_rate` 250.00, `approved_amount` 250.00, task `approved`, `pay_amount` 250.00. |
| 4. Later rate edit leaves approved amount unchanged | Pass (browser + DB, Dec 5) | `hr.admin` changed Earl's Caption rate 250.00 to 999.00. Rate row now 999.00. Submission still `approved_rate` 250.00 and `approved_amount` 250.00. |

Walkthrough notes: "Approve" in the task footer and status menu opens a Review
Submission dialog; the dialog's Approve button makes the API call. The browser
accessibility driver was unreliable, so some clicks used the DOM directly.

Test data (dev database, safe to delete): project BMF TUBURAN (One Heart) has
new tasks "QA Wed step2 caption" (`71ac97e5-5325-4e99-b5a6-4f6953f05980`) and
"QA Thu filter task" (`a0cd0486-570d-4ea4-92ec-d43de8581f59`). Earl and Iven were
added as project members. Dev passwords were set on the four test accounts.

## Check-in

Owner names: not provided. Completed work: browser walkthrough steps 1 to 4 (above),
artist-feed `done` rule (see Thursday's notes and the week index). Blockers: none
for this day. Decisions: Record Type card removed (closed); `done` counts as
complete for the artist feed. Carryover: none from the walkthrough.

[Tuesday](02-tue-shared-task-rates.md) | [Week overview](INDEX.md)
