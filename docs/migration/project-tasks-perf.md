---
date_created: 2026-12-08
date_modified: 2026-12-08
title: project_tasks query performance
description: Query counts for the task list before and after the Phase 2 indexes, and what the counts include
---

# project_tasks query performance (Phase 2 item 6)

## Query counts

Measured with the `query_counter` fixture on `GET /api/project-tasks/tasks`, one request, as an administrator.

| Rows on page | Statements before | Statements after |
|---|---|---|
| 5 | 13 | 13 |
| 50 | 13 | 13 |

The count is constant with row count. The 13 statements include authentication, permission and row-scope lookups, the page count, the page of tasks, and the batched summary queries (submission mode, assignee, deliverable, link). They do not grow with rows.

The indexes do not change the number of statements, so before and after are equal. They help when the tables are large.

## Indexes

Alembic revision `c2a7f4e9d1b3` (down from `b3e9a1c7d2f4`):

- `ix_task_project_id` on `task(project_id)`
- `ix_task_status` on `task(status)`
- `ix_task_due_date` on `task(due_date)`
- `ix_task_assignment_user_id` on `task_assignment(user_id)`

The existing `ix_task_workspace_id` stays. Downgrade was run and passes; `alembic check` reports no new operations.

## Eager loading

The list query selects the task entity only. Summaries are fetched in batched queries keyed by the page's task ids, so no per-row lazy loads occur. No relationship is accessed per row in the list path.

## Not done

- Link titles are still fetched by a separate batched query inside the summary builder, not joined into the list query.
- Latency was not recorded in this run.
