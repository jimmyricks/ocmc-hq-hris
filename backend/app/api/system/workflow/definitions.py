"""
Workflow definitions: global states and actions, and the workflow records that use them.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.security import get_current_user_from_token, CurrentUser
from app.core.framework.models.workflow import Workflow
from app.core.framework.models.workflow_state import WorkflowState, generate_slug
from app.core.framework.models.workflow_action import WorkflowAction
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition
from app.api.schemas.workflow import (
    StateCreate,
    StateUpdate,
    ActionCreate,
    ActionUpdate,
    WorkflowCreate,
    WorkflowUpdate,
)
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.services import WorkspaceService
from app.api.system.workflow.common import (
    api_response,
    require_superuser,
    _is_admin,
    require_workflow_manager,
    require_workflow_access,
    _set_default_scope,
    _workspace_names,
)

router = APIRouter(prefix="/workflow", tags=["workflow"])


# ============================================================================
# Global Workflow States CRUD
# ============================================================================

@router.get("/states")
async def list_states(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """List workflow states available to a workflow manager."""
    await require_workflow_manager(db, current_user, workspace_id)
    result = await db.execute(select(WorkflowState).order_by(WorkflowState.label.asc()))
    states = result.scalars().all()
    return api_response("success", "States retrieved", [
        {"id": s.id, "label": s.label, "slug": s.slug, "color": s.color}
        for s in states
    ])


@router.post("/states")
async def create_state(
    payload: StateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Create a workflow state available to managed workspaces."""
    await require_workflow_manager(db, current_user, workspace_id)
    
    slug = generate_slug(payload.label)
    existing = await db.execute(select(WorkflowState).where(WorkflowState.slug == slug))
    if existing.scalar_one_or_none():
        return api_response("error", f"State with slug '{slug}' already exists")
    
    state = WorkflowState(label=payload.label, slug=slug, color=payload.color or "neutral")
    db.add(state)
    await db.commit()
    await db.refresh(state)
    
    return api_response(
        "success",
        "State created",
        {
            "id": state.id,
            "slug": state.slug,
            "label": state.label,
            "color": state.color,
        },
    )


@router.put("/states/{state_id}")
async def update_state(
    state_id: str,
    payload: StateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Update a global workflow state."""
    require_superuser(current_user)
    
    result = await db.execute(select(WorkflowState).where(WorkflowState.id == state_id))
    state = result.scalar_one_or_none()
    if not state:
        return api_response("error", "State not found")
    
    if payload.label is not None:
        new_slug = generate_slug(payload.label)
        if new_slug != state.slug:
            existing = await db.execute(select(WorkflowState).where(WorkflowState.slug == new_slug))
            if existing.scalar_one_or_none():
                return api_response("error", f"State with slug '{new_slug}' already exists")
        state.label = payload.label
        state.slug = new_slug
    if payload.color is not None:
        state.color = payload.color
    
    await db.commit()
    return api_response("success", "State updated", {"id": state.id, "slug": state.slug})


@router.delete("/states/{state_id}")
async def delete_state(
    state_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Delete a global workflow state. Fails if referenced by any workflow."""
    require_superuser(current_user)

    result = await db.execute(select(WorkflowState).where(WorkflowState.id == state_id))
    state = result.scalar_one_or_none()
    if not state:
        return api_response("error", "State not found")

    # Check if referenced by any workflow
    link_count = await db.execute(
        select(func.count()).select_from(WorkflowStateLink).where(WorkflowStateLink.state_id == state_id)
    )
    if link_count.scalar() > 0:
        return api_response("error", "Cannot delete: state is used by one or more workflows")

    # Check if referenced by any transitions via state links
    state_links_result = await db.execute(
        select(WorkflowStateLink.id).where(WorkflowStateLink.state_id == state_id)
    )
    state_link_ids = [sl.id for sl in state_links_result.scalars().all()]

    if state_link_ids:
        trans_count = await db.execute(
            select(func.count()).select_from(WorkflowTransition).where(
                (WorkflowTransition.from_state_link_id.in_(state_link_ids)) |
                (WorkflowTransition.to_state_link_id.in_(state_link_ids))
            )
        )
        if trans_count.scalar() > 0:
            return api_response("error", "Cannot delete: state is used in workflow transitions")

    await db.delete(state)
    await db.commit()
    return api_response("success", "State deleted")


# ============================================================================
# Global Workflow Actions CRUD
# ============================================================================

@router.get("/actions")
async def list_actions(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """List workflow actions available to a workflow manager."""
    await require_workflow_manager(db, current_user, workspace_id)
    result = await db.execute(select(WorkflowAction).order_by(WorkflowAction.label.asc()))
    actions = result.scalars().all()
    return api_response("success", "Actions retrieved", [
        {"id": a.id, "label": a.label, "slug": a.slug}
        for a in actions
    ])


@router.post("/actions")
async def create_action(
    payload: ActionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Create a workflow action available to managed workspaces."""
    await require_workflow_manager(db, current_user, workspace_id)
    
    slug = generate_slug(payload.label)
    existing = await db.execute(select(WorkflowAction).where(WorkflowAction.slug == slug))
    if existing.scalar_one_or_none():
        return api_response("error", f"Action with slug '{slug}' already exists")
    
    action = WorkflowAction(label=payload.label, slug=slug)
    db.add(action)
    await db.commit()
    await db.refresh(action)
    
    return api_response(
        "success",
        "Action created",
        {"id": action.id, "slug": action.slug, "label": action.label},
    )


@router.put("/actions/{action_id}")
async def update_action(
    action_id: str,
    payload: ActionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Update a global workflow action."""
    require_superuser(current_user)
    
    result = await db.execute(select(WorkflowAction).where(WorkflowAction.id == action_id))
    action = result.scalar_one_or_none()
    if not action:
        return api_response("error", "Action not found")
    
    if payload.label is not None:
        new_slug = generate_slug(payload.label)
        if new_slug != action.slug:
            existing = await db.execute(select(WorkflowAction).where(WorkflowAction.slug == new_slug))
            if existing.scalar_one_or_none():
                return api_response("error", f"Action with slug '{new_slug}' already exists")
        action.label = payload.label
        action.slug = new_slug
    
    await db.commit()
    return api_response("success", "Action updated", {"id": action.id, "slug": action.slug})


@router.delete("/actions/{action_id}")
async def delete_action(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Delete a global workflow action. Fails if referenced by any workflow transition."""
    require_superuser(current_user)
    
    result = await db.execute(select(WorkflowAction).where(WorkflowAction.id == action_id))
    action = result.scalar_one_or_none()
    if not action:
        return api_response("error", "Action not found")
    
    trans_count = await db.execute(
        select(func.count()).select_from(WorkflowTransition).where(WorkflowTransition.action_id == action_id)
    )
    if trans_count.scalar() > 0:
        return api_response("error", "Cannot delete: action is used in workflow transitions")
    
    await db.delete(action)
    await db.commit()
    return api_response("success", "Action deleted")


# ============================================================================
# Workflow CRUD
# ============================================================================

@router.get("")
async def list_workflows(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    search: str | None = Query(None),
    is_active: list[bool] | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """List workflows available to the selected workflow manager scope."""
    context = await require_workflow_manager(db, current_user, workspace_id)

    query = (
        select(Workflow)
        .options(selectinload(Workflow.state_links))
        .order_by(Workflow.target_entity.asc(), Workflow.name.asc())
    )
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.where(
            Workflow.name.ilike(pattern) | Workflow.target_entity.ilike(pattern)
        )
    if is_active and len(set(is_active)) == 1:
        query = query.where(Workflow.is_active == is_active[0])
    if not _is_admin(current_user):
        query = query.where(Workflow.workspace_id == context.active_workspace_id)
    elif context.active_workspace_id:
        query = query.where(Workflow.workspace_id == context.active_workspace_id)

    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    result = await db.execute(
        query.offset((page - 1) * page_size).limit(page_size)
    )
    workflows = list(result.scalars().all())
    workspace_names = await _workspace_names(db, workflows)

    workflow_data = []
    for w in workflows:
        state_link_ids = [sl.id for sl in w.state_links]
        if state_link_ids:
            trans_count_result = await db.execute(
                select(func.count()).select_from(WorkflowTransition).where(
                    (WorkflowTransition.from_state_link_id.in_(state_link_ids)) |
                    (WorkflowTransition.to_state_link_id.in_(state_link_ids))
                )
            )
            transitions_count = trans_count_result.scalar()
        else:
            transitions_count = 0

        workflow_data.append({
            "id": w.id,
            "name": w.name,
            "target_entity": w.target_entity,
            "workspace_id": w.workspace_id,
            "workspace_name": workspace_names.get(w.workspace_id),
            "is_active": w.is_active,
            "is_default": w.is_default,
            "states_count": len(w.state_links),
            "transitions_count": transitions_count,
        })

    return {
        "status": "success",
        "message": "Workflows retrieved",
        "data": workflow_data,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{workflow_id}")
async def get_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Get workflow with states and transitions."""
    result = await db.execute(
        select(Workflow)
        .where(Workflow.id == workflow_id)
        .options(
            selectinload(Workflow.state_links).selectinload(WorkflowStateLink.state),
            selectinload(Workflow.state_links)
            .selectinload(WorkflowStateLink.outgoing_transitions)
            .selectinload(WorkflowTransition.action_ref)
        )
    )
    workflow = result.scalar_one_or_none()

    if not workflow:
        return api_response("error", "Workflow not found")
    await require_workflow_access(db, current_user, workflow, workspace_id)

    # Collect transitions from state links
    transitions = []
    transition_ids = set()
    for sl in workflow.state_links:
        for t in sl.outgoing_transitions:
            if t.id not in transition_ids:
                transitions.append(t)
                transition_ids.add(t.id)

    return api_response("success", "Workflow retrieved", {
        "id": workflow.id,
        "name": workflow.name,
        "target_entity": workflow.target_entity,
        "workspace_id": workflow.workspace_id,
        "is_active": workflow.is_active,
        "is_default": workflow.is_default,
        "state_links": [
            {
                "id": sl.id,
                "state_id": sl.state_id,
                "state_slug": sl.state.slug,
                "state_label": sl.state.label,
                "state_color": sl.state.color,
                "is_initial": sl.is_initial,
                "sort_order": sl.sort_order,
                "visual_config": sl.get_visual_config(),
            }
            for sl in sorted(workflow.state_links, key=lambda x: x.sort_order)
        ],
        "transitions": [
            {
                "id": t.id,
                "from_state_link_id": t.from_state_link_id,
                "from_state_slug": t.from_state_link.state.slug,
                "action_id": t.action_id,
                "action_slug": t.action_ref.slug if t.action_ref else None,
                "action_label": t.action_ref.label if t.action_ref else None,
                "to_state_link_id": t.to_state_link_id,
                "to_state_slug": t.to_state_link.state.slug,
                "sort_order": t.sort_order,
                "allowed_roles": t.get_allowed_roles(),
                "visual_config": t.get_visual_config(),
            }
            for t in sorted(transitions, key=lambda x: x.sort_order)
        ],
    })


@router.get("/by-entity/{target_entity}")
async def get_workflow_by_entity(
    target_entity: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Get the selected workspace's workflow for an entity."""
    context = await require_workflow_manager(db, current_user, workspace_id)
    workflow = await WorkflowRepository(db).get_workflow(
        target_entity,
        workspace_id=context.active_workspace_id,
    )

    if not workflow:
        return api_response("error", f"No workflow for entity '{target_entity}'")

    initial_state = next((sl for sl in workflow.state_links if sl.is_initial), None)

    # Collect transitions from state links
    transitions = []
    transition_ids = set()
    for sl in workflow.state_links:
        for t in sl.outgoing_transitions:
            if t.id not in transition_ids:
                transitions.append(t)
                transition_ids.add(t.id)

    return api_response("success", "Workflow retrieved", {
        "id": workflow.id,
        "name": workflow.name,
        "target_entity": workflow.target_entity,
        "workspace_id": workflow.workspace_id,
        "is_active": workflow.is_active,
        "is_default": workflow.is_default,
        "initial_state": initial_state.state.slug if initial_state else None,
        "state_links": [
            {
                "id": sl.id,
                "state_id": sl.state_id,
                "state_slug": sl.state.slug,
                "state_label": sl.state.label,
                "state_color": sl.state.color,
                "is_initial": sl.is_initial,
            }
            for sl in sorted(workflow.state_links, key=lambda x: x.sort_order)
        ],
        "transitions": [
            {
                "id": t.id,
                "from_state_slug": t.from_state_link.state.slug,
                "action_slug": t.action_ref.slug if t.action_ref else None,
                "to_state_slug": t.to_state_link.state.slug,
            }
            for t in sorted(transitions, key=lambda x: x.sort_order)
        ],
    })


@router.post("")
async def create_workflow(
    payload: WorkflowCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Create a workflow in the selected workspace, or a legacy global workflow."""
    context = await require_workflow_manager(db, current_user, workspace_id)
    scope_workspace_id = payload.workspace_id or context.active_workspace_id
    if not _is_admin(current_user) and not scope_workspace_id:
        raise HTTPException(status_code=403, detail="Workspace access required")
    if scope_workspace_id:
        workspace = await db.get(Workspace, scope_workspace_id)
        if not workspace or not workspace.is_active:
            raise HTTPException(status_code=404, detail="Workspace not found")
        if not _is_admin(current_user):
            await WorkspaceService.require_workspace_role(
                db,
                current_user,
                scope_workspace_id,
                "supervisor",
                workspace_id,
            )

    if not scope_workspace_id:
        existing = await db.execute(
            select(Workflow).where(
                Workflow.target_entity == payload.target_entity,
                Workflow.workspace_id.is_(None),
            )
        )
        if existing.scalar_one_or_none():
            return api_response(
                "error", f"Global workflow for '{payload.target_entity}' already exists"
            )

    initial_count = sum(1 for sl in payload.state_links if sl.is_initial)
    if initial_count > 1:
        return api_response("error", "Only one state can be marked as initial")
    state_ids = {sl.state_id for sl in payload.state_links}
    if len(state_ids) != len(payload.state_links):
        return api_response("error", "Duplicate states are not allowed in a workflow")
    for transition in payload.transitions:
        if (
            transition.from_state_id not in state_ids
            or transition.to_state_id not in state_ids
        ):
            return api_response(
                "error", "Invalid state IDs in transition - state not in workflow"
            )
    if state_ids:
        existing_states = await db.execute(
            select(WorkflowState.id).where(WorkflowState.id.in_(state_ids))
        )
        if len(set(existing_states.scalars().all())) != len(state_ids):
            return api_response("error", "One or more workflow states were not found")
    action_ids = {transition.action_id for transition in payload.transitions}
    if action_ids:
        existing_actions = await db.execute(
            select(WorkflowAction.id).where(WorkflowAction.id.in_(action_ids))
        )
        if len(set(existing_actions.scalars().all())) != len(action_ids):
            return api_response("error", "One or more workflow actions were not found")

    workflow = Workflow(
        name=payload.name,
        target_entity=payload.target_entity,
        workspace_id=scope_workspace_id,
        is_active=payload.is_active,
    )
    db.add(workflow)
    await db.flush()
    if scope_workspace_id:
        scope_count = await db.scalar(
            select(func.count()).select_from(Workflow).where(
                Workflow.id != workflow.id,
                Workflow.workspace_id == scope_workspace_id,
                Workflow.target_entity == payload.target_entity,
            )
        )
        await _set_default_scope(
            db, workflow, payload.is_default or not scope_count
        )
    else:
        workflow.is_default = payload.is_default

    state_link_map = {}
    for i, sl in enumerate(payload.state_links):
        link = WorkflowStateLink(
            workflow_id=workflow.id,
            state_id=sl.state_id,
            is_initial=sl.is_initial,
            sort_order=sl.sort_order if sl.sort_order is not None else i,
        )
        link.set_visual_config(sl.visual_config)
        db.add(link)
        await db.flush()
        state_link_map[sl.state_id] = link.id

    for i, t in enumerate(payload.transitions):
        from_state_link_id = state_link_map.get(t.from_state_id)
        to_state_link_id = state_link_map.get(t.to_state_id)
        if not from_state_link_id or not to_state_link_id:
            return api_response(
                "error", "Invalid state IDs in transition - state not in workflow"
            )

        transition = WorkflowTransition(
            from_state_link_id=from_state_link_id,
            action_id=t.action_id,
            to_state_link_id=to_state_link_id,
            sort_order=i,
        )
        transition.set_allowed_roles(t.allowed_roles)
        visual_config = dict(t.visual_config or {})
        if t.source_handle:
            visual_config["sourceHandle"] = t.source_handle
        if t.target_handle:
            visual_config["targetHandle"] = t.target_handle
        transition.set_visual_config(visual_config)
        db.add(transition)

    await db.commit()
    return api_response(
        "success",
        f"Workflow created for '{payload.target_entity}'",
        {"id": workflow.id, "workspace_id": workflow.workspace_id},
    )


@router.put("/{workflow_id}")
async def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Update a workflow. Replaces state_links/transitions if provided."""
    result = await db.execute(
        select(Workflow)
        .where(Workflow.id == workflow_id)
        .options(selectinload(Workflow.state_links))
    )
    workflow = result.scalar_one_or_none()

    if not workflow:
        return api_response("error", "Workflow not found")
    await require_workflow_access(db, current_user, workflow, workspace_id)

    if payload.name is not None:
        workflow.name = payload.name
    if payload.is_active is not None:
        workflow.is_active = payload.is_active
    if payload.is_default is not None:
        await _set_default_scope(db, workflow, payload.is_default)

    if payload.state_links is not None:
        initial_count = sum(1 for sl in payload.state_links if sl.is_initial)
        if initial_count > 1:
            return api_response("error", "Only one state can be marked as initial")
        state_ids = {sl.state_id for sl in payload.state_links}
        if len(state_ids) != len(payload.state_links):
            return api_response(
                "error", "Duplicate states are not allowed in a workflow"
            )
        if payload.transitions is not None:
            for transition in payload.transitions:
                if (
                    transition.from_state_id not in state_ids
                    or transition.to_state_id not in state_ids
                ):
                    return api_response(
                        "error",
                        "Invalid state IDs in transition - state not in workflow",
                    )
            action_ids = {
                transition.action_id for transition in payload.transitions
            }
            if action_ids:
                existing_actions = await db.execute(
                    select(WorkflowAction.id).where(
                        WorkflowAction.id.in_(action_ids)
                    )
                )
                if len(set(existing_actions.scalars().all())) != len(action_ids):
                    return api_response(
                        "error", "One or more workflow actions were not found"
                    )
        if state_ids:
            existing_states = await db.execute(
                select(WorkflowState.id).where(WorkflowState.id.in_(state_ids))
            )
            if len(set(existing_states.scalars().all())) != len(state_ids):
                return api_response(
                    "error", "One or more workflow states were not found"
                )

        for sl in workflow.state_links:
            await db.delete(sl)

        state_link_map = {}
        for i, sl in enumerate(payload.state_links):
            link = WorkflowStateLink(
                workflow_id=workflow.id,
                state_id=sl.state_id,
                is_initial=sl.is_initial,
                sort_order=sl.sort_order if sl.sort_order is not None else i,
            )
            link.set_visual_config(sl.visual_config)
            db.add(link)
            await db.flush()
            state_link_map[sl.state_id] = link.id

        if payload.transitions is not None:
            for i, t in enumerate(payload.transitions):
                from_state_link_id = state_link_map.get(t.from_state_id)
                to_state_link_id = state_link_map.get(t.to_state_id)
                if not from_state_link_id or not to_state_link_id:
                    return api_response(
                        "error",
                        "Invalid state IDs in transition - state not in workflow",
                    )

                transition = WorkflowTransition(
                    from_state_link_id=from_state_link_id,
                    action_id=t.action_id,
                    to_state_link_id=to_state_link_id,
                    sort_order=i,
                )
                transition.set_allowed_roles(t.allowed_roles)
                visual_config = dict(t.visual_config or {})
                if t.source_handle:
                    visual_config["sourceHandle"] = t.source_handle
                if t.target_handle:
                    visual_config["targetHandle"] = t.target_handle
                transition.set_visual_config(visual_config)
                db.add(transition)

    await db.commit()
    return api_response("success", "Workflow updated")


@router.delete("/{workflow_id}")
async def delete_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    workspace_id: Optional[str] = Header(None, alias="X-Workspace-ID"),
):
    """Delete a workflow (cascades to state_links and transitions)."""
    result = await db.execute(select(Workflow).where(Workflow.id == workflow_id))
    workflow = result.scalar_one_or_none()

    if not workflow:
        return api_response("error", "Workflow not found")
    await require_workflow_access(db, current_user, workflow, workspace_id)

    was_default = workflow.is_default
    scope_workspace_id = workflow.workspace_id
    target_entity = workflow.target_entity
    await db.delete(workflow)
    await db.flush()
    if was_default and scope_workspace_id:
        fallback = await db.scalar(
            select(Workflow.id)
            .where(
                Workflow.workspace_id == scope_workspace_id,
                Workflow.target_entity == target_entity,
                Workflow.is_active == True,
            )
            .order_by(Workflow.created_at.asc())
        )
        if fallback:
            replacement = await db.get(Workflow, fallback)
            if replacement:
                replacement.is_default = True
    await db.commit()
    return api_response("success", "Workflow deleted")


