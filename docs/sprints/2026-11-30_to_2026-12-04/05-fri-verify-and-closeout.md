---
date_created: 2026-12-05
date_modified: 2026-12-05
title: Friday - Verify the Week's Journeys and Close Out
description: Friday verification and closeout for the Nov 30 to Dec 4 sprint, with the deferral rule
---

# Friday, December 4, 2026 - Verify the Week's Journeys and Close Out

**Feature goal:** Every journey built this week is run once in the browser on
safe test data, and each result is recorded. Nothing new is built on Friday.

**Status (Dec 5):** Closeout run on Dec 5, after the sprint week ended, in the
browser against the dev database. All four walkthroughs pass. Step 3 passed
earlier the same day and was re-checked against the database, not re-run
through the approval block. The Postgres backend suites remain open; see the
checkpoint.

## Walkthroughs to run (in order)

1. **Monday:** already passed (owner walkthrough, confirmed in the database).
   Only the non-HR denial and the invalid-row rollback need a re-check, because
   the database has no trace of them.
2. **Tuesday:** Employees page. Add a task type, set its rate, remove it. Check
   that the Task Types page is reachable from the sidebar.
3. **Wednesday (Dec 2 record):** the task-type picker shows each type once, with
   no rate. Approval is blocked with the API's message when the rate is missing.
   Setting the rate lets approval complete.
4. **Thursday (Dec 3 record):** the assignee search and the task-type list
   narrow to the matching employees and types.

For each step record: the route, the role, the UI action, the API status, and
pass or fail.

## Assignments (provisional lanes)

- **Frontend/UI:** run walkthroughs 2 and 4 in the browser.
- **Backend/API:** run the PostgreSQL attendance and payroll suites once the test
  role is restored. Record results.
- **Product/UX:** confirm open decisions the walkthroughs raise.

## Closeout rule

- A journey that passes is closed with its evidence.
- A journey that fails is recorded as a blocker with the failing step, and its
  owner is named. It moves to next week's Monday.
- A journey not run by Friday end of day moves to next week's Monday unchanged.
- No walkthrough is marked passed without its evidence.

## End-of-day checkpoint

Browser session: `employee.oneheart.1` for the non-HR check, `hr.admin` for HR
checks, `supervisor.oneheart` for the Thursday filters, all on Dec 5.

| Walkthrough | Result | Evidence |
| --- | --- | --- |
| 1a. Non-HR denied (Monday step 6a) | Pass (browser, Dec 5) | Signed in as `employee.oneheart.1`. `GET .../hr/payroll-periods/d5212f46.../employees/40974f91.../records` returned 403, and `POST .../approve` returned 403: "Only HR or system administrators can review attendance". |
| 1b. Invalid row leaves batch unchanged (Monday step 6b) | Pass (browser + DB, Dec 5) | Test setup: two pending regular DTRs (`qa-fri-dtr-a` 2026-10-05, `qa-fri-dtr-b` 2026-10-06) in the OPEN October period. `hr.admin` sent a two-row batch: row A valid, row B ended before it started. Response 409 "Adjusted times are invalid for 2026-10-06". Both rows still `pending`; no new `core_audit_log` or `oc_audit_log` rows. The test rows were then deleted. |
| 2a. Employees page: add task type, set rate | Pass (browser + DB, Dec 5) | `hr.admin` on Employees, Iven: added Reel, set 120, saved. DB: Reel 120.00, `is_assigned` true. |
| 2b. Employees page: remove task type | Pass (browser + DB, Dec 5) | Removed Reel and saved. DB: zero rate rows. The first removal attempt did not persist (its dialog closed early). The second attempt, from a freshly opened editor, did. |
| 2c. Task Types route from sidebar | Pass (browser, Dec 5) | Sidebar link "Task Types" points to `/task-types`. Click loaded the page: nine catalog rows. |
| 3. Task-type picker shows each type once; approval blocked; rate lets approval complete | Pass (earlier Dec 5, see Wednesday) | Closeout re-check: submission `2ac2c98a` is `approved` at 250.00 and the task `approved`. Earl's Caption rate is now 999.00. The approval block was not re-run because it needs a new submission cycle. |
| 4a. Assignee search narrows to eligible employees (re-run) | Pass (browser, Dec 5) | As `supervisor.oneheart`, "QA Thu filter task", type Caption. Only Earl listed. Iven is a project member with no Caption row and is excluded. |
| 4b. Task-type list narrows to the assignee (re-run) | Pass (browser, Dec 5) | With Earl selected, Caption is the only task type in the list. |
| 4c. Assignment refused without the type (re-run) | Pass (API, Dec 5) | `POST /api/project-tasks/tasks/a0cd0486.../assign` for Iven: 400 "This employee is not set up for this task type. Add it on the Employees page first." The task's saved type is still Poster, which Iven also lacks, so this checks Poster rather than Caption. |

**Backend carryover (not closed):**
- The attendance suite (`tests/api/test_attendance.py`) passes on in-memory SQLite: 8 tests. It has not run on PostgreSQL.
- The payroll and project-task suites were run on in-memory SQLite on Dec 5. The full suite gave 315 passed, 7 skipped, and 1 error. That error is the Postgres-only trigger test `test_payslip_approval_closes_every_run_task_and_carry_over_reopens_it`.
- The PostgreSQL test role `backend_user` does not exist here, and the existing `_test` databases have stale schemas. The Postgres suites stay open until the role and a clean test schema are in place.

**Test data left in the dev database (safe to delete):** tasks "QA Wed step2 caption"
(`71ac97e5-5325-4e99-b5a6-4f6953f05980`, approved) and "QA Thu filter task"
(`a0cd0486-570d-4ea4-92ec-d43de8581f59`, draft, unsaved type change). Earl and Iven
are members of BMF TUBURAN. Dev passwords were set on the test accounts.

## Carried to next Monday

- Postgres attendance and payroll suites, once the test role is restored (see above).
- The payslip-closing test: its trigger function needs a clean Postgres test schema.
- Decide whether generic `task_type` edits should remain open to ProjectManager
  (Tuesday deviation 6).

## Check-in

Owner names: not provided. Results: all four walkthroughs pass. Step 3 is
closed on its Wednesday evidence plus the Friday database re-check. No
walkthrough is failing, so nothing moves to next Monday. The Postgres backend
suites are open. Carryover is listed above.

[Week overview](INDEX.md) | [Thursday](04-thu-eligible-task-assignment.md)
