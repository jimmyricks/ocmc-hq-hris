---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Tuesday - Multi-Assignee Subtasks
description: December 29 assign two or more people to one subtask, with a stage quick-add template as stretch
---

# Tuesday, December 29, 2026 - Multi-Assignee Subtasks

**Feature goal:** A project manager assigns two or more people to one subtask
(for example an artist and an engineer on Recording), and each assignee sees
it in their own task list.

**Status (Dec 26):** Implemented and browser-verified on the scratch database.

## Walkthrough (route, role, test data)

1. Sign in as a project manager on the scratch database.
2. Open an Album / EP song with at least one subtask (from Monday).
3. Assign two project members to the subtask. Confirm both names appear on it.
4. Sign in as the first assignee and confirm the subtask appears in their
   task list. Repeat for the second assignee.
5. Negative case: try to assign someone who is not a project member and
   confirm the assignment is refused with a clear message.
6. Negative case: sign in as an employee without management rights and
   confirm they cannot change assignments.
7. Stretch: use the stage quick-add (Writing, Arrangement, Recording, Mixing
   and mastering) on a fresh song and confirm the four subtasks appear in
   order, with no duplicates on a second run.

## Assignments

- **Backend/API:** Accept a list of assignees on subtask create and update.
  The `task_assignment` table already stores multiple rows per task. Enforce
  project membership on every assignee.
- **Frontend/UI:** Multi-select assignee control on the subtask form; show all
  assignees on the subtask row.
- **Integration/review:** Walkthrough steps 1-7.

## Decisions

- Subtasks are defined by the project manager, not fixed. The quick-add
  template is a convenience, not a requirement (see the [index](INDEX.md)).
- The quick-add is stretch work. If Tuesday runs long, it moves to carryover
  without blocking Wednesday.

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Step 3: two assignees on one subtask | Passed | Browser: Roxanne assigned Earl and Iven to Writing; the row showed "Earl, Iven". |
| Step 4: both assignees see it in their lists | Passed | Browser: Writing appeared in All Tasks for both Iven and Earl, and in Iven's dashboard queue. |
| Step 5: non-member assignment refused | Passed | API returned 400: "Assignees must be active members of the project" when Jim was assigned. |
| Step 6: employee cannot change assignments | Passed | Browser hid stage edit controls for Earl; API returned 403: "Only project managers can change subtask assignments". |
| Step 7 (stretch): quick-add creates four stages in order | Passed | Browser created Writing, Arrangement, Recording, Mixing and mastering on Fresh Browser Song; a second API run returned the same four rows with no duplicates. |

## Completed work

- Added multi-assignee create/update support for subtasks; assignee replacement
  is explicit and all assignees must be active project members.
- Returned every active assignee in `SubtaskRead.assignees` and rendered all
  names on stage rows.
- Hid the legacy single-assignee control on subtask detail and rejected the
  legacy single-assign endpoint for subtasks so it cannot collapse the list.
- Included `to_do` in active My Tasks states so newly assigned stage subtasks
  remain visible before workflow progression.
- Added the server-side quick-add endpoint for the four standard stages, with
  task-type reuse/creation and idempotent dedupe by task type.
- Added a clear conflict when deleting a song that still has stage subtasks.
- Backend verification: `tests/api/test_subtasks_api.py` passed 11/11 on
  PostgreSQL scratch `oc_hq_test`.
- Browser verification used backend port 8007 and frontend port 5174.

## Blockers and carryover

- None for the Tuesday walkthrough.
- `UserTaskRate` assignment/pay-rate enforcement for subtasks remains outside
  this slice and should be decided before payroll uses subtasks.
- The live `oc_hq` database was not migrated or changed.

## Check-in

Owners, results, and decisions: backend, frontend, API negative cases, and the
browser walkthrough passed on December 26 using the scratch database. The quick-
add template is implemented as a server-side convenience rather than fixed
business logic.

Previous: [Monday, December 28](01-mon-subtask-data-and-ui.md) · Next: [Wednesday, December 30](03-wed-stage-approval-rollup.md) · Week index: [INDEX](INDEX.md)
