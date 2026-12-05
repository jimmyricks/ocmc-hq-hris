---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Monday - HR Attendance Review by Employee Period
description: November 30 HR attendance review journey, decisions, and checkpoint status
---

# Monday, November 30, 2026 - HR Attendance Review by Employee Period

**Feature goal:** An HR administrator opens one employee's full-period DTR from
a payroll period, adjusts pending times, and approves the employee-period review
once. The read-only user directory lookup is part of the supporting HR work.

**Status (Dec 5):** Passed. The owner ran the browser walkthrough. Database
evidence confirms the main journey. Two negative checks are owner-reported only.

## Walkthrough (route, role, data)

1. Sign in as an HR account (not a system administrator, so the role check is
   exercised).
2. Open `/payroll/{periodId}` for an open period with at least one employee who
   has DTR rows.
3. Open Attendance Review for an employee. All of that employee's DTRs in the
   period appear.
4. Adjust one pending time-in or time-out, then approve the employee-period
   review once.
5. Check that a pending correction request appears with its proposal and is
   accepted in the same review.
6. Negative cases: a non-HR account is refused, and an invalid row leaves the
   whole batch unchanged.

## Assignments (provisional lanes)

- **Product/UX:** Keep the directory read-only. Confirm period, adjustment, and
  batch-approval behavior.
- **Backend/API:** Group period DTRs by employee, expose every employee-period
  row, validate time adjustments, accept included correction requests, and
  approve the batch atomically with per-record audit entries.
- **Frontend/UI:** Link the period detail to Attendance Review. Build the
  employee list and the DTR modal with editable pending rows, correction
  context, loading and error states, and one approval action. Update the
  Playwright journey.

## Decisions

- The Payroll period detail is the main entry point. Attendance Review also
  opens from existing payroll periods. No separate attendance period is added.
- The modal shows all of an employee's DTRs for the period. Pending DTRs and
  rows with pending corrections are editable. Finalized DTRs without corrections
  are read-only.
- The server validates the whole batch, recalculates credited hours with the
  existing DTR rules, then approves every pending DTR and accepts every pending
  correction together. Any invalid row blocks the whole batch. Overtime handling
  is not changed.
- Correction requests also stay in the standalone correction queue. The batch
  action accepts each included proposal using the final row times. The
  employee-period note field is omitted.
- Each updated DTR and correction keeps an audit event. The single-record API
  stays available for compatibility.
- The directory stays read-only.

**Superseded:** the Monday draft's task-type and workspace-rate decisions (the
supervisor-managed workspace rates and the per-workspace opt-in) were replaced
by the Tuesday decisions. Tuesday's list is the current rule.

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Browser walkthrough steps 1–4 (HR, open period, employee DTRs, adjust and approve) | Pass | Owner ran it. Database: payroll period `bd60b351` is PAID; 4 runs are APPROVED, 2 with DTR APPROVED; one DTR adjustment (`set_punch`, 2026-12-03, reason recorded). |
| Step 5 (pending correction accepted in the same review) | Pass (owner) | Owner ran it. Not independently checked in the database. |
| Step 6a: non-HR account refused | Pass (Friday closeout, Dec 5) | Browser as `employee.oneheart.1`: records read and batch approve both 403. See Friday. |
| Step 6b: invalid row leaves the batch unchanged | Pass (Friday closeout, Dec 5) | Browser as `hr.admin`: 409 on a batch with one invalid row; both rows stayed `pending`; no audit entries. Test rows deleted afterward. See Friday. |
| Audit entries for each change | Pass | Two punch audit entries recorded 2026-11-30 17:14. |
| Frontend type check | Passed | `npm run check`: 0 errors, 0 warnings. |
| Focused attendance backend suite | Passed (SQLite) | 8 tests on in-memory SQLite. Not run on PostgreSQL. |
| Playwright journey | Discovery only | The authenticated run is not recorded. |

## Completed work

- Reviewed the two HR pages, their APIs, and the Payroll page patterns.
- Improved the Attendance Review and directory presentation and states.
- Added the employee-period attendance API, the atomic adjustment and
  correction approval, the Payroll-period entry point, and the grouped review
  modal. The standalone correction queue is kept.

## Blockers and carryover

- The authenticated Playwright journey and the desktop and mobile browser
  walkthrough remain open. They are carried to the Friday verification day.
- The PostgreSQL test role is unavailable in this environment. Run the
  attendance tests on PostgreSQL once the role is restored.
- Scheduling warnings need a definition of which workspace events count, and
  how task due dates relate to timed activities. Carried to next week.

[Week overview](INDEX.md) | [Tuesday](02-tue-shared-task-rates.md)
