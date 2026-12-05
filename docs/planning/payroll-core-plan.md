---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Payroll Core Plan (DTR, Task Pay, Payslip Snapshot)
description: Earlier payroll core implementation plan kept for reference; not a daily sprint plan
---

> Reference only. This plan predates the Dec 5 decisions. Where it conflicts
> with the Tuesday decisions, the sprint records win.

# Sprint: Payroll Core (DTR + Task Pay + Payslip Snapshot)

**Stack:** Svelte (frontend), FastAPI (backend), PostgreSQL (DB)
**Goal:** One payroll page where HR reviews, adjusts, and approves pay per employee for a period. Approved payslips are immutable snapshots.
**Out of scope (next sprint):** SSS/PhilHealth/Pag-IBIG, withholding tax, loans/cash advances, leave and holiday rules, 13th month, late grace-period rules beyond the simple one defined here.

> Agent instructions: implement the tasks in order. Each task has acceptance criteria; do not mark a task done until they pass. Use migrations for all schema changes. Write tests for all money computations. Use `NUMERIC(12,2)` for money, never float. Keep all timestamps in UTC; store the company timezone in config and convert at the edges.

---

## Implementation Tracker

Status reflects the current implementation. `Partial` means some related functionality exists, but the task's acceptance criteria are not yet met.

| Task | Status | Existing implementation / gap |
| ---- | ------ | ----------------------------- |
| 1. Schema + migrations | Partial | Added payroll runs, raw punches, DTR adjustments, snapshots, money fields, task locking, period-state constraints, and reversible migration logic. On a bootstrapped PostgreSQL 18 scratch DB, `downgrade -1` then `upgrade head` passes after fixing a duplicate `created_by` column and an index created before its table in `20261203_payroll_core.py`. Direct SQL checks confirm payslip and payslip-line UPDATE/DELETE, illegal period transitions, and punch edits after lock are rejected by the database. Migration tests from the legacy workspace baseline run on PostgreSQL and pass; `20261203` tolerates a missing `payroll_settings.default_period_end_day` column (verified on a scratch database). Real database: a `pg_dump` backup was taken (`~/oc_hq_backups/oc_hq_20261204_181721.dump`) and restored to a scratch copy, which is at `20261203_payroll_core` (head); the real database is also at head. Open: `alembic check` reports drift between the models and the migrated schema (indexes, nullability, a sequence, and some columns on `assistant_*`, `core_workflows`, and `task`/`payroll` tables), so the migrations do not yet reproduce the models exactly. A blank database also cannot run `alembic upgrade head` from the first revision (`20261020` needs `core_users`; pre-existing). |
| 2. Payroll period service | Partial | Canonical 1-15 / 16-month-end creation and overlap rejection, plus legal and illegal transitions, pass on PostgreSQL. Scheduled creation is not yet verified. |
| 3. Punch editing rules and audit | Partial | Punches are dual-written to the canonical table with actor/time audit; app and database guards prevent edits after lock. HR In/Out edits are stored as `set_punch` DTR adjustments (migration `20261205_dtr_punch_overrides`), and raw punches stay unchanged. Legacy correction requests are not yet reconciled with canonical punch adjustments. |
| 4. Supervisor task approval | Partial | Approval snapshots fixed Decimal amount/rate/quantity and approval actor/time; reassignment and re-approval are guarded while locked. Task create with a timezone-aware `due_date` now stores UTC. The `done` state is removed: `approved` is the only pay-eligible state, and `closed` is set when the payslip is approved. Locked tasks reject updates in the API and in the database trigger (`20261206_task_closed_on_payslip`). Open: a task type from another workspace returns 500 instead of a 4xx; the drawer fields for locked tasks are disabled in code but not yet checked in a browser; the three `done` tasks in `oc_hq` (Areglo, Poster, Reel 1) are unpaid and need a decision; existing workflow variants still need integration coverage. |
| 5. Payroll lock job | Partial | Added scheduled end-of-day locking, transactional/idempotent run generation, full-time rate validation, and eligible-task association. PostgreSQL tests pass for idempotent locking, rollback when recompute fails, and DTR/task locks after lock. Browser lock on an empty period is refused with a clear message. Eligibility now uses the approval date: only unpaid tasks approved inside the period (company timezone) are locked, and a later approval rolls into the next period. The Dec 1-15 2026 period was locked on oc_hq: 4 runs created, and `payroll.ft.01` is approved with a payslip snapshot; `ft.02`, `pt.01`, and `pt.02` are still draft. Open: scheduled trigger on the 15th and 30th is not verified; the open punch for `payroll.ft.02` on Dec 3 is flagged in the DTR but unresolved; the Oct 16-31 tasks (Areglo, Poster, Reel 1) have no period yet; the Oct 1-15 period has a legacy entry that blocks its lock. |
| 6. Payroll API | Partial | Live check on PostgreSQL: an employee gets 403 on period creation and on the HR overview. PayrollRun endpoints are the only active mutation workflow. New endpoints: `PUT /runs/{id}/lines/{line_id}` edits an override line, and DTR adjustments accept `set_punch`. Task inclusion no longer needs a reason. Legacy per-entry adjustment, approval, payment, generic CRUD, workflow, and child writes are rejected, and preview is retired. Historical reads remain available. Focused tests cover HR/finance/employee access and retired writes; the full permission matrix (Task 6 below) remains pending. |
| 7. Approve + snapshot | Partial | Acceptance met earlier on PostgreSQL: base-rate changes after approval leave the payslip unchanged, a task cannot be snapshotted into two payslips, approved-run mutation is rejected, and payslip/line UPDATE and DELETE are blocked by the database. Employees read only their own payslips. New: payslip approval sets every task on the run to `closed` (included or not), and carry-over sets a released task back to `approved`. Migration `20261206_task_closed_on_payslip` lets the trigger allow only those two transitions. `pdemo-task-04` is backfilled to `closed`. Open: payslip approval through the trigger is not yet tested end to end; no test covers the closing or carry-over rules; the approved payslip view is UI-only. |
| 8. Consolidated payroll page | In progress | Browser-checked against a PostgreSQL demo backend: HR creates a period through the UI, the detail page shows "Lock period" only while OPEN, and locking an empty period shows a clear error. Role-hiding is verified: the employee gets an access error and no "New Pay Period" button (hidden in this pass using the same `can_manage_payroll` rule as the backend), while HR still sees it. Built: consolidated page (`/payroll/[periodId]`), DTR edits saved on Approve DTR, Tasks with Approve tasks, Final Pay with an Add override mode (New Amount column, old/new summary), and an approved payslip view. Verified on the Dec period: lock, DTR approval, and payslip approval for `payroll.ft.01`. Open: approve/mark-paid by a finance role (no Finance role exists yet), read-only checks on approved runs, loading and error states, and screenshots for the evidence log. Still open: Final Pay New Amount for Semi-monthly base, Absence, and Tasks saves as override lines, and absence changes do not move Gross (see TODO). |
| 9. Tests and docs | Partial | Full backend suite on PostgreSQL: 302 passed, 0 failed, 7 skipped. HR visibility now matches the workspace tests, and the legacy migration tests run on PostgreSQL. Test isolation truncates non-SQLite test databases before each test, and destructive resets require a database name ending in `_test`; documented in `backend/tests/README_TESTS.md`. Open: `alembic check` reports model/schema drift on a restored copy of the real database (see Task 1), so the migration chain does not yet reproduce the models exactly. Docs: open items are tracked in `docs/TODO.md`. |

Update this table as each task's full acceptance criteria pass; do not mark a task complete for partial or legacy-equivalent behavior.

Retirement decision applied: `PayrollEntry`, `PayrollLineItem`, and `Invoice` records are preserved as historical data; active payroll totals and employee views use only `PayrollRun` and immutable `Payslip` snapshots. Legacy entry mutation and preview endpoints return 409, generic entity CRUD/workflow/child writes are blocked, service-level generation delegates to the canonical lock, and legacy per-entry adjustment/approval/payment are rejected. Three legacy tests are skipped because their behavior is superseded by canonical lifecycle tests.

Latest checks: `pnpm check` passes with 0 errors/warnings. Payroll and workflow suites on the scratch test database (`backend_test`, port 5433): 73 passed, 3 skipped (run after the `done` removal and the closing change). The full backend suite was last run before these changes (298 passed, 4 pre-existing failures, 7 skipped) and needs a re-run. Migration downgrade and re-upgrade were run on a separate scratch database. Do not run downgrade against the application database; it drops payroll-core tables. Note: `backend/.env` points `DATABASE_URL` at the application database, so always set `DATABASE_URL` and `TEST_DATABASE_URL` to scratch databases when running tests or seeds.

---

## 1. Core Concepts

**Employee types**

- `full_time`: has `base_rate` (monthly), paid semi-monthly. Has a DTR. Can also be paid for out-of-scope tasks.
- `part_time`: no base rate, no DTR. Paid only for approved tasks.

**Pay period:** semi-monthly (1st-14th, 15th-end of month). Pay dates are the 15th and the last day of the month.

**Period state machine** (single source of truth; enforce server-side)

```
OPEN -> LOCKED -> IN_REVIEW -> APPROVED -> PAID
```

| State     | Meaning                                                                     | Who/what moves it                               |
| --------- | --------------------------------------------------------------------------- | ----------------------------------------------- |
| OPEN      | Employees can edit their own punches. Tasks can be approved by supervisors. | Created automatically                           |
| LOCKED    | Payroll job ran: DTRs and eligible tasks frozen. Employees cannot edit.     | Payroll job (scheduled or manual trigger by HR) |
| IN_REVIEW | HR is reviewing/adjusting payroll runs                                      | Automatic after lock completes                  |
| APPROVED  | All payslips approved; snapshots written; immutable                         | HR (after every payslip approved)               |
| PAID      | Marked paid                                                                 | Finance/HR admin role                           |

Per-employee payslips also have their own status: `DRAFT -> APPROVED`.

**Task eligibility rule**
A task is eligible for a period when:

1. `status = approved` (approved by a project supervisor in the PM module). After the payslip is approved, the task moves to `closed`. There is no `done` state.
2. `payroll_period_id IS NULL` (not yet locked into a period)
3. `approved_at` falls inside the period's dates (company timezone). A task approved after the period end rolls into the next period.
4. `pay_amount` is set (fixed at task creation or supervisor approval, not at payroll time)

When the payroll job runs, all eligible tasks get `payroll_period_id` set and become **locked** (not editable, not re-approvable). Tasks approved after the lock roll into the next period automatically.

---

## 2. Database Schema (migrations)

Adjust names to match the existing schema; add columns to existing tables where they already exist.

### 2.1 Alter existing

```sql
-- employees
ALTER TABLE employees
  ADD COLUMN employment_type TEXT NOT NULL CHECK (employment_type IN ('full_time','part_time')),
  ADD COLUMN base_rate NUMERIC(12,2),               -- monthly, null for part_time
  ADD COLUMN rate_divisor INT NOT NULL DEFAULT 313, -- working days/year used for daily rate
  ADD COLUMN hours_per_day NUMERIC(4,2) NOT NULL DEFAULT 8;

-- tasks
ALTER TABLE tasks
  ADD COLUMN pay_amount NUMERIC(12,2),              -- fixed amount payable
  ADD COLUMN is_out_of_scope BOOLEAN NOT NULL DEFAULT FALSE, -- full-time only; part-time tasks are always payable
  ADD COLUMN approved_by UUID,
  ADD COLUMN approved_at TIMESTAMPTZ,
  ADD COLUMN payroll_period_id UUID NULL,           -- set when locked by payroll job
  ADD COLUMN payslip_id UUID NULL;                  -- set when included in an approved payslip
```

### 2.2 New tables

```sql
CREATE TABLE payroll_periods (
  id UUID PRIMARY KEY,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  pay_date DATE NOT NULL,
  status TEXT NOT NULL DEFAULT 'OPEN'
    CHECK (status IN ('OPEN','LOCKED','IN_REVIEW','APPROVED','PAID')),
  locked_at TIMESTAMPTZ,
  locked_by UUID,                -- null if scheduled job
  approved_at TIMESTAMPTZ,
  approved_by UUID,
  paid_at TIMESTAMPTZ,
  paid_by UUID,
  UNIQUE (start_date, end_date)
);

-- Raw punches. Never overwritten by HR.
CREATE TABLE time_punches (
  id UUID PRIMARY KEY,
  employee_id UUID NOT NULL,
  punch_in TIMESTAMPTZ NOT NULL,
  punch_out TIMESTAMPTZ,
  work_date DATE NOT NULL,
  source TEXT NOT NULL DEFAULT 'employee', -- employee | hr_manual
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Audit trail of every edit to a punch (employee edits pre-lock and HR adjustments)
CREATE TABLE time_punch_audit (
  id UUID PRIMARY KEY,
  punch_id UUID NOT NULL,
  changed_by UUID NOT NULL,
  changed_by_role TEXT NOT NULL,         -- employee | hr
  old_punch_in TIMESTAMPTZ, old_punch_out TIMESTAMPTZ,
  new_punch_in TIMESTAMPTZ, new_punch_out TIMESTAMPTZ,
  reason TEXT,
  changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- HR adjustments applied on top of raw punches, only after lock
CREATE TABLE dtr_adjustments (
  id UUID PRIMARY KEY,
  payroll_period_id UUID NOT NULL,
  employee_id UUID NOT NULL,
  work_date DATE NOT NULL,
  adjustment_type TEXT NOT NULL,         -- add_minutes | deduct_minutes | mark_present | mark_absent | approve_overtime
  minutes INT,
  reason TEXT NOT NULL,
  created_by UUID NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payroll_runs (               -- one per employee per period
  id UUID PRIMARY KEY,
  payroll_period_id UUID NOT NULL REFERENCES payroll_periods(id),
  employee_id UUID NOT NULL,
  employment_type TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT','APPROVED')),
  dtr_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (dtr_status IN ('N/A','PENDING','APPROVED')),
  approved_by UUID,
  approved_at TIMESTAMPTZ,
  UNIQUE (payroll_period_id, employee_id)
);

CREATE TABLE payslips (                   -- immutable snapshot, created on approval
  id UUID PRIMARY KEY,
  payroll_run_id UUID NOT NULL UNIQUE REFERENCES payroll_runs(id),
  employee_id UUID NOT NULL,
  payroll_period_id UUID NOT NULL,
  snapshot JSONB NOT NULL,                -- base_rate, divisor, hours_per_day, hourly rate, DTR summary, config used
  gross_pay NUMERIC(12,2) NOT NULL,
  total_deductions NUMERIC(12,2) NOT NULL DEFAULT 0,
  net_pay NUMERIC(12,2) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payslip_lines (
  id UUID PRIMARY KEY,
  payslip_id UUID NOT NULL REFERENCES payslips(id),
  line_type TEXT NOT NULL CHECK (line_type IN ('earning','deduction')),
  source TEXT NOT NULL CHECK (source IN ('base','absence','late','undertime','overtime','task','override')),
  description TEXT NOT NULL,
  amount NUMERIC(12,2) NOT NULL,          -- always positive; line_type gives the sign
  reference_type TEXT,                    -- task | dtr_adjustment | override
  reference_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Draft working lines before approval (HR edits these on the Final Pay tab)
CREATE TABLE payroll_run_lines (
  id UUID PRIMARY KEY,
  payroll_run_id UUID NOT NULL REFERENCES payroll_runs(id),
  line_type TEXT NOT NULL CHECK (line_type IN ('earning','deduction')),
  source TEXT NOT NULL,
  description TEXT NOT NULL,
  amount NUMERIC(12,2) NOT NULL,
  reference_type TEXT,
  reference_id UUID,
  override_reason TEXT,                   -- required when source = 'override'
  created_by UUID
);

CREATE TABLE payroll_run_tasks (          -- which locked tasks HR checked for inclusion
  payroll_run_id UUID NOT NULL REFERENCES payroll_runs(id),
  task_id UUID NOT NULL REFERENCES tasks(id),
  included BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (payroll_run_id, task_id)
);
```

Indexes: `time_punches(employee_id, work_date)`, `tasks(payroll_period_id)`, `tasks(status, payroll_period_id)`, `payroll_runs(payroll_period_id)`.

**Immutability enforcement (DB level):** add triggers that raise an exception on UPDATE/DELETE of `payslips` and `payslip_lines`, and on UPDATE of `time_punches` / locked `tasks` when the linked period status is not `OPEN`. App-level checks alone are not sufficient.

---

## 3. Computation Rules (implement as pure functions with unit tests)

```
daily_rate   = (base_rate * 12) / rate_divisor
hourly_rate  = daily_rate / hours_per_day
semi_monthly_base = base_rate / 2
```

- **Base line:** `semi_monthly_base` as an earning (`source = base`).
- **Absence deduction:** `daily_rate * absent_days` (a working day with no punches and no HR `mark_present`).
- **Late / undertime deduction:** `hourly_rate * (late_minutes + undertime_minutes) / 60`. Scheduled shift start/end and grace period come from config (`SHIFT_START`, `SHIFT_END`, `GRACE_MINUTES`, default 0). Keep these configurable; full rules come next sprint.
- **Overtime:** compute **potential OT minutes** = minutes worked beyond shift end. OT is paid only when an `approve_overtime` adjustment exists. Rate: `hourly_rate * 1.25 * approved_ot_minutes / 60`.
- **Task lines:** one `earning` line per included task, `amount = task.pay_amount`, reference to the task.
- **Override line:** HR may add a free-form earning or deduction line with `override_reason` (mandatory) and `created_by`.
- `gross_pay` = sum of earnings - absence/late/undertime deductions. Treat attendance deductions as `deduction` lines but present them under the base pay in the UI. `net_pay = gross_pay - other deductions` (none this sprint, but the structure must support them).
- Rounding: round each line to 2 decimals (half-up) before summing.
- Part-time: no base, no attendance lines; only task and override lines.
- Weekdays/working days are derived from a configurable work-week (default Mon-Sat). Holidays and leave are NOT handled this sprint; leave a clearly marked hook (`# TODO next sprint: leave/holiday`).

---

## 4. Tasks

### Task 1: Schema + migrations

- Create migrations in 2.1 and 2.2, plus indexes and immutability triggers.
- **Acceptance:** migrations apply on a clean DB and on the existing DB with data; rollback works; trying to UPDATE a `payslips` row or a punch in a non-OPEN period fails at DB level.

### Task 2: Payroll period service

- Endpoint/service to create the next period automatically (seed job) and fetch current/previous periods.
- State transitions enforced in one service function `transition(period, to_state, actor)`; illegal transitions return 409.
- **Acceptance:** unit tests cover all legal and illegal transitions.

### Task 3: Punch editing rules and audit

- Employee can create/edit own punches only when the period containing `work_date` is `OPEN`. Every edit writes `time_punch_audit`.
- After lock, employees get 403 on edits. (Correction requests are a later sprint; leave a TODO.)
- **Acceptance:** edit pre-lock works and is audited; edit post-lock returns 403; raw punches are never modified by HR (HR uses `dtr_adjustments`).

### Task 4: Supervisor task approval in the PM module

- Supervisors approve tasks: sets `status = approved`, `approved_by`, `approved_at`, and requires `pay_amount` (if not set at creation).
- Only supervisors of the task's project can approve. A task already locked to a period cannot be edited, un-approved, or re-assigned (409).
- **Acceptance:** approved task shows as eligible for the next lock; locked task rejects edits.

### Task 5: Payroll lock job

- Job `lock_period(period_id)` runs on schedule (15th and 30th, configurable) and can be triggered manually by HR. It must be **idempotent and transactional**:
  1. Verify period is `OPEN`; set to `LOCKED`, record `locked_at`.
  2. Set `tasks.payroll_period_id` for all eligible tasks (rule in Section 1).
  3. Create a `payroll_runs` row per employee who is full-time, or part-time with at least one eligible task. Full-time: `dtr_status = PENDING`; part-time: `N/A`.
  4. Create `payroll_run_tasks` rows (`included = false`) for each locked task.
  5. Pre-generate draft `payroll_run_lines` (base + attendance deductions + potential OT left unpaid) for full-time employees.
  6. Move period to `IN_REVIEW`.
- If any step fails, roll back everything. Running it twice must not create duplicates.
- Handle open punches (punch-in without punch-out): flag as an anomaly, do not guess a punch-out.
- **Acceptance:** after run, DTR edits and task edits are blocked; second run is a no-op; failure mid-job leaves the period `OPEN`.

### Task 6: Payroll API

- `GET /payroll/periods/{id}/runs`: list of pending employees with `employment_type`, `dtr_status`, `tasks_pending_count`, `status`, `draft_net`.
- `GET /payroll/runs/{id}`: run detail (employee, type, summary).
- `GET /payroll/runs/{id}/dtr`: daily rows (raw punches, worked minutes, late, undertime, potential OT, anomalies, adjustments applied) + attendance deduction summary.
- `POST /payroll/runs/{id}/dtr/adjustments`: create a `dtr_adjustment` (reason required); recompute draft lines.
- `POST /payroll/runs/{id}/dtr/approve`: sets `dtr_status = APPROVED`; blocked if unresolved anomalies exist unless HR acknowledges them.
- `GET /payroll/runs/{id}/tasks` and `PUT /payroll/runs/{id}/tasks` (toggle `included`); recompute draft lines.
- `GET /payroll/runs/{id}/final` and `POST /payroll/runs/{id}/lines` (override line, reason required).
- `POST /payroll/runs/{id}/approve`: see Task 7.
- `POST /payroll/periods/{id}/approve`: allowed only when all runs are `APPROVED`; period to `APPROVED`.
- `POST /payroll/periods/{id}/mark-paid`: finance role; period to `PAID`.
- Roles: `employee`, `supervisor`, `hr`, `finance`. HR approves runs; finance marks paid. Enforce server-side.
- **Acceptance:** endpoint tests for each role/permission; anything mutating a run after `APPROVED` returns 409.

### Task 7: Approve + snapshot

- `approve(run)` in a single transaction:
  1. Validate: DTR approved (full-time), no override line without reason.
  2. Recompute all lines from source data.
  3. Create `payslips` row with `snapshot` JSONB containing: `base_rate`, `rate_divisor`, `hours_per_day`, `daily_rate`, `hourly_rate`, shift config used, DTR daily summary, adjustment IDs, and included task IDs/amounts.
  4. Copy lines into `payslip_lines`.
  5. Set `tasks.payslip_id` for included tasks; set `payroll_runs.status = APPROVED`.
- Tasks that were locked but **not** included remain pending for HR: they are released (`payroll_period_id = NULL`) back to the pool for the next period only through an explicit "carry over" action, never silently. Implement `POST /payroll/runs/{id}/tasks/carry-over`.
- Payslips never recompute after creation, even if `base_rate` changes later.
- **Acceptance:** changing an employee's base_rate after approval doesn't change the payslip; a task cannot appear in two payslips (unique constraint on `tasks.payslip_id` usage enforced by logic and test).

### Task 8: Payroll page (Svelte)

- Route `/payroll`: period selector (default current) + status badge; data table of employees (name, type, DTR status, tasks pending, run status, draft net). Sort/filter by status.
- Click a row opens a detail panel/drawer.
  - **Full-time:** tabs `DTR` | `Tasks` | `Final Pay`.
  - **Part-time:** tabs `Tasks` | `Final Pay` only.
- **DTR tab:** daily table (date, in, out, worked, late, undertime, potential OT, anomaly flags); inline "Adjust" action with required reason; summary of base minus attendance deductions; "Approve DTR" button.
- **Tasks tab:** data table with checkbox column (included), task name, project, approved by/date, amount; footer shows total of checked tasks.
- **Final Pay tab:** line items (base, deductions, tasks, overrides), "Add override" form (amount, type, reason), totals, "Approve payslip" button. Read-only once approved, with a link to the snapshot view.
- Period-level actions (HR): "Lock now" (manual trigger), "Approve period"; finance: "Mark paid". Buttons visible only when the state allows.
- Everything read-only when the run is `APPROVED`.
- **Acceptance:** all interactions work against the API; role-based UI hiding; loading/error states handled; no editable inputs in locked or approved states.

### Task 9: Tests and docs

- Unit tests for computation (Section 3) with at least these cases: full month no absences; absences; late + undertime; OT approved vs unapproved; part-time tasks only; override line; rounding.
- Integration tests for lock job idempotency and rollback.
- Short `docs/payroll.md` describing states, eligibility rules, and computation formulas.

---

## 5. Definition of Done

- All acceptance criteria met; migrations reversible.
- Money computations covered by tests; no floats used for money.
- Locked/approved data cannot be changed through API or direct SQL update.
- Every HR change (DTR adjustment, override, task inclusion) records who, when, and why.
- No TODO left unmarked: deferred items are labelled `# TODO next sprint` with the topic (government deductions, tax, leave/holidays, 13th month, correction requests).

## 6. Open Decisions (confirm before or during the sprint; defaults given)

| Question                      | Default                                                  |
| ----------------------------- | -------------------------------------------------------- |
| Rate divisor                  | 313 (Mon-Sat); configurable per employee                 |
| Shift and grace period        | 9:00-18:00, grace 0 min; configurable                    |
| Task belongs to period by     | approval time (`approved_at <= lock_time`)               |
| OT rate multiplier            | 1.25, only when approved                                 |
| Lock schedule                 | 15th and 30th at end of day (company timezone)           |
| Employees who edit after lock | Not allowed this sprint; correction requests next sprint |
