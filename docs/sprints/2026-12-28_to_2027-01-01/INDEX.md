---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Sprint - December 28, 2026 to January 1, 2027
description: Album stage subtasks for Album / EP songs, with per-stage approval and pay, plus the daily schedule and guardrails
---

# Sprint: December 28, 2026 - January 1, 2027

**Goal:** In an Album / EP project, a song task can be split into ordered
stage subtasks (writing, arrangement, recording, mixing and mastering). Each
stage has its own assignee, due date, review, and task-type rate. The song is
approved when all its stages are approved, and each approved stage is paid at
its own rate.

**Why subtasks:** Stages have different people and rates. A status column on
the song cannot express handoffs or pay per stage. This sprint does not change
projects that are not Album / EP. Current behavior of the labels is described
in [Project types](../../features/projects/PROJECT_TYPES.md).

## Decisions (Dec 26)

- **Subtasks, not a status field.** A subtask is a task row with
  `parent_task_id` pointing at the song task. It inherits the project and
  workspace. Think of one song as one small project: each subtask has its own
  assignees, due date, status lifecycle, review, and pay.
- **Subtasks are defined by the project manager, not fixed.** There is no
  required stage list. A quick-add template (Writing, Arrangement, Recording,
  Mixing and mastering) is a convenience, not a requirement.
- **A subtask can have two or more assignees.** The `task_assignment` table
  already stores multiple rows per task; this sprint exposes it in the
  subtask UI.
- **Album / EP only.** Only projects with type `album_ep` can have subtasks.
  Event and General projects are unchanged.
- **Pay per stage.** Each approved subtask is paid at its task type's rate.
  The parent song is not paid separately, so no stage is paid twice.
- **Parent status is derived.** The song moves to Approved only when every
  subtask is Approved. It is not set by hand.
- **Subtasks keep their own status lifecycle.** Each subtask moves To Do,
  In Progress, For Review, Approved, exactly like a top-level task.

## Open decisions (to settle on Monday)

- **Enforce order or only display it?** Option 1: a stage can start only after
  the previous one is approved. Option 2: the order is shown, but any stage can
  start. Default if nothing is said: Option 2, so a stage is never blocked
  silently.
- **Is a stage's due date required?** Default: optional, matching ordinary tasks.

## Assignments

Provisional lanes, not named people. Confirm owners at kickoff.

- **Backend/API:** `parent_task_id` on task (migration, reversible), subtask
  create and list, parent-approval rollup, and payroll eligibility per subtask.
- **Frontend/UI:** Subtask list and add control on the song task, stage
  status on the project board, and an empty state for non-album projects.
- **Integration/review:** Run each day's walkthrough in the browser, with a
  wrong-role or invalid-type negative case.

## Daily schedule

| Day | Testable feature slice | Daily plan |
| --- | --- | --- |
| Monday, December 28, 2026 | Add and list stage subtasks on an Album / EP song | [01-mon-subtask-data-and-ui.md](01-mon-subtask-data-and-ui.md) |
| Tuesday, December 29, 2026 | Assign two or more people to a subtask; stage quick-add as stretch | [02-tue-multi-assignee-subtasks.md](02-tue-multi-assignee-subtasks.md) |
| Wednesday, December 30, 2026 | Song approval follows its stages | [03-wed-stage-approval-rollup.md](03-wed-stage-approval-rollup.md) |
| Thursday, December 31, 2026 | Each approved stage appears in payroll at its own rate | [04-thu-stage-payroll.md](04-thu-stage-payroll.md) |
| Friday, January 1, 2027 | Closeout: rerun every walkthrough, build nothing new | [05-fri-closeout.md](05-fri-closeout.md) |

## Capacity and guardrails

- Friday is a holiday (New Year's Day). Schedule Friday's closeout for
  Thursday afternoon if the team is off, or move it to Monday, January 4.
- Each day ends with a working UI path. Do not schedule a backend-only day.
- Payroll rules do not change: approved pay snapshots and payroll-locked
  records stay as they are. Audit and ledger entries are required for any pay
  change.
- If Wednesday or Thursday overruns, defer the payroll change (Thursday) and
  keep the approval rollup, which is the core of the feature.
- Do not change the live `oc_hq` database without explicit confirmation.
  Migrations are run on the scratch database first.

## Closeout

Friday records each day's checkpoint, which walkthroughs passed or failed,
and carryover. Any failed walkthrough moves to the next sprint's Monday with
its failing step and an owner.
