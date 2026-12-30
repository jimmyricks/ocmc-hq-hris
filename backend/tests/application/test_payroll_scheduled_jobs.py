"""Scheduled payroll period creation and closing reminders."""

from datetime import date
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.services.scheduling.scheduler import SchedulerAppService
from app.core.database import Base
from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.modules.collaboration_audit.models import Notification
from app.modules.payroll import jobs
from app.modules.payroll.models import PayrollPeriod


@pytest_asyncio.fixture(autouse=True)
async def _create_tables(db_engine, monkeypatch):
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    monkeypatch.setattr(jobs, "async_session_maker", async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False))
    yield


async def _user(db, *, role_code: str | None = None, active: bool = True) -> User:
    uid = f"user-{uuid4().hex[:10]}"
    user = User(
        id=uid,
        username=f"u-{uid}",
        email=f"{uid}@example.com",
        full_name="Payroll Person",
        hashed_password="not-used",
        is_active=active,
    )
    if role_code:
        role = await db.scalar(select(Role).where(Role.code == role_code))
        if role is None:
            role = Role(id=f"role-{role_code}", code=role_code, name=role_code.upper())
            db.add(role)
        user.roles.append(role)
    db.add(user)
    await db.commit()
    return user


@pytest.mark.asyncio
async def test_period_created_on_14th_notifies_only_supervisors_and_hr(db_session):
    manager = await _user(db_session, role_code=RoleCode.PROJECT_MANAGER)
    hr = await _user(db_session, role_code=RoleCode.HR)
    employee = await _user(db_session, role_code=RoleCode.EMPLOYEE)

    assert await jobs.create_scheduled_payroll_periods(run_date=date(2026, 12, 14)) == 1
    period = await db_session.scalar(select(PayrollPeriod))
    assert (period.start_date, period.end_date) == (date(2026, 12, 1), date(2026, 12, 14))
    assert period.is_auto_generated is True

    rows = list((await db_session.scalars(select(Notification).where(Notification.type == "payroll_period_created"))).all())
    assert sorted(r.user_id for r in rows) == sorted([manager.id, hr.id])
    assert all(r.reference_id == period.id and r.reference_entity == "payroll_period" for r in rows)
    assert employee.id not in {r.user_id for r in rows}

    assert await jobs.create_scheduled_payroll_periods(run_date=date(2026, 12, 14)) == 0
    assert len(list((await db_session.scalars(select(Notification).where(Notification.type == "payroll_period_created"))).all())) == 2


@pytest.mark.asyncio
async def test_no_period_on_other_days(db_session):
    assert await jobs.create_scheduled_payroll_periods(run_date=date(2026, 12, 20)) == 0
    assert list((await db_session.scalars(select(PayrollPeriod))).all()) == []


@pytest.mark.asyncio
async def test_month_end_period_created_on_last_day(db_session):
    assert await jobs.create_scheduled_payroll_periods(run_date=date(2026, 12, 31)) == 1
    period = await db_session.scalar(select(PayrollPeriod))
    assert (period.start_date, period.end_date) == (date(2026, 12, 15), date(2026, 12, 31))


@pytest.mark.asyncio
async def test_closing_reminder_goes_to_all_active_users_the_day_before(db_session):
    active = [await _user(db_session), await _user(db_session, role_code=RoleCode.EMPLOYEE)]
    await _user(db_session, active=False)

    assert await jobs.send_payroll_closing_reminders(run_date=date(2026, 12, 13)) == 2
    rows = list((await db_session.scalars(select(Notification).where(Notification.type == "payroll_period_closing"))).all())
    assert sorted(r.user_id for r in rows) == sorted(u.id for u in active)
    assert all("Dec 01" in r.message and "closes tomorrow" in r.message for r in rows)

    assert await jobs.send_payroll_closing_reminders(run_date=date(2026, 12, 13)) == 0


@pytest.mark.asyncio
async def test_closing_reminder_for_month_end_and_nothing_on_other_days(db_session):
    await _user(db_session)
    assert await jobs.send_payroll_closing_reminders(run_date=date(2026, 12, 12)) == 0
    assert await jobs.send_payroll_closing_reminders(run_date=date(2026, 12, 30)) == 1


def test_noon_manila_trigger_is_parsed_with_timezone():
    trigger = SchedulerAppService(None)._parse_cron_expression("cron(hour=12,minute=0,timezone=Asia/Manila)")
    assert trigger is not None
    assert str(trigger.timezone) == "Asia/Manila"
