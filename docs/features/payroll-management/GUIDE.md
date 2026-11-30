---
date_created: 2026-11-25
date_modified: 2026-12-02
title: Payroll Management
description: Client-facing guide to payroll periods, entries, and pay rates in OCMC HQ
---

# Payroll management

HR administrators and system administrators use Payroll to turn completed,
approved task work into employee invoices and payment records.

HR administrators can start at **HRIS → Dashboard** for summary totals and
recent periods. Use **Payroll** for creating periods, reviewing entries, and
recording payment.

## Set up rates

Before work is assigned, HR should check **Tasks & Rates** and make sure each
task type has the right standard amount and submission format. Use
**Employee Rates** when one employee has an agreed different amount.

See [Task types and pay rates](../projects/TASK_TYPES.md) for how those
amounts are used. After draft payroll is generated, HR can also adjust individual
line rates in that entry. Each adjustment requires a reason and writes a ledger
delta so the employee balance stays reconciled.

## Generate and review payroll

The scheduler creates an Open period one day before the first and second
creation dates: the next month's 1st–14th period is created before the 1st;
the current 15th–month-end period is created on the 29th. In February, the
second period is created one day before month-end. HR can still create a period
manually from **Payroll** when needed.

1. Open the period and choose **Preview Eligible Work**. The preview shows
   employee totals and blocks generation when required history or pay snapshots
   need review.
2. Choose **Generate Draft Entries** after the preview is clear. The system groups work by
   employee and includes approved submissions whose task reached **Done**
   during the period.
3. Open each employee row to review its work and total. Use **Adjust Pay** to
   change line rates for packages or deals; enter a reason and choose
   **Save Rate Adjustments**. This updates the entry total and records the
   ledger difference.
4. Choose **Approve Employee Pay** for each reviewed entry. This records
   employee-level approval but does not issue an invoice yet.
5. When every employee entry is approved, choose the top-level **Approve Pay**.
   Confirming closes the period and issues the invoices as a batch.

If an entry is missing a saved rate or completion history, payroll may not be
able to generate it. HR should resolve that information rather than estimate
the amount. Once a rate is adjusted, the generated payroll snapshot cannot be
regenerated.

## Record payment

After payment has been made outside OCMC HQ, open an approved employee entry
and choose **Record Payment**. This records the payment and marks the entry
Paid; it does not initiate a transfer. The period becomes Paid after every
employee entry is paid. Employees can see their invoices and status in
**Profile → My Invoices**.

A period is Closed after batch approval and remains Closed while payments are
being recorded. The payroll page shows open periods, entries needing review,
and approved payments that still need a payment record.
Recording payment saves the timestamp and ledger event, but does not capture an
external bank reference.

**What to expect:** generating payroll prepares amounts; it does not send
money to an employee or bank.

**Status today:** period creation, payroll generation, audited line-rate
adjustments, employee approval, batch period approval, invoice issuance, and
external payment recording are implemented. Automatic payroll is based on one
rate per approved task deliverable. Hourly calculations and actual money
transfers are not provided.
