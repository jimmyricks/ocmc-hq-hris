---
date_created: 2026-07-14
date_modified: 2026-12-15
title: Documentation Index
description: Table of contents for the OC HQ product, architecture, operations, and testing documentation
---

# Documentation Index

Use this index to find the right document for your question.

| If you are looking for... | Read this |
| --- | --- |
| Project rules for AI agents: commands, testing, auth, backend, frontend, git | [`../AGENTS.md`](../AGENTS.md) |
| Documentation and architecture standards for AI agents | [`DEVIN.md`](DEVIN.md) |
| High-level system architecture and module boundaries | [`architecture/ARCHITECTURE.md`](architecture/ARCHITECTURE.md) |
| Authentication, sessions, roles, tokens, and route protection | [`auth/README.md`](auth/README.md) |
| Module entity relationships and lifecycle rules | [`erd/ERD.md`](erd/ERD.md) |
| Payroll states, eligibility, calculation, locking, and payslip snapshots | [`payroll.md`](payroll.md) |
| HRIS, attendance, employee data, and payroll design | [`hris/HRIS.md`](hris/HRIS.md) |
| Design language, UI tokens, and component rules | [`design/DESIGN.md`](design/DESIGN.md) |
| Client-facing product overview and feature-guide map | [`features/PLATFORM_GUIDE.md`](features/PLATFORM_GUIDE.md) |
| Plain-language end-to-end user journey and feature status | [`features/USER_JOURNEY.md`](features/USER_JOURNEY.md) |
| Product roles and feature access | [`features/ROLES.md`](features/ROLES.md) |
| Local isolated user-testing environment | [`local-user-testing.md`](local-user-testing.md) |
| Production Docker deployment and GitHub Actions | [`operations/deployment.md`](operations/deployment.md) |
| Browser-tested per-module action tracker | [`user-journeys/README.md`](user-journeys/README.md) |
| DaisyUI-to-shadcn-svelte migration tracker | [`SHADCN_MIGRATION.md`](SHADCN_MIGRATION.md) |
| Dated Monday–Friday sprint schedules | [`sprints/`](sprints/) |
| Product epics and backlog | [`../epics/README.md`](../epics/README.md) |
| How to write epics, stories, and sprints | [`../epics/DEVIN.md`](../epics/DEVIN.md) |

## Feature guides

| Area | Guide |
| --- | --- |
| Overview dashboard | [`features/overview/GUIDE.md`](features/overview/GUIDE.md) |
| Planner | [`features/planner/GUIDE.md`](features/planner/GUIDE.md) |
| Projects and tasks | [`features/projects/GUIDE.md`](features/projects/GUIDE.md) |
| Project type reference | [`features/projects/PROJECT_TYPES.md`](features/projects/PROJECT_TYPES.md) |
| Task type and pay-rate reference | [`features/projects/TASK_TYPES.md`](features/projects/TASK_TYPES.md) |
| Notifications and realtime inbox | [`features/notifications/GUIDE.md`](features/notifications/GUIDE.md) |
| Tools: short links and QR codes | [`features/creator-tools/GUIDE.md`](features/creator-tools/GUIDE.md) |
| Inventory management | [`features/inventory-management/GUIDE.md`](features/inventory-management/GUIDE.md) |
| HR dashboard | [`features/hr-dashboard/GUIDE.md`](features/hr-dashboard/GUIDE.md) |
| Payroll management | [`features/payroll-management/GUIDE.md`](features/payroll-management/GUIDE.md) |
| Attendance review | [`features/attendance-review/GUIDE.md`](features/attendance-review/GUIDE.md) |
| Personal attendance | [`features/attendance/GUIDE.md`](features/attendance/GUIDE.md) |
| User directory | [`features/user-directory/GUIDE.md`](features/user-directory/GUIDE.md) |
| Profile and payslips | [`features/profile/GUIDE.md`](features/profile/GUIDE.md) |
| Administration, workspaces, audit, and permissions | [`features/administration/GUIDE.md`](features/administration/GUIDE.md) |
| Workflow configuration | [`features/workflows/GUIDE.md`](features/workflows/GUIDE.md) |
| Assistant chat | [`features/assistant/GUIDE.md`](features/assistant/GUIDE.md) |

## Maintainer references

| Topic | Document |
| --- | --- |
| Assistant backend setup and safety boundaries | [`features/ASSISTANT.md`](features/ASSISTANT.md) |
| Link shortener and QR security/design model | [`features/UTILS.md`](features/UTILS.md) |
| Payroll technical workflow | [`payroll.md`](payroll.md) |

## Directory map

```text
docs/
├── INDEX.md
├── DEVIN.md
├── payroll.md
├── local-user-testing.md
├── operations/
├── architecture/
├── auth/
├── design/
├── erd/
├── features/
├── hris/
├── sprints/
└── user-journeys/
```

Historical migration plans and scratch payroll-planning documents were removed
after the explicit-module migration was completed. Current architecture and
payroll behavior are documented in the files above; earlier implementation
history remains available in git history when needed.
