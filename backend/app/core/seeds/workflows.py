"""
Seed: Workflows
===============

Creates the standard workspace task workflow once for each workspace, and
realigns existing standard-lifecycle workflows to the canonical definition.

The canonical task lifecycle is:

    To Do -(Start)> In Progress -(Submit)> For Review -(Approve)> Approved -(Close)> Closed
                                                         \-(Revise)> In Progress

The Close transition is system-only: it carries the ``system:payroll`` role,
which no user can hold, and payroll automation performs it when a payroll
period is approved.
"""
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.framework.models.workflow import Workflow
from app.core.framework.models.workflow_action import WorkflowAction
from app.core.framework.models.workflow_state import WorkflowState, generate_slug
from app.core.framework.models.workflow_state_link import WorkflowStateLink
from app.core.framework.models.workflow_transition import WorkflowTransition
from app.core.seeds import SeedResult
from app.modules.workspaces.models import Workspace


DEFAULT_TASK_STATES: list[tuple[str, str, int, int]] = [
    # (label, color, x, y)
    ("To Do", "neutral", 0, 80),
    ("In Progress", "primary", 280, 80),
    ("For Review", "warning", 560, 80),
    ("Approved", "success", 840, 80),
    ("Closed", "success", 1120, 80),
]

DEFAULT_TASK_TRANSITIONS: list[tuple[str, str, str, list[str]]] = [
    ("to_do", "start", "in_progress", ["project:member", "project:manager"]),
    ("in_progress", "submit", "for_review", ["project:member"]),
    ("for_review", "approve", "approved", ["project:manager", "project_manager"]),
    ("for_review", "revise", "in_progress", ["project:manager", "project_manager"]),
    ("approved", "close", "closed", ["system:payroll"]),
]

ACTION_LABELS = {
    "start": "Start",
    "submit": "Submit",
    "approve": "Approve",
    "revise": "Revise",
    "close": "Close",
}

# State slugs of the retired lifecycle. A task workflow whose links use only
# these slugs (or the new canonical ones) is realigned to the canonical
# definition; customized workflows are left untouched.
_LEGACY_STATE_SLUGS = {
    "draft",
    "pending",
    "for_approval",
    "approved",
    "needs_revision",
    "closed",
}
_CANONICAL_STATE_SLUGS = {generate_slug(label) for label, _, _, _ in DEFAULT_TASK_STATES}


async def _ensure_state(
    db: AsyncSession, label: str, color: str
) -> tuple[WorkflowState, bool]:
    slug = generate_slug(label)
    state = await db.scalar(
        select(WorkflowState).where(WorkflowState.slug == slug)
    )
    if state:
        return state, False
    state = WorkflowState(label=label, slug=slug, color=color)
    db.add(state)
    await db.flush()
    return state, True


async def _ensure_action(db: AsyncSession, slug: str, label: str) -> tuple[WorkflowAction, bool]:
    action = await db.scalar(
        select(WorkflowAction).where(WorkflowAction.slug == slug)
    )
    if action:
        return action, False
    action = WorkflowAction(label=label, slug=slug)
    db.add(action)
    await db.flush()
    return action, True


async def _build_task_workflow_links(
    db: AsyncSession, workflow: Workflow
) -> int:
    """(Re)create the canonical state links and transitions for a task workflow."""
    created_catalog_entries = 0
    state_links: dict[str, WorkflowStateLink] = {}
    for index, (label, color, x, y) in enumerate(DEFAULT_TASK_STATES):
        state, created = await _ensure_state(db, label, color)
        created_catalog_entries += int(created)
        link = WorkflowStateLink(
            workflow_id=workflow.id,
            state_id=state.id,
            is_initial=state.slug == "to_do",
            sort_order=index,
        )
        link.set_visual_config({"x": x, "y": y})
        db.add(link)
        await db.flush()
        state_links[state.slug] = link

    for index, (from_slug, action_slug, to_slug, roles) in enumerate(
        DEFAULT_TASK_TRANSITIONS
    ):
        action, created = await _ensure_action(
            db, action_slug, ACTION_LABELS[action_slug]
        )
        created_catalog_entries += int(created)
        transition = WorkflowTransition(
            from_state_link_id=state_links[from_slug].id,
            action_id=action.id,
            to_state_link_id=state_links[to_slug].id,
            sort_order=index,
        )
        transition.set_allowed_roles(roles)
        db.add(transition)

    await db.flush()
    return created_catalog_entries


async def _create_default_task_workflow(
    db: AsyncSession, workspace: Workspace
) -> tuple[Workflow, int]:
    workflow = Workflow(
        name="Standard Task Lifecycle",
        target_entity="task",
        workspace_id=workspace.id,
        is_active=True,
        is_default=True,
    )
    db.add(workflow)
    await db.flush()
    created = await _build_task_workflow_links(db, workflow)
    return workflow, created


async def _workflow_state_slugs(db: AsyncSession, workflow: Workflow) -> set[str]:
    rows = await db.execute(
        select(WorkflowState.slug)
        .join(WorkflowStateLink, WorkflowStateLink.state_id == WorkflowState.id)
        .where(WorkflowStateLink.workflow_id == workflow.id)
    )
    return {row for row in rows.scalars().all()}


async def _workflow_transition_signature(
    db: AsyncSession, workflow: Workflow
) -> set[tuple[str, str, str, tuple[str, ...]]]:
    links = (
        await db.scalars(
            select(WorkflowStateLink)
            .where(WorkflowStateLink.workflow_id == workflow.id)
            .options(
                selectinload(WorkflowStateLink.state),
                selectinload(WorkflowStateLink.outgoing_transitions).selectinload(
                    WorkflowTransition.action_ref
                ),
                selectinload(WorkflowStateLink.outgoing_transitions)
                .selectinload(WorkflowTransition.to_state_link)
                .selectinload(WorkflowStateLink.state),
            )
        )
    ).all()
    signature = set()
    for link in links:
        for transition in link.outgoing_transitions:
            if (
                not link.state
                or not transition.action_ref
                or not transition.to_state_link
                or not transition.to_state_link.state
            ):
                continue
            signature.add(
                (
                    link.state.slug,
                    transition.action_ref.slug,
                    transition.to_state_link.state.slug,
                    tuple(sorted(transition.get_allowed_roles())),
                )
            )
    return signature


def _canonical_transition_signature() -> set[tuple[str, str, str, tuple[str, ...]]]:
    return {
        (from_slug, action_slug, to_slug, tuple(sorted(roles)))
        for from_slug, action_slug, to_slug, roles in DEFAULT_TASK_TRANSITIONS
    }


async def _realign_task_workflow(db: AsyncSession, workflow: Workflow) -> bool:
    """Replace a legacy standard lifecycle with the canonical one.

    Returns True when the workflow was realigned. Workflows with custom states
    are left untouched.
    """
    slugs = await _workflow_state_slugs(db, workflow)
    if not slugs:
        return False
    if slugs == _CANONICAL_STATE_SLUGS:
        signature = await _workflow_transition_signature(db, workflow)
        if signature == _canonical_transition_signature():
            return False
    elif not slugs.issubset(_LEGACY_STATE_SLUGS | _CANONICAL_STATE_SLUGS):
        return False

    link_ids = (
        select(WorkflowStateLink.id)
        .where(WorkflowStateLink.workflow_id == workflow.id)
        .scalar_subquery()
    )
    await db.execute(
        delete(WorkflowTransition).where(
            (WorkflowTransition.from_state_link_id.in_(link_ids))
            | (WorkflowTransition.to_state_link_id.in_(link_ids))
        )
    )
    await db.execute(
        delete(WorkflowStateLink).where(WorkflowStateLink.workflow_id == workflow.id)
    )
    await db.flush()
    await _build_task_workflow_links(db, workflow)
    return True


async def seed_workflows(db: AsyncSession) -> SeedResult:
    """Create or realign the global and department task workflows idempotently."""
    result = SeedResult(entity="Workflow")

    global_workflows = (
        await db.execute(
            select(Workflow)
            .where(Workflow.workspace_id.is_(None), Workflow.target_entity == "task")
            .order_by(Workflow.created_at.asc())
        )
    ).scalars().all()
    if not global_workflows:
        workflow = Workflow(
            name="Standard Task Lifecycle",
            target_entity="task",
            workspace_id=None,
            is_active=True,
            is_default=True,
        )
        db.add(workflow)
        await db.flush()
        result.created += 1 + await _build_task_workflow_links(db, workflow)
    else:
        for workflow in global_workflows:
            if await _realign_task_workflow(db, workflow):
                result.updated += 1

    workspaces = (
        await db.execute(
            select(Workspace).where(Workspace.is_active == True).order_by(Workspace.name)
        )
    ).scalars().all()

    for workspace in workspaces:
        workflows = (
            await db.execute(
                select(Workflow)
                .where(
                    Workflow.workspace_id == workspace.id,
                    Workflow.target_entity == "task",
                )
                .order_by(Workflow.created_at.asc())
            )
        ).scalars().all()
        if not workflows:
            _, catalog_created = await _create_default_task_workflow(db, workspace)
            result.created += 1 + catalog_created
            continue

        default = next((item for item in workflows if item.is_default), None)
        if not default:
            active = next((item for item in workflows if item.is_active), None)
            if active:
                active.is_default = True
                result.updated += 1
            else:
                workflows[0].is_default = True
                workflows[0].is_active = True
                result.updated += 1

        realigned = False
        for workflow in workflows:
            if await _realign_task_workflow(db, workflow):
                result.updated += 1
                realigned = True
        if not realigned:
            result.skipped += 1

    await db.commit()
    return result
