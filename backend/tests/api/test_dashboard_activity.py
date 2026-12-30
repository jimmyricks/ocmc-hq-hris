"""Dashboard daily task-completion activity API tests."""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.framework.models.infrastructure import WorkflowLedger
from app.core.roles import RoleCode
from app.core.security import hash_password, open_session
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.modules.project_tasks.models import Project, Task, TaskType
from app.modules.workspaces.services import WorkspaceService

WORKSPACE_ID = "workspace-oc-clothing"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    await WorkspaceService.seed_defaults(db_session)
    await db_session.commit()


async def _user(db_session, role: RoleCode) -> User:
    suffix = uuid4().hex[:8]
    role_row = await db_session.scalar(select(Role).where(Role.code == role.value))
    user = User(
        id=str(uuid4()),
        username=f"activity-{suffix}",
        email=f"activity-{suffix}@example.com",
        full_name=f"Activity User {suffix}",
        hashed_password=hash_password("secret-password-123"),
        is_active=True,
        is_superuser=False,
    )
    user.roles.append(role_row)
    db_session.add(user)
    await db_session.flush()
    return user


async def _headers(db_session, user: User) -> dict[str, str]:
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}"}


async def _task(db_session) -> Task:
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    project = Project(
        id=str(uuid4()),
        name=f"Activity Project {uuid4().hex[:6]}",
        workspace_id=WORKSPACE_ID,
        manager_id=manager.id,
        status="active",
        project_type="general",
    )
    db_session.add(project)
    await db_session.flush()
    task_type = TaskType(
        id=str(uuid4()),
        name=f"Activity Task Type {uuid4().hex[:6]}",
        unit="per_task",
        requires_approval=True,
        submission_mode="link",
    )
    db_session.add(task_type)
    await db_session.flush()
    task = Task(
        id=str(uuid4()),
        workspace_id=WORKSPACE_ID,
        project_id=project.id,
        task_type_id=task_type.id,
        title=f"Activity Task {uuid4().hex[:6]}",
        status="approved",
        priority="medium",
    )
    db_session.add(task)
    await db_session.flush()
    return task


def _completion(task_id: str, when: datetime, previous: str | None = "for_review") -> WorkflowLedger:
    return WorkflowLedger(
        entity_type="task",
        record_id=task_id,
        previous_state=previous,
        next_state="approved",
        changed_at=when,
    )


@pytest.mark.asyncio
async def test_daily_activity_counts_completions_per_day(seeded, db_session, client):
    viewer = await _user(db_session, RoleCode.EMPLOYEE)
    today = datetime.utcnow().replace(hour=12, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)

    first = await _task(db_session)
    second = await _task(db_session)
    third = await _task(db_session)
    outside = await _task(db_session)

    db_session.add_all(
        [
            _completion(first.id, today),
            _completion(second.id, today),
            _completion(third.id, yesterday),
            _completion(outside.id, today - timedelta(days=40)),
            # approved -> closed must not count as a second completion
            WorkflowLedger(
                entity_type="task",
                record_id=first.id,
                previous_state="approved",
                next_state="closed",
                changed_at=today + timedelta(hours=1),
            ),
            # cancelled is not progress
            WorkflowLedger(
                entity_type="task",
                record_id=third.id,
                previous_state="in_progress",
                next_state="cancelled",
                changed_at=today,
            ),
            # non-task entities are ignored
            WorkflowLedger(
                entity_type="project",
                record_id=str(uuid4()),
                previous_state="draft",
                next_state="approved",
                changed_at=today,
            ),
        ]
    )
    await db_session.commit()

    response = await client.get(
        "/api/dashboard/daily-activity?days=30&timezone=UTC",
        headers=await _headers(db_session, viewer),
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["days"] == 30
    assert data["timezone"] == "UTC"
    assert len(data["items"]) == 30

    by_date = {item["date"]: item["count"] for item in data["items"]}
    assert by_date[today.date().isoformat()] == 2
    assert by_date[yesterday.date().isoformat()] == 1
    assert sum(by_date.values()) == 3


@pytest.mark.asyncio
async def test_daily_activity_rejects_unknown_timezone(seeded, db_session, client):
    viewer = await _user(db_session, RoleCode.EMPLOYEE)
    response = await client.get(
        "/api/dashboard/daily-activity?timezone=Not/AZone",
        headers=await _headers(db_session, viewer),
    )
    assert response.status_code == 400
