---
date_created: 2026-11-27
date_modified: 2026-11-27
title: User-Testing Readiness Sprint Tracker
description: Ordered feature status, acceptance criteria, and test-gate evidence for the user-testing readiness sprint
---

# User-Testing Readiness Sprint Tracker

## Sprint Goal

Harden OCMC HQ for local user testing on PostgreSQL. Work is ordered least to
most important; testers must wait for the final gate. Use Procrastinate for
durable payroll jobs. Scheduled processing may create drafts only and must not
disburse funds.

**Status key:** `todo` · `in-progress` · `blocked` · `done`  
**Owner:** unassigned unless noted. **Evidence:** add changed paths, commands,
and test results when an item is completed.

## Ordered Work

| ID | Priority order | Status | Owner | Depends on | Acceptance criteria | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| F01 | 1 - lowest | done | Devin | — | TanStack Table powers project tasks, payroll entries, attendance, directory, and inventory lists; paging/filter/sort use server support; keyboard and small-screen behavior remain usable. | Shared sortable table is used across the five list surfaces; project table was manually inspected for semantic headers and keyboard-capable row actions. |
| F02 | 2 | done | Devin | — | Superforms + Zod validate sign-in, task/project, payroll, and inventory forms; server validation remains authoritative; remaining exceptions are documented. | Superforms/Zod integrated in login, task submission, purchase request/receipt, and employee-rate validation; app check passes. Other legacy forms remain listed in README. |
| F03 | 3 | done | Devin | — | Exported OpenAPI produces committed TS types; critical API calls consume them; schema drift is detected by a repeatable command. | Export/generator, committed runtime-template contract, and typed attendance calls added. `pnpm api:check` passes. Duplicate Swagger expansion IDs are made unique for docs. |
| F04 | 4 | done | Devin | F03 | TanStack Query caches critical reads by user/workspace, invalidates after mutations, and clears on logout/workspace switch. | Query provider, scoped attendance/task/payroll/inventory keys/reads, mutation invalidation, and logout/workspace cache clear verified. Dashboard now uses boot's payroll capability to avoid period queries for non-HR. |
| F05 | 5 | done | Devin | — | Sentry is opt-in and scrubs cookies, tokens, employee data, and payroll amounts. | Frontend/backend hooks are opt-in; request, user, context, tag, message, and breadcrumb payloads are scrubbed. `pnpm check` passes. No DSN was configured, so no external event was sent. |
| F06 | 6 | in-progress | Devin | — | Caddy serves same-origin frontend/API/uploads locally; HTTPS and Secure-cookie deployment guidance is present. | Caddy config and local HTTPS/cookie guidance added; Compose runtime unavailable in this environment. |
| F07 | 7 | in-progress | Devin | — | Compose includes PostgreSQL, isolated test data, daily `pg_dump`, retention, and safe restore instructions; existing SQLite data remains untouched. | PostgreSQL/backup Compose config and smoke scripts added; YAML parses. Fresh Alembic upgrade exposed a legacy-schema root; `scripts.prepare_database` bootstraps only blank DBs from ORM metadata and stamps head, while refusing unversioned non-empty DBs. Local backup/restore smoke passed; Compose runtime remains unverified. |
| F08 | 8 | done | Devin | F07 | Playwright covers login/role denial, time-in/out + HR decision, task submission + approval, and payroll draft generation without payment side effects. | All four critical flows pass on an isolated local PostgreSQL DB; task fixture has a positive rate, HR decision completes, non-HR period access is denied, and no payment request is made. |
| F09 | 9 | done | Devin | F07 | Stock movements are canonical; on-hand derives from ledger; historical values reconcile without double count; reorder alerts deduplicate. | `InventoryItem.on_hand` removed; balances aggregate movement deltas. Migration inserts only the legacy balance delta before dropping the mutable column. Reorder level, filtered alert endpoint, and inventory UI added; lifecycle and deduplication assertions pass. |
| F10 | 10 | done | Devin | F07, F09 | Core/domain audit rows cannot be updated/deleted; approval, payroll, inventory, and DTR events are logged transactionally. | PostgreSQL append-only triggers protect `oc_audit_log`, `ledger`, and `inventory_stock_movement`; generic audit writes remain read-only. Blank-DB bootstrap installs the same triggers. A PostgreSQL transaction smoke confirmed audit updates are rejected; domain event writes remain in their existing caller transactions. |
| F11 | 11 | done | Devin | F07, F10 | Missed punches are flagged, not fabricated; employee corrections require HR approval; stored timestamps represent UTC and are localized in the UI. | Open sessions older than 24 hours are flagged and cannot be timed out as if the punch were current. Employee correction requests retain proposed values until HR approval; the API converts configured workplace-local inputs to UTC and rejects invalid/ambiguous times. Employee and HR review UIs and a PostgreSQL correction-flow regression test pass. |
| F12 | 12 | done | Devin | F10 | Generic writes cannot bypass task transitions; authorized submit/review/revision/complete transitions work; payroll uses approved Done tasks only. | Generic task status edits and direct submission/approval mutations are rejected; new tasks start pending. Existing payroll selection requires approved submissions, Done task status, and an approved-to-Done workflow ledger transition. Workflow unit tests and the Playwright submission/approval flow pass. |
| F13 | 13 | todo | Unassigned | F10, F12 | Admin/HR/Manager/Employee access is enforced on dedicated and generic APIs, including workspace and record scope; denial tests use non-superuser tokens. | — |
| F14 | 14 | todo | Unassigned | F06, F13 | Access and refresh JWTs are httpOnly cookies only; no JWT token is returned or stored in localStorage; CSRF protection and logout clearing work. | — |
| F15 | 15 | todo | Unassigned | F10, F13 | Payroll money remains Decimal end-to-end; period+employee and submission uniqueness prevent duplicates; finalized entries are immutable; replay/concurrency tests pass. | — |
| F16 | 16 - highest | todo | Unassigned | F07, F15 | Standalone Procrastinate worker schedules due periods in the business timezone; bounded retries generate draft payroll only and cannot double-pay. | — |

## Test Checkpoints

| Gate | Run only after | Required checks | Status / evidence |
| --- | --- | --- | --- |
| A | F01-F04 | `cd frontend && pnpm check`; manual list/form/query refresh check. No build. | Passed 2026-11-27: `pnpm check` (0 errors/warnings), `pnpm api:check`, and local browser checks: `/login` renders, employee dashboard renders DTR and “Paid to you” without a payroll-period request, project task table renders, and targeted task-query invalidation leaves the table responsive. |
| B | F05-F08 | Disposable PostgreSQL migration/backup smoke; targeted backend tests; Playwright critical flows. No frontend build. | Passed 2026-11-27 on isolated local PostgreSQL: bootstrap/stamp and seeds pass; backup/restore smoke creates a new DB and verifies `alembic_version`; auth + attendance pytest modules pass (12); Playwright passes 4/4; `pnpm check` and `pnpm api:check` pass. No build. Docker/Caddy runtime remains unverified. |
| C | F09-F12 | Targeted inventory, audit, attendance, workflow, and payroll pytest modules on PostgreSQL; Playwright critical flows. No build. | Blocked 2026-11-27: PostgreSQL targeted suite reports 25 passed and 5 existing payroll-workspace failures (one generic row-scope expectation and four fixture FK/order failures). A separate project-task API run also found two workspace/task-type fixture failures. The F09/F11/F12 targeted tests pass; append-only PostgreSQL trigger smoke passes; Playwright critical flows pass 4/4 on a fresh seeded database. `pnpm check` (0 Svelte errors/warnings), `pnpm api:check`, Python compilation, `alembic heads` (single head), and `git diff --check` pass. No build. Resolve/defer the known permission and payroll fixture failures explicitly before accepting the gate. |
| Final | F13-F16 | Fresh disposable DB migration; all `pytest tests`; Playwright; `pnpm check`; one `pnpm build`; backup/restore smoke; Admin/HR/Manager/Employee walkthrough. | Pending |

Run tests only at these four batch gates, not after each feature. Build only once
at the final gate. If a gate fails, log the failure/remediation and rerun the
affected checks before proceeding.

## Risks and Blockers

- Existing worktree contains broad user changes; inspect current file contents
  before editing and do not revert unrelated changes.
- Untracked attendance/inventory migrations have multiple heads and a merge
  revision; verify the migration graph before PostgreSQL startup.
- Do not move, truncate, or overwrite existing SQLite data. Any non-disposable
  restore or migration needs separate user approval.
- Docker and Caddy binaries are unavailable here, so Compose/Caddy runtime
  behavior still needs verification on a machine with Docker Desktop.
- A separate PostgreSQL probe of `test_payroll_workspace_rates.py` found five
  failures outside Gate B: one row-scope assertion and four fixture FK-order
  failures. Track/fix with the payroll integrity batch before final acceptance.
- Gate C reproduced those payroll-suite failures and two project-task fixture
  failures. The dedicated task transition unit tests and critical Playwright
  workflow pass; do not mark Checkpoint C accepted until the remaining failures
  are assigned to and cleared by their relevant authorization/payroll work.
- Ascending priority is intentional; intermediate batches can break important
  flows. No user testing until the final gate passes.

## Decision and Blocker Log

| Date | Type | Decision / blocker | Resolution |
| --- | --- | --- | --- |
| 2026-11-27 | Decision | Include all audited gaps; first testing target is local machines with PostgreSQL; use Procrastinate. | Approved by user. |
| 2026-11-27 | Blocker | Checkpoint A initially returned HTTP 500 because Vite SSR loaded TanStack's raw `HydrationBoundary.svelte`; the project query also initially referenced `projectId` before initialization. | Added `@tanstack/svelte-query` to Vite `ssr.noExternal`, moved the query below its reactive state, and completed local employee dashboard/project-table checks. |
| 2026-11-27 | Decision | Non-HR dashboard users must not fetch payroll periods; personal paid totals use the employee-scoped invoice endpoint. | Reused `workspace_context.capabilities.can_manage_payroll` from boot; no payroll-period query is made for employees. |
| 2026-11-27 | Blocker | The Alembic root assumes legacy core tables such as `core_users` and `project`, so `alembic upgrade head` cannot initialize a blank PostgreSQL database. | Added fail-closed blank-database ORM bootstrap plus Alembic head stamp; versioned databases still run upgrades. Review this baseline strategy before production use. |
| 2026-11-27 | Blocker | Playwright task approval required a positive rate; HR attendance clicks did not send a decision request. | Added a positive task seed rate. The typed client now materializes JSON request bodies so `apiFetch` can send/replay them, and the attendance queue exposes `aria-busy` until loaded; all four Playwright flows now pass on fresh PostgreSQL. |
| 2026-11-27 | Checkpoint | Gate B backend, browser, and backup/restore checks passed against a temporary local PostgreSQL cluster. | Gate B accepted. Compose and Caddy container/runtime checks remain an environment limitation; no frontend build was run. |
| 2026-11-27 | Checkpoint | Gate C implementation completed; PostgreSQL and browser checks exposed pre-existing payroll and task-fixture failures. | F09-F12 implementation evidence recorded. Inventory, attendance, and task-transition tests pass; Playwright passes 4/4; append-only trigger smoke passes. Gate C remains blocked by five payroll-workspace failures and two project-task fixture failures; no build was run. |
