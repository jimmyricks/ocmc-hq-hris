"""API tests for task comment author metadata."""

from __future__ import annotations

import pytest
import pytest_asyncio


@pytest_asyncio.fixture(autouse=True)
async def _create_tables(db_engine):
    """Create tables for every test; non-SQLite databases are truncated by db_engine."""
    from app.core.database import Base

    async with db_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    from sqlalchemy.ext.asyncio import async_sessionmaker
    from app.modules.workspaces.services import WorkspaceService

    async with async_sessionmaker(db_engine, expire_on_commit=False)() as session:
        await WorkspaceService.seed_defaults(session)
    yield


@pytest_asyncio.fixture
async def admin_id(superuser_client, db_session):
    """Return the Administrator user's id and ensure workspace membership exists."""
    from uuid import uuid4

    from sqlalchemy import select

    from app.core.framework.models.auth import User
    from app.modules.workspaces.models import WorkspaceMembership

    from tests.conftest import ADMIN_USERNAME

    user_id = await db_session.scalar(select(User.id).where(User.username == ADMIN_USERNAME))
    assert user_id, "Administrator user not found"
    membership = await db_session.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == "workspace-oc-clothing",
            WorkspaceMembership.user_id == user_id,
        )
    )
    if not membership:
        db_session.add(
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-oc-clothing",
                user_id=user_id,
                membership_role="supervisor",
                is_home=True,
                is_active=True,
            )
        )
        await db_session.flush()
    return user_id


async def _create_project(client, admin_id, record_id_factory):
    resp = await client.post(
        "/api/project-tasks/projects",
        json={
            "name": f"Project-{record_id_factory('proj')}",
            "manager_id": admin_id,
            "workspace_id": "workspace-oc-clothing",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


async def _create_task_type(client, record_id_factory):
    resp = await client.post(
        "/api/project-tasks/task-types",
        json={
            "name": f"TaskType-{record_id_factory('tt')}",
            "unit": "per_task",
            "requires_approval": True,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


async def _create_task(client, project_id, task_type_id, record_id_factory):
    resp = await client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project_id,
            "task_type_id": task_type_id,
            "title": f"Task-{record_id_factory('task')}",
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


@pytest.mark.asyncio
async def test_comments_include_author_identity(
    superuser_client,
    db_session,
    admin_id,
    record_id_factory,
):
    """Comment responses carry enough author metadata for clients outside the directory."""
    from sqlalchemy import select

    from app.core.framework.models.auth import User
    from tests.conftest import ADMIN_USERNAME

    admin = await db_session.scalar(select(User).where(User.username == ADMIN_USERNAME))
    assert admin is not None
    admin.avatar_path = "avatars/test/avatar.png"
    await db_session.flush()

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    task = await _create_task(superuser_client, project["id"], task_type["id"], record_id_factory)

    create_resp = await superuser_client.post(
        f"/api/features/comments/task/{task['id']}",
        json={"body": "A comment from outside the project member directory."},
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()["data"]
    assert created["author_username"] == ADMIN_USERNAME
    assert created["author_name"] == "Administrator"
    assert created["author_avatar_url"] == "/uploads/avatars/test/avatar.png"

    list_resp = await superuser_client.get(f"/api/features/comments/task/{task['id']}")
    assert list_resp.status_code == 200, list_resp.text
    listed = list_resp.json()["data"]
    assert len(listed) == 1
    assert listed[0]["author_name"] == "Administrator"
    assert listed[0]["author_avatar_url"] == "/uploads/avatars/test/avatar.png"
