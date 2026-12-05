---
date_created: 2026-11-29
date_modified: 2026-12-05
title: Thursday - Workflow Project Board
description: December 10 end-to-end project board with authorized workflow moves
---

# Thursday, December 10, 2026 - Workflow Project Board

**Feature goal:** Supervisors and employees can see project tasks in columns
derived from the active database workflow and use authorized move actions
without bypassing review. This day's backend and UI ship/test together.
Company planner activities belong to Friday's separate feature slice.

## Assignments

- **Product/UX (provisional):** Agree how persisted workflow state order and
  labels appear as board columns. The standard Draft / Pending / For Approval /
  Needs Revision / Approved / Done path is fallback only; configured workspace
  workflows win. Confirm where review notes are required.
- **Backend/API (provisional):** Expose the active workflow's ordered states
  and available actions for project tasks. Route moves through existing
  authorized transitions, reject direct/forbidden status writes, and retain
  audit history and approved-to-Done payroll gating.
- **Frontend/UI (provisional):** Add the board alongside the existing list in
  `/project/[id]`. Fetch states/actions from the API, show task counts and
  readable cards, and provide keyboard-operable move controls. Refresh counts
  and task details after a move; show permission/error feedback. Drag-and-drop
  is stretch only after the accessible move journey works.
- **Integration/review (all lanes):** Exercise supervisor, assignee and
  unauthorized roles with an active custom workflow and the standard fallback
  on safe data. Do not make a generic "Move to Approved" button that bypasses
  submission review.

**End-of-day checkpoint:** In `/project/[id]`, a supervisor moves a task
through an allowed transition and sees its column/count update; an employee
sees only their allowed actions and an invalid move is denied by the server.
Check review/revision and Done transitions plus audit/ledger behavior. Record
UI/API response and test results; if only the API or only the board renders,
mark the board slice blocked.

## Check-in

Owner names, completed work, blockers, decisions, and carryover: _to record_.

[Wednesday](03-wed-eligible-task-assignment.md) | [Week overview](INDEX.md) |
[Friday](05-fri-planner-and-closeout.md)
