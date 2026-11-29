"""Owner-scoped assistant conversation persistence and seven-day retention."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import async_session_maker
from app.modules.assistant.models import (
    AssistantConversation,
    AssistantDailyUsage,
    AssistantMessage,
    AssistantPendingAction,
)
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.services import WorkspaceService


class ConversationNotFoundError(Exception):
    pass


class ConversationExpiredError(Exception):
    pass


class ConversationWorkspaceMismatchError(Exception):
    def __init__(self, workspace_id: str | None):
        super().__init__("Conversation belongs to a different workspace")
        self.workspace_id = workspace_id


class AssistantConversationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def resolve_active_workspace(
        self,
        *,
        user_id: str,
        roles: list[str],
        is_superuser: bool,
        requested_workspace_id: str | None,
    ) -> str | None:
        context = await WorkspaceService.resolve_context(
            self.db,
            user_id,
            roles,
            is_superuser,
            requested_workspace_id,
        )
        return context.active_workspace_id

    async def _workspace_visible(self, workspace_id: str | None, user: Any) -> bool:
        if workspace_id is None:
            return True
        visible = await WorkspaceService.visible_workspaces(
            self.db,
            user.id,
            user.roles or [],
            user.is_superuser,
        )
        return any(workspace.id == workspace_id for workspace in visible)

    async def get_or_create(
        self,
        *,
        user: Any,
        requested_workspace_id: str | None,
        conversation_id: str | None,
        first_message: str,
    ) -> AssistantConversation:
        active_workspace_id = await self.resolve_active_workspace(
            user_id=user.id,
            roles=user.roles or [],
            is_superuser=user.is_superuser,
            requested_workspace_id=requested_workspace_id,
        )
        now = datetime.utcnow()

        if conversation_id:
            conversation = await self.db.get(AssistantConversation, conversation_id)
            if conversation is not None:
                if conversation.user_id != user.id:
                    raise ConversationNotFoundError(conversation_id)
                if conversation.expires_at <= now:
                    raise ConversationExpiredError(conversation_id)
                if not await self._workspace_visible(conversation.workspace_id, user):
                    raise ConversationNotFoundError(conversation_id)
                if conversation.workspace_id != active_workspace_id:
                    raise ConversationWorkspaceMismatchError(conversation.workspace_id)
                return conversation

        conversation = AssistantConversation(
            id=(
                conversation_id
                if conversation_id and len(conversation_id) <= 36
                else str(uuid.uuid4())
            ),
            user_id=user.id,
            workspace_id=active_workspace_id,
            title=self._title(first_message),
            created_at=now,
            last_message_at=now,
            expires_at=now + timedelta(days=settings.ASSISTANT_CONVERSATION_RETENTION_DAYS),
        )
        self.db.add(conversation)
        await self.db.commit()
        await self.db.refresh(conversation)
        return conversation

    async def append_message(
        self,
        *,
        conversation: AssistantConversation,
        role: str,
        content: str,
    ) -> AssistantMessage:
        now = datetime.utcnow()
        message = AssistantMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            role=role,
            content=content[:8000],
            created_at=now,
        )
        conversation.last_message_at = now
        conversation.expires_at = now + timedelta(
            days=settings.ASSISTANT_CONVERSATION_RETENTION_DAYS
        )
        if conversation.title in {"", "New conversation"} and role == "user":
            conversation.title = self._title(content)
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        return message

    async def list_conversations(
        self,
        *,
        user: Any,
        page: int,
        page_size: int,
    ) -> dict[str, Any]:
        await self.cleanup_expired(limit=100)
        now = datetime.utcnow()
        base = (
            select(AssistantConversation, Workspace.name, Workspace.timezone)
            .outerjoin(Workspace, Workspace.id == AssistantConversation.workspace_id)
            .where(
                AssistantConversation.user_id == user.id,
                AssistantConversation.expires_at > now,
            )
        )
        total = await self.db.scalar(
            select(func.count())
            .select_from(AssistantConversation)
            .where(
                AssistantConversation.user_id == user.id,
                AssistantConversation.expires_at > now,
            )
        )
        rows = (
            await self.db.execute(
                base.order_by(AssistantConversation.last_message_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        ).all()
        return {
            "items": [
                {
                    "id": conversation.id,
                    "title": conversation.title,
                    "workspace_id": conversation.workspace_id,
                    "workspace_name": self._workspace_label(workspace_name, user),
                    "workspace_timezone": workspace_timezone,
                    "created_at": conversation.created_at.isoformat() + "Z",
                    "last_message_at": conversation.last_message_at.isoformat() + "Z",
                    "expires_at": conversation.expires_at.isoformat() + "Z",
                    "provider_calls": conversation.provider_calls,
                    "input_tokens": conversation.input_tokens,
                    "output_tokens": conversation.output_tokens,
                    "cached_input_tokens": conversation.cached_input_tokens,
                }
                for conversation, workspace_name, workspace_timezone in rows
            ],
            "total": total or 0,
            "page": page,
            "page_size": page_size,
        }

    async def get_transcript(self, *, user: Any, conversation_id: str) -> dict[str, Any]:
        await self.cleanup_expired(limit=100)
        conversation = await self.db.get(AssistantConversation, conversation_id)
        if (
            conversation is None
            or conversation.user_id != user.id
            or conversation.expires_at <= datetime.utcnow()
            or not await self._workspace_visible(conversation.workspace_id, user)
        ):
            raise ConversationNotFoundError(conversation_id)
        workspace_name = None
        if conversation.workspace_id:
            workspace_name = await self.db.scalar(
                select(Workspace.name).where(Workspace.id == conversation.workspace_id)
            )
        messages = (
            await self.db.scalars(
                select(AssistantMessage)
                .where(AssistantMessage.conversation_id == conversation.id)
                .order_by(AssistantMessage.created_at, AssistantMessage.id)
                .limit(500)
            )
        ).all()
        return {
            "id": conversation.id,
            "title": conversation.title,
            "workspace_id": conversation.workspace_id,
            "workspace_name": self._workspace_label(workspace_name, user),
            "created_at": conversation.created_at.isoformat() + "Z",
            "last_message_at": conversation.last_message_at.isoformat() + "Z",
            "expires_at": conversation.expires_at.isoformat() + "Z",
            "provider_calls": conversation.provider_calls,
            "input_tokens": conversation.input_tokens,
            "output_tokens": conversation.output_tokens,
            "cached_input_tokens": conversation.cached_input_tokens,
            "messages": [
                {
                    "id": message.id,
                    "role": message.role,
                    "content": message.content,
                    "created_at": message.created_at.isoformat() + "Z",
                }
                for message in messages
            ],
        }

    async def history_for_model(self, conversation_id: str) -> list[dict[str, str]]:
        messages = (
            await self.db.scalars(
                select(AssistantMessage)
                .where(AssistantMessage.conversation_id == conversation_id)
                .order_by(AssistantMessage.created_at.desc(), AssistantMessage.id.desc())
                .limit(12)
            )
        ).all()
        return [
            {"role": message.role, "content": message.content}
            for message in reversed(messages)
            if message.role in {"user", "assistant"} and message.content.strip()
        ]

    async def cleanup_expired(self, *, limit: int = 200) -> int:
        now = datetime.utcnow()
        expired_ids = list(
            (
                await self.db.scalars(
                    select(AssistantConversation.id)
                    .where(AssistantConversation.expires_at <= now)
                    .limit(limit)
                )
            ).all()
        )
        if expired_ids:
            await self.db.execute(
                delete(AssistantPendingAction).where(
                    AssistantPendingAction.conversation_id.in_(expired_ids)
                )
            )
            await self.db.execute(
                delete(AssistantMessage).where(
                    AssistantMessage.conversation_id.in_(expired_ids)
                )
            )
            await self.db.execute(
                delete(AssistantConversation).where(
                    AssistantConversation.id.in_(expired_ids)
                )
            )
            await self.db.commit()
        return len(expired_ids)

    @staticmethod
    def _workspace_label(workspace_name: str | None, user: Any) -> str:
        if workspace_name:
            return workspace_name
        if WorkspaceService.is_system_admin(user.roles or [], user.is_superuser) or WorkspaceService.is_hr(user.roles or []):
            return "All companies"
        return "Workspace"

    @staticmethod
    def _title(message: str) -> str:
        title = " ".join(message.strip().split())
        return (title[:77] + "...") if len(title) > 80 else title or "New conversation"


async def cleanup_expired_assistant_conversations() -> None:
    async with async_session_maker() as db:
        service = AssistantConversationService(db)
        await service.cleanup_expired()
        from app.application.services.assistant_rate_limit_service import (
            AssistantRateLimitService,
        )

        await AssistantRateLimitService(db).cleanup_old_usage()
        await db.commit()
