---
date_created: 2026-07-14
date_modified: 2026-12-10
title: System Architecture
description: High-level architecture of the OC HQ operations platform
---

# System Architecture

## Overview

OC HQ is an internal operations platform for projects and task management,
payroll, attendance, inventory, planning, audit, and workspace administration.
It uses a SvelteKit frontend, a FastAPI backend, and PostgreSQL.

The backend is explicit end to end: SQLAlchemy models, hand-written Pydantic v2
schemas, one router per module, and services for business rules, permissions,
and row scope. The former metadata-driven generic entity layer has been removed.

## Runtime shape

```mermaid
graph TD
    A[SvelteKit frontend] --> B[FastAPI backend]
    B --> C[(PostgreSQL)]
    B --> D[Scheduler / background jobs]
    D --> C
    B --> E[Email notification adapter]
    B --> F[Audit, ledger, comments, notifications]
```

There is no separate message queue in the current local architecture. Scheduled
work runs inside the backend process. Object storage is not a core dependency;
feature-specific integrations are isolated behind services.

## Backend modules

- **Core framework** — users, roles, sessions, permissions, workflow
  definitions, audit primitives, settings, and shared infrastructure.
- **Workspaces** — companies, memberships, teams, resources, planner events,
  recurring schedules, and bookings.
- **Project tasks** — projects, members, task types, categories, tasks,
  assignments, submissions, approvals, links, and task workflow.
- **Identity HR** — departments, attendance records, corrections, and employee
  directory support.
- **Payroll** — payroll periods, employee pay runs, time punches, DTR
  adjustments, payroll lines, payslip snapshots, and payment state.
- **Inventory** — item catalog, stock, purchase requests, and related approval
  workflow.
- **Collaboration audit** — comments, notifications, audit logs, and ledger.
- **Utils** — short links and QR generation.
- **Assistant** — assistant conversations and tool integration. This area is
  currently experimental and must use explicit service calls when maintained.

## Frontend shape

The frontend is a SvelteKit application. Feature routes call typed API client
modules under `src/lib/api`. Component-level state stays close to the route;
shared session and workspace state lives in dedicated frontend state modules.
Access tokens are kept in memory only.

## Security and data integrity

- Authentication uses short-lived bearer access tokens plus rotating httponly
  refresh cookies. See [`../auth/README.md`](../auth/README.md).
- Every route is private unless explicitly registered as public.
- RBAC and row scope are enforced in backend services/dependencies, not only in
  the UI.
- Workspace-owned records are scoped to the active workspace unless the user
  has a global administrative context.
- Payroll and approval mutations are transactional. Approved payslip snapshots
  and payroll-locked records are immutable.
- Money uses `Decimal`; application code never uses floating-point arithmetic
  for payroll amounts.

## Cross-cutting rules

- Business logic belongs in `backend/app/modules/<module>/` services.
- Route handlers stay thin and return typed response schemas.
- Shared SQL read-model composition belongs in module query helpers, not in a
  revived generic entity API.
- New schema changes require a new Alembic revision with a working downgrade.
- Significant state and money movements write audit or ledger records.
