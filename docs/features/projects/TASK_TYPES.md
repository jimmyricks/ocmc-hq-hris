---
date_created: 2026-11-25
date_modified: 2026-12-05
title: Task Types, Rates & Employee Compensation
description: Task type configuration and how approved work turns into employee pay
---

# Task types and pay rates

Every task uses a task type, such as a poster, recording, or written
deliverable. The type tells the person what to submit. Pay comes from the
employee's rate for that type.

## What HR sets up

Task types are one shared catalog for every workspace. HR administrators manage
them under **Payroll → Task Types**. For each type they can set its name,
description, rate unit, and whether the employee should submit a link or paste
text. A task type has no default rate.

- A **link** can point to a finished file in a service such as Google Drive.
- **Text** is pasted into the submission form.
- Pay is set per employee and per task type on **Employees**. Each
  employee has one rate for each task type, regardless of workspace.
- Only HR and system administrators can add or change task types and rates.
  Supervisors ask an administrator to add a task type when one is missing.

## How work becomes payable

1. HR sets the employee's rate for the task type before that work is approved.
2. The employee submits the finished work using the format shown on the task.
3. When a project lead approves the submission, the system saves the employee's
   rate for that task type with the piece of work.
4. Approval is blocked when the assignee has no rate for the task type. Set the
   rate on the Employees page, then approve again.
5. The task must be **Approved** before it is included when HR generates payroll.
6. HR checks the task-by-task total, approves the employee's payroll entry, and
   records payment. Approval issues an invoice; recording payment changes its
   status to Paid.

Every employee starts with no task types. On the Employees page, HR ticks
**Assigned** for each task type the employee may take and sets its rate. Only
assigned employees can be given that task, and the task screen only offers
employees and task types that match. An assigned task type needs a rate. Approved tasks from every employee appear in payroll, and HR
chooses which ones to pay.

Changing a rate later does not change the amount already saved for approved
work.

**What to expect:** the current automatic calculation pays one agreed amount
per approved task deliverable. Hourly rates are not supported by the automatic
payroll calculation, even if an hourly option is shown in setup.

**Status today:** the shared catalog, per-employee rates, rate required for
approval, approval-time rate saving, payroll totals, invoices, and payment status
are implemented. The task pickers in the task manager still list retired
per-workspace duplicates until the remaining frontend revision is finished
(see the December 2 sprint plan). The app records payment; it does not transfer
funds.
