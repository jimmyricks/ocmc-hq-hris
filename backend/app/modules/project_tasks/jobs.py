"""Scheduled project-task notification jobs."""

from datetime import datetime, time, timedelta, timezone
import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.database import async_session_maker
from app.modules.collaboration_audit.services import NotificationService
from app.modules.project_tasks.models import Project, Task, TaskAssignment
from app.modules.workspaces.models import Workspace
from app.core.framework.models.auth import User

logger = logging.getLogger(__name__)

UNFINISHED_TASK_STATUSES = {"to_do", "in_progress", "for_review"}
REMINDER_HOUR = 9


def _deadline_window(task: Task, timezone_name: str) -> tuple[datetime, datetime] | None:
    """Return naive-UTC reminder and deadline instants for a date-only task."""
    if not task.due_date:
        return None
    try:
        zone = ZoneInfo(timezone_name or "UTC")
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("UTC")
    due_day = task.due_date.date()
    reminder_local = datetime.combine(due_day - timedelta(days=1), time(REMINDER_HOUR), tzinfo=zone)
    deadline_local = datetime.combine(due_day, time.min, tzinfo=zone)
    return (
        reminder_local.astimezone(timezone.utc).replace(tzinfo=None),
        deadline_local.astimezone(timezone.utc).replace(tzinfo=None),
    )


def _due_now(task: Task, timezone_name: str, now: datetime) -> bool:
    window = _deadline_window(task, timezone_name)
    return bool(window and window[0] <= now < window[1])


async def _load_candidate(
    db: AsyncSession,
    task_id: str,
    assignment_id: str,
) -> tuple[Task, TaskAssignment, str] | None:
    row = (
        await db.execute(
            select(Task, TaskAssignment, Workspace.timezone)
            .join(TaskAssignment, TaskAssignment.task_id == Task.id)
            .join(Project, Project.id == Task.project_id)
            .join(User, User.id == TaskAssignment.user_id)
            .outerjoin(Workspace, Workspace.id == Project.workspace_id)
            .where(
                Task.id == task_id,
                TaskAssignment.id == assignment_id,
                TaskAssignment.is_active.is_(True),
                User.is_active.is_(True),
                Task.status.in_(UNFINISHED_TASK_STATUSES),
                Task.due_date.is_not(None),
            )
            .with_for_update(of=[Task, TaskAssignment])
        )
    ).first()
    if not row:
        return None
    task, assignment, timezone_name = row
    return task, assignment, timezone_name or "UTC"


async def send_task_deadline_reminders(
    now: datetime | None = None,
    session_maker: async_sessionmaker[AsyncSession] | None = None,
) -> int:
    """Notify active assignees on the morning before a date-only task deadline."""
    now = now or datetime.utcnow()
    session_factory = session_maker or async_session_maker
    scan_start = now - timedelta(days=2)
    scan_end = now + timedelta(days=3)
    async with session_factory() as db:
        rows = (
            await db.execute(
                select(Task.id, TaskAssignment.id)
                .join(TaskAssignment, TaskAssignment.task_id == Task.id)
                .where(
                    TaskAssignment.is_active.is_(True),
                    Task.status.in_(UNFINISHED_TASK_STATUSES),
                    Task.due_date.is_not(None),
                    Task.due_date >= scan_start,
                    Task.due_date <= scan_end,
                )
            )
        ).all()

    sent = 0
    for task_id, assignment_id in rows:
        async with session_factory() as db:
            try:
                loaded = await _load_candidate(db, task_id, assignment_id)
                if not loaded:
                    continue
                task, assignment, timezone_name = loaded
                if not _due_now(task, timezone_name, now):
                    continue

                due = task.due_date.date()
                due_label = f"{due.strftime('%B')} {due.day}, {due.year}"
                dedupe_key = (
                    f"task_deadline:{task.id}:{assignment.id}:{task.due_date.date().isoformat()}"
                )
                await NotificationService.create_notification(
                    db,
                    user_id=assignment.user_id,
                    reference_entity="task",
                    reference_id=task.id,
                    type="task_deadline_reminder",
                    message=f"Reminder: {task.title} is due on {due_label}.",
                    actor_id="system",
                    dedupe_key=dedupe_key,
                )
                await db.commit()
                sent += 1
            except IntegrityError:
                await db.rollback()
            except Exception:
                await db.rollback()
                logger.exception(
                    "Task deadline reminder failed for task %s assignment %s",
                    task_id,
                    assignment_id,
                )
    return sent
