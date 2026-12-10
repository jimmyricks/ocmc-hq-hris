---
date_created: 2026-07-14
date_modified: 2026-12-10
title: Entity-Relationship Map
description: Current module entities, key relationships, and lifecycle diagrams for OC HQ
---

# Entity-Relationship Map

This document is a maintainable map of the current explicit-module schema. It
intentionally does not duplicate every column: SQLAlchemy models under
`backend/app/modules/**/models/` and Alembic migrations are the field-level
source of truth. Use this file to understand module boundaries, important
relationships, and lifecycle state.

The legacy metadata-driven entity layer and the old `PayrollEntry`,
`PayrollLineItem`, and `invoice` tables no longer exist.

## Core identity, access, and workflow

Core framework tables use the `core_` prefix.

| Table | Purpose |
| --- | --- |
| `core_users` | Login identity, display name, contact fields, employee pay shape (`is_monthly`, `is_task_based`), monthly base rate, divisor, hours per day, lockout metadata |
| `core_roles` | Role records with stable machine codes |
| `core_user_roles` | User-to-role association |
| `core_entity_permissions` | Role permissions and row-scope defaults |
| `core_user_sessions` | Server-side sessions and rotating refresh-token IDs |
| `core_api_keys` | Hashed integration API keys |
| workflow tables | Workflow definitions, states, links, transitions, and actions used by configurable task flow |

```mermaid
erDiagram
    CORE_USERS ||--o{ CORE_USER_ROLES : "has"
    CORE_ROLES ||--o{ CORE_USER_ROLES : "assigned"
    CORE_ROLES ||--o{ CORE_ENTITY_PERMISSIONS : "grants"
    CORE_USERS ||--o{ CORE_USER_SESSIONS : "opens"
    CORE_USERS ||--o{ CORE_API_KEYS : "owns"
```

## Workspaces and planner

| Table | Purpose |
| --- | --- |
| `workspace` | Company workspace, slug, color, timezone, active state |
| `workspace_membership` | User membership and membership role in a workspace |
| `workspace_team` | Optional teams inside a workspace |
| `workspace_resource` | Bookable rooms/equipment/resources |
| `planner_event` | One-off events, lessons, milestones, recordings, and plans |
| `schedule_series` | Recurring activity series definition |
| `schedule_occurrence` | Materialized occurrence of a series, including overrides/cancelations |
| `resource_booking` | Resource reservation linked optionally to an event or occurrence |

```mermaid
erDiagram
    WORKSPACE ||--o{ WORKSPACE_MEMBERSHIP : "has members"
    CORE_USERS ||--o{ WORKSPACE_MEMBERSHIP : "joins"
    WORKSPACE ||--o{ WORKSPACE_TEAM : "has teams"
    WORKSPACE ||--o{ WORKSPACE_RESOURCE : "has resources"
    WORKSPACE ||--o{ PLANNER_EVENT : "schedules"
    WORKSPACE ||--o{ SCHEDULE_SERIES : "repeats"
    SCHEDULE_SERIES ||--o{ SCHEDULE_OCCURRENCE : "materializes"
    WORKSPACE_RESOURCE ||--o{ RESOURCE_BOOKING : "booked by"
    PLANNER_EVENT ||--o{ RESOURCE_BOOKING : "uses"
    SCHEDULE_OCCURRENCE ||--o{ RESOURCE_BOOKING : "uses"
```

## Projects and tasks

| Table | Purpose |
| --- | --- |
| `project` | Project header with workspace, optional team, type, manager, color, dates, integration fields |
| `project_member` | Project membership and project-level role |
| `task_type` | Shared task type catalog; submission mode, unit, approval flag, supersession |
| `task_category` | Shared task categories |
| `task` | Unit of work, status, due date, approval metadata, fixed pay amount, payroll links |
| `task_assignment` | Assignment history; active row identifies current assignee |
| `task_submission` | Submitted link/text deliverable, version chain, immutable approved rate/amount snapshot |
| `task_approval` | Review decision log for a submission |
| `task_link` | Additional task links |
| `bahandi_feed_credential` / `bahandi_press_outbox` | Optional Bahandi artist-portal integration and outbound press queue |

```mermaid
erDiagram
    WORKSPACE ||--o{ PROJECT : "owns"
    PROJECT ||--o{ PROJECT_MEMBER : "has members"
    CORE_USERS ||--o{ PROJECT_MEMBER : "joins"
    PROJECT ||--o{ TASK : "contains"
    TASK_TYPE ||--o{ TASK : "types"
    TASK_CATEGORY ||--o{ TASK : "categorizes"
    TASK ||--o{ TASK_ASSIGNMENT : "assignment history"
    TASK_ASSIGNMENT ||--o{ TASK_SUBMISSION : "submitted against"
    TASK_SUBMISSION ||--o{ TASK_APPROVAL : "reviewed by"
    TASK_SUBMISSION ||--o{ TASK_SUBMISSION : "revision chain"
    TASK ||--o{ TASK_LINK : "links"
```

### Standard task lifecycle

Workflows are configurable, but the seeded canonical flow is:

```mermaid
stateDiagram-v2
    [*] --> to_do
    to_do --> in_progress: start
    in_progress --> for_review: submit
    for_review --> approved: approve
    for_review --> in_progress: revise or reject
    approved --> closed: payroll close
```

Only the payroll system can close a task in the standard workflow. Approved
submissions carry `approved_rate`, `approved_quantity`, and `approved_amount`;
later employee-rate changes do not rewrite them.

## Identity HR and attendance

| Table | Purpose |
| --- | --- |
| `department` | Department label and optional head user |
| `attendance_record` | Employee regular DTR record, work date, open/pending/review state, credited hours |
| `attendance_correction_request` | Employee-proposed time correction and review state |

Attendance records also create payroll `time_punches` rows so payroll can calculate
from a punch-oriented timeline.

```mermaid
erDiagram
    CORE_USERS ||--o{ ATTENDANCE_RECORD : "records"
    ATTENDANCE_RECORD ||--o{ ATTENDANCE_CORRECTION_REQUEST : "correction requested"
    CORE_USERS ||--o{ DEPARTMENT : "may head"
```

## Payroll

Payroll uses semi-monthly periods, per-employee runs, punch-oriented DTR data,
explicit task inclusion, overrides, and immutable payslip snapshots. The detailed
policy is [`../payroll.md`](../payroll.md).

| Table | Purpose |
| --- | --- |
| `payroll_period` | Period label, date range, state, lock/approval/payment metadata |
| `payroll_runs` | One employee run per period with copied pay-shape/rate inputs |
| `time_punches` | Employee punch-in/out rows used by payroll calculation |
| `time_punch_audit` | Punch correction history |
| `dtr_adjustments` | Reasoned HR adjustments such as set punch, add/deduct minutes, mark present/absent, approve overtime |
| `payroll_run_lines` | Review-stage earning/deduction lines |
| `payroll_run_tasks` | Per-task inclusion/exclusion and carry-over decisions for a run |
| `payslips` | Immutable approved payslip snapshot and totals |
| `payslip_lines` | Frozen pay lines copied from the approved run |
| `payroll_settings` | Currency, cutoff rule, shift times, grace, overtime multiplier, work week |
| `user_task_rate` | Positive per-employee rate for a task type; also gates assignment eligibility |

```mermaid
erDiagram
    PAYROLL_PERIOD ||--o{ PAYROLL_RUNS : "one run per employee"
    CORE_USERS ||--o{ PAYROLL_RUNS : "paid"
    PAYROLL_RUNS ||--o{ PAYROLL_RUN_LINES : "review lines"
    PAYROLL_RUNS ||--o{ PAYROLL_RUN_TASKS : "task decisions"
    TASK ||--o{ PAYROLL_RUN_TASKS : "candidate"
    PAYROLL_RUNS ||--|| PAYSLIPS : "approved snapshot"
    PAYSLIPS ||--o{ PAYSLIP_LINES : "frozen lines"
    CORE_USERS ||--o{ TIME_PUNCHES : "punches"
    TIME_PUNCHES ||--o{ TIME_PUNCH_AUDIT : "audited"
    PAYROLL_PERIOD ||--o{ DTR_ADJUSTMENTS : "contains"
    CORE_USERS ||--o{ USER_TASK_RATE : "rate"
    TASK_TYPE ||--o{ USER_TASK_RATE : "rated"
```

### Payroll period lifecycle

```mermaid
stateDiagram-v2
    [*] --> OPEN
    OPEN --> LOCKED: cutoff or HR lock
    LOCKED --> IN_REVIEW: runs available for review
    IN_REVIEW --> APPROVED: every payslip approved
    APPROVED --> PAID: external payment recorded
```

## Inventory and purchasing

Inventory is currently shared across workspaces.

| Table | Purpose |
| --- | --- |
| `inventory_item_group` | Item grouping |
| `inventory_item` | Item catalog, unit, reorder level, active state, opening-balance guard |
| `inventory_stock_movement` | Signed stock movement audit trail |
| `purchase_request` / `purchase_request_line` | Supervisor request header and lines |
| `purchase_receipt` / `purchase_receipt_line` | Draft/submitted/confirmed receipts and received quantities |

```mermaid
erDiagram
    INVENTORY_ITEM_GROUP ||--o{ INVENTORY_ITEM : "groups"
    INVENTORY_ITEM ||--o{ INVENTORY_STOCK_MOVEMENT : "stock audit"
    CORE_USERS ||--o{ PURCHASE_REQUEST : "requests"
    PURCHASE_REQUEST ||--o{ PURCHASE_REQUEST_LINE : "detail"
    INVENTORY_ITEM ||--o{ PURCHASE_REQUEST_LINE : "requested"
    PURCHASE_REQUEST ||--o{ PURCHASE_RECEIPT : "received against"
    PURCHASE_RECEIPT ||--o{ PURCHASE_RECEIPT_LINE : "detail"
    PURCHASE_REQUEST_LINE ||--o{ PURCHASE_RECEIPT_LINE : "fulfills"
    INVENTORY_ITEM ||--o{ PURCHASE_RECEIPT_LINE : "received"
```

## Collaboration, audit, and ledger

These tables are polymorphic references, not owned detail rows.

| Table | Purpose |
| --- | --- |
| `oc_comment` | Comments attached to explicit records through `reference_entity` + `reference_id` |
| `oc_audit_log` | Change/activity audit records |
| `notification` | User notifications for significant events |
| `ledger` | Credit/debit records, including approved submission credits |

```mermaid
erDiagram
    CORE_USERS ||--o{ OC_COMMENT : "writes"
    CORE_USERS ||--o{ OC_AUDIT_LOG : "acts"
    CORE_USERS ||--o{ NOTIFICATION : "receives"
    CORE_USERS ||--o{ LEDGER : "payee"
```

## Utils

| Table | Purpose |
| --- | --- |
| `short_link` | Slug, destination, expiry, password hash, preview flag, active state, click count |
| `short_link_click` | Privacy-reduced click metadata |
| `qr_code` | QR source, optional short-link reference, format, size, colors, error correction |

```mermaid
erDiagram
    SHORT_LINK ||--o{ SHORT_LINK_CLICK : "tracks"
    SHORT_LINK ||--o{ QR_CODE : "encoded in"
```

## Assistant

Assistant tables support the experimental chat feature.

| Table | Purpose |
| --- | --- |
| `assistant_conversations` | Per-user conversation metadata, token use, retention expiry |
| `assistant_messages` | Conversation messages |
| `assistant_pending_actions` | Hash-only confirmation tokens and pending tool arguments |
| `assistant_daily_usage` | Per-user daily usage counters |

## Relationship rules to preserve

- Detail rows do not replace workflow state. State lives on the header record;
  detail/history rows explain how it got there.
- Polymorphic collaboration tables reference explicit records using
  `reference_entity` and `reference_id`; they do not recreate the removed
  generic entity system.
- Approved pay data is immutable. Later employee or task-rate edits must not
  rewrite approved submissions, payroll runs, or payslips.
- Payroll-locked tasks and payslip snapshots reject ordinary modification.
- Significant state and money events write audit, ledger, punch-audit, or
  notification records as appropriate.
