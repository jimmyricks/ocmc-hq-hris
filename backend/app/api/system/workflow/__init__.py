"""
Global Workflow Management API.

Design:
1. WorkflowState - Global entity representing a status (e.g., "Open", "Closed")
2. WorkflowAction - Global entity representing a trigger/verb (e.g., "Approve", "Submit")
3. Workflow - Per-entity workflow configuration
4. WorkflowStateLink - Junction: which global states belong to which workflow
5. WorkflowTransition - Flow: from_state -> action -> to_state within a workflow

Modules:
definitions (states, actions, workflows), instances (states in a workflow),
transitions (transition lookup and CRUD), and tasks (task-scoped routes).
"""
from fastapi import APIRouter

from app.api.system.workflow import definitions, instances, tasks, transitions

router = APIRouter()
router.include_router(transitions.router)
router.include_router(definitions.router)
router.include_router(instances.router)
router.include_router(tasks.router)

__all__ = ["router"]
