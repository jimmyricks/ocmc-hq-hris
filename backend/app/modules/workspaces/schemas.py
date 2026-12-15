"""Workspace schemas: Base, Update, Read, and ListItem, plus request bodies for workspace actions.

Workspaces are created by seed data and migrations; the API has no create route, so there is no
WorkspaceCreate. `id` and audit fields are server-controlled and never accepted on Update.
"""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceBase(BaseModel):
    name: str
    slug: str
    color: str
    timezone: str
    is_active: bool


class WorkspaceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    timezone: str | None = None
    is_active: bool | None = None


class WorkspaceRead(WorkspaceBase):
    id: str


class WorkspaceListItem(WorkspaceRead):
    """Row shape for the workspace list. Same fields as WorkspaceRead."""


class WorkspaceContextRequest(BaseModel):
    workspace_id: str | None = None


class MembershipRequest(BaseModel):
    user_id: str
    membership_role: str = "supervisor"
    is_home: bool = False


class WorkspaceTeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    slug: str = Field(min_length=1, max_length=100)


class LegacyMappingRequest(BaseModel):
    entity: str
    record_id: str
    workspace_id: str
    task_type_id: str | None = None


class WorkspaceTeamRead(BaseModel):
    id: str
    workspace_id: str
    name: str
    slug: str


class WorkspaceMembershipRead(BaseModel):
    id: str
    workspace_id: str
    user_id: str
    membership_role: str
    is_home: bool
    is_active: bool | None = None


class WorkspaceSummary(WorkspaceRead):
    membership_role: str | None = None
    is_home: bool = False
    can_manage: bool = False


class WorkspaceCapabilities(BaseModel):
    can_view_all_workspaces: bool
    can_manage_active_workspace: bool
    can_manage_payroll: bool
    can_access_payroll: bool
    can_manage_pay_profiles: bool
    can_review_payroll_tasks: bool
    can_view_global_schedule: bool
    can_view_hr_directory: bool
    is_system_admin: bool


class WorkspaceContextRead(BaseModel):
    active_workspace_id: str | None = None
    home_workspace_id: str | None = None
    is_global: bool
    can_manage: bool
    capabilities: WorkspaceCapabilities
    manageable_workspaces: list[WorkspaceSummary] = []
    workspaces: list[WorkspaceSummary] = []


class DirectoryUserRead(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
