---
date_created: 2026-11-25
date_modified: 2026-12-10
title: Attendance Review
description: Client-facing guide to HR DTR review inside payroll periods in OCMC HQ
---

# Attendance review

HR and system administrators review attendance inside the payroll period
workflow. The old `/hr/attendance` address redirects to **Payroll**.

## Review period DTRs

1. Open **Payroll** and select a period.
2. Lock the period so it enters review.
3. Select a monthly employee pay run, then open the **DTR** tab.
4. Review each working day's time-in, time-out, worked time, late minutes,
   undertime, potential overtime, absence, and open-punch flags.
5. Correct missing or mistaken times where needed. If times were changed or
   open punches were acknowledged, enter the required review reason.
6. Choose **Approve DTR**. Monthly employees need approved DTR before their
   payslip can be approved.

Potential overtime is shown in the DTR table but is unpaid unless HR adds an
**Approve overtime** payroll adjustment. There is no separate overtime time
clock.

## Correction requests

Employees can submit attendance correction requests from **DTR / Logs**, and
the backend has individual approve/reject endpoints for them. The current
payroll DTR workspace does not expose those pending correction requests in the
visible UI, so they cannot yet be reviewed end to end from a normal HR screen.
Treat this as a known product gap rather than a completed employee-facing flow.

**Status today:** payroll-period DTR review, time corrections, open-punch
acknowledgement, reasons, and DTR approval are implemented for monthly employee
pay runs. Employee correction submission is implemented; the HR correction
review UI is not currently connected.
