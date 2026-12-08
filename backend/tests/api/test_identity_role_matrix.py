"""Role matrix for the explicit identity endpoints: users, roles, and workspaces.

Setup uses database fixtures. Only the route under test is called over HTTP.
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
from app.modules.workspaces.models import Workspace, WorkspaceMembership
from app.modules.workspaces.services import WorkspaceService

PASSWORD = "secret-password-123"
WORKSPACE_ID = "workspace-oc-music-school"
def is_administrator(role: RoleCode) -> bool:
    return role == RoleCode.ADMINISTRATOR


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)
    await WorkspaceService.seed_defaults(db_session)
    await db_session.commit()


async def _role(db_session, code: RoleCode) -> Role:
    return await db_session.scalar(select(Role).where(Role.code == code.value))


async def _user(db_session, roles: list[Role], *, username: str | None = None) -> User:
    suffix = uuid4().hex[:8]
    user = User(id=str(uuid4()), username=username or f"m-{suffix}", email=f"m-{suffix}@example.com",
                full_name="Matrix User", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.extend(roles)
    db_session.add(user)
    await db_session.flush()
    return user


async def _headers(db_session, role: RoleCode | Role) -> dict[str, str]:
    row = role if isinstance(role, Role) else await _role(db_session, role)
    user = await _user(db_session, [row])
    tokens = await open_session(db_session, user)
    await db_session.commit()
    return {"Authorization": f"Bearer {tokens.access_token}"}


async def _custom_role(db_session) -> Role:
    role = Role(id=str(uuid4()), code=f"custom_{uuid4().hex[:6]}", name=f"Custom {uuid4().hex[:6]}", is_active=True)
    db_session.add(role)
    await db_session.flush()
    return role


def _new_user_body() -> dict:
    suffix = uuid4().hex[:10]
    return {"username": f"new_{suffix}", "email": f"new_{suffix}@example.com",
            "full_name": "New User", "password": "a-long-enough-password"}


ENDPOINTS = [
    ("list_users", "GET", "/api/admin/users", None, 200),
    ("create_user", "POST", "/api/admin/users", "create", 200),
    ("update_user", "PUT", "/api/admin/users/{target}", {"full_name": "Renamed"}, 200),
    ("assign_role", "POST", "/api/admin/users/{target}/roles", "assign", 200),
    ("delete_user", "DELETE", "/api/admin/users/{target}", None, 200),
    ("list_roles", "GET", "/api/admin/roles", None, 200),
    ("create_role", "POST", "/api/admin/roles", {"name": "Matrix Role"}, 200),
    ("update_custom_role", "PUT", "/api/admin/roles/{custom}", {"name": "Renamed Custom"}, 200),
    ("delete_custom_role", "DELETE", "/api/admin/roles/{custom}", None, 200),
    ("update_workspace", "PATCH", f"/api/workspaces/{WORKSPACE_ID}", {"timezone": "UTC"}, 200),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
@pytest.mark.parametrize("name,method,path,body,ok_status", ENDPOINTS, ids=[e[0] for e in ENDPOINTS])
async def test_identity_endpoint_allowed_only_for_administrators(name, method, path, body, ok_status, role, seeded, db_session, client):
    headers = await _headers(db_session, role)
    target = await _user(db_session, [await _role(db_session, RoleCode.EMPLOYEE)])
    custom = await _custom_role(db_session)
    await db_session.commit()
    url = path.format(target=target.id, custom=custom.id)
    if body == "create":
        body = _new_user_body()
    elif body == "assign":
        body = {"role_id": (await _role(db_session, RoleCode.HR)).id}

    response = await client.request(method, url, json=body, headers=headers)

    if is_administrator(role):
        assert response.status_code == ok_status, response.text
    else:
        assert response.status_code == 403, f"{name} for {role.value}: {response.status_code}"


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_every_role_can_list_workspaces_but_sees_only_its_own(role, seeded, db_session, client):
    other = Workspace(id=f"ws-{uuid4().hex[:6]}", name="Other", slug=f"other-{uuid4().hex[:6]}",
                      color="#112233", timezone="UTC", is_active=True)
    db_session.add(other)
    headers = await _headers(db_session, role)
    await db_session.commit()

    response = await client.get("/api/workspaces", headers=headers)

    assert response.status_code == 200
    ids = {row["id"] for row in response.json()["data"]}
    assert (other.id in ids) == is_administrator(role)


@pytest.mark.asyncio
async def test_non_admin_cannot_switch_to_an_unassigned_workspace(seeded, db_session, client):
    home = await db_session.get(Workspace, WORKSPACE_ID)
    other = Workspace(id=f"ws-{uuid4().hex[:6]}", name="Elsewhere", slug=f"elsewhere-{uuid4().hex[:6]}",
                      color="#112233", timezone="UTC", is_active=True)
    db_session.add(other)
    user = await _user(db_session, [await _role(db_session, RoleCode.PROJECT_MANAGER)])
    db_session.add(WorkspaceMembership(id=str(uuid4()), workspace_id=home.id, user_id=user.id,
                                       membership_role="supervisor", is_home=True, is_active=True))
    tokens = await open_session(db_session, user)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {tokens.access_token}"}

    allowed = await client.post("/api/workspaces/context", json={"workspace_id": home.id}, headers=headers)
    denied = await client.post("/api/workspaces/context", json={"workspace_id": other.id}, headers=headers)

    assert allowed.status_code == 200
    assert denied.status_code == 403


@pytest.mark.asyncio
async def test_employee_cannot_change_their_own_record_through_admin_routes(seeded, db_session, client):
    employee = await _user(db_session, [await _role(db_session, RoleCode.EMPLOYEE)])
    tokens = await open_session(db_session, employee)
    await db_session.commit()

    response = await client.put(f"/api/admin/users/{employee.id}", json={"full_name": "Self Edit"},
                                headers={"Authorization": f"Bearer {tokens.access_token}"})

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_custom_role_can_be_renamed_and_deleted_by_administrator(seeded, db_session, superuser_client):
    custom = await _custom_role(db_session)
    await db_session.commit()

    renamed = await superuser_client.put(f"/api/admin/roles/{custom.id}", json={"name": "Renamed Custom Role"})
    deleted = await superuser_client.delete(f"/api/admin/roles/{custom.id}")

    assert renamed.status_code == 200 and renamed.json()["data"]["name"] == "Renamed Custom Role"
    assert renamed.json()["data"]["is_builtin"] is False
    assert deleted.json()["status"] == "success"


@pytest.mark.asyncio
async def test_invalid_user_body_returns_422(seeded, superuser_client):
    body = _new_user_body()
    del body["password"]

    response = await superuser_client.post("/api/admin/users", json=body)

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_server_controlled_fields_in_bodies_are_ignored(seeded, superuser_client):
    body = _new_user_body() | {"id": "forced-id", "hashed_password": "x", "password_changed_at": "2000-01-01T00:00:00"}

    created = await superuser_client.post("/api/admin/users", json=body)

    data = created.json()["data"]
    assert created.status_code == 200
    assert data["id"] != "forced-id"
    assert "hashed_password" not in data and "password" not in data


@pytest.mark.asyncio
async def test_role_code_and_builtin_flag_cannot_be_set_by_the_client(seeded, superuser_client):
    created = await superuser_client.post(
        "/api/admin/roles", json={"name": "Clean Role", "code": "administrator", "is_builtin": True},
    )

    assert created.status_code == 200
    assert created.json()["data"]["code"] == "clean_role"
    assert created.json()["data"]["is_builtin"] is False


@pytest.mark.asyncio
async def test_workspace_update_rejects_server_controlled_fields(seeded, superuser_client):
    response = await superuser_client.patch(f"/api/workspaces/{WORKSPACE_ID}", json={"id": "other", "timezone": "UTC"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_password_never_appears_in_any_identity_response(seeded, db_session, superuser_client):
    target = await _user(db_session, [await _role(db_session, RoleCode.EMPLOYEE)])
    await db_session.commit()

    responses = [
        await superuser_client.get("/api/admin/users"),
        await superuser_client.post("/api/admin/users", json=_new_user_body()),
        await superuser_client.put(f"/api/admin/users/{target.id}", json={"full_name": "No Password Echo"}),
    ]

    for response in responses:
        assert response.status_code == 200
        text = response.text
        assert "hashed_password" not in text
        assert "secret-password-123" not in text
        assert "a-long-enough-password" not in text
