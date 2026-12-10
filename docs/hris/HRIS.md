---
date_created: 2026-07-14
date_modified: 2026-12-10
title: HRIS and Payroll Design
description: HR workflows, employee data, attendance review, task compensation, and payroll design for OC HQ
---

# HRIS and Payroll Design

## Overview

OC HQ stores employee records directly on the core `User` model and links them
to departments, workspaces, attendance, task work, and payroll runs. There is
no separate employee table.

## Actors

- **Administrator** — platform setup, users, roles, workspaces, and escalation.
- **Supervisor / Project Manager** — creates projects, assigns tasks, reviews
  submissions, and coordinates schedules.
- **HR administrator** — manages employee information, attendance review,
  payroll review, payslip approval, and payment recording.
- **Employee** — completes assigned work, records personal attendance, and
  views personal payslips.

## Task compensation lifecycle

The canonical task lifecycle is:

`To Do -> In Progress -> For Review -> Approved -> Closed`

1. A supervisor assigns a task. Fixed-price work carries a `pay_amount` when it
   is approved for payroll.
2. The employee starts the task and submits the required link or text
   deliverable.
3. A reviewer approves the submission or sends it back for revision.
4. Approval records the approver and approval timestamp. Approved tasks inside
   a payroll period become candidates when that period locks.
5. HR chooses whether each locked task is included in the employee's pay run.
6. Payslip approval closes the tasks attached to that run. Excluded tasks may
   be carried over back to `approved` for a later period.

## Payroll

Payroll uses semi-monthly periods and one-way state transitions:

`OPEN -> LOCKED -> IN_REVIEW -> APPROVED -> PAID`

The authoritative payroll rules are in [`../payroll.md`](../payroll.md). In
short:

- Monthly employees require a positive base rate and DTR review.
- Non-monthly employees are paid through included tasks and documented
  overrides.
- Employee compensation settings are snapshotted onto each payroll run.
- DTR adjustments preserve raw punches while changing effective calculation
  inputs.
- Payslip approval stores an immutable snapshot and closes attached tasks.
- Marking paid records an external payment; OC HQ does not transfer money.

## Attendance and HR review

Employees record their own attendance. HR reviews attendance anomalies and
payroll-period DTRs. Open punches must be acknowledged before DTR approval.
Correction and adjustment paths record actor, timestamp, and reason where
required.

## Data integrity

- State and financial changes are transactional.
- Payroll-locked tasks and approved payslips reject ordinary modification.
- Audit and ledger records are written for significant state and money events.
- Comments and notifications reference explicit records such as tasks,
  submissions, payroll runs, and payslips.

## Key interfaces

- **HRIS → Dashboard** — HR-only payroll, attendance, and workforce summary.
- **Employees** — employee directory and compensation-related user details.
- **Payroll DTR review** — HR review of monthly attendance inside each payroll period.
- **Payroll** — periods, employee pay runs, DTR, tasks, final pay, payslips,
  and payment state.
- **Profile** — personal account details, attendance, and payslips.

## References

Product inspiration: Jira, Monday.com, ClickUp, Trello, BambooHR, and Gusto.
