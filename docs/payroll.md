---
date_created: 2026-12-05
date_modified: 2026-12-26
title: Payroll Workflow
description: Technical source of truth for payroll periods, runs, DTR, task pay, and payslip snapshots
---

# Payroll Workflow

This is the technical payroll reference. The client-facing workflow is in
[`features/payroll-management/GUIDE.md`](features/payroll-management/GUIDE.md).

## Period states

Payroll periods move in one direction:

`OPEN -> LOCKED -> IN_REVIEW -> APPROVED -> PAID`

- `OPEN`: attendance and task approvals can still be recorded.
- `LOCKED`: the system snapshots eligible work while payroll runs are created.
- `IN_REVIEW`: HR reviews DTR, task inclusion, overrides, and net pay.
- `APPROVED`: every employee run is approved and payslip snapshots are immutable.
- `PAID`: payment has been recorded outside the system and marked in OC HQ.

Periods cover the 1st–14th and the 15th through month-end. Scheduled creation
runs on the 14th and the last day of the month. Due open periods lock at the
end of their final day in `PAYROLL_TIMEZONE`; stored timestamps are UTC.

## Locking and eligibility

Locking is transactional and idempotent. A period already in `IN_REVIEW` can be
re-read without duplicating runs.

A task becomes a payroll candidate when it:

- is in the canonical `approved` state,
- has a fixed `pay_amount`,
- has no `payroll_period_id`,
- is not the parent of any subtask (approved subtasks are individual candidates),
- has a deterministic payee: the assignee on the approved submission that
  produced the pay snapshot, even when that assignment is now inactive; legacy
  approved tasks without an approved submission use the first active assignment
  in assignment `idx`/`id` order,
- was approved inside the period in the company timezone, and
- was approved no later than the lock time.

Candidates are attached to the employee's `PayrollRun` as `PayrollRunTask`
rows with `included=false`. HR explicitly includes or excludes each task during
review. Excluded tasks remain attached to the locked period unless HR carries
them over after payslip approval.

Every active monthly employee must have a positive base rate before locking.
Employee type, base rate, divisor, and hours per day are copied onto the run so
later profile edits do not change the in-progress payroll calculation.

## Computation

Money uses `Decimal`; each pay line rounds to two decimal places with half-up
rounding.

- Semi-monthly monthly base pay: `monthly_base_rate / 2`.
- Daily rate: `monthly_base_rate * 12 / rate_divisor` (default divisor `313`).
- Hourly rate: `daily_rate / hours_per_day` (default `8`).
- Absence deduction: `daily_rate * absent_work_days`.
- Late or undertime deduction: `hourly_rate * adjusted_minutes / 60`.
- Approved overtime: `hourly_rate * overtime_multiplier * approved_minutes / 60`.
- Task pay: included fixed `pay_amount` values.
- Overrides: documented positive or negative-signed line types with a reason.

Potential overtime is not paid unless HR explicitly approves it through the
payroll adjustment flow. Employees who are not monthly do not receive base-pay
or DTR calculations; their pay comes from included tasks and overrides.

## Review and approval

Supervisors have read access to payroll so they can verify task inclusion.
They also manage employee pay profiles and task rates. DTR review, overrides,
and final payslip approval remain with HR or system administrators.

1. HR reviews and corrects DTR. `set_punch` adjustments replace the effective
   in/out times for calculation while raw punches remain unchanged.
2. Open-punch anomalies must be acknowledged with a reason before DTR approval.
3. Task inclusion is a two-step verification. Supervisors review which
   tasks enter the payroll run, limited to tasks in projects they supervise
   (project manager or active manager member). HR may review any task and
   may add documented earning or deduction overrides. Every attached task
   must be explicitly included or excluded before payslip approval.
4. Monthly runs require approved DTR before payslip approval.
5. Payslip approval stores an immutable snapshot of rates, settings, DTR
   summary, adjustments, included task IDs, amounts, and pay lines.
6. Payslip approval closes every task attached to that run, including excluded
   tasks. Excluded tasks can later be carried over, which returns the released
   task to `approved` so it can be considered in a later period.
7. The period can be approved only after every employee payslip is approved.
8. Marking the period paid records actor and timestamp only; OC HQ does not
   initiate a bank transfer.

## Data integrity

- Payroll period, run, payslip, and task state changes are transactional.
- Payslips and payslip lines cannot be updated or deleted after approval.
- Payroll-locked tasks reject ordinary edits and reassignment.
- Financially significant changes write audit or ledger records where required.

## Deferred

Leave and holiday rules, statutory contributions and tax, loans/cash advances,
13th-month pay, and real payment-provider integration are not implemented.
Employee correction requests exist in the backend, but the visible HR review
screen for them is not connected yet.
