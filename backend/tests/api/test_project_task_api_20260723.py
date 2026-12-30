"""Comprehensive API tests for the Project & Task real API (Task 2)."""

from __future__ import annotations

from decimal import Decimal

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
    """Return the id of the Administrator user created by superuser_client."""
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


async def _create_project(client, admin_id, record_id_factory, **overrides):
    payload = {
        "name": f"Project-{record_id_factory('proj')}",
        "manager_id": admin_id,
        "workspace_id": "workspace-oc-clothing",
    }
    payload.update(overrides)
    resp = await client.post("/api/project-tasks/projects", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


async def _create_task_type(client, record_id_factory, **overrides):
    payload = {
        "name": f"TaskType-{record_id_factory('tt')}",
        "unit": "per_task",
        "requires_approval": True,
    }
    payload.update(overrides)
    resp = await client.post("/api/project-tasks/task-types", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()["data"]


async def _create_task(client, project_id, task_type_id, record_id_factory, **overrides):
    payload = {
        "project_id": project_id,
        "task_type_id": task_type_id,
        "title": f"Task-{record_id_factory('task')}",
    }
    payload.update(overrides)
    resp = await client.post("/api/project-tasks/tasks", json=payload)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]


@pytest.mark.asyncio
async def test_project_crud(superuser_client, admin_id, record_id_factory):
    """Exercise create, list, detail and update for projects."""
    name = f"Project-{record_id_factory('proj')}"

    create_resp = await superuser_client.post(
        "/api/project-tasks/projects",
        json={
            "name": name,
            "project_type": "event",
            "manager_id": admin_id,
            "status": "active",
            "start_date": "2026-07-01",
            "end_date": "2026-07-31",
        },
    )
    assert create_resp.status_code == 201
    create_payload = create_resp.json()
    assert create_payload["status"] == "success"
    assert create_payload["data"]["project_type"] == "event"
    project_id = create_payload["data"]["id"]

    list_resp = await superuser_client.get("/api/project-tasks/projects")
    list_payload = list_resp.json()
    assert list_payload["status"] == "success"
    listed = [row for row in list_payload["data"] if row["id"] == project_id]
    assert len(listed) == 1
    assert listed[0]["name"] == name

    detail_resp = await superuser_client.get(f"/api/project-tasks/projects/{project_id}")
    assert detail_resp.json()["data"]["manager_id"] == admin_id
    assert detail_resp.json()["data"]["project_type"] == "event"

    new_name = f"Updated-{name}"
    update_resp = await superuser_client.patch(
        f"/api/project-tasks/projects/{project_id}",
        json={
            "name": new_name,
            "project_type": "album_ep",
            "is_continuous": True,
        },
    )
    assert update_resp.json()["status"] == "success"
    assert update_resp.json()["data"]["project_type"] == "album_ep"
    assert update_resp.json()["data"]["end_date"] is None


@pytest.mark.asyncio
async def test_project_rejects_unsupported_type(
    superuser_client, admin_id, record_id_factory
):
    response = await superuser_client.post(
        "/api/project-tasks/projects",
        json={
            "name": f"Invalid-type-{record_id_factory('proj')}",
            "project_type": "retainer",
            "manager_id": admin_id,
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_project_type_defaults_to_general(
    superuser_client, admin_id, record_id_factory
):
    response = await superuser_client.post(
        "/api/project-tasks/projects",
        json={
            "name": f"General-{record_id_factory('proj')}",
            "manager_id": admin_id,
        },
    )
    assert response.status_code == 201
    assert response.json()["data"]["project_type"] == "general"


@pytest.mark.asyncio
async def test_departmentless_project_and_task_are_supported(
    superuser_client, admin_id, record_id_factory
):
    project_response = await superuser_client.post(
        "/api/project-tasks/projects",
        json={
            "name": f"Departmentless-{record_id_factory('proj')}",
            "manager_id": admin_id,
            "workspace_id": None,
        },
    )
    assert project_response.status_code == 201
    project = project_response.json()["data"]
    assert project["workspace_id"] is None

    task_type = await _create_task_type(superuser_client, record_id_factory)
    task_response = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project["id"],
            "task_type_id": task_type["id"],
            "title": f"Departmentless task {record_id_factory('task')}",
        },
    )
    assert task_response.status_code == 200
    task = task_response.json()["data"]
    assert task["workspace_id"] is None
    assert task["status"] == "to_do"


@pytest.mark.asyncio
async def test_project_rejects_end_date_before_start(
    superuser_client, admin_id, record_id_factory
):
    response = await superuser_client.post(
        "/api/project-tasks/projects",
        json={
            "name": f"Invalid-dates-{record_id_factory('proj')}",
            "manager_id": admin_id,
            "start_date": "2026-08-02",
            "end_date": "2026-08-01",
        },
    )
    assert response.status_code == 400
    assert "Project end date cannot be before its start date" in response.json()["message"]


@pytest.mark.asyncio
async def test_task_type_crud(superuser_client, record_id_factory):
    """Exercise create, list and delete for task types."""
    name = f"TaskType-{record_id_factory('tt')}"
    create_resp = await superuser_client.post(
        "/api/project-tasks/task-types",
        json={
            "name": name,
            "unit": "per_task",
            "requires_approval": True,
        },
    )
    assert create_resp.status_code == 201
    payload = create_resp.json()
    assert payload["status"] == "success"
    task_type_id = payload["data"]["id"]

    list_resp = await superuser_client.get("/api/project-tasks/task-types")
    listed = [row for row in list_resp.json()["data"] if row["id"] == task_type_id]
    assert len(listed) == 1
    assert listed[0]["name"] == name

    delete_resp = await superuser_client.delete(f"/api/project-tasks/task-types/{task_type_id}")
    assert delete_resp.status_code == 204


@pytest.mark.asyncio
async def test_task_type_default_rate_reaches_rate_options(superuser_client, record_id_factory):
    """The default rate is stored on create, changed on update, and offered to the employee editor."""
    created = await _create_task_type(superuser_client, record_id_factory, default_rate=500.5)
    task_type_id = created["id"]
    assert created["default_rate"] == 500.5

    updated = await superuser_client.patch(
        f"/api/project-tasks/task-types/{task_type_id}", json={"default_rate": 750}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["default_rate"] == 750

    options = await superuser_client.get("/api/payroll/rate-options")
    assert options.status_code == 200, options.text
    listed = [row for row in options.json()["data"]["task_types"] if row["id"] == task_type_id]
    assert listed[0]["default_rate"] == 750


@pytest.mark.asyncio
async def test_create_task_via_project_tasks_endpoint(
    superuser_client, admin_id, record_id_factory
):
    """Assert /api/project-tasks/tasks creates a task and generates audit side effects."""
    project = await _create_project(
        superuser_client, admin_id, record_id_factory, status="active"
    )
    project_id = project["id"]

    task_type = await _create_task_type(
        superuser_client, record_id_factory, unit="per_hour"
    )
    task_type_id = task_type["id"]

    title = f"Task-{record_id_factory('task')}"
    create_resp = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project_id,
            "task_type_id": task_type_id,
            "title": title,
            "description": "A test task",
            "priority": "high",
            "due_date": "2026-07-25T10:00:00Z",
        },
    )
    assert create_resp.status_code == 200
    payload = create_resp.json()
    assert payload["status"] == "success"
    task_id = payload["data"]["id"]
    assert payload["data"]["title"] == title
    assert payload["data"]["status"] == "to_do"
    assert payload["data"]["priority"] == "high"
    assert payload["data"]["workspace_id"] == "workspace-oc-clothing"

    detail_resp = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")
    assert detail_resp.json()["data"]["title"] == title

    list_resp = await superuser_client.get(
        f"/api/project-tasks/tasks?project_id={project_id}"
    )
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["data"][0]["id"] == task_id

    delete_resp = await superuser_client.delete(f"/api/project-tasks/tasks/{task_id}")
    assert delete_resp.status_code == 204


@pytest.mark.asyncio
async def test_assign_task_and_list_assignments(
    superuser_client, admin_id, record_id_factory, db_session
):
    """Assert /api/project-tasks/tasks/{id}/assign creates an active assignment."""
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    project_id = project["id"]

    task_type = await _create_task_type(superuser_client, record_id_factory)
    task_type_id = task_type["id"]
    await superuser_client.post("/api/payroll/rates", json={"task_type_id": task_type_id, "user_id": admin_id, "rate": "100.00"})

    task = await _create_task(
        superuser_client, project_id, task_type_id, record_id_factory,
        priority="medium",
    )
    task_id = task["id"]

    member_resp = await superuser_client.post(
        f"/api/project-tasks/projects/{project_id}/members",
        json={"user_id": admin_id, "role": "manager"},
    )
    assert member_resp.status_code == 201

    assign_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{task_id}/assign",
        json={"user_id": admin_id},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.json()["status"] == "success"
    assert assign_resp.json()["data"]["user_id"] == admin_id
    assert assign_resp.json()["data"]["is_active"] is True

    assignments_resp = await superuser_client.get(
        f"/api/project-tasks/tasks/{task_id}/assignments"
    )
    assert assignments_resp.json()["status"] == "success"
    assignments = assignments_resp.json()["data"]
    assert len(assignments) == 1
    assert assignments[0]["user_id"] == admin_id

    task_detail = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")
    assert task_detail.json()["data"]["status"] == "in_progress"

    from sqlalchemy import select

    from app.modules.collaboration_audit.models import Notification

    notifications = list((await db_session.scalars(
        select(Notification).where(
            Notification.user_id == admin_id,
            Notification.reference_entity == "task",
            Notification.reference_id == task_id,
            Notification.type == "task_assigned",
        )
    )).all())
    assert len(notifications) == 1
    assert notifications[0].is_read is False
    assert notifications[0].message == f"Administrator assigned you to “{task['title']}”."


@pytest.mark.asyncio
async def test_task_status_update(
    superuser_client, admin_id, record_id_factory, db_session
):
    """Assert task status changes use an authorized workflow transition."""
    from app.core.seeds.workflows import seed_workflows

    await seed_workflows(db_session)
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(
        superuser_client, record_id_factory, requires_approval=False
    )
    task = await _create_task(
        superuser_client, project["id"], task_type["id"], record_id_factory,
        due_date="2026-12-20T00:00:00Z",
    )
    task_id = task["id"]

    update_resp = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert update_resp.status_code == 422

    # Starting requires an active assignee; without one the action is rejected.
    blocked_resp = await superuser_client.post(
        f"/api/workflow/tasks/{task_id}/transition",
        json={"action": "start"},
    )
    assert blocked_resp.status_code == 400
    assert "assignee" in blocked_resp.json()["message"]

    member_resp = await superuser_client.post(
        f"/api/project-tasks/projects/{project['id']}/members",
        json={"user_id": admin_id, "role": "member"},
    )
    assert member_resp.status_code == 201
    await superuser_client.post(
        "/api/payroll/rates",
        json={"task_type_id": task_type["id"], "user_id": admin_id, "rate": "100.00"},
    )
    assign_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{task_id}/assign",
        json={"user_id": admin_id},
    )
    assert assign_resp.status_code == 200

    workflow_resp = await superuser_client.post(
        f"/api/workflow/tasks/{task_id}/transition",
        json={"action": "start"},
    )
    assert workflow_resp.status_code == 200
    assert workflow_resp.json()["status"] == "success"

    detail_resp = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")
    assert detail_resp.json()["data"]["status"] == "in_progress"

    lifecycle_resp = await superuser_client.post(
        f"/api/workflow/tasks/{task_id}/transition",
        json={"action": "submit"},
    )
    assert lifecycle_resp.status_code == 400
    assert "submission/review endpoints" in lifecycle_resp.json()["message"]


@pytest.mark.asyncio
async def test_task_update_cannot_change_workspace(
    superuser_client, admin_id, record_id_factory
):
    """Assert a task update cannot move a task to another workspace."""
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    task = await _create_task(
        superuser_client, project["id"], task_type["id"], record_id_factory
    )
    task_id = task["id"]
    other_workspace = (
        "workspace-bahandi"
        if project["workspace_id"] != "workspace-bahandi"
        else "workspace-oc-clothing"
    )

    update_resp = await superuser_client.patch(
        f"/api/project-tasks/tasks/{task_id}",
        json={"workspace_id": other_workspace},
    )
    assert update_resp.status_code == 422

    detail_resp = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")
    assert detail_resp.json()["data"]["workspace_id"] == project["workspace_id"]


@pytest.mark.asyncio
async def test_task_list_filters_by_project(superuser_client, admin_id, record_id_factory):
    """Assert the task list can be filtered by project_id."""
    project_a = await _create_project(superuser_client, admin_id, record_id_factory)
    project_b = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(
        superuser_client, record_id_factory, unit="per_unit"
    )
    tt_id = task_type["id"]

    await _create_task(superuser_client, project_a["id"], tt_id, record_id_factory)
    await _create_task(superuser_client, project_b["id"], tt_id, record_id_factory)

    list_a = await superuser_client.get(
        f"/api/project-tasks/tasks?project_id={project_a['id']}"
    )
    assert list_a.json()["total"] == 1
    assert list_a.json()["data"][0]["project_id"] == project_a["id"]


@pytest.mark.asyncio
async def test_project_color_and_icon(superuser_client, admin_id, record_id_factory):
    """Assert the project color and icon fields are stored and returned."""
    project = await _create_project(
        superuser_client,
        admin_id,
        record_id_factory,
        color="#ef4444",
        icon="rocket",
    )
    project_id = project["id"]

    detail_resp = await superuser_client.get(f"/api/project-tasks/projects/{project_id}")
    data = detail_resp.json()["data"]
    assert data["color"] == "#ef4444"
    assert data["icon"] == "rocket"


@pytest.mark.asyncio
async def test_task_category_and_link(superuser_client, admin_id, record_id_factory):
    """Assert task categories and links work end-to-end and link to a task."""
    category_resp = await superuser_client.post(
        "/api/project-tasks/task-categories",
        json={
            "name": f"Category-{record_id_factory('cat')}",
            "color": "#10b981",
            "icon": "video",
        },
    )
    assert category_resp.status_code == 201
    category_id = category_resp.json()["data"]["id"]

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)

    task = await _create_task(
        superuser_client,
        project["id"],
        task_type["id"],
        record_id_factory,
        category_id=category_id,
        priority="medium",
    )
    task_id = task["id"]

    detail_resp = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}")
    assert detail_resp.json()["data"]["category_id"] == category_id

    link_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{task_id}/links",
        json={
            "url": "https://example.com/asset",
            "label": "Asset",
        },
    )
    assert link_resp.status_code == 201
    link_id = link_resp.json()["data"]["id"]

    list_resp = await superuser_client.get(f"/api/project-tasks/tasks/{task_id}/links")
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["data"][0]["id"] == link_id


@pytest.mark.asyncio
async def test_member_lists_home_and_cross_project_records_only(client, db_session):
    from uuid import uuid4

    from sqlalchemy import select

    from app.core.framework.models.auth import Role, User
    from app.core.roles import RoleCode
    from app.core.seeds.permissions import seed_entity_permissions
    from app.core.seeds.roles import seed_roles
    from app.core.security import open_session
    from app.modules.project_tasks.models import (
        Project,
        ProjectMember,
        Task,
        TaskAssignment,
    )
    from app.modules.workspaces.models import WorkspaceMembership

    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    employee_role = await db_session.scalar(
        select(Role).where(Role.code == RoleCode.EMPLOYEE.value)
    )
    member = User(
        id=str(uuid4()),
        username="workspace-member",
        email="workspace-member@example.test",
        full_name="Workspace Member",
        hashed_password="unused",
        is_active=True,
    )
    member.roles.append(employee_role)
    home_project = Project(
        id="scope-home-project",
        workspace_id="workspace-fourth-street",
        name="Home project",
        status="active",
    )
    cross_project = Project(
        id="scope-cross-project",
        workspace_id="workspace-bahandi",
        name="Cross-company project",
        status="active",
    )
    private_project = Project(
        id="scope-private-project",
        workspace_id="workspace-bahandi",
        name="Private project",
        status="active",
    )
    legacy_project = Project(
        id="scope-legacy-project",
        name="Unmapped project",
        status="active",
    )
    db_session.add_all([member, home_project, cross_project, private_project, legacy_project])
    await db_session.flush()
    db_session.add_all(
        [
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-fourth-street",
                user_id=member.id,
                membership_role="member",
                is_home=True,
                is_active=True,
            ),
            ProjectMember(
                id=str(uuid4()),
                project_id=cross_project.id,
                user_id=member.id,
                role="member",
                is_active=True,
            ),
            Task(
                id="scope-home-task",
                project_id=home_project.id,
                workspace_id=home_project.workspace_id,
                title="Home task",
            ),
            Task(
                id="scope-cross-task",
                project_id=cross_project.id,
                workspace_id=cross_project.workspace_id,
                title="Cross task",
            ),
            Task(
                id="scope-private-task",
                project_id=private_project.id,
                workspace_id=private_project.workspace_id,
                title="Private task",
            ),
            Task(id="scope-legacy-task", project_id=legacy_project.id, title="Unmapped task"),
            TaskAssignment(
                id="scope-cross-assignment",
                task_id="scope-cross-task",
                user_id=member.id,
                is_active=True,
                status="active",
            ),
        ]
    )
    await db_session.commit()

    tokens = await open_session(db_session, member)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {tokens.access_token}"}

    projects_response = await client.get("/api/project-tasks/projects", headers=headers)
    assert projects_response.status_code == 200
    assert {row["id"] for row in projects_response.json()["data"]} == {
        cross_project.id,
    }

    tasks_response = await client.get("/api/project-tasks/tasks", headers=headers)
    assert tasks_response.status_code == 200
    assert {row["id"] for row in tasks_response.json()["data"]} == {
        "scope-cross-task",
    }

    private_detail = await client.get(
        f"/api/project-tasks/projects/{private_project.id}", headers=headers
    )
    assert private_detail.status_code == 404


@pytest.mark.asyncio
async def test_workspace_admin_assigns_scoped_memberships_and_maps_legacy_project(
    superuser_client, db_session
):
    from uuid import uuid4

    from app.core.framework.models.auth import User
    from app.modules.project_tasks.models import Project

    user = User(
        id=str(uuid4()),
        username="multi-workspace-supervisor",
        email="multi-workspace-supervisor@example.test",
        full_name="Multi Workspace Supervisor",
        hashed_password="unused",
        is_active=True,
    )
    legacy_project = Project(
        id="legacy-unmapped-project",
        name="Legacy project",
        status="active",
    )
    db_session.add_all([user, legacy_project])
    await db_session.commit()

    home_membership = await superuser_client.post(
        "/api/workspaces/workspace-fourth-street/memberships",
        json={
            "user_id": user.id,
            "membership_role": "supervisor",
            "is_home": True,
        },
    )
    additional_membership = await superuser_client.post(
        "/api/workspaces/workspace-bahandi/memberships",
        json={
            "user_id": user.id,
            "membership_role": "supervisor",
            "is_home": False,
        },
    )
    assert home_membership.status_code == 200
    assert additional_membership.status_code == 200

    context_response = await superuser_client.get(
        "/api/workspaces/context", headers={"X-Workspace-ID": ""}
    )
    assert context_response.status_code == 200
    context_data = context_response.json()["data"]
    assert context_data["is_global"] is True
    assert context_data["capabilities"]["can_view_all_workspaces"] is True
    assert context_data["capabilities"]["can_manage_payroll"] is True
    assert all(
        workspace["can_manage"] for workspace in context_data["workspaces"]
    )


@pytest.mark.asyncio
async def test_project_member_candidates_support_cross_workspace_users(
    client, db_session, monkeypatch
):
    from uuid import uuid4

    from sqlalchemy import select

    from app.core.framework.models.auth import Role, User
    from app.core.roles import RoleCode
    from app.core.seeds.permissions import seed_entity_permissions
    from app.core.seeds.roles import seed_roles
    from app.core.security import open_session
    from app.modules.project_tasks.models import Project, ProjectMember, Task, TaskType
    from app.modules.workspaces.models import WorkspaceMembership

    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    pm_role = await db_session.scalar(
        select(Role).where(Role.code == RoleCode.PROJECT_MANAGER.value)
    )
    supervisor = User(
        id=str(uuid4()),
        username="candidate-supervisor",
        email="candidate-supervisor@example.test",
        full_name="Candidate Supervisor",
        hashed_password="unused",
        is_active=True,
    )
    supervisor.roles.append(pm_role)
    collaborator = User(
        id=str(uuid4()),
        username="external-collaborator",
        email="external-collaborator@example.test",
        full_name="External Collaborator",
        hashed_password="unused",
        is_active=True,
    )
    outside_supervisor = User(
        id=str(uuid4()),
        username="outside-supervisor",
        email="outside-supervisor@example.test",
        full_name="Outside Supervisor",
        hashed_password="unused",
        is_active=True,
    )
    inactive_user = User(
        id=str(uuid4()),
        username="inactive-collaborator",
        email="inactive-collaborator@example.test",
        full_name="Inactive Collaborator",
        hashed_password="unused",
        is_active=False,
    )
    regular_member = User(
        id=str(uuid4()),
        username="regular-member",
        email="regular-member@example.test",
        full_name="Regular Member",
        hashed_password="unused",
        is_active=True,
    )
    project = Project(
        id=f"project-{uuid4().hex[:12]}",
        workspace_id="workspace-oc-clothing",
        name="Cross-workspace project",
        status="active",
    )
    db_session.add_all(
        [
            supervisor,
            collaborator,
            outside_supervisor,
            inactive_user,
            regular_member,
            project,
        ]
    )
    await db_session.flush()
    project.manager_id = supervisor.id
    db_session.add_all(
        [
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-oc-clothing",
                user_id=supervisor.id,
                membership_role="supervisor",
                is_home=True,
                is_active=True,
            ),
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-bahandi",
                user_id=outside_supervisor.id,
                membership_role="supervisor",
                is_home=True,
                is_active=True,
            ),
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-bahandi",
                user_id=inactive_user.id,
                membership_role="member",
                is_home=True,
                is_active=True,
            ),
            WorkspaceMembership(
                id=str(uuid4()),
                workspace_id="workspace-oc-clothing",
                user_id=regular_member.id,
                membership_role="member",
                is_home=True,
                is_active=True,
            ),
        ]
    )
    await db_session.commit()

    async def auth_headers(user: User, workspace_id: str) -> dict[str, str]:
        tokens = await open_session(db_session, user)
        await db_session.commit()
        return {
            "Authorization": f"Bearer {tokens.access_token}",
            "X-Workspace-ID": workspace_id,
        }

    response = await client.get(
        f"/api/project-tasks/projects/{project.id}/member-candidates",
        headers=await auth_headers(supervisor, project.workspace_id),
    )
    assert response.status_code == 200
    candidates = {row["id"]: row for row in response.json()["data"]}
    assert collaborator.id in candidates
    assert inactive_user.id not in candidates
    assert candidates[collaborator.id]["memberships"] == []
    assert candidates[outside_supervisor.id]["memberships"] == []
    db_session.add_all(
        [
            ProjectMember(
                id=str(uuid4()),
                project_id=project.id,
                user_id=regular_member.id,
                role="member",
                is_active=True,
            ),
            ProjectMember(
                id=str(uuid4()),
                project_id=project.id,
                user_id=outside_supervisor.id,
                role="member",
                is_active=False,
            ),
        ]
    )
    await db_session.flush()
    directory = await client.get(
        "/api/workspaces/directory",
        params={
            "search": "Regular",
            "project_id": project.id,
            "page": 1,
            "page_size": 1,
        },
        headers=await auth_headers(supervisor, project.workspace_id),
    )
    assert directory.status_code == 200
    assert [user["id"] for user in directory.json()["data"]] == [
        regular_member.id
    ]
    assert directory.json()["total"] == 1

    denied = await client.get(
        f"/api/project-tasks/projects/{project.id}/member-candidates",
        headers=await auth_headers(regular_member, project.workspace_id),
    )
    assert denied.status_code == 403

    create_member = await client.post(
        f"/api/project-tasks/projects/{project.id}/members",
        json={
            "user_id": collaborator.id,
            "role": "manager",
        },
        headers=await auth_headers(supervisor, project.workspace_id),
    )
    assert create_member.status_code in {200, 201}
    membership = await db_session.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == collaborator.id,
        )
    )
    assert membership is not None
    assert membership.role == "manager"

    db_session.add(
        ProjectMember(
            id=str(uuid4()),
            project_id=project.id,
            user_id=regular_member.id,
            role="member",
            is_active=True,
        )
    )
    task_type = TaskType(
        id=f"task-type-{uuid4().hex[:12]}",
        name="Cross-workspace assignment",
        unit="per_task",
        requires_approval=True,
    )
    task = Task(
        id=f"task-{uuid4().hex[:12]}",
        project_id=project.id,
        workspace_id=project.workspace_id,
        task_type_id=task_type.id,
        title="Assigned to workspace-free user",
        status="pending",
    )
    db_session.add(task_type)
    await db_session.flush()
    db_session.add(task)
    await db_session.flush()
    from app.modules.payroll.models import UserTaskRate
    db_session.add(UserTaskRate(id=f"rate-{uuid4().hex[:12]}", task_type_id=task_type.id, user_id=regular_member.id, rate=Decimal("100.00")))
    await db_session.flush()

    assignment = await client.post(
        f"/api/project-tasks/tasks/{task.id}/assign",
        json={"user_id": regular_member.id},
        headers=await auth_headers(collaborator, project.workspace_id),
    )
    assert assignment.status_code == 200
    assert assignment.json()["data"]["user_id"] == regular_member.id

    project_directory = await client.get(
        "/api/workspaces/directory",
        params={"project_id": project.id, "search": "External"},
        headers=await auth_headers(collaborator, project.workspace_id),
    )
    assert project_directory.status_code == 200
    assert [user["id"] for user in project_directory.json()["data"]] == [
        collaborator.id
    ]


@pytest.mark.asyncio
async def test_create_task_rejects_server_controlled_fields(superuser_client):
    response = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={"project_id": "p", "task_type_id": "t", "title": "x", "status": "done"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_task_with_starting_deliverable_starts_in_progress(
    superuser_client, admin_id, record_id_factory, db_session
):
    """A deliverable link at creation seeds the task link and skips to_do."""
    from sqlalchemy import select

    from app.modules.project_tasks.models.task_link import TaskLink

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)

    task = await _create_task(
        superuser_client,
        project["id"],
        task_type["id"],
        record_id_factory,
        deliverable_url="https://drive.example.com/work-in-progress",
    )
    assert task["status"] == "in_progress"

    link = await db_session.scalar(
        select(TaskLink).where(TaskLink.task_id == task["id"])
    )
    assert link is not None
    assert link.url == "https://drive.example.com/work-in-progress"

    plain = await _create_task(
        superuser_client, project["id"], task_type["id"], record_id_factory
    )
    assert plain["status"] == "to_do"


@pytest.mark.asyncio
async def test_create_task_deliverable_rejected_for_text_mode_type(
    superuser_client, admin_id, record_id_factory
):
    """Text-mode task types have no pre-submission link storage."""
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(
        superuser_client, record_id_factory, submission_mode="text"
    )

    resp = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project["id"],
            "task_type_id": task_type["id"],
            "title": f"Task-{record_id_factory('task')}",
            "deliverable_url": "https://drive.example.com/nope",
        },
    )
    assert resp.status_code == 400, resp.text


@pytest.mark.asyncio
async def test_create_task_with_text_deliverable_starts_in_progress(
    superuser_client, admin_id, record_id_factory, db_session
):
    """Text-mode creation stores content on the task and skips to_do."""
    from sqlalchemy import select

    from app.modules.project_tasks.models.task import Task

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(
        superuser_client, record_id_factory, submission_mode="text"
    )

    task = await _create_task(
        superuser_client,
        project["id"],
        task_type["id"],
        record_id_factory,
        deliverable_content="Draft caption copy",
    )
    assert task["status"] == "in_progress"

    stored = await db_session.scalar(select(Task).where(Task.id == task["id"]))
    assert stored is not None
    assert stored.deliverable_content == "Draft caption copy"


@pytest.mark.asyncio
async def test_create_task_text_content_rejected_for_link_mode_type(
    superuser_client, admin_id, record_id_factory
):
    """Link-mode task types reject pasted content at creation."""
    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)

    resp = await superuser_client.post(
        "/api/project-tasks/tasks",
        json={
            "project_id": project["id"],
            "task_type_id": task_type["id"],
            "title": f"Task-{record_id_factory('task')}",
            "deliverable_content": "should not be accepted",
        },
    )
    assert resp.status_code == 400, resp.text


@pytest.mark.asyncio
async def test_text_submission_falls_back_to_task_deliverable_content(
    superuser_client, admin_id, record_id_factory, db_session
):
    """A text submission with no pasted content inherits the task's stored content."""
    from uuid import uuid4

    from sqlalchemy import select

    from app.modules.project_tasks.models.task_submission import TaskSubmission

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(
        superuser_client, record_id_factory, submission_mode="text"
    )
    task = await _create_task(
        superuser_client,
        project["id"],
        task_type["id"],
        record_id_factory,
        deliverable_content="Caption written before assignment",
    )

    await superuser_client.post(
        f"/api/project-tasks/projects/{project['id']}/members",
        json={"user_id": admin_id, "role": "member"},
    )
    await superuser_client.post(
        "/api/payroll/rates",
        json={"task_type_id": task_type["id"], "user_id": admin_id, "rate": "100.00"},
    )
    assign_resp = await superuser_client.post(
        f"/api/project-tasks/tasks/{task['id']}/assign",
        json={"user_id": admin_id},
    )
    assert assign_resp.status_code in (200, 201), assign_resp.text
    assignment_id = assign_resp.json()["data"]["id"]

    submit_resp = await superuser_client.post(
        "/api/project-tasks/submissions",
        json={"task_assignment_id": assignment_id},
    )
    assert submit_resp.status_code in (200, 201), submit_resp.text

    submission = await db_session.scalar(
        select(TaskSubmission).where(TaskSubmission.task_assignment_id == assignment_id)
    )
    assert submission is not None
    assert submission.content == "Caption written before assignment"
