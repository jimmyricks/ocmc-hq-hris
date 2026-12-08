---
date_created: 2026-12-08
date_modified: 2026-12-08
title: Migration queue
description: Ordered, session-sized items for the backend migration. Work top to bottom; check off, commit, continue.
---

# Migration queue

Each item must finish and commit in one session. Per item: run `import app.main`, `alembic check`, `npm run check` (rule 3). No full suite until the FINAL STEP.

## Item A: project_tasks

- [x] A0. List rows carry assignee and deliverable; summaries key and `POST /tasks/summaries` removed; due_date normalizer shared with PATCH (`cab2a21`).
- [x] A1. Submissions: remove `previous_submission_id` from the client schema; derive it server-side from the latest submission on the assignment.
- [x] A2. (Submission route gated; assign and approve documented as membership-authorized, see decisions.md.) Assign, submit, approve routes: add the `require_permission` gate on each. Keep row-level checks in services. Read the permission matrix first; log any change in decisions.md.
- [x] A3. Link fallback joined in the list query (decision logged; no title field added): join `TaskLink` in the task list query instead of the separate batched query in `_build_task_summaries`.
- [x] A4. `lib/api/project-tasks.ts` on `apiClient`; task calls moved out of `task-manager/api.ts` (`dead169`, `deleteTask` in A4b).
- [x] A4b (`DELETE` route added, `deleteTask` moved). Was: explicit `DELETE /api/project-tasks/tasks/{id}` (service check for payroll lock and audit, `require_permission`), then move `deleteTask` off the generic entity helper.
- [x] A5. (Done for task records; workflow, user, comment, and union types belong to later modules.) Replace hand-written types in `task-manager/types.ts` with `components["schemas"]` types. Task and TaskSummary are generated already (`dead169`); Project, TaskAssignment, TaskSubmission, TaskApproval, TaskCategory, TaskType, ProjectMember, and TaskLink remain. No `any` casts.

## Item A6: finish project_tasks generic calls (found after A4)

- [x] A6a. Explicit project list and detail (`GET /project-tasks/projects`, `GET /project-tasks/projects/{id}`) and update (`PATCH /project-tasks/projects/{id}`, keeping `_validate_project_data`). Move `taskApi.getProjects`, `getProject`, and `project-form-modal` create and update off `/api/entity/project`.
- [x] A6b. Project members: explicit list, add, update, and remove (`DELETE /project-tasks/project-members/{id}`). Move `getProjectMembers`, `addProjectMember`, `removeProjectMember` off the generic helpers.
- [x] A6c. Submissions list: `GET /project-tasks/assignments/{id}/submissions` (explicit). Move `getSubmissionsForAssignment` and `getSubmissionsForTask` off `listFiltered`.
- [x] A6d. Task links: use the explicit `/tasks/{id}/links` routes. Move `getTaskLinks` off `listFiltered`.
- [x] A6e. Remove the remaining generic helper imports from `task-manager/api.ts` that no longer have callers.

## Item B: remaining modules (one per item, in this order)

- [x] B1. identity_hr: rest of the module (departments explicit; attendance already explicit) (schemas, router, services, `lib/api/<module>.ts`). Unregister its generic routes and delete its entity JSON once unread.
- [x] B2. workspaces: teams refused on the generic route; explicit list and create already exist (decision logged).
- [x] B3. collaboration_audit: generic ledger, notification, audit log, and comment routes refused; their explicit routes serve the UI. Typed audit client is B3b.
- [x] B3b. (done; report routes untouched, no frontend callers) Typed audit client: response models for `/api/audit-ledger/audit-logs` (+ report), `/ledger` (+ report), and `lib/api/audit.ts` on generated types. Remove the casts in `lib/audit/api.ts`.
- [~] B4. utils: generic `short_link`, `short_link_click`, and `qr_code` refused; explicit `/api/utils` routes serve the UI. Assistant NOT done (see B4a).
- [~] B4a. SKIPPED by the user (assistant out of migration scope). Its code is unchanged. Before C, its `CreateEntityRequest`/`UpdateEntityRequest` imports from the generic CRUD must be resolved: decide then (remove the assistant feature or unregister its chat route). Original note: Assistant: `api/features/assistant_tools.py` `_execute` imports `AssignTaskRequest`, `CreateApprovalRequest`, `CreateSubmissionRequest`, `CreateTaskRequest`, `_check_submission_reviewer`, `approve_submission`, `assign_task`, `create_submission`, `create_task`, `list_my_tasks`, `list_task_assignments` from `app.api.app.project_tasks`. None exist there now, so every project-task tool fails. It also imports `CreateEntityRequest`/`UpdateEntityRequest` from the generic entity CRUD (item C). Rewrite each tool to call the explicit route handlers or services with the explicit schemas, then remove the generic imports.
- [x] B5 (done; procurement is part of inventory). Notes: Findings: no generic entity declarations exist for inventory, and procurement has no module (purchase requests live in inventory). The explicit `/api/inventory` router (18 routes) is in place, but every route takes and returns `dict[str, Any]`. Next: read `modules/inventory/services.py` for the payload fields each route uses, write Pydantic `Create`/`Update`/`Read` schemas and `DataResponse`/`ListPage` response models, then type `lib/api/inventory.ts` and `lib/inventory/api.ts` on the generated types.
- [x] B6. DTR (time in and out): typed Read, Write, and envelope models for all 15 attendance routes (`identity_hr/schemas.py`); `lib/attendance/api.ts` on `apiClient` with no casts; `lib/attendance/types.ts` aliases the generated schema. Checks: `import app.main`, `alembic check`, `npm run check` (0 errors), `test_attendance.py` (8 passed), round-trip of the record and correction shapes.
- [x] B7. payroll (DONE `22af452`): baseline script and output saved before any payroll change (`821c3a9`). Done: period creation off the generic layer; response models on the 17 `payroll_runs.py` routes and on the period and settings routes in `payroll.py`; Read models match every column (checked). Baseline diff after the change: identical. Targeted payroll tests pass (6 files). NOT done: frontend `lib/payroll/api.ts` on `apiClient` (still `apiJSON` with hand-written types); typed models for the rates, HR overview, HR summary, HR tasks, and rate-options routes in `payroll.py`; `lib/attendance` payroll proxies. Never edit the baseline. Never rewrite stored payslip or payroll rows.

## Item C: delete the generic layer

Each C item is one vertical slice: backend files, router include, dependency wiring, model, Alembic revision, generated schema (`npm run gen:api`), and frontend callers. The app must import, `alembic check` must be clean, and `svelte-check` must report 0 errors. Dev data is disposable: check row counts read-only, dump to `backend/backups/`, then drop. One commit per item.

- [x] C-a. Remove attachments (`api/system/attachments.py`, `api/entries/entity_attachments.py`, `Attachment` model and `core_attachment` table, timeline's attachment events).
- [x] C-b. Remove favorites (`api/features/favorites.py`, model and table).
- [x] C-c. Remove import/export (`api/system/import_export.py`, `application/services/import_export_service.py`).
- [x] C-d. Remove print (`api/entries/entity_print.py`, and its print-only services, templates, and Playwright pin).
- [x] C-e. Remove timeline API (`api/features/timeline.py`); leave the CSS class.
- [x] C-f. Workflow part 1: add explicit task-scoped workflow routes (progress and transition) to the existing `/api/workflow` router, with typed schemas and `require_permission`; move `task-detail-modal` onto them via `lib/api`. Keep the old generic workflow routes until C-h.
- [x] C-g. Workflow part 2: refactor `application/services/workflows/*` to stop using `MetaRegistry` and generic entity lookups; pass models or resource names explicitly.
- [x] C-h. Workflow part 3: split `api/system/workflow.py` (1,428 lines) into a package of smaller modules (definitions, instances, transitions, task-scoped routes). Then delete `api/entries/entity_workflow.py` and the generic workflow routes.
- [x] C-i. Notifications: explicit schemas, router, and service with typed responses. Migrate the 28 frontend files to `lib/api/notifications.ts` in groups of at most 8 files per commit (C-i1, C-i2, C-i3, C-i4). Result: no frontend file calls the notification API; the 27 files import only the toast helper, so no call sites moved. See decisions.md.
- [x] C-j. Search: explicit router and service; frontend callers. Result: projects and tasks only; no frontend caller existed. See decisions.md.
- [x] C-k. User activity: explicit router and service; frontend callers. Result: no frontend caller existed; `recent-records` and `home-data` removed (MetaRegistry, no caller). See decisions.md.
- [x] C-l. Comments: explicit router and service; task modal callers. Result: task-only routes at the existing paths; `lib/api/comments.ts`; the generic comment routes removed. See decisions.md.
- [x] C-m. (Done as one commit; see tracker.md and decisions.md.) Delete the generic layer module by module: `api/features`, `api/system` leftovers, `api/entries`, `application/services` that use `EntityRepository`/`EntityService`, `app/entities`, registry, schema cache, generated catalog, caches, generic frontend helpers, and all remaining entity JSON. Keep one explicit audit-log endpoint. One commit per directory (C-m1 `api/entries`, C-m2 `app/entities`, and so on; split further as needed).
- [ ] C-n. B4a: resolve the assistant tools' imports of the generic CRUD classes with explicit services.

## Item D: docs

- [x] D1. Replace the "Frappe-like" rule in `docs/DEVIN.md` with the short convention.
- [x] D2. Update `docs/erd/ERD.md`. Fix the broken link in `backend/app/application/docs/README.md`.
- [x] D3. Remove the removed features from layer READMEs: print (`app/api/README.md`, `app/infrastructure/README.md`, `app/domain/README.md`), and attachments, favorites, import/export, and timeline wherever they are described.

## FINAL STEP

- [x] F1. Full suite, once. Triage failures per RULES.md. (530 passed, 0 failed; see decisions.md)
- [x] F2. Investigate the 7 skipped tests. Fix and enable them, or delete with a one-line reason in decisions.md. (0 skipped remain; the Phase-0 skips were removed with the generic layer — decisions.md)
- [x] F3. Role tests for every explicit route, transition tests for assignment, submission, and approval. (20-route × 6-role matrix + 10 transition tests; see decisions.md)
- [x] F4. Run `payroll_baseline.py` and diff against the saved baseline. (identical)
- [x] F5. Exit checks (see RULES.md). Only when all pass, create `docs/migration/DONE` with the exit-check output. (all passed; DONE created)
- [x] F6. Update tracker.md. Reply in at most 8 lines.
