"""
Seed: Roles
===========
Creates the default system roles.
Idempotent — skips existing roles by code.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.seeds import SeedResult
from app.core.framework.models.auth import Role
from app.core.roles import RoleCode

ROLES = [
    {
        "code": RoleCode.ADMINISTRATOR,
        "name": "Administrator",
        "description": "System administrator with full platform access. Administrators are superusers.",
        "is_active": True,
    },
    {
        "code": RoleCode.PROJECT_MANAGER,
        "name": "Project Manager",
        "description": "Workspace supervisor responsible for projects and task coordination.",
        "is_active": True,
    },
    {
        "code": RoleCode.EMPLOYEE,
        "name": "Employee",
        "description": "Workspace member who can view relevant work and submit assigned tasks.",
        "is_active": True,
    },
    {
        "code": RoleCode.HR,
        "name": "HR",
        "description": "Global read-only directory and controlled payroll operations.",
        "is_active": True,
    },
    {
        "code": RoleCode.TECHNICIAN,
        "name": "Technician",
        "description": "CRUD access to operational modules. No administrative access.",
        "is_active": True,
    },
    {
        "code": RoleCode.VIEWER,
        "name": "Viewer",
        "description": "Read-only access across all modules. Cannot create, update, or delete records.",
        "is_active": True,
    },
]


async def seed_roles(db: AsyncSession) -> SeedResult:
    """Create default roles. Skips roles that already exist by code."""
    result = SeedResult(entity="Role")

    for role_def in ROLES:
        existing = await db.execute(select(Role).where(Role.code == role_def["code"]))
        if existing.scalar_one_or_none():
            result.skipped += 1
            continue

        db.add(Role(**role_def))
        result.created += 1

    await db.commit()
    return result
