---
date_created: 2026-12-05
date_modified: 2026-12-05
title: Sprint - December 7 to 11, 2026
description: Carried-over Wednesday to Friday features, day-length trace, and guardrails
---

# Sprint: December 7 - 11, 2026

**Goal:** Finish the features carried over from the November 30 sprint:
eligible task assignment, the workflow project board, and the company planner.
Each day still needs a working UI and backend check. The sprint is planned at
about two days per feature, which is more than one week can hold (see
Capacity).

**Carried from:** [Wednesday to Friday of November 30 to December 4](../2026-11-30_to_2026-12-04/INDEX.md).
Tuesday's shared catalog and the task-types global sprint are the
prerequisites for Wednesday.

**Assignments:** Roles below are provisional lanes, not named people:
Product/UX, Backend/API, and Frontend/UI. Confirm owners at kickoff.

| Day | Testable feature slice | Daily plan |
| --- | --- | --- |
| Wednesday, December 9, 2026 | Employee opt-in and eligible task assignment | [03-wed-eligible-task-assignment.md](03-wed-eligible-task-assignment.md) |
| Thursday, December 10, 2026 | Workflow-backed project board | [04-thu-workflow-project-board.md](04-thu-workflow-project-board.md) |
| Friday, December 11, 2026 | Company planner, conflict warnings, and closeout | [05-fri-planner-and-closeout.md](05-fri-planner-and-closeout.md) |

## Day-length trace (Dec 5)

| Day | Feature | Estimated length | Why |
| --- | --- | --- | --- |
| Wednesday | Eligible task assignment | 2 days | Opt-in model, API enforcement, and Profile and project UI. |
| Thursday | Workflow project board | 2 days | Board UI plus transition and role checks. |
| Friday | Company planner | 2 days | Holiday warnings, timezone checks, and role checks. |

Three features at two days each is six days of work in five. The sprint can
finish one feature fully and must defer the rest.

## Capacity

- Friday's planner is the first to defer if Wednesday or Thursday overruns.
- Friday's closeout must name every deferred item and say where it goes.
- Do not start Friday's planner as a backend-only slice.

## Dependencies and guardrails

- Wednesday needs a working shared catalog from the November 30 sprint and
  the task-types global sprint. If neither is in place, Wednesday is blocked.
- The board (Thursday) shows the active workflow. Done was removed; the
  standard path ends at Closed. Closed means the payslip is approved. Approved
  is the only state eligible for pay.
- Do not add a generic "Move to Approved" control that bypasses review.
- Keep the Monday payroll lock rule: a task is eligible when it is approved
  inside the period.
- Approved pay snapshots and prior payroll must not change.

## Daily evidence and closeout

Each day, use an actual route and role against safe test data, and record the
UI action, API result, permission or negative case, and check results in that
day's file. Friday separates delivered slices from partial work and links a
follow-up sprint only if one exists.
