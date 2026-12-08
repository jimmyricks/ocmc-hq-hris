"""
Shared helpers for the workflow admin routes: scope checks and the response shape.
"""
from typing import Any, Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.security import CurrentUser, is_system_admin_user
from app.core.framework.models.workflow import Workflow
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.services import WorkspaceService

def api_response(status: str, message: str, data: Any = None) -> dict:
    response = {"status": status, "message": message}
    if data is not None:
        response["data"] = data
    return response


def require_superuser(current_user: CurrentUser):
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="System administrator access required")


def _is_admin(current_user: CurrentUser) -> bool:
    return is_system_admin_user(current_user)


async def _workflow_scope_context(
    db: AsyncSession,
    current_user: CurrentUser,
    requested_workspace_id: Optional[str] = None,
):
    if current_user.id == "anonymous":
        raise HTTPException(status_code=401, detail="Authentication required")
    return await WorkspaceService.resolve_context(
        db,
        current_user.id,
        current_user.roles,
        current_user.is_superuser,
        requested_workspace_id,
    )


async def require_workflow_manager(
    db: AsyncSession,
    current_user: CurrentUser,
    requested_workspace_id: Optional[str] = None,
):
    """Only system administrators can configure site workflows."""
    if not _is_admin(current_user):
        raise HTTPException(
            status_code=403, detail="System administrator access required"
        )
    return await _workflow_scope_context(db, current_user, requested_workspace_id)


async def require_workflow_access(
    db: AsyncSession,
    current_user: CurrentUser,
    workflow: Workflow,
    requested_workspace_id: Optional[str] = None,
):
    """Only system administrators can read or modify workflow configuration."""
    if not _is_admin(current_user):
        raise HTTPException(
            status_code=403, detail="System administrator access required"
        )
    return await _workflow_scope_context(db, current_user, requested_workspace_id)


async def _set_default_scope(
    db: AsyncSession, workflow: Workflow, is_default: bool
) -> None:
    # Clear the target first so the partial unique index never sees two
    # defaults during a single flush.
    workflow.is_default = False
    await db.flush()
    if not is_default:
        return
    result = await db.execute(
        select(Workflow).where(
            Workflow.id != workflow.id,
            Workflow.workspace_id == workflow.workspace_id,
            Workflow.target_entity == workflow.target_entity,
        )
    )
    for other in result.scalars().all():
        other.is_default = False
    await db.flush()
    workflow.is_default = True


async def _get_accessible_workflow(
    db: AsyncSession,
    workflow_id: str,
    current_user: CurrentUser,
    requested_workspace_id: Optional[str] = None,
) -> Optional[Workflow]:
    workflow = await db.get(Workflow, workflow_id)
    if not workflow:
        return None
    await require_workflow_access(
        db, current_user, workflow, requested_workspace_id
    )
    return workflow


async def _workspace_names(
    db: AsyncSession, workflows: list[Workflow]
) -> dict[str, str]:
    workspace_ids = [w.workspace_id for w in workflows if w.workspace_id]
    if not workspace_ids:
        return {}
    result = await db.execute(
        select(Workspace).where(Workspace.id.in_(workspace_ids))
    )
    return {workspace.id: workspace.name for workspace in result.scalars().all()}


