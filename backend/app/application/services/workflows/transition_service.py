"""
Workflow Transition Service
===========================
Runs one workflow transition on a record: access and lifecycle checks, the
entity hook, the state change, the ledger entry, and notifications. Refused
transitions raise APIException subclasses, which the app maps to HTTP errors.
"""
from dataclasses import dataclass
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.core.framework.models.workflow_state import generate_slug
from app.core.security import CurrentUser
from app.core.serialization import record_to_dict
from app.application.utils.doc_utils import format_state_label, get_user_id
from app.application.services.access_control.row_scope_service import RowScopeService
from app.infrastructure.database.repositories.workflow_repository import WorkflowRepository
from app.application.hooks.registry import hook_registry
from app.application.hooks.context import WorkflowContext
from app.application.services.notifications.socketio import socket_manager
from app.application.services.workflows.workflow_ledger_service import log_workflow_transition
from app.application.email_notifications.document_notify import notify_after_workflow_transition

TASK_LIFECYCLE_ACTIONS = {
    "submit",
    "submit_for_review",
    "submit_for_approval",
    "submit_work",
    "approve",
    "reject",
    "request_changes",
    "request_revision",
    "revise",
}


@dataclass
class TransitionResult:
    data: dict[str, Any]
    message: str
    from_state: Optional[str]
    to_state: Optional[str]


async def run_transition(
    db: AsyncSession,
    user: CurrentUser,
    *,
    entity: str,
    label: str,
    model: Any,
    state_field: str,
    record_id: str,
    action: str,
    row_scope_service: RowScopeService,
    workflow_repo: WorkflowRepository,
) -> TransitionResult:
    result = await db.execute(select(model).where(model.id == record_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError(label, record_id)

    if not await row_scope_service.can_access_record(
        doc, entity, user.id, user.role_ids, user.roles, user.is_superuser
    ):
        raise ForbiddenError("Permission denied")
    await row_scope_service.authorize_workflow_transition(entity, doc, user)

    workflow = await workflow_repo.get_workflow(
        entity, workspace_id=getattr(doc, "workspace_id", None)
    )
    if not workflow:
        raise BadRequestError(
            f"No workflow configured for entity '{entity}'",
            {"workflow": f"Create a workflow with target_entity='{entity}' first"},
        )

    # Get current state and normalize to slug format
    current_state_raw = getattr(doc, state_field, None)
    if not current_state_raw:
        initial_link = next((sl for sl in workflow.state_links if sl.is_initial), None)
        current_state = initial_link.state.slug if initial_link else None
    else:
        current_state = generate_slug(str(current_state_raw))

    is_valid, target_state, error = await workflow_repo.validate_transition(
        entity,
        current_state,
        action,
        user,
        record_id,
        workspace_id=getattr(doc, "workspace_id", None),
        workflow=workflow,
        doc=doc,
    )
    if not is_valid:
        raise BadRequestError(
            error,
            {"action": f"Cannot perform '{action}' from state '{current_state}'"},
        )

    if entity == "task" and action in TASK_LIFECYCLE_ACTIONS:
        raise BadRequestError(
            "Use the task submission/review endpoints for this transition so "
            "the submission and approval records stay in sync.",
            {"action": f"'{action}' requires task lifecycle data"},
        )

    # Resolve human-readable action label for workflow hooks
    action_label = None
    for state_link in workflow.state_links:
        for t in state_link.outgoing_transitions:
            if t.action_ref.slug == action:
                action_label = t.action_ref.label
                break
        if action_label:
            break
    if not action_label:
        action_label = action  # fallback to slug

    # Run workflow hook (pass human-readable label as action)
    wf_ctx = WorkflowContext(
        db=db, user=user, entity=entity, doc=doc,
        record_id=record_id, action=action_label,
        from_state=current_state, to_state=target_state
    )
    hook_result = await hook_registry.execute_workflow(entity, wf_ctx)

    if hook_result["status"] == "error":
        # Rollback any partial writes from the hook before returning error
        await db.rollback()
        raise BadRequestError(hook_result["message"], hook_result.get("errors"))

    # Apply state transition on the parent doc
    setattr(doc, state_field, target_state)

    # Log the workflow transition to the ledger
    await log_workflow_transition(
        entity_type=entity,
        record_id=record_id,
        previous_state=current_state,
        next_state=target_state,
        action=action,
        changed_by=get_user_id(user),
        db=db,
    )

    await db.commit()
    await db.refresh(doc)

    doc_dict = record_to_dict(doc)
    if target_state:
        await notify_after_workflow_transition(db, entity, doc_dict, target_state)

    await socket_manager.emit_workflow(entity, doc_dict, action, current_state, target_state)

    # Build response — pass through redirect data if the hook created a new record
    response_data = doc_dict
    if hook_result.get("action") == "generate_id":
        response_data = {
            **doc_dict,
            "redirect_action": "generate_id",
            "redirect_path": hook_result.get("path"),
        }
    if hook_result.get("auto_closed"):
        response_data = {
            **doc_dict,
            "auto_closed": True,
            "parent_entity": hook_result.get("parent_entity"),
            "parent_id": hook_result.get("parent_id"),
        }

    # Use hook's message if it provided override_message, otherwise use generic transition message
    message = hook_result.get("message") if hook_result.get("override_message") else f"Successfully transitioned from '{format_state_label(current_state)}' to '{format_state_label(target_state)}'"

    return TransitionResult(data=response_data, message=message, from_state=current_state, to_state=target_state)
