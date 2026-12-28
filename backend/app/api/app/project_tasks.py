"""
Project & Task Management app endpoints.

Higher-level routes for task creation, assignment, and assignment listing.
Entities project and task_type are intentionally managed through the generic
entity CRUD kernel; this module exposes the task-specific workflow helpers.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, TypeVar
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, Query
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import JSON, func, select
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_rbac_service, get_row_scope_service, get_workflow_repo, require_permission
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.modules.collaboration_audit.services import AuditLogService
from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.framework.models.auth import User
from app.application.services.avatar_service import avatar_url_for
from app.core.framework.models.infrastructure import WorkflowLedger
from app.core.security import require_authenticated_user, CurrentUser
from app.core.serialization import record_to_dict
from app.modules.project_tasks.schemas import (
    ProjectListItem,
    ProjectUpdate,
    ProjectCreate,
    ProjectRead,
    TaskApprovalCreate,
    TaskApprovalRead,
    TaskAssignmentCreate,
    TaskAssignmentRead,
    TaskCreate,
    TaskDeliverable,
    TaskListItem,
    TaskListPage,
    TaskRead,
    TaskSubmissionCreate,
    TaskSubmissionListItem,
    TaskSubmissionRead,
    TaskSummaryRead,
    ProjectMemberAvatar,
    ProjectMemberCreate,
    ProjectMemberListItem,
    ProjectMemberUpdate,
    TaskCategoryCreate,
    TaskCategoryListItem,
    TaskCategoryUpdate,
    TaskLinkCreate,
    TaskLinkListItem,
    TaskLinkUpdate,
    TaskTypeCreate,
    TaskTypeListItem,
    TaskTypeUpdate,
    TaskUpdate,
    SubtaskAssigneeRead,
    SubtaskCreate,
    SubtaskRead,
    SubtaskUpdate,
)
from app.modules.project_tasks.services import (
    ProjectTaskService,
    SubtaskService,
    ensure_task_type_matches_project,
    TaskApprovalService,
    TaskSubmissionService,
    is_task_reviewer,
)
from app.modules.project_tasks.queries import active_assignee_display_select
from app.modules.project_tasks.models import (
    Project,
    ProjectMember,
    Task,
    TaskApproval,
    TaskAssignment,
    TaskLink,
    TaskSubmission,
    TaskCategory,
    TaskType,
)
from app.modules.workspaces.services import WorkspaceService
from app.api.schemas.envelope import DataResponse, ListPage
from app.schemas.base import ActionResponse

router = APIRouter(prefix="/project-tasks", tags=["project-tasks"])


async def _check_task_creator(
    current_user: CurrentUser,
    db: AsyncSession,
    project: Project,
    requested_workspace_id: str | None,
) -> None:
    if WorkspaceService.is_admin(
        current_user.roles, current_user.is_superuser
    ):
        return
    if project.manager_id == current_user.id:
        return
    if await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.is_active.is_(True),
        )
    ):
        return
    raise ForbiddenError("Project membership is required to create tasks")


async def _check_project_membership_manager(
    current_user: CurrentUser,
    db: AsyncSession,
    project: Project,
    requested_workspace_id: str | None,
) -> None:
    if WorkspaceService.is_admin(
        current_user.roles, current_user.is_superuser
    ):
        return
    if project.manager_id == current_user.id:
        return
    project_manager = await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.role == "manager",
            ProjectMember.is_active.is_(True),
        )
    )
    if not project_manager:
        raise ForbiddenError("Only project managers can manage project members")


async def _check_submission_reviewer(
    current_user: CurrentUser,
    rbac: RBACAppService,
    db: AsyncSession,
    project: Project,
    requested_workspace_id: str | None,
) -> None:
    if not await is_task_reviewer(db, current_user, project):
        raise ForbiddenError("Only project managers can review submissions")


async def _check_task_assignment_access(
    current_user: CurrentUser,
    rbac: RBACAppService,
    db: AsyncSession,
    project: Project,
    task_workspace_id: str,
    assignee_id: str,
    requested_workspace_id: str | None,
) -> None:
    if WorkspaceService.is_admin(
        current_user.roles, current_user.is_superuser
    ):
        return

    project_manager = project.manager_id == current_user.id or await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.role == "manager",
            ProjectMember.is_active.is_(True),
        )
    )
    if project_manager:
        return

    if assignee_id != current_user.id:
        raise ForbiddenError("Only project managers can assign tasks to other users")
    project_member = await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.is_active.is_(True),
        )
    )
    if not project_member:
        raise ForbiddenError("You can only assign yourself to a project task")


@router.get("/projects/{project_id}/member-candidates")
async def list_project_member_candidates(
    project_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    project = await db.get(Project, project_id)
    if not project:
        raise ForbiddenError("Project is unavailable")
    await _check_project_membership_manager(
        current_user, db, project, workspace_id
    )

    rows = (
        await db.execute(
            select(User)
            .where(User.is_active.is_(True))
            .order_by(User.full_name, User.email)
        )
    ).scalars().all()

    users: dict[str, dict[str, Any]] = {}
    for user in rows:
        users[user.id] = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name or user.username,
            "nickname": user.nickname,
            "avatar_url": avatar_url_for(user.avatar_path),
            "is_active": user.is_active,
            "memberships": [],
        }

    return ActionResponse(
        status="success",
        message="Project member candidates retrieved",
        data=list(users.values()),
    )


_MY_TASKS_STATE_STATUSES: dict[str, set[str]] = {
    "to_do": {"to_do"},
    "draft_assigned": {"pending", "draft", "draft_assigned"},
    "in_progress": {"in_progress"},
    "for_review": {"submitted", "for_review"},
    "needs_revision": {"needs_revision"},
    "approved": {"approved"},
    "closed": {"closed", "approved", "cancelled"},
}


@router.get("/my-tasks", response_model=TaskListPage)
async def list_my_tasks(
    status: str = Query("active", pattern="^(active|completed|all)$"),
    project_id: str | None = Query(None),
    assignee_id: str | None = Query(None),
    assignee_ids: list[str] | None = Query(None),
    state: str | None = Query(None),
    states: list[str] | None = Query(None),
    task_type_ids: list[str] | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Return tasks for the signed-in user or one or more scoped assignees."""
    active_states = {
        "pending",
        "draft",
        "draft_assigned",
        "to_do",
        "in_progress",
        "submitted",
        "for_review",
        "needs_revision",
    }
    completed_states = {"approved", "closed", "cancelled"}
    requested_assignee_ids = assignee_ids or (
        [assignee_id] if assignee_id else []
    )
    target_assignee_ids = list(
        dict.fromkeys(
            requested_id
            for requested_id in requested_assignee_ids
            if requested_id
        )
    ) or [current_user.id]
    query = select(Task).where(
        Task.id.in_(
            select(TaskAssignment.task_id).where(
                TaskAssignment.user_id.in_(target_assignee_ids),
                TaskAssignment.is_active.is_(True),
            )
        )
    )
    if any(assignee_id != current_user.id for assignee_id in target_assignee_ids):
        query = await row_scope_service.apply_scope_to_query(
            query,
            Task,
            "task",
            current_user.id,
            current_user.role_ids,
            current_user.roles,
            current_user.is_superuser,
        )
    if status != "all":
        query = query.where(
            Task.status.in_(
                active_states if status == "active" else completed_states
            )
        )
    if project_id and project_id != "all":
        query = query.where(Task.project_id == project_id)
    if task_type_ids:
        query = query.where(Task.task_type_id.in_(task_type_ids))
    requested_state_filters = set(states or [])
    if state:
        requested_state_filters.add(state)
    requested_state_filters.discard("all")
    state_statuses = set().union(
        *(
            _MY_TASKS_STATE_STATUSES.get(state_filter, set())
            for state_filter in requested_state_filters
        )
    )
    if state_statuses:
        query = query.where(Task.status.in_(state_statuses))
    if search:
        query = query.where(Task.title.ilike(f"%{search.strip()}%"))

    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = await _task_page_rows(db, query, page, page_size)
    summaries = await _build_task_summaries(
        db, [task.id for task, _ in rows], {task.id: _latest_link_url(links) for task, links in rows}
    )
    return {
        "status": "success",
        "data": [_task_list_item(task, summaries[task.id], links) for task, links in rows],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


def _task_list_item(task: Task, summary: dict[str, Any], links: list[dict[str, Any]] | None) -> TaskListItem:
    """One table row: the task plus its links, active assignee, and current deliverable."""
    return _task_model(
        TaskListItem,
        task,
        links=links or [],
        project_name=summary["project_name"],
        task_type_name=summary["task_type_name"],
        category_name=summary["category_name"],
        subtask_count=summary.get("subtask_count", 0),
        assignee_user_id=summary["assignee_user_id"],
        assignee_name=summary["assignee_name"],
        assignee_avatar_url=summary["assignee_avatar_url"],
        deliverable=TaskDeliverable(
            submission_mode=summary["submission_mode"],
            deliverable_url=summary["deliverable_url"],
            deliverable_content=summary["deliverable_content"],
            deliverable_version=summary["deliverable_version"],
            has_deliverable=summary["has_deliverable"],
        ),
    )


@router.get("/tasks", response_model=TaskListPage)
async def list_tasks(
    project_id: str | None = Query(None),
    states: list[str] | None = Query(None),
    task_type_ids: list[str] | None = Query(None),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Row-scoped task page. Each row carries its assignee and deliverable."""
    query = await row_scope_service.apply_scope_to_query(
        select(Task),
        Task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    )
    if project_id:
        query = query.where(Task.project_id == project_id)
    if task_type_ids:
        query = query.where(Task.task_type_id.in_(task_type_ids))
    if states:
        allowed_statuses = {
            status for state in states for status in _MY_TASKS_STATE_STATUSES.get(state, set())
        }
        query = query.where(Task.status.in_(allowed_statuses))
    if search:
        query = query.where(Task.title.ilike(f"%{search.strip()}%"))

    total = await db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = await _task_page_rows(db, query, page, page_size)
    summaries = await _build_task_summaries(
        db, [task.id for task, _ in rows], {task.id: _latest_link_url(links) for task, links in rows}
    )
    return {
        "status": "success",
        "data": [_task_list_item(task, summaries[task.id], links) for task, links in rows],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


async def _visible_project(
    db: AsyncSession,
    row_scope_service: RowScopeService,
    current_user: CurrentUser,
    project_id: str,
) -> Project:
    scoped = await row_scope_service.apply_scope_to_query(
        select(Project),
        Project,
        "project",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    )
    project = await db.scalar(scoped.where(Project.id == project_id))
    if project is None:
        raise NotFoundError("Project", project_id)
    return project


async def _project_member_avatars(
    db: AsyncSession, projects: list[Project]
) -> dict[str, list[ProjectMemberAvatar]]:
    """Batch-load active member identities for project list rows."""
    project_ids = [project.id for project in projects]
    if not project_ids:
        return {}

    users_by_project: dict[str, dict[str, User]] = {project_id: {} for project_id in project_ids}
    member_rows = await db.execute(
        select(ProjectMember.project_id, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(
            ProjectMember.project_id.in_(project_ids),
            ProjectMember.is_active.is_(True),
        )
        .order_by(User.full_name, User.username)
    )
    for project_id, user in member_rows.all():
        users_by_project.setdefault(project_id, {})[user.id] = user

    manager_ids = list({project.manager_id for project in projects if project.manager_id})
    if manager_ids:
        managers = await db.scalars(select(User).where(User.id.in_(manager_ids)))
        managers_by_id = {manager.id: manager for manager in managers}
        for project in projects:
            manager = managers_by_id.get(project.manager_id or "")
            if manager:
                users_by_project.setdefault(project.id, {}).setdefault(manager.id, manager)

    return {
        project_id: [
            ProjectMemberAvatar(
                user_id=user.id,
                name=user.full_name or user.username or user.email,
                avatar_url=avatar_url_for(user.avatar_path),
            )
            for user in users.values()
        ]
        for project_id, users in users_by_project.items()
    }


def _project_list_item(
    project: Project, members: list[ProjectMemberAvatar]
) -> ProjectListItem:
    return ProjectListItem(
        **ProjectRead.model_validate(project).model_dump(),
        members=members,
    )


@router.get("/projects", response_model=ListPage[ProjectListItem])
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("project", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    rows, total = await _scoped_rows(db, row_scope_service, current_user, Project, "project", page, page_size)
    members_by_project = await _project_member_avatars(db, list(rows))
    return ListPage[ProjectListItem](
        data=[
            _project_list_item(row, members_by_project.get(row.id, []))
            for row in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/projects/{project_id}", response_model=DataResponse[ProjectRead])
async def get_project(
    project_id: str,
    current_user: CurrentUser = Depends(require_permission("project", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    project = await _visible_project(db, row_scope_service, current_user, project_id)
    return DataResponse[ProjectRead](data=ProjectRead.model_validate(project))


@router.patch("/projects/{project_id}", response_model=DataResponse[ProjectRead])
async def update_project(
    project_id: str,
    payload: ProjectUpdate,
    current_user: CurrentUser = Depends(require_permission("project", "update")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    project = await _visible_project(db, row_scope_service, current_user, project_id)
    changes = payload.model_dump(exclude_unset=True)
    await row_scope_service.authorize_record_write("project", project, changes, current_user)
    project = await ProjectTaskService.update_project(db, current_user, project, changes)
    return DataResponse[ProjectRead](message="Project updated", data=ProjectRead.model_validate(project))


@router.post("/projects", status_code=201, response_model=DataResponse[ProjectRead])
async def create_project(
    payload: ProjectCreate,
    current_user: CurrentUser = Depends(require_permission("project", "create")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Create a project in the caller's workspace context."""
    data = payload.model_dump(exclude_unset=True)
    if data.get("end_date") and data.get("start_date") and data["end_date"] < data["start_date"]:
        raise BadRequestError("Project end date cannot be before its start date")
    data = await row_scope_service.prepare_create_data("project", data, current_user)
    data["id"] = str(uuid4())
    data["created_by"] = current_user.id
    record = Project(**data)
    db.add(record)
    await db.flush()
    await AuditLogService.log_event(
        db,
        entity="project",
        record_id=record.id,
        action="create",
        actor_id=current_user.id,
        old_values=None,
        new_values=record_to_dict(record),
    )
    await db.commit()
    await db.refresh(record)
    return {
        "status": "success",
        "message": "Project created",
        "data": ProjectRead.model_validate(record).model_dump(mode="json"),
    }


@router.get("/tasks/{task_id}", response_model=DataResponse[TaskListItem])
async def get_task(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """One task the caller can see under row scope."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    task, links = await _task_with_links(db, task_id)
    summaries = await _build_task_summaries(
        db, [task_id], {task_id: _latest_link_url(links)}
    )
    return DataResponse[TaskListItem](
        data=_task_list_item(task, summaries[task_id], links)
    )


@router.get("/tasks/{task_id}/activity")
async def get_task_activity(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Workflow activity log for one task: every state transition, who did it,
    and when — plus the revision count (times sent back for rework)."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    rows = (
        await db.execute(
            select(WorkflowLedger, User.full_name, User.username)
            .outerjoin(User, User.id == WorkflowLedger.changed_by)
            .where(
                WorkflowLedger.entity_type == "task",
                WorkflowLedger.record_id == task_id,
            )
            .order_by(WorkflowLedger.changed_at.desc())
        )
    ).all()
    entries = [
        {
            "id": entry.id,
            "previous_state": entry.previous_state,
            "next_state": entry.next_state,
            "action": entry.action,
            "changed_by": entry.changed_by,
            "actor_name": full_name or username or "System",
            "changed_at": entry.changed_at.isoformat() if entry.changed_at else None,
            "notes": entry.notes,
            "triggered_by_entity_type": entry.triggered_by_entity_type,
            "triggered_by_record_id": entry.triggered_by_record_id,
        }
        for entry, full_name, username in rows
    ]
    revision_count = sum(
        1
        for entry in entries
        if entry["action"] in ("revise", "request_changes", "reject")
        or (
            entry["previous_state"] in ("for_review", "for_approval", "submitted")
            and entry["next_state"] in ("in_progress", "pending", "needs_revision")
        )
    )
    return {
        "status": "success",
        "data": {"entries": entries, "revision_count": revision_count},
    }


@router.delete("/tasks/{task_id}", status_code=204)
async def delete_task(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "delete")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    task = await db.get(Task, task_id)
    await row_scope_service.authorize_record_write("task", task, {}, current_user)
    await ProjectTaskService.delete_task(db, current_user, task)


@router.patch("/tasks/{task_id}", response_model=DataResponse[TaskRead])
async def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: CurrentUser = Depends(require_permission("task", "update")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Edit task fields. Status changes use the workflow route; pay fields are not editable here."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    task = await db.get(Task, task_id)
    if task.payroll_period_id:
        raise ConflictError("A payroll-locked task cannot be edited")
    changes = payload.model_dump(exclude_unset=True)
    await row_scope_service.authorize_record_write("task", task, changes, current_user)
    if changes.get("category_id") and not await db.get(TaskCategory, changes["category_id"]):
        raise BadRequestError("Task category must exist")
    if changes.get("task_type_id"):
        task_type = await db.get(TaskType, changes["task_type_id"])
        if not task_type:
            raise BadRequestError("Task type must exist")
        if changes["task_type_id"] != task.task_type_id:
            project = await db.get(Project, task.project_id)
            if project:
                ensure_task_type_matches_project(task_type, project)
    await ProjectTaskService.update_task(db, current_user, task, changes)
    task, links = await _task_with_links(db, task_id)
    return DataResponse[TaskRead](message="Task updated", data=await _task_read_model(db, task, links))


@router.post("/tasks", response_model=DataResponse[TaskRead])
async def create_task(
    payload: TaskCreate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    project = await db.get(Project, payload.project_id)
    if not project:
        raise ForbiddenError("Project is unavailable")
    await _check_task_creator(
        current_user,
        db,
        project,
        workspace_id,
    )

    data = payload.model_dump(exclude_unset=True)
    if data.get("workspace_id") not in (None, project.workspace_id):
        raise ForbiddenError("Task department is derived from its project")
    data["workspace_id"] = project.workspace_id
    record = await ProjectTaskService.create_task(db, current_user, data)
    return DataResponse[TaskRead](message="Task created", data=await _task_read_model(db, record, []))


# ---------------------------------------------------------------------------
# Bulk status updates
# ---------------------------------------------------------------------------


class BulkTaskStatusUpdate(BaseModel):
    task_ids: list[str] = Field(min_length=1, max_length=200)
    action: Literal["start", "submit", "approve", "delete"]


async def _bulk_start_task(db, current_user, task, row_scope_service, workflow_repo) -> None:
    from app.application.services.workflows.transition_service import run_transition

    await run_transition(
        db,
        current_user,
        entity="task",
        label="Task",
        model=Task,
        state_field="status",
        record_id=task.id,
        action="start",
        row_scope_service=row_scope_service,
        workflow_repo=workflow_repo,
    )


async def _bulk_submit_task(db: AsyncSession, current_user: CurrentUser, task: Task) -> None:
    """Move one task to for_review with an empty deliverable submission.

    Bulk submission cannot collect per-task links or details, so the link
    requirement is relaxed; an existing deliverable link is still carried
    forward by the submission service. Assignees submit their own tasks;
    superusers may submit on behalf of any assignee, mirroring the
    single-submission flow.
    """
    if task.status not in {"in_progress", "submitted"}:
        raise BadRequestError("Task is not in progress")
    assignments = (
        await db.scalars(
            select(TaskAssignment)
            .where(
                TaskAssignment.task_id == task.id,
                TaskAssignment.is_active.is_(True),
            )
            .order_by(TaskAssignment.idx, TaskAssignment.id)
        )
    ).all()
    if not assignments:
        raise BadRequestError("Task has no active assignee")
    own = next((a for a in assignments if a.user_id == current_user.id), None)
    assignment = own or assignments[0]
    await TaskSubmissionService.create_submission(
        db,
        current_user,
        {"task_assignment_id": assignment.id},
        allow_empty_deliverable=True,
    )


async def _bulk_approve_task(db: AsyncSession, current_user: CurrentUser, task: Task) -> None:
    submission = await db.scalar(
        select(TaskSubmission)
        .join(TaskAssignment, TaskSubmission.task_assignment_id == TaskAssignment.id)
        .where(
            TaskAssignment.task_id == task.id,
            TaskSubmission.status.in_(["submitted", "under_review"]),
        )
        .order_by(TaskSubmission.version.desc(), TaskSubmission.submitted_at.desc())
        .limit(1)
    )
    if not submission:
        raise BadRequestError("Task has no submission waiting for review")
    await TaskApprovalService.create_approval(db, current_user, submission.id, "approved", None)


async def _bulk_delete_task(
    db: AsyncSession,
    current_user: CurrentUser,
    task: Task,
    row_scope_service: RowScopeService,
) -> None:
    """Delete one task with the same guards as the single delete endpoint."""
    await row_scope_service.authorize_record_write("task", task, {}, current_user)
    await ProjectTaskService.delete_task(db, current_user, task)


@router.post("/tasks/bulk-status")
async def bulk_update_task_status(
    payload: BulkTaskStatusUpdate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
    workflow_repo=Depends(get_workflow_repo),
    rbac: RBACAppService = Depends(get_rbac_service),
):
    """Move many tasks through the pipeline in one call.

    Each task is processed independently: one task's failure never blocks the
    others, and per-task errors are returned so the client can report them.
    ``start`` uses the standard workflow transition; ``submit`` creates an
    empty-deliverable submission per task; ``approve`` approves each task's
    outstanding submission without remarks; ``delete`` removes eligible tasks
    with the same guards as single-task deletion.
    """
    if payload.action == "delete":
        allowed = current_user.is_superuser or await rbac.check_permission(
            user_id=current_user.id,
            entity="task",
            action="delete",
            role_ids=current_user.role_ids,
            is_superuser=current_user.is_superuser,
        )
        if not allowed:
            raise ForbiddenError("You don't have permission to delete task")
    results: list[dict[str, Any]] = []
    for task_id in payload.task_ids:
        task = await db.get(Task, task_id)
        if not task:
            results.append({"task_id": task_id, "ok": False, "error": "Task not found"})
            continue
        if not await row_scope_service.can_access_record(
            task,
            "task",
            current_user.id,
            current_user.role_ids,
            current_user.roles,
            current_user.is_superuser,
        ):
            results.append({"task_id": task_id, "ok": False, "error": "You don't have permission to update this task"})
            continue
        try:
            if payload.action == "start":
                await _bulk_start_task(db, current_user, task, row_scope_service, workflow_repo)
            elif payload.action == "submit":
                await _bulk_submit_task(db, current_user, task)
            elif payload.action == "delete":
                await _bulk_delete_task(db, current_user, task, row_scope_service)
            else:
                await _bulk_approve_task(db, current_user, task)
        except Exception as exc:
            await db.rollback()
            message = getattr(exc, "message", None) or str(exc)
            results.append({"task_id": task_id, "ok": False, "error": message})
        else:
            results.append({"task_id": task_id, "ok": True})

    succeeded = sum(1 for result in results if result["ok"])
    return {
        "status": "success",
        "message": f"{succeeded} of {len(results)} tasks updated",
        "data": {
            "results": results,
            "succeeded": succeeded,
            "failed": len(results) - succeeded,
        },
    }


# ---------------------------------------------------------------------------
# Subtasks (album_ep tasks)
# ---------------------------------------------------------------------------


async def _subtask_read_models(db: AsyncSession, subtasks: list[Task]) -> list[SubtaskRead]:
    """Build subtask responses, each with every active assignee's identity."""
    if not subtasks:
        return []
    subtask_ids = [subtask.id for subtask in subtasks]
    display_names = await _task_display_names(db, subtask_ids)
    assignee_rows = (
        await db.execute(
            select(TaskAssignment.task_id, User.id, User.full_name, User.username, User.avatar_path)
            .join(User, User.id == TaskAssignment.user_id)
            .where(
                TaskAssignment.task_id.in_(subtask_ids),
                TaskAssignment.is_active.is_(True),
            )
            .order_by(TaskAssignment.idx)
        )
    ).all()
    assignees_by_task: dict[str, list[SubtaskAssigneeRead]] = {task_id: [] for task_id in subtask_ids}
    for task_id, user_id, full_name, username, avatar_path in assignee_rows:
        assignees_by_task.setdefault(task_id, []).append(
            SubtaskAssigneeRead(
                user_id=user_id,
                name=full_name or username,
                avatar_url=avatar_url_for(avatar_path),
            )
        )
    # Latest review decision per subtask, batched: ordered newest-first, the
    # first row seen per task wins.
    latest_review_by_task: dict[str, dict[str, Any]] = {}
    review_rows = (
        await db.execute(
            select(
                TaskAssignment.task_id,
                TaskApproval.decision,
                TaskApproval.remarks,
            )
            .join(TaskSubmission, TaskApproval.task_submission_id == TaskSubmission.id)
            .join(TaskAssignment, TaskSubmission.task_assignment_id == TaskAssignment.id)
            .where(TaskAssignment.task_id.in_(subtask_ids))
            .order_by(TaskApproval.decided_at.desc(), TaskApproval.created_at.desc())
        )
    ).all()
    for task_id, decision, remarks in review_rows:
        if task_id not in latest_review_by_task:
            latest_review_by_task[task_id] = {"decision": decision, "note": remarks}
    return [
        _task_model(
            SubtaskRead,
            subtask,
            links=[],
            project_name=display_names.get(subtask.id, {}).get("project_name"),
            task_type_name=display_names.get(subtask.id, {}).get("task_type_name"),
            category_name=display_names.get(subtask.id, {}).get("category_name"),
            assignees=assignees_by_task.get(subtask.id, []),
            latest_review_decision=latest_review_by_task.get(subtask.id, {}).get("decision"),
            latest_review_note=latest_review_by_task.get(subtask.id, {}).get("note"),
        )
        for subtask in subtasks
    ]


@router.post("/tasks/{task_id}/subtasks", status_code=201, response_model=DataResponse[SubtaskRead])
async def create_subtask(
    task_id: str,
    payload: SubtaskCreate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    """Create a subtask under an album_ep song task."""
    parent = await db.get(Task, task_id)
    if not parent:
        raise NotFoundError("Task", task_id)
    project = await db.get(Project, parent.project_id)
    if not project:
        raise ForbiddenError("Project is unavailable")
    await _check_task_creator(current_user, db, project, workspace_id)
    record = await SubtaskService.create_subtask(
        db, current_user, task_id, payload.model_dump(exclude_unset=True)
    )
    data = (await _subtask_read_models(db, [record]))[0]
    return DataResponse[SubtaskRead](message="Subtask created", data=data)


@router.get("/tasks/{task_id}/subtasks", response_model=DataResponse[list[SubtaskRead]])
async def list_subtasks(
    task_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """List the subtasks of a song task, in creation order."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    subtasks = await SubtaskService.list_subtasks(db, task_id)
    return DataResponse[list[SubtaskRead]](data=await _subtask_read_models(db, subtasks))


@router.patch("/subtasks/{subtask_id}", response_model=DataResponse[SubtaskRead])
async def update_subtask(
    subtask_id: str,
    payload: SubtaskUpdate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Edit a subtask's fields or replace its assignees (project managers only)."""
    if subtask_id not in await _visible_task_ids(db, row_scope_service, current_user, [subtask_id]):
        raise NotFoundError("Task", subtask_id)
    subtask = await db.get(Task, subtask_id)
    if not subtask or not subtask.parent_task_id:
        raise NotFoundError("Task", subtask_id)
    changes = payload.model_dump(exclude_unset=True)
    assignee_ids = changes.pop("assignee_ids", None)
    record = await SubtaskService.update_subtask(
        db, current_user, subtask, changes, assignee_ids
    )
    data = (await _subtask_read_models(db, [record]))[0]
    return DataResponse[SubtaskRead](message="Subtask updated", data=data)


@router.post("/tasks/{task_id}/subtasks/quick-add", response_model=DataResponse[list[SubtaskRead]])
async def quick_add_subtasks(
    task_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Create the Writing, Arrangement, Recording, Mixing and mastering subtasks in order."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    await SubtaskService.quick_add_subtasks(db, current_user, task_id)
    subtasks = await SubtaskService.list_subtasks(db, task_id)
    return DataResponse[list[SubtaskRead]](
        message="Subtasks created",
        data=await _subtask_read_models(db, subtasks),
    )


@router.post("/tasks/{task_id}/assign", response_model=DataResponse[TaskAssignmentRead])
async def assign_task(
    task_id: str,
    payload: TaskAssignmentCreate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    task = await db.get(Task, task_id)
    if not task:
        raise ForbiddenError("Task is unavailable")
    project = await db.get(Project, task.project_id)
    task_type = await db.get(TaskType, task.task_type_id)
    if not project or task.workspace_id != project.workspace_id or not task_type:
        raise ForbiddenError("Project is unavailable")
    await _check_task_assignment_access(
        current_user,
        rbac,
        db,
        project,
        project.workspace_id,
        payload.user_id,
        workspace_id,
    )

    record = await ProjectTaskService.assign_task(db, current_user, task_id, payload.user_id)
    return DataResponse[TaskAssignmentRead](message="Task assigned", data=TaskAssignmentRead.model_validate(record))


@router.get("/tasks/{task_id}/assignments", response_model=ListPage[TaskAssignmentRead])
async def list_task_assignments(
    task_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
    page: int = 1,
    page_size: int = 50,
):
    task = await db.get(Task, task_id)
    if not task:
        raise ForbiddenError("You don't have permission to view this task")
    project = await db.get(Project, task.project_id)
    if not project:
        raise ForbiddenError("You don't have permission to view this task")
    has_permission = await rbac.check_permission(
        user_id=current_user.id,
        entity="task",
        action="read",
        role_ids=current_user.role_ids,
        is_superuser=current_user.is_superuser,
    )
    if (
        not has_permission
        and not await row_scope_service.can_read_entity(
            "task",
            current_user.id,
            current_user.roles,
            current_user.is_superuser,
        )
    ) or not await row_scope_service.can_access_record(
        task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    ):
        raise ForbiddenError("You don't have permission to view this task")
    is_supervisor = WorkspaceService.is_supervisor(current_user.roles)
    project_member_role = await db.scalar(
        select(ProjectMember.role).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.is_active.is_(True),
        )
    )
    result = await ProjectTaskService.list_assignments(
        db,
        task_id,
        page=page,
        page_size=page_size,
        user_id=(
            None
            if WorkspaceService.is_system_admin(
                current_user.roles, current_user.is_superuser
            )
            or is_supervisor
            or project_member_role == "manager"
            or project.manager_id == current_user.id
            else current_user.id
        ),
    )
    return ListPage[TaskAssignmentRead](
        data=[TaskAssignmentRead.model_validate(row) for row in result["data"]],
        total=result["total"],
        page=page,
        page_size=page_size,
    )


@router.get("/tasks/{task_id}/submissions", response_model=DataResponse[list[TaskSubmissionListItem]])
async def list_task_submissions(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task_submission", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Every submission on a task, newest version first, for the task's visible assignees."""
    if task_id not in await _visible_task_ids(db, row_scope_service, current_user, [task_id]):
        raise NotFoundError("Task", task_id)
    rows = (
        await db.scalars(
            select(TaskSubmission)
            .join(TaskAssignment, TaskSubmission.task_assignment_id == TaskAssignment.id)
            .where(TaskAssignment.task_id == task_id)
            .order_by(TaskSubmission.version.desc())
        )
    ).all()
    return DataResponse[list[TaskSubmissionListItem]](
        data=[TaskSubmissionListItem.model_validate(row) for row in rows]
    )


async def _visible_task_ids(
    db: AsyncSession,
    row_scope_service: RowScopeService,
    current_user: CurrentUser,
    task_ids: list[str],
) -> list[str]:
    """Return the subset of task_ids the user can see under row scope."""
    if not task_ids:
        return []
    scoped = await row_scope_service.apply_scope_to_query(
        select(Task.id),
        Task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    )
    rows = await db.execute(scoped.where(Task.id.in_(task_ids)))
    return [row[0] for row in rows.all()]


ModelT = TypeVar("ModelT", bound=BaseModel)


def _task_model(model: type[ModelT], task: Task, **joined: Any) -> ModelT:
    """Build a response model from the task's columns and derived properties, plus joined data."""
    fields = {name: getattr(task, name) for name in model.model_fields if hasattr(task, name)}
    return model.model_validate(fields | joined)


def _task_links_json():
    """All links of a task as one JSON array, newest first, joined into the query that returns the task."""
    link = func.json_build_object(
        "id", TaskLink.id, "task_id", TaskLink.task_id, "url", TaskLink.url, "label", TaskLink.label
    )
    return (
        select(func.json_agg(aggregate_order_by(link, TaskLink.updated_at.desc()), type_=JSON))
        .where(TaskLink.task_id == Task.id)
        .correlate(Task)
        .scalar_subquery()
        .label("links")
    )


def _latest_link_url(links: list[dict[str, Any]] | None) -> str | None:
    """The most recently updated link: the deliverable fallback when no submission has a link."""
    return links[0]["url"] if links else None


async def _task_with_links(db: AsyncSession, task_id: str) -> tuple[Task, list[dict[str, Any]]]:
    task, links = (await db.execute(select(Task, _task_links_json()).where(Task.id == task_id))).one()
    return task, links or []


async def _task_page_rows(db: AsyncSession, query, page: int, page_size: int) -> list[tuple[Task, list[dict[str, Any]] | None]]:
    """One page of tasks with each task's links, in a single query."""
    result = await db.execute(
        query.add_columns(_task_links_json())
        .order_by(Task.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [(task, links) for task, links in result.all()]


async def _task_display_names(db: AsyncSession, task_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Batch-resolve display names for a task's directly linked records."""
    if not task_ids:
        return {}
    rows = await db.execute(
        select(
            Task.id,
            Project.name.label("project_name"),
            TaskType.name.label("task_type_name"),
            TaskType.submission_mode.label("submission_mode"),
            TaskCategory.name.label("category_name"),
        )
        .outerjoin(Project, Project.id == Task.project_id)
        .outerjoin(TaskType, TaskType.id == Task.task_type_id)
        .outerjoin(TaskCategory, TaskCategory.id == Task.category_id)
        .where(Task.id.in_(task_ids))
    )
    return {
        task_id: {
            "project_name": project_name,
            "task_type_name": task_type_name,
            "category_name": category_name,
            "submission_mode": submission_mode or "link",
        }
        for task_id, project_name, task_type_name, submission_mode, category_name in rows.all()
    }


async def _task_read_model(db: AsyncSession, task: Task, links: list[dict[str, Any]] | None) -> TaskRead:
    """Build one task response with the display names of its direct links."""
    display_names = (await _task_display_names(db, [task.id])).get(task.id, {})
    subtask_count = int(await db.scalar(
        select(func.count(Task.id)).where(Task.parent_task_id == task.id)
    ) or 0)
    return _task_model(
        TaskRead,
        task,
        links=links or [],
        project_name=display_names.get("project_name"),
        task_type_name=display_names.get("task_type_name"),
        category_name=display_names.get("category_name"),
        subtask_count=subtask_count,
    )


async def _build_task_summaries(
    db: AsyncSession, task_ids: list[str], fallback_urls: dict[str, str | None]
) -> dict[str, dict[str, Any]]:
    """Return member-safe per-task summaries keyed by task id.

    Exposes only the active assignee and the current deliverable — never raw
    submission, approval, or payroll fields.
    """
    summaries: dict[str, dict[str, Any]] = {
        task_id: {
            "task_id": task_id,
            "project_name": None,
            "task_type_name": None,
            "category_name": None,
            "assignee_user_id": None,
            "assignee_name": None,
            "assignee_avatar_url": None,
            "submission_mode": "link",
            "deliverable_url": None,
            "deliverable_content": None,
            "deliverable_version": None,
            "has_deliverable": False,
            "subtask_count": 0,
        }
        for task_id in task_ids
    }
    if not task_ids:
        return summaries

    for parent_id, count in (
        await db.execute(
            select(Task.parent_task_id, func.count(Task.id))
            .where(Task.parent_task_id.in_(task_ids))
            .group_by(Task.parent_task_id)
        )
    ).all():
        summary = summaries.get(parent_id)
        if summary:
            summary["subtask_count"] = int(count)

    for task_id, display_names in (await _task_display_names(db, task_ids)).items():
        if task_id in summaries:
            summaries[task_id].update(display_names)

    for task_id, user_id, display_name, avatar_path in (
        await db.execute(active_assignee_display_select(task_ids))
    ).all():
        summary = summaries.get(task_id)
        if summary:
            summary["assignee_user_id"] = user_id
            summary["assignee_name"] = display_name
            summary["assignee_avatar_url"] = avatar_url_for(avatar_path)

    # Latest submission with a deliverable wins per task.
    for task_id, link, content, version in (
        await db.execute(
            select(
                TaskAssignment.task_id,
                TaskSubmission.external_link,
                TaskSubmission.content,
                TaskSubmission.version,
            )
            .join(
                TaskAssignment,
                TaskSubmission.task_assignment_id == TaskAssignment.id,
            )
            .where(TaskAssignment.task_id.in_(task_ids))
            .order_by(
                TaskSubmission.version.desc(), TaskSubmission.submitted_at.desc()
            )
        )
    ).all():
        summary = summaries.get(task_id)
        if (
            summary
            and summary["deliverable_version"] is None
            and (link or content)
        ):
            summary["deliverable_url"] = link
            summary["deliverable_content"] = content
            summary["deliverable_version"] = version
            summary["has_deliverable"] = True

    # Fall back to the task's current link when no submission link exists.
    for task_id, url in fallback_urls.items():
        summary = summaries.get(task_id)
        if summary and not summary["deliverable_url"] and url:
            summary["deliverable_url"] = url
            summary["has_deliverable"] = True

    return summaries


@router.get("/tasks/{task_id}/deliverable", response_model=DataResponse[TaskSummaryRead])
async def get_task_deliverable(
    task_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Return the task's current deliverable (link or text) for any viewer."""
    task = await db.get(Task, task_id)
    if not task:
        raise ForbiddenError("You don't have permission to view this task")
    has_permission = await rbac.check_permission(
        user_id=current_user.id,
        entity="task",
        action="read",
        role_ids=current_user.role_ids,
        is_superuser=current_user.is_superuser,
    )
    if (
        not has_permission
        and not await row_scope_service.can_read_entity(
            "task",
            current_user.id,
            current_user.roles,
            current_user.is_superuser,
        )
    ) or not await row_scope_service.can_access_record(
        task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    ):
        raise ForbiddenError("You don't have permission to view this task")

    links = await db.scalar(select(_task_links_json()).where(Task.id == task_id))
    summaries = await _build_task_summaries(db, [task_id], {task_id: _latest_link_url(links)})
    return DataResponse[TaskSummaryRead](message="Task deliverable retrieved", data=summaries[task_id])


@router.post("/submissions", response_model=DataResponse[TaskSubmissionRead])
async def create_submission(
    payload: TaskSubmissionCreate,
    current_user: CurrentUser = Depends(require_permission("task_submission", "create")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    data = payload.model_dump(exclude_unset=True)
    assignment = await db.get(TaskAssignment, payload.task_assignment_id)
    task = await db.get(Task, assignment.task_id) if assignment else None
    project = await db.get(Project, task.project_id) if task else None
    task_type = await db.get(TaskType, task.task_type_id) if task else None
    if not project or not task or task.workspace_id != project.workspace_id or not task_type:
        raise ForbiddenError("Task assignment is unavailable")
    if not await row_scope_service.can_access_record(
        task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    ):
        raise ForbiddenError("You can only submit work for an assigned task")
    if not await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == current_user.id,
            ProjectMember.is_active.is_(True),
        )
    ) and not WorkspaceService.is_system_admin(
        current_user.roles, current_user.is_superuser
    ):
        raise ForbiddenError("You are not a member of this project")
    record = await TaskSubmissionService.create_submission(db, current_user, data)
    return DataResponse[TaskSubmissionRead](message="Submission created", data=TaskSubmissionRead.model_validate(record))


@router.post("/submissions/{submission_id}/approve", response_model=DataResponse[TaskApprovalRead])
async def approve_submission(
    submission_id: str,
    payload: TaskApprovalCreate,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    workspace_id: str | None = Header(None, alias="X-Workspace-ID"),
):
    submission = await db.get(TaskSubmission, submission_id)
    assignment = (
        await db.get(TaskAssignment, submission.task_assignment_id)
        if submission
        else None
    )
    task = await db.get(Task, assignment.task_id) if assignment else None
    project = await db.get(Project, task.project_id) if task else None
    task_type = await db.get(TaskType, task.task_type_id) if task else None
    if not project or not task or task.workspace_id != project.workspace_id or not task_type:
        raise ForbiddenError("Submission is unavailable")
    await _check_submission_reviewer(
        current_user,
        rbac,
        db,
        project,
        workspace_id,
    )

    record = await TaskApprovalService.create_approval(
        db,
        current_user,
        submission_id,
        payload.decision,
        payload.remarks,
    )
    return DataResponse[TaskApprovalRead](message=f"Submission {payload.decision}", data=TaskApprovalRead.model_validate(record))


@router.get("/eligibility")
async def list_task_eligibility(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Employee and task-type pairs the employee is assigned to (for filtering)."""
    from app.modules.payroll.models import UserTaskRate

    rows = (
        await db.execute(
            select(UserTaskRate.user_id, UserTaskRate.task_type_id).where(
                UserTaskRate.is_assigned.is_(True)
            )
        )
    ).all()
    return {
        "status": "success",
        "data": [{"user_id": user_id, "task_type_id": task_type_id} for user_id, task_type_id in rows],
    }


def _scoped_list_envelope(rows, total: int, page: int, page_size: int, item_model):
    return {
        "status": "success",
        "data": [item_model.model_validate(row).model_dump(mode="json") for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


async def _scoped_rows(db, row_scope_service, current_user, model, entity, page, page_size, *filters):
    query = await row_scope_service.apply_scope_to_query(
        select(model), model, entity, current_user.id, current_user.role_ids, current_user.roles, current_user.is_superuser,
    )
    for condition in filters:
        query = query.where(condition)
    total = await db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = (await db.scalars(query.offset((page - 1) * page_size).limit(page_size))).all()
    return rows, total or 0


@router.get("/task-types", response_model=ListPage[TaskTypeListItem])
async def list_task_types(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("task_type", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    rows, total = await _scoped_rows(db, row_scope_service, current_user, TaskType, "task_type", page, page_size)
    return _scoped_list_envelope(rows, total, page, page_size, TaskTypeListItem)


@router.post("/task-types", status_code=201, response_model=DataResponse[TaskTypeListItem])
async def create_task_type(
    payload: TaskTypeCreate,
    current_user: CurrentUser = Depends(require_permission("task_type", "create")),
    db: AsyncSession = Depends(get_db),
):
    record = TaskType(id=str(uuid4()), **payload.model_dump())
    db.add(record)
    await db.flush()
    await AuditLogService.log_event(
        db,
        entity="task_type",
        record_id=record.id,
        action="create",
        actor_id=current_user.id,
        old_values=None,
        new_values=record_to_dict(record),
    )
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskTypeListItem.model_validate(record).model_dump(mode="json")}


@router.patch("/task-types/{task_type_id}", response_model=DataResponse[TaskTypeListItem])
async def update_task_type(
    task_type_id: str,
    payload: TaskTypeUpdate,
    current_user: CurrentUser = Depends(require_permission("task_type", "update")),
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(TaskType, task_type_id)
    if not record:
        raise NotFoundError("Task type", task_type_id)
    changes = payload.model_dump(exclude_unset=True)
    if "project_type" in changes and changes["project_type"] != record.project_type:
        new_project_type = changes["project_type"]
        incompatible_task = None
        if new_project_type is not None:
            incompatible_task = await db.scalar(
                select(Task.id)
                .join(Project, Task.project_id == Project.id)
                .where(
                    Task.task_type_id == record.id,
                    Project.project_type != new_project_type,
                )
                .limit(1)
            )
        if incompatible_task:
            raise BadRequestError(
                "Project scope cannot be changed while tasks in another project type use this task type"
            )
    old_values = jsonable_encoder(record_to_dict(record))
    for field, value in changes.items():
        setattr(record, field, value)
    record.last_modified_by = current_user.id
    await AuditLogService.log_event(
        db,
        entity="task_type",
        record_id=record.id,
        action="update",
        actor_id=current_user.id,
        old_values=old_values,
        new_values=jsonable_encoder(changes),
    )
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskTypeListItem.model_validate(record).model_dump(mode="json")}


@router.delete("/task-types/{task_type_id}", status_code=204)
async def delete_task_type(
    task_type_id: str,
    current_user: CurrentUser = Depends(require_permission("task_type", "delete")),
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(TaskType, task_type_id)
    if not record:
        raise NotFoundError("Task type", task_type_id)
    await ProjectTaskService.delete_task_type(db, current_user, record)


@router.get("/task-categories", response_model=ListPage[TaskCategoryListItem])
async def list_task_categories(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("task_category", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    rows, total = await _scoped_rows(db, row_scope_service, current_user, TaskCategory, "task_category", page, page_size)
    return _scoped_list_envelope(rows, total, page, page_size, TaskCategoryListItem)


@router.post("/task-categories", status_code=201, response_model=DataResponse[TaskCategoryListItem])
async def create_task_category(
    payload: TaskCategoryCreate,
    current_user: CurrentUser = Depends(require_permission("task_category", "create")),
    db: AsyncSession = Depends(get_db),
):
    record = TaskCategory(id=str(uuid4()), **payload.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskCategoryListItem.model_validate(record).model_dump(mode="json")}


@router.patch("/task-categories/{category_id}", response_model=DataResponse[TaskCategoryListItem])
async def update_task_category(
    category_id: str,
    payload: TaskCategoryUpdate,
    current_user: CurrentUser = Depends(require_permission("task_category", "update")),
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(TaskCategory, category_id)
    if not record:
        raise NotFoundError("Task category", category_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskCategoryListItem.model_validate(record).model_dump(mode="json")}


@router.get("/projects/{project_id}/members", response_model=ListPage[ProjectMemberListItem])
async def list_project_members(
    project_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("project_member", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    rows, total = await _scoped_rows(
        db, row_scope_service, current_user, ProjectMember, "project_member", page, page_size,
        ProjectMember.project_id == project_id,
    )
    return _scoped_list_envelope(rows, total, page, page_size, ProjectMemberListItem)


@router.post("/projects/{project_id}/members", status_code=201, response_model=DataResponse[ProjectMemberListItem])
async def add_project_member(
    project_id: str,
    payload: ProjectMemberCreate,
    current_user: CurrentUser = Depends(require_permission("project_member", "create")),
    db: AsyncSession = Depends(get_db),
):
    project = await db.get(Project, project_id)
    if not project:
        raise NotFoundError("Project", project_id)
    await _check_project_membership_manager(current_user, db, project, None)
    record = ProjectMember(id=str(uuid4()), project_id=project_id, is_active=True, joined_at=datetime.utcnow(), **payload.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": ProjectMemberListItem.model_validate(record).model_dump(mode="json")}


@router.delete("/project-members/{member_id}", status_code=204)
async def remove_project_member(
    member_id: str,
    current_user: CurrentUser = Depends(require_permission("project_member", "delete")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    member = await db.get(ProjectMember, member_id)
    if not member:
        raise NotFoundError("Project member", member_id)
    project = await db.get(Project, member.project_id)
    if not project:
        raise NotFoundError("Project", member.project_id)
    await _check_project_membership_manager(current_user, db, project, None)
    await ProjectTaskService.remove_project_member(db, current_user, member)


@router.patch("/project-members/{member_id}", response_model=DataResponse[ProjectMemberListItem])
async def update_project_member(
    member_id: str,
    payload: ProjectMemberUpdate,
    current_user: CurrentUser = Depends(require_permission("project_member", "update")),
    db: AsyncSession = Depends(get_db),
):
    record = await db.get(ProjectMember, member_id)
    if not record:
        raise NotFoundError("Project member", member_id)
    project = await db.get(Project, record.project_id)
    if not project:
        raise NotFoundError("Project", record.project_id)
    await _check_project_membership_manager(current_user, db, project, None)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": ProjectMemberListItem.model_validate(record).model_dump(mode="json")}


@router.get("/tasks/{task_id}/links", response_model=ListPage[TaskLinkListItem])
async def list_task_links(
    task_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_permission("task_link", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    visible = await _visible_task_ids(db, row_scope_service, current_user, [task_id])
    if not visible:
        raise NotFoundError("Task", task_id)
    rows, total = await _scoped_rows(
        db, row_scope_service, current_user, TaskLink, "task_link", page, page_size,
        TaskLink.task_id == task_id,
    )
    return _scoped_list_envelope(rows, total, page, page_size, TaskLinkListItem)


@router.post("/tasks/{task_id}/links", status_code=201)
async def add_task_link(
    task_id: str,
    payload: TaskLinkCreate,
    current_user: CurrentUser = Depends(require_permission("task_link", "create")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    visible = await _visible_task_ids(db, row_scope_service, current_user, [task_id])
    if not visible:
        raise NotFoundError("Task", task_id)
    record = TaskLink(id=str(uuid4()), task_id=task_id, **payload.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskLinkListItem.model_validate(record).model_dump(mode="json")}


@router.patch("/task-links/{link_id}")
async def update_task_link(
    link_id: str,
    payload: TaskLinkUpdate,
    current_user: CurrentUser = Depends(require_permission("task_link", "update")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    record = await db.get(TaskLink, link_id)
    if not record:
        raise NotFoundError("Task link", link_id)
    visible = await _visible_task_ids(db, row_scope_service, current_user, [record.task_id])
    if not visible:
        raise NotFoundError("Task link", link_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    await db.commit()
    await db.refresh(record)
    return {"status": "success", "data": TaskLinkListItem.model_validate(record).model_dump(mode="json")}
