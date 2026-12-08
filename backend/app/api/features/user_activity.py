"""
User Activity
=============
Per-user records of entities and pages visited, and the rankings built from them.

    POST /user-activity/track
    POST /user-activity/batch
    GET  /user-activity/frequent-entities
    GET  /user-activity/frequent-pages
    GET  /user-activity/all-activities
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.envelope import DataEnvelope
from app.api.schemas.user_activity import (
    ActivityBatchRead,
    ActivityBatchWrite,
    ActivityRead,
    ActivityTrackRead,
    ActivityTrackWrite,
    FrequentEntityRead,
    FrequentPageRead,
)
from app.application.services.user_activity.user_activity_service import UserActivityService
from app.core.database import get_db
from app.core.security import CurrentUser, require_authenticated_user

router = APIRouter(prefix="/user-activity", tags=["user-activity"])


@router.post("/track", response_model=DataEnvelope[ActivityTrackRead])
async def track_activity(
    payload: ActivityTrackWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Track one user activity (entity_view, page_visit, quick_create, admin_action)."""
    activity = await UserActivityService(db).track(
        current_user,
        payload.activity_type,
        payload.entity_name,
        payload.page_path,
        payload.page_label,
    )
    return DataEnvelope[ActivityTrackRead](
        status="success",
        data=ActivityTrackRead(id=activity.id, visit_count=activity.visit_count, score=activity.score),
    )


@router.post("/batch", response_model=DataEnvelope[ActivityBatchRead])
async def track_activities_batch(
    payload: ActivityBatchWrite = Body(...),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Track several user activities. Entries with an unknown activity_type are skipped."""
    items = [item.model_dump() for item in payload.activities]
    processed = await UserActivityService(db).track_batch(current_user, items)
    return DataEnvelope[ActivityBatchRead](status="success", data=ActivityBatchRead(processed=processed))


@router.get("/frequent-entities", response_model=DataEnvelope[list[FrequentEntityRead]])
async def get_frequent_entities(
    limit: int = Query(5, ge=1, le=20),
    days_ago: int = Query(30, ge=1, le=365),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """User's most frequently accessed entities, ranked by visit frequency and recency."""
    rows = await UserActivityService(db).frequent_entities(current_user, limit, days_ago)
    return DataEnvelope[list[FrequentEntityRead]](
        status="success", data=[FrequentEntityRead(**row) for row in rows]
    )


@router.get("/frequent-pages", response_model=DataEnvelope[list[FrequentPageRead]])
async def get_frequent_pages(
    limit: int = Query(5, ge=1, le=20),
    days_ago: int = Query(30, ge=1, le=365),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """User's most frequently visited non-entity pages, ranked by visit frequency and recency."""
    rows = await UserActivityService(db).frequent_pages(current_user, limit, days_ago)
    return DataEnvelope[list[FrequentPageRead]](
        status="success", data=[FrequentPageRead(**row) for row in rows]
    )


@router.get("/all-activities", response_model=DataEnvelope[list[ActivityRead]])
async def get_all_activities(
    activity_type: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    days_ago: Optional[int] = Query(None, ge=1, le=365),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """User's activities, newest first, with optional type and age filters."""
    rows = await UserActivityService(db).all_activities(current_user, activity_type, limit, days_ago)
    return DataEnvelope[list[ActivityRead]](
        status="success",
        data=[ActivityRead.model_validate(row, from_attributes=True) for row in rows],
    )
