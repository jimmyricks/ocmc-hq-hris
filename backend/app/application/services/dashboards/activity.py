"""Daily company-wide task completion activity for the dashboard heatmap.

Counts distinct tasks that newly entered a completed state each day, derived
from the workflow ledger so every transition path (approvals, rollups, bulk
actions) is captured. Aggregate counts only — no record-level data is exposed.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError
from app.core.framework.models.infrastructure import WorkflowLedger

COMPLETED_TASK_STATES = ("approved", "closed")


class DailyActivityDay(BaseModel):
    """One calendar day and the number of tasks that reached a completed state."""

    date: str
    count: int


class DailyActivityRead(BaseModel):
    """Daily completion counts for a trailing window, one entry per day."""

    days: int
    timezone: str
    total: int
    items: list[DailyActivityDay]


async def get_daily_task_completions(
    db: AsyncSession,
    *,
    days: int = 30,
    tz_name: str = "UTC",
) -> DailyActivityRead:
    """Return per-day completed-task counts for the trailing ``days`` window.

    A task counts on the day it first transitioned into ``approved`` or
    ``closed`` within the window; later transitions between completed states
    (e.g. approved → closed) do not count again.
    """
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise BadRequestError(f"Unknown timezone: {tz_name}") from exc

    end_date = datetime.now(tz).date()
    start_date = end_date - timedelta(days=days - 1)
    window_start_utc = (
        datetime.combine(start_date, time.min, tzinfo=tz)
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    rows = (
        await db.execute(
            select(WorkflowLedger.record_id, WorkflowLedger.changed_at).where(
                WorkflowLedger.entity_type == "task",
                WorkflowLedger.next_state.in_(COMPLETED_TASK_STATES),
                or_(
                    WorkflowLedger.previous_state.is_(None),
                    WorkflowLedger.previous_state.notin_(COMPLETED_TASK_STATES),
                ),
                WorkflowLedger.changed_at >= window_start_utc,
            )
        )
    ).all()

    completions: dict[date, set[str]] = {}
    for record_id, changed_at in rows:
        if changed_at is None:
            continue
        local_date = changed_at.replace(tzinfo=timezone.utc).astimezone(tz).date()
        if start_date <= local_date <= end_date:
            completions.setdefault(local_date, set()).add(record_id)

    items = [
        DailyActivityDay(
            date=(start_date + timedelta(days=offset)).isoformat(),
            count=len(completions.get(start_date + timedelta(days=offset), ())),
        )
        for offset in range(days)
    ]
    return DailyActivityRead(
        days=days,
        timezone=tz_name,
        total=sum(day.count for day in items),
        items=items,
    )
