"""Role-aware Needs attention aggregation for the Overview dashboard.

This application service composes task, payroll, and attendance module rules.
It does not redefine those rules: task states and read models come from
``project_tasks``; payroll and attendance queue predicates come from their
own modules.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select

from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.core.security import CurrentUser
from app.modules.identity_hr.attention import AttendanceAttentionService
from app.modules.payroll.attention import PayrollAttentionService
from app.modules.project_tasks.attention import ProjectTaskAttentionService
from app.modules.project_tasks.models import Task
from app.modules.project_tasks.schemas import TaskListItem
from app.modules.workspaces.services import WorkspaceService

AttentionReason = Literal["review", "revision", "overdue", "due_soon", "open"]
AttentionQueueKind = Literal["task", "hr"]

TASK_REVIEW_HREF = "/project/all?states=for_review"
ASSIGNED_TASKS_HREF = "/project/all?states=to_do&states=in_progress"


class DashboardAttentionQueue(BaseModel):
    """One actionable queue and its total count, independent of the card item cap."""

    key: str
    kind: AttentionQueueKind
    label: str
    count: int
    href: str


class DashboardAttentionTaskItem(BaseModel):
    """A task shown in the dashboard card, with the reason it needs attention."""

    queue_key: str
    reason: AttentionReason
    task: TaskListItem


class DashboardAttentionRead(BaseModel):
    """Aggregated role-aware attention summary for the signed-in user."""

    generated_at: datetime
    total_count: int
    task_count: int
    hr_count: int
    action_queue_key: str | None
    action_href: str | None
    queues: list[DashboardAttentionQueue]
    task_items: list[DashboardAttentionTaskItem]


class DashboardAttentionService:
    """Compose cross-module attention data for one authenticated user."""

    def __init__(
        self,
        *,
        db,
        current_user: CurrentUser,
        row_scope_service: RowScopeService,
        rbac_service: RBACAppService,
    ) -> None:
        self.db = db
        self.current_user = current_user
        self.row_scope_service = row_scope_service
        self.rbac_service = rbac_service

    async def get_attention(self, *, task_limit: int = 8) -> DashboardAttentionRead:
        user = self.current_user
        roles = [str(role) for role in (user.roles or [])]
        is_admin = WorkspaceService.is_system_admin(roles, user.is_superuser)
        is_supervisor = WorkspaceService.is_supervisor(roles)
        is_payroll_admin = WorkspaceService.is_payroll_admin(roles, user.is_superuser)
        is_payroll_viewer = WorkspaceService.is_payroll_viewer(roles, user.is_superuser)

        queues: list[DashboardAttentionQueue] = []
        task_entries: list[DashboardAttentionTaskItem] = []
        review_count = 0
        assigned_count = 0

        can_read_tasks = user.is_superuser or await self.rbac_service.check_permission(
            user_id=user.id,
            entity="task",
            action="read",
            role_ids=user.role_ids,
            is_superuser=user.is_superuser,
        )
        if can_read_tasks:
            scoped_tasks = await self.row_scope_service.apply_scope_to_query(
                select(Task),
                Task,
                "task",
                user.id,
                user.role_ids,
                user.roles,
                user.is_superuser,
            )
            can_review = (
                is_admin
                or is_supervisor
                or await ProjectTaskAttentionService.has_manager_membership(
                    self.db, user.id
                )
            )
            if can_review:
                review_query = ProjectTaskAttentionService.review_query(scoped_tasks)
                review_count = await ProjectTaskAttentionService.count(
                    self.db, review_query
                )
                if review_count:
                    queues.append(
                        DashboardAttentionQueue(
                            key="task_reviews",
                            kind="task",
                            label="Tasks to review",
                            count=review_count,
                            href=TASK_REVIEW_HREF,
                        )
                    )
                    for task in await ProjectTaskAttentionService.list_items(
                        self.db, review_query, limit=task_limit
                    ):
                        task_entries.append(
                            DashboardAttentionTaskItem(
                                queue_key="task_reviews",
                                reason="review",
                                task=task,
                            )
                        )

            assigned_query = ProjectTaskAttentionService.assigned_query(
                scoped_tasks, user.id
            )
            assigned_count = await ProjectTaskAttentionService.count(
                self.db, assigned_query
            )
            if assigned_count:
                queues.append(
                    DashboardAttentionQueue(
                        key="assigned_tasks",
                        kind="task",
                        label="Assigned tasks",
                        count=assigned_count,
                        href=ASSIGNED_TASKS_HREF,
                    )
                )
                assigned_items = await ProjectTaskAttentionService.list_items(
                    self.db,
                    assigned_query,
                    limit=task_limit,
                    priority_task_ids_select=(
                        ProjectTaskAttentionService.latest_revision_task_ids_select()
                    ),
                )
                revised_ids = await ProjectTaskAttentionService.latest_revision_task_ids(
                    self.db, [task.id for task in assigned_items]
                )
                now = datetime.now(timezone.utc)
                assigned_entries = [
                    DashboardAttentionTaskItem(
                        queue_key="assigned_tasks",
                        reason=ProjectTaskAttentionService.assigned_reason(
                            task, now=now, revised_task_ids=revised_ids
                        ),
                        task=task,
                    )
                    for task in assigned_items
                ]
                # Python's sort is stable, so nearest-deadline ordering is retained
                # inside each reason group while revision requests surface first.
                assigned_entries.sort(
                    key=lambda entry: ProjectTaskAttentionService.revision_sort_key(
                        entry.reason
                    )
                )
                task_entries.extend(assigned_entries)

        hr_count = 0

        def add_hr_queue(key: str, label: str, count: int, href: str) -> None:
            nonlocal hr_count
            if not count:
                return
            hr_count += count
            queues.append(
                DashboardAttentionQueue(
                    key=key, kind="hr", label=label, count=count, href=href
                )
            )

        if is_payroll_viewer:
            if is_payroll_admin:
                add_hr_queue(
                    "payroll_runs",
                    "Payroll runs to review",
                    await PayrollAttentionService.review_run_count(self.db),
                    "/payroll",
                )
            project_ids = (
                None
                if is_payroll_admin
                else await PayrollAttentionService.supervised_project_ids(
                    self.db, user.id
                )
            )
            add_hr_queue(
                "payroll_task_inclusions",
                "Payroll task inclusions to review",
                await PayrollAttentionService.task_inclusion_count(
                    self.db, project_ids=project_ids
                ),
                "/payroll",
            )
            if is_payroll_admin:
                add_hr_queue(
                    "payroll_ready_tasks",
                    "Approved tasks awaiting payroll",
                    await PayrollAttentionService.approved_tasks_awaiting_payroll_count(
                        self.db
                    ),
                    "/payroll",
                )
                add_hr_queue(
                    "attendance_records",
                    "Attendance records to review",
                    await AttendanceAttentionService.pending_record_count(self.db),
                    "/hr/attendance",
                )
                add_hr_queue(
                    "attendance_corrections",
                    "Attendance corrections to review",
                    await AttendanceAttentionService.pending_correction_count(self.db),
                    "/hr/attendance",
                )

        task_items = task_entries[:task_limit]
        task_count = review_count + assigned_count
        total_count = task_count + hr_count
        action_queue = queues[0] if queues else None
        return DashboardAttentionRead(
            generated_at=datetime.now(timezone.utc),
            total_count=total_count,
            task_count=task_count,
            hr_count=hr_count,
            action_queue_key=action_queue.key if action_queue else None,
            action_href=action_queue.href if action_queue else None,
            queues=queues,
            task_items=task_items,
        )
