"""Payroll scheduled job registration."""

from app.application.services.scheduling.job_registry import job_registry
from app.core.config import settings
from app.modules.payroll.jobs import (
    create_scheduled_payroll_periods,
    lock_due_payroll_periods,
    send_payroll_closing_reminders,
)

NOON_PAYROLL_TIME = f"cron(hour=12,minute=0,timezone={settings.PAYROLL_TIMEZONE})"


def register_hooks() -> None:
    job_registry.register(
        "create_payroll_periods",
        create_scheduled_payroll_periods,
        cron_expression=NOON_PAYROLL_TIME,
        description="Create payroll periods on the 14th and month-end at 12:00 Manila time",
        enabled=True,
        replace_existing=True,
    )
    job_registry.register(
        "send_payroll_closing_reminders",
        send_payroll_closing_reminders,
        cron_expression=NOON_PAYROLL_TIME,
        description="Notify active users one day before a payroll period closes, at 12:00 Manila time",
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
