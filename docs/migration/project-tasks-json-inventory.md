---
date_created: 2026-12-06
date_modified: 2026-12-08
title: project_tasks inventory
description: Hidden behaviors in the project_tasks entity declarations and their re-implement or drop decisions
---

# project_tasks entity JSON inventory (plan 0.4)

Each hidden behavior in the `project_tasks` entity JSON files, and the decision for the explicit-module migration.

- **Re-implement**: move the behavior into a Pydantic schema, a service, or a route.
- **Drop**: the behavior is UI-only or unused, so it doesn't need a backend equivalent.

Behavior keys searched across all nine files: `in_list_view`, `required`, `default`, `options`, `readonly`, `hidden`, `link_entity`, `fetch_from`, `list_view_depends_on`, `display_depends_on`, `mandatory_depends_on`, `readonly_depends_on`, `computed_from`, `show_when`, `editable_when`, `required_when`, `filter_by`, `copy_from_parent`, `search_fields`, `in_options_description`, `owner_field`, `title_field`, `workflow`, `is_child_table`, `is_immutable`, `prefill`, `list_view_actions`, `naming`, `field_layout`, `rbac`.

Not present in any `project_tasks` JSON: `fetch_from`, `*_depends_on`, `show_when`, `editable_when`, `required_when`, `filter_by`, `copy_from_parent`, `search_fields`, `in_options_description`, `owner_field`, `workflow`, `is_immutable`, `prefill`, `list_view_actions`, `computed_from`, `hidden`. Nothing to migrate for those.

## Cross-cutting behaviors

| Behavior | Where | Decision | Reason |
|---|---|---|---|
| `rbac` per role | every file | Re-implement (Phase 1.1) | Build the code map from the **seeded matrix**, not the JSON; the two disagree in 21 places (see `phase0-findings.md`). |
| `is_child_table` | assignment, approval, link, member | Re-implement | Becomes an explicit nested or child router, not a runtime flag. |
| `title_field` | all | Drop | Display hint; the frontend chooses the title column. |
| `in_list_view` | most files | Re-implement | Replaced by explicit list-item schemas that list the columns the table needs. This is the cause of the `due_date` bug. |
| `link_entity` | many fields | Re-implement | Becomes a typed foreign key or ID in the schema. |
| `options` (select lists) | task, task_type, project, assignment, submission, approval, member | Re-implement | Become `Literal[...]` or `Enum` types in Pydantic, the single source of truth. |
| `default` | many fields | Re-implement | Pydantic field defaults. Keep identical values; check `task.status` (`pending`) against the seed and tests (`'draft'` vs `'pending'` failures). |
| `required` | many fields | Re-implement | Create schemas require them; update schemas make them optional. |
| `field_layout` | `task_type.json` | Drop | Form layout belongs to the frontend. |
| `naming` | not in these files | Unknown | `services.py` reads `MetaRegistry.get(...).naming`; the value comes from entity loader defaults, not JSON. Find the source before removing it. |

## Per-entity

### task (`task.json`)

| Field | Behavior | Decision |
|---|---|---|
| `project_id` | link, required, `in_list_view` | Re-implement: required on create; in list. |
| `workspace_id` | link, `readonly`, `in_list_view` | Re-implement: server-set from the project. Keep the existing create-path check in `services.py` (about lines 149-151). Exclude from create and update schemas. |
| `task_type_id` | link, required, `in_list_view` | Re-implement. |
| `category_id` | link, optional, `in_list_view` | Re-implement. |
| `title` | required, `in_list_view` | Re-implement. |
| `description` | text | Re-implement (optional). |
| `priority` | select `low/medium/high/urgent`, default `medium`, required, `in_list_view` | Re-implement as `Literal`. |
| `status` | select of 11 values, default `pending`, required, `in_list_view` | Re-implement as `Literal`. Confirm default vs seeded workflow state. |
| `due_date` | datetime, **not** `in_list_view` | Re-implement: include in the list item explicitly. This fixes the bug where the table never received `due_date`. |
| `artist_portal_kind` | select `song/milestone` | Re-implement as `Literal`. Integration field; confirm it's still used. |
| `public_summary` | text | Re-implement (optional). |
| `integration_kind` | select `press_release` | Re-implement as `Literal`. |

### task_submission (`task_submission.json`)

| Field | Behavior | Decision |
|---|---|---|
| `task_assignment_id` | link, required, `in_list_view` | Re-implement. |
| `version` | int, default 1, required, `in_list_view` | Re-implement; server-set on create. |
| `previous_submission_id` | link | Re-implement (optional). |
| `notes` | text | Re-implement. |
| `status` | select, default `draft`, required, `in_list_view` | Re-implement as `Literal`. |
| `submitted_by` | link user, required, `in_list_view` | Server-set from the current user; exclude from create. |
| `submitted_at` | datetime, required | Server-set; exclude from create. |
| `external_link`, `content` | optional | Re-implement. Note: `external_link` is used by the submission flow. |

### task_assignment (`task_assignment.json`, child)

| Field | Behavior | Decision |
|---|---|---|
| `task_id` | link, required, `in_list_view` | Re-implement; comes from the parent route. |
| `idx` | int, default 0 | Server-set. |
| `user_id` | link user, required, `in_list_view` | Re-implement. |
| `assigned_by` | link user, `in_list_view` | Server-set from the current user. |
| `assigned_at`, `unassigned_at` | datetime | Server-set. |
| `is_active` | bool, default true, `in_list_view` | Server-set; the assign and unassign actions change it. |
| `status` | select `active/...`, default `active` | Re-implement as `Literal`; check the `reassigned` value against actions. |

### task_approval (`task_approval.json`, child)

| Field | Behavior | Decision |
|---|---|---|
| `task_submission_id` | link, required | Parent route. |
| `idx` | int, default 0, required | Server-set (`TaskApprovalService.next_approval_index`). |
| `approver_id` | link user, required | Server-set from the current user. |
| `decision` | select, required | Re-implement as `Literal`. |
| `remarks` | text | Re-implement (optional). |
| `decided_at` | datetime, required | Server-set. |

### task_link (`task_link.json`, child)

| Field | Behavior | Decision |
|---|---|---|
| `task_id` | link, required | Parent route. |
| `url` | string, required, `in_list_view` | Re-implement; validate as URL (currently only a required string). |
| `label` | string, `in_list_view` | Re-implement (optional). |

### project (`project.json`)

| Field | Behavior | Decision |
|---|---|---|
| `name` | required, `in_list_view` | Re-implement. |
| `project_type` | select `album_ep/event/general`, default `general` | Re-implement as `Literal`. |
| `workspace_id`, `team_id` | link, `in_list_view` | Re-implement; `workspace_id` server-derived (see `task`). |
| `description` | text | Re-implement. |
| `color`, `icon` | defaults `#3b82f6`, `folder` | Re-implement as defaults. |
| `manager_id` | link user, required | Re-implement. |
| `status` | select `active/archived/closed`, default `active` | Re-implement as `Literal`. |
| `start_date`, `end_date` | date | Re-implement (optional). |
| `is_continuous` | bool, default false | Re-implement as default. |
| `bahandi_artist_id` | integer, **not** `in_list_view` | Re-implement; integration field. |
| `integration_kind` | select `album/photoshoot/other` | Re-implement as `Literal`. |
| `artist_portal_visible` | bool, default false | Re-implement as default. |
| `public_summary` | text | Re-implement (optional). |

### project_member (`project_member.json`, child)

| Field | Behavior | Decision |
|---|---|---|
| `project_id`, `user_id` | links, required | Re-implement. |
| `role` | select `member/...`, default `member` | Re-implement as `Literal`. |
| `joined_at` | datetime | Server-set. |
| `is_active` | bool, default true | Re-implement as default. |

### task_category (`task_category.json`)

| Field | Behavior | Decision |
|---|---|---|
| `name` | required, `in_list_view` | Re-implement. |
| `color`, `icon` | defaults `#64748b`, `clipboard`; not in list | Re-implement as defaults. |

### task_type (`task_type.json`): not in the plan's entity list

| Field | Behavior | Decision |
|---|---|---|
| `name` | required, `in_list_view` | Re-implement. |
| `description` | text | Re-implement. |
| `unit` | select, required, `in_list_view` | Re-implement as `Literal`. |
| `requires_approval` | bool, default true, `in_list_view` | Re-implement as default. |
| `submission_mode` | select `link/text`, default `link`, `in_list_view` | Re-implement as `Literal`. |
| `field_layout` | groups `requires_approval`, `submission_mode` | Drop. |

Decision needed: include `task_type` in Phase 2. It's in this module and used by the table (`taskTypes`). See `phase0-findings.md`.

## Update (2026-12-08): source moved to code

- The nine entity JSON files were already removed. Their declarations now live in `backend/app/modules/project_tasks/catalog.py`, which the old registry still reads until Phase 3.
- Every entity and field in the catalog is covered above. Checked mechanically against `catalog.py`.
- Two catalog keys were not in the original list:
  - `description` (field help text): **drop** from the backend. The frontend owns help text.
  - `rbac`: **done in Phase 1**. Access now comes from `ROLE_ACCESS` in `app/core/permissions.py`.
- Status of the other behaviors in Phase 2: schemas (item 2) replace `required`, `default`, `options`, `link_entity`, and `readonly`. `in_list_view` is replaced by the explicit `TaskListItem` (item 3). `is_child_table` becomes the explicit child routers (item 4).
