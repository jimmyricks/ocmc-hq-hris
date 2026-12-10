---
date_created: 2026-12-09
date_modified: 2026-12-09
title: User Journey — Project Management
description: Browser-tested tracker of all Project Management module actions and API results
---

# User Journey — Project Management

Tested 2026-12-09 in the browser as `admin` (Dev Admin, superuser),
`employee.bahandi.1` (Lorenz), against the local dev servers. Test project:
"Website Redesign — Test Journey" (`10cdc84e-99c2-44c0-aced-9494d8b6d5ce`,
workspace: Bahandi Entertainment).

## Project lifecycle

| # | Action | Where | Result | API notes |
| --- | --- | --- | --- | --- |
| 1 | Create project | Sidebar → Add Project | Pass | `POST /api/project-tasks/projects` → 201. Form fields: workspace, type (Album/EP, Event, General), name, project manager, color, start/end date, continuous flag, description. Redirects to `/project/{id}` on success. |
| 2 | Edit project settings | Project page → More Project Actions → Configure Project | Pass | `PATCH /api/project-tasks/projects/{id}`. Same fields as create plus optional Team selector (workspace teams; none exist in test data). Verified `project_type` changed `general` → `event` in DB. |
| 3 | Close project | More Project Actions → Close Project | Pass | JS `confirm()` dialog ("destructive action") → `POST .../close`. `project.status` → `closed`. No reopen action found in UI. |

## Team / membership

| # | Action | Where | Result | API notes |
| --- | --- | --- | --- | --- |
| 4 | Add member (role: Member) | More Project Actions → Add Member | Pass | `POST /api/project-tasks/projects/{id}/members`. Dialog has user search, user picker, Project Role (`Member` / `Manager`). |
| 5 | Add member (role: Manager = supervisor) | Same dialog | Pass | Member list shows "Company-wide user · Project manager". Project creation also requires a Project Manager (set to Kenneth/supervisor.bahandi). Multiple managers allowed. |
| 6 | Remove member | Members dialog → Remove | Pass | `DELETE`/`PATCH` member endpoint; "Member removed" toast; list updates immediately. |

## Tasks

| # | Action | Where | Result | API notes |
| --- | --- | --- | --- | --- |
| 7 | Add task | Project page → Add Task | Pass | Side panel form: title, description, task type (Reel, Poster, Caption, Pitch Deck, other), priority (Urgent/High/Medium/Low), due date, assignee. `POST` task endpoint → row appears as `To Do`. |
| 8 | Assign task to member | Task form → Assigned To | Pass, with prerequisite | Assignee picker is filtered twice: project members (`GET /api/workspaces/directory?project_id=`) AND task-type eligibility (`GET /api/project-tasks/eligibility`, backed by `user_task_rate.is_assigned`). Shows "No members found." until the employee has a rate for that task type — rates are set on `/employees` (HRIS). |
| 9 | Start task (To Do → In Progress) | Task detail → state dropdown | Pass | Workflow transition; toast "Start". |
| 10 | Submit work for review | Task detail → Submit for Review (assignee only) | Pass | Opens Submit Work dialog: external link (required for link-submission types) + notes → `POST` submission. Task → `For Review`, "Locked for review". Disabled for non-assignees (verified as admin). |
| 11 | Approve / Request Changes / Reject | Task detail → state dropdown (reviewer) | Pass (Approve verified) | Review Submission dialog: decision + remarks (required for reject/revision). `POST` approve endpoint → task `Approved`. Revise → `In Progress`; rejection of a submission also returns the task to `In Progress`. |
| 12 | Edit task fields | Task detail → Details tab → Save Changes | Pass | Title, description, priority, due date, assignee editable; task type locked after approval. "Task saved" toast; verified priority Medium → High persisted. |
| 13 | Comment on task | Task detail → Comments tab | Pass | "Write a comment…" + send button; comment count badge updates ("Comments 1"). |
| 14 | Filter tasks | Project page toolbar | Pass | Search box (title text), Assigned To picker, All Status multi-checkbox (To Do, In Progress, For Review, Approved, Closed), rows-per-page + pagination. Verified search and status filter exclude/include correctly. |
| 15 | Delete task | Task detail footer → trash icon | Present, not exercised | Two-click confirm ("Click again to confirm"). Not run — project was closed first. |
| 16 | View deliverable link | Task row "Link" column / detail panel | Pass | Submitted external link renders as clickable link in table and detail. |

## Cross-module prerequisite discovered

Task assignment is gated on payroll eligibility: an employee must have a
`user_task_rate` row (`is_assigned = true`) for the task's type. Set via
`/employees` → Edit employee → Task-based pay + task type rate. With zero
rates in the DB, every assignee search returns "No members found." — this is
expected behavior, not a bug, but it is a hard prerequisite for the whole
task workflow.

## Issues / observations

- `POST /api/project-tasks/projects` returned `422 Field required` (empty
  field) during earlier manual testing — reproduced only when the request body
  is missing/malformed; the UI's create flow works correctly. Error responses
  were improved 2026-12-09: body-level errors now report `field: "body"` with
  explicit messages, non-body params keep their location prefix (e.g.
  `query.page`), and `details.path` names the endpoint. The typed API client's
  `unwrap` now appends formatted field errors to the thrown message, matching
  `apiJSON` — previously apiClient callers showed only "Validation error".
- Error toasts were invisible while a modal `<dialog>` was open (the toaster
  suppresses popovers during modal). Fixed 2026-12-09: `toast.error` now routes
  to a `dialogError` store rendered as an `alert` banner inside
  `Dialog.Content`, cleared on close or next success — covers all 12 dialog
  surfaces (project form, members, task submit/review, employees, payroll…).
- Sidebar project list, "All Tasks" (`/project/all`), Planner, and dashboard
  task widgets were not exercised in this pass.
