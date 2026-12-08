---
date_created: 2026-07-14
date_modified: 2026-12-08
title: Entity-Relationship Diagram v3
description: Module entities for the OC HQ project management + HRIS system
---

# Entity-Relationship Diagram — v3

> Updated 2026-12-08 for the explicit-module schema: the legacy `PayrollEntry` /
> `PayrollLineItem` / `invoice` tables were dropped and replaced by the payroll
> run model below. The generic entity/metadata layer no longer exists; every
> module owns explicit SQLAlchemy models.

## Changes from v2

| Change                    | Detail                                                                                                                                                                 |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Metadata engine removed   | Your own metadata engine already covers this — dropped the entity/field/permission/workflow definition tables and their ERD entirely.                                  |
| Terminology               | "doctype" replaced with **entity** everywhere, including the generic link fields (`reference_doctype` → `reference_entity`).                                           |
| Header / detail structure | Introduced below — several entities are now explicit **detail (child) entities** of a **header entity**, which removes redundant relationship lines from the diagrams. |
| Diagrams split by module  | One ERD per module instead of one large diagram, plus the workflow (state) diagrams for the entities that actually move through a status lifecycle.                    |

---

## Header vs. Detail entities

Two kinds of entities show up below:

- **Header entity** — has its own identity, its own status/lifecycle, and is queried/listed on its own (e.g. `Task`, `TaskSubmission`, `PayrollRun`).
- **Detail entity** — belongs to exactly one header, has no lifecycle of its own, is always created/edited/deleted alongside its parent, and is rendered as a nested grid on the parent's page rather than its own list. Detail entities carry an `idx` field for display order.

This is different from the **generic/polymorphic** entities (`Comment`, `Ledger`, `AuditLog`, `Notification`), which reference _many different kinds_ of headers via `reference_entity` + `reference_id`. They render nested in the UI too, but structurally they aren't owned by one fixed parent, so they aren't "detail entities" in the strict sense.

| Header           | Detail (child)    | Why it's a detail, not its own entity                                                                           |
| ---------------- | ----------------- | --------------------------------------------------------------------------------------------------------------- |
| `Task`           | `TaskAssignment`  | An assignment is just the history log of who a task was given to and when — no independent workflow.            |
| `TaskSubmission` | `TaskApproval`    | An approval is a single review decision on one submission — nothing references it from outside that submission. |
| `PayrollRun`     | `PayslipLine`, `PayrollRunLine`, `PayrollRunTask` | Payslip and run lines are only meaningful inside their run; run tasks record per-task inclusion decisions. |

---

## Module: Identity & HR

### User (header)

| Field                   | Type      | Description        |
| ----------------------- | --------- | ------------------ |
| id                      | varchar   | PK (UUID)          |
| username                | varchar   | unique login       |
| email                   | varchar   | unique             |
| full_name               | varchar   |                    |
| hashed_password         | text      | hashed             |
| first_name / last_name  | varchar   |                    |
| contact_number          | varchar   |                    |
| department              | varchar   |                    |
| site                    | varchar   |                    |
| employee_id             | varchar   | Personnel ID label |
| is_active               | boolean   |                    |
| is_superuser            | boolean   |                    |
| created_at / updated_at | timestamp |                    |

### Department (header)

| Field                         | Type      | Description          |
| ----------------------------- | --------- | -------------------- |
| id                            | varchar   | PK                   |
| name                          | varchar   |                      |
| head_user_id                  | varchar   | FK to User, nullable |
| created_by / last_modified_by | varchar   | FK to User           |
| created_at / updated_at       | timestamp |                      |

```mermaid
erDiagram
    USER {
        varchar id PK
        varchar username "unique"
        varchar email "unique"
        varchar full_name
        varchar employee_id "Personnel ID"
        boolean is_active
    }
    DEPARTMENT {
        varchar id PK
        varchar name
        varchar head_user_id FK
    }

    USER ||--o{ DEPARTMENT : "heads"
```

---

## Module: Project & Tasks

### Project (header)

| Field                         | Type      | Description                       |
| ----------------------------- | --------- | --------------------------------- |
| id                            | varchar   | PK                                |
| name                          | varchar   |                                   |
| description                   | text      |                                   |
| manager_id                    | varchar   | FK to User (project_manager role) |
| status                        | enum      | active, archived                  |
| start_date / end_date         | date      |                                   |
| created_by / last_modified_by | varchar   | FK to User                        |
| created_at / updated_at       | timestamp |                                   |

### TaskType (header)

| Field                         | Type      | Description                                   |
| ----------------------------- | --------- | --------------------------------------------- |
| id                            | varchar   | PK                                            |
| name                          | varchar   | e.g. Data Entry, Verification                 |
| description                   | text      |                                               |
| unit_rate                     | decimal   | payment per unit                              |
| unit                          | enum      | per_task, per_hour, per_deliverable, per_unit |
| requires_approval             | boolean   |                                               |
| created_by / last_modified_by | varchar   | FK to User                                    |
| created_at / updated_at       | timestamp |                                               |

### Task (header)

| Field                         | Type      | Description                                                                  |
| ----------------------------- | --------- | ---------------------------------------------------------------------------- |
| id                            | varchar   | PK                                                                           |
| project_id                    | varchar   | FK to Project                                                                |
| task_type_id                  | varchar   | FK to TaskType                                                               |
| title                         | varchar   |                                                                              |
| description                   | text      |                                                                              |
| priority                      | enum      | low, medium, high, urgent                                                    |
| status                        | varchar   | workflow-managed: draft, pending, in_progress, submitted, needs_revision, approved, closed, cancelled, done, rejected |
| due_date                      | timestamp |                                                                              |
| workspace_id                  | varchar   | FK to Workspace (must belong to the task's project)                          |
| category_id                   | varchar   | FK to TaskCategory                                                           |
| pay_amount                    | decimal   | fixed task pay recorded at approval                                          |
| approved_by / approved_at     | varchar/timestamp | FK to User                                                              |
| payroll_period_id / payslip_id| varchar   | FK to PayrollPeriod / Payslip — set when the task enters payroll            |
| created_by / last_modified_by | varchar   | FK to User                                                                   |
| created_at / updated_at       | timestamp |                                                                              |

### TaskAssignment (detail of Task)

| Field                         | Type      | Description                                     |
| ----------------------------- | --------- | ----------------------------------------------- |
| id                            | varchar   | PK                                              |
| task_id                       | varchar   | FK to Task (parent)                             |
| idx                           | int       | display order in Task's assignment history grid |
| user_id                       | varchar   | FK to User                                      |
| assigned_by                   | varchar   | FK to User (project_manager)                    |
| assigned_at                   | timestamp |                                                 |
| unassigned_at                 | timestamp | nullable — set on reassignment                  |
| is_active                     | boolean   | only one active assignment per task             |
| status                        | enum      | active, completed, reassigned                   |
| created_by / last_modified_by | varchar   | FK to User                                      |
| created_at / updated_at       | timestamp |                                                 |

### TaskSubmission (header)

| Field                         | Type      | Description                                                        |
| ----------------------------- | --------- | ------------------------------------------------------------------ |
| id                            | varchar   | PK                                                                 |
| task_assignment_id            | varchar   | FK to TaskAssignment                                               |
| version                       | int       | increments each revision, starts at 1                              |
| previous_submission_id        | varchar   | FK to TaskSubmission (self), nullable — revision chain             |
| notes                         | text      | submitter's notes                                                  |
| status                        | enum      | draft, submitted, under_review, needs_revision, approved, rejected |
| submitted_by                  | varchar   | FK to User                                                         |
| submitted_at                  | timestamp |                                                                    |
| external_link                 | varchar   | URL to externally hosted deliverable (e.g. Google Drive)           |
| created_by / last_modified_by | varchar   | FK to User                                                         |
| created_at / updated_at       | timestamp |                                                                    |

### TaskApproval (detail of TaskSubmission)

| Field                         | Type      | Description                                         |
| ----------------------------- | --------- | --------------------------------------------------- |
| id                            | varchar   | PK                                                  |
| task_submission_id            | varchar   | FK to TaskSubmission (parent)                       |
| idx                           | int       | display order in the submission's review log        |
| approver_id                   | varchar   | FK to User (project_manager)                        |
| decision                      | enum      | approved, rejected, needs_revision                  |
| remarks                       | text      | required when decision = needs_revision or rejected |
| decided_at                    | timestamp |                                                     |
| created_by / last_modified_by | varchar   | FK to User                                          |
| created_at / updated_at       | timestamp |                                                     |

```mermaid
erDiagram
    PROJECT {
        varchar id PK
        varchar name
        varchar manager_id FK
        varchar status
    }
    TASK_TYPE {
        varchar id PK
        varchar name
        decimal unit_rate
        varchar unit
        boolean requires_approval
    }
    TASK {
        varchar id PK
        varchar project_id FK
        varchar task_type_id FK
        varchar title
        varchar priority
        varchar status
    }
    TASK_ASSIGNMENT {
        varchar id PK
        varchar task_id FK
        int idx
        varchar user_id FK
        boolean is_active
        varchar status
    }
    TASK_SUBMISSION {
        varchar id PK
        varchar task_assignment_id FK
        int version
        varchar previous_submission_id FK
        varchar status
        timestamp submitted_at
        varchar external_link
    }
    TASK_APPROVAL {
        varchar id PK
        varchar task_submission_id FK
        int idx
        varchar approver_id FK
        varchar decision
        timestamp decided_at
    }

    PROJECT ||--o{ TASK : "contains"
    TASK_TYPE ||--o{ TASK : "typed"
    TASK ||--|{ TASK_ASSIGNMENT : "detail: assignment history"
    TASK_ASSIGNMENT ||--o{ TASK_SUBMISSION : "submitted against"
    TASK_SUBMISSION ||--o| TASK_SUBMISSION : "revises"
    TASK_SUBMISSION ||--|{ TASK_APPROVAL : "detail: review log"
```

---

## Module: Payroll

Payroll covers semi-monthly periods, per-employee runs, DTR (daily time record)
punches, and immutable payslip snapshots. See `docs/payroll.md` for the full
policy. The legacy `PayrollEntry`, `PayrollLineItem`, and `invoice` tables were
dropped.

### PayrollPeriod (header)

| Field                 | Type      | Description                                                  |
| --------------------- | --------- | ------------------------------------------------------------ |
| id                    | varchar   | PK                                                           |
| label                 | varchar   | e.g. "July 2026 — 1st Half"                                  |
| period_type           | varchar   | bi_monthly                                                   |
| start_date / end_date | date      |                                                              |
| cutoff / pay_date     | date      |                                                              |
| status                | varchar   | OPEN, LOCKED, IN_REVIEW, APPROVED, PAID                      |
| is_auto_generated     | boolean   |                                                              |
| locked_at / locked_by | timestamp/varchar | Lock snapshot actor                                      |
| approved_at / approved_by | timestamp/varchar |                                              |
| paid_at / paid_by     | timestamp/varchar |                                                    |
| created_at / updated_at | timestamp |                                                        |

### PayrollRun (header)

One run per employee per period. Snapshots the rate inputs at lock time so later
profile edits cannot change an active review.

| Field                    | Type      | Description                                              |
| ------------------------ | --------- | -------------------------------------------------------- |
| id                       | varchar   | PK                                                       |
| payroll_period_id        | varchar   | FK to PayrollPeriod (unique with employee_id)            |
| employee_id              | varchar   | FK to User                                               |
| is_monthly / is_task_based | boolean | Employee pay shape                                       |
| base_rate_snapshot       | decimal   | monthly base rate copied at lock                         |
| rate_divisor_snapshot    | int       | default 313                                              |
| hours_per_day_snapshot   | decimal   | default 8                                                |
| status                   | varchar   | DRAFT, APPROVED                                          |
| dtr_status               | varchar   | N/A, PENDING, APPROVED                                   |
| dtr_approved_by / _at    | varchar/timestamp |                                              |
| anomaly_acknowledged_by / _at / _reason | |                                      |
| approved_by / approved_at | varchar/timestamp |                                            |
| created_at / updated_at  | timestamp |                                                          |

### Payslip (header, 1:1 with PayrollRun)

| Field              | Type      | Description                                             |
| ------------------ | --------- | ------------------------------------------------------- |
| id                 | varchar   | PK                                                      |
| payroll_run_id     | varchar   | FK to PayrollRun (unique)                               |
| employee_id        | varchar   | FK to User                                              |
| payroll_period_id  | varchar   | FK to PayrollPeriod                                     |
| snapshot           | jsonb     | rates, DTR summary, adjustments, included task amounts  |
| gross_pay          | decimal   |                                                         |
| total_deductions   | decimal   |                                                         |
| net_pay            | decimal   |                                                         |
| created_at / updated_at | timestamp |                                                 |

### PayslipLine (detail of Payslip)

| Field           | Type      | Description                                                       |
| --------------- | --------- | ----------------------------------------------------------------- |
| id              | varchar   | PK                                                                |
| payslip_id      | varchar   | FK to Payslip (parent)                                            |
| line_type       | varchar   | earning, deduction                                                |
| source          | varchar   | base, absence, late, undertime, overtime, task, override          |
| description     | varchar   |                                                                   |
| amount          | decimal   |                                                                   |
| reference_type / reference_id | varchar | e.g. task id for task-sourced lines                    |
| created_at      | timestamp |                                                                   |

### PayrollRunLine (detail of PayrollRun)

Same shape as `PayslipLine` plus `override_reason` and `created_by`; holds the
review-stage lines before payslip approval freezes them into `PayslipLine`s.

### PayrollRunTask (detail of PayrollRun)

| Field              | Type      | Description                                            |
| ------------------ | --------- | ------------------------------------------------------ |
| payroll_run_id     | varchar   | FK to PayrollRun (composite PK with task_id)           |
| task_id            | varchar   | FK to Task (composite PK)                              |
| included           | boolean   | HR inclusion decision                                  |
| included_by / included_at / inclusion_reason | |                                          |
| carried_over_by / carried_over_at / carry_over_reason | |                              |

### Supporting payroll tables

| Table             | Purpose                                                                 |
| ----------------- | ----------------------------------------------------------------------- |
| `time_punches`    | DTR clock in/out per employee per work date (one open punch per employee) |
| `time_punch_audit`| Every punch correction: old/new times, actor, role, reason              |
| `dtr_adjustments` | HR DTR overrides per period/employee/date with reason                   |
| `payroll_settings`| Currency, cutoff rule, shift times, grace, overtime multiplier          |
| `user_task_rate`  | Per-employee override rate for a task type (takes precedence over the task type default) |

```mermaid
erDiagram
    PAYROLL_PERIOD {
        varchar id PK
        varchar label
        varchar status
        date start_date
        date end_date
    }
    PAYROLL_RUN {
        varchar id PK
        varchar payroll_period_id FK
        varchar employee_id FK
        varchar status
        varchar dtr_status
    }
    PAYSLIP {
        varchar id PK
        varchar payroll_run_id FK "unique"
        varchar payroll_period_id FK
        jsonb snapshot
        decimal gross_pay
        decimal net_pay
    }
    PAYSLIP_LINE {
        varchar id PK
        varchar payslip_id FK
        varchar line_type
        varchar source
        decimal amount
    }
    PAYROLL_RUN_LINE {
        varchar id PK
        varchar payroll_run_id FK
        varchar line_type
        decimal amount
    }
    PAYROLL_RUN_TASK {
        varchar payroll_run_id FK
        varchar task_id FK
        boolean included
    }
    TIME_PUNCH {
        varchar id PK
        varchar employee_id FK
        date work_date
        timestamp punch_in
        timestamp punch_out
    }

    PAYROLL_PERIOD ||--o{ PAYROLL_RUN : "one run per employee"
    PAYROLL_RUN ||--|| PAYSLIP : "approved snapshot"
    PAYSLIP ||--|{ PAYSLIP_LINE : "detail: pay lines"
    PAYROLL_RUN ||--|{ PAYROLL_RUN_LINE : "detail: review lines"
    PAYROLL_RUN ||--|{ PAYROLL_RUN_TASK : "detail: task inclusion"
```

---

## Module: Collaboration & Audit (generic/polymorphic)

These entities aren't owned by one fixed parent — any header entity above can be referenced via `reference_entity` (the entity name, e.g. `"Task"`) + `reference_id` (that record's id).

### Comment

| Field            | Type      | Description                                   |
| ---------------- | --------- | --------------------------------------------- |
| id               | uuid      | PK                                            |
| reference_entity | varchar   | e.g. "Task", "TaskSubmission", "PayrollRun" |
| reference_id     | uuid      | id of the referenced record                   |
| comment_by       | uuid      | FK to User                                    |
| comment_text     | text      |                                               |
| created_at       | timestamp |                                               |

### Ledger

| Field            | Type      | Description         |
| ---------------- | --------- | ------------------- |
| id               | uuid      | PK                  |
| reference_entity | varchar   | e.g. "PayrollRun" |
| reference_id     | uuid      | related record id   |
| user_id          | uuid      | FK to User (payee)  |
| amount           | decimal   |                     |
| entry_type       | enum      | credit, debit       |
| description      | text      |                     |
| period           | date      | payroll period      |
| created_by       | uuid      | FK to User          |
| created_at       | timestamp |                     |

### AuditLog

| Field            | Type      | Description                            |
| ---------------- | --------- | -------------------------------------- |
| id               | uuid      | PK                                     |
| reference_entity | varchar   | e.g. "Task", "PayrollRun"            |
| reference_id     | uuid      | record id                              |
| action           | enum      | create, update, delete, submit, cancel |
| old_values       | jsonb     |                                        |
| new_values       | jsonb     |                                        |
| actor_id         | uuid      | FK to User                             |
| ip_address       | varchar   |                                        |
| timestamp        | timestamp |                                        |

### Notification

| Field            | Type      | Description                                                           |
| ---------------- | --------- | --------------------------------------------------------------------- |
| id               | uuid      | PK                                                                    |
| user_id          | uuid      | FK to User                                                            |
| reference_entity | varchar   | e.g. "Task", "PayrollRun"                                           |
| reference_id     | uuid      | nullable                                                              |
| type             | enum      | task_assigned, submission_reviewed, revision_requested, payroll_ready |
| message          | text      |                                                                       |
| is_read          | boolean   |                                                                       |
| created_at       | timestamp |                                                                       |

```mermaid
erDiagram
    USER {
        uuid id PK
        varchar email
        varchar role
    }
    COMMENT {
        uuid id PK
        varchar reference_entity
        uuid reference_id
        uuid comment_by FK
    }
    LEDGER {
        uuid id PK
        varchar reference_entity
        uuid reference_id
        uuid user_id FK
        varchar entry_type
    }
    AUDIT_LOG {
        uuid id PK
        varchar reference_entity
        uuid reference_id
        uuid actor_id FK
    }
    NOTIFICATION {
        uuid id PK
        varchar reference_entity
        uuid reference_id
        uuid user_id FK
        boolean is_read
    }

    USER ||--o{ COMMENT : "writes"
    USER ||--o{ LEDGER : "affects"
    USER ||--o{ AUDIT_LOG : "acts"
    USER ||--o{ NOTIFICATION : "receives"
```

---

## Workflow diagrams

### Task lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> in_progress: assigned
    in_progress --> submitted: user submits
    submitted --> needs_revision: PM requests revision
    needs_revision --> submitted: user resubmits (version+1)
    submitted --> approved: PM approves
    approved --> closed: eligible for payroll
    submitted --> cancelled
    pending --> cancelled
```

### TaskSubmission revision chain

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

### PayrollPeriod lifecycle

```mermaid
stateDiagram-v2
    [*] --> OPEN: period created
    OPEN --> LOCKED: cutoff reached / HR locks (snapshots eligible work)
    LOCKED --> IN_REVIEW: HR opens for review
    IN_REVIEW --> APPROVED: all runs approved (payslip snapshots immutable)
    APPROVED --> PAID: disbursement recorded
```

Each transition above corresponds to a status change on the relevant record (`Task`, `TaskSubmission`, `PayrollPeriod`, `PayrollRun`), and every decision point that involves a person writes a row into that record's review log (`TaskApproval`, `PayslipLine`, `PayrollRunTask`) or triggers a side-effect (`Ledger`, `Notification`) — so the workflow state is always reconstructable from the stored rows themselves.
