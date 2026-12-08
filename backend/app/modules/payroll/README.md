# Payroll module

Payroll policy and workflow are documented in `docs/payroll.md` — that file is
the single source of truth. In short: semi-monthly periods move through
`OPEN → LOCKED → IN_REVIEW → APPROVED → PAID`; each employee gets a
`PayrollRun` whose approved `Payslip` stores an immutable snapshot of rates,
DTR summary, adjustments, and included task amounts. Legacy per-entry payroll
(`payroll_entry`, `payroll_line_item`, `invoice`) was removed.
