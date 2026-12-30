"""Scheduled payroll period creation."""

from __future__ import annotations

import logging
from calendar import monthrange
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.exceptions import ConflictError
from app.core.framework.models.auth import Role, User, user_roles
from app.core.roles import RoleCode
from app.modules.collaboration_audit.models import Notification
from app.modules.collaboration_audit.services import NotificationService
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


async def _payroll_reviewer_ids(db) -> list[str]:
    """Active supervisors (project managers) and HR users who review payroll."""
    return list((await db.scalars(
        select(User.id)
        .join(user_roles, user_roles.c.user_id == User.id)
        .join(Role, Role.id == user_roles.c.role_id)
        .where(
            User.is_active.is_(True),
            Role.code.in_([RoleCode.PROJECT_MANAGER, RoleCode.HR]),
        )
        .distinct()
    )).all())


async def create_scheduled_payroll_periods(run_date: date | None = None) -> int:
    """Create due periods idempotently and notify reviewers; HR still reviews and generates entries."""
    run_date = run_date or datetime.now(PAYROLL_TIMEZONE).date()
    due_periods = payroll_periods_due_for_creation(run_date)
    if not due_periods:
        return 0

    created = []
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
                created.append(await PayrollService.create_payroll_period(
                    db,
                    actor,
                    {**dates, "is_auto_generated": True},
                ))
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
        if created:
            reviewer_ids = await _payroll_reviewer_ids(db)
            for record in created:
                for user_id in reviewer_ids:
                    await NotificationService.create_notification(
                        db,
                        user_id=user_id,
                        reference_entity="payroll_period",
                        reference_id=record.id,
                        type="payroll_period_created",
                        message=f"{record.label} was created and is ready for review.",
                        actor_id="system",
                        dedupe_key=f"payroll_period_created:{record.id}:{user_id}",
                    )
            await db.commit()
    return len(created)


async def send_payroll_closing_reminders(run_date: date | None = None) -> int:
    """Tell every active user the day before a payroll period closes. Idempotent per user and period."""
    today = run_date or datetime.now(PAYROLL_TIMEZONE).date()
    closing = payroll_periods_due_for_creation(today + timedelta(days=1))
    if not closing:
        return 0

    sent = 0
    async with async_session_maker() as db:
        user_ids = list((await db.scalars(select(User.id).where(User.is_active.is_(True)))).all())
        for dates in closing:
            end = dates["end_date"]
            period_id = await db.scalar(
                select(PayrollPeriod.id).where(
                    PayrollPeriod.start_date == dates["start_date"],
                    PayrollPeriod.end_date == end,
                )
            )
            keys = {user_id: f"payroll_period_closing:{end.isoformat()}:{user_id}" for user_id in user_ids}
            already_sent = set((await db.scalars(
                select(Notification.dedupe_key).where(Notification.dedupe_key.in_(keys.values()))
            )).all())
            label = f"{dates['start_date']:%b %d} – {end:%b %d, %Y}"
            for user_id in user_ids:
                if keys[user_id] in already_sent:
                    continue
                await NotificationService.create_notification(
                    db,
                    user_id=user_id,
                    reference_entity="payroll_period",
                    reference_id=period_id,
                    type="payroll_period_closing",
                    message=f"Payroll period {label} closes tomorrow.",
                    actor_id="system",
                    dedupe_key=keys[user_id],
                )
                sent += 1
        await db.commit()
    return sent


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
