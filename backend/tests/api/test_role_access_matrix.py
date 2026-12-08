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
from app.modules.workspaces.models import WorkspaceMembership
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


async def _headers_for(db_session, role_code: RoleCode) -> dict[str, str]:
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
    db_session.add(WorkspaceMembership(id=str(uuid4()), workspace_id="workspace-oc-music-school", user_id=user.id, membership_role="supervisor", is_home=True, is_active=True))
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}", "X-Workspace-ID": "workspace-oc-music-school"}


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
