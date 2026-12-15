---
date_created: 2026-11-25
date_modified: 2026-12-15
title: Payroll Management
description: Client-facing guide to payroll periods, employee pay runs, task pay, and payment recording in OCMC HQ
---

# Payroll management

HR administrators use Payroll to review attendance, approve employee
payslips, and record payment for each semi-monthly period. Supervisors
review which locked tasks enter pay for the projects they supervise, and
manage employee pay types and task rates from Employees.

The technical calculation and locking rules are in
[Payroll Workflow](../../payroll.md).

## Payroll periods

Periods cover the 1st–14th and the 15th through the end of the month. The
scheduler creates due periods and locks open periods at the end of their final
day in the company timezone. HR can also open a period manually and choose
**Lock period** when it is ready.

Locking creates one employee pay run for each eligible employee. Approved,
fixed-amount tasks from that period are attached to the correct employee's run
for review; they are not automatically paid yet.

## Review an employee pay run

Open a period, then select an employee.

1. **DTR** — monthly employees have attendance review. Correct missing or
   mistaken times, enter a reason when required, acknowledge open-punch
   anomalies, and choose **Approve DTR**.
2. **Tasks** — review locked approved tasks. Tick the tasks that should be
   paid, then choose **Approve tasks**. Tasks left unticked stay excluded.
   Supervisors can only review tasks in projects they supervise; HR can
   review every task. Task decisions are a separate verification step from
   DTR, which stays with HR.
3. **Final Pay** — review base pay, attendance deductions or additions, task
   pay, overrides, and net pay. Use **Add override** or **Edit override** for a
   documented manual adjustment.
4. Choose **Approve payslip** when the run is correct. Monthly employees must
   have approved DTR first, and task decisions must be complete.

Approving a payslip stores an immutable snapshot. Later employee rate or
profile changes do not recalculate it. Tasks attached to the run become
**Closed**; excluded tasks can be carried over with a reason so they can be
considered in a later period.

## Approve and pay the period

After every employee payslip is approved, choose **Approve period** on the
period page. After payment is made outside OCMC HQ, choose **Mark paid**. This
records who marked it and when; it does not send money or connect to a bank.

Employees can check their approved payslips and payment state from
**Profile → My Payslips**.

**What to expect:** payroll is a review and record-keeping workflow. It does
not yet calculate statutory contributions, tax, leave, holidays, loans, or
13th-month pay.
