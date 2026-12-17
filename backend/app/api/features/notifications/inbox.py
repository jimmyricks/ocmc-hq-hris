"""
Notifications — In-App Inbox (per-user feed)
=============================================
Email subscription management for the current user.

    GET    /notifications/catalog                 — all subscribable event types
    GET    /notifications/subscriptions/me        — current user subscriptions
    POST   /notifications/subscriptions/me        — subscribe
    DELETE /notifications/subscriptions/me/{id}   — unsubscribe
"""
import asyncio
import base64
import json
import re
import time
from dataclasses import asdict
from datetime import datetime


from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_notification_subscription_service, get_row_scope_service
from app.api.schemas.envelope import DataEnvelope, DataResponse
from app.api.schemas.notifications import (
    MessageRead,
    NotificationCatalogEntryRead,
    NotificationInboxItemRead,
    NotificationInboxRead,
    NotificationReadStateResult,
    NotificationReadStateWrite,
    NotificationSubscriptionRead,
    NotificationTargetRead,
    NotificationUnreadCountRead,
    SubscribeNotificationWrite,
)
from app.application.email_notifications.catalog import catalog_id_for_routing, list_catalog_entries
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.avatar_service import avatar_url_for
from app.application.services.notifications.notification_subscription_service import NotificationSubscriptionService
from app.application.services.notifications.realtime import notification_realtime_broker
from app.core.database import async_session_maker, get_db
from app.core.security import CurrentUser, decode_token, require_authenticated_user
from app.core.framework.models.auth import User, UserSession
from app.modules.collaboration_audit.models import Notification
from app.modules.collaboration_audit.services import (
    NOTIFICATION_CATEGORY_VALUES,
    NotificationService,
    notification_category,
)
from app.modules.project_tasks.models import Project, Task, TaskAssignment, TaskSubmission
from app.modules.utils.models import ShortLink

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/catalog", name="notification_catalog", response_model=DataEnvelope[list[NotificationCatalogEntryRead]])
async def get_notification_catalog(_: CurrentUser = Depends(require_authenticated_user)):
    """List all subscribable event types."""
    entries = [NotificationCatalogEntryRead(**asdict(e)) for e in list_catalog_entries()]
    return DataEnvelope[list[NotificationCatalogEntryRead]](status="success", data=entries)


@router.get("/subscriptions/me", name="my_notification_subscriptions", response_model=DataEnvelope[list[NotificationSubscriptionRead]])
async def list_my_subscriptions(
    current_user: CurrentUser = Depends(require_authenticated_user),
    service: NotificationSubscriptionService = Depends(get_notification_subscription_service),
):
    """List the current user's active notification subscriptions."""
    rows = await service.list_catalog_subscriptions_for_user(current_user.id)
    data = [
        NotificationSubscriptionRead.model_validate(
            {**r, "catalog_id": catalog_id_for_routing(r["entity_type"], r["event"])}
        )
        for r in rows
    ]
    return DataEnvelope[list[NotificationSubscriptionRead]](status="success", data=data)


@router.post("/subscriptions/me", name="subscribe_notifications", response_model=DataResponse[NotificationSubscriptionRead])
async def subscribe_me(
    payload: SubscribeNotificationWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    service: NotificationSubscriptionService = Depends(get_notification_subscription_service),
):
    """Subscribe to a notification event."""
    res = await db.execute(select(User).where(User.id == current_user.id))
    user = res.scalar_one_or_none()
    if not user or not (user.email or "").strip():
        raise HTTPException(status_code=400, detail="User has no email address on file")
    try:
        data = await service.subscribe_by_catalog_id(
            current_user.id, user.email, payload.catalog_id
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    cid = catalog_id_for_routing(data["entity_type"], data["event"])
    return DataResponse[NotificationSubscriptionRead](
        message="Subscribed",
        data=NotificationSubscriptionRead.model_validate({**data, "catalog_id": cid}),
    )


@router.delete("/subscriptions/me/{subscription_id}", name="unsubscribe_notifications", response_model=MessageRead)
async def unsubscribe_me(
    subscription_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    service: NotificationSubscriptionService = Depends(get_notification_subscription_service),
):
    """Unsubscribe from a notification event."""
    ok = await service.unsubscribe(current_user.id, subscription_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Subscription not found")
    return MessageRead(message="Unsubscribed")


# ---------------------------------------------------------------------------
# Durable in-app inbox
# ---------------------------------------------------------------------------


def _encode_cursor(notification: Notification) -> str:
    raw = json.dumps([notification.created_at.isoformat(), notification.id], separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode()).decode()


def _decode_cursor(value: str) -> tuple[datetime, str]:
    try:
        created_raw, notification_id = json.loads(base64.urlsafe_b64decode(value.encode()).decode())
        return datetime.fromisoformat(created_raw), str(notification_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid notification cursor") from exc


_UUID_TEXT = r"[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,31}"
_LEGACY_ASSIGNMENT_RE = re.compile(
    rf"^You have been assigned to task {_UUID_TEXT}: (.+)$"
)
_LEGACY_SUBMISSION_RE = re.compile(
    rf"^(New submission \(v\d+\)) for task {_UUID_TEXT}: (.+)$"
)
_LEGACY_REVIEW_RE = re.compile(
    rf"^Your submission for task {_UUID_TEXT}: (.+) was (approved|rejected|needs_revision)\.( Remarks: .*)?$"
)


def _display_message(row: Notification) -> str | None:
    """Render current copy and keep legacy task rows free of raw UUIDs."""
    message = row.message
    if not message:
        return message
    if match := _LEGACY_ASSIGNMENT_RE.match(message):
        return f"You have been assigned to “{match.group(1)}”."
    if match := _LEGACY_SUBMISSION_RE.match(message):
        return f"{match.group(1)} of “{match.group(2)}” is ready for review."
    if match := _LEGACY_REVIEW_RE.match(message):
        title, decision, remarks = match.groups()
        if decision == "needs_revision":
            base = f"Your submission for “{title}” was sent back for revision."
        else:
            base = f"Your submission for “{title}” was {decision}."
        return f"{base}{remarks or ''}"
    return message


def _inbox_item(row: Notification, actor: User | None = None) -> NotificationInboxItemRead:
    return NotificationInboxItemRead(
        id=row.id,
        type=row.type,
        message=_display_message(row),
        is_read=bool(row.is_read),
        reference_entity=row.reference_entity,
        reference_id=row.reference_id,
        category=notification_category(row.reference_entity, row.type),
        actor_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else None,
        actor_avatar_url=avatar_url_for(actor.avatar_path) if actor else None,
        created_at=row.created_at,
    )


@router.get("/me", name="my_notification_inbox", response_model=DataEnvelope[NotificationInboxRead])
async def list_my_notifications(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    category: str | None = Query(default=None),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if category and category not in NOTIFICATION_CATEGORY_VALUES:
        raise HTTPException(status_code=400, detail="Invalid notification category")
    decoded_cursor = _decode_cursor(cursor) if cursor else None
    rows = await NotificationService.list_for_user(
        db,
        current_user.id,
        limit=limit + 1,
        cursor=decoded_cursor,
        category=category,
    )
    visible = rows[:limit]
    actor_ids = {row.created_by for row in visible if row.created_by}
    actors = {}
    if actor_ids:
        actor_rows = await db.scalars(select(User).where(User.id.in_(actor_ids)))
        actors = {actor.id: actor for actor in actor_rows}
    unread_count = await NotificationService.unread_count(db, current_user.id)
    return DataEnvelope[NotificationInboxRead](
        status="success",
        data=NotificationInboxRead(
            items=[_inbox_item(row, actors.get(row.created_by or "")) for row in visible],
            next_cursor=_encode_cursor(visible[-1]) if len(rows) > limit and visible else None,
            unread_count=unread_count,
        ),
    )


@router.get("/me/unread-count", name="my_notification_unread_count", response_model=DataEnvelope[NotificationUnreadCountRead])
async def get_my_notification_unread_count(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return DataEnvelope[NotificationUnreadCountRead](
        status="success",
        data=NotificationUnreadCountRead(
            unread_count=await NotificationService.unread_count(db, current_user.id)
        ),
    )


async def _set_my_read_state(
    payload: NotificationReadStateWrite,
    is_read: bool,
    current_user: CurrentUser,
    db: AsyncSession,
) -> NotificationReadStateResult:
    ids = list(dict.fromkeys(payload.ids))
    if not ids or len(ids) > 100:
        raise HTTPException(status_code=400, detail="Provide between 1 and 100 notification ids")
    updated = await NotificationService.set_read_state(db, current_user.id, ids, is_read)
    unread_count = await NotificationService.unread_count(db, current_user.id)
    await db.commit()
    return NotificationReadStateResult(updated_count=updated, unread_count=unread_count)


@router.post("/me/mark-read", name="mark_notifications_read", response_model=DataEnvelope[NotificationReadStateResult])
async def mark_my_notifications_read(
    payload: NotificationReadStateWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    result = await _set_my_read_state(payload, True, current_user, db)
    return DataEnvelope[NotificationReadStateResult](status="success", data=result)


@router.post("/me/mark-unread", name="mark_notifications_unread", response_model=DataEnvelope[NotificationReadStateResult])
async def mark_my_notifications_unread(
    payload: NotificationReadStateWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    result = await _set_my_read_state(payload, False, current_user, db)
    return DataEnvelope[NotificationReadStateResult](status="success", data=result)


async def _task_target(
    db: AsyncSession,
    row_scope: RowScopeService,
    current_user: CurrentUser,
    task_id: str | None,
) -> str | None:
    if not task_id:
        return None
    task = await db.get(Task, task_id)
    if not task:
        return None
    allowed = await row_scope.can_access_record(
        task,
        "task",
        current_user.id,
        current_user.role_ids,
        current_user.roles,
        current_user.is_superuser,
    )
    if not allowed:
        return None
    project = await db.get(Project, task.project_id) if task.project_id else None
    if not project:
        return None
    return f"/project/{project.id}?task={task.id}"


@router.get("/{notification_id}/target", name="notification_target", response_model=DataEnvelope[NotificationTargetRead])
async def get_notification_target(
    notification_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope: RowScopeService = Depends(get_row_scope_service),
):
    row = await db.get(Notification, notification_id)
    if not row or row.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found")

    path: str | None = None
    if row.reference_entity == "task":
        path = await _task_target(db, row_scope, current_user, row.reference_id)
    elif row.reference_entity == "task_submission":
        submission = await db.get(TaskSubmission, row.reference_id)
        assignment = (
            await db.get(TaskAssignment, submission.task_assignment_id) if submission else None
        )
        path = await _task_target(db, row_scope, current_user, assignment.task_id if assignment else None)
    elif row.reference_entity == "short_link":
        short_link = await db.get(ShortLink, row.reference_id)
        if short_link and (
            short_link.created_by == current_user.id or current_user.is_superuser
        ):
            path = "/utils/links"

    if not path:
        raise HTTPException(status_code=404, detail="The linked record is unavailable")
    return DataEnvelope[NotificationTargetRead](
        status="success",
        data=NotificationTargetRead(path=path),
    )


# ---------------------------------------------------------------------------
# Authenticated realtime invalidation stream
# ---------------------------------------------------------------------------


async def _session_is_active(user_id: str, session_id: str | None) -> bool:
    if not session_id:
        return False
    async with async_session_maker() as db:
        session = await db.get(UserSession, session_id)
        user = await db.get(User, user_id)
        return bool(
            session
            and session.user_id == user_id
            and not session.is_revoked
            and session.expires_at > datetime.utcnow()
            and user
            and user.is_active
        )


@router.get("/stream", name="notification_realtime_stream", include_in_schema=False)
async def stream_my_notifications(
    request: Request,
    authorization: str | None = Header(None),
    current_user: CurrentUser = Depends(require_authenticated_user),
):
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    try:
        expires_at = float(decode_token(token, "access")["exp"])
    except Exception:
        expires_at = time.time()

    queue = await notification_realtime_broker.subscribe(current_user.id)

    async def events():
        try:
            yield "event: ready\ndata: {}\n\n"
            while True:
                remaining = expires_at - time.time()
                if remaining <= 0:
                    yield "event: close\ndata: {\"reason\":\"token_expired\"}\n\n"
                    return
                try:
                    entity = await asyncio.wait_for(
                        queue.get(), timeout=min(15.0, max(1.0, remaining))
                    )
                    yield (
                        "event: invalidate\n"
                        f"data: {json.dumps({'entity': entity or None})}\n\n"
                    )
                except asyncio.TimeoutError:
                    if await request.is_disconnected():
                        return
                    if not await _session_is_active(current_user.id, current_user.session_id):
                        yield "event: close\ndata: {\"reason\":\"session_closed\"}\n\n"
                        return
                    yield ": heartbeat\n\n"
        finally:
            await notification_realtime_broker.unsubscribe(current_user.id, queue)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )
