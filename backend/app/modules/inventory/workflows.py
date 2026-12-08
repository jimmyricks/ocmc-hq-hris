from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.roles import RoleCode
from app.core.framework.models.workflow import Workflow
from app.core.framework.models.workflow_action import WorkflowAction
from app.core.framework.models.workflow_state import WorkflowState, generate_slug
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition


async def _state(db: AsyncSession, label: str, color: str) -> WorkflowState:
    slug = generate_slug(label)
    state = await db.scalar(select(WorkflowState).where(WorkflowState.slug == slug))
    if not state:
        state = WorkflowState(label=label, slug=slug, color=color)
        db.add(state)
        await db.flush()
    return state


async def _action(db: AsyncSession, label: str) -> WorkflowAction:
    slug = generate_slug(label)
    action = await db.scalar(select(WorkflowAction).where(WorkflowAction.slug == slug))
    if not action:
        action = WorkflowAction(label=label, slug=slug)
        db.add(action)
        await db.flush()
    return action


async def _ensure_workflow(
    db: AsyncSession,
    entity: str,
    name: str,
    states: list[tuple[str, str]],
    transitions: list[tuple[str, str, str, list[str]]],
) -> None:
    workflow = await db.scalar(
        select(Workflow).where(
            Workflow.target_entity == entity,
            Workflow.workspace_id.is_(None),
        )
    )
    if workflow:
        return

    workflow = Workflow(
        name=name,
        target_entity=entity,
        workspace_id=None,
        is_active=True,
        is_default=True,
    )
    db.add(workflow)
    await db.flush()

    links: dict[str, WorkflowStateLink] = {}
    for index, (label, color) in enumerate(states):
        state = await _state(db, label, color)
        link = WorkflowStateLink(
            workflow_id=workflow.id,
            state_id=state.id,
            is_initial=index == 0,
            sort_order=index,
        )
        db.add(link)
        await db.flush()
        links[state.slug] = link

    for index, (from_slug, action_label, to_slug, roles) in enumerate(transitions):
        action = await _action(db, action_label)
        transition = WorkflowTransition(
            from_state_link_id=links[from_slug].id,
            action_id=action.id,
            to_state_link_id=links[to_slug].id,
            sort_order=index,
        )
        transition.set_allowed_roles(roles)
        db.add(transition)
    await db.flush()


async def seed_inventory_workflows(db: AsyncSession) -> None:
    admin_roles = [RoleCode.ADMINISTRATOR]
    await _ensure_workflow(
        db,
        "purchase_request",
        "Purchase Request Approval",
        [("Draft", "neutral"), ("Pending Approval", "warning"), ("Approved", "success"), ("Rejected", "error")],
        [
            ("draft", "Submit for Approval", "pending_approval", ["$owner"]),
            ("pending_approval", "Approve", "approved", admin_roles),
            ("pending_approval", "Reject", "rejected", admin_roles),
        ],
    )
    await _ensure_workflow(
        db,
        "purchase_receipt",
        "Purchase Receipt Confirmation",
        [("Draft", "neutral"), ("Pending Confirmation", "warning"), ("Confirmed", "success"), ("Rejected", "error")],
        [
            ("draft", "Submit Receipt", "pending_confirmation", admin_roles),
            ("pending_confirmation", "Confirm Receipt", "confirmed", admin_roles),
            ("pending_confirmation", "Reject Receipt", "rejected", admin_roles),
        ],
    )
    await db.commit()
