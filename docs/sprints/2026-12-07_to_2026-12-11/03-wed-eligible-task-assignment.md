---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Wednesday - Eligible Task Assignment
description: December 9 employee opt-in and supervisor assignment journey
---

# Wednesday, December 9, 2026 - Eligible Task Assignment

**Feature goal:** An employee opts into a shared task type for one workspace
and a supervisor can then assign that type to them in that workspace. The
choice must be visible and enforceable through the UI and API today, not left
as an unfinished backend from Tuesday.

> **Moved:** the eligible-assignment work built on Dec 5 is recorded in
> [this sprint's Thursday, Dec 3](../2026-11-30_to_2026-12-04/04-thu-eligible-task-assignment.md).
> Trim this file to any remaining work before it starts.

## Assignments

- **Product/UX (provisional):** Resolve Tuesday's catalog/rate blockers first.
  Confirm whether existing assignments survive opt-out (do not revoke them
  silently) and where employees manage workspace opt-ins; use the existing
  Profile and project task surfaces unless a different entry point is approved.
- **Backend/API (provisional):** Store opt-in per employee, workspace and
  global task type; enforce workspace membership and eligibility on *new*
  task assignments and type changes. Return eligible types for a selected
  assignee and effective rate (employee override > workspace default).
  Preserve historical assignments and immutable approval-time pay snapshots.
- **Frontend/UI (provisional):** In the *same day*, add an employee-facing
  workspace opt-in control in Profile and filter the task-type choices for a
  selected employee in project task creation/assignment. Show why a type is
  unavailable; let the API be the authority rather than client-only filtering.
- **Integration/review (all lanes):** Check opt-in and opt-out, workspace
  switching, supervisor role denial, valid and invalid assignment, and
  approval/payroll snapshot regression on disposable data. If Tuesday's shared
  catalog is not demonstrable, replan this feature explicitly before starting
  another backend-only slice.

**End-of-day checkpoint:** In workspace A, an employee opts in through
Profile, a supervisor sees the type in `/project/[id]` and can assign it,
and the API rejects the same assignment without opt-in or valid membership.
In workspace B the opt-in is independent. Show the applicable rate without
changing an earlier approved amount. Record UI/API evidence and any
grandfathering decision; mark blocked if the employee or supervisor cannot
complete the journey.

## Check-in

Owner names, completed work, blockers, decisions, and carryover: _to record_.

### Decisions (Dec 4)

- Eligibility is opted into per employee and per workspace, for a global task
  type. Opt-in is what makes an employee assignable to that type in that
  workspace.
- Opt-in is enforced for new assignments only. Existing assignments are
  grandfathered and are not revoked silently, including on opt-out.
- Effective rate: employee override, then workspace default. A missing or
  invalid rate blocks approval rather than being inferred.

[Tuesday](../2026-11-30_to_2026-12-04/02-tue-shared-task-rates.md) | [Week overview](INDEX.md) |
[Thursday](04-thu-workflow-project-board.md)
