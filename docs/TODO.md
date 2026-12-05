# TODO

Open items found while working on the payroll sprint. Newest items go at the bottom.

1. **Ledger of state movements.** Record every state change in one audit trail: task status (approved, closed, carried over), payroll period (OPEN, LOCKED, IN_REVIEW, APPROVED, PAID), payroll run and payslip approval, DTR adjustments, and override changes. Each entry needs the actor, the time, the previous and next state, and the reason. Today only task workflow transitions are logged (`log_workflow_transition`). Payroll transitions are not.
2. ~~**Backfill closed tasks.**~~ Done: `pdemo-task-04` is `closed`.
3. ~~**Decide the `done` tasks.**~~ Done: migration `20261207_done_tasks_to_approved` moved Areglo, Poster, and Reel 1 to `approved`.
4. **Tests for closing and carry-over.** Add tests showing that payslip approval closes every task on the run, including tasks not checked, and that carry-over returns a task to `approved`.
5. **October periods.** Create the October 16 to 31 period. Reconcile the legacy draft entry on the October 1 to 15 period so it can lock.
6. **Finance role.** No Finance role exists, so the mark-paid checks in Task 6 cannot run as written.
7. **Migration drift.** `alembic check` reports drift between the models and the migrated schema (Task 1).
8. **Scheduled lock.** Confirm the 15th and 30th end-of-day trigger in the company timezone.
9. ~~**Docs.**~~ Done for the user guides (HRIS, payroll, projects, task types, workflows). Awaiting approval.
10. **Drawer check.** Confirm in the browser that the drawer fields are disabled for payroll-locked tasks. The change is in code only.
11. **Workflow data.** Existing databases still have the old `Done` workflow state. The seed adds `Closed` but does not remove `Done`.
