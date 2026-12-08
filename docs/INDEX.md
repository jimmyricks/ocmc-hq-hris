---
date_created: 2026-07-14
date_modified: 2026-12-07
title: Documentation Index
description: Table of contents for the OC HQ project and HRIS documentation
---

# Documentation Index

Use this index to find the right document for your question.

| If you are looking for...                                     | Read this                                                      |
| ------------------------------------------------------------- | -------------------------------------------------------------- |
| What documentation exists and where to start                  | This file                                                      |
| Project rules for AI agents (commands, testing, auth, git)    | [`../AGENTS.md`](../AGENTS.md)                                 |
| How AI agents should write documentation for this project     | [`DEVIN.md`](DEVIN.md)                                         |
| Authentication, sessions, roles, and route protection          | [`auth/README.md`](auth/README.md)                             |
| Backend migration from the metadata layer (plan and findings) | [`migration/phase0-findings.md`](migration/phase0-findings.md) |
| Phase 0 project_tasks query and latency baseline             | [`migration/project-tasks-baseline.md`](migration/project-tasks-baseline.md) |
| Backend migration status and open queue                      | [`migration/tracker.md`](migration/tracker.md) |
| Core modules, concepts, and high-level architecture           | [`architecture/ARCHITECTURE.md`](architecture/ARCHITECTURE.md) |
| Database entities, relationships, and constraints             | [`erd/ERD.md`](erd/ERD.md)                                     |
| Payroll, task rates, verification workflows, and HR processes | [`hris/HRIS.md`](hris/HRIS.md)                                 |
| HR-only payroll, attendance, and workforce dashboard | [`features/hr-dashboard/GUIDE.md`](features/hr-dashboard/GUIDE.md) |
| Design language, UI tokens, and component rules               | [`design/DESIGN.md`](design/DESIGN.md)                         |
| Quick employee-to-payroll user journey                        | [`../epics/user-journey.md`](../epics/user-journey.md)         |
| Client-facing guide to current product features              | [`features/PLATFORM_GUIDE.md`](features/PLATFORM_GUIDE.md)   |
| Client-facing journey from sign-in through pay                | [`features/USER_JOURNEY.md`](features/USER_JOURNEY.md)         |
| Product roles and current feature access                     | [`features/ROLES.md`](features/ROLES.md)                     |
| Per-feature client guides (projects/tasks/planner, HRIS, inventory…) | [`features/`](features/)                                     |
| Utils feature design (link shortener, QR generator)           | [`features/UTILS.md`](features/UTILS.md)                       |
| Workspace assistant setup and tool boundaries                 | [`features/ASSISTANT.md`](features/ASSISTANT.md)               |
| How to write epics, stories, and sprints                      | [`../epics/DEVIN.md`](../epics/DEVIN.md)                       |
| Dated Monday-Friday sprint schedules                          | [`sprints/`](sprints/)                                          |
| Current epics and feature backlog                             | [`../epics/README.md`](../epics/README.md)                     |
| User-testing readiness sprint and task tracker                 | [`../epics/11-27-26-user-testing-readiness/tracker.MD`](../epics/11-27-26-user-testing-readiness/tracker.MD) |

## Directory Map

```
docs/
├── INDEX.md              <- you are here
├── DEVIN.md              <- AI documentation style guide
├── architecture/
│   └── ARCHITECTURE.md   <- system design and modules
├── auth/
│   └── README.md         <- authentication, sessions, roles, route protection
├── migration/
│   ├── phase0-findings.md        <- migration decisions and audit findings
│   ├── tracker.md                <- migration status and open queue
│   ├── project-tasks-baseline.md
│   └── project-tasks-json-inventory.md
├── design/
│   └── DESIGN.md         <- design language and UI rules
├── erd/
│   └── ERD.md            <- data model and entity relationships
├── sprints/              <- dated Monday-Friday sprint schedules
├── features/
│   ├── PLATFORM_GUIDE.md       <- client-facing product overview & index (mirrors sidebar)
│   ├── USER_JOURNEY.md          <- end-to-end journey, expectations, and status
│   ├── ROLES.md                <- product roles and current feature access
│   ├── UTILS.md                <- link shortener and QR generator design
│   ├── overview/               <- dashboard guide
│   ├── hr-dashboard/           <- HR-only payroll, attendance & workforce summary
│   ├── planner/                <- shared calendar guide
│   ├── attendance/             <- personal DTR / time-clock section in Profile
│   ├── my-invoices/            <- employee invoice section in Profile
│   ├── workflows/              <- visual workflow builder guide
│   ├── projects/               <- projects, tasks, review workflow + project/task type references
│   ├── inventory-management/   <- items, stock & purchase requests guide
│   ├── payroll-management/     <- pay periods, entries & task rates guide
│   ├── attendance-review/      <- HR attendance review queue guide
│   ├── user-directory/         <- HR employee directory guide
│   ├── creator-tools/          <- link shortener & QR guide
│   ├── administration/         <- workspaces, audit & ledger, admin, permissions guide
│   ├── profile/                <- account details, attendance & invoices
│   ├── assistant/              <- assistant chat notes
│   └── ASSISTANT.md            <- assistant backend setup design
└── hris/
    └── HRIS.md           <- HRIS and payroll design

epics/
├── DEVIN.md              <- epic and story writing guide
├── README.md             <- feature epics and backlog
├── 07-14-26-foundation-modules/       <- core data models
├── 07-14-26-project-task-management/  <- projects and task lifecycle
├── 07-14-26-work-submission/            <- work submissions with external link
├── 07-14-26-hr-verification-approval/ <- submission review and approval
├── 07-14-26-payroll-automation/       <- payroll generation and payment
├── 07-14-26-audit-ledger/             <- audit and ledger reporting
├── 07-23-26-utils-link-shortener-qr/  <- link shortener and QR generator
└── 11-27-26-user-testing-readiness/    <- sprint README and tracker
```
