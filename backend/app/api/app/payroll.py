"""Payroll period/profile routes and read-only legacy history endpoints.

Canonical run and payslip mutations are implemented in ``payroll_runs``.
"""
from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal
from uuid import uuid4

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.app.attendance import (
    approve_employee_period_attendance,
    list_employee_period_attendance,
    list_period_attendance_employees,
    review_correction,
)
from app.api.dependencies import get_db, get_rbac_service
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.avatar_service import avatar_url_for
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.framework.models.auth import User
from app.api.dependencies import require_permission
from app.modules.payroll.schemas import (
    DeletedRef,
    HrPayrollSummary,
    PeriodOverviewRow,
    PeriodsOverviewPage,
    RateOptions,
    PayrollTaskTypeListItem,
    UserTaskRateRead,
    PayrollGenerateActionResponse,
    PayrollPeriodActionResponse,
    PayrollPeriodRead,
    PayrollSettingsRead,
    PayrollSettingsSaved,
    PayrollSettingsUpdate,
    PayrollSetupStatus,
    PayrollTaskTypeCatalogPage,
)
from app.api.schemas.envelope import DataEnvelope, ListPage, PagedEnvelope
from app.modules.identity_hr.schemas import (
    AttendanceCorrectionRead,
    AttendanceEmployeeGroupRead,
    AttendancePeriodApprovalResult,
    AttendanceRecordWithCorrection,
)
from app.core.security import require_authenticated_user, CurrentUser
from app.core.serialization import record_to_dict
from app.modules.payroll.models import (
    PayrollSettings,
    PayrollPeriod,
    UserTaskRate,
)
from app.modules.payroll.services import PayrollService
from app.modules.payroll.attention import PayrollAttentionService
from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.models import (
    PayrollRun,
    PayrollRunLine,
    PayrollRunTask,
    Payslip,
)
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.project_tasks.models import (
    Project,
    ProjectMember,
    Task,
    TaskAssignment,
    TaskSubmission,
    TaskType,
)
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.services import WorkspaceService
from app.schemas.base import ActionResponse
from app.api.app.payroll_runs import router as payroll_runs_router

router = APIRouter(prefix="/payroll", tags=["payroll"])


class CreatePayrollPeriodRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    label: str | None = None
    period_type: str = "bi_monthly"
    start_date: date
    end_date: date
    cutoff: date | None = None


class GeneratePayrollRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    payroll_period_id: str


class PayrollRateChange(BaseModel):
    line_item_id: str
    rate: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class AdjustPayrollRatesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    changes: list[PayrollRateChange] = Field(min_length=1)
    reason: str = Field(min_length=3, max_length=500)


PositiveRate = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class EmployeeRateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_type_id: str
    user_id: str
    rate: PositiveRate | None = None
    is_assigned: bool = True


async def _check_permission(
    current_user: CurrentUser,
    rbac: RBACAppService,
    entity: str,
    action: str,
) -> None:
    allowed = await rbac.check_permission(
        user_id=current_user.id,
        entity=entity,
        action=action,
        role_ids=current_user.role_ids,
        is_superuser=current_user.is_superuser,
    )
    if not allowed:
        raise ForbiddenError(f"You don't have permission to {action} {entity}")


def _require_payroll_admin(current_user: CurrentUser) -> None:
    if not WorkspaceService.is_payroll_admin(
        current_user.roles, current_user.is_superuser
    ):
        raise ForbiddenError("Only HR or system administrators can manage payroll rates")


def _require_pay_profile_manager(current_user: CurrentUser) -> None:
    """HR admins and supervisors maintain employee pay profiles and task rates."""
    if not WorkspaceService.can_manage_pay_profiles(
        current_user.roles, current_user.is_superuser
    ):
        raise ForbiddenError("Only HR, supervisors, and system administrators can manage pay profiles")


def _require_payroll_viewer(current_user: CurrentUser) -> None:
    roles = {str(role).lower() for role in (current_user.roles or [])}
    if not WorkspaceService.is_payroll_viewer(
        current_user.roles, current_user.is_superuser
    ) and "finance" not in roles:
        raise ForbiddenError("Only HR, supervisors, finance, and system administrators can view payroll")


async def _validate_employee_rate(db: AsyncSession, payload: EmployeeRateRequest) -> None:
    task_type = await db.get(TaskType, payload.task_type_id)
    if not task_type or task_type.superseded_by is not None:
        raise NotFoundError("Task Type", payload.task_type_id)
    if payload.rate is None and (task_type.default_rate is None or task_type.default_rate <= 0):
        raise BadRequestError("Set a positive base rate or employee override for this task type")
    user = await db.get(User, payload.user_id)
    if not user or not user.is_active:
        raise NotFoundError("Active User", payload.user_id)


@router.get("/task-types", response_model=PayrollTaskTypeCatalogPage)
async def list_payroll_task_types(
    search: str | None = Query(None),
    requires_approval: bool | None = Query(None),
    submission_mode: str | None = Query(None),
    unit: str | None = Query(None),
    project_type: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """List the global task type catalog with each type's employee-rate count."""
    _require_pay_profile_manager(current_user)
    rate_counts = select(
        UserTaskRate.task_type_id,
        func.count(UserTaskRate.id).label("employee_count"),
    ).group_by(UserTaskRate.task_type_id)
    rate_counts = rate_counts.subquery()
    filters = [TaskType.superseded_by.is_(None)]
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            TaskType.name.ilike(pattern) | TaskType.description.ilike(pattern)
        )
    if requires_approval is not None:
        filters.append(TaskType.requires_approval.is_(requires_approval))
    if submission_mode:
        filters.append(TaskType.submission_mode == submission_mode)
    if unit:
        filters.append(TaskType.unit == unit)
    if project_type == "shared":
        filters.append(TaskType.project_type.is_(None))
    elif project_type:
        filters.append(TaskType.project_type == project_type)
    base = (
        select(TaskType, func.coalesce(rate_counts.c.employee_count, 0))
        .outerjoin(rate_counts, rate_counts.c.task_type_id == TaskType.id)
        .where(*filters)
    )
    total = await db.scalar(
        select(func.count()).select_from(base.order_by(None).subquery())
    )
    summary = (
        await db.execute(
            select(
                func.count(TaskType.id),
                func.coalesce(
                    func.sum(
                        case(
                            (TaskType.requires_approval.is_(True), 1),
                            else_=0,
                        )
                    ),
                    0,
                ),
                func.coalesce(func.sum(rate_counts.c.employee_count), 0),
            )
            .select_from(TaskType)
            .outerjoin(
                rate_counts, rate_counts.c.task_type_id == TaskType.id
            )
            .where(*filters)
        )
    ).one()
    rows = (
        await db.execute(
            base.order_by(
                TaskType.updated_at.desc(),
                TaskType.name,
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "status": "success",
        "data": [
            {**record_to_dict(task_type), "employee_rate_count": int(count)}
            for task_type, count in rows
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "summary": {
            "total": int(summary[0] or 0),
            "requires_approval_count": int(summary[1] or 0),
            "employee_rate_total": int(summary[2] or 0),
        },
    }


@router.get("/rates", response_model=PagedEnvelope[UserTaskRateRead])
async def list_employee_rates(
    workspace_id: list[str] | None = Query(None),
    user_id: str | None = None,
    task_type_id: str | None = None,
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    query = (
        select(UserTaskRate)
        .outerjoin(User, User.id == UserTaskRate.user_id)
        .outerjoin(TaskType, TaskType.id == UserTaskRate.task_type_id)
    )
    if workspace_id:
        query = query.where(
            UserTaskRate.user_id.in_(
                select(ProjectMember.user_id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    Project.workspace_id.in_(workspace_id),
                    ProjectMember.is_active.is_(True),
                )
            )
        )
    if user_id:
        query = query.where(UserTaskRate.user_id == user_id)
    if task_type_id:
        query = query.where(UserTaskRate.task_type_id == task_type_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            User.full_name.ilike(pattern)
            | User.email.ilike(pattern)
            | TaskType.name.ilike(pattern)
        )

    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = (
        await db.scalars(
            query.order_by(
                User.full_name,
                TaskType.name,
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return {
        "status": "success",
        "data": [record_to_dict(row) for row in rows],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get("/setup-status", response_model=DataEnvelope[PayrollSetupStatus])
async def payroll_setup_status(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Count employee-pay setup gaps for the dashboard onboarding checklist."""
    _require_pay_profile_manager(current_user)
    return {
        "status": "success",
        "data": await PayrollService.get_setup_status(db),
    }


@router.get("/rate-options", response_model=DataEnvelope[RateOptions])
async def employee_rate_options(
    workspace_id: str | None = None,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    workspaces_query = select(Workspace).where(Workspace.is_active.is_(True))
    if workspace_id:
        workspaces_query = workspaces_query.where(Workspace.id == workspace_id)
    workspaces = (await db.scalars(workspaces_query.order_by(Workspace.name))).all()

    project_memberships = (
        await db.execute(
            select(ProjectMember.user_id, Project.workspace_id)
            .join(Project, Project.id == ProjectMember.project_id)
            .where(
                ProjectMember.is_active.is_(True),
                Project.workspace_id.is_not(None),
            )
        )
    ).all()
    department_ids_by_user: dict[str, set[str]] = {}
    for member_user_id, department_id in project_memberships:
        if member_user_id and department_id:
            department_ids_by_user.setdefault(member_user_id, set()).add(department_id)

    users_query = select(User).where(User.is_active.is_(True)).order_by(User.full_name)
    if workspace_id:
        users_query = users_query.where(
            User.id.in_(
                select(ProjectMember.user_id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    Project.workspace_id == workspace_id,
                    ProjectMember.is_active.is_(True),
                )
            )
        )
    users = (await db.scalars(users_query)).all()
    task_types = (
        await db.scalars(
            select(TaskType).where(TaskType.superseded_by.is_(None)).order_by(TaskType.name)
        )
    ).all()
    return {
        "status": "success",
        "data": {
            "workspaces": [
                {"id": item.id, "name": item.name} for item in workspaces
            ],
            "users": [
                {
                    "id": item.id,
                    "full_name": item.full_name,
                    "email": item.email,
                    "workspace_ids": sorted(department_ids_by_user.get(item.id, set())),
                }
                for item in users
            ],
            "task_types": [
                {
                    "id": item.id,
                    "name": item.name,
                    "unit": item.unit,
                    "default_rate": item.default_rate,
                }
                for item in task_types
            ],
        },
    }


@router.post("/rates", response_model=DataEnvelope[UserTaskRateRead])
async def create_employee_rate(
    payload: EmployeeRateRequest,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    await _validate_employee_rate(db, payload)
    duplicate = await db.scalar(
        select(UserTaskRate.id).where(
            UserTaskRate.task_type_id == payload.task_type_id,
            UserTaskRate.user_id == payload.user_id,
        )
    )
    if duplicate:
        raise ConflictError("An employee rate already exists for this task type")
    rate = UserTaskRate(
        id=str(uuid4()),
        task_type_id=payload.task_type_id,
        user_id=payload.user_id,
        rate=payload.rate,
        is_assigned=payload.is_assigned,
        created_by=current_user.id,
        last_modified_by=current_user.id,
    )
    db.add(rate)
    await db.flush()
    await AuditLogService.log_event(
        db,
        entity="user_task_rate",
        record_id=rate.id,
        action="create",
        actor_id=current_user.id,
        old_values=None,
        new_values=record_to_dict(rate),
    )
    await db.commit()
    await db.refresh(rate)
    return {"status": "success", "data": record_to_dict(rate)}


@router.put("/rates/{rate_id}", response_model=DataEnvelope[UserTaskRateRead])
async def update_employee_rate(
    rate_id: str,
    payload: EmployeeRateRequest,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    rate = await db.get(UserTaskRate, rate_id)
    if not rate:
        raise NotFoundError("Employee Rate", rate_id)
    old_values = record_to_dict(rate)
    await _validate_employee_rate(db, payload)
    duplicate = await db.scalar(
        select(UserTaskRate.id).where(
            UserTaskRate.id != rate.id,
            UserTaskRate.task_type_id == payload.task_type_id,
            UserTaskRate.user_id == payload.user_id,
        )
    )
    if duplicate:
        raise ConflictError("An employee rate already exists for this task type")
    rate.task_type_id = payload.task_type_id
    rate.user_id = payload.user_id
    rate.rate = payload.rate
    rate.is_assigned = payload.is_assigned
    rate.last_modified_by = current_user.id
    await AuditLogService.log_event(
        db,
        entity="user_task_rate",
        record_id=rate.id,
        action="update",
        actor_id=current_user.id,
        old_values=old_values,
        new_values=record_to_dict(rate),
    )
    await db.commit()
    await db.refresh(rate)
    return {"status": "success", "data": record_to_dict(rate)}


@router.delete("/rates/{rate_id}", response_model=DataEnvelope[DeletedRef])
async def delete_employee_rate(
    rate_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    rate = await db.get(UserTaskRate, rate_id)
    if not rate:
        raise NotFoundError("Employee Rate", rate_id)
    old_values = record_to_dict(rate)
    await db.delete(rate)
    await AuditLogService.log_event(
        db,
        entity="user_task_rate",
        record_id=rate_id,
        action="delete",
        actor_id=current_user.id,
        old_values=old_values,
        new_values=None,
    )
    await db.commit()
    return {"status": "success", "data": {"id": rate_id}}


@router.get("/hr/summary", response_model=DataEnvelope[HrPayrollSummary])
async def get_hr_payroll_summary(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_payroll_admin(current_user)
    period_count = await db.scalar(select(func.count()).select_from(PayrollPeriod))
    run_count = await db.scalar(select(func.count()).select_from(PayrollRun))
    draft_total = await db.scalar(
        select(func.coalesce(func.sum(case(
            (PayrollRunLine.line_type == "earning", PayrollRunLine.amount),
            else_=-PayrollRunLine.amount,
        )), 0))
        .join(PayrollRun, PayrollRun.id == PayrollRunLine.payroll_run_id)
        .where(PayrollRun.status == "DRAFT")
    )
    payslip_total = await db.scalar(
        select(func.coalesce(func.sum(Payslip.net_pay), 0))
    )
    approved_count = await PayrollAttentionService.approved_submission_count(db)
    return {
        "status": "success",
        "data": {
            "period_count": period_count or 0,
            "run_count": run_count or 0,
            "approved_submission_count": approved_count or 0,
            "payroll_total": Decimal(str(draft_total or 0)) + Decimal(str(payslip_total or 0)),
            "payslip_total": payslip_total,
        },
    }


@router.get("/hr/periods/overview", response_model=PeriodsOverviewPage)
async def get_hr_payroll_periods_overview(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status: list[str] | None = Query(None),
    period_month: str | None = Query(
        None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$"
    ),
    search: str | None = Query(None, max_length=100),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Return paginated period summaries plus workflow totals for HR."""
    _require_payroll_viewer(current_user)

    query = select(PayrollPeriod)
    if status:
        normalized_statuses = [
            {"open": "OPEN", "closed": "APPROVED", "paid": "PAID"}.get(
                value.lower(), value.upper()
            )
            for value in status
        ]
        query = query.where(PayrollPeriod.status.in_(normalized_statuses))
    if period_month:
        year, month = map(int, period_month.split("-"))
        month_start = date(year, month, 1)
        month_end = date(year, month, calendar.monthrange(year, month)[1])
        query = query.where(
            PayrollPeriod.start_date <= month_end,
            PayrollPeriod.end_date >= month_start,
        )
    if search and search.strip():
        query = query.where(PayrollPeriod.label.ilike(f"%{search.strip()}%"))
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    # TODO: Revisit Payroll overview pagination behavior in a later sprint.
    periods = (
        await db.scalars(
            query.order_by(PayrollPeriod.start_date.desc(), PayrollPeriod.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    period_metrics = (
        await db.execute(
            select(
                func.count(PayrollPeriod.id),
                func.coalesce(
                    func.sum(case((PayrollPeriod.status == "OPEN", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((PayrollPeriod.status == "PAID", 1), else_=0)), 0
                ),
            )
        )
    ).one()
    run_metrics = (
        await db.execute(
            select(
                func.count(PayrollRun.id),
                func.coalesce(func.sum(case((PayrollRun.status == "DRAFT", 1), else_=0)), 0),
                func.coalesce(func.sum(case((PayrollRun.status == "APPROVED", 1), else_=0)), 0),
                func.coalesce(func.sum(case(
                    (and_(PayrollRun.status == "APPROVED", PayrollPeriod.status == "APPROVED"), 1),
                    else_=0,
                )), 0),
                func.coalesce(func.sum(case(
                    (and_(PayrollRun.status == "APPROVED", PayrollPeriod.status == "PAID"), 1),
                    else_=0,
                )), 0),
            )
            .select_from(PayrollRun)
            .join(PayrollPeriod, PayrollPeriod.id == PayrollRun.payroll_period_id)
        )
    ).one()
    draft_run_total = await db.scalar(
        select(func.coalesce(func.sum(case(
            (PayrollRunLine.line_type == "earning", PayrollRunLine.amount),
            else_=-PayrollRunLine.amount,
        )), 0))
        .join(PayrollRun, PayrollRun.id == PayrollRunLine.payroll_run_id)
        .where(PayrollRun.status == "DRAFT")
    )
    approved_run_total = await db.scalar(
        select(func.coalesce(func.sum(Payslip.net_pay), 0))
    )
    awaiting_run_total = await db.scalar(
        select(func.coalesce(func.sum(Payslip.net_pay), 0))
        .join(PayrollPeriod, PayrollPeriod.id == Payslip.payroll_period_id)
        .where(PayrollPeriod.status == "APPROVED")
    )
    paid_run_total = await db.scalar(
        select(func.coalesce(func.sum(Payslip.net_pay), 0))
        .join(PayrollPeriod, PayrollPeriod.id == Payslip.payroll_period_id)
        .where(PayrollPeriod.status == "PAID")
    )

    metrics_by_period: dict[str, dict[str, Any]] = {}
    period_ids = [period.id for period in periods]
    employees_by_period: dict[str, list[dict[str, Any]]] = {}
    if period_ids:
        employee_rows = (await db.execute(
            select(
                PayrollRun.payroll_period_id, User.id, User.full_name, User.avatar_path
            )
            .join(User, User.id == PayrollRun.employee_id)
            .where(PayrollRun.payroll_period_id.in_(period_ids))
            .distinct()
            .order_by(User.full_name)
        )).all()
        for period_id, user_id, full_name, avatar_path in employee_rows:
            employees_by_period.setdefault(period_id, []).append({
                "user_id": user_id,
                "name": full_name,
                "avatar_url": avatar_url_for(avatar_path),
            })
    if period_ids:
        for period_id in period_ids:
            run_rows = (await db.scalars(
                select(PayrollRun).where(PayrollRun.payroll_period_id == period_id)
            )).all()
            if not run_rows:
                continue
            period = next(item for item in periods if item.id == period_id)
            total_net = Decimal("0.00")
            tasks_count = await db.scalar(
                select(func.count()).select_from(PayrollRunTask).join(
                    PayrollRun, PayrollRun.id == PayrollRunTask.payroll_run_id
                ).where(PayrollRun.payroll_period_id == period_id)
            )
            approved_count = sum(run.status == "APPROVED" for run in run_rows)
            draft_count = sum(run.status == "DRAFT" for run in run_rows)
            for run in run_rows:
                slip = await db.scalar(select(Payslip).where(Payslip.payroll_run_id == run.id))
                if slip:
                    total_net += slip.net_pay
                else:
                    lines = (await db.scalars(select(PayrollRunLine).where(
                        PayrollRunLine.payroll_run_id == run.id
                    ))).all()
                    total_net += sum(
                        (line.amount if line.line_type == "earning" else -line.amount for line in lines),
                        Decimal("0.00"),
                    )
            metrics_by_period[period_id] = {
                "run_count": len(run_rows),
                "task_count": int(tasks_count or 0),
                "review_run_count": draft_count,
                "awaiting_payment_run_count": approved_count if period.status == "APPROVED" else 0,
                "paid_run_count": approved_count if period.status == "PAID" else 0,
                "payroll_total": str(total_net),
                "awaiting_payment_total": str(total_net if period.status == "APPROVED" else 0),
                "paid_total": str(total_net if period.status == "PAID" else 0),
            }

    return {
        "status": "success",
        "data": [
            {
                **record_to_dict(period),
                "employees": employees_by_period.get(period.id, []),
                **metrics_by_period.get(
                    period.id,
                    {
                        "run_count": 0,
                        "task_count": 0,
                        "review_run_count": 0,
                        "awaiting_payment_run_count": 0,
                        "paid_run_count": 0,
                        "payroll_total": "0.00",
                        "awaiting_payment_total": "0.00",
                        "paid_total": "0.00",
                    },
                ),
            }
            for period in periods
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "summary": {
            "period_count": int(period_metrics[0] or 0),
            "open_period_count": int(period_metrics[1] or 0),
            "paid_period_count": int(period_metrics[2] or 0),
            "review_run_count": int(run_metrics[1] or 0),
            "awaiting_payment_run_count": int(run_metrics[3] or 0),
            "paid_run_count": int(run_metrics[4] or 0),
            "payroll_total": str(Decimal(str(draft_run_total or 0)) + Decimal(str(approved_run_total or 0))),
            "awaiting_payment_total": str(awaiting_run_total or 0),
            "paid_total": str(paid_run_total or 0),
        },
    }


@router.get("/hr/tasks")
async def list_hr_payroll_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_payroll_admin(current_user)
    query = (
        select(TaskSubmission, TaskAssignment, Task, Project, TaskType, User)
        .join(TaskAssignment, TaskAssignment.id == TaskSubmission.task_assignment_id)
        .join(Task, Task.id == TaskAssignment.task_id)
        .join(Project, Project.id == Task.project_id)
        .outerjoin(TaskType, TaskType.id == Task.task_type_id)
        .join(User, User.id == TaskAssignment.user_id)
        .order_by(TaskSubmission.submitted_at.desc())
    )
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = (
        await db.execute(query.offset((page - 1) * page_size).limit(page_size))
    ).all()
    return {
        "status": "success",
        "data": [
            {
                "submission_id": submission.id,
                "status": submission.status,
                "submitted_at": submission.submitted_at,
                "employee_id": employee.id,
                "employee_name": employee.full_name,
                "workspace_id": project.workspace_id,
                "project_name": project.name,
                "task_title": task.title,
                "task_type_id": task_type.id if task_type else None,
                "task_type_name": task_type.name if task_type else None,
                "approved_rate": submission.approved_rate,
                "approved_quantity": submission.approved_quantity,
                "approved_amount": submission.approved_amount,
            }
            for submission, assignment, task, project, task_type, employee in rows
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get("/hr/users/{user_id}/rates")
async def get_employee_rate_breakdown(
    user_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_pay_profile_manager(current_user)
    employee = await db.get(User, user_id)
    if not employee:
        raise NotFoundError("User", user_id)
    rate_rows = (
        await db.execute(
            select(TaskType, UserTaskRate)
            .outerjoin(
                UserTaskRate,
                and_(
                    UserTaskRate.task_type_id == TaskType.id,
                    UserTaskRate.user_id == user_id,
                ),
            )
            .where(TaskType.superseded_by.is_(None))
            .order_by(TaskType.name)
        )
    ).all()
    return {
        "status": "success",
        "data": {
            "user": {"id": employee.id, "full_name": employee.full_name},
            "rates": [
                {
                    "task_type_id": task_type.id,
                    "task_type_name": task_type.name,
                    "unit": task_type.unit,
                    "override_rate": rate.rate if rate else None,
                    "applied_rate": (
                        rate.rate if rate and rate.rate is not None else task_type.default_rate
                    ),
                }
                for task_type, rate in rate_rows
            ],
        },
    }


@router.post("/periods", response_model=PayrollPeriodActionResponse)
async def create_payroll_period(
    payload: CreatePayrollPeriodRequest,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
):
    await _check_permission(current_user, rbac, "payroll_period", "create")

    data = payload.model_dump(exclude_unset=True)
    record = await PayrollService.create_payroll_period(db, current_user, data)
    return ActionResponse(
        status="success",
        message="Payroll period created",
        data=record_to_dict(record),
    )


@router.get("/periods", response_model=PagedEnvelope[PayrollPeriodRead])
async def list_payroll_periods(
    page: int | None = Query(None, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_payroll_viewer(current_user)
    query = select(PayrollPeriod).order_by(PayrollPeriod.start_date.desc())
    if page is None:
        periods = (await db.scalars(query)).all()
        return {"status": "success", "data": [record_to_dict(period) for period in periods]}
    total = await db.scalar(select(func.count()).select_from(PayrollPeriod))
    periods = (await db.scalars(query.offset((page - 1) * page_size).limit(page_size))).all()
    return {
        "status": "success",
        "data": [record_to_dict(period) for period in periods],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get("/settings", response_model=DataEnvelope[PayrollSettingsRead])
async def get_payroll_settings(
    current_user: CurrentUser = Depends(require_permission("payroll_settings", "read")),
    db: AsyncSession = Depends(get_db),
):
    settings_row = await db.scalar(select(PayrollSettings).order_by(PayrollSettings.id).limit(1))
    return {
        "status": "success",
        "data": PayrollSettingsRead.model_validate(settings_row).model_dump(mode="json") if settings_row else None,
    }


@router.put("/settings", response_model=PayrollSettingsSaved)
async def update_payroll_settings(
    payload: PayrollSettingsUpdate,
    current_user: CurrentUser = Depends(require_permission("payroll_settings", "update")),
    db: AsyncSession = Depends(get_db),
):
    settings_row = await db.scalar(select(PayrollSettings).order_by(PayrollSettings.id).limit(1))
    if settings_row is None:
        settings_row = PayrollSettings(id=str(uuid4()))
        db.add(settings_row)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(settings_row, key, value.strftime("%H:%M") if key in {"shift_start", "shift_end"} else value)
    await db.commit()
    await db.refresh(settings_row)
    return {
        "status": "success",
        "message": "Payroll settings saved",
        "data": PayrollSettingsRead.model_validate(settings_row).model_dump(mode="json"),
    }


@router.get("/periods/{period_id}", response_model=DataEnvelope[PayrollPeriodRead])
async def get_payroll_period(
    period_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    _require_payroll_viewer(current_user)
    period = await db.get(PayrollPeriod, period_id)
    if not period:
        raise NotFoundError("Payroll Period", period_id)
    return {"status": "success", "data": record_to_dict(period)}


@router.post("/periods/generate", response_model=PayrollGenerateActionResponse)
async def generate_payroll(
    payload: GeneratePayrollRequest,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
):
    _require_payroll_admin(current_user)
    records = await PayrollCoreService.lock_period(
        db, payload.payroll_period_id, current_user.id
    )
    return ActionResponse(
        status="success",
        message=f"Locked the period and generated {len(records)} payroll runs",
        data={"count": len(records), "runs": [record_to_dict(r) for r in records]},
    )


@router.post("/periods/{period_id}/approve", response_model=PayrollPeriodActionResponse)
async def approve_payroll_period(
    period_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
):
    await _check_permission(current_user, rbac, "payroll_period", "update")
    _require_payroll_admin(current_user)
    record = await PayrollCoreService.approve_period(db, period_id, current_user.id)
    return ActionResponse(
        status="success",
        message="Payroll period approved",
        data=record_to_dict(record),
    )


# Period review is the payroll workflow's canonical surface. Keep the existing
# attendance URLs as compatibility aliases while both clients migrate.
router.add_api_route(
    "/periods/{payroll_period_id}/employees",
    list_period_attendance_employees,
    methods=["GET"],
    name="payroll_period_attendance_employees",
    operation_id="payroll_period_attendance_employees",
    response_model=ListPage[AttendanceEmployeeGroupRead],
)
router.add_api_route(
    "/periods/{payroll_period_id}/employees/{user_id}/attendance",
    list_employee_period_attendance,
    methods=["GET"],
    name="payroll_employee_period_attendance",
    operation_id="payroll_employee_period_attendance",
    response_model=DataEnvelope[list[AttendanceRecordWithCorrection]],
)
router.add_api_route(
    "/periods/{payroll_period_id}/employees/{user_id}/attendance/approve",
    approve_employee_period_attendance,
    methods=["POST"],
    name="payroll_approve_employee_period_attendance",
    operation_id="payroll_approve_employee_period_attendance",
    response_model=DataEnvelope[AttendancePeriodApprovalResult],
)
router.add_api_route(
    "/attendance/corrections/{correction_id}/decision",
    review_correction,
    methods=["POST"],
    name="payroll_review_attendance_correction",
    operation_id="payroll_review_attendance_correction",
    response_model=DataEnvelope[AttendanceCorrectionRead],
)

router.include_router(payroll_runs_router)
