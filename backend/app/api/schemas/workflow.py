"""Workflow schemas for the task-scoped progress and transition routes."""

from typing import Any, List, Optional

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



class StateCreate(BaseModel):
    label: str
    color: Optional[str] = "neutral"

class StateUpdate(BaseModel):
    label: Optional[str] = None
    color: Optional[str] = None

class ActionCreate(BaseModel):
    label: str

class ActionUpdate(BaseModel):
    label: Optional[str] = None

class StateLinkInput(BaseModel):
    state_id: str
    is_initial: bool = False
    sort_order: Optional[int] = None
    visual_config: Optional[dict] = None

class VisualConfigUpdate(BaseModel):
    visual_config: Optional[dict] = None

class WorkflowLayoutUpdate(BaseModel):
    layout: List[dict]

class TransitionInput(BaseModel):
    from_state_link_id: str
    action_id: str
    to_state_link_id: str
    allowed_roles: Optional[List[str]] = None
    source_handle: Optional[str] = None
    target_handle: Optional[str] = None

class TransitionCreateInput(BaseModel):
    from_state_id: str  # Uses state ID for workflow creation/update where links don't exist yet
    action_id: str
    to_state_id: str    # Uses state ID for workflow creation/update where links don't exist yet
    allowed_roles: Optional[List[str]] = None
    source_handle: Optional[str] = None
    target_handle: Optional[str] = None
    visual_config: Optional[dict] = None

class WorkflowCreate(BaseModel):
    name: str
    target_entity: str = "task"
    workspace_id: Optional[str] = None
    is_active: bool = True
    is_default: bool = False
    state_links: List[StateLinkInput] = []
    transitions: List[TransitionCreateInput] = []

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None
    state_links: Optional[List[StateLinkInput]] = None
    transitions: Optional[List[TransitionCreateInput]] = None
