"""
Task Comments
=============
Threaded comments on a task, used by the task detail modal.

    GET    /comments/task/{task_id}
    POST   /comments/task/{task_id}
    PUT    /comments/task/{task_id}/{comment_id}
    DELETE /comments/task/{task_id}/{comment_id}

Permission and row scope are enforced in CommentService.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_row_scope_service, require_permission
from app.api.schemas.comments import (
    CommentCreateWrite,
    CommentDeletedRead,
    CommentListRead,
    CommentRead,
    CommentUpdateWrite,
)
from app.api.schemas.envelope import DataResponse
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.comments.comment_service import CommentService
from app.application.services.avatar_service import avatar_url_for
from app.core.database import get_db
from app.core.framework.models.auth import User
from app.core.framework.models.infrastructure import Comment
from app.core.security import CurrentUser

router = APIRouter(prefix="/comments", tags=["comments"])


def _comment_read(comment: Comment, author: User | None) -> CommentRead:
    return CommentRead(
        id=comment.id,
        entity_name=comment.entity_name,
        record_id=comment.record_id,
        parent_id=comment.parent_id,
        body=comment.body,
        author_id=comment.author_id,
        author_username=comment.author_username,
        author_name=author.full_name if author else comment.author_username,
        author_avatar_url=avatar_url_for(author.avatar_path) if author else None,
        is_edited=comment.is_edited,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
    )


async def _comment_reads(db: AsyncSession, comments: list[Comment]) -> list[CommentRead]:
    author_ids = list({comment.author_id for comment in comments})
    authors_by_id = {}
    if author_ids:
        authors = await db.scalars(select(User).where(User.id.in_(author_ids)))
        authors_by_id = {author.id: author for author in authors}
    return [_comment_read(comment, authors_by_id.get(comment.author_id)) for comment in comments]


@router.get("/task/{task_id}", name="list_task_comments", response_model=CommentListRead)
async def list_task_comments(
    task_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope: RowScopeService = Depends(get_row_scope_service),
):
    """List all comments on a task, oldest first."""
    rows = await CommentService(db, row_scope).list(current_user, task_id)
    data = await _comment_reads(db, rows)
    return CommentListRead(data=data, total=len(data))


@router.post("/task/{task_id}", name="add_task_comment", status_code=status.HTTP_201_CREATED, response_model=DataResponse[CommentRead])
async def add_task_comment(
    task_id: str,
    payload: CommentCreateWrite,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope: RowScopeService = Depends(get_row_scope_service),
):
    """Add a comment to a task."""
    comment = await CommentService(db, row_scope).add(current_user, task_id, payload.body, payload.parent_id)
    return DataResponse[CommentRead](data=(await _comment_reads(db, [comment]))[0])


@router.put("/task/{task_id}/{comment_id}", name="edit_task_comment", response_model=DataResponse[CommentRead])
async def edit_task_comment(
    task_id: str,
    comment_id: str,
    payload: CommentUpdateWrite,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope: RowScopeService = Depends(get_row_scope_service),
):
    """Edit a comment. Only its author may edit it."""
    comment = await CommentService(db, row_scope).update(current_user, task_id, comment_id, payload.body)
    return DataResponse[CommentRead](data=(await _comment_reads(db, [comment]))[0])


@router.delete("/task/{task_id}/{comment_id}", name="delete_task_comment", response_model=CommentDeletedRead)
async def delete_task_comment(
    task_id: str,
    comment_id: str,
    current_user: CurrentUser = Depends(require_permission("task", "read")),
    db: AsyncSession = Depends(get_db),
    row_scope: RowScopeService = Depends(get_row_scope_service),
):
    """Delete a comment. Its author or a system administrator may delete it."""
    await CommentService(db, row_scope).delete(current_user, task_id, comment_id)
    return CommentDeletedRead(message="Comment deleted")
