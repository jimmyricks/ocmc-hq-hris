---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Friday - Company Planner and Closeout
description: December 11 end-to-end company schedule and sprint closeout
---

# Friday, December 11, 2026 - Company Planner and Closeout

**Feature goal:** A supervisor can schedule a company event or holiday without
a project, and employees can see it in Planner. Scheduling on a holiday or
overlapping company activity warns but remains possible; resource-booking
collisions still block. Finish this usable planner journey and review the
week's two larger features before closeout.

## Assignments

- **Product/UX (provisional):** Resolve which workspace events warn for a
  task's due date (tasks do not have a scheduled time interval), and confirm
  which roles may create and see company events. Do not imply warnings prevent
  work; reserve a regression and closeout window.
- **Backend/API (provisional):** Reuse `PlannerEvent` / `ScheduleSeries` and
  existing projectless activity feed, recurrence and workspace scopes. Supply
  date-based overlap/holiday warning data if needed; keep resource booking
  conflict rejection. Test cross-workspace visibility, timezone boundaries,
  cancel/recurrence and authorized creation with disposable data.
- **Frontend/UI (provisional):** In the *same day*, let a supervisor create
  and see a non-project company event/holiday in `/planner`; employees see
  permitted events. Show a non-blocking warning on the affected task/event
  scheduling form using the backend response; retain existing month/agenda
  navigation and clear empty/error states. A new week board is a stretch only
  after this journey works; dayboard and employee-by-week resource views are
  explicit follow-ups if they cannot ship with UI/API verification.
- **Integration/review (all lanes):** Walk through catalog -> workspace rate
  -> employee opt-in -> eligible assignment -> workflow board move ->
  company schedule -> approved-rate payroll snapshot. Run focused role and
  regression checks without rewriting historical pay; log failures rather
  than hiding them behind a successful frontend check.

**End-of-day checkpoint:** On test data, a supervisor creates a projectless
holiday and an employee sees it; a proposed task due that day displays a
warning but may proceed, while a conflicting resource booking fails. Capture
the browser action, API statuses and regression results. Do not call this
feature done if warning data or its UI is missing.

## Closeout

Owner names, delivered outcomes, test evidence, blockers, decisions and
carryover: _to record_. Mark each of the five daily checkpoints delivered,
blocked or deferred using actual UI/API evidence. Defer incomplete views and
unsafe migrations explicitly; do not claim a production-ready sprint while
the [user-testing readiness tracker](../../../epics/11-27-26-user-testing-readiness/tracker.MD)
still has unresolved gates. Link the next dated sprint folder only if one
exists; never silently roll work forward.

[Thursday](04-thu-workflow-project-board.md) | [Week overview](INDEX.md)
