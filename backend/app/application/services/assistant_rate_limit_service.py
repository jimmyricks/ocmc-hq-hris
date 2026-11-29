"""Atomic per-user assistant quotas and provider usage accounting."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.assistant.models import AssistantConversation, AssistantDailyUsage


@dataclass(frozen=True)
class ProviderUsage:
    provider_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0

    def add(self, other: "ProviderUsage") -> "ProviderUsage":
        return ProviderUsage(
            provider_calls=self.provider_calls + other.provider_calls,
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cached_input_tokens=self.cached_input_tokens + other.cached_input_tokens,
        )


def _assistant_timezone() -> ZoneInfo:
    try:
        return ZoneInfo(settings.ATTENDANCE_TIMEZONE)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def assistant_usage_date(now: datetime | None = None) -> date:
    timezone = _assistant_timezone()
    current = now or datetime.now(timezone)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone)
    return current.astimezone(timezone).date()


def assistant_usage_reset(now: datetime | None = None) -> datetime:
    timezone = _assistant_timezone()
    current = now or datetime.now(timezone)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone)
    current = current.astimezone(timezone)
    return datetime.combine(
        current.date() + timedelta(days=1), time.min, tzinfo=timezone
    ).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


class AssistantRateLimitService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def reserve_message(self, *, user_id: str, usage_date: date, limit: int) -> bool:
        """Reserve one model-bound user message without exceeding the daily cap."""
        if limit <= 0:
            return False
        reserved = await self._increment_reserved(user_id, usage_date, limit)
        if reserved:
            await self.db.commit()
            return True

        try:
            self.db.add(
                AssistantDailyUsage(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    usage_date=usage_date,
                    message_count=1,
                )
            )
            await self.db.commit()
            return True
        except IntegrityError:
            await self.db.rollback()
            reserved = await self._increment_reserved(user_id, usage_date, limit)
            if reserved:
                await self.db.commit()
                return True
            await self.db.rollback()
            return False

    async def refund_message(self, *, user_id: str, usage_date: date) -> None:
        await self.db.execute(
            update(AssistantDailyUsage)
            .where(
                AssistantDailyUsage.user_id == user_id,
                AssistantDailyUsage.usage_date == usage_date,
                AssistantDailyUsage.message_count > 0,
            )
            .values(message_count=AssistantDailyUsage.message_count - 1)
        )
        await self.db.commit()

    async def record_provider_usage(
        self,
        *,
        user_id: str,
        usage_date: date,
        conversation_id: str,
        usage: ProviderUsage,
    ) -> None:
        if usage.provider_calls == 0 and not any(
            (usage.input_tokens, usage.output_tokens, usage.cached_input_tokens)
        ):
            return

        result = await self.db.execute(
            update(AssistantDailyUsage)
            .where(
                AssistantDailyUsage.user_id == user_id,
                AssistantDailyUsage.usage_date == usage_date,
            )
            .values(
                provider_calls=AssistantDailyUsage.provider_calls + usage.provider_calls,
                input_tokens=AssistantDailyUsage.input_tokens + usage.input_tokens,
                output_tokens=AssistantDailyUsage.output_tokens + usage.output_tokens,
                cached_input_tokens=AssistantDailyUsage.cached_input_tokens
                + usage.cached_input_tokens,
                updated_at=datetime.utcnow(),
            )
            .returning(AssistantDailyUsage.id)
        )
        if result.scalar_one_or_none() is None:
            self.db.add(
                AssistantDailyUsage(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    usage_date=usage_date,
                    message_count=0,
                    provider_calls=usage.provider_calls,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    cached_input_tokens=usage.cached_input_tokens,
                )
            )

        conversation = await self.db.get(AssistantConversation, conversation_id)
        if conversation is not None:
            conversation.provider_calls += usage.provider_calls
            conversation.input_tokens += usage.input_tokens
            conversation.output_tokens += usage.output_tokens
            conversation.cached_input_tokens += usage.cached_input_tokens
        await self.db.commit()

    async def get_usage(self, *, user_id: str, usage_date: date) -> dict[str, Any]:
        row = await self.db.scalar(
            select(AssistantDailyUsage).where(
                AssistantDailyUsage.user_id == user_id,
                AssistantDailyUsage.usage_date == usage_date,
            )
        )
        used = row.message_count if row else 0
        limit = settings.ASSISTANT_DAILY_MESSAGE_LIMIT
        return {
            "usage_date": usage_date.isoformat(),
            "timezone": settings.ATTENDANCE_TIMEZONE,
            "message_limit": limit,
            "messages_used": used,
            "messages_remaining": max(limit - used, 0),
            "provider_calls": row.provider_calls if row else 0,
            "input_tokens": row.input_tokens if row else 0,
            "output_tokens": row.output_tokens if row else 0,
            "cached_input_tokens": row.cached_input_tokens if row else 0,
            "resets_at": assistant_usage_reset().isoformat() + "Z",
        }

    async def cleanup_old_usage(self) -> None:
        cutoff = assistant_usage_date() - timedelta(days=settings.ASSISTANT_USAGE_RETENTION_DAYS)
        await self.db.execute(
            delete(AssistantDailyUsage).where(AssistantDailyUsage.usage_date < cutoff)
        )

    async def _increment_reserved(
        self, user_id: str, usage_date: date, limit: int
    ) -> bool:
        result = await self.db.execute(
            update(AssistantDailyUsage)
            .where(
                AssistantDailyUsage.user_id == user_id,
                AssistantDailyUsage.usage_date == usage_date,
                AssistantDailyUsage.message_count < limit,
            )
            .values(
                message_count=AssistantDailyUsage.message_count + 1,
                updated_at=datetime.utcnow(),
            )
            .returning(AssistantDailyUsage.id)
        )
        return result.scalar_one_or_none() is not None
