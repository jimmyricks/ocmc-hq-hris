"""Scheduled payroll period creation."""

from __future__ import annotations

import logging
from calendar import monthrange
from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.core.database import async_session_maker
from app.core.exceptions import ConflictError
from app.modules.payroll.models import PayrollPeriod
from app.modules.payroll.services import PayrollService

logger = logging.getLogger(__name__)
PAYROLL_TIMEZONE = ZoneInfo("Asia/Manila")


def payroll_periods_due_for_creation(run_date: date) -> list[dict[str, date]]:
    """Return the half-month periods scheduled for creation on a given date."""
    last_day = monthrange(run_date.year, run_date.month)[1]
    periods: list[dict[str, date]] = []

    if run_date.day == min(29, last_day - 1):
        periods.append(PayrollService.bi_monthly_periods(run_date.year, run_date.month)[1])

    if run_date.day == last_day:
        next_month = date(
            run_date.year + (run_date.month == 12),
            run_date.month % 12 + 1,
            1,
        )
        periods.append(
            PayrollService.bi_monthly_periods(next_month.year, next_month.month)[0]
        )

    return periods


async def create_scheduled_payroll_periods() -> int:
    """Create due periods idempotently; HR still reviews and generates entries."""
    run_date = datetime.now(PAYROLL_TIMEZONE).date()
    due_periods = payroll_periods_due_for_creation(run_date)
    if not due_periods:
        return 0

    created_count = 0
    actor = SimpleNamespace(id="system")
    async with async_session_maker() as db:
        for dates in due_periods:
            exists = await db.scalar(
                select(PayrollPeriod.id).where(
                    PayrollPeriod.start_date == dates["start_date"],
                    PayrollPeriod.end_date == dates["end_date"],
                )
            )
            if exists:
                continue
            try:
                await PayrollService.create_payroll_period(
                    db,
                    actor,
                    {**dates, "is_auto_generated": True},
                )
                created_count += 1
            except ConflictError:
                logger.info(
                    "Skipped overlapping scheduled payroll period %s to %s",
                    dates["start_date"],
                    dates["end_date"],
                )
    return created_count
