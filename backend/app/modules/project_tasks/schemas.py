"""Explicit request and response schemas for project_tasks (Phase 1).

Responses expose only the fields the UI needs. Pay amounts, payroll links,
approved rates, and integration internals are deliberately absent.
"""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TaskPriority = Literal["low", "medium", "high", "urgent"]


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: Optional[str] = None
    description: Optional[str] = None
    project_type: Optional[str] = None
    workspace_id: Optional[str] = None
    manager_id: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_continuous: Optional[bool] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: Optional[str] = None
    project_id: Optional[str] = None
    task_type_id: Optional[str] = None
    category_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TaskUpdateRequest(BaseModel):
    """Editable task fields. Status changes go through the workflow route."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    category_id: Optional[str] = None


class TaskCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class TaskAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: Optional[str] = None
    idx: Optional[int] = None
    user_id: Optional[str] = None
    assigned_by: Optional[str] = None
    assigned_at: Optional[datetime] = None
    unassigned_at: Optional[datetime] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None


class TaskSubmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_assignment_id: Optional[str] = None
    version: Optional[int] = None
    previous_submission_id: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    submitted_by: Optional[str] = None
    submitted_at: Optional[datetime] = None
    external_link: Optional[str] = None
    content: Optional[str] = None


class TaskApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_submission_id: Optional[str] = None
    idx: Optional[int] = None
    approver_id: Optional[str] = None
    decision: Optional[str] = None
    remarks: Optional[str] = None
    decided_at: Optional[datetime] = None


class TaskLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: Optional[str] = None
    url: Optional[str] = None
    label: Optional[str] = None


class ProjectMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    role: Optional[str] = None
    joined_at: Optional[datetime] = None
    is_active: Optional[bool] = None


class TaskSummaryRead(BaseModel):
    task_id: str
    assignee_user_id: Optional[str] = None
    assignee_name: Optional[str] = None
    submission_mode: str
    deliverable_url: Optional[str] = None
    deliverable_content: Optional[str] = None
    deliverable_version: Optional[int] = None
    has_deliverable: bool


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=255)
    manager_id: str
    project_type: Literal["album_ep", "event", "general"] = "general"
    status: Literal["active", "archived", "closed"] = "active"
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_continuous: bool = False
