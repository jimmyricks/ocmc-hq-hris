"""Scheduled payroll period creation."""

from __future__ import annotations

import logging
from calendar import monthrange
from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.exceptions import ConflictError
from app.modules.payroll.models import PayrollPeriod
from app.modules.payroll.services import PayrollService
from app.modules.payroll.core_service import PayrollCoreService

logger = logging.getLogger(__name__)
PAYROLL_TIMEZONE = ZoneInfo(settings.PAYROLL_TIMEZONE)


def payroll_periods_due_for_creation(run_date: date) -> list[dict[str, date]]:
    """Return the periods that close on a given date: the 14th and the last day of the month."""
    last_day = monthrange(run_date.year, run_date.month)[1]
    first, second = PayrollService.bi_monthly_periods(run_date.year, run_date.month)
    periods: list[dict[str, date]] = []
    if run_date.day == 14:
        periods.append(first)
    if run_date.day == last_day:
        periods.append(second)
    return periods


async def create_scheduled_payroll_periods() -> int:
    """Create due periods idempotently; HR still reviews and generates entries."""
    run_date = datetime.now(PAYROLL_TIMEZONE).date()
    due_periods = payroll_periods_due_for_creation(run_date)
    if not due_periods:
        return 0

    created_count = 0
    actor = SimpleNamespace(id=None)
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
            except IntegrityError:
                await db.rollback()
                exists = await db.scalar(
                    select(PayrollPeriod.id).where(
                        PayrollPeriod.start_date == dates["start_date"],
                        PayrollPeriod.end_date == dates["end_date"],
                    )
                )
                if not exists:
                    raise
                logger.info(
                    "Skipped concurrently created payroll period %s to %s",
                    dates["start_date"],
                    dates["end_date"],
                )
    return created_count


async def lock_due_payroll_periods() -> int:
    """Lock periods at the end of their final day in the company timezone."""
    now_local = datetime.now(PAYROLL_TIMEZONE)
    async with async_session_maker() as db:
        due_periods = list((await db.scalars(
            select(PayrollPeriod).where(
                PayrollPeriod.status == "OPEN",
                PayrollPeriod.end_date <= now_local.date(),
            )
        )).all())
        locked = 0
        for period in due_periods:
            is_period_end = period.end_date == now_local.date()
            is_lock_time = now_local.hour == 23 and now_local.minute >= 59
            if is_period_end and not is_lock_time:
                continue
            try:
                await PayrollCoreService.lock_period(db, period.id, None)
                locked += 1
            except ConflictError:
                logger.info("Skipped payroll period already transitioned: %s", period.id)
        return locked
