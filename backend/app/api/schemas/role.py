"""Role schemas: Base, Create, Update, Read, and ListItem.

`code` and `is_builtin` are derived server-side from the code map and never accepted
on Create or Update.
"""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class RoleBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Role name is required")
    description: Optional[str] = Field(None, max_length=500, description="Role description")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Role name is required")
        return v.strip()

    @field_validator('description')
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip()
        return v


class RoleCreate(RoleBase):
    is_active: Optional[bool] = True


class RoleUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if v.strip() == "":
                raise ValueError("Role name cannot be empty")
            return v.strip()
        return v

    @field_validator('description')
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            return v.strip()
        return v


class RolePermissionRead(BaseModel):
    id: str
    entity_name: str
    can_read: bool
    can_create: bool
    can_update: bool
    can_delete: bool
    in_sidebar: bool


class RoleRead(RoleBase):
    id: str
    code: str
    is_active: bool
    is_builtin: bool = False
    permissions: List[RolePermissionRead] = []


class RoleListItem(RoleRead):
    """Row shape for the admin role list. Same fields as RoleRead."""
