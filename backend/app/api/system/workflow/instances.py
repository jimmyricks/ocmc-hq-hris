"""
Workflow instances: states placed in a workflow, their initial state, and the layout.
"""
from typing import Optional
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.core.database import get_db
from app.core.security import get_current_user_from_token, CurrentUser
from app.core.framework.models.workflow_state import WorkflowState
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition
from app.api.schemas.workflow import StateLinkInput, WorkflowLayoutUpdate
from app.api.system.workflow.common import api_response, _get_accessible_workflow

router = APIRouter(prefix="/workflow", tags=["workflow"])


# ============================================================================
# Workflow State Link CRUD (add/remove states from a workflow)
# ============================================================================

@router.post("/{workflow_id}/states")
async def add_state_to_workflow(
    workflow_id: str,
    payload: StateLinkInput,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Add a global state to a workflow."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")
    await db.refresh(workflow, ["state_links"])
    
    # Check state exists
    state_result = await db.execute(select(WorkflowState).where(WorkflowState.id == payload.state_id))
    if not state_result.scalar_one_or_none():
        return api_response("error", "State not found")
    
    # Check duplicate
    if any(sl.state_id == payload.state_id for sl in workflow.state_links):
        return api_response("error", "State already linked to this workflow")
    
    # If setting as initial, unset others
    if payload.is_initial:
        for sl in workflow.state_links:
            if sl.is_initial:
                sl.is_initial = False
    
    link = WorkflowStateLink(
        workflow_id=workflow.id,
        state_id=payload.state_id,
        is_initial=payload.is_initial,
        sort_order=len(workflow.state_links),
    )
    db.add(link)
    await db.commit()
    
    return api_response("success", "State added to workflow", {"id": link.id})


@router.delete("/{workflow_id}/states/{state_link_id}")
async def remove_state_from_workflow(
    workflow_id: str,
    state_link_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Remove a state link from a workflow (does not delete the global state)."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")

    result = await db.execute(
        select(WorkflowStateLink)
        .where(WorkflowStateLink.id == state_link_id, WorkflowStateLink.workflow_id == workflow_id)
    )
    link = result.scalar_one_or_none()

    if not link:
        return api_response("error", "State link not found")

    # Check if this state link is used in any transitions
    trans_count = await db.execute(
        select(func.count()).select_from(WorkflowTransition).where(
            (WorkflowTransition.from_state_link_id == state_link_id) |
            (WorkflowTransition.to_state_link_id == state_link_id)
        )
    )
    if trans_count.scalar() > 0:
        return api_response("error", "Cannot delete: state is used in one or more transitions")

    await db.delete(link)
    await db.commit()
    return api_response("success", "State removed from workflow")


@router.put("/{workflow_id}/states/{state_link_id}")
async def update_state_link(
    workflow_id: str,
    state_link_id: str,
    payload: StateLinkInput,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Update a state link."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")
    await db.refresh(workflow, ["state_links"])
    
    target_link = None
    for sl in workflow.state_links:
        if sl.id == state_link_id:
            target_link = sl
            break
    
    if not target_link:
        return api_response("error", "State link not found")

    if payload.state_id != target_link.state_id:
        state_result = await db.execute(
            select(WorkflowState).where(WorkflowState.id == payload.state_id)
        )
        if not state_result.scalar_one_or_none():
            return api_response("error", "State not found")
        target_link.state_id = payload.state_id
    if payload.sort_order is not None:
        target_link.sort_order = payload.sort_order
    if payload.visual_config is not None:
        target_link.set_visual_config(payload.visual_config)
    
    if payload.is_initial:
        for sl in workflow.state_links:
            sl.is_initial = False
        target_link.is_initial = True
    else:
        target_link.is_initial = False
    
    await db.commit()
    return api_response("success", "State link updated")


@router.put("/{workflow_id}/states/{state_link_id}/set-initial")
async def set_initial_state(
    workflow_id: str,
    state_link_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Set a state as the initial state for a workflow."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")
    await db.refresh(workflow, ["state_links"])
    
    target_link = None
    for sl in workflow.state_links:
        if sl.id == state_link_id:
            target_link = sl
        sl.is_initial = False
    
    if not target_link:
        return api_response("error", "State link not found")
    
    target_link.is_initial = True
    await db.commit()
    return api_response("success", "Initial state updated")


@router.put("/{workflow_id}/layout")
async def update_workflow_layout(
    workflow_id: str,
    payload: WorkflowLayoutUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Update layout (positions) for all state links in a workflow."""
    workflow = await _get_accessible_workflow(
        db, workflow_id, current_user, workspace_id
    )
    if not workflow:
        return api_response("error", "Workflow not found")

    # Get all state links for this workflow
    result = await db.execute(
        select(WorkflowStateLink)
        .where(WorkflowStateLink.workflow_id == workflow_id)
    )
    links = result.scalars().all()

    # Create a mapping of state_link_id to link object
    link_map = {link.id: link for link in links}

    # Update each state link's visual config
    for item in payload.layout:
        state_link_id = item.get("state_link_id")
        visual_config = item.get("visual_config")

        if state_link_id in link_map:
            link_map[state_link_id].set_visual_config(visual_config)

    await db.commit()
    return api_response("success", "Workflow layout updated")


