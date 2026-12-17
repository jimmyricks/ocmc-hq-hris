"""
Collaboration & Audit domain services.

Provides application helpers for writing immutable audit logs and in-app
notifications consumed by the project-task modules and the generic CRUD layer.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from sqlalchemy import and_, func, not_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.repositories.naming_repository import NamingRepository
from app.modules.collaboration_audit.models import (
    Ledger,
    Notification,
    OcAuditLog,
)


NOTIFICATION_CATEGORY_VALUES = frozenset({"project", "task", "activity", "payroll", "general"})

_CATEGORY_RULES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "project": (
        ("project", "project_member", "project_milestone"),
        ("project_",),
    ),
    "task": (
        ("task", "task_submission", "task_assignment"),
        ("task_", "submission_", "revision_"),
    ),
    "activity": (
        ("activity", "planner", "planner_event", "schedule_occurrence"),
        ("activity_", "planner_", "schedule_"),
    ),
    "payroll": (
        ("payroll", "payroll_period", "payroll_run", "payroll_entry"),
        ("payroll_",),
    ),
}


def notification_category(reference_entity: str | None, notification_type: str | None) -> str:
    """Canonical client-facing grouping for a notification row."""
    entity = (reference_entity or "").strip().lower()
    type_name = (notification_type or "").strip().lower()
    for category, (entities, _) in _CATEGORY_RULES.items():
        if entity in entities:
            return category
    for category, (_, type_prefixes) in _CATEGORY_RULES.items():
        if any(type_name.startswith(prefix) for prefix in type_prefixes):
            return category
    return "general"


def _all_category_entities() -> tuple[str, ...]:
    return tuple(entity for entities, _ in _CATEGORY_RULES.values() for entity in entities)


def _all_type_prefixes() -> tuple[str, ...]:
    return tuple(prefix for _, prefixes in _CATEGORY_RULES.values() for prefix in prefixes)


def notification_category_condition(category: str):
    """SQL predicate matching the same rules as notification_category()."""
    all_entities = _all_category_entities()
    all_type_matches = or_(
        *(Notification.type.startswith(prefix, autoescape=True) for prefix in _all_type_prefixes())
    )
    uncategorized_entity = or_(
        Notification.reference_entity.is_(None),
        Notification.reference_entity.notin_(all_entities),
    )
    if category == "general":
        return and_(
            uncategorized_entity,
            or_(Notification.type.is_(None), not_(all_type_matches)),
        )

    entities, type_prefixes = _CATEGORY_RULES[category]
    return or_(
        Notification.reference_entity.in_(entities),
        and_(
            uncategorized_entity,
            or_(*(Notification.type.startswith(prefix, autoescape=True) for prefix in type_prefixes)),
        ),
    )


class AuditLogService:
    """Write immutable domain audit-log rows (oc_audit_log)."""

    @staticmethod
    async def log_event(
        db: AsyncSession,
        entity: str,
        record_id: str,
        action: str,
        actor_id: str | None,
        old_values: Any | None = None,
        new_values: Any | None = None,
        ip_address: str | None = None,
    ) -> OcAuditLog:
        """Persist a single OcAuditLog entry.  The caller must commit."""
        naming_repo = NamingRepository(db)
        audit_id = await naming_repo.get_next_id("AUD", 5)
        audit = OcAuditLog(
            id=audit_id,
            reference_entity=entity,
            reference_id=str(record_id) if record_id is not None else None,
            action=action,
            old_values=json.dumps(old_values, default=str) if old_values is not None else None,
            new_values=json.dumps(new_values, default=str) if new_values is not None else None,
            actor_id=actor_id,
            ip_address=ip_address,
            timestamp=datetime.utcnow(),
            created_by=actor_id,
            last_modified_by=actor_id,
        )
        db.add(audit)
        await db.flush()
        return audit


class NotificationService:
    """Create and maintain recipient-scoped in-app notifications."""

    @staticmethod
    async def create_notification(
        db: AsyncSession,
        user_id: str,
        reference_entity: str,
        reference_id: str,
        type: str,
        message: str,
        actor_id: str,
        dedupe_key: str | None = None,
    ) -> Notification:
        """Persist a notification row and its committed realtime signal.

        The caller owns the surrounding transaction. PostgreSQL defers pg_notify
        delivery until commit and discards it on rollback.
        """
        naming_repo = NamingRepository(db)
        notification_id = await naming_repo.get_next_id("NOT", 5)
        notification = Notification(
            id=notification_id,
            user_id=user_id,
            reference_entity=reference_entity,
            reference_id=reference_id,
            type=type,
            message=message,
            is_read=False,
            dedupe_key=dedupe_key,
            created_by=actor_id,
            last_modified_by=actor_id,
        )
        db.add(notification)
        await db.flush()
        await NotificationService.notify_recipient_changed(
            db, user_id, reference_entity
        )
        return notification

    @staticmethod
    async def notify_recipient_changed(
        db: AsyncSession, user_id: str, entity: str | None = None
    ) -> None:
        """Publish the recipient routing key and entity hint after commit.

        The payload is JSON so realtime clients can invalidate only the query
        roots affected by the change instead of refetching everything.
        """
        if user_id:
            await db.execute(
                select(
                    func.pg_notify(
                        "oc_notifications",
                        json.dumps({"u": user_id, "e": entity}),
                    )
                )
            )

    @staticmethod
    async def list_for_user(
        db: AsyncSession,
        user_id: str,
        *,
        limit: int,
        cursor: tuple[datetime, str] | None = None,
        category: str | None = None,
    ) -> list[Notification]:
        query = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
        )
        if cursor:
            created_at, notification_id = cursor
            query = query.where(
                or_(
                    Notification.created_at < created_at,
                    (Notification.created_at == created_at) & (Notification.id < notification_id),
                )
            )
        if category:
            query = query.where(notification_category_condition(category))
        return list((await db.scalars(query)).all())

    @staticmethod
    async def unread_count(db: AsyncSession, user_id: str) -> int:
        return int(await db.scalar(
            select(func.count(Notification.id)).where(
                Notification.user_id == user_id,
                Notification.is_read.isnot(True),
            )
        ) or 0)

    @staticmethod
    async def set_read_state(
        db: AsyncSession,
        user_id: str,
        notification_ids: list[str],
        is_read: bool,
    ) -> int:
        """Update only notifications owned by the caller. The caller commits."""
        if not notification_ids:
            return 0
        changed_state = (
            Notification.is_read.isnot(True)
            if is_read
            else Notification.is_read.is_(True)
        )
        result = await db.execute(
            update(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.id.in_(notification_ids),
                changed_state,
            )
            .values(
                is_read=is_read,
                last_modified_by=user_id,
                updated_at=datetime.utcnow(),
            )
        )
        count = int(result.rowcount or 0)
        if count:
            await NotificationService.notify_recipient_changed(db, user_id)
        return count


class LedgerService:
    """Helpers for writing, querying, and summarizing ledger rows."""

    @staticmethod
    async def create_ledger_entry(
        db: AsyncSession,
        *,
        reference_entity: str,
        reference_id: str,
        user_id: str,
        amount: float,
        entry_type: str,
        description: str,
        period: date,
        created_by: str,
    ) -> Ledger:
        """Persist a single immutable ledger entry.  The caller must commit."""
        naming_repo = NamingRepository(db)
        ledger_id = await naming_repo.get_next_id("LED", 5)
        entry = Ledger(
            id=ledger_id,
            reference_entity=reference_entity,
            reference_id=str(reference_id) if reference_id is not None else None,
            user_id=user_id,
            amount=amount,
            entry_type=entry_type,
            description=description,
            period=period,
            created_by=created_by,
            last_modified_by=created_by,
        )
        db.add(entry)
        await db.flush()
        return entry

    @staticmethod
    def _to_float(value: Any) -> float:
        return float(value) if value is not None else 0.0

    @staticmethod
    def summary(rows: list[Ledger]) -> dict[str, Any]:
        """Return numeric totals and a per-entry_type breakdown."""
        total = sum(float(row.amount) for row in rows if row.amount is not None)
        by_type: dict[str, float] = {}
        by_user: dict[str, float] = {}
        for row in rows:
            amount = float(row.amount) if row.amount is not None else 0.0
            by_type[row.entry_type] = by_type.get(row.entry_type, 0.0) + amount
            if row.user_id:
                by_user[row.user_id] = by_user.get(row.user_id, 0.0) + amount
        return {
            "total": total,
            "count": len(rows),
            "by_entry_type": by_type,
            "by_user": by_user,
        }
