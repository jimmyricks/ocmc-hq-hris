"""Department writes: head-of-department check, audit entry."""

from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, NotFoundError
from app.core.framework.models.auth import User
from app.core.serialization import record_to_dict
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.identity_hr.models.department import Department


class DepartmentService:
    @staticmethod
    async def _require_head(db: AsyncSession, head_user_id: str | None) -> None:
        if head_user_id and not await db.get(User, head_user_id):
            raise BadRequestError("Head of department must be an existing user")

    @staticmethod
    async def create(db: AsyncSession, user: Any, data: dict[str, Any]) -> Department:
        await DepartmentService._require_head(db, data.get("head_user_id"))
        record = Department(id=str(uuid4()), created_by=user.id, last_modified_by=user.id, **data)
        db.add(record)
        await db.flush()
        await AuditLogService.log_event(
            db,
            entity="department",
            record_id=record.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def update(db: AsyncSession, user: Any, department_id: str, changes: dict[str, Any]) -> Department:
        record = await db.get(Department, department_id)
        if not record:
            raise NotFoundError("Department", department_id)
        await DepartmentService._require_head(db, changes.get("head_user_id"))
        old_values = record_to_dict(record)
        for field, value in changes.items():
            setattr(record, field, value)
        record.last_modified_by = user.id
        await AuditLogService.log_event(
            db,
            entity="department",
            record_id=record.id,
            action="update",
            actor_id=user.id,
            old_values=old_values,
            new_values=changes,
        )
        await db.commit()
        await db.refresh(record)
        return record
