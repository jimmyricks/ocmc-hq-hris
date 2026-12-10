---
date_created: 2026-11-25
date_modified: 2026-12-10
title: OCMC HQ — Product Guide
description: Client-facing overview of OCMC HQ and index of per-feature guides, organized like the app sidebar
---

# OCMC HQ — Product Guide

OCMC HQ is one place to coordinate project work, schedules, employee records,
inventory, and payroll. This guide shows where to go; the
[Your Journey Through OCMC HQ](USER_JOURNEY.md) guide explains what happens
from sign-in through completed work and payment in plain language.

## Contents (sidebar order)

The **Who can use it** column describes the usual access. Your administrator
may set narrower access for your company or account. See [Roles & access](ROLES.md).

### Workspace

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Overview | [`overview/GUIDE.md`](overview/GUIDE.md) | Your workload, due dates, projects, and time clock | Everyone who can sign in |
| Planner | [`planner/GUIDE.md`](planner/GUIDE.md) | Shared calendar, activities, recurring schedules, and bookings | Everyone can view; supervisors manage |

### Projects

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| All tasks + each project | [`projects/GUIDE.md`](projects/GUIDE.md) | Projects, assigned work, submissions, and reviews | Supervisors manage; employees work on assigned tasks |
| — reference | [`projects/PROJECT_TYPES.md`](projects/PROJECT_TYPES.md) | What project types mean today | Anyone working with projects |
| — reference | [`projects/TASK_TYPES.md`](projects/TASK_TYPES.md) | How task formats and pay rates work | Employees and payroll staff |

**Tools** is a standalone sidebar item directly below Projects. It opens the
link shortener and QR generator.

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Tools | [`creator-tools/GUIDE.md`](creator-tools/GUIDE.md) | Short links and QR codes | Everyone who can sign in |

### Inventory Management

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Items, Inventory, Purchase Requests | [`inventory-management/GUIDE.md`](inventory-management/GUIDE.md) | Shared item list, stock, requests, and receiving | Administrators and workspace supervisors |

### HRIS

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Dashboard | [`hr-dashboard/GUIDE.md`](hr-dashboard/GUIDE.md) | Payroll totals, recent periods, attendance queues, and directory size | HR administrators |
| Payroll, Task Rates | [`payroll-management/GUIDE.md`](payroll-management/GUIDE.md) | Periods, employee pay runs, DTR, task pay, payslips, payment records | HR administrators and system administrators |
| Attendance review | [`attendance-review/GUIDE.md`](attendance-review/GUIDE.md) | Payroll-period DTR review for monthly employees | HR administrators and system administrators |
| User directory | [`user-directory/GUIDE.md`](user-directory/GUIDE.md) | Searchable employee contact list | HR administrators and system administrators |

### Admin config *(system administrator)*

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Workspaces | [`administration/GUIDE.md`](administration/GUIDE.md) | Company settings and supervisor access | System administrators |
| Audit & ledger | [`administration/GUIDE.md`](administration/GUIDE.md) | Change and money records | System administrators |
| Admin | [`administration/GUIDE.md`](administration/GUIDE.md) | User account list | System administrators |
| Permissions | [`administration/GUIDE.md`](administration/GUIDE.md) | Which roles can see and do things | System administrators |
| Workflows | [`workflows/GUIDE.md`](workflows/GUIDE.md) | Status steps for tasks | System administrators |

### Account menu

| Sidebar item | Guide | Covers | Who can use it |
| ------------ | ----- | ------ | ------ |
| Profile | [`profile/GUIDE.md`](profile/GUIDE.md) | Your details, attendance records, and payslips | Everyone; personal records only |

### Everywhere

| Item | Guide | Covers | Who can use it |
| ---- | ----- | ------ | ------ |
| Assistant chat | [`assistant/GUIDE.md`](assistant/GUIDE.md) | Chat helper shown on signed-in pages | Everyone; experimental |

For the full end-to-end flow, start with [Your Journey](USER_JOURNEY.md).
Technical setup notes for maintainers are in [`UTILS.md`](UTILS.md) and
[`ASSISTANT.md`](ASSISTANT.md).

## Getting in

- Sign in with the account details your administrator provided. In development
  builds only, the sign-in page also offers sample accounts.
- After sign-in, **Overview** is the first page. You need an account to open
  the rest of the workspace.
- The top bar shows where you are, your company when you can switch companies,
  and a light/dark appearance setting.
- The left menu only shows areas your account can access. On a phone, open it
  with the menu button. **Profile** and **Log out** are at the bottom.
- System administrators may switch between their assigned companies or view
  all companies. Regular users only see their permitted company workspace.

## What is ready

The core screens and journeys for projects, attendance, payroll, inventory,
planner scheduling, short links, QR codes, and administration are implemented.
Known limitations: adding or editing users from **Admin → Users** is not
available; assistant project/task tools are experimental; automatic project
structures based on project type are not available; and the HR review screen
for employee attendance correction requests is not connected yet. Attendance
records regular time-in/time-out; overtime pay is approved through payroll DTR
adjustments rather than a separate overtime time clock. Payroll records a
payment after it has happened elsewhere; it does not transfer money.

See [current status by feature](USER_JOURNEY.md#current-status-at-a-glance).
