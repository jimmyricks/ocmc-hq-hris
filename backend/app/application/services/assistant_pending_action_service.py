"""Persistence and single-use confirmation for assistant write proposals."""
from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.assistant.models import AssistantPendingAction

PENDING_ACTION_TTL = timedelta(minutes=5)


class AssistantPendingActionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def cleanup_expired(self) -> None:
        await self.db.execute(
            delete(AssistantPendingAction).where(
                AssistantPendingAction.expires_at <= datetime.utcnow()
            )
        )
        await self.db.commit()

    async def create(
        self,
        *,
        user_id: str,
        conversation_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> str:
        now = datetime.utcnow()
        await self.db.execute(
            delete(AssistantPendingAction)
            .where(
                AssistantPendingAction.user_id == user_id,
                AssistantPendingAction.conversation_id == conversation_id,
            )
        )

        token = secrets.token_urlsafe(32)
        pending = AssistantPendingAction(
            id=str(uuid.uuid4()),
            user_id=user_id,
            conversation_id=conversation_id,
            token_hash=self._hash(token),
            tool_name=tool_name,
            arguments=arguments,
            expires_at=now + PENDING_ACTION_TTL,
            created_at=now,
        )
        self.db.add(pending)
        await self.db.commit()
        return token

    async def consume(
        self, *, token: str, user_id: str, conversation_id: str
    ) -> tuple[str, dict[str, Any]] | None:
        now = datetime.utcnow()
        statement = (
            delete(AssistantPendingAction)
            .where(
                AssistantPendingAction.token_hash == self._hash(token),
                AssistantPendingAction.user_id == user_id,
                AssistantPendingAction.conversation_id == conversation_id,
                AssistantPendingAction.expires_at > now,
            )
            .returning(
                AssistantPendingAction.tool_name,
                AssistantPendingAction.arguments,
            )
        )
        row = (await self.db.execute(statement)).first()
        await self.db.commit()
        if row is None:
            return None
        return row.tool_name, row.arguments

    async def cancel(
        self, *, token: str, user_id: str, conversation_id: str
    ) -> bool:
        statement = (
            delete(AssistantPendingAction)
            .where(
                AssistantPendingAction.token_hash == self._hash(token),
                AssistantPendingAction.user_id == user_id,
                AssistantPendingAction.conversation_id == conversation_id,
            )
        )
        result = await self.db.execute(statement)
        await self.db.commit()
        return result.rowcount == 1

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()
