---
date_created: 2026-11-25
date_modified: 2026-11-30
title: Attendance Review
description: Client-facing guide to the HR attendance review queue in OCMC HQ
---

# Attendance review

HR and system administrators use **Attendance Review** to review regular DTRs
for a Payroll period, grouped by employee. Open the page from a selected
Payroll period or choose an existing period directly on `/hr/attendance`.

## Review an employee-period

Choose an employee to open a table containing every DTR for that employee
within the selected period. Pending regular DTRs can have their time-in and
time-out adjusted. The server validates all changed rows and recalculates
credited hours using the existing regular DTR rules.

Pending correction requests appear on their associated DTR row with the
employee's proposed times and reason. The row inputs start with those proposed
times and may be adjusted before submission. The single **Approve** action
approves all pending regular DTRs and accepts all pending correction requests
for that employee and period in one transaction. If any row fails validation,
the entire review remains unchanged.

Approved and rejected DTRs without a pending correction remain read-only.
There is no note field or per-correction reject choice in this batch flow;
pressing **Approve** accepts every pending correction request shown. The
separate individual correction queue remains available for standalone
approve/reject decisions. Overtime review remains unsupported. Each updated DTR
and correction request is recorded in the audit log.
