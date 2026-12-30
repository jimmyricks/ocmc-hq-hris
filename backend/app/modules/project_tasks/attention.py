"""Task attention rules and read-model queries for dashboard aggregation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.framework.models.infrastructure import WorkflowLedger
from app.modules.project_tasks.models import ProjectMember, Task, TaskAssignment
from app.modules.project_tasks.read_models import (
    build_task_summaries,
    latest_link_url,
    task_list_item,
    task_page_rows,
)
from app.modules.project_tasks.schemas import TaskListItem
from app.modules.project_tasks.states import (
    TASK_ACTIONABLE_ASSIGNED_STATUSES,
    TASK_REVIEW_STATUSES,
)

DUE_SOON_WINDOW = timedelta(days=7)


def _as_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


class ProjectTaskAttentionService:
    """Role-independent task attention rules.

    Callers supply a row-scope-filtered ``select(Task)``. This service owns the
    state, assignment, ordering, and urgency rules; it does not decide who may
    see the rows.
    """

    @staticmethod
    async def has_manager_membership(db: AsyncSession, user_id: str) -> bool:
        """Whether the user manages at least one project through membership."""
        return bool(
            await db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.user_id == user_id,
                    ProjectMember.role == "manager",
                    ProjectMember.is_active.is_(True),
                )
            )
        )

    @staticmethod
    def review_query(scoped_query):
        return scoped_query.where(Task.status.in_(sorted(TASK_REVIEW_STATUSES)))

    @staticmethod
    def assigned_query(scoped_query, user_id: str):
        active_assignments = select(TaskAssignment.task_id).where(
            TaskAssignment.user_id == user_id,
            TaskAssignment.is_active.is_(True),
        )
        return scoped_query.where(
            Task.id.in_(active_assignments),
            Task.status.in_(sorted(TASK_ACTIONABLE_ASSIGNED_STATUSES)),
        )

    @staticmethod
    async def count(db: AsyncSession, query) -> int:
        return int(
            await db.scalar(
                select(func.count()).select_from(query.order_by(None).subquery())
            )
            or 0
        )

    @staticmethod
    async def list_items(
        db: AsyncSession,
        query,
        *,
        limit: int,
        priority_task_ids_select=None,
    ) -> list[TaskListItem]:
        """Return attention tasks ordered by urgency, deadline, priority, and id."""
        priority_order = case(
            (Task.priority == "urgent", 0),
            (Task.priority == "high", 1),
            (Task.priority == "medium", 2),
            else_=3,
        )
        ordering = []
        if priority_task_ids_select is not None:
            ordering.append(
                case((Task.id.in_(priority_task_ids_select), 0), else_=1).asc()
            )
        ordering.extend(
            [
                Task.due_date.asc().nullslast(),
                priority_order.asc(),
                Task.id.asc(),
            ]
        )
        ordered = query.order_by(*ordering)
        rows = await task_page_rows(db, ordered, 1, limit)
        summaries = await build_task_summaries(
            db,
            [task.id for task, _ in rows],
            {task.id: latest_link_url(links) for task, links in rows},
        )
        return [
            task_list_item(task, summaries[task.id], links)
            for task, links in rows
        ]

    @staticmethod
    def latest_revision_task_ids_select(task_ids: list[str] | None = None):
        """Select tasks whose latest workflow transition sent work back for revision."""
        ledger_rows = select(
            WorkflowLedger.record_id.label("task_id"),
            WorkflowLedger.action.label("action"),
            func.row_number()
            .over(
                partition_by=WorkflowLedger.record_id,
                order_by=(WorkflowLedger.changed_at.desc(), WorkflowLedger.id.desc()),
            )
            .label("ledger_rank"),
        ).where(WorkflowLedger.entity_type == "task")
        if task_ids is not None:
            ledger_rows = ledger_rows.where(WorkflowLedger.record_id.in_(task_ids))
        latest_rows = ledger_rows.subquery("latest_task_workflow_rows")
        return select(latest_rows.c.task_id).where(
            latest_rows.c.ledger_rank == 1,
            latest_rows.c.action == "revise",
        )

    @staticmethod
    async def latest_revision_task_ids(
        db: AsyncSession, task_ids: list[str]
    ) -> set[str]:
        """Tasks whose latest workflow transition sent work back for revision."""
        if not task_ids:
            return set()
        return set(
            (
                await db.scalars(
                    ProjectTaskAttentionService.latest_revision_task_ids_select(
                        task_ids
                    )
                )
            ).all()
        )

    @staticmethod
    def assigned_reason(
        task: TaskListItem, *, now: datetime, revised_task_ids: set[str]
    ) -> str:
        """Classify an actionable assigned task for display and ordering metadata."""
        if task.id in revised_task_ids or task.status == "needs_revision":
            return "revision"
        if not task.due_date:
            return "open"
        due = _as_naive_utc(task.due_date)
        current = _as_naive_utc(now)
        if due < current:
            return "overdue"
        if due <= current + DUE_SOON_WINDOW:
            return "due_soon"
        return "open"

    @staticmethod
    def revision_sort_key(reason: str) -> int:
        order: dict[str, int] = {
            "revision": 0,
            "overdue": 1,
            "due_soon": 2,
            "open": 3,
        }
        return order.get(reason, 4)
