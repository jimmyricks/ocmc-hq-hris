"""
Users Router
============
User management endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime

from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import (
    get_current_user_from_token,
    CurrentUser,
    hash_password,
    is_system_admin_user,
    revoke_user_sessions,
)
from app.core.framework.models.auth import User, Role
from app.api.schemas.envelope import ApiEnvelope
from app.api.schemas.user import UserCreate, UserListPage, UserRead, UserRoleAssign, UserUpdate
from .common import api_response

router = APIRouter(tags=["admin-users"])


@router.get("/meta/user")
async def get_user_metadata(current_user: CurrentUser = Depends(get_current_user_from_token)):
    """Get metadata for User entity."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Superuser access required")
    
    return api_response(
        status="success",
        message="User metadata retrieved",
        data={
            "entity": "user",
            "label": "User",
            "title_field": "full_name",
            "fields": [
                {
                    "name": "username",
                    "label": "Username",
                    "field_type": "string",
                    "required": True,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "email",
                    "label": "Email",
                    "field_type": "email",
                    "required": True,
                    "readonly": False,
                    "max_length": 255,
                },
                {
                    "name": "full_name",
                    "label": "Full Name",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 255,
                },
                {
                    "name": "first_name",
                    "label": "First Name",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "last_name",
                    "label": "Last Name",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "contact_number",
                    "label": "Contact Number",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 50,
                },
                {
                    "name": "department",
                    "label": "Department",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "site",
                    "label": "Site",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 100,
                },
                {
                    "name": "employee_id",
                    "label": "Personnel ID",
                    "field_type": "string",
                    "required": False,
                    "readonly": False,
                    "max_length": 36,
                },
                {
                    "name": "password",
                    "label": "Password",
                    "field_type": "password",
                    "required": True,
                    "readonly": False,
                },
                {
                    "name": "is_active",
                    "label": "Active",
                    "field_type": "boolean",
                    "required": False,
                    "readonly": False,
                    "default": True,
                },
                {
                    "name": "is_superuser",
                    "label": "Superuser",
                    "field_type": "boolean",
                    "required": False,
                    "readonly": False,
                    "default": False,
                },
                {
                    "name": "role_ids",
                    "label": "Roles",
                    "field_type": "multi_select",
                    "required": False,
                    "readonly": False,
                    "link_entity": "role",
                },
            ],
        },
    )


@router.get("/users", response_model=ApiEnvelope[UserListPage])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int | None = Query(None, ge=1, le=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    search: str = None,
    role: list[str] | None = Query(None),
    is_active: list[bool] | None = Query(None),
    sort: str | None = Query(None),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """List users with their roles and pagination."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")

    effective_limit = limit or page_size
    effective_skip = skip if limit is not None else (page - 1) * page_size

    sortable_columns = {
        "full_name": User.full_name,
        "username": User.username,
        "email": User.email,
        "is_active": User.is_active,
        "created_at": User.created_at,
    }
    sort_column = sortable_columns.get(sort or "")
    if sort_column is None:
        query = select(User).options(selectinload(User.roles)).order_by(User.full_name, User.username)
    else:
        direction = sort_column.desc() if order == "desc" else sort_column.asc()
        query = (
            select(User)
            .options(selectinload(User.roles))
            .order_by(direction.nulls_last(), User.id)
        )

    if search:
        query = query.where(
            User.username.ilike(f"%{search}%") |
            User.email.ilike(f"%{search}%") |
            User.full_name.ilike(f"%{search}%")
        )
    if role:
        query = query.where(User.roles.any(Role.id.in_(role)))
    if is_active and len(set(is_active)) == 1:
        query = query.where(User.is_active == is_active[0])

    count_query = select(func.count()).select_from(query.order_by(None).subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = query.offset(effective_skip).limit(effective_limit)
    result = await db.execute(query)
    users = result.scalars().all()

    return api_response(
        status="success",
        message="Users retrieved successfully",
        data={
            "users": [
                {
                    "id": u.id,
                    "username": u.username,
                    "email": u.email,
                    "full_name": u.full_name,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                    "contact_number": u.contact_number,
                    "department": u.department,
                    "site": u.site,
                    "employee_id": u.employee_id,
                    "is_active": u.is_active,
                    "is_superuser": u.is_superuser,
                    "roles": [{"id": r.id, "code": r.code, "name": r.name} for r in u.roles],
                }
                for u in users
            ],
            "total": total,
            "page": page,
            "page_size": effective_limit,
            "skip": effective_skip,
            "limit": effective_limit
        }
    )


@router.post("/users", response_model=ApiEnvelope[UserRead])
async def create_user(
    validated_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Create a new user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    existing = await db.execute(
        select(User).where(
            (User.username == validated_data.username) |
            (User.email == validated_data.email)
        )
    )
    if existing.scalar_one_or_none():
        return api_response(
            status="error",
            message="Username or email already exists",
            data={"errors": {"_form": "Username or email already exists"}}
        )
    
    hashed_password = hash_password(validated_data.password)
    
    user = User(
        username=validated_data.username,
        email=validated_data.email,
        full_name=validated_data.full_name,
        first_name=validated_data.first_name,
        last_name=validated_data.last_name,
        contact_number=validated_data.contact_number,
        department=validated_data.department,
        site=validated_data.site,
        employee_id=validated_data.employee_id,
        hashed_password=hashed_password,
        is_active=validated_data.is_active,
        is_superuser=validated_data.is_superuser,
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    if validated_data.role_ids:
        roles_result = await db.execute(select(Role).where(Role.id.in_(validated_data.role_ids)))
        user.roles = list(roles_result.scalars().all())
        await db.commit()
    
    return api_response(
        status="success",
        message="User created successfully",
        data={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "contact_number": user.contact_number,
            "department": user.department,
            "site": user.site,
            "employee_id": user.employee_id,
            "is_active": user.is_active,
            "is_superuser": user.is_superuser,
        }
    )


@router.put("/users/{user_id}", response_model=ApiEnvelope[UserRead])
async def update_user(
    user_id: str,
    validated_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Update a user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        return api_response(status="error", message="User not found")
    
    if validated_data.email and validated_data.email != user.email:
        existing = await db.execute(
            select(User).where(
                (User.email == validated_data.email) &
                (User.id != user_id)
            )
        )
        if existing.scalar_one_or_none():
            return api_response(
                status="error",
                message="Email already exists",
                data={"errors": {"email": "Email already exists"}}
            )
    
    if validated_data.username is not None:
        user.username = validated_data.username
    if validated_data.email is not None:
        user.email = validated_data.email
    if validated_data.full_name is not None:
        user.full_name = validated_data.full_name
    if validated_data.first_name is not None:
        user.first_name = validated_data.first_name
    if validated_data.last_name is not None:
        user.last_name = validated_data.last_name
    if validated_data.contact_number is not None:
        user.contact_number = validated_data.contact_number
    if validated_data.department is not None:
        user.department = validated_data.department
    if validated_data.site is not None:
        user.site = validated_data.site
    if validated_data.employee_id is not None:
        user.employee_id = validated_data.employee_id
    if validated_data.is_active is not None:
        user.is_active = validated_data.is_active
    if validated_data.is_superuser is not None:
        user.is_superuser = validated_data.is_superuser
    
    if validated_data.password:
        user.hashed_password = hash_password(validated_data.password)
        user.password_changed_at = datetime.utcnow()
        await revoke_user_sessions(db, user.id)
    
    if validated_data.role_ids is not None:
        roles_result = await db.execute(select(Role).where(Role.id.in_(validated_data.role_ids)))
        user.roles = list(roles_result.scalars().all())
    
    await db.commit()
    
    return api_response(
        status="success",
        message="User updated successfully",
        data={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "is_active": user.is_active,
            "is_superuser": user.is_superuser,
        }
    )


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Delete a user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        return api_response(status="error", message="User not found")
    
    if user.id == current_user.id:
        return api_response(
            status="error",
            message="Cannot delete your own account"
        )
    
    await db.delete(user)
    await db.commit()
    
    return api_response(
        status="success",
        message="User deleted successfully"
    )


@router.post("/users/{user_id}/roles", response_model=ApiEnvelope[None])
async def assign_role_to_user(
    user_id: str,
    role_data: UserRoleAssign,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Assign a role to a user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(
        select(User).where(User.id == user_id).options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()
    
    if not user:
        return {"status": "error", "message": "User not found"}
    
    result = await db.execute(
        select(Role).where(Role.id == role_data.role_id)
    )
    role = result.scalar_one_or_none()
    
    if not role:
        return {"status": "error", "message": "Role not found"}
    
    if role not in user.roles:
        user.roles.append(role)
        await db.commit()
    
    return {"status": "success", "message": "Role assigned successfully"}


@router.delete("/users/{user_id}/roles/{role_id}")
async def remove_role_from_user(
    user_id: str,
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Remove a role from a user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(User).where(User.id == user_id).options(selectinload(User.roles)))
    user = result.scalar_one_or_none()
    if not user:
        return api_response(status="error", message="User not found")
    
    role_result = await db.execute(select(Role).where(Role.id == role_id))
    role = role_result.scalar_one_or_none()
    if not role:
        return api_response(status="error", message="Role not found")
    
    if role not in user.roles:
        return api_response(status="error", message="User does not have this role")
    
    user.roles.remove(role)
    await db.commit()
    
    return api_response(status="success", message="Role removed successfully")


@router.post("/users/{user_id}/roles/{role_id}")
async def add_role_to_user(
    user_id: str,
    role_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user_from_token)
):
    """Assign a role to a user."""
    if not is_system_admin_user(current_user):
        raise HTTPException(status_code=403, detail="Access denied: Superuser required")
    
    result = await db.execute(select(User).where(User.id == user_id).options(selectinload(User.roles)))
    user = result.scalar_one_or_none()
    if not user:
        return api_response(status="error", message="User not found")
    
    role_result = await db.execute(select(Role).where(Role.id == role_id))
    role = role_result.scalar_one_or_none()
    if not role:
        return api_response(status="error", message="Role not found")
    
    if role in user.roles:
        return api_response(status="error", message="User already has this role")
    
    user.roles.append(role)
    await db.commit()
    
    return api_response(status="success", message="Role assigned successfully")
