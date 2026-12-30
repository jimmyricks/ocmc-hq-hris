"""
Payroll Automation domain services.

Provides shared period and deliverable-pricing helpers for payroll runs.
"""
from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.framework.models.auth import User
from app.core.serialization import record_to_dict
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.payroll.models import (
    PayrollPeriod,
    PayrollRun,
    UserTaskRate,
)
from app.modules.project_tasks.models import TaskType


_CENT = Decimal("0.01")


def _money(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise InvalidOperation
        return amount.quantize(_CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        raise BadRequestError("Payroll rates and amounts must be valid decimals")


class PayrollService:
    """Shared payroll period and task-pricing helpers."""

    @staticmethod
    async def get_setup_status(db: AsyncSession) -> dict[str, int]:
        """Count employee-pay setup gaps for the dashboard onboarding checklist."""
        active_users = User.is_active.is_(True)
        assigned_rate_users = (
            select(UserTaskRate.user_id)
            .join(TaskType, TaskType.id == UserTaskRate.task_type_id)
            .where(
                UserTaskRate.is_assigned.is_(True),
                TaskType.superseded_by.is_(None),
            )
        )

        active_employee_count = await db.scalar(
            select(func.count(User.id)).where(active_users)
        )
        missing_pay_type_count = await db.scalar(
            select(func.count(User.id)).where(
                active_users,
                User.is_monthly.is_(False),
                User.is_task_based.is_(False),
            )
        )
        missing_monthly_base_rate_count = await db.scalar(
            select(func.count(User.id)).where(
                active_users,
                User.is_monthly.is_(True),
                or_(User.base_rate.is_(None), User.base_rate <= 0),
            )
        )
        missing_task_rate_count = await db.scalar(
            select(func.count(User.id)).where(
                active_users,
                User.is_task_based.is_(True),
                User.id.not_in(assigned_rate_users),
            )
        )
        task_type_count = await db.scalar(
            select(func.count(TaskType.id)).where(TaskType.superseded_by.is_(None))
        )

        return {
            "active_employee_count": int(active_employee_count or 0),
            "task_type_count": int(task_type_count or 0),
            "missing_pay_type_count": int(missing_pay_type_count or 0),
            "missing_monthly_base_rate_count": int(
                missing_monthly_base_rate_count or 0
            ),
            "missing_task_rate_count": int(missing_task_rate_count or 0),
        }

    @staticmethod
    async def create_payroll_period(
        db: AsyncSession, user: Any, data: dict[str, Any]
    ) -> PayrollPeriod:
        """Create a payroll period after validating the date range.

        Periods are the 1st–15th and 16th–month-end halves of one month.
        """
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        cutoff = data.get("cutoff")
        period_type = data.get("period_type", "bi_monthly")

        if not start_date or not end_date:
            raise BadRequestError("start_date and end_date are required")
        if period_type != "bi_monthly":
            raise BadRequestError("Payroll periods must use the bi-monthly schedule")
        if cutoff and cutoff != end_date:
            raise BadRequestError("cutoff must match the payroll period end date")
        PayrollService._validate_period_range(start_date, end_date)
        overlap = await db.scalar(
            select(func.count())
            .select_from(PayrollPeriod)
            .where(
                PayrollPeriod.start_date <= end_date,
                PayrollPeriod.end_date >= start_date,
            )
        )
        if overlap:
            raise ConflictError("A payroll period already covers some or all of these dates")

        label = data.get("label")
        if not label:
            label = f"Payroll {start_date} - {end_date}"

        record = PayrollPeriod(
            id=str(uuid4()),
            label=label,
            period_type=period_type,
            start_date=start_date,
            end_date=end_date,
            cutoff=cutoff or end_date,
            status="OPEN",
            pay_date=data.get("pay_date") or end_date,
            is_auto_generated=data.get("is_auto_generated", False),
            created_by=user.id,
            last_modified_by=user.id,
        )
        db.add(record)
        await db.flush()
        await AuditLogService.log_event(
            db,
            entity="payroll_period",
            record_id=record.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def generate_payroll(
        db: AsyncSession, user: Any, payroll_period_id: str
    ) -> list[PayrollRun]:
        """Compatibility alias that delegates generation to canonical payroll runs."""
        from app.modules.payroll.core_service import PayrollCoreService

        return await PayrollCoreService.lock_period(db, payroll_period_id, user.id)

    @staticmethod
    async def approve_payroll_period(
        db: AsyncSession, user: Any, payroll_period_id: str
    ) -> PayrollPeriod:
        """Compatibility alias for canonical payroll-period approval."""
        from app.modules.payroll.core_service import PayrollCoreService

        return await PayrollCoreService.approve_period(db, payroll_period_id, user.id)

    @staticmethod
    async def resolve_rate(
        db: AsyncSession,
        task_type: TaskType | None,
        user_id: str,
    ) -> Decimal:
        if not task_type:
            raise BadRequestError("Task type is required before approving this work")
        if task_type.unit == "per_hour":
            raise BadRequestError(
                "Hourly task types require captured hours; payroll currently pays "
                "one deliverable per approved submission"
            )
        employee_rate = await db.scalar(
            select(UserTaskRate).where(
                UserTaskRate.task_type_id == task_type.id,
                UserTaskRate.user_id == user_id,
            )
        )
        if employee_rate is None:
            raise BadRequestError(
                "Set up this employee for this task type before approving the work"
            )
        rate_value = employee_rate.rate if employee_rate.rate is not None else task_type.default_rate
        if rate_value is None:
            raise BadRequestError(
                "Set a base rate or employee override for this task type before approving the work"
            )
        rate = _money(rate_value)
        if rate <= 0:
            raise BadRequestError("A positive base or override rate is required")
        return rate

    @staticmethod
    def resolve_snapshot(rate: Any, quantity: Any = Decimal("1.00")) -> tuple[Decimal, Decimal, Decimal]:
        """Validate and calculate the immutable unit snapshot for approved work."""
        applied_rate = _money(rate)
        applied_quantity = _money(quantity)
        if applied_rate <= 0 or applied_quantity != Decimal("1.00"):
            raise BadRequestError(
                "Payroll currently pays one approved deliverable per submission; "
                "the rate must be positive"
            )
        return applied_rate, applied_quantity, _money(applied_rate * applied_quantity)

    @staticmethod
    def bi_monthly_periods(year: int, month: int) -> tuple[dict[str, Any], dict[str, Any]]:
        """Return the 1–14 and 15–month-end periods for a month."""
        _, last_day = monthrange(year, month)
        first = {
            "start_date": date(year, month, 1),
            "end_date": date(year, month, 14),
            "cutoff": date(year, month, 14),
            "pay_date": date(year, month, 15),
        }
        second = {
            "start_date": date(year, month, 15),
            "end_date": date(year, month, last_day),
            "cutoff": date(year, month, last_day),
            "pay_date": date(year, month, last_day),
        }
        return first, second

    @staticmethod
    def _validate_period_range(start_date: date, end_date: date) -> None:
        if start_date > end_date:
            raise BadRequestError("start_date must be on or before end_date")
        first, second = PayrollService.bi_monthly_periods(
            start_date.year, start_date.month
        )
        valid_ranges = {
            (first["start_date"], first["end_date"]),
            (second["start_date"], second["end_date"]),
        }
        if (start_date, end_date) not in valid_ranges:
            raise BadRequestError(
                "Payroll periods must cover days 1–14 or days 15 through month-end"
            )
