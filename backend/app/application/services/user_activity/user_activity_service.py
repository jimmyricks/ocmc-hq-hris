"""
User Activity Service
=====================
Records what a user opens (entities and pages) and ranks it for their home
screen. Activity is always written for the signed-in user.
"""
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.core.framework.models.infrastructure import UserActivity
from app.core.security import CurrentUser
from app.infrastructure.database.repositories.user_activity_repository import UserActivityRepository

VALID_ACTIVITY_TYPES = ["entity_view", "page_visit", "quick_create", "admin_action"]


class UserActivityService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = UserActivityRepository(db)

    async def track(
        self,
        user: CurrentUser,
        activity_type: str,
        entity_name: Optional[str] = None,
        page_path: Optional[str] = None,
        page_label: Optional[str] = None,
    ) -> UserActivity:
        if activity_type not in VALID_ACTIVITY_TYPES:
            raise BadRequestError(f"Invalid activity_type. Must be one of: {VALID_ACTIVITY_TYPES}")
        activity = await self._record(user, activity_type, entity_name, page_path, page_label)
        await self.db.commit()
        return activity

    async def track_batch(self, user: CurrentUser, items: list[dict]) -> int:
        for item in items:
            if item.get("activity_type") not in VALID_ACTIVITY_TYPES:
                continue  # Invalid entries are skipped, as before
            await self._record(
                user,
                item["activity_type"],
                item.get("entity_name"),
                item.get("page_path"),
                item.get("page_label"),
            )
        await self.db.commit()
        return len(items)

    async def frequent_entities(self, user: CurrentUser, limit: int, days_ago: int) -> list[dict]:
        return await self.repo.get_frequent_entities(user_id=user.id, limit=limit, days_ago=days_ago)

    async def frequent_pages(self, user: CurrentUser, limit: int, days_ago: int) -> list[dict]:
        return await self.repo.get_frequent_pages(user_id=user.id, limit=limit, days_ago=days_ago)

    async def all_activities(
        self, user: CurrentUser, activity_type: Optional[str], limit: int, days_ago: Optional[int]
    ) -> list[UserActivity]:
        return await self.repo.get_user_activities(
            user_id=user.id, activity_type=activity_type, limit=limit, days_ago=days_ago
        )

    async def _record(
        self,
        user: CurrentUser,
        activity_type: str,
        entity_name: Optional[str],
        page_path: Optional[str],
        page_label: Optional[str],
    ) -> UserActivity:
        return await self.repo.record_activity(
            user_id=user.id,
            username=user.username,
            activity_type=activity_type,
            entity_name=entity_name,
            page_path=page_path,
            page_label=page_label,
        )
