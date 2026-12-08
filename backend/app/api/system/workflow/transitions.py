"""
Workflow transitions: the transition lookup for an entity and the transition CRUD.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.security import get_current_user_from_token, CurrentUser
from app.core.framework.models.workflow_state import generate_slug
from app.core.framework.models.workflow_action import WorkflowAction
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition
from app.application.services.workflows.workflow_service import WorkflowAppService
from app.api.dependencies import get_row_scope_service, get_workflow_service
from app.api.schemas.workflow import VisualConfigUpdate, TransitionInput
from app.application.services.access_control.row_scope_service import RowScopeService
from app.infrastructure.database.repositories.entity_repository import get_entity_model
from app.api.system.workflow.common import (
    api_response,
    _workflow_scope_context,
    _get_accessible_workflow,
)

router = APIRouter(prefix="/workflow", tags=["workflow"])


@router.get("/{entity}/transitions", name="get_workflow_transitions")
async def get_workflow_transitions(
    entity: str,
    current_state: Optional[str] = Query(None),
    record_id: Optional[str] = Query(None),
    authorization: Optional[str] = Header(None),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
    db: AsyncSession = Depends(get_db),
    workflow_service: WorkflowAppService = Depends(get_workflow_service),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
):
    """
    Get available workflow transitions for an entity.
    Returns transitions available from the current state.
    """
    from app.core.security import get_current_user_from_token
    
    user = await get_current_user_from_token(authorization, db)
    if user.id == "anonymous":
        raise HTTPException(status_code=401, detail="Authentication required")

    context = await _workflow_scope_context(
        db, current_user=user, requested_workspace_id=workspace_id
    )
    record = None
    record_workspace_id = None
    if record_id:
        model = get_entity_model(entity)
        record = await db.get(model, record_id) if model else None
        if not record or not await row_scope_service.can_access_record(
            record,
            entity,
            user.id,
            user.role_ids,
            user.roles,
            user.is_superuser,
        ):
            raise HTTPException(status_code=403, detail="Permission denied")
        record_workspace_id = getattr(record, "workspace_id", None)
    scope_workspace_id = record_workspace_id or context.active_workspace_id
    
    if not current_state:
        # Get initial state if no current state provided
        initial_state = await workflow_service.get_initial_state(
            entity, workspace_id=scope_workspace_id
        )
        current_state = initial_state
    else:
        current_state = generate_slug(current_state)

    if not current_state:
        return api_response(
            status="success",
            message="No workflow configured for this entity",
            data=[]
        )
    
    # Get available transitions
    transitions = await workflow_service.get_available_actions(
        entity,
        current_state,
        user,
        record_id,
        workspace_id=scope_workspace_id,
    )
    
    return api_response(
        status="success",
        message="Transitions retrieved successfully",
        data=transitions
    )


# ============================================================================
# Workflow Transition CRUD
# ============================================================================

@router.post("/{workflow_id}/transitions")
async def add_transition_to_workflow(
    workflow_id: str,
    payload: TransitionInput,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Add a transition to a workflow."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")
    action = await db.get(WorkflowAction, payload.action_id)
    if not action:
        return api_response("error", "Action not found")

    # Verify the state links belong to this workflow
    from_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == payload.from_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    from_link = from_link_result.scalar_one_or_none()
    if not from_link:
        return api_response("error", "Source state link not found in this workflow")

    to_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == payload.to_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    to_link = to_link_result.scalar_one_or_none()
    if not to_link:
        return api_response("error", "Target state link not found in this workflow")

    # Count existing transitions for sort_order
    state_link_ids = [payload.from_state_link_id, payload.to_state_link_id]
    trans_count_result = await db.execute(
        select(func.count()).select_from(WorkflowTransition).where(
            (WorkflowTransition.from_state_link_id.in_(state_link_ids)) |
            (WorkflowTransition.to_state_link_id.in_(state_link_ids))
        )
    )
    sort_order = trans_count_result.scalar()

    transition = WorkflowTransition(
        from_state_link_id=payload.from_state_link_id,
        action_id=payload.action_id,
        to_state_link_id=payload.to_state_link_id,
        sort_order=sort_order,
    )
    transition.set_allowed_roles(payload.allowed_roles)
    
    # Save handle assignments to visual_config
    if payload.source_handle or payload.target_handle:
        visual_config = {}
        if payload.source_handle:
            visual_config["sourceHandle"] = payload.source_handle
        if payload.target_handle:
            visual_config["targetHandle"] = payload.target_handle
        transition.visual_config = visual_config
    
    db.add(transition)
    await db.commit()

    return api_response("success", "Transition added", {"id": transition.id})


@router.put("/{workflow_id}/transitions/{transition_id}")
async def update_transition(
    workflow_id: str,
    transition_id: str,
    payload: TransitionInput,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Update a transition."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")
    action = await db.get(WorkflowAction, payload.action_id)
    if not action:
        return api_response("error", "Action not found")

    # Verify the transition exists and belongs to this workflow (via state links)
    transition_result = await db.execute(
        select(WorkflowTransition).where(WorkflowTransition.id == transition_id)
    )
    transition = transition_result.scalar_one_or_none()

    if not transition:
        return api_response("error", "Transition not found")
    transition_link = await db.scalar(
        select(WorkflowStateLink.id).where(
            WorkflowStateLink.id == transition.from_state_link_id,
            WorkflowStateLink.workflow_id == workflow.id,
        )
    )
    if not transition_link:
        return api_response("error", "Transition does not belong to this workflow")

    # Verify the new state links belong to this workflow
    from_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == payload.from_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    from_link = from_link_result.scalar_one_or_none()
    if not from_link:
        return api_response("error", "Source state link not found in this workflow")

    to_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == payload.to_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    to_link = to_link_result.scalar_one_or_none()
    if not to_link:
        return api_response("error", "Target state link not found in this workflow")

    transition.from_state_link_id = payload.from_state_link_id
    transition.action_id = payload.action_id
    transition.to_state_link_id = payload.to_state_link_id
    transition.set_allowed_roles(payload.allowed_roles)
    visual_config = transition.get_visual_config()
    if payload.source_handle:
        visual_config["sourceHandle"] = payload.source_handle
    if payload.target_handle:
        visual_config["targetHandle"] = payload.target_handle
    transition.set_visual_config(visual_config)

    await db.commit()
    return api_response("success", "Transition updated")


@router.delete("/{workflow_id}/transitions/{transition_id}")
async def remove_transition_from_workflow(
    workflow_id: str,
    transition_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Remove a transition from a workflow."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")

    # Verify the transition exists and belongs to this workflow (via state links)
    transition_result = await db.execute(
        select(WorkflowTransition).where(WorkflowTransition.id == transition_id)
    )
    transition = transition_result.scalar_one_or_none()

    if not transition:
        return api_response("error", "Transition not found")

    # Verify the transition's state links belong to this workflow
    from_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == transition.from_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    from_link = from_link_result.scalar_one_or_none()
    if not from_link:
        return api_response("error", "Transition does not belong to this workflow")

    await db.delete(transition)
    await db.commit()
    return api_response("success", "Transition removed")


@router.put("/{workflow_id}/transitions/{transition_id}/visual-config")
async def update_transition_visual_config(
    workflow_id: str,
    transition_id: str,
    payload: VisualConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Update visual config (handle routing, edge style) for a transition."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")

    # Verify the transition exists and belongs to this workflow (via state links)
    transition_result = await db.execute(
        select(WorkflowTransition).where(WorkflowTransition.id == transition_id)
    )
    transition = transition_result.scalar_one_or_none()
    if not transition:
        return api_response("error", "Transition not found")

    # Verify the transition's state links belong to this workflow
    from_link_result = await db.execute(
        select(WorkflowStateLink).where(
            WorkflowStateLink.id == transition.from_state_link_id,
            WorkflowStateLink.workflow_id == workflow_id
        )
    )
    from_link = from_link_result.scalar_one_or_none()
    if not from_link:
        return api_response("error", "Transition does not belong to this workflow")

    transition.set_visual_config(payload.visual_config)
    await db.commit()
    return api_response("success", "Visual config updated")


