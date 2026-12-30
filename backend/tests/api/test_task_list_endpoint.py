"""Task list endpoint: response shape, constant query count, and role visibility.

Setup writes rows directly through the ORM. Only GET /api/project-tasks/tasks is called over HTTP.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.core.security import hash_password, open_session
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.modules.project_tasks.models import Project, Task, TaskAssignment, TaskType
from app.modules.project_tasks.schemas import TaskListItem, TaskListPage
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
    row = await db_session.scalar(select(Role).where(Role.code == role.value))
    user = User(id=str(uuid4()), username=f"l-{suffix}", email=f"l-{suffix}@example.com", full_name=f"User {suffix}",
                hashed_password=hash_password("secret-password-123"), is_active=True, is_superuser=False)
    user.roles.append(row)
    db_session.add(user)
    await db_session.flush()
    return user


async def _headers(db_session, user: User) -> dict[str, str]:
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}"}


async def _project(db_session, manager: User) -> Project:
    project = Project(id=str(uuid4()), name=f"P-{uuid4().hex[:6]}", workspace_id=WORKSPACE_ID,
                      manager_id=manager.id, status="active", project_type="general")
    db_session.add(project)
    await db_session.flush()
    return project


async def _task_type(db_session) -> TaskType:
    task_type = TaskType(id=str(uuid4()), name=f"T-{uuid4().hex[:6]}", unit="per_task",
                         requires_approval=True, submission_mode="link")
    db_session.add(task_type)
    await db_session.flush()
    return task_type


async def _task(
    db_session,
    project: Project,
    task_type: TaskType,
    assignee: User | None = None,
    status: str = "in_progress",
) -> Task:
    task = Task(id=str(uuid4()), workspace_id=WORKSPACE_ID, project_id=project.id, task_type_id=task_type.id,
                title=f"Task {uuid4().hex[:6]}", status=status, priority="medium")
    db_session.add(task)
    await db_session.flush()
    if assignee is not None:
        db_session.add(TaskAssignment(id=str(uuid4()), task_id=task.id, user_id=assignee.id, idx=0,
                                      is_active=True, status="active"))
        await db_session.flush()
    return task


async def _list(client, headers, **params):
    response = await client.get("/api/project-tasks/tasks", params={"page_size": 100, **params}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_list_items_match_the_task_list_item_schema(seeded, db_session, client):
    admin = await _user(db_session, RoleCode.ADMINISTRATOR)
    admin.is_superuser = True
    project = await _project(db_session, admin)
    task_type = await _task_type(db_session)
    assignee = await _user(db_session, RoleCode.EMPLOYEE)
    await _task(db_session, project, task_type, assignee)
    await db_session.commit()

    body = await _list(client, await _headers(db_session, admin))

    page = TaskListPage.model_validate(body)
    row = next(item for item in page.data if item.assignee_user_id == assignee.id)
    assert isinstance(row, TaskListItem)
    assert row.deliverable is not None
    assert row.deliverable.submission_mode == "link"
    assert row.deliverable.has_deliverable is False


@pytest.mark.asyncio
async def test_query_count_is_constant_for_5_and_50_tasks(seeded, db_session, client, query_counter):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    project = await _project(db_session, manager)
    task_type = await _task_type(db_session)
    headers = await _headers(db_session, manager)
    for _ in range(5):
        await _task(db_session, project, task_type, manager)
    await db_session.commit()

    before = len(query_counter)
    await _list(client, headers, project_id=project.id)
    five = len(query_counter) - before

    for _ in range(45):
        await _task(db_session, project, task_type, manager)
    await db_session.commit()

    before = len(query_counter)
    await _list(client, headers, project_id=project.id)
    fifty = len(query_counter) - before

    assert five == fifty


@pytest.mark.asyncio
async def test_canonical_state_filters_include_legacy_task_statuses(seeded, db_session, client):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    project = await _project(db_session, manager)
    task_type = await _task_type(db_session)
    legacy_rows = {
        status: await _task(
            db_session, project, task_type, manager, status=status
        )
        for status in (
            "draft",
            "draft_assigned",
            "pending",
            "needs_revision",
            "for_approval",
        )
    }
    await db_session.commit()

    headers = await _headers(db_session, manager)
    to_do = await _list(client, headers, states=["to_do"])
    in_progress = await _list(client, headers, states=["in_progress"])
    for_review = await _list(client, headers, states=["for_review"])

    assert {legacy_rows["draft"].id, legacy_rows["draft_assigned"].id} <= {
        row["id"] for row in to_do["data"]
    }
    assert {legacy_rows["pending"].id, legacy_rows["needs_revision"].id} <= {
        row["id"] for row in in_progress["data"]
    }
    assert legacy_rows["for_approval"].id in {
        row["id"] for row in for_review["data"]
    }


@pytest.mark.asyncio
async def test_employee_sees_only_tasks_assigned_to_them(seeded, db_session, client):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    employee = await _user(db_session, RoleCode.EMPLOYEE)
    project = await _project(db_session, manager)
    task_type = await _task_type(db_session)
    mine = await _task(db_session, project, task_type, employee)
    other = await _task(db_session, project, task_type, manager)
    await db_session.commit()

    body = await _list(client, await _headers(db_session, employee))

    ids = {item["id"] for item in body["data"]}
    assert mine.id in ids
    assert other.id not in ids


@pytest.mark.asyncio
async def test_project_manager_sees_tasks_of_projects_they_manage(seeded, db_session, client):
    manager = await _user(db_session, RoleCode.PROJECT_MANAGER)
    stranger = await _user(db_session, RoleCode.PROJECT_MANAGER)
    own = await _project(db_session, manager)
    foreign = await _project(db_session, stranger)
    task_type = await _task_type(db_session)
    own_task = await _task(db_session, own, task_type)
    foreign_task = await _task(db_session, foreign, task_type)
    await db_session.commit()

    body = await _list(client, await _headers(db_session, manager))

    ids = {item["id"] for item in body["data"]}
    assert own_task.id in ids
    assert foreign_task.id not in ids


@pytest.mark.asyncio
async def test_assignee_display_name_prefers_nickname_then_first_then_last(seeded, db_session, client):
    admin = await _user(db_session, RoleCode.ADMINISTRATOR)
    admin.is_superuser = True
    project = await _project(db_session, admin)
    task_type = await _task_type(db_session)

    async def named_assignee(**overrides) -> User:
        suffix = uuid4().hex[:8]
        user = User(
            id=str(uuid4()),
            username=f"n-{suffix}",
            email=f"n-{suffix}@example.com",
            full_name=overrides.get("full_name", f"Full {suffix}"),
            first_name=overrides.get("first_name"),
            last_name=overrides.get("last_name"),
            nickname=overrides.get("nickname"),
            hashed_password=hash_password("secret-password-123"),
            is_active=True,
            is_superuser=False,
        )
        db_session.add(user)
        await db_session.flush()
        return user

    with_nickname = await named_assignee(
        nickname="Nick", first_name="First", last_name="Last"
    )
    with_first = await named_assignee(first_name="First", last_name="Last")
    with_last = await named_assignee(last_name="Last")
    with_none = await named_assignee()

    tasks = {}
    for key, assignee in {
        "nickname": with_nickname,
        "first": with_first,
        "last": with_last,
        "none": with_none,
    }.items():
        tasks[key] = await _task(db_session, project, task_type, assignee)
    await db_session.commit()

    body = await _list(client, await _headers(db_session, admin), project_id=project.id)

    names = {row["id"]: row["assignee_name"] for row in body["data"]}
    assert names[tasks["nickname"].id] == "Nick"
    assert names[tasks["first"].id] == "First"
    assert names[tasks["last"].id] == "Last"
    assert names[tasks["none"].id] == with_none.full_name
