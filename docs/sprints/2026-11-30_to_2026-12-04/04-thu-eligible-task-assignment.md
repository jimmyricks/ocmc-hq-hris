---
date_created: 2026-12-05
date_modified: 2026-12-05
title: Thursday - Eligible Task Assignment (Dec 3 Record)
description: Per-employee task-type assignment flag, assignment check, and task-screen filtering, recorded as a Dec 3 day
---

# Thursday, December 3, 2026 - Eligible Task Assignment

**Record type:** Planning record for this sprint's Thursday. It was built on
Dec 5 and is recorded here as Dec 3 work. The walkthrough was run in the browser
on Dec 5 against the dev database; results are in the checkpoint below.

**Feature goal:** HR chooses which task types each employee may take. Assigning
a task to an employee who isn't set up for that type is refused, and the task
screen only offers matching employees and task types.

**Depends on:** [Tuesday](02-tue-shared-task-rates.md) (task-type rates and the
Employees page).

## What was built

- **Assigned flag:** `user_task_rate.is_assigned` (migration
  `20261212_task_assignment_flag`). A rate can be saved before assigning.
- **Assignment check:** assigning a task requires an assigned row for its type.
  Otherwise the API refuses with a message to add the type on the Employees
  page first.
- **Approval:** still requires a rate for the task type.
- **Employees page:** an Add task type dropdown and a compact list of assigned
  types, each with a rate and remove button. Removing a type deletes its row.
- **Eligibility endpoint:** `GET /api/project-tasks/eligibility` returns the
  assigned employee and task-type pairs.
- **Task screen:** the assignee search shows only employees assigned to the
  task's type. The task-type list narrows to the chosen assignee's types.
- **Payroll:** every approved task appears for every employee; HR chooses which
  to pay.
- **Workspace page (Admin → Workspaces) redesign:** the "Map Existing Records"
  card is removed, including its Record Type dropdown. Task types no longer need
  a workspace, so only projects were left, and the card did nothing useful. The
  backend endpoints `GET /api/workspaces/unmapped` and
  `POST /api/workspaces/map-legacy` are removed with it.
- **Test fixes:** the payslip-closing test now creates the locked-task function
  before its trigger, so it no longer depends on the real migrations. The
  artist-feed test uses an `approved` task as its 100%-progress case. A task is
  complete on the artist feed when it is approved, closed, or done (Dec 5 owner
  decision: anything above approved counts as 100%).

## Walkthrough

1. As HR, open Employees, pick an employee, add a task type, set its rate, save.
2. As a project manager, open a task of that type and search for an assignee.
   Only assigned employees appear.
3. Pick a task type on the task screen. Only types the assignee holds appear.
4. Try to assign a task to an employee without that type through the API.
   The request is refused.

## End-of-day checkpoint

| Step | Result | Evidence |
| --- | --- | --- |
| 1. Add and remove a task type on Employees | Pass (browser, Dec 5) | `hr.admin` added Caption to Earl, set 250.00, saved ("Saved Earl"). DB: one row, `is_assigned` true. Later removed the row and saved; DB: zero rows. |
| 2. Assignee search shows only assigned employees | Pass (browser, Dec 5) | On "QA Thu filter task", type Caption, `supervisor.oneheart` searched Assigned To. Only Earl listed. Iven is a project member with no Caption row and is excluded. With type Poster (no holders), the list read "No members found." |
| 3. Task-type list narrows to the assignee | Pass (browser, Dec 5) | With Earl selected, the Task Type list holds only Caption. |
| 4. Assignment refused without the type | Pass (API + new test) | `POST /api/project-tasks/tasks/{id}/assign` for Iven with no Caption row returned 400: "This employee is not set up for this task type. Add it on the Employees page first." New test `test_assignment_requires_an_assigned_rate_for_the_task_type` covers no row, `is_assigned=false`, and success after the flag is set. Passes on in-memory SQLite. |

Notes: The assignee search only lists project members, so the eligibility check
was tested with Iven added as a member. The UI does not show the refusal text
for a direct API call; the API response is the evidence for step 4.

## Check-in

Owner names: not provided. Completed work: browser walkthrough steps 1 to 4, and
the new eligibility test. Blockers: none. Decisions: none new. Carryover: the
payslip-closing test (`test_payroll_task_closing.py`) needs the Postgres test
database, which this session could not run cleanly. See the week index.

[Tuesday](02-tue-shared-task-rates.md) | [Week overview](INDEX.md)
