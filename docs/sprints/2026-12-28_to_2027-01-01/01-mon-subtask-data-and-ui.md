---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Monday - Stage Subtasks on an Album Song
description: December 28 add and list stage subtasks on an Album / EP song task
---

# Monday, December 28, 2026 - Stage Subtasks on an Album Song

**Feature goal:** A project manager opens an Album / EP song task and adds
stage subtasks, each with its own task type, and the subtasks show under the
song.

**Status (Dec 26):** Implemented and browser-verified on the scratch database.

## Walkthrough (route, role, test data)

1. Sign in as a project manager on the scratch database.
2. Open an Album / EP project and open a song task.
3. Choose **Add stage** and create a "Writing" subtask with the writing task type.
4. Confirm the subtask lists under the song, with its type and status To Do.
5. Negative case: open a General project's task and confirm no stage control
   appears.
6. Negative case: call the create-subtask API for a General project's task and
   confirm it is rejected.

## Assignments

- **Backend/API:** Add `parent_task_id` as a nullable self-reference on task,
  with an Alembic revision that has a working downgrade. Add create and list
  for subtasks. Reject a subtask on a non-`album_ep` project.
- **Frontend/UI:** Subtask list and add control on the song task detail.
- **Integration/review:** Walkthrough steps 1-6 on the scratch database.

## Decisions

- Subtasks are task rows with `parent_task_id` (see the [index](INDEX.md)).

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Step 3: add a Writing subtask on an album song | Passed | Browser: Roxanne opened Browser Song, chose Add stage, and created Writing with the Writing task type. |
| Step 4: subtask lists under the song with its type | Passed | Browser: the Stages list showed Writing, task type Writing, status To Do. |
| Step 5: no stage control on a General project | Passed | Browser: Browser General Task detail had no Add stage control or Stages editor. |
| Step 6: API rejects a subtask on a General project | Passed | API returned 400: "Subtasks can only be added to tasks in an Album / EP project". |

## Completed work

- Added nullable `task.parent_task_id` with index/self-FK in Alembic revision
  `e7f1a3b5c9d2`; upgrade and downgrade were verified on a scratch database.
- Added subtask create/list endpoints, one-level nesting prevention, and the
  Album / EP-only rule in `SubtaskService`.
- Added the task-detail Stages section with inline-validated add/edit forms,
  assignee display, and no stage controls on General projects or subtasks.
- Added API regression coverage in `backend/tests/api/test_subtasks_api.py`.
- Browser verification used scratch `oc_hq_test` data through backend port 8007
  and frontend port 5174.

## Blockers and carryover

- None for the Monday walkthrough.
- Payroll/rate-card behavior for subtasks was not part of this slice and was not
  verified.
- The live `oc_hq` database was not migrated or changed.

## Check-in

Owners, results, and decisions: backend, frontend, and browser walkthrough checks
passed on December 26 using the scratch database. Subtasks are task rows with
`parent_task_id`; nesting is intentionally limited to one level.

Next: [Tuesday, December 29](02-tue-multi-assignee-subtasks.md) · Week index: [INDEX](INDEX.md)
