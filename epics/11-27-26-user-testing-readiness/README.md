---
date_created: 2026-11-27
date_modified: 2026-11-27
title: User-Testing Readiness
description: Sprint to harden the frontend, backend, data integrity, and local test environment before user testing
---

# User-Testing Readiness

## Goal

Make OCMC HQ safe and repeatable for local user testing, with PostgreSQL-backed
jobs, backend-enforced authorization, reliable payroll and operational data,
critical browser-flow coverage, and clear local setup instructions.

## Scope

This sprint covers all 16 items in [`tracker.MD`](tracker.MD), ordered from
least to most important. The order intentionally puts frontend foundations and
local infrastructure before operational and security-critical invariants.
Intermediate batches may be unstable; do not begin user testing until the final
gate passes.

The test environment is local Docker Compose with PostgreSQL. Payroll scheduling
uses a standalone Procrastinate worker. The worker may create draft payroll
only; it must never record or send a payment.

## Sprint Plan

- Batch A: F01-F04, frontend table/forms/API/query foundations.
- Batch B: F05-F08, monitoring, proxy, PostgreSQL/backups, and Playwright flows.
- Batch C: F09-F12, inventory, audit, attendance, and workflow integrity.
- Batch D: F13-F16, RBAC, cookie sessions, payroll invariants, and durable jobs.
- Run tests only after each four-item batch. Run one frontend build at the final
  gate, not after individual features.

## Dependencies

- Generated API types precede migration of critical reads to TanStack Query.
- Local PostgreSQL precedes Procrastinate and database-backed scheduling tests.
- Payroll uniqueness/finalization precedes automatic payroll generation.
- Existing worktree changes and existing SQLite data must be preserved.

## Definition of Done

- All tracker items are done or explicitly deferred with user approval.
- Four checkpoint results and the final gate are recorded in `tracker.MD`.
- Fresh local setup, PostgreSQL migrations, backup/restore instructions, and
  browser E2E flows work without touching existing databases.
- No access token is stored in browser local storage, backend permissions are
  enforced on the server, payroll retries cannot create duplicate payments,
  audit and inventory histories are protected, and DTR/task review flows pass.
- Frontend check/build, backend pytest, Playwright, and manual role walkthrough
  pass on disposable local test data.

## References

- [Sprint tracker](tracker.MD)
- [Epics and backlog](../README.md)
- [Architecture](../../docs/architecture/ARCHITECTURE.md)
- [Database ERD](../../docs/erd/ERD.md)
- [Roles and access](../../docs/features/ROLES.md)
