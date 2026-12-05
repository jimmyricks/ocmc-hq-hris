# Payroll Workflow

## Period states

Payroll uses one period state machine:

`OPEN -> LOCKED -> IN_REVIEW -> APPROVED -> PAID`

- `OPEN`: punches may be recorded and supervisors may approve task submissions.
- `LOCKED`: a scheduled or HR-triggered operation snapshots eligible work; editing is closed.
- `IN_REVIEW`: HR reviews DTR, task inclusion, adjustments, overrides, and net pay.
- `APPROVED`: every employee run is approved and its payslip snapshot is immutable.
- `PAID`: Finance or HR records the payment.

Periods cover days 1-14 and 15-month-end. The pay dates are the 15th and the
last day of the month. Each period is created and locked at the end of its last
day, which is the 14th and the last day of the month. Scheduled period creation and locking use `PAYROLL_TIMEZONE`;
stored timestamps are UTC.

## Eligibility

- Full-time profiles require a positive monthly base rate and have DTR review.
- Part-time profiles have no base rate and no DTR; eligible task pay is their
  base payroll input.
- The employee type, base rate, rate divisor, and hours/day are copied to the
  payroll run at lock, so editing a profile cannot silently change an active
  review.
- A task is included in a locked period only when it is approved, has a fixed
  `pay_amount`, has no `payroll_period_id`, and its approval timestamp is no
  later than the period lock.
- HR must record a reason for each eligible task inclusion or exclusion.
- HR task-inclusion decisions, DTR adjustments, anomaly acknowledgements,
  overrides, and carry-overs record an actor, timestamp, and reason where
  applicable.
- Excluded tasks remain assigned to their locked period until HR explicitly
  carries them over. A task can be associated with only one payslip.

## Computation

All money calculations use `Decimal` and round each pay line to two decimal
places using half-up rounding.

- Semi-monthly full-time base pay: `monthly_base_rate / 2`.
- Daily rate: `monthly_base_rate * 12 / rate_divisor` (default divisor `313`).
- Hourly rate: `daily_rate / hours_per_day` (default `8`).
- Absence deduction: `daily_rate * absent_work_days`.
- Late or undertime deduction: `hourly_rate * adjusted_minutes / 60`.
- Approved overtime: `hourly_rate * overtime_multiplier * approved_minutes / 60`;
  overtime defaults to `1.25` and potential overtime is not paid without an
  explicit HR approval adjustment.
- Part-time earnings: fixed amounts from included, approved tasks, plus
  documented earning overrides. Part-time employees do not receive a base-pay
  or DTR calculation.
- A deduction override is recorded as a positive amount with its line type
  supplying the deduction sign.

At payslip approval, the system stores the pay lines and a snapshot of the
employee rates, divisor, hours, shift/work-week settings, DTR summary,
adjustments, and included task IDs and amounts. Later profile changes do not
recompute an approved payslip.

## Legacy payroll archive

`PayrollEntry`, `PayrollLineItem`, and `Invoice` rows are retained only for
historical reads. They are excluded from active payroll totals and employee
self-service payslips. Legacy per-entry preview, rate adjustment, approval,
payment, and generic CRUD/workflow writes are rejected; new payroll must use
period locks, `PayrollRun`, and `Payslip`.

Periods containing legacy entries cannot be locked automatically. Reconcile
those records explicitly before moving the period into the canonical workflow;
the system does not guess whether an old entry was already paid or duplicate
task amounts during conversion.

## Deferred

- TODO next sprint: leave and holiday rules, correction requests after lock,
  statutory contributions and tax, loans/cash advances, and 13th-month pay.
