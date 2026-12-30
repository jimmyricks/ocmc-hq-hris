"""Cross-domain Overview dashboard API."""

import time

from fastapi import APIRouter, Depends, Query
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, get_rbac_service, get_row_scope_service
from app.api.schemas.envelope import DataResponse
from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.row_scope_service import RowScopeService
from app.application.services.dashboards.activity import (
    DailyActivityRead,
    get_daily_task_completions,
)
from app.application.services.dashboards.attention import (
    DashboardAttentionRead,
    DashboardAttentionService,
)
from app.application.services.notifications.socketio import (
    register_entity_change_listener,
)
from app.core.security import CurrentUser, require_authenticated_user

router = APIRouter(prefix="/dashboard")

_ATTENTION_TTL_SECONDS = 60.0
_attention_cache: dict[tuple[str, int], tuple[float, DashboardAttentionRead]] = {}
_activity_cache: dict[tuple[int, str], tuple[float, DailyActivityRead]] = {}

# Entity prefixes whose changes can shift the attention queues.
_ATTENTION_ENTITY_PREFIXES = (
    "task",
    "project",
    "payroll",
    "pay_run",
    "pay_profile",
    "user_task_rate",
    "attendance",
    "time_punch",
    "leave",
)


def _invalidate_attention_cache(entity: str, _event_type: str) -> None:
    if entity.startswith(_ATTENTION_ENTITY_PREFIXES):
        _attention_cache.clear()
        _activity_cache.clear()


register_entity_change_listener(_invalidate_attention_cache)

# Primary invalidation path: any ORM write to task, payroll, or attendance
# tables clears the cache, regardless of which endpoint performed the write.
_ATTENTION_MODULE_PREFIXES = (
    "app.modules.project_tasks",
    "app.modules.payroll",
    "app.modules.identity_hr",
)


def _flush_affects_attention(session) -> bool:
    for collection in (session.new, session.dirty, session.deleted):
        for instance in collection:
            if type(instance).__module__.startswith(_ATTENTION_MODULE_PREFIXES):
                return True
    return False


def _register_flush_invalidation() -> None:
    from sqlalchemy.orm import Session

    @event.listens_for(Session, "after_flush")
    def _clear_attention_on_write(session, _flush_context) -> None:
        if _flush_affects_attention(session):
            _attention_cache.clear()
            _activity_cache.clear()


_register_flush_invalidation()


@router.get("/attention", response_model=DataResponse[DashboardAttentionRead])
async def get_dashboard_attention(
    task_limit: int = Query(8, ge=1, le=50),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
    row_scope_service: RowScopeService = Depends(get_row_scope_service),
    rbac_service: RBACAppService = Depends(get_rbac_service),
):
    """Aggregate role-aware task and HR queues for the Overview dashboard."""
    service = DashboardAttentionService(
        db=db,
        current_user=current_user,
        row_scope_service=row_scope_service,
        rbac_service=rbac_service,
    )
    cache_key = (str(current_user.id), task_limit)
    cached = _attention_cache.get(cache_key)
    if cached and time.monotonic() - cached[0] < _ATTENTION_TTL_SECONDS:
        return DataResponse[DashboardAttentionRead](data=cached[1])
    data = await service.get_attention(task_limit=task_limit)
    if len(_attention_cache) > 500:
        _attention_cache.clear()
    _attention_cache[cache_key] = (time.monotonic(), data)
    return DataResponse[DashboardAttentionRead](data=data)


@router.get("/daily-activity", response_model=DataResponse[DailyActivityRead])
async def get_dashboard_daily_activity(
    days: int = Query(30, ge=1, le=400),
    timezone: str = Query("UTC", max_length=64),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    """Company-wide per-day count of tasks reaching a completed state."""
    cache_key = (days, timezone)
    cached = _activity_cache.get(cache_key)
    if cached and time.monotonic() - cached[0] < _ATTENTION_TTL_SECONDS:
        return DataResponse[DailyActivityRead](data=cached[1])
    data = await get_daily_task_completions(db, days=days, tz_name=timezone)
    if len(_activity_cache) > 500:
        _activity_cache.clear()
    _activity_cache[cache_key] = (time.monotonic(), data)
    return DataResponse[DailyActivityRead](data=data)
