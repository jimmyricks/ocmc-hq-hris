---
date_created: 2026-11-29
date_modified: 2026-12-10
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

| Day | Testable feature slice | Daily plan | Status (Dec 5) |
| --- | --- | --- | --- |
| Monday, November 30, 2026 | HR attendance review by employee period | [01-mon-contracts-and-hr-ui.md](01-mon-contracts-and-hr-ui.md) | Passed: owner walkthrough, confirmed in the database |
| Tuesday, December 1, 2026 | Global task types and per-employee rates | [02-tue-shared-task-rates.md](02-tue-shared-task-rates.md) | Backend and Employees page built; migrations applied to the real database |
| Wednesday, December 2, 2026 (retro record) | Task-type picker, admin mapping, and approval block | [03-wed-task-type-frontend.md](03-wed-task-type-frontend.md) | Verified Dec 5: 4 of 4 steps pass (browser + DB) |
| Thursday, December 3, 2026 (retro record) | Eligible task assignment and Workspace page cleanup | [04-thu-eligible-task-assignment.md](04-thu-eligible-task-assignment.md) | Verified Dec 5: 4 of 4 steps pass (browser + API + test) |
| Friday, December 4, 2026 | Verify the week's journeys and close out | [05-fri-verify-and-closeout.md](05-fri-verify-and-closeout.md) | Closeout run Dec 5: all walkthroughs pass; Postgres suites open |

Retro records are kept for traceability. They are not new days. Work built on
Dec 5 is recorded on the day it belongs to, and nothing is backdated.

Eligible task assignment moved from next week into this week's Thursday.

## Decisions (Dec 5)

1. **Artist feed progress:** anything above `approved` counts as 100%, so
   `approved`, `closed`, and `done` are complete. Implemented in
   `bahandi_integration.py`; `test_artist_feed_only_contains_opted_in_public_work`
   covers `done`.
2. **Admin Record Type control:** removed with the Map Existing Records card.
   Verified in the browser.

## Open items (Dec 5)

- The payslip-closing test (`test_payroll_task_closing.py`) is Postgres-only:
  it creates a PL/pgSQL trigger, so it fails on SQLite. The full suite on
  in-memory SQLite gives 315 passed, 7 skipped, 1 error (this test). Not yet
  run cleanly on a Postgres test database.
- Tuesday's carryover items were outside today's scope and are not re-verified here.

## Dependencies and guardrails

- The current payroll reference is [docs/payroll.md](../../payroll.md). The
  earlier payroll core planning document was removed after the payroll workflow
  was consolidated there.

- Monday's attendance flow now groups DTRs by employee and Payroll period,
  includes pending corrections in one atomic review, and has an updated
  Playwright path. The focused backend suite passed on in-memory SQLite;
  authenticated browser verification remains open. Preserve the recorded
  evidence and do not claim the UI journey is verified until that run succeeds.
- Tuesday's catalog/rate UI and backend must work together before Wednesday's
  opt-in/assignment slice starts. The reported `GET /api/payroll/periods/tasks-rates`
  404 is a stale-build mismatch: that route is not registered, and the checked-in
  client calls `/api/payroll/task-types`. Confirm the browser request on the running
  build before closing it.
- Duplicate task types merged to link mode. Employee rates are per employee per
  task type, with no default. Approval-time pay snapshots are unchanged, and
  payslip labels were rewritten to the pay-type flags. Payroll-locked tasks keep
  their historical type row. The Dec 5 cutover cleared all employee task-type
  rows and dropped the rollback tables, so `20261208` cannot be downgraded; use
  the dumps in `/tmp/oc_hq_backup/` instead.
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

Friday's closeout rule is in [05-fri-verify-and-closeout.md](05-fri-verify-and-closeout.md).

Each day, use an actual route and role against safe test data, record the UI
action, API result, permission/negative case, and check results in that day's
file. Record owner names, decisions, blockers, and carryover there too. Friday
separates delivered vertical slices from partial work and links a follow-up
sprint by dated folder only if one exists.
