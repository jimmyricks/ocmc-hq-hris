---
date_created: 2026-12-07
date_modified: 2026-12-07
title: project_tasks baseline
description: Query counts and in-process latency for the task list and summaries before the Phase 1 rewrite
---

# project_tasks baseline (Phase 0)

Recorded before any Phase 1 change, so the rewrite has a fixed comparison point.

## Method

- Test: `backend/tests/api/test_project_task_query_budget.py`.
- Database: PostgreSQL scratch database `oc_hq_test`, at migration head.
- Measured through the ASGI test client, so timings exclude network and browser time.
- Query counts come from the `query_counter` fixture (every statement on the engine).
- Rows: 5, then 25 tasks, all assigned to the signed-in administrator.
- One measurement per endpoint and size. Timings are noisy (single run); the query
  counts are exact.

## Results

| Request | 5 rows | 25 rows | Queries (5 and 25) |
| --- | --- | --- | --- |
| `GET /api/entity/task/list` (table load, round trip 1) | 11.9 ms | 12.2 ms | 13 |
| `POST /api/project-tasks/tasks/summaries` (round trip 2) | 12.2 ms | 10.5 ms | 9 |
| `GET /api/project-tasks/tasks` (Phase 1 list with summaries in one response) | 15.0 ms | 11.1 ms | 10 |

Both endpoints have a constant query count. The test asserts this, so a change
that adds one query per row will fail.

## Phase 1 result

The page now uses `GET /api/project-tasks/tasks`, which returns the rows and
summaries together. Before: 13 queries plus 9 for the separate summaries call (22
queries, two round trips). After: 10 queries, one round trip. Both are constant
with row count.

## What this means for Phase 1

- The task table makes two round trips (list, then summaries). The Phase 1 list
  endpoint should return the summary fields in one response. That removes one
  request and the 9 summary queries.
- The 13 list queries include authentication and permission lookups that repeat
  per request. Measure them again after Phase 1.
- Target for Phase 1: no more than one round trip for the table, and the same or
  fewer queries per request than this baseline.

## Related

- Contract tests: `backend/tests/api/test_project_task_contracts.py`.
- Inventory of the JSON behaviors being replaced: `docs/migration/project-tasks-json-inventory.md`.
