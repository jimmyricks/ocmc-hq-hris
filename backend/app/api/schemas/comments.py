"""Comment schemas for the explicit /api/features/comments task routes."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CommentCreateWrite(BaseModel):
    body: str = Field(..., min_length=1, max_length=10000)
    parent_id: Optional[str] = None


class CommentUpdateWrite(BaseModel):
    body: str = Field(..., min_length=1, max_length=10000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    entity_name: str
    record_id: str
    parent_id: Optional[str] = None
    body: str
    author_id: str
    author_username: str
    author_name: Optional[str] = None
    author_avatar_url: Optional[str] = None
    is_edited: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CommentListRead(BaseModel):
    status: Literal["success"] = "success"
    data: list[CommentRead]
    total: int


class CommentDeletedRead(BaseModel):
    status: Literal["success"] = "success"
    message: str
