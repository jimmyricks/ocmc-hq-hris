---
date_created: 2026-12-26
date_modified: 2026-12-26
title: Friday - Closeout
description: January 1 rerun Monday to Thursday walkthroughs and record evidence; no new build
---

# Friday, January 1, 2027 - Closeout

**Feature goal:** Every walkthrough from Monday to Thursday is rerun in the
browser, and the results are recorded. No new feature is built today.

**Status (Dec 26):** Completed early on the scratch databases. Friday is a
holiday, so the closeout was run during the same implementation session.

## Walkthrough (route, role, test data)

1. Rerun Monday's six steps on a fresh song.
2. Rerun Tuesday's six steps on a fresh song.
3. Rerun Wednesday's six steps on a song with four stages.
4. Rerun Thursday's six steps on a locked period.
5. Record each result in the day's checkpoint table.
6. Anything that fails or is not run moves to the next sprint's Monday, with
   its failing step and an owner.

## Assignments

- **Integration/review:** Runs every walkthrough and records the evidence.
- No feature lanes are active today.

## Decisions

- Friday builds nothing new. Carryover follows the rules in the
  [index](INDEX.md).

## End-of-day checkpoint

| Check | Result | Evidence |
| --- | --- | --- |
| Monday walkthrough rerun | Passed | On `Closeout Fresh Song 1798296145`, the browser Stages section showed Writing, Arrangement, Recording, and Mixing and mastering in order. Browser General Task still had no Stages control, and the General-project create-subtask API returned 400. |
| Tuesday walkthrough rerun | Passed | Browser showed `Writing — Iven, Earl`; Iven's and Earl's browser queues both showed Writing as To Do. API checks confirmed both assignee task lists, refused a non-member with 400, refused an employee assignment change with 403, and repeated quick-add without duplicates. |
| Wednesday walkthrough rerun | Passed | Browser showed the unapproved stage song In Progress, the rollup song Approved with `4 of 4 approved`, the reversal note under Mastering polish, and rollup attribution in Activity. API regression tests covered partial approval, final approval, reversal, direct parent submit/approval refusal, and outside-reviewer refusal. |
| Thursday walkthrough rerun | Passed | Browser payroll review grouped four stage rows under `API Stage Rollup Song 1798295494` with amounts ₱111/₱222/₱333/₱444, no parent pay row, and total/net pay ₱1,110.00. Backend tests covered unapproved-stage exclusion and locked-stage immutability. |

## Completed work

- Reran the Monday/Tuesday create, assignee, quick-add, permission, and
  negative-type checks on a fresh browser song.
- Reran the Wednesday approval-rollup checks on browser-seeded approved and
  rejected stage songs.
- Reran the Thursday payroll review through the browser as a payroll manager
  and confirmed task grouping, totals, and Final Pay.
- Final verification completed:
  - backend full suite: **655 passed**,
  - subtask API suite: **19 passed**,
  - payroll closing suite: **4 passed**,
  - frontend `npm run check`: **0 errors, 0 warnings**,
  - frontend production `npm run build`: passed,
  - migration head `e7f1a3b5c9d2` verified present on `oc_hq`, `oc_hq_test`,
    and `oc_hq_journey_test`.

## Blockers and carryover

No walkthrough failed. These follow-ups should be considered for the next
sprint rather than blocking this one:

- Re-approval of a previously reversed submission can replace the stored
  approved-rate snapshot; decide whether reapproval must use a new submission
  version or preserve the original snapshot separately. Owner: backend/API.
- Payroll locking silently skips an approved task when its resolved payee is
  inactive or missing; surface this in review or block locking with a clear
  error. Owner: backend/API.
- Add route-level carry-over coverage and a regression test that a carried-over
  task becomes eligible in a later period. Owner: backend/API.
- Decide whether HR's approved-task count should exclude tasks attached to an
  in-review payroll run before payslip approval. Owner: payroll/product.
- Consolidate per-row project/approver lookups in the payroll run-task endpoint
  if row counts become large. Owner: backend/API.
- Optionally group Final Pay task lines by song the same way the Tasks review
  tab does. Owner: frontend/UI.

## Check-in

Owners, results, and decisions: integration/review passed all four daily
walkthroughs on December 26 using scratch data. No new feature work was added
during closeout; the only late implementation hardening was payroll audit and
workflow-ledger coverage required by the repository payroll rules. No commit
or push was made.

Previous: [Thursday, December 31](04-thu-stage-payroll.md) · Week index: [INDEX](INDEX.md)
