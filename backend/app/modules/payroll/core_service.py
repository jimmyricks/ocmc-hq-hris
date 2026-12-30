"""Transactional payroll run lifecycle for DTR and approved task pay."""

from __future__ import annotations

import json
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.framework.models.auth import User
from app.modules.collaboration_audit.services import (
    AuditLogService,
    NotificationService,
)
from app.modules.payroll.attention import PayrollAttentionService
from app.modules.payroll.calculations import calculate_payroll
from app.modules.payroll.models import (
    DtrAdjustment,
    PayrollPeriod,
    PayrollRun,
    PayrollRunLine,
    PayrollSettings,
    PayrollRunTask,
    Payslip,
    PayslipLine,
    TimePunch,
)
from app.modules.project_tasks.models import (
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskSubmission,
)
from app.modules.project_tasks.queries import parent_task_ids_with_subtasks_select
from app.application.services.workflows.workflow_ledger_service import log_workflow_transition

PERIOD_TRANSITIONS = {
    "OPEN": {"LOCKED"},
    "LOCKED": {"IN_REVIEW"},
    "IN_REVIEW": {"APPROVED"},
    "APPROVED": {"PAID"},
    "PAID": set(),
}


def _new_id() -> str:
    return str(uuid4())


def transition(period: PayrollPeriod, target: str, actor_id: str | None) -> None:
    if target not in PERIOD_TRANSITIONS.get(period.status, set()):
        raise ConflictError(f"Illegal payroll period transition: {period.status} -> {target}")
    period.status = target
    period.last_modified_by = actor_id


async def log_period_transition(
    db: AsyncSession,
    period: PayrollPeriod,
    previous_status: str,
    target: str,
    actor_id: str | None,
    extra_new_values: dict[str, Any] | None = None,
) -> None:
    """Audit and ledger a payroll-period state change in the open transaction."""
    await log_workflow_transition(
        entity_type="payroll_period",
        record_id=period.id,
        previous_state=previous_status,
        next_state=target,
        action=target.lower(),
        changed_by=actor_id,
        db=db,
    )
    new_values = {"status": target}
    if extra_new_values:
        new_values.update(extra_new_values)
    await AuditLogService.log_event(
        db,
        entity="payroll_period",
        record_id=period.id,
        action="update",
        actor_id=actor_id,
        old_values={"status": previous_status},
        new_values=new_values,
    )


class PayrollCoreService:
    @staticmethod
    async def _resolve_task_payees(
        db: AsyncSession, tasks: list[Task]
    ) -> dict[str, str]:
        """Resolve one deterministic payee for every approved task.

        The approved submission that carries the pay snapshot wins, even when its
        assignment has since been deactivated. Legacy approved tasks without an
        approved submission fall back to their first active assignment in
        ``idx``/``id`` order.
        """
        task_ids = [task.id for task in tasks]
        if not task_ids:
            return {}

        submission_rows = (
            await db.execute(
                select(
                    TaskAssignment.task_id,
                    TaskAssignment.user_id,
                    TaskSubmission.submitted_by,
                    TaskSubmission.approved_amount,
                )
                .join(
                    TaskSubmission,
                    TaskSubmission.task_assignment_id == TaskAssignment.id,
                )
                .where(
                    TaskAssignment.task_id.in_(task_ids),
                    TaskSubmission.status == "approved",
                )
                .order_by(
                    TaskAssignment.task_id,
                    TaskSubmission.submitted_at.desc().nullslast(),
                    TaskSubmission.version.desc().nullslast(),
                    TaskSubmission.id.asc(),
                )
            )
        ).all()
        submissions_by_task: dict[str, list[Any]] = {}
        for row in submission_rows:
            submissions_by_task.setdefault(row.task_id, []).append(row)

        payees: dict[str, str] = {}
        for task in tasks:
            rows = submissions_by_task.get(task.id, [])
            if not rows:
                continue
            chosen = next(
                (
                    row
                    for row in rows
                    if row.approved_amount is not None
                    and row.approved_amount == task.pay_amount
                ),
                rows[0],
            )
            payee_id = chosen.user_id or chosen.submitted_by
            if payee_id:
                payees[task.id] = payee_id

        legacy_task_ids = [task.id for task in tasks if task.id not in payees]
        if legacy_task_ids:
            assignment_rows = (
                await db.execute(
                    select(TaskAssignment.task_id, TaskAssignment.user_id)
                    .where(
                        TaskAssignment.task_id.in_(legacy_task_ids),
                        TaskAssignment.is_active.is_(True),
                    )
                    .order_by(
                        TaskAssignment.task_id,
                        TaskAssignment.idx.asc(),
                        TaskAssignment.id.asc(),
                    )
                )
            ).all()
            for task_id, user_id in assignment_rows:
                if task_id not in payees and user_id:
                    payees[task_id] = user_id
        return payees

    @staticmethod
    async def _calculation_settings(db: AsyncSession) -> dict[str, Any]:
        config = await db.scalar(select(PayrollSettings).order_by(PayrollSettings.id).limit(1))
        return {
            "shift_start": time.fromisoformat(config.shift_start) if config else time(9),
            "shift_end": time.fromisoformat(config.shift_end) if config else time(18),
            "grace_minutes": config.grace_minutes if config else 0,
            "overtime_multiplier": Decimal(str(config.overtime_multiplier if config else "1.25")),
            "timezone_name": settings.PAYROLL_TIMEZONE,
            "work_week": tuple(int(day) for day in (config.work_week if config else "0,1,2,3,4,5").split(",")),
        }

    @staticmethod
    async def lock_period(
        db: AsyncSession, period_id: str, actor_id: str | None
    ) -> list[PayrollRun]:
        period = await db.scalar(
            select(PayrollPeriod).where(PayrollPeriod.id == period_id).with_for_update()
        )
        if not period:
            raise NotFoundError("Payroll Period", period_id)
        if period.status == "IN_REVIEW":
            return list((await db.scalars(
                select(PayrollRun).where(PayrollRun.payroll_period_id == period_id)
            )).all())
        if period.status != "OPEN":
            raise ConflictError(f"Payroll period cannot be locked from {period.status}")
        if not period.start_date or not period.end_date:
            raise ConflictError("Payroll period has an invalid date range")

        now = datetime.now(timezone.utc)
        local_tz = ZoneInfo(settings.PAYROLL_TIMEZONE)
        period_start = datetime.combine(period.start_date, time.min, tzinfo=local_tz)
        period_end = datetime.combine(period.end_date + timedelta(days=1), time.min, tzinfo=local_tz)
        try:
            previous_status = period.status
            transition(period, "LOCKED", actor_id)
            period.locked_at = now
            period.locked_by = actor_id
            await log_period_transition(
                db, period, previous_status, "LOCKED", actor_id,
                {"locked_at": now.isoformat()},
            )
            await db.flush()

            eligible_tasks = list(
                (
                    await db.scalars(
                        select(Task)
                        .where(
                            Task.payroll_period_id.is_(None),
                            Task.status == "approved",
                            Task.id.not_in(
                                PayrollAttentionService.active_payroll_run_task_ids_select()
                            ),
                            Task.id.not_in(parent_task_ids_with_subtasks_select()),
                            Task.approved_at.is_not(None),
                            Task.approved_at >= period_start,
                            Task.approved_at < period_end,
                            Task.approved_at <= now,
                            Task.pay_amount.is_not(None),
                        )
                        .order_by(Task.approved_at.asc(), Task.id.asc())
                        .with_for_update()
                    )
                ).all()
            )
            payee_by_task = await PayrollCoreService._resolve_task_payees(
                db, eligible_tasks
            )
            eligible_by_employee: dict[str, list[Task]] = {}
            for task in eligible_tasks:
                employee_id = payee_by_task.get(task.id)
                if not employee_id:
                    continue
                employee = await db.get(User, employee_id)
                if not employee:
                    continue
                eligible_by_employee.setdefault(employee_id, []).append(task)

            employees = list((await db.scalars(
                select(User).where(
                    User.is_active.is_(True),
                    User.is_monthly.is_(True),
                )
            )).all())
            missing_rates = [
                employee.id for employee in employees
                if employee.base_rate is None or Decimal(str(employee.base_rate)) <= 0
            ]
            if missing_rates:
                raise ConflictError(
                    "Set a valid monthly base rate for each full-time employee before locking payroll"
                )
            employee_by_id = {employee.id: employee for employee in employees}
            for employee_id in eligible_by_employee:
                if employee_id not in employee_by_id:
                    employee = await db.get(User, employee_id)
                    if employee and employee.is_active:
                        employee_by_id[employee_id] = employee

            if not employee_by_id:
                raise ConflictError("There is no payroll to generate for this period")

            runs: list[PayrollRun] = []
            for employee_id, employee in employee_by_id.items():
                run = PayrollRun(
                    id=_new_id(),
                    payroll_period_id=period.id,
                    employee_id=employee_id,
                    is_monthly=employee.is_monthly,
                    is_task_based=employee.is_task_based,
                    base_rate_snapshot=employee.base_rate,
                    rate_divisor_snapshot=employee.rate_divisor,
                    hours_per_day_snapshot=employee.hours_per_day,
                    status="DRAFT",
                    dtr_status="PENDING" if employee.is_monthly else "N/A",
                    created_by=actor_id,
                    last_modified_by=actor_id,
                )
                db.add(run)
                runs.append(run)
                await db.flush()

                tasks = eligible_by_employee.get(employee_id, [])
                for task in tasks:
                    db.add(PayrollRunTask(payroll_run_id=run.id, task_id=task.id, included=False))
                await PayrollCoreService._recompute(db, run, period, employee, include_tasks=False)

            previous_status = period.status
            transition(period, "IN_REVIEW", actor_id)
            await log_period_transition(db, period, previous_status, "IN_REVIEW", actor_id)

            project_ids = {
                task.project_id
                for tasks in eligible_by_employee.values()
                for task in tasks
                if task.project_id
            }
            if project_ids:
                reviewer_ids = set(
                    (
                        await db.scalars(
                            select(ProjectMember.user_id).where(
                                ProjectMember.project_id.in_(project_ids),
                                ProjectMember.role == "manager",
                                ProjectMember.is_active.is_(True),
                            )
                        )
                    ).all()
                )
                reviewer_ids.update(
                    (
                        await db.scalars(
                            select(Project.manager_id).where(
                                Project.id.in_(project_ids),
                                Project.manager_id.is_not(None),
                            )
                        )
                    ).all()
                )
                reviewer_ids.discard(actor_id)
                period_label = period.label or f"{period.start_date} – {period.end_date}"
                for reviewer_id in reviewer_ids:
                    await NotificationService.create_notification(
                        db,
                        user_id=reviewer_id,
                        reference_entity="payroll_period",
                        reference_id=period.id,
                        type="payroll_review",
                        message=(
                            f"Payroll period “{period_label}” is ready. "
                            "Review the tasks pending inclusion."
                        ),
                        actor_id=actor_id or "system",
                    )

            await db.commit()
            return runs
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def _inputs(db: AsyncSession, run: PayrollRun, period: PayrollPeriod):
        employee = await db.get(User, run.employee_id)
        if not employee:
            raise NotFoundError("Employee", run.employee_id)
        punches = (await db.scalars(
            select(TimePunch).where(
                TimePunch.employee_id == employee.id,
                TimePunch.work_date >= period.start_date,
                TimePunch.work_date <= period.end_date,
            ).order_by(TimePunch.work_date, TimePunch.punch_in)
        )).all()
        adjustments = (await db.scalars(
            select(DtrAdjustment).where(
                DtrAdjustment.payroll_period_id == period.id,
                DtrAdjustment.employee_id == employee.id,
            )
        )).all()
        task_rows = (await db.execute(
            select(Task, PayrollRunTask.included)
            .join(PayrollRunTask, PayrollRunTask.task_id == Task.id)
            .where(PayrollRunTask.payroll_run_id == run.id)
        )).all()
        run_lines = (await db.scalars(
            select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run.id)
        )).all()
        task_inputs = [
            {"id": task.id, "amount": task.pay_amount, "description": task.title}
            for task, included in task_rows if included
        ]
        overrides = [
            {
                "id": line.id, "line_type": line.line_type, "amount": line.amount,
                "description": line.description, "override_reason": line.override_reason,
            }
            for line in run_lines if line.source == "override"
        ]
        computed = calculate_payroll(
            is_monthly=run.is_monthly,
            base_rate=run.base_rate_snapshot,
            rate_divisor=run.rate_divisor_snapshot,
            hours_per_day=run.hours_per_day_snapshot,
            start_date=period.start_date,
            end_date=period.end_date,
            punches=[
                {"work_date": p.work_date, "punch_in": p.punch_in, "punch_out": p.punch_out}
                for p in punches
            ],
            adjustments=[
                {"work_date": a.work_date, "adjustment_type": a.adjustment_type, "minutes": a.minutes, "reason": a.reason, "id": a.id, "punch_in_override": a.punch_in_override, "punch_out_override": a.punch_out_override}
                for a in adjustments
            ],
            tasks=task_inputs,
            overrides=overrides,
            **(await PayrollCoreService._calculation_settings(db)),
        )
        return employee, punches, adjustments, task_rows, computed

    @staticmethod
    async def _recompute(
        db: AsyncSession, run: PayrollRun, period: PayrollPeriod, employee: User,
        *, include_tasks: bool = True,
    ):
        existing = list((await db.scalars(
            select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run.id)
        )).all())
        override_lines = [line for line in existing if line.source == "override"]
        if not include_tasks:
            task_rows = []
            adjustments = []
            punches = (await db.scalars(select(TimePunch).where(
                TimePunch.employee_id == employee.id,
                TimePunch.work_date >= period.start_date,
                TimePunch.work_date <= period.end_date,
            ))).all()
            adjustments = (await db.scalars(select(DtrAdjustment).where(
                DtrAdjustment.payroll_period_id == period.id,
                DtrAdjustment.employee_id == employee.id,
            ))).all()
        else:
            _, punches, adjustments, task_rows, _ = await PayrollCoreService._inputs(db, run, period)
        included = [
            {"id": task.id, "amount": task.pay_amount, "description": task.title}
            for task, flag in task_rows if flag
        ]
        computed = calculate_payroll(
            is_monthly=run.is_monthly,
            base_rate=run.base_rate_snapshot,
            rate_divisor=run.rate_divisor_snapshot,
            hours_per_day=run.hours_per_day_snapshot,
            start_date=period.start_date,
            end_date=period.end_date,
            punches=[{"work_date": p.work_date, "punch_in": p.punch_in, "punch_out": p.punch_out} for p in punches],
            adjustments=[{"work_date": a.work_date, "adjustment_type": a.adjustment_type, "minutes": a.minutes, "reason": a.reason, "id": a.id, "punch_in_override": a.punch_in_override, "punch_out_override": a.punch_out_override} for a in adjustments],
            tasks=included,
            overrides=[{"id": x.id, "line_type": x.line_type, "amount": x.amount, "description": x.description, "override_reason": x.override_reason} for x in override_lines],
            **(await PayrollCoreService._calculation_settings(db)),
        )
        for line in existing:
            if line.source != "override":
                await db.delete(line)
        await db.flush()
        for line in computed.lines:
            if line["source"] == "override":
                continue
            db.add(PayrollRunLine(
                id=_new_id(), payroll_run_id=run.id,
                line_type=line["line_type"], source=line["source"],
                description=line["description"], amount=line["amount"],
                reference_type=line["reference_type"], reference_id=line["reference_id"],
                created_by=run.last_modified_by,
            ))
        await db.flush()
        return computed

    @staticmethod
    async def get_run(db: AsyncSession, run_id: str):
        run = await db.get(PayrollRun, run_id)
        if not run:
            raise NotFoundError("Payroll Run", run_id)
        period = await db.get(PayrollPeriod, run.payroll_period_id)
        employee, punches, adjustments, tasks, computed = await PayrollCoreService._inputs(db, run, period)
        return run, period, employee, punches, adjustments, tasks, computed

    @staticmethod
    async def _get_run_for_update(db: AsyncSession, run_id: str):
        run = await db.get(PayrollRun, run_id)
        if not run:
            raise NotFoundError("Payroll Run", run_id)
        period = await db.scalar(
            select(PayrollPeriod)
            .where(PayrollPeriod.id == run.payroll_period_id)
            .with_for_update()
        )
        if not period:
            raise NotFoundError("Payroll Period", run.payroll_period_id)
        locked_run = await db.scalar(
            select(PayrollRun).where(PayrollRun.id == run_id).with_for_update()
        )
        if not locked_run:
            raise NotFoundError("Payroll Run", run_id)
        return await PayrollCoreService.get_run(db, locked_run.id)

    @staticmethod
    async def add_dtr_adjustment(db: AsyncSession, run_id: str, actor_id: str, data: dict):
        run, period, employee, *_ = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        if not run.is_monthly:
            raise ConflictError("Runs without monthly pay do not have DTR adjustments")
        if run.dtr_status == "APPROVED":
            raise ConflictError("Approved DTRs are read-only")
        if not period.start_date <= data["work_date"] <= period.end_date:
            raise BadRequestError("DTR adjustments must fall inside the payroll period")
        reason = (data.get("reason") or "").strip()
        if len(reason) < 3:
            raise BadRequestError("DTR adjustments require a reason")
        if data["adjustment_type"] in {"add_minutes", "deduct_minutes"} and not data.get("minutes"):
            raise BadRequestError("This DTR adjustment requires a positive minute value")
        punch_in = punch_out = None
        if data["adjustment_type"] == "set_punch":
            local_tz = ZoneInfo(settings.PAYROLL_TIMEZONE)
            punch_in, punch_out = (
                None if value is None else value if value.tzinfo else value.replace(tzinfo=local_tz)
                for value in (data.get("punch_in"), data.get("punch_out"))
            )
            if not punch_in or not punch_out or punch_out <= punch_in:
                raise BadRequestError("Set punch needs an in time and a later out time")
            if {punch_in.astimezone(local_tz).date(), punch_out.astimezone(local_tz).date()} != {data["work_date"]}:
                raise BadRequestError("Set punch times must fall on the work date")
        adjustment = DtrAdjustment(
            id=_new_id(), payroll_period_id=period.id, employee_id=employee.id,
            work_date=data["work_date"], adjustment_type=data["adjustment_type"],
            minutes=data.get("minutes"), punch_in_override=punch_in, punch_out_override=punch_out,
            reason=reason, created_by=actor_id,
        )
        db.add(adjustment)
        run.last_modified_by = actor_id
        await PayrollCoreService._recompute(db, run, period, employee)
        await db.commit()
        return adjustment

    @staticmethod
    async def set_tasks(db: AsyncSession, run_id: str, actor_id: str, updates: list[dict]):
        run, period, employee, *_ = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        now = datetime.now(timezone.utc)
        for update in updates:
            link = await db.get(PayrollRunTask, (run.id, update["task_id"]))
            if not link:
                raise NotFoundError("Payroll Run Task", update["task_id"])
            link.included = bool(update["included"])
            link.included_by = actor_id
            link.included_at = now
            link.inclusion_reason = (update.get("reason") or "").strip() or None
        run.last_modified_by = actor_id
        await PayrollCoreService._recompute(db, run, period, employee)
        await db.commit()

    @staticmethod
    async def add_override(db: AsyncSession, run_id: str, actor_id: str, data: dict):
        run, period, employee, *_ = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        description = (data.get("description") or "").strip()
        reason = (data.get("reason") or "").strip()
        if len(description) < 2 or len(reason) < 3:
            raise BadRequestError("Overrides require a description and reason")
        line = PayrollRunLine(
            id=_new_id(), payroll_run_id=run.id, line_type=data["line_type"],
            source="override", description=description,
            amount=Decimal(str(data["amount"])), override_reason=reason,
            created_by=actor_id,
        )
        db.add(line)
        run.last_modified_by = actor_id
        await PayrollCoreService._recompute(db, run, period, employee)
        await db.commit()
        return line

    @staticmethod
    async def update_override(db: AsyncSession, run_id: str, line_id: str, actor_id: str, data: dict):
        run, period, employee, *_ = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        line = await db.get(PayrollRunLine, line_id)
        if not line or line.payroll_run_id != run.id or line.source != "override":
            raise NotFoundError("Override Line", line_id)
        description = (data.get("description") or "").strip()
        reason = (data.get("reason") or "").strip()
        if len(description) < 2 or len(reason) < 3:
            raise BadRequestError("Overrides require a description and reason")
        line.description = description
        line.amount = Decimal(str(data["amount"]))
        line.override_reason = reason
        run.last_modified_by = actor_id
        await PayrollCoreService._recompute(db, run, period, employee)
        await db.commit()
        return line

    @staticmethod
    async def approve_dtr(
        db: AsyncSession, run_id: str, actor_id: str,
        acknowledge: bool, acknowledgement_reason: str | None,
    ):
        run, period, employee, _, _, _, computed = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        if not run.is_monthly:
            raise ConflictError("Runs without monthly pay do not have DTR approval")
        if run.dtr_status == "APPROVED":
            raise ConflictError("DTR has already been approved")
        if computed.anomalies and not acknowledge:
            raise ConflictError("Acknowledge open-punch anomalies before approving DTR")
        if computed.anomalies and len((acknowledgement_reason or "").strip()) < 3:
            raise BadRequestError("A reason is required when acknowledging anomalies")
        if computed.anomalies:
            run.anomaly_acknowledged_by = actor_id
            run.anomaly_acknowledged_at = datetime.now(timezone.utc)
            run.anomaly_acknowledgement_reason = acknowledgement_reason.strip()
        run.dtr_status = "APPROVED"
        run.dtr_approved_by = actor_id
        run.dtr_approved_at = datetime.now(timezone.utc)
        run.last_modified_by = actor_id
        await db.commit()

    @staticmethod
    async def approve_run(db: AsyncSession, run_id: str, actor_id: str):
        run, period, employee, _, adjustments, task_rows, computed = await PayrollCoreService._get_run_for_update(db, run_id)
        PayrollCoreService._ensure_draft(run, period)
        run_previous_status = run.status
        if run.is_monthly and run.dtr_status != "APPROVED":
            raise ConflictError("Approve DTR before approving the payslip")
        unreviewed_tasks = await db.scalar(
            select(func.count()).select_from(PayrollRunTask).where(
                PayrollRunTask.payroll_run_id == run.id,
                *PayrollAttentionService.unreviewed_task_inclusion_conditions(),
            )
        )
        if unreviewed_tasks:
            raise ConflictError("Review each eligible task and provide a reason before approving the payslip")
        if any(line.source == "override" and not (line.override_reason or "").strip()
               for line in (await db.scalars(select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run.id))).all()):
            raise ConflictError("Every override requires a reason")
        computed = await PayrollCoreService._recompute(db, run, period, employee)
        calculation_settings = await PayrollCoreService._calculation_settings(db)
        snapshot = {
            "payroll_period_id": period.id,
            "period_start": period.start_date.isoformat(),
            "period_end": period.end_date.isoformat(),
            "pay_date": period.pay_date.isoformat() if period.pay_date else None,
            "locked_at": period.locked_at.isoformat() if period.locked_at else None,
            "is_monthly": run.is_monthly,
            "is_task_based": run.is_task_based,
            "base_rate": str(run.base_rate_snapshot) if run.base_rate_snapshot is not None else None,
            "rate_divisor": run.rate_divisor_snapshot,
            "hours_per_day": str(run.hours_per_day_snapshot),
            "daily_rate": str(computed.rates["daily_rate"]),
            "hourly_rate": str(computed.rates["hourly_rate"]),
            "shift_start": calculation_settings["shift_start"].isoformat(),
            "shift_end": calculation_settings["shift_end"].isoformat(),
            "grace_minutes": calculation_settings["grace_minutes"],
            "overtime_multiplier": str(calculation_settings["overtime_multiplier"]),
            "timezone": calculation_settings["timezone_name"],
            "work_week": list(calculation_settings["work_week"]),
            "daily_summary": computed.dtr_daily,
            "adjustment_ids": [a.id for a in adjustments],
            "dtr_adjustments": [
                {
                    "id": adjustment.id,
                    "work_date": adjustment.work_date.isoformat(),
                    "adjustment_type": adjustment.adjustment_type,
                    "minutes": adjustment.minutes,
                    "reason": adjustment.reason,
                }
                for adjustment in adjustments
            ],
            "included_tasks": [
                {"id": task.id, "amount": str(task.pay_amount)}
                for task, included in task_rows if included
            ],
        }
        payslip = Payslip(
            id=_new_id(), payroll_run_id=run.id, employee_id=employee.id,
            payroll_period_id=period.id, snapshot=snapshot,
            gross_pay=computed.gross_pay, total_deductions=computed.total_deductions,
            net_pay=computed.net_pay, created_by=actor_id,
        )
        db.add(payslip)
        await db.flush()
        await AuditLogService.log_event(
            db,
            entity="payslip",
            record_id=payslip.id,
            action="create",
            actor_id=actor_id,
            new_values={
                "payroll_run_id": run.id,
                "payroll_period_id": period.id,
                "employee_id": employee.id,
                "gross_pay": payslip.gross_pay,
                "total_deductions": payslip.total_deductions,
                "net_pay": payslip.net_pay,
            },
        )
        draft_lines = (await db.scalars(select(PayrollRunLine).where(
            PayrollRunLine.payroll_run_id == run.id
        ))).all()
        for line in draft_lines:
            db.add(PayslipLine(
                id=_new_id(), payslip_id=payslip.id, line_type=line.line_type,
                source=line.source, description=line.description, amount=line.amount,
                reference_type=line.reference_type, reference_id=line.reference_id,
                created_by=actor_id,
            ))
        for task, included in task_rows:
            if included:
                task.payslip_id = payslip.id
            task.payroll_period_id = period.id
            previous_status = task.status
            task.status = "closed"
            task.last_modified_by = actor_id
            if previous_status != "closed":
                await log_workflow_transition(
                    entity_type="task",
                    record_id=task.id,
                    previous_state=previous_status,
                    next_state="closed",
                    action="close",
                    changed_by=actor_id,
                    db=db,
                    triggered_by_entity_type="payroll_run",
                    triggered_by_record_id=run.id,
                    notes="Closed automatically on payslip approval",
                )
                await AuditLogService.log_event(
                    db,
                    entity="task",
                    record_id=task.id,
                    action="update",
                    actor_id=actor_id,
                    old_values={"status": previous_status},
                    new_values={"status": "closed"},
                )
        approved_at = datetime.now(timezone.utc)
        run.status = "APPROVED"
        run.approved_by = actor_id
        run.approved_at = approved_at
        run.last_modified_by = actor_id
        await AuditLogService.log_event(
            db,
            entity="payroll_run",
            record_id=run.id,
            action="update",
            actor_id=actor_id,
            old_values={"status": run_previous_status},
            new_values={
                "status": "APPROVED",
                "approved_at": approved_at.isoformat(),
                "payslip_id": payslip.id,
            },
        )
        await db.commit()
        return payslip

    @staticmethod
    async def rerun_period(db: AsyncSession, period_id: str, actor_id: str | None) -> dict[str, int]:
        """Re-sweep an in-review period: attach newly approved tasks, create
        runs for employees who have none yet, and recompute every run that is
        not yet approved. Approved runs are immutable and left untouched."""
        period = await db.scalar(
            select(PayrollPeriod).where(PayrollPeriod.id == period_id).with_for_update()
        )
        if not period:
            raise NotFoundError("Payroll Period", period_id)
        if period.status != "IN_REVIEW":
            raise ConflictError(
                f"Payroll period cannot be rerun from {period.status}; only periods in review can be rerun"
            )
        if not period.start_date or not period.end_date:
            raise ConflictError("Payroll period has an invalid date range")

        now = datetime.now(timezone.utc)
        local_tz = ZoneInfo(settings.PAYROLL_TIMEZONE)
        period_start = datetime.combine(period.start_date, time.min, tzinfo=local_tz)
        period_end = datetime.combine(period.end_date + timedelta(days=1), time.min, tzinfo=local_tz)

        try:
            runs = list((await db.scalars(
                select(PayrollRun).where(PayrollRun.payroll_period_id == period.id).with_for_update()
            )).all())
            run_by_employee = {run.employee_id: run for run in runs}

            stats = {"new_runs": 0, "new_tasks": 0, "recomputed_runs": 0}

            # Sweep approved tasks in the period window that no run carries yet.
            eligible_tasks = list(
                (
                    await db.scalars(
                        select(Task)
                        .where(
                            Task.payroll_period_id.is_(None),
                            Task.status == "approved",
                            Task.id.not_in(
                                PayrollAttentionService.active_payroll_run_task_ids_select()
                            ),
                            Task.id.not_in(parent_task_ids_with_subtasks_select()),
                            Task.approved_at.is_not(None),
                            Task.approved_at >= period_start,
                            Task.approved_at < period_end,
                            Task.approved_at <= now,
                            Task.pay_amount.is_not(None),
                        )
                        .order_by(Task.approved_at.asc(), Task.id.asc())
                        .with_for_update()
                    )
                ).all()
            )
            payee_by_task = await PayrollCoreService._resolve_task_payees(db, eligible_tasks)

            async def ensure_run(employee: User) -> PayrollRun:
                run = run_by_employee.get(employee.id)
                if run is not None:
                    return run
                run = PayrollRun(
                    id=_new_id(),
                    payroll_period_id=period.id,
                    employee_id=employee.id,
                    is_monthly=employee.is_monthly,
                    is_task_based=employee.is_task_based,
                    base_rate_snapshot=employee.base_rate,
                    rate_divisor_snapshot=employee.rate_divisor,
                    hours_per_day_snapshot=employee.hours_per_day,
                    status="DRAFT",
                    dtr_status="PENDING" if employee.is_monthly else "N/A",
                    created_by=actor_id,
                    last_modified_by=actor_id,
                )
                db.add(run)
                await db.flush()
                run_by_employee[employee.id] = run
                stats["new_runs"] += 1
                return run

            for task in eligible_tasks:
                employee_id = payee_by_task.get(task.id)
                if not employee_id:
                    continue
                employee = await db.get(User, employee_id)
                if not employee or not employee.is_active:
                    continue
                existing_run = run_by_employee.get(employee_id)
                if existing_run is not None and existing_run.status == "APPROVED":
                    continue
                run = await ensure_run(employee)
                db.add(PayrollRunTask(payroll_run_id=run.id, task_id=task.id, included=False))
                stats["new_tasks"] += 1

            # Employees who became monthly actives after the lock still need a
            # run so their DTR can be reviewed, even when they have no tasks.
            monthly_employees = list((await db.scalars(
                select(User).where(
                    User.is_active.is_(True),
                    User.is_monthly.is_(True),
                )
            )).all())
            for employee in monthly_employees:
                if employee.id in run_by_employee:
                    continue
                if employee.base_rate is None or Decimal(str(employee.base_rate)) <= 0:
                    continue
                await ensure_run(employee)

            await db.flush()

            for run in run_by_employee.values():
                if run.status == "APPROVED":
                    continue
                employee = await db.get(User, run.employee_id)
                if not employee:
                    continue
                await PayrollCoreService._recompute(db, run, period, employee)
                stats["recomputed_runs"] += 1

            await AuditLogService.log_event(
                db,
                entity="payroll_period",
                record_id=period.id,
                action="rerun",
                actor_id=actor_id,
                new_values={key: str(value) for key, value in stats.items()},
            )
            await db.commit()
            return stats
        except Exception:
            await db.rollback()
            raise

    @staticmethod
    async def approve_period(db: AsyncSession, period_id: str, actor_id: str):
        period = await db.scalar(select(PayrollPeriod).where(
            PayrollPeriod.id == period_id
        ).with_for_update())
        if not period:
            raise NotFoundError("Payroll Period", period_id)
        runs = (await db.scalars(select(PayrollRun).where(
            PayrollRun.payroll_period_id == period.id
        ))).all()
        if not runs:
            raise ConflictError("There are no employee payroll runs to approve")
        if any(run.status != "APPROVED" for run in runs):
            raise ConflictError("Approve every employee payslip before approving the period")
        if any(run.is_monthly and run.dtr_status != "APPROVED" for run in runs):
            raise ConflictError("Resolve and approve each full-time DTR before approving the period")
        previous_status = period.status
        transition(period, "APPROVED", actor_id)
        approved_at = datetime.now(timezone.utc)
        period.approved_by = actor_id
        period.approved_at = approved_at
        await log_period_transition(
            db, period, previous_status, "APPROVED", actor_id,
            {"approved_at": approved_at.isoformat()},
        )
        await db.commit()
        return period

    @staticmethod
    async def mark_paid(db: AsyncSession, period_id: str, actor_id: str):
        period = await db.get(PayrollPeriod, period_id, with_for_update=True)
        if not period:
            raise NotFoundError("Payroll Period", period_id)
        run_count = await db.scalar(
            select(func.count()).select_from(PayrollRun).where(
                PayrollRun.payroll_period_id == period.id
            )
        )
        if not run_count:
            raise ConflictError("There are no payroll runs to mark paid")
        unapproved_runs = await db.scalar(
            select(func.count()).select_from(PayrollRun).where(
                PayrollRun.payroll_period_id == period.id,
                PayrollRun.status != "APPROVED",
            )
        )
        if unapproved_runs:
            raise ConflictError("All employee payslips must be approved before payment")
        old_status = period.status
        transition(period, "PAID", actor_id)
        paid_at = datetime.now(timezone.utc)
        period.paid_by = actor_id
        period.paid_at = paid_at
        await log_period_transition(
            db, period, old_status, "PAID", actor_id,
            {"paid_at": paid_at.isoformat()},
        )
        await db.commit()
        return period

    @staticmethod
    async def carry_over(db: AsyncSession, run_id: str, task_id: str, actor_id: str, reason: str):
        run, period, *_ = await PayrollCoreService._get_run_for_update(db, run_id)
        if not run or run.status != "APPROVED":
            raise ConflictError("Carry-over is available after the payslip is approved")
        link = await db.get(PayrollRunTask, (run_id, task_id))
        task = await db.get(Task, task_id)
        if not link or not task or link.included:
            raise ConflictError("Only excluded locked tasks can be carried over")
        if link.carried_over_at or task.payroll_period_id != run.payroll_period_id:
            raise ConflictError("This task has already been released from the period")
        reason = reason.strip()
        if len(reason) < 3:
            raise BadRequestError("A carry-over reason is required")
        carried_over_at = datetime.now(timezone.utc)
        link.carried_over_by = actor_id
        link.carried_over_at = carried_over_at
        link.carry_over_reason = reason
        previous_status = task.status
        previous_period_id = task.payroll_period_id
        task.payroll_period_id = None
        task.status = "approved"
        task.last_modified_by = actor_id
        await log_workflow_transition(
            entity_type="task",
            record_id=task.id,
            previous_state=previous_status,
            next_state="approved",
            action="carry_over",
            changed_by=actor_id,
            db=db,
            triggered_by_entity_type="payroll_run",
            triggered_by_record_id=run.id,
            notes=reason,
        )
        await AuditLogService.log_event(
            db,
            entity="task",
            record_id=task.id,
            action="update",
            actor_id=actor_id,
            old_values={
                "status": previous_status,
                "payroll_period_id": previous_period_id,
            },
            new_values={
                "status": "approved",
                "payroll_period_id": None,
                "carry_over_reason": reason,
                "carried_over_at": carried_over_at.isoformat(),
            },
        )
        await AuditLogService.log_event(
            db,
            entity="payroll_run_task",
            record_id=task.id,
            action="update",
            actor_id=actor_id,
            old_values={"payroll_run_id": run.id, "carried_over_at": None},
            new_values={
                "payroll_run_id": run.id,
                "carried_over_at": carried_over_at.isoformat(),
                "carry_over_reason": reason,
            },
        )
        await db.commit()

    @staticmethod
    def _ensure_draft(run: PayrollRun, period: PayrollPeriod):
        if run.status == "APPROVED" or period.status != "IN_REVIEW":
            raise ConflictError("Approved or closed payroll runs are immutable")
