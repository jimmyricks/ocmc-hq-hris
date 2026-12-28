---
date_created: 2026-11-25
date_modified: 2026-12-28
title: Task Types, Rates & Employee Compensation
description: Task type configuration and how approved work turns into employee pay
---

# Task types and pay rates

Every task uses a shared task type, such as a poster, recording, or written
deliverable. The type tells the person what to submit and connects the work to
that employee's pay rate.

## What HR sets up

Task types are one shared catalog for every workspace. HR administrators manage
them under **HRIS → Task Types**. For each type they can set its name,
description, rate unit, submission format, and whether approval is required.

- A **link** can point to a finished file in a service such as Google Drive.
- **Text** is pasted into the submission form.
- **No submission** is for work with no file to deliver, such as shoots and set
  assistance. The assignee submits a status update and notes only.
- Only HR and system administrators can add, change, or delete task types.
  Supervisors ask an administrator to add a task type when one is missing.

Employee-specific pay is configured on **HRIS → Employees**. An employee can be
monthly, task-based, or both. For task-based pay, HR adds each task type the
employee may take and enters a positive rate. A task type can carry a
`default_rate`. When HR adds it to an employee, the rate is pre-filled with the
default, and a blank rate saves the default. Changing a default does not change
existing employee rates. The same task type catalog applies
across workspaces.

## How work becomes payable

1. HR assigns the employee a rate for the task type before that work is given
   or approved.
2. The assignee submits the finished work using the format required by the
   task type.
3. When a project lead approves the submission, the system saves the employee's
   rate, quantity `1.00`, and calculated amount on that submission.
4. Approval is blocked when the assignee has no positive rate for the task
   type. Set the rate on the Employees page, then approve again.
5. Approved tasks with a fixed pay amount become payroll candidates when the
   covering payroll period locks.
6. HR reviews each locked task in the employee pay run, includes the tasks that
   should be paid, approves the payslip, and later records payment for the
   period.

Changing a rate later does not change amounts already saved for approved work.
The approved pay snapshot is also what appears in payroll and the employee's
payslip.

**What to expect:** the automatic calculation pays one agreed amount per
approved submission. `per_hour` task types are visible in the catalog, but
hourly approval is currently rejected because there is no captured-hours input.
Automatic payroll therefore supports fixed deliverable-style rates only.

**Status today:** the shared catalog, employee task-rate assignment, rate
required for approval, approval-time snapshots, payroll inclusion, payslips,
and payment status are implemented. The app records payment; it does not
transfer funds.
