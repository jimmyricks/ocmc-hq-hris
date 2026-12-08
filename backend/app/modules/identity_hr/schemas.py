"""Explicit request and response schemas for identity_hr departments."""

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class DepartmentCreate(DepartmentBase):
    model_config = ConfigDict(extra="forbid")

    head_user_id: Optional[str] = None


class DepartmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    head_user_id: Optional[str] = None


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: Optional[str] = None
    head_user_id: Optional[str] = None


class DepartmentListItem(DepartmentRead):
    """Row shape for department lists. Same fields as DepartmentRead."""
