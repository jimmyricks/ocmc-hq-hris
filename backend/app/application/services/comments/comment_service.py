"""
Comment Service
===============
Threaded comments on a task. Every call first checks that the task is visible
to the user under row scope; edits are limited to the author, and deletes to
the author or a system administrator.
"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.access_control.row_scope_service import RowScopeService
from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.framework.models.infrastructure import Comment
from app.core.security import CurrentUser, is_system_admin_user
from app.modules.project_tasks.models import Task


class CommentService:
    def __init__(self, db: AsyncSession, row_scope_service: RowScopeService):
        self.db = db
        self.row_scope_service = row_scope_service

    async def _ensure_task_access(self, user: CurrentUser, task_id: str) -> None:
        task = await self.db.get(Task, task_id)
        if not task or not await self.row_scope_service.can_access_record(
            task, "task", user.id, user.role_ids, user.roles, user.is_superuser
        ):
            raise ForbiddenError("Permission denied")

    async def _get_comment(self, task_id: str, comment_id: str) -> Comment:
        result = await self.db.execute(
            select(Comment).where(
                Comment.id == comment_id,
                Comment.entity_name == "task",
                Comment.record_id == task_id,
            )
        )
        comment = result.scalar_one_or_none()
        if not comment:
            raise NotFoundError("Comment", comment_id)
        return comment

    async def list(self, user: CurrentUser, task_id: str) -> list[Comment]:
        await self._ensure_task_access(user, task_id)
        result = await self.db.execute(
            select(Comment)
            .where(Comment.entity_name == "task", Comment.record_id == task_id)
            .order_by(Comment.created_at.asc())
        )
        return list(result.scalars().all())

    async def add(self, user: CurrentUser, task_id: str, body: str, parent_id: Optional[str]) -> Comment:
        await self._ensure_task_access(user, task_id)
        comment = Comment(
            entity_name="task",
            record_id=task_id,
            parent_id=parent_id,
            body=body,
            author_id=user.id,
            author_username=user.username,
        )
        self.db.add(comment)
        await self.db.commit()
        await self.db.refresh(comment)
        return comment

    async def update(self, user: CurrentUser, task_id: str, comment_id: str, body: str) -> Comment:
        comment = await self._get_comment(task_id, comment_id)
        await self._ensure_task_access(user, task_id)
        if comment.author_id != user.id:
            raise ForbiddenError("You can only edit your own comments")
        comment.body = body
        comment.is_edited = True
        await self.db.commit()
        await self.db.refresh(comment)
        return comment

    async def delete(self, user: CurrentUser, task_id: str, comment_id: str) -> None:
        comment = await self._get_comment(task_id, comment_id)
        await self._ensure_task_access(user, task_id)
        if comment.author_id != user.id and not is_system_admin_user(user):
            raise ForbiddenError("Permission denied")
        await self.db.delete(comment)
        await self.db.commit()
