"""Workflow schemas for the task-scoped progress and transition routes."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class WorkflowStepRead(BaseModel):
    slug: str
    label: str
    is_initial: bool
    is_current: bool
    color: Optional[str] = None


class WorkflowNextActionRead(BaseModel):
    action_slug: str
    action_label: str
    from_state: Optional[str] = None
    to_state: str
    to_state_label: str
    allowed_roles: list[str] = []
    description: str
    action: str
    label: str
    target_state: str
    target_label: str


class WorkflowNodeRead(BaseModel):
    entity: str
    record_id: Optional[str] = None
    label: str
    title: Optional[str] = None
    current_state: Optional[str] = None
    current_state_label: str
    next_actions: list[WorkflowNextActionRead] = []
    steps: list[WorkflowStepRead] = []
    summary: Optional[str] = None
    children: list[dict[str, Any]] = []


class WorkflowProgressRead(BaseModel):
    entity: str
    record_id: str
    title: Optional[str] = None
    summary: Optional[str] = None
    node: WorkflowNodeRead


class WorkflowTransitionWrite(BaseModel):
    action: str = Field(..., min_length=1, max_length=100)


class WorkflowTransitionRead(BaseModel):
    record_id: str
    from_state: Optional[str] = None
    to_state: Optional[str] = None
