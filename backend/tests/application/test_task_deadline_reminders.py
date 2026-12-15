"""Deadline reminder job behavior."""

import asyncio
import json
from datetime import datetime, timedelta
from uuid import uuid4

import asyncpg
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.core.database import Base
from app.core.framework.models.auth import User
from app.modules.collaboration_audit.models import Notification
from app.modules.collaboration_audit.services import NotificationService
from app.modules.project_tasks.jobs import _deadline_window, send_task_deadline_reminders
from app.modules.project_tasks.models import Project, Task, TaskAssignment
from tests.conftest import TEST_DATABASE_URL


@pytest_asyncio.fixture(autouse=True)
async def _create_tables(db_engine):
    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


def job_session_maker(db_engine):
    return async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)


def test_deadline_window_uses_department_calendar_time():
    class Row:
        due_date = datetime(2026, 12, 16)

    reminder, deadline = _deadline_window(Row(), "Asia/Manila")
    assert reminder == datetime(2026, 12, 15, 1, 0)
    assert deadline == datetime(2026, 12, 15, 16, 0)


async def _deadline_fixture(db_session, due_date: datetime, *, status="in_progress"):
    user = User(
        id=f"user-{uuid4().hex[:10]}",
        username=f"worker-{uuid4().hex[:8]}",
        email=f"worker-{uuid4().hex[:8]}@example.com",
        full_name="Deadline Worker",
        hashed_password="not-used",
        is_active=True,
    )
    project = Project(
        id=f"project-{uuid4().hex[:10]}",
        workspace_id=None,
        name="Deadline Project",
        manager_id=user.id,
        status="active",
        created_by=user.id,
        last_modified_by=user.id,
    )
    task = Task(
        id=f"task-{uuid4().hex[:10]}",
        project_id=project.id,
        workspace_id=None,
        title="Deadline Task",
        status=status,
        due_date=due_date,
        created_by=user.id,
        last_modified_by=user.id,
    )
    db_session.add_all([user, project, task])
    await db_session.flush()
    assignment = TaskAssignment(
        id=f"assignment-{uuid4().hex[:10]}",
        task_id=task.id,
        user_id=user.id,
        assigned_by=user.id,
        assigned_at=datetime.utcnow(),
        is_active=True,
        status="active",
        created_by=user.id,
        last_modified_by=user.id,
    )
    db_session.add(assignment)
    await db_session.commit()
    return user, task, assignment


@pytest.mark.asyncio
async def test_deadline_reminder_is_sent_once_and_respects_dedupe(db_session, db_engine):
    run_at = datetime(2026, 12, 15, 9, 5)
    user, task, assignment = await _deadline_fixture(
        db_session,
        datetime(2026, 12, 16),
    )

    assert await send_task_deadline_reminders(now=run_at, session_maker=job_session_maker(db_engine)) == 1
    rows = list((await db_session.scalars(select(Notification))).all())
    assert len(rows) == 1
    assert rows[0].user_id == user.id
    assert rows[0].reference_entity == "task"
    assert rows[0].reference_id == task.id
    assert rows[0].type == "task_deadline_reminder"
    assert rows[0].dedupe_key == (
        f"task_deadline:{task.id}:{assignment.id}:2026-12-16"
    )
    assert "December 16, 2026" in rows[0].message

    assert await send_task_deadline_reminders(
        now=run_at + timedelta(minutes=5),
        session_maker=job_session_maker(db_engine),
    ) == 0
    count = len(list((await db_session.scalars(select(Notification))).all()))
    assert count == 1


@pytest.mark.asyncio
async def test_deadline_reminder_is_not_backfilled_after_the_deadline(db_session, db_engine):
    await _deadline_fixture(db_session, datetime(2026, 12, 16))
    assert await send_task_deadline_reminders(
        now=datetime(2026, 12, 16, 0, 1),
        session_maker=job_session_maker(db_engine),
    ) == 0
    assert list((await db_session.scalars(select(Notification))).all()) == []


@pytest.mark.asyncio
async def test_deadline_reminder_skips_finished_tasks(db_session, db_engine):
    await _deadline_fixture(db_session, datetime(2026, 12, 16), status="approved")
    assert await send_task_deadline_reminders(
        now=datetime(2026, 12, 15, 9, 5),
        session_maker=job_session_maker(db_engine),
    ) == 0
    assert list((await db_session.scalars(select(Notification))).all()) == []


@pytest.mark.asyncio
async def test_notification_signal_waits_for_commit_and_is_discarded_on_rollback(db_session):
    dsn = TEST_DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)
    connection = await asyncpg.connect(dsn)
    received: asyncio.Queue[str] = asyncio.Queue()

    def capture(_connection, _pid, _channel, payload):
        received.put_nowait(payload)

    await connection.add_listener("oc_notifications", capture)
    user_id = f"user-{uuid4().hex[:8]}"
    rollback_user = f"user-{uuid4().hex[:8]}"
    db_session.add_all([
        User(
            id=user_id,
            username=f"notify-{uuid4().hex[:8]}",
            email=f"notify-{uuid4().hex[:8]}@example.com",
            full_name="Notify User",
            hashed_password="not-used",
            is_active=True,
        ),
        User(
            id=rollback_user,
            username=f"rollback-{uuid4().hex[:8]}",
            email=f"rollback-{uuid4().hex[:8]}@example.com",
            full_name="Rollback User",
            hashed_password="not-used",
            is_active=True,
        ),
    ])
    await db_session.flush()
    try:
        await NotificationService.create_notification(
            db_session,
            user_id=user_id,
            reference_entity="task",
            reference_id=str(uuid4()),
            type="task_assigned",
            message="Uncommitted notification",
            actor_id="test",
        )
        await asyncio.sleep(0.1)
        assert received.empty()

        await db_session.commit()
        payload = json.loads(await asyncio.wait_for(received.get(), timeout=2))
        assert payload["u"] == user_id
        assert payload["e"] == "task"

        await NotificationService.create_notification(
            db_session,
            user_id=rollback_user,
            reference_entity="task",
            reference_id=str(uuid4()),
            type="task_assigned",
            message="Rolled back notification",
            actor_id="test",
        )
        await db_session.rollback()
        await asyncio.sleep(0.2)
        assert received.empty()
    finally:
        await connection.close()
