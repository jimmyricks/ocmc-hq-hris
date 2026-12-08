"""
Task workflow: task-scoped progress and transition routes.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import CurrentUser
from app.api.dependencies import (
    get_row_scope_service,
    get_workflow_progress_service,
    get_workflow_repo,
    require_permission,
)
from app.api.schemas.envelope import DataResponse
from app.api.schemas.workflow import (
    WorkflowProgressRead,
    WorkflowTransitionRead,
    WorkflowTransitionWrite,
)
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.workflows.transition_service import run_transition
from app.application.services.workflows.workflow_progress_service import WorkflowProgressService
from app.core.exceptions import ForbiddenError
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.modules.project_tasks.models import Task

router = APIRouter(prefix="/workflow", tags=["workflow"])


# ============================================================================
# Task workflow: task-scoped progress and transition
# ============================================================================

@router.get("/tasks/{task_id}/progress", name="get_task_workflow_progress", response_model=DataResponse[WorkflowProgressRead])
async def get_task_workflow_progress(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
    workflow_progress_service: WorkflowProgressService = Depends(get_workflow_progress_service),
):
    task = await db.get(Task, task_id)
    if not task or not await row_scope_service.can_access_record(
        task, "task", current_user.id, current_user.role_ids, current_user.roles, current_user.is_superuser
    ):
        raise ForbiddenError("Permission denied")
    progress = await workflow_progress_service.get_progress(
        "task", task, current_user, label="Task", state_field="status", title_field="title"
    )
    return DataResponse[WorkflowProgressRead](
        message="Workflow progress retrieved successfully",
        data=WorkflowProgressRead.model_validate(progress),
    )


@router.post("/tasks/{task_id}/transition", name="transition_task", response_model=DataResponse[WorkflowTransitionRead])
async def transition_task(
    task_id: str,
    payload: WorkflowTransitionWrite,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repo),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    result = await run_transition(
        db,
        current_user,
        entity="task",
        label="Task",
        model=Task,
        state_field="status",
        record_id=task_id,
        action=payload.action,
        row_scope_service=row_scope_service,
        workflow_repo=workflow_repo,
    )
    return DataResponse[WorkflowTransitionRead](
        message=result.message,
        data=WorkflowTransitionRead(record_id=task_id, from_state=result.from_state, to_state=result.to_state),
    )
