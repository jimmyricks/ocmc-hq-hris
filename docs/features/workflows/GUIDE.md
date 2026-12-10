---
date_created: 2026-11-25
date_modified: 2026-12-10
title: Workflow Builder
description: Client-facing guide to the visual workflow editor in OCMC HQ
---

# Workflows

Workflows decide which steps a task goes through and which actions people can
take at each step. Only system administrators can change them.

## What the standard task flow looks like

The usual path is **To Do → In Progress → For Review → Approved → Closed**:

- **Start** moves a task from To Do to In Progress. A task can only start
  once it has an active assignee and a due date; until then the Start action
  is hidden and the move is rejected.
- **Submit** moves it from In Progress to For Review.
- **Approve** moves it from For Review to Approved; **Revise** sends it back
  to In Progress so the employee can submit an updated version.
- **Close** moves it from Approved to Closed. Only automated payroll can
  close a task: when a payroll period is approved, its locked tasks close
  automatically. No user can close a task manually.

Approved tasks are eligible for pay.

## Change a workflow

1. Open **Admin config → Workflows** and choose a workflow to change, or
   create one.
2. Add or rename steps and choose which step new tasks begin in.
3. Connect the steps and give each connection an action label, such as
   **Start**, **Submit for Review**, or **Approve**.
4. Choose which kinds of users may take each action.
5. Save the workflow and, when appropriate, make it the default for new work.

Employees and supervisors see only the actions available to them at the
task's current step. Changing a workflow can affect the steps available on
tasks, so coordinate changes with the people who use it.

**Status today:** administrators can create, edit, activate, and set default
workflows. The standard task flow is available. Custom workflows may have
different steps and actions, so the buttons shown on a task can vary.
