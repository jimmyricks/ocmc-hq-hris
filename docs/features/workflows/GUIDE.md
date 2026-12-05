---
date_created: 2026-11-25
date_modified: 2026-11-26
title: Workflow Builder
description: Client-facing guide to the visual workflow editor in OCMC HQ
---

# Workflows

Workflows decide which steps a task goes through and which actions people can
take at each step. Only system administrators can change them.

## What the standard task flow looks like

The usual path is **Draft → Pending → For Approval → Approved → Closed**. Approved tasks are eligible for pay. A task moves to Closed when its payslip is approved.
During review, a supervisor can request changes, sending the task to **Needs
Revision** so the employee can submit an updated version. A supervisor can
also reject a submission and return it to Pending.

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
