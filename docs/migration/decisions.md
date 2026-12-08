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
