"""
Entity Workflow Routes
=======================
Workflow transition operations for entities.
"""
from typing import Any, Optional
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user_from_token
from app.core.security import require_authenticated_user
from app.meta.registry import MetaRegistry
from app.api.dependencies import (
    get_db,
    get_rbac_service,
    get_row_scope_service,
    get_workflow_progress_service,
    get_workflow_repo,
)
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.schemas.base import ActionResponse, WorkflowRequest
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.infrastructure.database.repositories.entity_repository import get_entity_model
from app.application.services.workflows.workflow_progress_service import WorkflowProgressService
from app.application.services.workflows.transition_service import run_transition

router = APIRouter(tags=["entity"])


def _workflow_state_field(meta: Any, model: Any) -> str | None:
    configured = getattr(getattr(meta, "workflow", None), "state_field", None)
    field = configured or "workflow_state"
    if hasattr(model, field):
        return field
    return "status" if hasattr(model, "status") else None


@router.get("/{entity}/{record_id}/workflow-progress")
async def get_workflow_progress(
    entity: str,
    record_id: str,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
    rbac: RBACAppService = Depends(get_rbac_service),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
    workflow_progress_service: WorkflowProgressService = Depends(get_workflow_progress_service),
    _user=Depends(require_authenticated_user),
):
    user = await get_current_user_from_token(authorization, db)
    has_permission = await rbac.check_permission(
        user.id,
        entity,
        "read",
        role_ids=user.role_ids,
        is_superuser=user.is_superuser,
    )
    if not has_permission and not await row_scope_service.can_read_entity(
        entity, user.id, user.roles, user.is_superuser
    ):
        raise HTTPException(status_code=403, detail="Permission denied")
    model = get_entity_model(entity)
    if not model:
        raise HTTPException(status_code=404, detail=f"Entity '{entity}' not found")
    result = await db.execute(select(model).where(model.id == record_id))
    record = result.scalar_one_or_none()
    if not record or not await row_scope_service.can_access_record(
        record, entity, user.id, user.role_ids, user.roles, user.is_superuser
    ):
        raise HTTPException(status_code=403, detail="Permission denied")
    meta = MetaRegistry.get(entity)
    data = await workflow_progress_service.get_progress(
        entity,
        record,
        user,
        label=meta.label if meta else entity.replace("_", " ").title(),
        state_field=_workflow_state_field(meta, model),
        title_field=meta.title_field if meta else "id",
    )
    return ActionResponse(
        status="success",
        message="Workflow progress retrieved successfully",
        data=data,
    )


@router.post("/{entity}/workflow")
async def workflow_action(
    entity: str,
    request: WorkflowRequest,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repo),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """Execute a workflow transition."""
    meta = MetaRegistry.get(entity)
    if not meta:
        return ActionResponse(
            status="error",
            message=f"Entity '{entity}' not found",
            errors={"entity": f"Unknown entity: {entity}"}
        )

    model = get_entity_model(entity)
    if not model:
        return ActionResponse(
            status="error",
            message=f"Model for '{entity}' not found",
            errors={"model": f"No SQLAlchemy model registered for: {entity}"}
        )

    state_field = _workflow_state_field(meta, model)
    if not state_field:
        return ActionResponse(
            status="error",
            message=f"Entity '{entity}' has no persisted workflow state field",
            errors={"workflow_state": f"No state field configured for {entity}"},
        )

    user = await get_current_user_from_token(authorization, db)
    record_id = request.record_id or request.id
    if not record_id:
        return ActionResponse(
            status="error",
            message="Record ID is required",
            errors={"id": "Provide id or record_id"},
        )

    result = await run_transition(
        db,
        user,
        entity=entity,
        label=meta.label,
        model=model,
        state_field=state_field,
        record_id=record_id,
        action=request.action,
        row_scope_service=row_scope_service,
        workflow_repo=workflow_repo,
    )
    return ActionResponse(status="success", message=result.message, data=result.data)
