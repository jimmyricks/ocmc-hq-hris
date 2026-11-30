---
date_created: 2026-11-29
date_modified: 2026-11-30
title: Tuesday - Shared Catalog and Workspace Rates
description: December 1 end-to-end task-type catalog and workspace rate editing
---

# Tuesday, December 1, 2026 - Shared Catalog and Workspace Rates

**Feature goal:** A supervisor can find one shared task type and set its
workspace rate from the UI; another workspace can use the same type with a
different rate. This is a working catalog/rate editor, not just a schema or
endpoint. Employee opt-in and assignment are Wednesday's separate journey.

## Assignments

- **Product/UX (provisional):** Before data cutover, decide the mapping for
  conflicting duplicate workspace types and how existing assignments retain
  their historical type/rate. Do not silently merge rows with differing
  submission modes or prices.
- **Backend/API (provisional):** Introduce one global catalog identity and
  separate workspace default rates with supervisor-of-that-workspace write
  permission; adapt task-type/rate reads and rate resolution. Retain existing
  task references and approval-time snapshots during a staged, reversible
  migration. Include denial and historical-pay regression checks.
- **Frontend/UI (provisional):** In the *same day*, change
  `/payroll/tasks-rates` to show canonical types once and workspace-specific
  rates without duplicate type rows. Provide supervisor rate editing for their
  workspace and make `/payroll/employee-rates` display effective default vs.
  override clearly; reflect API errors in the UI.
- **Integration/review (all lanes):** Trace the reported
  `GET /api/payroll/periods/tasks-rates` 404 in the running app before
  claiming the catalog works: checked-in code requests `/api/payroll/task-types`.
  Confirm the actual browser request, server response, and authenticated
  route after starting matched client/server versions. Validate on disposable
  test data; do not run an unreviewed migration on the existing database.

**End-of-day checkpoint:** On a test copy, two supervisors open the catalog,
see one shared type and different rates for their respective workspaces, and
can edit only their own rate; an unauthorized edit fails. A pre-existing
approved task/payroll entry retains its amount. Record the UI action, API
status, migration validation/rollback evidence, and any unresolved duplicate
mapping. If the browser still 404s or safe reconciliation is blocked, mark
this slice blocked; do not call backend-only work complete.

## Check-in

Owner names, completed work, blockers, decisions, and carryover: _to record_.

[Monday](01-mon-contracts-and-hr-ui.md) | [Week overview](INDEX.md) |
[Wednesday](03-wed-eligible-task-assignment.md)
