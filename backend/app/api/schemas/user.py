"""User schemas: Base, Create, Update, Read, and ListItem.

Server-controlled fields (id, sessions, password hash, timestamps) never appear in
Create or Update. The password is accepted on Create and Update only, and no Read
schema has a password or hash field.
"""

import re
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.config import settings


class UserBase(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    full_name: str = Field(..., min_length=1, max_length=255)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    contact_number: Optional[str] = Field(None, max_length=50)
    department: Optional[str] = Field(None, max_length=100)
    site: Optional[str] = Field(None, max_length=100)
    employee_id: Optional[str] = Field(None, max_length=36)

    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Username is required")
        trimmed_value = v.strip()
        if not re.match(r'^[a-zA-Z0-9_.-]+$', trimmed_value):
            raise ValueError("Username can only contain letters, numbers, dots, underscores, and hyphens")
        return trimmed_value

    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        if not v or v.strip() == "":
            raise ValueError("Full name is required")
        return v.strip()


class UserCreate(UserBase):
    email: EmailStr
    password: str = Field(..., min_length=settings.PASSWORD_MIN_LENGTH, max_length=settings.PASSWORD_MAX_LENGTH, description="Password policy: minimum and maximum length")
    is_active: Optional[bool] = True
    is_superuser: Optional[bool] = False
    role_ids: Optional[List[str]] = []

    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not v or len(v) < settings.PASSWORD_MIN_LENGTH:
            raise ValueError(f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long")
        if len(v) > settings.PASSWORD_MAX_LENGTH:
            raise ValueError(f"Password must be at most {settings.PASSWORD_MAX_LENGTH} characters long")
        return v


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    password: Optional[str] = Field(None, min_length=settings.PASSWORD_MIN_LENGTH, max_length=settings.PASSWORD_MAX_LENGTH)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    contact_number: Optional[str] = Field(None, max_length=50)
    department: Optional[str] = Field(None, max_length=100)
    site: Optional[str] = Field(None, max_length=100)
    employee_id: Optional[str] = Field(None, max_length=36)
    is_active: Optional[bool] = None
    is_superuser: Optional[bool] = None
    role_ids: Optional[List[str]] = None

    @field_validator('username')
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            trimmed_value = v.strip()
            if trimmed_value == "":
                raise ValueError("Username cannot be empty")
            if not re.match(r'^[a-zA-Z0-9_.-]+$', trimmed_value):
                raise ValueError("Username can only contain letters, numbers, dots, underscores, and hyphens")
            return trimmed_value
        return v

    @field_validator('full_name')
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if v.strip() == "":
                raise ValueError("Full name cannot be empty")
            return v.strip()
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v != "":
            if len(v) < settings.PASSWORD_MIN_LENGTH:
                raise ValueError(f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long")
            if len(v) > settings.PASSWORD_MAX_LENGTH:
                raise ValueError(f"Password must be at most {settings.PASSWORD_MAX_LENGTH} characters long")
        return v


class UserRoleRead(BaseModel):
    id: str
    code: str
    name: str


class UserRead(UserBase):
    id: str
    email: str
    is_active: bool
    is_superuser: bool
    roles: List[UserRoleRead] = []


class UserListItem(UserRead):
    """Row shape for the admin user list. Same fields as UserRead; no password or hash."""


class UserRoleAssign(BaseModel):
    role_id: str


class UserListPage(BaseModel):
    users: List[UserListItem]
    total: int
    page: int
    page_size: int
    skip: int
    limit: int
