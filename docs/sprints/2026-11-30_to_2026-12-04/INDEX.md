---
date_created: 2026-11-29
date_modified: 2026-11-30
title: Sprint - November 30 to December 4, 2026
description: Weekly sprint goal, daily schedule index, ownership, and guardrails
---

# Sprint: November 30 - December 4, 2026

**Goal:** Ship two integrated improvements: a shared task-type catalog with
workspace rates and employee-eligible assignment, and a workflow-backed
project board. Finish each day's smaller feature slice with a working UI and
backend demo. HR review and company scheduling are bounded supporting slices,
not a reason to postpone testing the core features. This is a schedule, not a
claim that planned work is complete.

**Assignments:** Roles below are provisional lanes, not named people:
Product/UX (decisions and review), Backend/API (models, migrations, permissions,
tests), Frontend/UI (pages and interaction). Confirm actual owners and capacity
at kickoff. Lanes collaborate on the *same feature* each day; no backend-only
handoff to tomorrow's UI.

| Day | Testable feature slice | Daily plan |
| --- | --- | --- |
| Monday, November 30, 2026 | HR attendance decisions and directory lookup | [01-mon-contracts-and-hr-ui.md](01-mon-contracts-and-hr-ui.md) |
| Tuesday, December 1, 2026 | Shared catalog and workspace rate editing | [02-tue-shared-task-rates.md](02-tue-shared-task-rates.md) |
| Wednesday, December 2, 2026 | Employee opt-in and eligible task assignment | [03-wed-eligible-task-assignment.md](03-wed-eligible-task-assignment.md) |
| Thursday, December 3, 2026 | Workflow-backed project board | [04-thu-workflow-project-board.md](04-thu-workflow-project-board.md) |
| Friday, December 4, 2026 | Company planner, conflict warnings, and closeout | [05-fri-planner-and-closeout.md](05-fri-planner-and-closeout.md) |

## Dependencies and guardrails

- Monday's attendance flow now groups DTRs by employee and Payroll period,
  includes pending corrections in one atomic review, and has an updated
  Playwright path. The focused backend suite passed on in-memory SQLite;
  authenticated browser verification remains open. Preserve the recorded
  evidence and do not claim the UI journey is verified until that run succeeds.
- Tuesday's catalog/rate UI and backend must work together before Wednesday's
  opt-in/assignment slice starts. The current `/payroll/tasks-rates` page and
  `TaskType` rows are workspace-scoped. Before declaring Tuesday done, trace
  the reported `GET /api/payroll/periods/tasks-rates` 404: the checked-in client
  calls `/api/payroll/task-types`, so the running client/server may differ.
- Resolve duplicate type mappings and existing-assignment grandfathering
  before any data cutover. A supervisor-managed employee rate overrides the
  workspace default; approval-time pay snapshots and prior payroll cannot
  silently change. Work on a disposable database copy first; never overwrite
  existing local data to make a demo pass.
- The board must render the active database workflow's states and authorized
  transitions. Do not add independent board statuses or bypass review via
  drag-and-drop. Keep the task list available.
- Use existing planner events/series for non-project activity. Holiday and
  ordinary event overlaps warn but do not block scheduling; resource booking
  conflicts remain hard blocks. An employee-by-week resource view and all
  remaining new calendar layouts are stretch, not Friday's definition of done.
- If a daily slice misses its UI-to-API checkpoint, record it as blocked and
  replan explicitly rather than treating a backend endpoint as shipped. Protect
  review and regression time. With limited capacity, prioritize payroll-safe
  catalog/rates and eligible assignment, then the workflow board, then planner
  enhancements; defer polish or extra views before dropping testing.
- [User-testing readiness sprint](../../../epics/11-27-26-user-testing-readiness/README.md)
  tracks attendance, workflow integrity, payroll, and role gates. Its
  [tracker](../../../epics/11-27-26-user-testing-readiness/tracker.MD) has
  unresolved gates; this week's demos are not a production-ready claim.

## Daily evidence and closeout

Each day, use an actual route and role against safe test data, record the UI
action, API result, permission/negative case, and check results in that day's
file. Record owner names, decisions, blockers, and carryover there too. Friday
separates delivered vertical slices from partial work and links a follow-up
sprint by dated folder only if one exists.
