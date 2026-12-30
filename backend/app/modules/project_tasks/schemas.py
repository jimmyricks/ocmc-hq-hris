"""Explicit request and response schemas for project_tasks.

Convention per entity: XBase (shared fields), XCreate and XUpdate (client-writable fields only),
XRead (response), and XListItem where a list row needs joined summaries.

Server-controlled fields never appear in Create or Update: ids, workspace_id (set from the
project), created_by, timestamps, and any state set by an action (assignment, submission,
approval, approved pay). Responses omit pay amounts, payroll links, approved rates, and
integration internals.

Entities whose state changes only through actions (assignment, submission, approval) have
no XUpdate: their changes go through explicit action endpoints, not generic edits.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer

Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]
TaskPriority = Literal["low", "medium", "high", "urgent"]
TaskStatus = Literal[
    "to_do", "in_progress", "for_review", "approved", "closed", "cancelled",
]
ProjectType = Literal["album_ep", "event", "general"]
ProjectStatus = Literal["active", "archived", "closed"]
ProjectMemberRole = Literal["manager", "member"]
AssignmentStatus = Literal["active", "completed", "reassigned"]
SubmissionStatus = Literal["draft", "submitted", "under_review", "needs_revision", "approved", "rejected"]
ApprovalDecision = Literal["approved", "rejected", "needs_revision"]
TaskUnit = Literal["per_task", "per_hour", "per_deliverable", "per_unit"]
SubmissionMode = Literal["link", "text", "none"]


class _Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _as_naive_utc(value: Optional[datetime]) -> Optional[datetime]:
    """The DB column is naive UTC: convert offset-aware input, keep naive input as-is."""
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


DueDate = Annotated[Optional[datetime], AfterValidator(_as_naive_utc)]


# ---- project ---------------------------------------------------------------

class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    project_type: ProjectType = "general"
    color: Optional[str] = None
    icon: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_continuous: bool = False


class ProjectCreate(ProjectBase):
    model_config = ConfigDict(extra="forbid")

    manager_id: str
    status: ProjectStatus = "active"
    # Requested workspace and team are validated against the caller's access on create.
    workspace_id: Optional[str] = None
    team_id: Optional[str] = None


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    project_type: Optional[ProjectType] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_continuous: Optional[bool] = None
    manager_id: Optional[str] = None
    status: Optional[ProjectStatus] = None
    workspace_id: Optional[str] = None
    team_id: Optional[str] = None


class ProjectRead(_Orm):
    id: str
    name: Optional[str] = None
    description: Optional[str] = None
    project_type: Optional[str] = None
    workspace_id: Optional[str] = None
    team_id: Optional[str] = None
    manager_id: Optional[str] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_continuous: Optional[bool] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class ProjectMemberAvatar(BaseModel):
    """Compact member identity shown on project cards."""

    user_id: str
    name: str
    avatar_url: Optional[str] = None


class ProjectTaskCounts(BaseModel):
    """Task state buckets for one project, aggregated in SQL."""

    to_do: int = 0
    in_progress: int = 0
    for_review: int = 0
    completed: int = 0
    total: int = 0


class ProjectListItem(ProjectRead):
    """Row shape for project lists, including compact member identities."""

    members: list[ProjectMemberAvatar] = []
    task_counts: Optional[ProjectTaskCounts] = None


# ---- task ------------------------------------------------------------------

class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    priority: TaskPriority = "medium"
    due_date: DueDate = None
    category_id: Optional[str] = None


class TaskCreate(TaskBase):
    model_config = ConfigDict(extra="forbid")

    project_id: str
    task_type_id: str
    # Optional starting deliverable. When present the task starts in progress
    # instead of to do. Link-mode types take a URL, text-mode types content.
    deliverable_url: Optional[str] = Field(None, max_length=255)
    deliverable_content: Optional[str] = None


class TaskUpdate(BaseModel):
    """Editable task fields. Status changes go through the workflow endpoints."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: DueDate = None
    category_id: Optional[str] = None
    task_type_id: Optional[str] = None


class TaskLinkRead(_Orm):
    id: str
    task_id: Optional[str] = None
    url: Optional[str] = None
    label: Optional[str] = None


class TaskRead(_Orm):
    """The task as returned to clients. Derived fields are server-computed and read-only.

    Pay amounts, payslip data, and payroll fields other than the period id never appear here.
    """

    id: str
    workspace_id: Optional[str] = None
    project_id: Optional[str] = None
    parent_task_id: Optional[str] = None
    project_name: Optional[str] = None
    task_type_id: Optional[str] = None
    task_type_name: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    workflow_state: Optional[str] = None
    due_date: Optional[datetime] = None
    payroll_period_id: Optional[str] = None
    payroll_locked: bool = False
    subtask_count: int = 0
    links: list[TaskLinkRead] = []
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TaskDeliverable(BaseModel):
    submission_mode: str
    deliverable_url: Optional[str] = None
    deliverable_content: Optional[str] = None
    deliverable_version: Optional[int] = None
    has_deliverable: bool


class TaskListItem(TaskRead):
    """Row for the task table: the task plus its assignee and deliverable summary."""

    comment_count: int = 0
    assignee_user_id: Optional[str] = None
    assignee_name: Optional[str] = None
    assignee_avatar_url: Optional[str] = None
    deliverable: Optional[TaskDeliverable] = None


# Kept under its previous name for existing imports.
TaskUpdateRequest = TaskUpdate


# ---- subtasks (album_ep) ---------------------------------------------------

class SubtaskCreate(BaseModel):
    """Create a subtask under an album_ep song task.

    The project and workspace are inherited from the parent task and are never
    client-writable. ``assignee_ids`` may list two or more project members.
    """

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=255)
    task_type_id: str
    description: Optional[str] = None
    priority: TaskPriority = "medium"
    due_date: DueDate = None
    category_id: Optional[str] = None
    assignee_ids: list[str] = []


class SubtaskUpdate(BaseModel):
    """Edit a subtask. ``assignee_ids`` replaces the active assignee set."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(None, min_length=1, max_length=255)
    task_type_id: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TaskPriority] = None
    due_date: DueDate = None
    category_id: Optional[str] = None
    assignee_ids: Optional[list[str]] = None


class SubtaskAssigneeRead(BaseModel):
    """One active assignee of a subtask, with display identity."""

    user_id: str
    name: Optional[str] = None
    avatar_url: Optional[str] = None


class SubtaskRead(TaskRead):
    """A subtask row with every active assignee, not just the first."""

    assignees: list[SubtaskAssigneeRead] = []
    latest_review_decision: Optional[str] = None
    latest_review_note: Optional[str] = None


# ---- task_category -----------------------------------------------------------

class TaskCategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    color: Optional[str] = None
    icon: Optional[str] = None


class TaskCategoryCreate(TaskCategoryBase):
    model_config = ConfigDict(extra="forbid")


class TaskCategoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    color: Optional[str] = None
    icon: Optional[str] = None


class TaskCategoryRead(_Orm):
    id: str
    name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class TaskCategoryListItem(TaskCategoryRead):
    """Row shape for category lists. Same fields as TaskCategoryRead."""


# ---- task_type ---------------------------------------------------------------

class TaskTypeBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    unit: TaskUnit
    requires_approval: bool = True
    submission_mode: SubmissionMode = "link"
    project_type: Optional[ProjectType] = None
    default_rate: Optional[Money] = Field(None, ge=0)


class TaskTypeCreate(TaskTypeBase):
    model_config = ConfigDict(extra="forbid")


class TaskTypeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    unit: Optional[TaskUnit] = None
    requires_approval: Optional[bool] = None
    submission_mode: Optional[SubmissionMode] = None
    project_type: Optional[ProjectType] = None
    default_rate: Optional[Money] = Field(None, ge=0)


class TaskTypeRead(_Orm):
    id: str
    name: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    requires_approval: Optional[bool] = None
    submission_mode: Optional[str] = None
    project_type: Optional[str] = None
    default_rate: Optional[Money] = None


class TaskTypeListItem(TaskTypeRead):
    """Row shape for task type lists. Same fields as TaskTypeRead."""


# ---- task_assignment (action-driven: no Update) ------------------------------

class TaskAssignmentBase(BaseModel):
    user_id: str


class TaskAssignmentCreate(TaskAssignmentBase):
    model_config = ConfigDict(extra="forbid")


class TaskAssignmentRead(_Orm):
    id: str
    task_id: Optional[str] = None
    idx: Optional[int] = None
    user_id: Optional[str] = None
    assigned_by: Optional[str] = None
    assigned_at: Optional[datetime] = None
    unassigned_at: Optional[datetime] = None
    is_active: Optional[bool] = None
    status: Optional[str] = None


class TaskAssignmentListItem(TaskAssignmentRead):
    """Row shape for assignment lists. Same fields as TaskAssignmentRead."""


# ---- task_submission (action-driven: no Update) ------------------------------

class TaskSubmissionBase(BaseModel):
    notes: Optional[str] = None
    external_link: Optional[str] = Field(None, max_length=255)
    content: Optional[str] = None


class TaskSubmissionCreate(TaskSubmissionBase):
    model_config = ConfigDict(extra="forbid")

    task_assignment_id: str
    # previous_submission_id is derived on the server; clients do not send it.


class TaskSubmissionRead(_Orm):
    id: str
    task_assignment_id: Optional[str] = None
    version: Optional[int] = None
    previous_submission_id: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    submitted_by: Optional[str] = None
    submitted_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    external_link: Optional[str] = None
    content: Optional[str] = None


class TaskSubmissionListItem(TaskSubmissionRead):
    """Row shape for submission lists. Same fields as TaskSubmissionRead."""


# ---- task_approval (action-driven: no Update) --------------------------------

class TaskApprovalBase(BaseModel):
    decision: ApprovalDecision
    remarks: Optional[str] = None


class TaskApprovalCreate(TaskApprovalBase):
    model_config = ConfigDict(extra="forbid")


class TaskApprovalRead(_Orm):
    id: str
    task_submission_id: Optional[str] = None
    idx: Optional[int] = None
    approver_id: Optional[str] = None
    decision: Optional[str] = None
    remarks: Optional[str] = None
    decided_at: Optional[datetime] = None


class TaskApprovalListItem(TaskApprovalRead):
    """Row shape for approval lists. Same fields as TaskApprovalRead."""


# ---- task_link ---------------------------------------------------------------

class TaskLinkBase(BaseModel):
    url: str = Field(..., min_length=1, max_length=255)
    label: Optional[str] = Field(None, max_length=255)


class TaskLinkCreate(TaskLinkBase):
    model_config = ConfigDict(extra="forbid")


class TaskLinkUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: Optional[str] = Field(None, min_length=1, max_length=255)
    label: Optional[str] = Field(None, max_length=255)


class TaskLinkListItem(TaskLinkRead):
    """Row shape for link lists. Same fields as TaskLinkRead."""


# ---- project_member ----------------------------------------------------------

class ProjectMemberBase(BaseModel):
    user_id: str
    role: ProjectMemberRole = "member"


class ProjectMemberCreate(ProjectMemberBase):
    model_config = ConfigDict(extra="forbid")


class ProjectMemberUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Optional[ProjectMemberRole] = None
    is_active: Optional[bool] = None


class ProjectMemberRead(_Orm):
    id: str
    project_id: Optional[str] = None
    user_id: Optional[str] = None
    role: Optional[str] = None
    joined_at: Optional[datetime] = None
    is_active: Optional[bool] = None


class ProjectMemberListItem(ProjectMemberRead):
    """Row shape for member lists. Same fields as ProjectMemberRead."""


# ---- existing request models kept for current routes -------------------------

class ProjectCreateRequest(ProjectCreate):
    """Alias kept for the current project create route."""


class TaskSummaryRead(BaseModel):
    task_id: str
    assignee_user_id: Optional[str] = None
    assignee_name: Optional[str] = None
    submission_mode: str
    deliverable_url: Optional[str] = None
    deliverable_content: Optional[str] = None
    deliverable_version: Optional[int] = None
    has_deliverable: bool


class TaskListPage(BaseModel):
    """Response of the task list endpoints: one TaskListItem row per task."""

    status: str
    data: list[TaskListItem]
    total: int
    page: int
    page_size: int
