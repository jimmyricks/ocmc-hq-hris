"""
Project & Task Management domain services.

Business helpers for creating tasks, assigning users, and emitting the
audit and notification side-effects required by the project-task story.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.roles import RoleCode
from app.core.constants import DEFAULT_TASK_PRIORITY
from app.core.framework.models.auth import User
from app.core.framework.models.infrastructure import Comment as CoreComment
from app.core.serialization import record_to_dict
from fastapi.encoders import jsonable_encoder
from app.modules.collaboration_audit.models import Notification, OcComment
from app.modules.collaboration_audit.services import AuditLogService, LedgerService, NotificationService
from app.modules.project_tasks.models import (
    BahandiPressOutbox,
    Project,
    ProjectMember,
    Task,
    TaskApproval,
    TaskAssignment,
    TaskLink,
    TaskSubmission,
    TaskType,
)
from app.modules.project_tasks.bahandi_integration import press_submission_payload
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.application.services.workflows.workflow_ledger_service import log_workflow_transition
from app.application.utils.doc_utils import get_user_id


TASK_DELETABLE_STATUSES = frozenset({
    "to_do",
    "in_progress",
    "draft",
    "draft_assigned",
    "pending",
})


async def _insert(db: AsyncSession, model: type, data: dict[str, Any]) -> Any:
    """Add one explicit model row and flush it so generated columns are readable."""
    record = model(**data)
    db.add(record)
    await db.flush()
    return record


def ensure_task_type_matches_project(task_type: TaskType, project: Project) -> None:
    """Reject writes that use a project-scoped task type outside that project type."""
    scope = getattr(task_type, "project_type", None)
    if not scope or scope == project.project_type:
        return
    labels = {"album_ep": "Album / EP", "event": "Event", "general": "General"}
    raise BadRequestError(
        f'"{task_type.name}" is only available for {labels.get(scope, scope)} projects'
    )


async def is_task_reviewer(db: AsyncSession, user: Any, project: Project | None) -> bool:
    """Return whether the user may review task submissions for this project."""
    if project is None:
        return False
    if project.manager_id and project.manager_id == getattr(user, "id", None):
        return True
    role_codes = {
        code
        for role in (getattr(user, "roles", []) or [])
        if (code := getattr(role, "code", role))
    }
    if RoleCode.PROJECT_MANAGER in role_codes:
        return True
    return bool(
        await db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == getattr(user, "id", None),
                ProjectMember.role == "manager",
                ProjectMember.is_active.is_(True),
            )
        )
    )


async def _find_task_transition(
    db: AsyncSession,
    user: Any,
    task: Task,
    action_slugs: tuple[str, ...],
):
    """Find an authorized transition in the task's department workflow."""
    repository = WorkflowRepository(db)
    workflow = await repository.get_workflow(
        "task", workspace_id=getattr(task, "workspace_id", None)
    )
    if not workflow:
        return None, None

    last_error = None
    for action_slug in action_slugs:
        transition, error = await repository.find_transition(
            "task",
            task.status,
            action_slug,
            user,
            task.id,
            workspace_id=task.workspace_id,
            workflow=workflow,
            doc=task,
        )
        if transition:
            return workflow, transition
        last_error = error
        if error and "permission" in error.lower():
            raise ForbiddenError(error)

    raise BadRequestError(
        last_error
        or f"No allowed task workflow transition found for actions: {', '.join(action_slugs)}"
    )


async def _apply_task_workflow_transition(
    db: AsyncSession,
    user: Any,
    task: Task,
    transition,
) -> None:
    old_status = task.status
    task.status = transition.to_state_link.state.slug
    task.last_modified_by = user.id
    await log_workflow_transition(
        entity_type="task",
        record_id=task.id,
        previous_state=old_status,
        next_state=task.status,
        action=transition.action_ref.slug if transition.action_ref else None,
        changed_by=get_user_id(user),
        db=db,
        notes="Task lifecycle service transition",
    )
    await notify_task_watchers(db, task, exclude_user_id=get_user_id(user))


async def _notification_actor_name(db: AsyncSession, actor_id: str | None) -> str:
    """Return a human display name for notification copy."""
    if not actor_id:
        return "Someone"
    if actor_id == "system":
        return "System"
    actor = await db.get(User, actor_id)
    if not actor:
        return "Someone"
    return (actor.full_name or actor.username or "Someone").strip() or "Someone"


async def notify_task_watchers(
    db: AsyncSession, task: Task, exclude_user_id: str | None = None
) -> None:
    """Publish invalidation-only realtime signals to everyone watching the task.

    Unlike ``create_notification`` this writes no inbox rows — it only tells
    connected clients that task data changed so boards, tables, and modals
    refresh without a manual reload. Watchers are the project members, the
    project manager, and the active assignees.
    """
    watcher_ids: set[str] = set()
    if task.project_id:
        member_ids = await db.scalars(
            select(ProjectMember.user_id).where(
                ProjectMember.project_id == task.project_id,
                ProjectMember.is_active.is_(True),
            )
        )
        watcher_ids.update(member_ids.all())
        project = await db.get(Project, task.project_id)
        if project and project.manager_id:
            watcher_ids.add(project.manager_id)
    assignee_ids = await db.scalars(
        select(TaskAssignment.user_id).where(
            TaskAssignment.task_id == task.id,
        )
    )
    watcher_ids.update(assignee_ids.all())
    watcher_ids.discard(exclude_user_id)
    watcher_ids.discard(None)
    for watcher_id in watcher_ids:
        await NotificationService.notify_recipient_changed(db, watcher_id, "task")


class ProjectTaskService:
    """Application helpers for project/task/assignment operations."""

    # ------------------------------------------------------------------
    # Task lifecycle
    # ------------------------------------------------------------------
    @staticmethod
    async def update_project(db: AsyncSession, user: Any, record: Project, changes: dict[str, Any]) -> Project:
        """Apply project changes after the row-scope write check; keeps create's date and manager rules."""
        manager_id = changes.get("manager_id")
        if manager_id and not await db.scalar(
            select(User.id).where(User.id == manager_id, User.is_active.is_(True))
        ):
            raise BadRequestError("Project manager must be an active user")
        if changes.get("is_continuous"):
            changes["end_date"] = None
        if "project_type" in changes and changes["project_type"] != record.project_type:
            new_project_type = changes["project_type"]
            incompatible_task = await db.scalar(
                select(Task.id)
                .join(TaskType, Task.task_type_id == TaskType.id)
                .where(
                    Task.project_id == record.id,
                    TaskType.project_type.is_not(None),
                    TaskType.project_type != new_project_type,
                )
                .limit(1)
            )
            if incompatible_task:
                raise BadRequestError(
                    "Project type cannot be changed while tasks use task types scoped to another project type"
                )
        start_date = changes.get("start_date", record.start_date)
        end_date = changes.get("end_date", record.end_date)
        if start_date and end_date and end_date < start_date:
            raise BadRequestError("Project end date cannot be before its start date")
        old_values = jsonable_encoder(record_to_dict(record))
        department_changed = (
            "workspace_id" in changes and changes["workspace_id"] != record.workspace_id
        )
        new_workspace_id = changes.get("workspace_id", record.workspace_id)
        for field, value in changes.items():
            setattr(record, field, value)
        if department_changed:
            from app.modules.workspaces.models import (
                PlannerEvent,
                ResourceBooking,
                ScheduleOccurrence,
                ScheduleSeries,
            )

            await db.execute(
                update(PlannerEvent)
                .where(PlannerEvent.project_id == record.id)
                .values(workspace_id=new_workspace_id)
            )
            await db.execute(
                update(ScheduleSeries)
                .where(ScheduleSeries.project_id == record.id)
                .values(workspace_id=new_workspace_id)
            )
            planner_event_ids = select(PlannerEvent.id).where(
                PlannerEvent.project_id == record.id
            )
            schedule_series_ids = select(ScheduleSeries.id).where(
                ScheduleSeries.project_id == record.id
            )
            occurrence_ids = select(ScheduleOccurrence.id).where(
                ScheduleOccurrence.series_id.in_(schedule_series_ids)
            )
            await db.execute(
                update(ResourceBooking)
                .where(
                    (ResourceBooking.event_id.in_(planner_event_ids))
                    | (ResourceBooking.occurrence_id.in_(occurrence_ids))
                )
                .values(workspace_id=new_workspace_id)
            )
        record.last_modified_by = user.id
        await AuditLogService.log_event(
            db,
            entity="project",
            record_id=record.id,
            action="update",
            actor_id=user.id,
            old_values=old_values,
            new_values=jsonable_encoder(changes),
        )
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def remove_project_member(db: AsyncSession, user: Any, record: ProjectMember) -> None:
        """Remove a project member and audit it. Foreign-key failures become a conflict."""
        old_values = jsonable_encoder(record_to_dict(record))
        try:
            await db.delete(record)
            await db.flush()
        except IntegrityError as error:
            await db.rollback()
            raise ConflictError("This project member is referenced and cannot be removed") from error
        await AuditLogService.log_event(
            db,
            entity="project_member",
            record_id=old_values["id"],
            action="delete",
            actor_id=user.id,
            old_values=old_values,
            new_values=None,
        )
        await db.commit()

    @staticmethod
    async def delete_task(db: AsyncSession, user: Any, record: Task) -> None:
        """Delete a pre-review task, its operational dependents, and audit the deletion."""
        if record.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot be deleted")
        if record.status not in TASK_DELETABLE_STATUSES:
            raise ForbiddenError("Tasks cannot be deleted after they move beyond In Progress")
        if await db.scalar(
            select(Task.id).where(Task.parent_task_id == record.id).limit(1)
        ):
            raise ConflictError(
                "This task has subtasks and cannot be deleted until they are removed"
            )

        assignment_ids = list(
            (
                await db.scalars(
                    select(TaskAssignment.id).where(TaskAssignment.task_id == record.id)
                )
            ).all()
        )
        if assignment_ids and await db.scalar(
            select(TaskSubmission.id)
            .where(TaskSubmission.task_assignment_id.in_(assignment_ids))
            .limit(1)
        ):
            raise ConflictError("A task with submitted work cannot be deleted")

        old_values = record_to_dict(record)
        link_count = int(await db.scalar(
            select(func.count(TaskLink.id)).where(TaskLink.task_id == record.id)
        ) or 0)
        comment_count = int(await db.scalar(
            select(func.count(OcComment.id)).where(
                OcComment.reference_entity == "task",
                OcComment.reference_id == record.id,
            )
        ) or 0) + int(await db.scalar(
            select(func.count(CoreComment.id)).where(
                CoreComment.entity_name == "task",
                CoreComment.record_id == record.id,
            )
        ) or 0)
        notification_count = int(await db.scalar(
            select(func.count(Notification.id)).where(
                Notification.reference_entity == "task",
                Notification.reference_id == record.id,
            )
        ) or 0)
        old_values["deleted_dependents"] = {
            "assignments": len(assignment_ids),
            "links": link_count,
            "comments": comment_count,
            "notifications": notification_count,
        }

        await notify_task_watchers(db, record, exclude_user_id=user.id)
        try:
            if assignment_ids:
                await db.execute(
                    delete(TaskAssignment).where(TaskAssignment.id.in_(assignment_ids))
                )
            await db.execute(delete(TaskLink).where(TaskLink.task_id == record.id))
            await db.execute(
                delete(OcComment).where(
                    OcComment.reference_entity == "task",
                    OcComment.reference_id == record.id,
                )
            )
            await db.execute(
                delete(CoreComment).where(
                    CoreComment.entity_name == "task",
                    CoreComment.record_id == record.id,
                )
            )
            await db.execute(
                delete(Notification).where(
                    Notification.reference_entity == "task",
                    Notification.reference_id == record.id,
                )
            )
            await db.delete(record)
            await db.flush()
        except IntegrityError as error:
            await db.rollback()
            raise ConflictError(
                "This task is referenced by payroll or workflow records and cannot be deleted"
            ) from error
        await AuditLogService.log_event(
            db,
            entity="task",
            record_id=old_values["id"],
            action="delete",
            actor_id=user.id,
            old_values=old_values,
            new_values=None,
        )
        await db.commit()

    @staticmethod
    async def delete_task_type(db: AsyncSession, user: Any, record: TaskType) -> None:
        """Delete a task type that no task, rate, or other record references, and audit it."""
        old_values = record_to_dict(record)
        try:
            await db.delete(record)
            await db.flush()
        except IntegrityError as error:
            await db.rollback()
            raise ConflictError("This task type is in use and cannot be deleted") from error
        await AuditLogService.log_event(
            db,
            entity="task_type",
            record_id=old_values["id"],
            action="delete",
            actor_id=user.id,
            old_values=old_values,
            new_values=None,
        )
        await db.commit()

    @staticmethod
    async def update_task(
        db: AsyncSession,
        user: Any,
        record: Task,
        changes: dict[str, Any],
        commit: bool = True,
    ) -> Task:
        old_values = jsonable_encoder({key: getattr(record, key) for key in changes})
        for key, value in changes.items():
            setattr(record, key, value)
        record.last_modified_by = user.id
        await AuditLogService.log_event(
            db,
            entity="task",
            record_id=record.id,
            action="update",
            actor_id=user.id,
            old_values=old_values,
            new_values=jsonable_encoder(changes),
        )
        await notify_task_watchers(db, record, exclude_user_id=user.id)
        if commit:
            await db.commit()
            await db.refresh(record)
        return record

    @staticmethod
    async def create_task(
        db: AsyncSession,
        user: Any,
        data: dict[str, Any],
        commit: bool = True,
    ) -> Task:
        """Create a task, generate its key, and write an audit log."""
        project = await db.get(Project, data.get("project_id"))
        if not project:
            raise NotFoundError("Project", data.get("project_id"))
        task_type = await db.get(TaskType, data.get("task_type_id"))
        if not task_type:
            raise NotFoundError("Task Type", data.get("task_type_id"))
        ensure_task_type_matches_project(task_type, project)
        if data.get("workspace_id") not in (None, project.workspace_id):
            raise BadRequestError("Task department is derived from its project")
        data["workspace_id"] = project.workspace_id

        deliverable_url = data.pop("deliverable_url", None)
        if isinstance(deliverable_url, str):
            deliverable_url = deliverable_url.strip() or None
        deliverable_content = data.get("deliverable_content")
        if isinstance(deliverable_content, str):
            deliverable_content = deliverable_content.strip() or None
            data["deliverable_content"] = deliverable_content
        if deliverable_url or deliverable_content:
            submission_mode = getattr(task_type, "submission_mode", None) or "link"
            if deliverable_url and submission_mode != "link":
                raise BadRequestError(
                    "A starting deliverable link is only available for link-mode task types"
                )
            if deliverable_content and submission_mode != "text":
                raise BadRequestError(
                    "Starting deliverable content is only available for text-mode task types"
                )

        data["id"] = str(uuid4())
        workflow_initial = await WorkflowRepository(db).get_initial_state(
            "task", workspace_id=project.workspace_id
        )
        initial_status = workflow_initial or "to_do"
        # A deliverable attached at creation means work has already started.
        if (deliverable_url or deliverable_content) and initial_status == "to_do":
            initial_status = "in_progress"
        data["status"] = initial_status
        data.setdefault("priority", DEFAULT_TASK_PRIORITY)
        data["created_by"] = user.id
        data["last_modified_by"] = user.id

        record = await _insert(db, Task, data)
        if deliverable_url:
            await TaskSubmissionService._upsert_task_link(
                db, record.id, deliverable_url, user.id
            )
        await AuditLogService.log_event(
            db,
            entity="task",
            record_id=record.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        await notify_task_watchers(db, record, exclude_user_id=user.id)
        if commit:
            await db.commit()
            await db.refresh(record)
        return record

    # ------------------------------------------------------------------
    # Assignment lifecycle
    # ------------------------------------------------------------------
    @staticmethod
    async def next_assignment_index(db: AsyncSession, task_id: str) -> int:
        """Return the next available idx for a task assignment."""
        result = await db.execute(
            select(func.max(TaskAssignment.idx)).where(TaskAssignment.task_id == task_id)
        )
        max_idx = result.scalar() or 0
        return int(max_idx) + 1

    @staticmethod
    async def post_create_assignment(
        record: TaskAssignment,
        db: AsyncSession,
        user: Any,
        task: Task | None = None,
        deactivate_others: bool = True,
    ) -> Task | None:
        """Deactivate previous assignments, update task status, notify assignee.

        Multi-assignee subtasks pass ``deactivate_others=False`` so every
        assignee keeps an active assignment row.
        """
        task = task or await db.get(Task, record.task_id)
        if not task:
            return None
        if task.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot be reassigned")

        old_status = task.status
        now = datetime.utcnow()

        if deactivate_others:
            # Deactivate earlier active assignments for this task
            await db.execute(
                update(TaskAssignment)
                .where(
                    TaskAssignment.task_id == record.task_id,
                    TaskAssignment.id != record.id,
                    TaskAssignment.is_active == True,
                )
                .values(is_active=False, unassigned_at=now, status="reassigned")
            )

        new_status = old_status
        has_configured_workflow = bool(
            await WorkflowRepository(db).get_workflow(
                "task", workspace_id=task.workspace_id
            )
        )
        if old_status == "to_do" and not has_configured_workflow:
            new_status = "in_progress"
            task.status = new_status

        task.last_modified_by = user.id

        actor_name = await _notification_actor_name(db, user.id)
        await NotificationService.create_notification(
            db,
            user_id=record.user_id,
            reference_entity="task",
            reference_id=record.task_id,
            type="task_assigned",
            message=f"{actor_name} assigned you to “{task.title}”.",
            actor_id=user.id,
        )
        await notify_task_watchers(db, task, exclude_user_id=user.id)

        if old_status != new_status:
            await AuditLogService.log_event(
                db,
                entity="task",
                record_id=task.id,
                action="update",
                actor_id=user.id,
                old_values={"status": old_status},
                new_values={"status": new_status},
            )

        return task

    @staticmethod
    async def assign_task(
        db: AsyncSession, user: Any, task_id: str, user_id: str
    ) -> TaskAssignment:
        """Assign *task_id* to *user_id* and trigger the assignment side-effects."""
        task = await db.get(Task, task_id)
        if not task:
            raise NotFoundError("Task", task_id)
        if task.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot be reassigned")

        if task.status in {"approved", "closed", "cancelled"}:
            raise BadRequestError("Cannot assign a task that is already completed or cancelled")
        if task.parent_task_id:
            raise BadRequestError(
                "Subtask assignments are managed as a list through the subtask endpoint"
            )

        assignee = await db.get(User, user_id)
        if not assignee or not assignee.is_active:
            raise NotFoundError("User", user_id)
        project = await db.get(Project, task.project_id)
        if not project:
            raise NotFoundError("Project", task.project_id)
        if task.workspace_id != project.workspace_id:
            raise BadRequestError("Task department must match its project")
        task_type = await db.get(TaskType, task.task_type_id)
        if not task_type:
            raise BadRequestError("Task type must exist before assigning this task")
        from app.modules.payroll.models import UserTaskRate

        eligible = await db.scalar(
            select(UserTaskRate.id).where(
                UserTaskRate.user_id == user_id,
                UserTaskRate.task_type_id == task.task_type_id,
                UserTaskRate.is_assigned.is_(True),
            )
        )
        if not eligible:
            raise BadRequestError(
                "This employee is not set up for this task type. Add it on the Employees page first."
            )
        membership = await db.scalar(
            select(ProjectMember.id).where(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == user_id,
                ProjectMember.is_active.is_(True),
            )
        )
        if not membership:
            raise BadRequestError("Assignees must be active members of the project")

        idx = await ProjectTaskService.next_assignment_index(db, task_id)
        now = datetime.utcnow()

        data = {
            "id": str(uuid4()),
            "task_id": task_id,
            "user_id": user_id,
            "idx": idx,
            "assigned_by": user.id,
            "assigned_at": now,
            "is_active": True,
            "status": "active",
            "created_by": user.id,
            "last_modified_by": user.id,
        }

        record = await _insert(db, TaskAssignment, data)
        await ProjectTaskService.post_create_assignment(
            record, db, user, task=task
        )

        await AuditLogService.log_event(
            db,
            entity="task_assignment",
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
    async def list_assignments(
        db: AsyncSession,
        task_id: str,
        page: int = 1,
        page_size: int = 50,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Return paginated assignments for a task."""
        task = await db.get(Task, task_id)
        if not task:
            raise NotFoundError("Task", task_id)

        q = select(TaskAssignment).where(TaskAssignment.task_id == task_id)
        if user_id:
            q = q.where(TaskAssignment.user_id == user_id)
        q = q.order_by(TaskAssignment.idx)
        total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar()
        records = (
            await db.execute(q.offset((page - 1) * page_size).limit(page_size))
        ).scalars().all()

        return {
            "data": [record_to_dict(r) for r in records],
            "total": total,
            "page": page,
            "page_size": page_size,
        }


QUICK_ADD_SUBTASK_NAMES = (
    "Writing",
    "Arrangement",
    "Recording",
    "Mixing and mastering",
)


class SubtaskService:
    """Application helpers for album_ep subtasks.

    A subtask is a task row whose ``parent_task_id`` points at the song task.
    Only projects of type ``album_ep`` may have subtasks. Unlike top-level
    tasks, a subtask can keep several active assignees at once, and only
    users with task-management rights (system administrators, the project
    manager, or project members with the manager role) may change them.
    """

    @staticmethod
    async def can_manage_assignments(db: AsyncSession, user: Any, project: Project) -> bool:
        """Whether the user has task-management rights on this project."""
        from app.modules.workspaces.services import WorkspaceService

        if WorkspaceService.is_admin(
            getattr(user, "roles", []) or [], getattr(user, "is_superuser", False)
        ):
            return True
        if project.manager_id and project.manager_id == getattr(user, "id", None):
            return True
        return bool(
            await db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project.id,
                    ProjectMember.user_id == getattr(user, "id", None),
                    ProjectMember.role == "manager",
                    ProjectMember.is_active.is_(True),
                )
            )
        )

    @staticmethod
    async def _require_parent(db: AsyncSession, parent_task_id: str) -> tuple[Task, Project]:
        """Load the parent task and its project, enforcing the album_ep rule."""
        parent = await db.get(Task, parent_task_id)
        if not parent:
            raise NotFoundError("Task", parent_task_id)
        if parent.parent_task_id:
            raise BadRequestError("Subtasks cannot have their own subtasks")
        project = await db.get(Project, parent.project_id)
        if not project:
            raise NotFoundError("Project", parent.project_id)
        if project.project_type != "album_ep":
            raise BadRequestError(
                "Subtasks can only be added to tasks in an Album / EP project"
            )
        return parent, project

    @staticmethod
    async def _validate_assignees(
        db: AsyncSession, project: Project, assignee_ids: list[str]
    ) -> list[str]:
        """Every assignee must be an active user and active project member."""
        unique_ids = list(dict.fromkeys(assignee_ids))
        for assignee_id in unique_ids:
            assignee = await db.get(User, assignee_id)
            if not assignee or not assignee.is_active:
                raise BadRequestError("Every assignee must be an active user")
            membership = await db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project.id,
                    ProjectMember.user_id == assignee_id,
                    ProjectMember.is_active.is_(True),
                )
            )
            if not membership:
                raise BadRequestError(
                    "Assignees must be active members of the project"
                )
        return unique_ids

    @staticmethod
    async def _add_assignment(
        db: AsyncSession, user: Any, task: Task, assignee_id: str
    ) -> TaskAssignment:
        """Add one active assignee without deactivating the others."""
        idx = await ProjectTaskService.next_assignment_index(db, task.id)
        now = datetime.utcnow()
        record = await _insert(
            db,
            TaskAssignment,
            {
                "id": str(uuid4()),
                "task_id": task.id,
                "user_id": assignee_id,
                "idx": idx,
                "assigned_by": user.id,
                "assigned_at": now,
                "is_active": True,
                "status": "active",
                "created_by": user.id,
                "last_modified_by": user.id,
            },
        )
        await ProjectTaskService.post_create_assignment(
            record, db, user, task=task, deactivate_others=False
        )
        await AuditLogService.log_event(
            db,
            entity="task_assignment",
            record_id=record.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        return record

    @staticmethod
    async def create_subtask(
        db: AsyncSession,
        user: Any,
        parent_task_id: str,
        data: dict[str, Any],
        commit: bool = True,
    ) -> Task:
        """Create a subtask under an album_ep song task."""
        parent, project = await SubtaskService._require_parent(db, parent_task_id)
        assignee_ids = list(data.pop("assignee_ids", None) or [])
        if not await SubtaskService.can_manage_assignments(db, user, project):
            raise ForbiddenError("Only project managers can define subtasks")
        unique_ids = await SubtaskService._validate_assignees(db, project, assignee_ids)

        data["project_id"] = parent.project_id
        data["workspace_id"] = parent.workspace_id
        data["parent_task_id"] = parent.id
        record = await ProjectTaskService.create_task(db, user, data, commit=False)
        for assignee_id in unique_ids:
            await SubtaskService._add_assignment(db, user, record, assignee_id)
        if commit:
            await db.commit()
            await db.refresh(record)
        return record

    @staticmethod
    async def list_subtasks(db: AsyncSession, parent_task_id: str) -> list[Task]:
        """Return the subtasks of one parent task, in creation order."""
        parent = await db.get(Task, parent_task_id)
        if not parent:
            raise NotFoundError("Task", parent_task_id)
        rows = await db.scalars(
            select(Task)
            .where(Task.parent_task_id == parent_task_id)
            .order_by(Task.created_at.asc(), Task.id.asc())
        )
        return list(rows.all())

    @staticmethod
    async def update_subtask(
        db: AsyncSession,
        user: Any,
        subtask: Task,
        changes: dict[str, Any],
        assignee_ids: list[str] | None,
    ) -> Task:
        """Edit subtask fields and, separately, replace its active assignees.

        Both kinds of change are reserved to users with task-management
        rights: subtasks are defined by the project manager.
        """
        if subtask.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot be edited")
        project = await db.get(Project, subtask.project_id)
        if not project:
            raise NotFoundError("Project", subtask.project_id)
        if not await SubtaskService.can_manage_assignments(db, user, project):
            raise ForbiddenError("Only project managers can change subtask assignments")
        if changes.get("task_type_id"):
            task_type = await db.get(TaskType, changes["task_type_id"])
            if not task_type:
                raise BadRequestError("Task type must exist")
            if changes["task_type_id"] != subtask.task_type_id:
                ensure_task_type_matches_project(task_type, project)
        if changes.get("category_id"):
            from app.modules.project_tasks.models import TaskCategory

            if not await db.get(TaskCategory, changes["category_id"]):
                raise BadRequestError("Task category must exist")
        unique_ids: list[str] | None = None
        if assignee_ids is not None:
            unique_ids = await SubtaskService._validate_assignees(db, project, assignee_ids)
        if changes:
            await ProjectTaskService.update_task(db, user, subtask, changes, commit=False)
        if unique_ids is not None:
            active = list(
                (
                    await db.scalars(
                        select(TaskAssignment).where(
                            TaskAssignment.task_id == subtask.id,
                            TaskAssignment.is_active.is_(True),
                        )
                    )
                ).all()
            )
            active_user_ids = {assignment.user_id for assignment in active}
            now = datetime.utcnow()
            removed = [a for a in active if a.user_id not in unique_ids]
            for assignment in removed:
                assignment.is_active = False
                assignment.unassigned_at = now
                assignment.status = "reassigned"
                assignment.last_modified_by = user.id
                await AuditLogService.log_event(
                    db,
                    entity="task_assignment",
                    record_id=assignment.id,
                    action="update",
                    actor_id=user.id,
                    old_values={"is_active": True, "status": "active"},
                    new_values={"is_active": False, "status": "reassigned"},
                )
            for assignee_id in unique_ids:
                if assignee_id not in active_user_ids:
                    await SubtaskService._add_assignment(db, user, subtask, assignee_id)
            if removed or active_user_ids != set(unique_ids):
                await notify_task_watchers(db, subtask, exclude_user_id=user.id)
        await db.commit()
        await db.refresh(subtask)
        return subtask

    @staticmethod
    async def quick_add_subtasks(
        db: AsyncSession, user: Any, parent_task_id: str
    ) -> list[Task]:
        """Create the four canonical subtasks in order, idempotently.

        Existing task types are reused by name; missing ones are created.
        A second run creates no duplicates.
        """
        parent, project = await SubtaskService._require_parent(db, parent_task_id)
        if not await SubtaskService.can_manage_assignments(db, user, project):
            raise ForbiddenError("Only project managers can quick-add subtasks")

        existing_types = list(
            (
                await db.scalars(
                    select(TaskType).where(
                        func.lower(TaskType.name).in_(
                            [name.lower() for name in QUICK_ADD_SUBTASK_NAMES]
                        ),
                        TaskType.superseded_by.is_(None),
                    )
                )
            ).all()
        )
        def reusable_scope(task_type: TaskType) -> bool:
            return task_type.project_type in (None, "album_ep")

        def scope_priority(task_type: TaskType) -> int:
            return 0 if task_type.project_type == "album_ep" else 1

        type_by_name: dict[str, TaskType] = {}
        for task_type in sorted(
            (task_type for task_type in existing_types if task_type.name and reusable_scope(task_type)),
            key=lambda task_type: (task_type.name.lower(), scope_priority(task_type), task_type.created_at or datetime.min),
        ):
            type_by_name.setdefault(task_type.name.lower(), task_type)

        existing_subtask_type_ids = set(
            (
                await db.scalars(
                    select(Task.task_type_id).where(Task.parent_task_id == parent.id)
                )
            ).all()
        )

        created: list[Task] = []
        for name in QUICK_ADD_SUBTASK_NAMES:
            task_type = type_by_name.get(name.lower())
            if task_type is None:
                task_type = await _insert(
                    db,
                    TaskType,
                    {
                        "id": str(uuid4()),
                        "name": name,
                        "unit": "per_task",
                        "requires_approval": True,
                        "submission_mode": "link",
                        "project_type": "album_ep",
                        "created_by": user.id,
                        "last_modified_by": user.id,
                    },
                )
                type_by_name[name.lower()] = task_type
                await AuditLogService.log_event(
                    db,
                    entity="task_type",
                    record_id=task_type.id,
                    action="create",
                    actor_id=user.id,
                    old_values=None,
                    new_values=record_to_dict(task_type),
                )
            if task_type.id in existing_subtask_type_ids:
                continue
            subtask = await SubtaskService.create_subtask(
                db,
                user,
                parent.id,
                {"title": name, "task_type_id": task_type.id, "assignee_ids": []},
                commit=False,
            )
            existing_subtask_type_ids.add(task_type.id)
            created.append(subtask)
        await db.commit()
        return created


class TaskSubmissionService:
    """Application helpers for task submissions and revision chains."""

    @staticmethod
    async def next_submission_version(db: AsyncSession, task_assignment_id: str) -> int:
        """Return the next version number for submissions on this assignment."""
        result = await db.execute(
            select(func.max(TaskSubmission.version)).where(
                TaskSubmission.task_assignment_id == task_assignment_id
            )
        )
        return (result.scalar() or 0) + 1

    @staticmethod
    async def create_submission(
        db: AsyncSession,
        user: Any,
        data: dict[str, Any],
        allow_empty_deliverable: bool = False,
    ) -> TaskSubmission:
        """Create a task submission against an active assignment.

        Real-world rules:
        - Only the assigned user (or a superuser) can submit.
        - The assignment must be active and the task not already closed.
        - The version is auto-incremented. The previous submission is the assignment's latest one, derived here and never taken from the client.
        - Submitting moves the task to ``for_review`` and notifies the project manager.
        """
        assignment_id = data.get("task_assignment_id")
        assignment = await db.get(TaskAssignment, assignment_id)
        if not assignment:
            raise NotFoundError("Task Assignment", assignment_id)

        if assignment.user_id != user.id and not getattr(user, "is_superuser", False):
            raise ForbiddenError("You can only submit work for tasks assigned to you")
        if assignment.status != "active":
            raise BadRequestError("Cannot submit work for an inactive assignment")

        task = await db.get(Task, assignment.task_id)
        if not task:
            raise NotFoundError("Task", assignment.task_id)
        if task.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot receive new submissions")
        if not task.parent_task_id and await db.scalar(
            select(Task.id).where(Task.parent_task_id == task.id).limit(1)
        ):
            raise BadRequestError(
                "A song with subtasks is reviewed through its subtasks; "
                "submit work on the subtask instead"
            )
        project = await db.get(Project, task.project_id)
        if not project or task.workspace_id != project.workspace_id:
            raise BadRequestError("Task department must match its project")
        task_type = await db.get(TaskType, task.task_type_id)
        if not task_type:
            raise BadRequestError("Task type must exist before submitting work")
        if task.status in {"approved", "closed", "cancelled"}:
            raise BadRequestError("Cannot submit work for a completed or cancelled task")
        workflow, transition = await _find_task_transition(
            db, user, task, ("submit_for_review", "submit")
        )
        if not workflow and task.status not in {"in_progress"}:
            raise BadRequestError(
                "Work can only be submitted while the task is in progress"
            )
        if not getattr(user, "is_superuser", False):
            project_membership = await db.scalar(
                select(ProjectMember.id).where(
                    ProjectMember.project_id == project.id,
                    ProjectMember.user_id == user.id,
                    ProjectMember.is_active.is_(True),
                )
            )
            if not project_membership:
                raise ForbiddenError("You must be an active project member to submit")

        previous_submission = await db.scalar(
            select(TaskSubmission)
            .where(TaskSubmission.task_assignment_id == assignment_id)
            .order_by(TaskSubmission.version.desc())
            .limit(1)
        )
        previous_submission_id = previous_submission.id if previous_submission else None

        submission_mode = getattr(task_type, "submission_mode", None) or "link"
        if task.integration_kind == "press_release" and submission_mode != "text":
            raise BadRequestError("Press-release tasks must use text submissions")
        external_link = data.get("external_link")
        if isinstance(external_link, str):
            external_link = external_link.strip() or None
        content = data.get("content")
        if isinstance(content, str):
            content = content.strip() or None
        if submission_mode == "none":
            external_link = None
            data["content"] = None
            data["external_link"] = None
        elif submission_mode == "text":
            if not content:
                content = task.deliverable_content
            if not content and not allow_empty_deliverable:
                raise BadRequestError("Pasted content is required for this task type")
            data["content"] = content
            data["external_link"] = None
        else:
            if not external_link:
                external_link = await TaskSubmissionService._current_deliverable_link(
                    db, assignment
                )
            if not external_link and not allow_empty_deliverable:
                raise BadRequestError("A submission link is required for this task type")
            data["external_link"] = external_link
            data["content"] = None

        version = await TaskSubmissionService.next_submission_version(db, assignment_id)

        now = datetime.utcnow()
        data.update(
            {
                "id": str(uuid4()),
                "task_assignment_id": assignment_id,
                "version": version,
                "previous_submission_id": previous_submission_id,
                "submitted_by": user.id,
                "submitted_at": now,
                "status": "submitted",
                "created_by": user.id,
                "last_modified_by": user.id,
            }
        )

        record = await _insert(db, TaskSubmission, data)
        if submission_mode != "text" and external_link:
            await TaskSubmissionService._upsert_task_link(
                db, task.id, external_link, user.id
            )
        old_task_status = task.status
        if transition:
            await _apply_task_workflow_transition(db, user, task, transition)
        else:
            task.status = "for_review"
            task.last_modified_by = user.id

        await AuditLogService.log_event(
            db,
            entity="task_submission",
            record_id=record.id,
            action="submit",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        if old_task_status != task.status:
            await AuditLogService.log_event(
                db,
                entity="task",
                record_id=task.id,
                action="update",
                actor_id=user.id,
                old_values={"status": old_task_status},
                new_values={"status": task.status},
            )

        project = await db.get(Project, task.project_id)
        manager_id = project.manager_id if project else None
        if manager_id:
            actor_name = await _notification_actor_name(db, user.id)
            await NotificationService.create_notification(
                db,
                user_id=manager_id,
                reference_entity="task_submission",
                reference_id=record.id,
                type="submission_reviewed",
                message=f"{actor_name} submitted v{version} of “{task.title}” for review.",
                actor_id=user.id,
            )

        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def _current_deliverable_link(
        db: AsyncSession, assignment: TaskAssignment
    ) -> str | None:
        """Return the task's current link: latest submission link, else the task link."""
        latest = await db.scalar(
            select(TaskSubmission.external_link)
            .join(TaskAssignment, TaskSubmission.task_assignment_id == TaskAssignment.id)
            .where(
                TaskAssignment.task_id == assignment.task_id,
                TaskSubmission.external_link.is_not(None),
                TaskSubmission.external_link != "",
            )
            .order_by(TaskSubmission.version.desc(), TaskSubmission.submitted_at.desc())
            .limit(1)
        )
        if latest:
            return latest
        return await db.scalar(
            select(TaskLink.url)
            .where(TaskLink.task_id == assignment.task_id)
            .order_by(TaskLink.updated_at.desc())
            .limit(1)
        )

    @staticmethod
    async def _upsert_task_link(
        db: AsyncSession, task_id: str, url: str, user_id: str
    ) -> TaskLink:
        """Create or update the task's single current deliverable link."""
        link = await db.scalar(
            select(TaskLink)
            .where(TaskLink.task_id == task_id)
            .order_by(TaskLink.updated_at.desc(), TaskLink.id.desc())
            .limit(1)
        )
        if link:
            link.url = url
            link.last_modified_by = user_id
            return link

        return await _insert(
            db,
            TaskLink,
            {
                "id": str(uuid4()),
                "task_id": task_id,
                "url": url,
                "label": "Submitted deliverable",
                "created_by": user_id,
                "last_modified_by": user_id,
            },
        )


class TaskApprovalService:
    """Application helpers for reviewing and approving task submissions."""

    @staticmethod
    async def next_approval_index(db: AsyncSession, submission_id: str) -> int:
        """Return the next approval index for a submission."""
        result = await db.execute(
            select(func.max(TaskApproval.idx)).where(
                TaskApproval.task_submission_id == submission_id
            )
        )
        return (result.scalar() or 0) + 1

    @staticmethod
    def _resolve_task_status(decision: str) -> str:
        if decision == "approved":
            return "approved"
        if decision == "needs_revision":
            return "in_progress"
        if decision == "rejected":
            return "in_progress"
        raise BadRequestError("Invalid approval decision")

    @staticmethod
    async def create_approval(
        db: AsyncSession,
        user: Any,
        submission_id: str,
        decision: str,
        remarks: str | None = None,
    ) -> TaskApproval:
        """Record a review decision and update related statuses.

        Real-world rules:
        - Decisions are ``approved``, ``rejected``, or ``needs_revision``.
        - Remarks are mandatory for rejection or revision requests.
        - Finalized submissions cannot be reviewed again.
        - Approval credits the user in the Ledger.
        - Every decision writes an AuditLog and notifies the user.
        """
        if decision not in {"approved", "rejected", "needs_revision"}:
            raise BadRequestError("Decision must be approved, rejected, or needs_revision")
        if decision in {"rejected", "needs_revision"} and not remarks:
            raise BadRequestError("Remarks are required for rejected or needs_revision decisions")

        submission = await db.scalar(
            select(TaskSubmission)
            .where(TaskSubmission.id == submission_id)
            .with_for_update()
        )
        if not submission:
            raise NotFoundError("Task Submission", submission_id)

        assignment = await db.get(TaskAssignment, submission.task_assignment_id)
        if not assignment:
            raise NotFoundError("Task Assignment", submission.task_assignment_id)
        task = await db.scalar(
            select(Task).where(Task.id == assignment.task_id).with_for_update()
        )
        if not task:
            raise NotFoundError("Task", assignment.task_id)
        project = await db.get(Project, task.project_id)
        if not project:
            raise NotFoundError("Project", task.project_id)
        if not await is_task_reviewer(db, user, project):
            raise ForbiddenError("Only project managers can review submissions")
        if task.payroll_period_id:
            raise ConflictError("A payroll-locked task cannot be re-approved")

        # An approved subtask may be sent back before payroll lock: the
        # reversal keeps the approved pay snapshot immutable and writes a
        # compensating ledger entry instead of rewriting history. Ordinary
        # top-level tasks stay final once approved or rejected.
        is_subtask_reversal = (
            submission.status == "approved"
            and decision in {"rejected", "needs_revision"}
            and bool(task.parent_task_id)
        )
        if submission.status in {"approved", "rejected"} and not is_subtask_reversal:
            raise BadRequestError("Submission has already been finalized")
        if not task.parent_task_id and await db.scalar(
            select(Task.id).where(Task.parent_task_id == task.id).limit(1)
        ):
            raise BadRequestError(
                "A song with subtasks can only be approved through its "
                "subtask reviews, not directly"
            )

        review_actions = {
            "approved": ("approve",),
            "needs_revision": ("revise",),
            "rejected": ("revise",),
        }
        if is_subtask_reversal:
            # A subtask sent back after approval leaves the approved state
            # directly: the canonical task workflow intentionally has no user
            # 'revise' transition out of approved (only the system close), so
            # the reversal must not depend on a workflow transition. The
            # fallback path below moves the subtask back to in_progress.
            workflow, transition = None, None
        else:
            workflow, transition = await _find_task_transition(
                db, user, task, review_actions[decision]
            )

        idx = await TaskApprovalService.next_approval_index(db, submission_id)
        now = datetime.utcnow()

        data = {
            "id": str(uuid4()),
            "task_submission_id": submission_id,
            "idx": idx,
            "approver_id": user.id,
            "decision": decision,
            "remarks": remarks,
            "decided_at": now,
            "created_by": user.id,
            "last_modified_by": user.id,
        }
        record = await _insert(db, TaskApproval, data)
        press_payload = None
        if decision == "approved" and task.integration_kind == "press_release":
            project = await db.get(Project, task.project_id)
            if not project:
                raise NotFoundError("Project", task.project_id)
            press_payload = press_submission_payload(task, project, submission, record)
            existing_outbox = await db.scalar(
                select(BahandiPressOutbox.id).where(
                    BahandiPressOutbox.source_task_id == task.id
                )
            )
            if not existing_outbox:
                db.add(
                    BahandiPressOutbox(
                        source_task_id=task.id,
                        source_submission_id=submission.id,
                        payload=press_payload,
                    )
                )

        old_submission_status = submission.status
        submission.status = decision
        submission.last_modified_by = user.id

        old_task_status = task.status
        if transition:
            await _apply_task_workflow_transition(db, user, task, transition)
        else:
            new_task_status = TaskApprovalService._resolve_task_status(decision)
            if task.status != new_task_status:
                task.status = new_task_status
                task.last_modified_by = user.id

        if decision == "approved":
            task_type = await db.get(TaskType, task.task_type_id)

            from app.modules.payroll.services import PayrollService

            applied_rate = await PayrollService.resolve_rate(
                db, task_type, assignment.user_id
            )
            applied_rate, applied_quantity, applied_amount = (
                PayrollService.resolve_snapshot(applied_rate)
            )
            submission.approved_rate = applied_rate
            submission.approved_quantity = applied_quantity
            submission.approved_amount = applied_amount
            task.approved_by = user.id
            task.approved_at = datetime.now(timezone.utc)
            if task.pay_amount is None:
                task.pay_amount = applied_amount

            await LedgerService.create_ledger_entry(
                db,
                reference_entity="task_submission",
                reference_id=submission.id,
                user_id=assignment.user_id,
                amount=applied_amount,
                entry_type="credit",
                description=f"Credit for approved submission {submission.id} on task {task.id}",
                period=datetime.utcnow().date(),
                created_by=user.id,
            )

        if is_subtask_reversal:
            # Keep the submission's approved_rate/approved_quantity/approved_amount
            # snapshot immutable; clear the task's approval fields so a later
            # approval snapshots correctly, and reverse the prior credit.
            prior_amount = submission.approved_amount
            task.pay_amount = None
            task.approved_by = None
            task.approved_at = None
            if prior_amount is not None and prior_amount > 0:
                await LedgerService.create_ledger_entry(
                    db,
                    reference_entity="task_submission",
                    reference_id=submission.id,
                    user_id=assignment.user_id,
                    amount=-prior_amount,
                    entry_type="credit_reversal",
                    description=(
                        f"Reversal of credit for approved submission {submission.id} "
                        f"on task {task.id}"
                    ),
                    period=datetime.utcnow().date(),
                    created_by=user.id,
                )

        await AuditLogService.log_event(
            db,
            entity="task_submission",
            record_id=submission.id,
            action="update",
            actor_id=user.id,
            old_values={"status": old_submission_status},
            new_values={"status": submission.status},
        )
        if old_task_status != task.status:
            await AuditLogService.log_event(
                db,
                entity="task",
                record_id=task.id,
                action="update",
                actor_id=user.id,
                old_values={"status": old_task_status},
                new_values={"status": task.status},
            )

        await NotificationService.create_notification(
            db,
            user_id=assignment.user_id,
            reference_entity="task_submission",
            reference_id=submission.id,
            type="revision_requested" if decision == "needs_revision" else "submission_reviewed",
            message=await TaskApprovalService._notification_message(db, user.id, decision, task, remarks),
            actor_id=user.id,
        )

        if task.parent_task_id:
            await TaskApprovalService.rollup_parent_status(db, user, task)

        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def rollup_parent_status(
        db: AsyncSession, user: Any, subtask: Task
    ) -> None:
        """Derive the parent song's status from its subtasks.

        Runs inside the review transaction (the caller commits): the parent row
        is locked with ``with_for_update`` and its status becomes ``approved``
        only when every subtask is approved, otherwise ``in_progress``.
        Payroll-locked, closed, or cancelled parents are never touched, and the
        rollup never credits pay — it only sets approval metadata on the parent.
        """
        if not subtask.parent_task_id:
            return
        parent = await db.scalar(
            select(Task).where(Task.id == subtask.parent_task_id).with_for_update()
        )
        if not parent:
            return
        if parent.payroll_period_id or parent.status in {"closed", "cancelled"}:
            return
        statuses = list(
            (
                await db.scalars(
                    select(Task.status).where(Task.parent_task_id == parent.id)
                )
            ).all()
        )
        if not statuses:
            return
        derived = "approved" if all(status == "approved" for status in statuses) else "in_progress"
        if parent.status == derived:
            return
        old_status = parent.status
        parent.status = derived
        parent.last_modified_by = user.id
        if derived == "approved":
            parent.approved_by = user.id
            parent.approved_at = datetime.now(timezone.utc)
        else:
            parent.approved_by = None
            parent.approved_at = None
        await log_workflow_transition(
            entity_type="task",
            record_id=parent.id,
            previous_state=old_status,
            next_state=derived,
            action="approve" if derived == "approved" else "revise",
            changed_by=get_user_id(user),
            db=db,
            triggered_by_entity_type="task",
            triggered_by_record_id=subtask.id,
            notes="Song status rolled up from its subtasks",
        )
        await AuditLogService.log_event(
            db,
            entity="task",
            record_id=parent.id,
            action="update",
            actor_id=user.id,
            old_values={"status": old_status},
            new_values={"status": derived},
        )
        await notify_task_watchers(db, parent, exclude_user_id=get_user_id(user))

    @staticmethod
    async def _calculate_submission_amount(
        db: AsyncSession, task: Task, submission: TaskSubmission
    ):
        """Return the approved snapshot amount; live rates never rewrite approvals."""
        if submission.approved_amount is None:
            raise BadRequestError("Approved submission is missing its pay snapshot")
        return submission.approved_amount

    @staticmethod
    async def _notification_message(
        db: AsyncSession,
        actor_id: str,
        decision: str,
        task: Task,
        remarks: str | None,
    ) -> str:
        actor_name = await _notification_actor_name(db, actor_id)
        if decision == "needs_revision":
            base = f"{actor_name} sent your submission for “{task.title}” back for revision."
        else:
            action = decision.replace("_", " ")
            base = f"{actor_name} {action} your submission for “{task.title}”."
        if remarks:
            return f"{base} Remarks: {remarks}"
        return base
