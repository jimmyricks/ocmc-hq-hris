---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Thursday - Stage Payroll
description: December 31 each approved stage appears in payroll at its own task-type rate
---

# Thursday, December 31, 2026 - Stage Payroll

**Feature goal:** Each approved stage appears in payroll at its own task-type
rate, and the song itself is not paid again.

**Status (Dec 26):** Implemented and verified on the scratch databases.

## Walkthrough (route, role, test data)

1. Sign in as a payroll manager on the scratch database.
2. Approve the four stages of one song, each at a different task-type rate.
3. Open payroll for the period. Confirm four stage lines appear, each at its
   task-type rate, and no line for the song itself.
4. Lock the period. Confirm the stage amounts match the rates and the totals
   equal their sum.
5. Negative case: try to change a locked stage's rate or assignee and confirm
   the change is refused.
6. Negative case: an unapproved stage does not appear in payroll.

## Assignments

- **Backend/API:** Payroll eligibility per subtask, not per song. Exclude the
  parent song from pay. Audit and ledger entries for each stage payment.
- **Frontend/UI:** Stage lines grouped under the song in the payroll view.
- **Integration/review:** Walkthrough steps 1-6. Run the existing payroll
  snapshot tests to confirm no approved pay changes.

## Decisions

- Pay per stage, not per song (see the [index](INDEX.md)).
- The parent song carries no separate pay amount when it has stages.

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Step 3: four stage lines at their own rates, no song line | Passed | Browser payroll review for Iven grouped Arrangement ₱222, Recording ₱333, Mixing and mastering ₱444, and Writing ₱111 under `API Stage Rollup Song 1798295494`; no parent song payment row appeared. |
| Step 4: locked totals equal the sum of stages | Passed | Browser review total and Final Pay both showed ₱1,110.00; `test_stage_subtasks_lock_individually_group_and_close_on_payslip` verified the payslip lines and immutable snapshot. |
| Step 5: locked stage cannot be changed | Passed | Payroll-trigger regression checks in `test_payroll_task_closing.py` rejected locked-stage field, assignee, and approval changes. |
| Step 6: unapproved stage absent from payroll | Passed | `test_stage_subtasks_lock_individually_group_and_close_on_payslip` asserted the unapproved stage was not attached to the run. |
| Existing payroll snapshot tests pass | Passed | Full backend suite passed 655/655; frontend `npm run check` passed with 0 errors and production `npm run build` passed. |

## Completed work

- Payroll eligibility now attaches approved stage subtasks individually and
  excludes any parent task that has subtasks, preventing double payment.
- Payroll eligibility no longer joins through every active assignment, so a
  multi-assignee stage produces one row. Payee resolution is deterministic:
  the approved-submission assignee wins; legacy rows fall back to the first
  active assignment in documented `idx`/`id` order.
- `GET /api/payroll/runs/{run_id}/tasks` returns parent task metadata and a
  deterministic row order for grouping.
- The payroll review UI groups child stage rows under a full-width song header
  and keeps the parent song out of the payable rows.
- Payslip approval closes each attached task with workflow-ledger and audit
  entries. Added missing audit coverage for payslip creation, payroll-run
  approval, payroll-period lifecycle transitions, and carry-over; carry-over
  also writes workflow-ledger and audit rows.
- HR approved-unpaid counts apply the same parent exclusion.
- `docs/payroll.md` now documents the subtask eligibility and deterministic
  payee rule.
- Verification: `tests/api/test_payroll_task_closing.py` passed 4/4,
  `tests/api/test_subtasks_api.py` passed 19/19, and the full backend suite
  passed 655/655.

## Blockers and carryover

- No carryover for the Thursday walkthrough.
- Payroll run task loading still performs per-row project/approver lookups;
  parent lookup is batched, but broader query consolidation remains a
  performance follow-up.
- Final Pay line display is flat rather than song-grouped; the review Tasks
  tab has the required grouping.
- Browser verification used scratch `oc_hq_journey_test` through backend port
  8007 and frontend port 5174.

## Check-in

Owners, results, and decisions: backend, frontend, payroll API, and browser
walkthrough checks passed on December 26. Stages are paid independently; the
parent song is a grouping/rollup row only.

Previous: [Wednesday, December 30](03-wed-stage-approval-rollup.md) · Next: [Friday, January 1](05-fri-closeout.md) · Week index: [INDEX](INDEX.md)
