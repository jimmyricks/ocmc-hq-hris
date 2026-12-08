"""
Roles Router
============
Role management endpoints.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import (
    get_current_user_from_token,
    CurrentUser,
    is_system_admin_user,
)
from app.core.framework.models.auth import User, Role
from app.api.schemas.envelope import ApiEnvelope
from app.api.schemas.role import RoleCreate, RoleListItem, RoleRead, RoleUpdate
from app.core.permissions import BUILTIN_ROLE_MESSAGE, is_builtin_role
from app.core.roles import RoleCode, role_code_from_name
from app.schemas.base import ActionResponse
from .common import api_response

router = APIRouter(tags=["admin-roles"])


@router.get("/meta/role")
async def get_role_metadata(current_user: CurrentUser = Depends(get_current_user_from_token)):
    """Get metadata for Role entity."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Superuser access required")
    
    return api_response(
        status="success",
        message="Role metadata retrieved",
        data={
            "entity": "role",
            "label": "Role",
            "title_field": "name",
            "fields": [
                {
                    "name": "name",
                    "label": "Name",
                    "field_type": "string",
                    "required": True,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "description",
                    "label": "Description",
                    "field_type": "text",
                    "required": False,
                    "readonly": False,
                    "max_length": 500,
                },
                {
                    "name": "is_active",
                    "label": "Active",
                    "field_type": "boolean",
                    "required": False,
                    "readonly": False,
                    "default": True,
                },
            ],
        },
    )


@router.get("/roles", response_model=ApiEnvelope[List[RoleListItem]])
async def list_roles(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """List all roles with their permissions."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(
        select(Role).options(selectinload(Role.permissions))
    )
    roles = result.scalars().all()
    
    return api_response(
        status="success",
        message="Roles retrieved successfully",
        data=[
            {
                "id": r.id,
                "code": r.code,
                "is_builtin": is_builtin_role(r.code),
                "name": r.name,
                "description": r.description,
                "is_active": r.is_active,
                "permissions": [
                    {
                        "id": p.id,
                        "entity_name": p.entity_name,
                        "can_read": p.can_read,
                        "can_create": p.can_create,
                        "can_update": p.can_update,
                        "can_delete": p.can_delete,
                        "in_sidebar": p.in_sidebar,
                    }
                    for p in r.permissions
                ],
            }
            for r in roles
        ]
    )


@router.post("/roles", response_model=ApiEnvelope[RoleRead])
async def create_role(
    validated_data: RoleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Create a new role."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    code = role_code_from_name(validated_data.name)
    existing = await db.execute(
        select(Role).where(or_(Role.name == validated_data.name, Role.code == code))
    )
    if existing.scalars().first():
        return api_response(
            status="error",
            message="Role name already exists",
            data={"errors": {"name": "Role name already exists"}}
        )
    
    role = Role(
        code=code,
        name=validated_data.name,
        description=validated_data.description or "",
        is_active=validated_data.is_active,
    )
    
    db.add(role)
    await db.commit()
    await db.refresh(role)
    
    return api_response(
        status="success",
        message="Role created successfully",
        data={
            "id": role.id,
            "code": role.code,
            "is_builtin": is_builtin_role(role.code),
            "name": role.name,
            "description": role.description,
            "is_active": role.is_active,
        }
    )


@router.put("/roles/{role_id}", response_model=ApiEnvelope[RoleRead])
async def update_role(
    role_id: str,
    validated_data: RoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Update a role."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    
    if not role:
        return api_response(status="error", message="Role not found")
    
    if role.code == RoleCode.ADMINISTRATOR:
        return api_response(
            status="error",
            message="The Administrator role is protected"
        )
    if is_builtin_role(role.code):
        raise HTTPException(status_code=403, detail=BUILTIN_ROLE_MESSAGE.format(name=role.name))
    
    if validated_data.name is not None:
        existing = await db.execute(
            select(Role).where(Role.name == validated_data.name).where(Role.id != role_id)
        )
        if existing.scalar_one_or_none():
            return api_response(
                status="error",
                message="Role name already exists",
                data={"errors": {"name": "Role name already exists"}}
            )
        role.name = validated_data.name
    if validated_data.description is not None:
        role.description = validated_data.description
    if validated_data.is_active is not None:
        role.is_active = validated_data.is_active
    
    await db.commit()
    
    return api_response(
        status="success",
        message="Role updated successfully",
        data={
            "id": role.id,
            "code": role.code,
            "is_builtin": is_builtin_role(role.code),
            "name": role.name,
            "description": role.description,
            "is_active": role.is_active,
        }
    )


@router.delete("/roles/{role_id}")
async def delete_role(
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Delete a role."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    
    if not role:
        return api_response(status="error", message="Role not found")
    
    if role.code == RoleCode.ADMINISTRATOR:
        return api_response(
            status="error",
            message="The Administrator role is protected"
        )
    if is_builtin_role(role.code):
        raise HTTPException(status_code=403, detail=BUILTIN_ROLE_MESSAGE.format(name=role.name))
    
    users_with_role = await db.execute(
        select(User).options(selectinload(User.roles)).where(User.roles.any(Role.id == role_id))
    )
    if users_with_role.scalars().first():
        return api_response(
            status="error",
            message="Cannot delete role that is assigned to users"
        )
    
    await db.delete(role)
    await db.commit()
    
    return api_response(
        status="success",
        message="Role deleted successfully"
    )
