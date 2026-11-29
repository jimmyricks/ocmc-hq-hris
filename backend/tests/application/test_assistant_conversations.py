from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.application.services.assistant_conversation_service import (
    AssistantConversationService,
)
from app.application.services.assistant_pending_action_service import (
    AssistantPendingActionService,
)
from app.application.services.assistant_rate_limit_service import (
    AssistantRateLimitService,
    assistant_usage_date,
)
from app.core.config import settings
from app.core.security import CurrentUser
from app.modules.assistant.models import (
    AssistantConversation,
    AssistantDailyUsage,
    AssistantMessage,
    AssistantPendingAction,
)
from app.modules.workspaces.services import WorkspaceService


TABLES = (
    AssistantConversation.__table__,
    AssistantMessage.__table__,
    AssistantDailyUsage.__table__,
    AssistantPendingAction.__table__,
)


async def make_db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        for table in TABLES:
            await connection.run_sync(table.create, checkfirst=True)
    return engine, async_sessionmaker(engine, expire_on_commit=False)


@pytest.mark.asyncio
async def test_daily_message_quota_reserves_and_refunds(monkeypatch):
    monkeypatch.setattr(settings, "ASSISTANT_DAILY_MESSAGE_LIMIT", 2)
    engine, session_factory = await make_db()
    usage_date = assistant_usage_date()

    async with session_factory() as db:
        service = AssistantRateLimitService(db)
        assert await service.reserve_message(
            user_id="user-1", usage_date=usage_date, limit=2
        )
        assert await service.reserve_message(
            user_id="user-1", usage_date=usage_date, limit=2
        )
        assert not await service.reserve_message(
            user_id="user-1", usage_date=usage_date, limit=2
        )

        await service.refund_message(user_id="user-1", usage_date=usage_date)
        assert await service.reserve_message(
            user_id="user-1", usage_date=usage_date, limit=2
        )

        usage = await service.get_usage(user_id="user-1", usage_date=usage_date)
        assert usage["messages_used"] == 2
        assert usage["messages_remaining"] == 0
        assert usage["message_limit"] == 2

    await engine.dispose()


@pytest.mark.asyncio
async def test_expired_conversations_delete_messages_and_pending_actions(monkeypatch):
    engine, session_factory = await make_db()

    async def resolve_context(*args, **kwargs):
        from types import SimpleNamespace

        return SimpleNamespace(active_workspace_id=None)

    monkeypatch.setattr(WorkspaceService, "resolve_context", resolve_context)

    async with session_factory() as db:
        conversations = AssistantConversationService(db)
        user = CurrentUser(id="user-1", username="employee", roles=["User"])
        expired = await conversations.get_or_create(
            user=user,
            requested_workspace_id=None,
            conversation_id="expired-chat",
            first_message="old question",
        )
        await conversations.append_message(
            conversation=expired, role="user", content="old question"
        )
        await conversations.append_message(
            conversation=expired, role="assistant", content="old answer"
        )
        expired.expires_at = datetime.utcnow() - timedelta(seconds=1)
        await db.commit()
        await AssistantPendingActionService(db).create(
            user_id="user-1",
            conversation_id=expired.id,
            tool_name="delete_task",
            arguments={"id": "task-1"},
        )

        active = await conversations.get_or_create(
            user=user,
            requested_workspace_id=None,
            conversation_id="active-chat",
            first_message="new question",
        )
        await conversations.append_message(
            conversation=active, role="user", content="new question"
        )

        assert await conversations.cleanup_expired() == 1

        remaining_conversations = await db.scalar(
            select(func.count()).select_from(AssistantConversation)
        )
        remaining_messages = await db.scalar(
            select(func.count()).select_from(AssistantMessage)
        )
        remaining_pending = await db.scalar(
            select(func.count()).select_from(AssistantPendingAction)
        )
        assert remaining_conversations == 1
        assert remaining_messages == 1
        assert remaining_pending == 0

    await engine.dispose()
