"""Payroll scheduled job registration."""

from app.application.services.scheduling.job_registry import job_registry
from app.modules.payroll.jobs import (
    create_scheduled_payroll_periods,
    lock_due_payroll_periods,
)


def register_hooks() -> None:
    job_registry.register(
        "create_payroll_periods",
        create_scheduled_payroll_periods,
        cron_expression="hourly",
        description="Check and create scheduled payroll periods in Manila time",
        enabled=True,
        replace_existing=True,
    )
    job_registry.register(
        "lock_due_payroll_periods",
        lock_due_payroll_periods,
        cron_expression="cron(minute=59)",
        description="Lock payroll periods at the end of their final day",
        enabled=True,
        replace_existing=True,
    )
