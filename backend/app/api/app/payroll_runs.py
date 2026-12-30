"""Canonical PayrollRun, DTR, and Payslip API."""

from decimal import Decimal
from typing import Literal
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.application.services.avatar_service import avatar_url_for
from app.api.schemas.envelope import DataOnly, ListPage
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.core.framework.models.auth import User
from app.core.config import settings
from app.core.security import CurrentUser, require_authenticated_user
from app.core.serialization import record_to_dict
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.attention import PayrollAttentionService
from app.modules.payroll.models import UserTaskRate
from app.modules.payroll.schemas import (
    PayrollRerunResult,
    DtrAdjustmentRead, DtrBody, FinalBody, FinalLineRead, PayProfile, PayProfileListItem,
    PayrollPeriodRead, PayrollRunDetail, PayrollRunLineRead, PayrollRunLockBody,
    PayrollRunRead, PayrollRunSummary, PayslipListItem, PayslipRead, RunTaskRow, StatusOnly,
)
from app.modules.payroll.models import (
    PayrollPeriod, PayrollRun, PayrollRunLine, PayrollRunTask,
    Payslip, PayslipLine,
)
from app.modules.project_tasks.models import Project, Task
from app.modules.workspaces.services import WorkspaceService

router = APIRouter()


def _hr(user: CurrentUser):
    if not WorkspaceService.is_payroll_admin(user.roles, user.is_superuser):
        raise ForbiddenError("Only HR may manage payroll runs")


def _viewer(user: CurrentUser):
    roles = {str(role).lower() for role in (user.roles or [])}
    if not WorkspaceService.is_payroll_viewer(
        user.roles, user.is_superuser
    ) and "finance" not in roles:
        raise ForbiddenError("Only HR, supervisors, finance, and system administrators may view payroll runs")


def _pay_profile_manager(user: CurrentUser):
    if not WorkspaceService.can_manage_pay_profiles(user.roles, user.is_superuser):
        raise ForbiddenError("Only HR, supervisors, and system administrators can manage pay profiles")


async def _supervised_project_ids(db: AsyncSession, user_id: str) -> set[str]:
    return await PayrollAttentionService.supervised_project_ids(db, user_id)

async def _assert_task_inclusion_scope(
    db: AsyncSession, user: CurrentUser, task_ids: list[str]
) -> None:
    """Supervisors may only review tasks belonging to projects they supervise."""
    supervised = await _supervised_project_ids(db, user.id)
    project_ids = set(
        (
            await db.scalars(
                select(Task.project_id).where(Task.id.in_(task_ids))
            )
        ).all()
    )
    if project_ids - supervised:
        raise ForbiddenError(
            "You can only review tasks in projects you supervise"
        )


class AdjustmentIn(BaseModel):
    work_date: date
    adjustment_type: Literal["add_minutes", "deduct_minutes", "mark_present", "mark_absent", "approve_overtime", "set_punch"]
    minutes: int | None = Field(default=None, ge=1, le=1440)
    punch_in: datetime | None = None
    punch_out: datetime | None = None
    reason: str = Field(min_length=3, max_length=1000)


class DtrApprovalIn(BaseModel):
    acknowledge_anomalies: bool = False
    acknowledgement_reason: str | None = Field(default=None, min_length=3, max_length=1000)


class TaskToggle(BaseModel):
    task_id: str
    included: bool
    reason: str | None = Field(default=None, max_length=1000)


class TasksIn(BaseModel):
    tasks: list[TaskToggle]


class OverrideIn(BaseModel):
    line_type: Literal["earning", "deduction"]
    description: str = Field(min_length=2, max_length=500)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reason: str = Field(min_length=3, max_length=1000)


class CarryOverIn(BaseModel):
    task_id: str
    reason: str = Field(min_length=3, max_length=1000)


class OverrideUpdateIn(BaseModel):
    description: str = Field(min_length=2, max_length=500)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reason: str = Field(min_length=3, max_length=1000)


class EmployeeProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_monthly: bool
    is_task_based: bool
    base_rate: Decimal | None = None
    rate_divisor: int = Field(default=313, ge=1, le=366)
    hours_per_day: Decimal = Field(default=Decimal("8"), gt=0, max_digits=4, decimal_places=2)

    @model_validator(mode="after")
    def validate_base_rate(self):
        if self.base_rate is not None and (
            self.base_rate < 0
            or self.base_rate >= Decimal("10000000000")
            or self.base_rate.as_tuple().exponent < -2
        ):
            raise ValueError("Base rates must fit NUMERIC(12,2)")
        if not self.is_monthly and not self.is_task_based:
            raise ValueError("Choose at least one pay type: monthly, task-based, or both")
        if self.is_monthly and (self.base_rate is None or self.base_rate <= 0):
            raise ValueError("Monthly employees require a positive monthly base rate")
        if not self.is_monthly and self.base_rate is not None:
            raise ValueError("Employees without monthly pay cannot have a base rate")
        return self


@router.get("/my-payslips", response_model=ListPage[PayslipListItem])
async def list_my_payslips(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Payslip, PayrollPeriod)
        .join(PayrollPeriod, PayrollPeriod.id == Payslip.payroll_period_id)
        .where(Payslip.employee_id == user.id, PayrollPeriod.status == "PAID")
    )
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = (
        await db.execute(
            query.order_by(PayrollPeriod.end_date.desc(), Payslip.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    data = []
    for payslip, period in rows:
        lines = (
            await db.scalars(
                select(PayslipLine)
                .where(PayslipLine.payslip_id == payslip.id)
                .order_by(PayslipLine.created_at, PayslipLine.id)
            )
        ).all()
        data.append({
            **record_to_dict(payslip),
            "period_label": period.label,
            "period_start_date": period.start_date,
            "period_end_date": period.end_date,
            "period_pay_date": period.pay_date,
            "period_status": period.status,
            "status": "paid" if period.status == "PAID" else "approved",
            "line_items": [record_to_dict(line) for line in lines],
        })
    return {
        "status": "success",
        "data": data,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.post("/periods/{period_id}/lock", response_model=DataOnly[PayrollRunLockBody])
async def lock_period(period_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    runs = await PayrollCoreService.lock_period(db, period_id, user.id)
    return {"data": {"count": len(runs), "runs": [record_to_dict(run) for run in runs]}}


@router.post("/periods/{period_id}/rerun", response_model=DataOnly[PayrollRerunResult])
async def rerun_period(period_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    stats = await PayrollCoreService.rerun_period(db, period_id, user.id)
    return {"data": stats}


@router.get("/periods/{period_id}/runs", response_model=DataOnly[list[PayrollRunSummary]])
async def list_runs(period_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _viewer(user)
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise NotFoundError("Payroll Period", period_id)
    runs = (await db.scalars(select(PayrollRun).where(PayrollRun.payroll_period_id == period_id))).all()
    result = []
    for run in runs:
        employee = await db.get(User, run.employee_id)
        lines = (await db.scalars(select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run.id))).all()
        net = sum((line.amount if line.line_type == "earning" else -line.amount for line in lines), Decimal("0.00"))
        pending = await db.scalar(select(func.count()).select_from(PayrollRunTask).where(
            PayrollRunTask.payroll_run_id == run.id,
            *PayrollAttentionService.unreviewed_task_inclusion_conditions(),
        ))
        result.append({
            **record_to_dict(run), "employee_name": employee.full_name if employee else run.employee_id,
            "avatar_url": avatar_url_for(employee.avatar_path) if employee else None,
            "tasks_pending_count": pending or 0, "draft_net": str(net),
        })
    return {"data": result}


@router.get("/runs/{run_id}", response_model=DataOnly[PayrollRunDetail])
async def get_run(run_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _viewer(user)
    run, period, employee, _, _, _, result = await PayrollCoreService.get_run(db, run_id)
    return {"data": {
        "run": record_to_dict(run), "period": record_to_dict(period),
        "timezone": settings.PAYROLL_TIMEZONE,
        "employee": {"id": employee.id, "full_name": employee.full_name, "is_monthly": run.is_monthly, "is_task_based": run.is_task_based},
        "summary": {"gross_pay": str(result.gross_pay), "total_deductions": str(result.total_deductions), "net_pay": str(result.net_pay), "anomalies": result.anomalies},
    }}


@router.get("/runs/{run_id}/dtr", response_model=DataOnly[DtrBody])
async def get_dtr(run_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _viewer(user)
    run, _, _, _, _, _, result = await PayrollCoreService.get_run(db, run_id)
    return {"data": {"dtr_status": run.dtr_status, "rows": result.dtr_daily, "anomalies": result.anomalies}}


@router.post("/runs/{run_id}/dtr/adjustments", response_model=DataOnly[DtrAdjustmentRead])
async def add_adjustment(run_id: str, payload: AdjustmentIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    adjustment = await PayrollCoreService.add_dtr_adjustment(db, run_id, user.id, payload.model_dump())
    return {"data": record_to_dict(adjustment)}


@router.post("/runs/{run_id}/dtr/approve", response_model=StatusOnly)
async def approve_dtr(run_id: str, payload: DtrApprovalIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    await PayrollCoreService.approve_dtr(
        db, run_id, user.id, payload.acknowledge_anomalies,
        payload.acknowledgement_reason,
    )
    return {"status": "success"}


@router.get("/runs/{run_id}/tasks", response_model=DataOnly[list[RunTaskRow]])
async def get_tasks(run_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _viewer(user)
    run = await db.get(PayrollRun, run_id)
    if not run:
        raise NotFoundError("Payroll Run", run_id)
    rows = (await db.execute(
        select(Task, PayrollRunTask).join(
            PayrollRunTask, PayrollRunTask.task_id == Task.id
        ).where(PayrollRunTask.payroll_run_id == run_id)
        .order_by(Task.approved_at.asc(), Task.id.asc())
    )).all()
    is_payroll_admin = WorkspaceService.is_payroll_admin(
        user.roles, user.is_superuser
    )
    supervised = (
        set()
        if is_payroll_admin
        else await _supervised_project_ids(db, user.id)
    )
    parent_ids = {task.parent_task_id for task, _ in rows if task.parent_task_id}
    parent_names = {}
    if parent_ids:
        parent_names = dict(
            (
                await db.execute(
                    select(Task.id, Task.title).where(Task.id.in_(parent_ids))
                )
            ).all()
        )
    items = []
    for task, link in rows:
        project = await db.get(Project, task.project_id) if task.project_id else None
        approver = await db.get(User, task.approved_by) if task.approved_by else None
        items.append({"task_id": task.id, "task_name": task.title,
                      "parent_task_id": task.parent_task_id,
                      "parent_task_name": parent_names.get(task.parent_task_id),
                      "project_id": task.project_id,
                      "project_name": project.name if project else None,
                      "reviewable": is_payroll_admin
                      or (task.project_id in supervised),
                      "approved_by": approver.full_name if approver else task.approved_by,
                      "approved_at": task.approved_at, "amount": str(task.pay_amount),
                      "included": link.included, "carried_over": bool(link.carried_over_at),
                      "included_by": link.included_by, "included_at": link.included_at,
                      "inclusion_reason": link.inclusion_reason})
    return {"data": items}


@router.put("/runs/{run_id}/tasks", response_model=StatusOnly)
async def set_tasks(run_id: str, payload: TasksIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    if not WorkspaceService.is_payroll_admin(user.roles, user.is_superuser):
        if not WorkspaceService.is_supervisor(user.roles):
            raise ForbiddenError("Only HR, supervisors, and system administrators can review payroll tasks")
        await _assert_task_inclusion_scope(
            db, user, [row.task_id for row in payload.tasks]
        )
    await PayrollCoreService.set_tasks(db, run_id, user.id, [row.model_dump() for row in payload.tasks])
    return {"status": "success"}


@router.get(
    "/runs/{run_id}/final",
    response_model=DataOnly[FinalBody],
    response_model_exclude_unset=True,
)
async def get_final(run_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _viewer(user)
    run, period, _, _, _, _, result = await PayrollCoreService.get_run(db, run_id)
    payslip = await db.scalar(select(Payslip).where(Payslip.payroll_run_id == run_id))
    lines = (await db.scalars(select(PayslipLine).where(PayslipLine.payslip_id == payslip.id))).all() if payslip else (await db.scalars(select(PayrollRunLine).where(PayrollRunLine.payroll_run_id == run_id))).all()
    return {"data": {
        "run_status": run.status, "period_status": period.status,
        "lines": [record_to_dict(line) for line in lines],
        "gross_pay": str(payslip.gross_pay if payslip else result.gross_pay),
        "total_deductions": str(payslip.total_deductions if payslip else result.total_deductions),
        "net_pay": str(payslip.net_pay if payslip else result.net_pay),
        "payslip": record_to_dict(payslip) if payslip else None,
    }}


@router.post("/runs/{run_id}/lines", response_model=DataOnly[PayrollRunLineRead])
async def add_override(run_id: str, payload: OverrideIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    line = await PayrollCoreService.add_override(db, run_id, user.id, {
        "line_type": payload.line_type, "description": payload.description,
        "amount": payload.amount, "reason": payload.reason,
    })
    return {"data": record_to_dict(line)}


@router.put("/runs/{run_id}/lines/{line_id}", response_model=DataOnly[PayrollRunLineRead])
async def update_override(run_id: str, line_id: str, payload: OverrideUpdateIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    line = await PayrollCoreService.update_override(db, run_id, line_id, user.id, payload.model_dump())
    return {"data": record_to_dict(line)}


@router.post("/runs/{run_id}/approve", response_model=DataOnly[PayslipRead])
async def approve_run(run_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    slip = await PayrollCoreService.approve_run(db, run_id, user.id)
    return {"data": record_to_dict(slip)}


@router.post("/runs/{run_id}/tasks/carry-over", response_model=StatusOnly)
async def carry_over(run_id: str, payload: CarryOverIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _hr(user)
    await PayrollCoreService.carry_over(
        db, run_id, payload.task_id, user.id, payload.reason
    )
    return {"status": "success"}


@router.post("/periods/{period_id}/mark-paid", response_model=DataOnly[PayrollPeriodRead])
async def mark_paid(period_id: str, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    roles = {str(role).lower() for role in (user.roles or [])}
    if not user.is_superuser and not roles.intersection({"finance", "hr", "hr_admin", "administrator"}):
        raise ForbiddenError("Only Finance or HR may mark the period paid")
    period = await PayrollCoreService.mark_paid(db, period_id, user.id)
    return {"data": record_to_dict(period)}


@router.put("/employees/{employee_id}/profile", response_model=DataOnly[PayProfile])
async def update_employee_profile(employee_id: str, payload: EmployeeProfileIn, user: CurrentUser = Depends(require_authenticated_user), db: AsyncSession = Depends(get_db)):
    _pay_profile_manager(user)
    employee = await db.get(User, employee_id)
    if not employee:
        raise NotFoundError("Employee", employee_id)
    old_values = {
        "is_monthly": employee.is_monthly,
        "is_task_based": employee.is_task_based,
        "base_rate": str(employee.base_rate) if employee.base_rate is not None else None,
        "rate_divisor": employee.rate_divisor,
        "hours_per_day": str(employee.hours_per_day),
        "updated_at": employee.updated_at.isoformat() if employee.updated_at else None,
    }
    employee.is_monthly = payload.is_monthly
    employee.is_task_based = payload.is_task_based
    employee.base_rate = payload.base_rate
    employee.rate_divisor = payload.rate_divisor
    employee.hours_per_day = payload.hours_per_day
    employee.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await AuditLogService.log_event(
        db,
        entity="payroll_employee_profile",
        record_id=employee.id,
        action="update",
        actor_id=user.id,
        old_values=old_values,
        new_values={
            "is_monthly": payload.is_monthly,
            "is_task_based": payload.is_task_based,
            "base_rate": str(payload.base_rate) if payload.base_rate is not None else None,
            "rate_divisor": payload.rate_divisor,
            "hours_per_day": str(payload.hours_per_day),
        },
    )
    await db.commit()
    await db.refresh(employee)
    return {"data": _pay_profile(employee)}


def _pay_profile(employee: User) -> dict:
    return {
        "id": employee.id,
        "username": employee.username,
        "email": employee.email,
        "full_name": employee.full_name,
        "is_monthly": employee.is_monthly,
        "is_task_based": employee.is_task_based,
        "base_rate": str(employee.base_rate) if employee.base_rate is not None else None,
        "rate_divisor": employee.rate_divisor,
        "hours_per_day": str(employee.hours_per_day),
        "updated_at": employee.updated_at.isoformat() if employee.updated_at else None,
    }


@router.get("/employees", response_model=ListPage[PayProfileListItem])
async def list_employee_pay_profiles(
    search: str | None = Query(None),
    pay_types: list[str] | None = Query(None),
    task_rates: list[str] | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _pay_profile_manager(user)
    rate_counts = (
        select(UserTaskRate.user_id, func.count(UserTaskRate.id).label("task_rate_count"))
        .group_by(UserTaskRate.user_id)
        .subquery()
    )
    rate_count = func.coalesce(rate_counts.c.task_rate_count, 0)
    query = (
        select(User, rate_count)
        .outerjoin(rate_counts, rate_counts.c.user_id == User.id)
        .where(User.is_active.is_(True))
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            User.full_name.ilike(pattern) | User.username.ilike(pattern) | User.email.ilike(pattern)
        )
    if pay_types:
        pay_conditions = []
        if "monthly" in pay_types:
            pay_conditions.append(User.is_monthly.is_(True))
        if "task_based" in pay_types:
            pay_conditions.append(User.is_task_based.is_(True))
        if pay_conditions:
            query = query.where(or_(*pay_conditions))
    if task_rates:
        rate_conditions = []
        if "set" in task_rates:
            rate_conditions.append(rate_count > 0)
        if "none" in task_rates:
            rate_conditions.append(rate_count == 0)
        if rate_conditions:
            query = query.where(or_(*rate_conditions))
    total = await db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = (
        await db.execute(
            query.order_by(User.updated_at.desc(), User.full_name).offset((page - 1) * page_size).limit(page_size)
        )
    ).all()
    return {
        "status": "success",
        "data": [
            {**_pay_profile(employee), "task_rate_count": int(task_rate_count)}
            for employee, task_rate_count in rows
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }
