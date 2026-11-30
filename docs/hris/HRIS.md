---
date_created: 2026-07-14
date_modified: 2026-11-29
title: HRIS and Payroll Design
description: HR workflows, payroll calculation, and verification for the OC HQ system
---

# HRIS and Payroll Design

## Overview

The HRIS module handles user data, task assignment, submission review, verification, and payroll. It is modeled after project management tools (Jira, Monday.com, ClickUp, Trello) and payroll/HRIS platforms (BambooHR, Gusto).

Workers are modeled directly in the `User` entity and linked to `Department`.

## Actors

- **Admin** - platform setup, user management, and escalation.
- **Project Manager** - creates projects, defines task types, assigns tasks, and verifies task submissions.
- **HR** - reviews attendance and payroll, manages employee information, and records payments made outside OCMC HQ.
- **User / Worker** - views assigned tasks, provides an external deliverable link, and submits/revises work.

## Task Lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> in_progress: assigned
    in_progress --> submitted: user submits
    submitted --> needs_revision: PM requests revision
    needs_revision --> submitted: user resubmits (version+1)
    submitted --> approved: PM approves
    approved --> done: eligible for payroll
    submitted --> cancelled
    pending --> cancelled
```

## Task Submission Revision Chain

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> submitted: submit
    submitted --> under_review: PM opens for review
    under_review --> needs_revision: PM requests revision (TaskApproval logged)
    under_review --> approved: PM approves (TaskApproval logged)
    under_review --> rejected: PM rejects (TaskApproval logged)
    needs_revision --> [*]: spawns new TaskSubmission, version + 1, previous_submission_id set
```

## Payroll Calculation

1. A `PayrollPeriod` covers the 1st-14th or 15th through the end of one month.
2. Payroll includes approved `TaskSubmission` records whose task's recorded transition to `Done` falls within the period.
3. For each included submission, it uses the rate, quantity, and amount saved when the work was approved; current rates are not re-resolved.
4. The engine creates a `PayrollLineItem` pointing to the approved `TaskSubmission`.
5. `PayrollEntry.total_amount` is the sum of line items for the employee.
6. `Ledger` records a credit when work is approved and a debit when an HR user records payment.

### Formula

```text
PayrollLineItem.amount = approved TaskSubmission.approved_amount
PayrollEntry.total_amount = SUM(PayrollLineItem.amount)
```

## Verification Workflow

1. User submits a `TaskSubmission` with the deliverable required by the task type's `submission_mode`: `external_link` for link tasks or `content` for text tasks.
2. The Project Manager reviews the submission and adds a `TaskApproval` decision.
3. If rejected or sent for revision, the user is notified and can create a new revision.
4. If approved, the submission stores an immutable pay snapshot; the task then reaches `Done`.
5. Payroll generation selects approved submissions by the recorded transition into `Done` and validates the saved snapshot before creating entries.
6. After payment is made outside OCMC HQ, HR records it in the entry workflow. This records the payment in OCMC HQ; it does not initiate a transfer.

## Data Integrity

- `AuditLog` captures every create/update/delete of user, project, task, submission, approval, and payroll data.
- `Ledger` captures every financial event (credit when approved, debit when paid).
- `Comment` and `Notification` are generic/polymorphic and reference `Task`, `TaskSubmission`, `PayrollEntry`, etc.
- Generated payroll entries are immutable once approved; adjustments create new `Ledger` entries.

## Bi-Monthly Schedule

- **Period 1:** 1st to 14th.
- **Period 2:** 15th to the end of the month.
- HR creates and generates each period manually; generation is not scheduled automatically.
- The recorded `approved`-to-`Done` transition timestamp determines period eligibility.

## Key Interfaces

- Project board (Trello-like columns for task statuses).
- Task detail with the current deliverable (external link or pasted text), submission history, and approval log.
- HRIS Dashboard for HR-only payroll, attendance, and workforce summaries.
- Payroll pages for detailed period and entry management.
- User task list.

## HRIS Dashboard

The HR role can open **HRIS → Dashboard** (`/hr/dashboard`) for an
organization-wide operational summary. It reports payroll period and entry
counts, the combined value of payroll entries, approved submissions, recent
pay periods, attendance records and correction requests waiting for review,
and the number of records in the HR directory.

The dashboard is read-only. It shows open periods, entries needing review,
approved payments still to record, attendance review queues, and the employee
directory count. Its links open the existing Payroll, Attendance Review, and
User Directory pages for detailed work. Payroll value is summed across all
entry statuses, and invoice value includes all invoice statuses; neither
amount is a current-period or paid-only total. Accounts without the **HR**
role are redirected away from this dashboard.

## References

- Project management: Jira, Monday.com, ClickUp, Trello.
- Payroll/HRIS: BambooHR, Gusto.
