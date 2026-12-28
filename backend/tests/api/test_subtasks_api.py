"""API tests for album_ep subtasks and multi-assignee behavior."""

from __future__ import annotations

from uuid import uuid4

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


async def _make_user(db_session, username, role_code=None, full_name=None):
    from sqlalchemy import select

    from app.core.framework.models.auth import Role, User
    from app.core.seeds.permissions import seed_entity_permissions
    from app.core.seeds.roles import seed_roles

    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    role = None
    if role_code:
        role = await db_session.scalar(select(Role).where(Role.code == role_code.value))
        assert role, f"Role {role_code} not seeded"
    user = User(
        id=str(uuid4()),
        username=username,
        email=f"{username}@example.test",
        full_name=full_name or username.replace("-", " ").title(),
        hashed_password="unused",
        is_active=True,
    )
    if role is not None:
        user.roles.append(role)
    db_session.add(user)
    await db_session.flush()
    return user


async def _make_workspace_member(db_session, user, workspace_id="workspace-oc-clothing"):
    from app.modules.workspaces.models import WorkspaceMembership

    db_session.add(
        WorkspaceMembership(
            id=str(uuid4()),
            workspace_id=workspace_id,
            user_id=user.id,
            membership_role="member",
            is_home=True,
            is_active=True,
        )
    )
    await db_session.flush()


async def _make_project(db_session, manager_id, project_type="album_ep"):
    from app.modules.project_tasks.models import Project

    project = Project(
        id=f"project-{uuid4().hex[:12]}",
        workspace_id="workspace-oc-clothing",
        name=f"Project {uuid4().hex[:6]}",
        project_type=project_type,
        manager_id=manager_id,
        status="active",
    )
    db_session.add(project)
    await db_session.flush()
    return project


async def _make_project_member(db_session, project, user, role="member"):
    from app.modules.project_tasks.models import ProjectMember

    db_session.add(
        ProjectMember(
            id=str(uuid4()),
            project_id=project.id,
            user_id=user.id,
            role=role,
            is_active=True,
        )
    )
    await db_session.flush()


async def _make_task_type(db_session, name=None, project_type=None):
    from app.modules.project_tasks.models import TaskType

    task_type = TaskType(
        id=f"task-type-{uuid4().hex[:12]}",
        name=name or f"Type {uuid4().hex[:6]}",
        unit="per_task",
        requires_approval=True,
        project_type=project_type,
    )
    db_session.add(task_type)
    await db_session.flush()
    return task_type


async def _make_song_task(db_session, project, task_type):
    from app.modules.project_tasks.models import Task

    task = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        title=f"Song {uuid4().hex[:6]}",
        status="to_do",
    )
    db_session.add(task)
    await db_session.flush()
    return task


async def _auth_headers(db_session, user) -> dict[str, str]:
    from app.core.security import open_session

    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {
        "Authorization": f"Bearer {tokens.access_token}",
        "X-Workspace-ID": "workspace-oc-clothing",
    }


@pytest.mark.asyncio
async def test_create_and_list_subtasks_on_album_ep(superuser_client, db_session):
    """Positive: a subtask is created under an album_ep song and lists under it."""
    from app.core.roles import RoleCode

    member_one = await _make_user(db_session, "member-one", RoleCode.EMPLOYEE)
    member_two = await _make_user(db_session, "member-two", RoleCode.EMPLOYEE)
    for user in (member_one, member_two):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=member_one.id)
    await _make_project_member(db_session, project, member_one)
    await _make_project_member(db_session, project, member_two)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    create_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={
            "title": "Writing",
            "task_type_id": task_type.id,
            "assignee_ids": [member_one.id, member_two.id],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()["data"]
    assert created["parent_task_id"] == song.id
    assert created["project_id"] == project.id
    assert {a["user_id"] for a in created["assignees"]} == {member_one.id, member_two.id}

    list_resp = await superuser_client.get(f"/api/project-tasks/tasks/{song.id}/subtasks")
    assert list_resp.status_code == 200, list_resp.text
    rows = list_resp.json()["data"]
    assert len(rows) == 1
    assert rows[0]["id"] == created["id"]
    assert rows[0]["task_type_name"] == task_type.name
    assert len(rows[0]["assignees"]) == 2


@pytest.mark.asyncio
async def test_create_subtask_rejected_on_non_album_ep_project(superuser_client, db_session):
    """Negative: a General project task rejects subtask creation with a client error."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "general-manager", RoleCode.EMPLOYEE)
    project = await _make_project(db_session, manager_id=manager.id, project_type="general")
    task_type = await _make_task_type(db_session)
    task = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task.id}/subtasks",
        json={"title": "Writing", "task_type_id": task_type.id},
    )
    assert response.status_code == 400, response.text
    assert "Album / EP" in response.json()["message"]


@pytest.mark.asyncio
async def test_multi_assignee_subtask_visible_in_both_task_lists(client, superuser_client, db_session):
    """Two assignees on one subtask each see it in their own task list."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-user", RoleCode.PROJECT_MANAGER)
    artist = await _make_user(db_session, "artist-user", RoleCode.EMPLOYEE)
    engineer = await _make_user(db_session, "engineer-user", RoleCode.EMPLOYEE)
    for user in (manager, artist, engineer):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    await _make_project_member(db_session, project, artist)
    await _make_project_member(db_session, project, engineer)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    create_resp = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={
            "title": "Recording",
            "task_type_id": task_type.id,
            "assignee_ids": [artist.id, engineer.id],
        },
        headers=await _auth_headers(db_session, manager),
    )
    assert create_resp.status_code == 201, create_resp.text
    subtask_id = create_resp.json()["data"]["id"]
    assert len(create_resp.json()["data"]["assignees"]) == 2

    for user in (artist, engineer):
        my_tasks = await client.get(
            "/api/project-tasks/my-tasks",
            headers=await _auth_headers(db_session, user),
        )
        assert my_tasks.status_code == 200, my_tasks.text
        ids = [row["id"] for row in my_tasks.json()["data"]]
        assert subtask_id in ids, f"{user.username} does not see the subtask"


@pytest.mark.asyncio
async def test_non_member_assignee_refused(superuser_client, db_session):
    """Negative: assigning a user who is not a project member is refused."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-two", RoleCode.PROJECT_MANAGER)
    outsider = await _make_user(db_session, "outsider-user", RoleCode.EMPLOYEE)
    await _make_workspace_member(db_session, outsider)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={
            "title": "Writing",
            "task_type_id": task_type.id,
            "assignee_ids": [outsider.id],
        },
    )
    assert response.status_code == 400, response.text
    assert "member" in response.json()["message"].lower()


@pytest.mark.asyncio
async def test_employee_without_management_rights_cannot_change_assignments(client, db_session):
    """Negative: a plain project member cannot change subtask assignments.

    Control: a project member with the manager role can.
    """
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import Task

    manager = await _make_user(db_session, "pm-three", RoleCode.PROJECT_MANAGER)
    employee = await _make_user(db_session, "plain-member", RoleCode.EMPLOYEE)
    artist = await _make_user(db_session, "artist-two", RoleCode.EMPLOYEE)
    for user in (manager, employee, artist):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    await _make_project_member(db_session, project, employee)
    await _make_project_member(db_session, project, artist)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    subtask = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        parent_task_id=song.id,
        title="Writing",
        status="to_do",
    )
    db_session.add(subtask)
    await db_session.commit()

    denied = await client.patch(
        f"/api/project-tasks/subtasks/{subtask.id}",
        json={"assignee_ids": [artist.id]},
        headers=await _auth_headers(db_session, employee),
    )
    assert denied.status_code == 403, denied.text

    denied_create = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={
            "title": "Arrangement",
            "task_type_id": task_type.id,
            "assignee_ids": [artist.id],
        },
        headers=await _auth_headers(db_session, employee),
    )
    assert denied_create.status_code == 403, denied_create.text

    # Subtasks are defined by project managers even when no assignee is set.
    denied_unassigned_create = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={"title": "Arrangement", "task_type_id": task_type.id},
        headers=await _auth_headers(db_session, employee),
    )
    assert denied_unassigned_create.status_code == 403, denied_unassigned_create.text

    # The legacy single-assign endpoint must not collapse a multi-assignee subtask.
    denied_single_assign = await client.post(
        f"/api/project-tasks/tasks/{subtask.id}/assign",
        json={"user_id": artist.id},
        headers=await _auth_headers(db_session, manager),
    )
    assert denied_single_assign.status_code == 400, denied_single_assign.text
    assert "subtask" in denied_single_assign.json()["message"].lower()

    allowed = await client.patch(
        f"/api/project-tasks/subtasks/{subtask.id}",
        json={"assignee_ids": [artist.id]},
        headers=await _auth_headers(db_session, manager),
    )
    assert allowed.status_code == 200, allowed.text
    assert [a["user_id"] for a in allowed.json()["data"]["assignees"]] == [artist.id]

    # Replacing the assignee set deactivates removed assignees.
    replaced = await client.patch(
        f"/api/project-tasks/subtasks/{subtask.id}",
        json={"assignee_ids": [manager.id]},
        headers=await _auth_headers(db_session, manager),
    )
    assert replaced.status_code == 200, replaced.text
    assert [a["user_id"] for a in replaced.json()["data"]["assignees"]] == [manager.id]


@pytest.mark.asyncio
async def test_to_do_subtask_is_active_in_assignee_task_list(client, db_session):
    """A to_do subtask remains visible in My Tasks even if a workflow keeps that initial state."""
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import Task, TaskAssignment

    manager = await _make_user(db_session, "pm-todo", RoleCode.PROJECT_MANAGER)
    artist = await _make_user(db_session, "artist-todo", RoleCode.EMPLOYEE)
    for user in (manager, artist):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    await _make_project_member(db_session, project, artist)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    subtask = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        parent_task_id=song.id,
        title="Writing",
        status="to_do",
    )
    db_session.add(subtask)
    await db_session.flush()
    db_session.add(
        TaskAssignment(
            id=str(uuid4()),
            task_id=subtask.id,
            user_id=artist.id,
            idx=1,
            assigned_by=manager.id,
            is_active=True,
            status="active",
        )
    )
    await db_session.commit()

    response = await client.get(
        "/api/project-tasks/my-tasks",
        headers=await _auth_headers(db_session, artist),
    )
    assert response.status_code == 200, response.text
    assert subtask.id in [row["id"] for row in response.json()["data"]]


@pytest.mark.asyncio
async def test_quick_add_subtasks_creates_four_in_order_idempotently(client, db_session):
    """Stretch: quick-add creates Writing, Arrangement, Recording, Mixing and
    mastering in order, and a second run creates no duplicates."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-four", RoleCode.PROJECT_MANAGER)
    await _make_workspace_member(db_session, manager)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    await db_session.commit()
    headers = await _auth_headers(db_session, manager)

    first = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks/quick-add", headers=headers
    )
    assert first.status_code == 200, first.text
    rows = first.json()["data"]
    assert [row["title"] for row in rows] == [
        "Writing",
        "Arrangement",
        "Recording",
        "Mixing and mastering",
    ]
    assert all(row["parent_task_id"] == song.id for row in rows)
    # Subtask names match their task types.
    assert [row["task_type_name"] for row in rows] == [
        "Writing",
        "Arrangement",
        "Recording",
        "Mixing and mastering",
    ]

    second = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks/quick-add", headers=headers
    )
    assert second.status_code == 200, second.text
    rows_second = second.json()["data"]
    assert len(rows_second) == 4
    assert [row["id"] for row in rows_second] == [row["id"] for row in rows]

    listing = await client.get(
        f"/api/project-tasks/tasks/{song.id}/subtasks", headers=headers
    )
    assert len(listing.json()["data"]) == 4


@pytest.mark.asyncio
async def test_quick_add_reuses_existing_task_types(client, db_session):
    """Quick-add reuses existing task types by name instead of duplicating them."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-five", RoleCode.PROJECT_MANAGER)
    await _make_workspace_member(db_session, manager)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    existing_type = await _make_task_type(db_session, name="Writing")
    song_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, song_type)
    await db_session.commit()
    headers = await _auth_headers(db_session, manager)

    response = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks/quick-add", headers=headers
    )
    assert response.status_code == 200, response.text
    rows = response.json()["data"]
    writing = next(row for row in rows if row["title"] == "Writing")
    assert writing["task_type_id"] == existing_type.id


@pytest.mark.asyncio
async def test_quick_add_prefers_reusable_scopes_for_duplicate_type_names(client, db_session):
    """Quick-add does not reuse a same-named type scoped to another project type."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-scope-pref", RoleCode.PROJECT_MANAGER)
    await _make_workspace_member(db_session, manager)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    general_writing = await _make_task_type(db_session, name="Writing", project_type="general")
    shared_arrangement = await _make_task_type(db_session, name="Arrangement")
    album_recording = await _make_task_type(db_session, name="Recording", project_type="album_ep")
    song_type = await _make_task_type(db_session, project_type="album_ep")
    song = await _make_song_task(db_session, project, song_type)
    await db_session.commit()
    headers = await _auth_headers(db_session, manager)

    response = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks/quick-add", headers=headers
    )
    assert response.status_code == 200, response.text
    rows = {row["title"]: row for row in response.json()["data"]}
    assert rows["Writing"]["task_type_id"] != general_writing.id
    assert rows["Arrangement"]["task_type_id"] == shared_arrangement.id
    assert rows["Recording"]["task_type_id"] == album_recording.id


@pytest.mark.asyncio
async def test_quick_add_rejected_on_non_album_ep(superuser_client, db_session):
    """Negative: quick-add on a General project task is a client error."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-six", RoleCode.EMPLOYEE)
    project = await _make_project(db_session, manager_id=manager.id, project_type="event")
    task_type = await _make_task_type(db_session)
    task = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{task.id}/subtasks/quick-add"
    )
    assert response.status_code == 400, response.text


@pytest.mark.asyncio
async def test_cannot_create_subtask_under_a_subtask(superuser_client, db_session):
    """Subtasks are one level deep: a subtask cannot parent another subtask."""
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import Task

    manager = await _make_user(db_session, "pm-seven", RoleCode.EMPLOYEE)
    project = await _make_project(db_session, manager_id=manager.id)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    subtask = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        parent_task_id=song.id,
        title="Writing",
        status="to_do",
    )
    db_session.add(subtask)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{subtask.id}/subtasks",
        json={"title": "Nested", "task_type_id": task_type.id},
    )
    assert response.status_code == 400, response.text

@pytest.mark.asyncio
async def test_delete_song_with_subtasks_has_clear_error(superuser_client, db_session):
    """A song with subtasks is blocked with an accurate conflict message."""
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import Task

    manager = await _make_user(db_session, "pm-delete", RoleCode.EMPLOYEE)
    project = await _make_project(db_session, manager_id=manager.id)
    task_type = await _make_task_type(db_session)
    song = await _make_song_task(db_session, project, task_type)
    subtask = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        parent_task_id=song.id,
        title="Writing",
        status="to_do",
    )
    db_session.add(subtask)
    await db_session.commit()

    blocked = await superuser_client.delete(f"/api/project-tasks/tasks/{song.id}")
    assert blocked.status_code == 409, blocked.text
    assert "subtasks" in blocked.json()["message"]

    removed = await superuser_client.delete(f"/api/project-tasks/tasks/{subtask.id}")
    assert removed.status_code == 204, removed.text
    deleted = await superuser_client.delete(f"/api/project-tasks/tasks/{song.id}")
    assert deleted.status_code == 204, deleted.text


# ---------------------------------------------------------------------------
# Song approval rollup (subtask reviews drive the parent song status)
# ---------------------------------------------------------------------------


async def _make_rate(db_session, task_type, user, rate="100.00"):
    from decimal import Decimal

    from app.modules.payroll.models import UserTaskRate

    db_session.add(
        UserTaskRate(
            id=str(uuid4()),
            task_type_id=task_type.id,
            user_id=user.id,
            rate=Decimal(rate),
            is_assigned=True,
        )
    )
    await db_session.flush()


async def _song_with_subtasks(client, db_session, subtask_count=2, name_suffix=None):
    """A song with ``subtask_count`` subtasks, each assigned to one artist.

    Returns (manager, artist, project, task_type, song, subtasks, manager_headers).
    """
    from app.core.roles import RoleCode

    suffix = name_suffix or uuid4().hex[:6]
    manager = await _make_user(db_session, f"pm-rollup-{suffix}", RoleCode.PROJECT_MANAGER)
    artist = await _make_user(db_session, f"artist-rollup-{suffix}", RoleCode.EMPLOYEE)
    for user in (manager, artist):
        await _make_workspace_member(db_session, user)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    await _make_project_member(db_session, project, artist)
    task_type = await _make_task_type(db_session)
    await _make_rate(db_session, task_type, artist)
    song = await _make_song_task(db_session, project, task_type)
    await db_session.commit()
    manager_headers = await _auth_headers(db_session, manager)
    subtasks = []
    for index in range(subtask_count):
        response = await client.post(
            f"/api/project-tasks/tasks/{song.id}/subtasks",
            json={
                "title": f"Subtask {index}",
                "task_type_id": task_type.id,
                "assignee_ids": [artist.id],
            },
            headers=manager_headers,
        )
        assert response.status_code == 201, response.text
        subtasks.append(response.json()["data"])
    return manager, artist, project, task_type, song, subtasks, manager_headers


async def _submit_subtask(client, db_session, subtask_id, artist):
    """Submit work on one subtask as its assignee; return the submission id."""
    from sqlalchemy import select

    from app.modules.project_tasks.models import TaskAssignment

    assignment = await db_session.scalar(
        select(TaskAssignment).where(
            TaskAssignment.task_id == subtask_id,
            TaskAssignment.is_active.is_(True),
        )
    )
    assert assignment, "subtask has no active assignment"
    response = await client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment.id,
            "external_link": "https://example.com/subtask-demo",
        },
        headers=await _auth_headers(db_session, artist),
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]["id"]


async def _review_subtask(client, submission_id, decision, headers, remarks=None):
    return await client.post(
        f"/api/project-tasks/submissions/{submission_id}/approve",
        json={"decision": decision, "remarks": remarks},
        headers=headers,
    )


async def _song_status(superuser_client, song_id):
    response = await superuser_client.get(f"/api/project-tasks/tasks/{song_id}")
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.mark.asyncio
async def test_partial_subtask_approvals_keep_song_in_progress(
    client, superuser_client, db_session
):
    """Approving one of two subtasks leaves the song in progress."""
    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=2, name_suffix="partial"
    )

    submission_id = await _submit_subtask(client, db_session, subtasks[0]["id"], artist)
    approval = await _review_subtask(client, submission_id, "approved", manager_headers)
    assert approval.status_code == 200, approval.text

    song_data = await _song_status(superuser_client, song.id)
    assert song_data["status"] == "in_progress"
    assert song_data["subtask_count"] == 2


@pytest.mark.asyncio
async def test_final_subtask_approval_makes_song_approved(
    client, superuser_client, db_session
):
    """The song moves to approved when the last subtask is approved."""
    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=2, name_suffix="final"
    )

    for subtask in subtasks:
        submission_id = await _submit_subtask(client, db_session, subtask["id"], artist)
        approval = await _review_subtask(client, submission_id, "approved", manager_headers)
        assert approval.status_code == 200, approval.text

    song_data = await _song_status(superuser_client, song.id)
    assert song_data["status"] == "approved"

    # The rollup never credits separate pay on the parent song.
    from sqlalchemy import select

    from app.modules.collaboration_audit.models import Ledger
    from app.modules.project_tasks.models import Task

    parent_row = await db_session.scalar(select(Task).where(Task.id == song.id))
    assert parent_row.pay_amount is None
    assert parent_row.approved_by is not None
    assert parent_row.approved_at is not None
    parent_credits = await db_session.scalars(
        select(Ledger).where(
            Ledger.reference_entity == "task",
            Ledger.reference_id == song.id,
        )
    )
    assert list(parent_credits.all()) == []


@pytest.mark.asyncio
async def test_rejection_after_full_approval_returns_song_to_in_progress(
    client, superuser_client, db_session
):
    """An approved subtask can be sent back before payroll lock.

    The song returns to in progress, the subtask keeps the rejection note and
    decision, the approved pay snapshot stays immutable, and a compensating
    credit_reversal ledger entry offsets the original credit.
    """
    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=2, name_suffix="reversal"
    )

    submission_ids = []
    for subtask in subtasks:
        submission_id = await _submit_subtask(client, db_session, subtask["id"], artist)
        approval = await _review_subtask(client, submission_id, "approved", manager_headers)
        assert approval.status_code == 200, approval.text
        submission_ids.append(submission_id)
    assert (await _song_status(superuser_client, song.id))["status"] == "approved"

    rejection = await _review_subtask(
        client,
        submission_ids[0],
        "rejected",
        manager_headers,
        remarks="Vocals are off pitch in the chorus",
    )
    assert rejection.status_code == 200, rejection.text

    song_data = await _song_status(superuser_client, song.id)
    assert song_data["status"] == "in_progress"

    # The rejected subtask exposes the latest review decision and note.
    listing = await superuser_client.get(f"/api/project-tasks/tasks/{song.id}/subtasks")
    assert listing.status_code == 200, listing.text
    rows = {row["id"]: row for row in listing.json()["data"]}
    rejected_subtask = rows[subtasks[0]["id"]]
    assert rejected_subtask["latest_review_decision"] == "rejected"
    assert rejected_subtask["latest_review_note"] == "Vocals are off pitch in the chorus"
    assert rejected_subtask["status"] == "in_progress"
    other_subtask = rows[subtasks[1]["id"]]
    assert other_subtask["latest_review_decision"] == "approved"

    # The approved snapshot is immutable; the task's approval fields are cleared.
    from decimal import Decimal

    from sqlalchemy import select

    from app.modules.collaboration_audit.models import Ledger
    from app.modules.project_tasks.models import Task, TaskSubmission

    submission_row = await db_session.scalar(
        select(TaskSubmission).where(TaskSubmission.id == submission_ids[0])
    )
    assert submission_row.approved_amount == Decimal("100.00")
    subtask_row = await db_session.scalar(select(Task).where(Task.id == subtasks[0]["id"]))
    assert subtask_row.pay_amount is None
    assert subtask_row.approved_by is None
    assert subtask_row.approved_at is None

    # A compensating negative entry reverses the original credit.
    ledger_rows = list(
        (
            await db_session.scalars(
                select(Ledger).where(Ledger.reference_id == submission_ids[0])
            )
        ).all()
    )
    by_type = {}
    for row in ledger_rows:
        by_type.setdefault(row.entry_type, Decimal("0"))
        by_type[row.entry_type] += Decimal(str(row.amount))
    assert by_type.get("credit") == Decimal("100.00")
    assert by_type.get("credit_reversal") == Decimal("-100.00")


@pytest.mark.asyncio
async def test_submit_on_song_with_subtasks_refused(client, superuser_client, db_session):
    """A song with subtasks cannot receive direct submissions."""
    from sqlalchemy import select

    from app.modules.project_tasks.models import TaskAssignment

    manager, artist, project, task_type, song, subtasks, _ = await _song_with_subtasks(
        client, db_session, subtask_count=1, name_suffix="submitref"
    )
    # A direct assignment on the song itself (bypassing the subtask path).
    db_session.add(
        TaskAssignment(
            id=str(uuid4()),
            task_id=song.id,
            user_id=artist.id,
            idx=99,
            assigned_by=manager.id,
            is_active=True,
            status="active",
        )
    )
    song.status = "in_progress"
    await db_session.commit()
    assignment = await db_session.scalar(
        select(TaskAssignment).where(TaskAssignment.task_id == song.id)
    )

    response = await client.post(
        "/api/project-tasks/submissions",
        json={
            "task_assignment_id": assignment.id,
            "external_link": "https://example.com/direct-song",
        },
        headers=await _auth_headers(db_session, artist),
    )
    assert response.status_code == 400, response.text
    assert "subtask" in response.json()["message"].lower()


@pytest.mark.asyncio
async def test_approve_on_song_with_subtasks_refused(client, superuser_client, db_session):
    """A song with subtasks cannot be approved directly."""
    from app.modules.project_tasks.models import TaskAssignment, TaskSubmission

    manager, artist, project, task_type, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=1, name_suffix="appref"
    )
    assignment = TaskAssignment(
        id=str(uuid4()),
        task_id=song.id,
        user_id=artist.id,
        idx=99,
        assigned_by=manager.id,
        is_active=True,
        status="active",
    )
    db_session.add(assignment)
    await db_session.flush()
    submission = TaskSubmission(
        id=str(uuid4()),
        task_assignment_id=assignment.id,
        version=1,
        status="submitted",
        submitted_by=artist.id,
        external_link="https://example.com/direct-song",
    )
    db_session.add(submission)
    await db_session.commit()

    response = await _review_subtask(
        client, submission.id, "approved", manager_headers
    )
    assert response.status_code == 400, response.text
    assert "subtask" in response.json()["message"].lower()


@pytest.mark.asyncio
async def test_outside_reviewer_cannot_approve_subtask(client, superuser_client, db_session):
    """A reviewer who is not a project manager on the project is refused."""
    from app.core.roles import RoleCode

    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=1, name_suffix="outsiderev"
    )
    outsider = await _make_user(db_session, "outside-reviewer", RoleCode.EMPLOYEE)
    await _make_workspace_member(db_session, outsider)
    await db_session.commit()

    submission_id = await _submit_subtask(client, db_session, subtasks[0]["id"], artist)
    response = await _review_subtask(
        client,
        submission_id,
        "approved",
        await _auth_headers(db_session, outsider),
    )
    assert response.status_code == 403, response.text


@pytest.mark.asyncio
async def test_subtask_reversal_works_with_canonical_workflow_seeded(
    client, superuser_client, db_session
):
    """Regression: with the canonical task workflow present, an approved subtask
    can still be sent back before payroll lock.

    The canonical lifecycle has no user 'revise' transition out of approved
    (only the system close), so the reversal must use the direct fallback path
    while still writing the approval row, the compensating ledger entry, and
    the parent rollup in one transaction.
    """
    from decimal import Decimal

    from sqlalchemy import select

    from app.core.seeds.workflows import seed_workflows
    from app.modules.collaboration_audit.models import Ledger
    from app.modules.project_tasks.models import Task

    await seed_workflows(db_session)
    await db_session.commit()

    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=2, name_suffix="canonical"
    )
    # Move both subtasks to in progress (what the Start transition would do).
    for subtask in subtasks:
        subtask_row = await db_session.scalar(select(Task).where(Task.id == subtask["id"]))
        subtask_row.status = "in_progress"
    await db_session.commit()

    submission_ids = []
    for subtask in subtasks:
        submission_id = await _submit_subtask(client, db_session, subtask["id"], artist)
        approval = await _review_subtask(client, submission_id, "approved", manager_headers)
        assert approval.status_code == 200, approval.text
        submission_ids.append(submission_id)
    assert (await _song_status(superuser_client, song.id))["status"] == "approved"

    # The approved state has no user revise transition, yet the reversal works.
    rejection = await _review_subtask(
        client,
        submission_ids[0],
        "rejected",
        manager_headers,
        remarks="Redo the bridge vocals",
    )
    assert rejection.status_code == 200, rejection.text
    assert rejection.json()["data"]["decision"] == "rejected"

    song_data = await _song_status(superuser_client, song.id)
    assert song_data["status"] == "in_progress"
    subtask_row = await db_session.scalar(select(Task).where(Task.id == subtasks[0]["id"]))
    assert subtask_row.status == "in_progress"
    assert subtask_row.approved_by is None

    reversals = list(
        (
            await db_session.scalars(
                select(Ledger).where(
                    Ledger.reference_id == submission_ids[0],
                    Ledger.entry_type == "credit_reversal",
                )
            )
        ).all()
    )
    assert len(reversals) == 1
    assert Decimal(str(reversals[0].amount)) == Decimal("-100.00")

    # The subtask exposes the rejection decision and note.
    listing = await superuser_client.get(f"/api/project-tasks/tasks/{song.id}/subtasks")
    rows = {row["id"]: row for row in listing.json()["data"]}
    assert rows[subtasks[0]["id"]]["latest_review_decision"] == "rejected"
    assert rows[subtasks[0]["id"]]["latest_review_note"] == "Redo the bridge vocals"


@pytest.mark.asyncio
async def test_activity_history_includes_rollup_attribution(
    client, superuser_client, db_session
):
    """The song's workflow activity records which subtask triggered the rollup."""
    _, artist, _, _, song, subtasks, manager_headers = await _song_with_subtasks(
        client, db_session, subtask_count=1, name_suffix="attrib"
    )

    submission_id = await _submit_subtask(client, db_session, subtasks[0]["id"], artist)
    approval = await _review_subtask(client, submission_id, "approved", manager_headers)
    assert approval.status_code == 200, approval.text
    assert (await _song_status(superuser_client, song.id))["status"] == "approved"

    activity = await superuser_client.get(f"/api/project-tasks/tasks/{song.id}/activity")
    assert activity.status_code == 200, activity.text
    entries = activity.json()["data"]["entries"]
    rollup_entries = [
        entry
        for entry in entries
        if entry.get("triggered_by_entity_type") == "task"
        and entry.get("triggered_by_record_id") == subtasks[0]["id"]
    ]
    assert rollup_entries, f"no rollup-attributed entries in {entries}"
    assert any(entry["next_state"] == "approved" for entry in rollup_entries)



@pytest.mark.asyncio
async def test_project_scoped_task_type_create_and_update_validation(superuser_client, db_session):
    """Scoped task types are accepted only on matching project types."""
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import Task

    manager = await _make_user(db_session, "pm-scope", RoleCode.PROJECT_MANAGER)
    general_project = await _make_project(db_session, manager_id=manager.id, project_type="general")
    album_project = await _make_project(db_session, manager_id=manager.id, project_type="album_ep")
    album_type = await _make_task_type(db_session, name="Scoped Recording", project_type="album_ep")
    shared_type = await _make_task_type(db_session, name="Shared Poster", project_type=None)
    await db_session.commit()

    mismatch = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": general_project.id,
            "task_type_id": album_type.id,
            "title": "Wrong scope",
        },
    )
    assert mismatch.status_code == 400
    assert "only available for Album / EP projects" in mismatch.text

    match = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": album_project.id,
            "task_type_id": album_type.id,
            "title": "Right scope",
        },
    )
    assert match.status_code == 200, match.text

    shared = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": general_project.id,
            "task_type_id": shared_type.id,
            "title": "Shared scope",
        },
    )
    assert shared.status_code == 200, shared.text

    task = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=general_project.id,
        workspace_id=general_project.workspace_id,
        task_type_id=shared_type.id,
        title="Existing shared task",
        status="to_do",
    )
    db_session.add(task)
    await db_session.flush()
    await db_session.commit()

    invalid_update = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task.id}",
        json={"task_type_id": album_type.id},
    )
    assert invalid_update.status_code == 400
    assert "only available for Album / EP projects" in invalid_update.text

    unchanged_update = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task.id}",
        json={"task_type_id": shared_type.id, "title": "Existing shared task renamed"},
    )
    assert unchanged_update.status_code == 200, unchanged_update.text

    filtered = await superuser_client.get(
        "/api/project-tasks/tasks",
        params={"project_id": album_project.id, "task_type_ids": [album_type.id]},
    )
    assert filtered.status_code == 200, filtered.text
    assert [row["id"] for row in filtered.json()["data"]] == [match.json()["data"]["id"]]

    unfiltered = await superuser_client.get(
        "/api/project-tasks/tasks",
        params={"project_id": album_project.id, "task_type_ids": [shared_type.id]},
    )
    assert unfiltered.status_code == 200, unfiltered.text
    assert unfiltered.json()["data"] == []


@pytest.mark.asyncio
async def test_subtask_create_rejects_task_type_scoped_to_another_project_type(superuser_client, db_session):
    """The subtask endpoint uses the same project-type task-type validation."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-subtask-scope", RoleCode.PROJECT_MANAGER)
    project = await _make_project(db_session, manager_id=manager.id, project_type="album_ep")
    song_type = await _make_task_type(db_session, project_type="album_ep")
    general_type = await _make_task_type(db_session, name="General-only type", project_type="general")
    song = await _make_song_task(db_session, project, song_type)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks",
        json={"title": "Wrong scope", "task_type_id": general_type.id, "assignee_ids": []},
    )
    assert response.status_code == 400
    assert "only available for General projects" in response.text


@pytest.mark.asyncio
async def test_quick_add_created_task_types_are_album_ep_scoped(client, db_session):
    """New canonical subtask types do not appear as general-project task types."""
    from sqlalchemy import select
    from app.core.roles import RoleCode
    from app.modules.project_tasks.models import TaskType

    manager = await _make_user(db_session, "pm-type-scope", RoleCode.PROJECT_MANAGER)
    await _make_workspace_member(db_session, manager)
    project = await _make_project(db_session, manager_id=manager.id)
    await _make_project_member(db_session, project, manager, role="manager")
    song_type = await _make_task_type(db_session, project_type="album_ep")
    song = await _make_song_task(db_session, project, song_type)
    await db_session.commit()
    headers = await _auth_headers(db_session, manager)

    response = await client.post(
        f"/api/project-tasks/tasks/{song.id}/subtasks/quick-add", headers=headers
    )
    assert response.status_code == 200, response.text
    rows = list((await db_session.scalars(
        select(TaskType).where(TaskType.name.in_([
            "Writing", "Arrangement", "Recording", "Mixing and mastering",
        ]))
    )).all())
    assert rows
    assert {row.project_type for row in rows} == {"album_ep"}


@pytest.mark.asyncio
async def test_project_type_cannot_change_after_tasks_exist(superuser_client, db_session):
    """Changing a non-empty project's type would strand existing task-type scopes."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-type-lock", RoleCode.PROJECT_MANAGER)
    project = await _make_project(db_session, manager_id=manager.id, project_type="general")
    await db_session.commit()

    empty_change = await superuser_client.patch(
        f"/api/project-tasks/projects/{project.id}",
        json={"project_type": "album_ep"},
    )
    assert empty_change.status_code == 200, empty_change.text

    task_type = await _make_task_type(db_session, project_type="album_ep")
    task = await _make_song_task(db_session, project, task_type)
    await db_session.commit()

    locked_change = await superuser_client.patch(
        f"/api/project-tasks/projects/{project.id}",
        json={"project_type": "event"},
    )
    assert locked_change.status_code == 400
    assert "scoped to another project type" in locked_change.text
    assert task.id

    shared_type = await _make_task_type(db_session)
    shared_only_project = await _make_project(db_session, manager_id=manager.id, project_type="general")
    await _make_song_task(db_session, shared_only_project, shared_type)
    await db_session.commit()
    compatible_change = await superuser_client.patch(
        f"/api/project-tasks/projects/{shared_only_project.id}",
        json={"project_type": "album_ep"},
    )
    assert compatible_change.status_code == 200, compatible_change.text


@pytest.mark.asyncio
async def test_task_type_scope_cannot_change_while_in_use(superuser_client, db_session):
    """A scoped task type cannot be moved out from under tasks already using it."""
    from app.core.roles import RoleCode

    manager = await _make_user(db_session, "pm-type-use", RoleCode.PROJECT_MANAGER)
    project = await _make_project(db_session, manager_id=manager.id, project_type="general")
    used_type = await _make_task_type(db_session, name="Shared editorial")
    unused_type = await _make_task_type(db_session, name="Unused editorial")
    task = await _make_song_task(db_session, project, used_type)
    await db_session.commit()
    assert task.id

    allowed = await superuser_client.patch(
        f"/api/project-tasks/task-types/{unused_type.id}",
        json={"project_type": "general"},
    )
    assert allowed.status_code == 200, allowed.text

    blocked = await superuser_client.patch(
        f"/api/project-tasks/task-types/{used_type.id}",
        json={"project_type": "album_ep"},
    )
    assert blocked.status_code == 400
    assert "another project type" in blocked.text

    widened = await superuser_client.patch(
        f"/api/project-tasks/task-types/{used_type.id}",
        json={"project_type": "general"},
    )
    assert widened.status_code == 200, widened.text


@pytest.mark.asyncio
async def test_task_type_create_update_write_audit_logs(superuser_client, db_session):
    """Catalog changes are traceable in the audit log."""
    from sqlalchemy import select
    from app.modules.collaboration_audit.models.oc_audit_log import OcAuditLog

    created = await superuser_client.post(
        "/api/project-tasks/task-types",
        json={
            "name": f"Audit type {uuid4().hex[:6]}",
            "unit": "per_task",
            "requires_approval": True,
            "submission_mode": "link",
            "project_type": "general",
        },
    )
    assert created.status_code == 201, created.text
    task_type_id = created.json()["data"]["id"]

    updated = await superuser_client.patch(
        f"/api/project-tasks/task-types/{task_type_id}",
        json={"description": "Audit trail check"},
    )
    assert updated.status_code == 200, updated.text

    actions = list((await db_session.scalars(
        select(OcAuditLog.action).where(
            OcAuditLog.reference_entity == "task_type",
            OcAuditLog.reference_id == task_type_id,
        )
    )).all())
    assert "create" in actions
    assert "update" in actions
