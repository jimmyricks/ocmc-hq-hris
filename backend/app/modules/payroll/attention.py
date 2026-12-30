"""Payroll attention queue rules shared by payroll and dashboard APIs."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.payroll.models import PayrollRun, PayrollRunTask
from app.modules.project_tasks.models import Project, ProjectMember, Task
from app.modules.project_tasks.queries import parent_task_ids_with_subtasks_select


class PayrollAttentionService:
    """Counts of payroll work that requires HR, administrator, or supervisor action."""

    @staticmethod
    def unreviewed_task_inclusion_conditions():
        """Canonical predicate for payroll-run tasks still awaiting inclusion review."""
        return (
            PayrollRunTask.included_at.is_(None),
            PayrollRunTask.carried_over_at.is_(None),
        )

    @staticmethod
    def active_payroll_run_task_ids_select():
        """Tasks attached to a payroll-run lifecycle unless explicitly carried over."""
        return select(PayrollRunTask.task_id).where(
            PayrollRunTask.carried_over_at.is_(None)
        )

    @staticmethod
    async def supervised_project_ids(db: AsyncSession, user_id: str) -> set[str]:
        """Projects supervised through ownership or active manager membership."""
        managed_member = select(ProjectMember.project_id).where(
            ProjectMember.user_id == user_id,
            ProjectMember.role == "manager",
            ProjectMember.is_active.is_(True),
        )
        return set(
            (
                await db.scalars(
                    select(Project.id).where(
                        or_(
                            Project.manager_id == user_id,
                            Project.id.in_(managed_member),
                        )
                    )
                )
            ).all()
        )

    @staticmethod
    async def review_run_count(db: AsyncSession) -> int:
        """Draft payroll runs that still require review/approval."""
        return int(
            await db.scalar(
                select(func.count())
                .select_from(PayrollRun)
                .where(PayrollRun.status == "DRAFT")
            )
            or 0
        )

    @staticmethod
    async def approved_submission_count(db: AsyncSession) -> int:
        """Approved payable tasks not yet closed into a payroll period or payslip.

        This is the longstanding HR summary metric: unlike the dashboard's
        actionable payroll-preparation queue, it does not exclude tasks already
        attached to a draft run.
        """
        return int(
            await db.scalar(
                select(func.count())
                .select_from(Task)
                .where(
                    Task.status == "approved",
                    Task.approved_at.is_not(None),
                    Task.pay_amount.is_not(None),
                    Task.payroll_period_id.is_(None),
                    Task.payslip_id.is_(None),
                    Task.id.not_in(parent_task_ids_with_subtasks_select()),
                )
            )
            or 0
        )

    @staticmethod
    async def approved_tasks_awaiting_payroll_count(db: AsyncSession) -> int:
        """Approved payable tasks not yet attached to an active payroll run."""
        return int(
            await db.scalar(
                select(func.count())
                .select_from(Task)
                .where(
                    Task.status == "approved",
                    Task.approved_at.is_not(None),
                    Task.pay_amount.is_not(None),
                    Task.payroll_period_id.is_(None),
                    Task.payslip_id.is_(None),
                    Task.id.not_in(parent_task_ids_with_subtasks_select()),
                    Task.id.not_in(
                        PayrollAttentionService.active_payroll_run_task_ids_select()
                    ),
                )
            )
            or 0
        )

    @staticmethod
    async def task_inclusion_count(
        db: AsyncSession, *, project_ids: set[str] | None = None
    ) -> int:
        """Unreviewed payroll-run task inclusions.

        ``project_ids=None`` means all projects (HR/admin). An empty set means
        the caller supervises no projects and therefore has no visible rows.
        """
        if project_ids is not None and not project_ids:
            return 0
        query = (
            select(func.count())
            .select_from(PayrollRunTask)
            .join(PayrollRun, PayrollRun.id == PayrollRunTask.payroll_run_id)
            .join(Task, Task.id == PayrollRunTask.task_id)
            .where(
                PayrollRun.status == "DRAFT",
                *PayrollAttentionService.unreviewed_task_inclusion_conditions(),
            )
        )
        if project_ids is not None:
            query = query.where(Task.project_id.in_(project_ids))
        return int(await db.scalar(query) or 0)
