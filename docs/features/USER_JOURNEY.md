---
date_created: 2026-11-26
date_modified: 2026-12-10
title: Your Journey Through OCMC HQ
description: A plain-language guide to what each person does in OCMC HQ and what the system does next
---

# Your Journey Through OCMC HQ

OCMC HQ brings project work, schedules, attendance, inventory, and payroll
together. What you can see and do depends on your job and the company workspace
you have been given access to.

## Getting started

1. Sign in with the username and password provided by your administrator.
2. The **Overview** page opens with your work, upcoming deadlines, project
   activity, and today's time clock.
3. Use the left menu to open the areas available to you. If you belong to more
   than one company, choose the correct company at the top before working.
4. Open **Profile** from the account menu to check your account details,
   attendance records, or payslips. Your account details are read-only.

**What to expect:** pages and actions are limited by your access. If an area is
missing or an action is unavailable, contact your supervisor or administrator.

## If you are completing work

1. Check **Overview** or **Projects → All tasks** for work assigned to you.
   You can search, filter by status, and open a task for details.
2. Read the task description and due date. Use the comments area to ask
   questions or share updates with the project team.
3. If the task is in **To Do**, choose **Start** first. Complete the work
   outside the site, then open the task and choose the available
   submit action.
4. Follow the task's instructions: some tasks ask you to paste in finished
   text; others ask for a link to your finished file.
5. A project lead reviews the work. If changes are requested, read their note,
   update the work, and submit another version. If approved, the task moves
   toward completion and its approved amount can be included in payroll.
6. Check **Profile → My Payslips** for approved payslips and whether
   payment has been recorded.

**What to expect:** a new task may need to be started before you can submit
it. The available buttons depend on its current stage and your access. You
can only submit a task assigned to you. Uploading files directly to OCMC HQ
is not part of this flow; use the link or pasted-text format shown on the
task.

**Status today:** task lists, comments, submissions, review decisions,
revision history, and payroll payslips are implemented. The task type decides
whether you submit a link or text.

## If you supervise a team

1. Choose the right company workspace.
2. Create a project with a name, project type, manager, optional team, dates,
   and description. Add project members if they need access to its work.
3. Create tasks inside the project. Choose the task type, priority, due date,
   and assignee.
4. Use **Planner** to schedule lessons, recordings, events, plans, and
   resource bookings. Recurring schedules can be set up for supported activity
   types.
5. Review submitted work from the task. Approve it, reject it, or request
   changes; include a note when rejecting or asking for another version.
6. Use the Overview and project task list to keep track of work in progress.

**What to expect:** only project members can be assigned to a project's work.
Supervisors manage projects and schedules in their assigned workspaces.
Project type labels help describe the work, but do not automatically build a
song pipeline, event checklist, or repeating task list.

**Status today:** project setup, membership, task assignment, review, and
planner scheduling are implemented. Automatic type-specific project
structures are not.

## If you handle HR or payroll

1. Start at **HRIS → Dashboard** to review payroll totals, recent periods,
   attendance queues, and the employee directory count.
2. Set up the shared task types, then assign each employee the task types and
   positive rates they may use. Approval snapshots the applicable amount so
   later rate changes do not rewrite approved work.
3. Open the relevant pay period. Periods run from the 1st through the 14th,
   then from the 15th through the end of the month.
4. Lock the period, then open each employee pay run. Review DTR for monthly
   employees, choose the approved tasks to include, and check final pay.
5. Add a documented override when necessary, approve DTR, approve the task
   decisions, and approve the employee payslip.
6. After every payslip is approved, approve the period. When payment has been
   made outside the app, mark the period paid.
7. Employees can then see the payslip and payment status under
   **Profile → My Payslips**.
8. For attendance, open the payroll period and review each monthly employee's
   **DTR** tab. Correct missing or mistaken times, acknowledge open punches
   with a reason, and approve DTR before payslip approval. Employee correction
   requests can be submitted, but the visible HR correction-review screen is
   not connected yet.

**What to expect:** payroll records attendance, fixed task pay, overrides, and
payment state. It does not send money and does not yet calculate statutory
contributions, tax, leave, holidays, loans, or 13th-month pay.

**Status today:** payroll period locking, DTR review, task inclusion,
documented overrides, payslip snapshots, payment recording, and attendance
review are implemented. The HRIS Dashboard provides read-only rollups and
links to the detailed payroll, attendance, and directory pages. HR review of
employee correction requests is a known UI gap.

## If you administer the system

Use **Admin config** to manage company workspaces, supervisor access, planner
resources, record visibility, role permissions, audit history, and task
workflows. The **Admin → Users** list can show and delete accounts, but its
Add User and Edit controls are not connected to working forms yet; use the
established account-provisioning process instead.

**Status today:** workspace settings, permissions, workflow configuration,
and audit views are available. Creating or editing a user from the Users page
is not available yet.

## Other tools

- **Planner** brings tasks and scheduled activities into a calendar.
- **Tools** creates short links and downloadable QR codes.
- **Inventory Management** tracks shared stock and purchase requests. A
  supervisor submits a request; an administrator approves it and confirms
  received goods.
- **Assistant chat** appears on signed-in pages. It is experimental while its
  project and task tools are being repaired.

## Current status at a glance

| Area | Current status |
| --- | --- |
| Sign-in, workspace selection, Overview, Profile | Working |
| HRIS Dashboard | Working for HR role; read-only payroll, attendance, and directory summary |
| Projects, tasks, comments, assignment, submission, and review | Working |
| Planner activities, recurring schedules, and resource bookings | Working |
| Attendance time-in/out and payroll DTR review | Working for regular daily records; correction-review UI is not connected; overtime is approved only through payroll DTR adjustments |
| Payroll, task rates, payslips, and payment recording | Working for approved task deliverables, DTR, and overrides; payment itself happens outside the app |
| Inventory items, stock, purchase requests, and receipts | Working; inventory is shared across workspaces |
| Short links and QR codes | Working |
| Workspace administration, permissions, audit, and workflows | Working for administrators |
| Add or edit user from the Admin Users page | Not available yet |
| Assistant project/task actions | Experimental; verify changes in the normal pages |
| Automatic project structures based on project type | Not available yet |

The feature guides linked from the [Product Guide](PLATFORM_GUIDE.md) explain
each area in more detail. This status describes what the current screens and
services provide; it is not a promise that every workspace has been configured
or that an external service is connected.
