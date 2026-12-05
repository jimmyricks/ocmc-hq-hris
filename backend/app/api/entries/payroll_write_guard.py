from app.core.exceptions import ConflictError


LEGACY_PAYROLL_ENTITIES = frozenset(
    {"payroll_entry", "payroll_line_item", "invoice"}
)


def ensure_payroll_history_is_read_only(entity: str) -> None:
    if entity in LEGACY_PAYROLL_ENTITIES:
        raise ConflictError(
            "Legacy payroll records are read-only; use payroll runs and payslips."
        )
