---
date_created: 2026-12-09
date_modified: 2026-12-09
title: Basic User Journey — Tracker Index
description: Browser-tested tracker of every user action per module, with API verification notes
---

# Basic User Journey

Tracker of every action a signed-in user can perform in the browser, verified
one by one against the running app (frontend `localhost:5173`, backend
`localhost:8005`). Each file covers one module and lists the actions exercised,
whether the underlying API call succeeded, and any issues found.

## How to read the files

- **Pass** — the UI action completed and the API call succeeded (success toast
  or confirmed state change).
- **Blocked/Failed** — the action errored or the API rejected the request.
- Notes record prerequisites discovered along the way (e.g. task assignment
  requires an employee task rate).

## Modules

| Module | File | Status |
| --- | --- | --- |
| Project Management | [`project.md`](project.md) | In progress — core flows verified 2026-12-09 |
| Inventory | `inventory.md` | Not started |
| HRIS | `hris.md` | Not started |
| Payroll | `payroll.md` | Not started |
| Attendance | `attendance.md` | Not started |
| Planner | `planner.md` | Not started |
| Admin / Workspaces | `admin.md` | Not started |
| Auth | `auth.md` | Not started |
