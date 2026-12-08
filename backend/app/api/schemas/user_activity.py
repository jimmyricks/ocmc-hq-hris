"""User activity schemas for the explicit /api/user-activity routes."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ActivityTrackWrite(BaseModel):
    activity_type: str
    entity_name: Optional[str] = None
    page_path: Optional[str] = None
    page_label: Optional[str] = None


class ActivityBatchWrite(BaseModel):
    activities: list[ActivityTrackWrite] = Field(default_factory=list)


class ActivityTrackRead(BaseModel):
    id: str
    visit_count: int
    score: float


class ActivityBatchRead(BaseModel):
    processed: int


class FrequentEntityRead(BaseModel):
    entity_name: Optional[str] = None
    page_label: Optional[str] = None
    visit_count: int
    score: float
    last_visited: Optional[datetime] = None


class FrequentPageRead(BaseModel):
    page_path: Optional[str] = None
    page_label: Optional[str] = None
    visit_count: int
    score: float
    last_visited: Optional[datetime] = None


class ActivityRead(BaseModel):
    id: int
    activity_type: str
    entity_name: Optional[str] = None
    page_path: Optional[str] = None
    page_label: Optional[str] = None
    visit_count: int
    score: float
    last_visited_at: Optional[datetime] = None
