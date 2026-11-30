---
date_created: 2026-11-29
date_modified: 2026-11-30
title: Monday - HR Review and Contracts
description: November 30 HR attendance review journey, recorded decisions, and checkpoint
---

# Monday, November 30, 2026 - HR Review and Contracts

**Feature goal:** An HR administrator can select a Payroll period, open one
employee's full-period DTR table, adjust pending times, and approve the
employee-period review once. Directory lookup remains part of Monday's
supporting HR UI work.

## Assignments

- **Product/UX (provisional):** Preserve the directory's read-only fields and
  decide period, adjustment, correction, and batch-approval behavior.
- **Backend/API (provisional):** Group period DTRs by employee, expose all
  employee-period rows, validate time adjustments, accept included correction
  requests, and approve the batch atomically with per-record audit entries.
- **Frontend/UI (provisional):** Link Payroll period detail to Attendance
  Review; build the employee list and accessible DTR modal with editable
  pending rows, correction context, loading/error states, and one approval
  action. Update the Playwright journey.

**End-of-day checkpoint:** From `/payroll/{periodId}`, an HR user opens
attendance review, selects an employee, sees every DTR in that period,
adjusts a pending row, and approves once. Pending correction requests appear
with their proposals and are accepted in the same atomic review. Non-HR access
is denied, invalid rows leave the batch unchanged, and the table remains usable
at narrow widths. Record API, Playwright, and browser evidence below.

## Check-in

Owner names: _not supplied; provisional role lanes remain in the week overview._

### Decisions

- Task types will be a shared global catalog. Employee eligibility is opted
  into separately for each workspace. A workspace supervisor may manage the
  default rate and employee-specific overrides in any workspace they supervise.
  The employee override takes precedence over the workspace rate; missing or
  invalid rates block approval/payroll rather than being inferred. Existing
  approval-time pay snapshots remain immutable.
- Task boards consume the active workspace workflow's stored states,
  transitions, and role permissions. Use a standard workflow only as a fallback
  where no active workspace workflow exists. The documented standard route is
  Draft → Pending → For Approval → Approved → Done, with Needs Revision as a
  review loop; render configured states in their stored order rather than
  collapsing supervisor-defined stages. Workflow definitions remain
  system-admin-managed; supervisors use the configured transitions.
- Project work and non-project company events share the existing planner
  activity/schedule model. Events, holidays, and non-working days stay
  workspace-scoped and may omit `project_id`. Holiday/event overlaps warn but
  do not prevent supervisors from scheduling. Existing resource-booking
  overlap checks remain hard conflicts.
- The directory remains read-only. Attendance Review is expanded from
  per-record decisions to an employee-period batch, using an existing
  `PayrollPeriod` as its source of date boundaries. Approved/rejected DTRs
  remain read-only unless they have a pending correction request.

### Attendance review decisions

- The Payroll period detail is the primary entry point; Attendance Review also
  offers existing payroll periods when opened directly. No attendance-specific
  period or date-range record is introduced.
- The modal shows all of an employee's DTRs in the selected period. Pending
  DTRs and rows with pending correction requests are actionable; finalized
  DTRs without corrections are read-only.
- Time-in and time-out are editable per actionable row. The server validates
  the full batch, recalculates credited hours with existing DTR rules, then
  approves all pending DTRs and accepts every pending correction request
  together. Any invalid row prevents all updates. This uses current regular
  DTR rules and does not invent overtime handling.
- Correction requests are included in the employee modal and are also kept in
  the separate individual correction queue for standalone approve/reject
  decisions. The batch action accepts every included proposal using the final
  row times. The employee-period note field is omitted entirely.
- Each updated DTR and correction request retains an audit event. The existing
  single-record API remains available for compatibility.

### Contract and migration outline

Current task types and employee rates are workspace-scoped. Task creation,
payroll rate resolution, and legacy workspace mapping require a task type to
belong to the task's workspace. Approved submissions store `approved_rate`,
`approved_quantity`, and `approved_amount`; payroll preview validates these
snapshots instead of recalculating historical work. See
[Task types and pay rates](../../features/projects/TASK_TYPES.md),
[Payroll management](../../features/payroll-management/GUIDE.md), and the
[user-testing readiness tracker](../../../epics/11-27-26-user-testing-readiness/tracker.MD).

The migration/API work is for the later shared-rates sprint, not this Monday:

1. Inventory task types, references, memberships, rates, and approved payroll
   snapshots. Build an explicit old-ID-to-global-type mapping. Do not
   auto-collapse duplicate types where name, submission mode, or rate conflicts;
   send those rows for supervisor/product reconciliation.
2. Add the global catalog identity plus separate workspace defaults,
   per-workspace employee opt-ins, and optional workspace/user/type overrides.
   Define role-checked APIs for catalog administration and supervisor-managed
   workspace rates, employee self-service opt-in within their workspace
   membership, and eligible-task-type lookup.
3. Backfill and validate task references and rates while retaining legacy IDs
   or an equivalent reversible mapping. Enforce opt-in for new assignments
   server-side; do not alter existing assignments or snapshots until their
   grandfathering policy is decided.
4. Keep approval snapshots immutable and make payroll preview report/block on
   missing or inconsistent snapshots. Validate the migration on a copy before
   cutover; rollback restores the retained legacy references/rate data and
   reverses only the new catalog mappings, never rewriting historical pay.

Workflow persistence is in `core_workflows` and its state-link/transition
records; `WorkflowRepository` already prefers an active workspace workflow and
falls back to an active global workflow. The project board should read those
configured states and actions rather than inventing status columns. The current
workflow editor is system-admin-only; no permission change is part of this
decision.

`PlannerEvent` and `ScheduleSeries` already support optional project links;
events also support holiday/non-working types. Resource bookings reject
overlaps, but the planner does not currently prevent work on holidays or
colliding activities. Tasks currently have a due date rather than a scheduled
interval, so later implementation needs a defined warning scope and interval
before it can compare timed overlaps. No planner/API behavior changes are part
of Monday.

### Completed work

- Reviewed the two HR pages, their existing APIs, relevant feature guides, and
  the current Payroll page patterns.
- Improved the initial Attendance Review and User Directory presentation and
  states; the later period-batch change supersedes per-record attendance
  decisions. Directory fields, read-only behavior, and access rules remain.
- Added the employee-period attendance API, atomic time adjustment and
  correction approval, Payroll-period entry point, grouped review modal, and
  preserved standalone correction-review queue.
- `npm run check` passed with zero errors and warnings; the focused attendance
  backend suite passed 8 tests on in-memory SQLite. `git diff --check` and
  Python syntax checks passed. Playwright test discovery succeeded.

### Blockers and carryover

- Before shared-rate migration: decide how existing assignments are
  grandfathered and resolve conflicting duplicate catalog rows explicitly.
- Before scheduling warnings: specify which workspace events count and how
  task due dates relate to timed activities. Warnings must not become hard
  blocks without a separate decision.
- The authenticated Playwright journey and desktop/mobile browser walkthrough
  remain unverified. The PostgreSQL test role `backend_user` is unavailable in
  this environment; the attendance tests passed against in-memory SQLite.
- Carry global catalog, opt-in, and per-workspace rate implementation to
  Tuesday. Configured workflow and planner integrations remain in their
  scheduled sprint days.

[Week overview](INDEX.md) | [Tuesday](02-tue-shared-task-rates.md)
