---
date_created: 2026-12-08
date_modified: 2026-12-08
title: Migration decisions log
description: One line per non-obvious migration decision (what, why). Append-only.
---

# Migration decisions log

- 2026-12-08: Task list endpoints (`GET /tasks`, `GET /my-tasks`) return `TaskListItem` rows and no `summaries` key. Why: one row shape instead of a side map keyed by id; the table reads the row directly.
- 2026-12-08: `POST /api/project-tasks/tasks/summaries` removed. Why: its data is now on each list row; no compatibility route kept.
- 2026-12-08: `TaskUpdate.due_date` uses the same naive-UTC normalizer as `TaskBase` (`DueDate` in `project_tasks/schemas.py`). Why: PATCH previously stored offset-aware datetimes into a naive `DateTime` column.
- 2026-12-08: Frontend dependencies are installed with pnpm from `pnpm-lock.yaml`. Why: the repo has no `package-lock.json`, so `npm ci` cannot run.
- 2026-12-08: `previous_submission_id` is derived server-side as the assignment's latest submission; the client field is removed (422 if sent). Why: clients could chain to a wrong or stale revision; the server knows the chain.
- 2026-12-08: `assistant_tools.py` imports `AssignTaskRequest`, `CreateApprovalRequest`, `CreateSubmissionRequest`, `CreateTaskRequest` from the project_tasks route module, and those names do not exist. The assistant's task tools are broken at call time. To be fixed in queue item B4 with explicit schemas, not shims.
- 2026-12-08: `POST /submissions` uses `require_permission("task_submission", "create")` (was an inline check, same matrix result; superusers still bypass). Why: route gate is now the declared default.
- 2026-12-08: `POST /tasks/{id}/assign` and `POST /submissions/{id}/approve` keep `require_authenticated_user` plus service checks, not `require_permission`. Why: they authorize by membership (project manager, project-manager role on the workspace, or a project member self-assigning). The matrix gives employees no `task_assignment` create and no `task_approval` create, so a blanket gate would remove allowed flows. Changing those rules is out of scope (rule 6).
- 2026-12-08: The task list's link fallback is a correlated subquery joined into the list query (`_fallback_link_url`), not a separate batched query. No link title is added to rows: no current UI shows one, and adding a field without a consumer would be sprawl. Why: one query per page for links.
- 2026-12-08: Merged `migration/phase-2` into `main` with `-s ours`. The shared-tree project_tasks attempt was committed as `220da08` and is recorded in history only. Why: it is superseded, its router imported a removed schema, and a content merge would have overwritten verified main code.
- 2026-12-08: RESOLVED (rule 14). Task response shape: TaskRead carries the row (no pay fields), derived `workflow_state` (= status), `payroll_period_id` (an id, read-only), derived `payroll_locked`, and `links` with titles from one JSON aggregate in the same query. Why: the UI needs the period for display, the lock is the only thing it checks, and the pay-field rule is kept by never serializing amounts.
- 2026-12-08: `task_key` removed from responses and UI. Why: no column exists and no migration, `finalize_task` never ran, so the key was never set. The UI branches were dead.
- 2026-12-08: Payroll lock on write paths already exists (reassign, assign, submission, approval, PATCH). Kept as is; read side now exposes `payroll_locked`.
- 2026-12-08: Task routes return a generic `DataResponse[T]` envelope (same status/message/data keys) as `response_model`, so the generated client types the data. Why: the untyped `ActionResponse` made every task call `any`.
- 2026-12-08: `deleteTask` stays off the typed client for now. No explicit delete route exists; it goes through the generic entity delete. Queue item needed: explicit `DELETE /tasks/{id}` with a service check for payroll lock and audit, then move the caller.
- 2026-12-08: Typed task mutations invalidate the `tasks` query, as the old `taskApi` did. Why: UI lists refresh after create, update, assign, submit, and approve.
- 2026-12-08: OPEN for A5. Generated task types are nullable (`string | null`), which the UI does not handle. Moving callers onto `lib/api/project-tasks.ts` produced about 30 type errors. Work-in-progress caller changes are saved outside the repo at `~/oc_hq-a4-callers.patch`; they are not committed. Resolve by adding view-model types or null handling per component, then apply the patch.
- 2026-12-08: A4 caller move decision. Null handling stays per component: the DB columns (`title`, `status`, `priority`, `project_id`, `task_type_id`) are nullable, so the API correctly returns null. Options: loosen the generated types (rejected, hides real nulls), a view-model mapper with defaults (rejected for now, adds a second task shape), or per-site null handling (chosen). The 33 errors are logged at `~/oc_hq-a4-errors.log`; the caller patch is at `~/oc_hq-a4-callers.patch`.
- 2026-12-08: Nullable task fields in the UI: status falls back to `draft` and priority to `medium`, matching the backend create defaults; submission mode falls back to `link`. Why: these are the values the server writes on create, so the fallback is the same value the record would have.
- 2026-12-08: `DELETE /api/project-tasks/tasks/{id}` (204) replaces the generic entity delete for tasks. Same permission (`task` delete), same row scope check. Added: a payroll-locked task cannot be deleted (409). Why: the generic route allowed deleting a locked task, which would orphan payroll data (precedence 1). Foreign-key failures (assignments, submissions, links) return 409 instead of a generic error. Deletes write an audit entry. No socket event: other explicit routes do not emit one.
- 2026-12-08: Shared envelopes `DataResponse[T]` and `ListPage[T]` live in `app/api/schemas/envelope.py`; project_tasks no longer defines its own. Why: one definition for every module.
- 2026-12-08: Department routes (`/api/departments`: list, create, update) are explicit, `require_permission` gated, audited. The generic `department` entity is refused with 404. Why: explicit-by-default; the module has no owner or workspace scope, so no row-scope service.
- 2026-12-08: Department's code declaration in `identity_hr/catalog.py` stays until item C (registry removal). Its only UI consumer was a route mapping, which is removed. No entity JSON exists for identity_hr.
- 2026-12-08: The sidebar lists department with no frontend page. Pre-existing; unchanged.
