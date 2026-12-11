"""Role tests: each role's access to explicit endpoints matches the code permission map."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.permissions import ROLE_ACCESS, Access
from app.core.roles import RoleCode
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.core.security import open_session
from app.modules.project_tasks.models import ProjectMember
from tests.api.test_project_task_contracts import _assigned_task, _create_tables, admin_id  # noqa: F401
from tests.api.test_project_task_api_20260723 import _create_tables as _seed_workspaces  # noqa: F401

ROLES = list(RoleCode)


def _allowed(role: RoleCode, entity: str, action: str) -> bool:
    if role == RoleCode.ADMINISTRATOR:
        return True
    return bool(getattr(ROLE_ACCESS.get(role, {}).get(entity, Access()), action))


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


async def _headers_for(db_session, role_code: RoleCode, project_id: str | None = None) -> dict[str, str]:
    role = await db_session.scalar(select(Role).where(Role.code == role_code.value))
    user = User(
        id=str(uuid4()),
        username=f"{role_code.value}-{uuid4().hex[:6]}",
        email=f"{role_code.value}-{uuid4().hex[:6]}@example.com",
        full_name=role_code.value,
        hashed_password="unused",
        is_active=True,
        is_superuser=False,
    )
    user.roles.append(role)
    db_session.add(user)
    await db_session.flush()
    if project_id:
        db_session.add(ProjectMember(
            id=str(uuid4()),
            project_id=project_id,
            user_id=user.id,
            role="manager" if role_code == RoleCode.PROJECT_MANAGER else "member",
            is_active=True,
        ))
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}"}


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_task_list_follows_the_permission_map(role, seeded, db_session, client, superuser_client, admin_id, record_id_factory):
    await _assigned_task(superuser_client, admin_id, record_id_factory)
    headers = await _headers_for(db_session, role)

    response = await client.get("/api/project-tasks/tasks", headers=headers)

    if _allowed(role, "task", "read"):
        assert response.status_code == 200
    else:
        assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_task_update_follows_the_permission_map(role, seeded, db_session, client, superuser_client, admin_id, record_id_factory):
    task_id, _ = await _assigned_task(superuser_client, admin_id, record_id_factory)
    headers = await _headers_for(db_session, role)

    response = await client.patch(f"/api/project-tasks/tasks/{task_id}", json={"title": "Role test"}, headers=headers)

    if _allowed(role, "task", "update"):
        assert response.status_code != 403
    else:
        assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_payroll_settings_update_follows_the_permission_map(role, seeded, db_session, client):
    headers = await _headers_for(db_session, role)

    response = await client.put("/api/payroll/settings", json={"currency": "PHP"}, headers=headers)

    if _allowed(role, "payroll_settings", "update"):
        assert response.status_code != 403
    else:
        assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_project_create_follows_the_permission_map(role, seeded, db_session, client, superuser_client, admin_id):
    headers = await _headers_for(db_session, role)

    response = await client.post(
        "/api/project-tasks/projects",
        json={"name": f"Role project {role.value}", "manager_id": admin_id},
        headers=headers,
    )

    if _allowed(role, "project", "create"):
        assert response.status_code == 201
    else:
        assert response.status_code == 403


@pytest_asyncio.fixture
async def pt_records(superuser_client, admin_id, record_id_factory):
    """One of each project_tasks record, created through the explicit API."""
    from tests.api.test_project_task_api_20260723 import (
        _create_project,
        _create_task,
        _create_task_type,
    )

    project = await _create_project(superuser_client, admin_id, record_id_factory)
    task_type = await _create_task_type(superuser_client, record_id_factory)
    task = await _create_task(
        superuser_client, project["id"], task_type["id"], record_id_factory
    )
    category = (
        await superuser_client.post(
            "/api/project-tasks/task-categories",
            json={"name": f"Cat-{record_id_factory('cat')}"},
        )
    ).json()["data"]
    member = (
        await superuser_client.post(
            f"/api/project-tasks/projects/{project['id']}/members",
            json={"user_id": admin_id, "role": "manager"},
        )
    ).json()["data"]
    link = (
        await superuser_client.post(
            f"/api/project-tasks/tasks/{task['id']}/links",
            json={"url": "https://example.com/x", "label": "X"},
        )
    ).json()["data"]
    # Unused records for delete cases: the shared task and task type are in use.
    extra_type = await _create_task_type(superuser_client, record_id_factory)
    extra_task = await _create_task(
        superuser_client, project["id"], extra_type["id"], record_id_factory
    )
    spare_type = await _create_task_type(superuser_client, record_id_factory)
    return {
        "project": project,
        "task": task,
        "task_type": task_type,
        "category": category,
        "member": member,
        "link": link,
        "extra_task": extra_task,
        "extra_task_type": spare_type,
    }


# (name, method, path template, json body or None, entity, action)
_PERMISSION_ROUTES = [
    ("projects list", "get", "/api/project-tasks/projects", None, "project", "read"),
    ("project detail", "get", "/api/project-tasks/projects/{project}", None, "project", "read"),
    ("project update", "patch", "/api/project-tasks/projects/{project}", {"name": "Renamed"}, "project", "update"),
    ("task detail", "get", "/api/project-tasks/tasks/{task}", None, "task", "read"),
    ("task delete", "delete", "/api/project-tasks/tasks/{extra_task}", None, "task", "delete"),
    ("task types list", "get", "/api/project-tasks/task-types", None, "task_type", "read"),
    ("task type create", "post", "/api/project-tasks/task-types", {"name": "TT", "unit": "per_task"}, "task_type", "create"),
    ("task type update", "patch", "/api/project-tasks/task-types/{task_type}", {"name": "TT2"}, "task_type", "update"),
    ("task type delete", "delete", "/api/project-tasks/task-types/{extra_task_type}", None, "task_type", "delete"),
    ("categories list", "get", "/api/project-tasks/task-categories", None, "task_category", "read"),
    ("category create", "post", "/api/project-tasks/task-categories", {"name": "Cat"}, "task_category", "create"),
    ("category update", "patch", "/api/project-tasks/task-categories/{category}", {"name": "Cat2"}, "task_category", "update"),
    ("project members list", "get", "/api/project-tasks/projects/{project}/members", None, "project_member", "read"),
    ("project member create", "post", "/api/project-tasks/projects/{project}/members", {"user_id": "{admin_id}", "role": "member"}, "project_member", "create"),
    ("project member update", "patch", "/api/project-tasks/project-members/{member}", {"role": "member"}, "project_member", "update"),
    ("project member delete", "delete", "/api/project-tasks/project-members/{member}", None, "project_member", "delete"),
    ("task links list", "get", "/api/project-tasks/tasks/{task}/links", None, "task_link", "read"),
    ("task link create", "post", "/api/project-tasks/tasks/{task}/links", {"url": "https://example.com/y"}, "task_link", "create"),
    ("task link update", "patch", "/api/project-tasks/task-links/{link}", {"label": "Y"}, "task_link", "update"),
    ("task submissions list", "get", "/api/project-tasks/tasks/{task}/submissions", None, "task_submission", "read"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("route", _PERMISSION_ROUTES, ids=lambda r: r[0])
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_explicit_project_task_route_follows_the_permission_map(
    route, role, seeded, pt_records, db_session, client, admin_id
):
    name, method, template, body, entity, action = route
    headers = await _headers_for(db_session, role, project_id=pt_records["project"]["id"])
    path = template.format(
        project=pt_records["project"]["id"],
        task=pt_records["task"]["id"],
        task_type=pt_records["task_type"]["id"],
        category=pt_records["category"]["id"],
        member=pt_records["member"]["id"],
        link=pt_records["link"]["id"],
        extra_task=pt_records["extra_task"]["id"],
        extra_task_type=pt_records["extra_task_type"]["id"],
        admin_id=admin_id,
    )
    payload = (
        {k: (v.format(admin_id=admin_id) if isinstance(v, str) else v) for k, v in body.items()}
        if body
        else None
    )

    response = await client.request(method, path, json=payload, headers=headers)

    if _allowed(role, entity, action):
        assert response.status_code < 400, f"{name} [{role.value}]: {response.status_code} {response.text[:200]}"
    else:
        assert response.status_code == 403, f"{name} [{role.value}]: {response.status_code}"
