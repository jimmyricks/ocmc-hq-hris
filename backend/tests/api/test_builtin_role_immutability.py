"""Built-in roles are defined in code and read-only; custom roles are editable and take effect."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.application.services.access_control.rbac_service import RBACAppService
from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.core.security import hash_password
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.infrastructure.database.repositories.auth_repository import AuthRepository

PASSWORD = "secret-password-123"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


async def _role_id(db_session, code: RoleCode) -> str:
    return (await db_session.scalar(select(Role).where(Role.code == code.value))).id


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_builtin_role_cannot_be_renamed_or_deleted(role, seeded, db_session, superuser_client):
    role_id = await _role_id(db_session, role)

    renamed = await superuser_client.put(f"/api/admin/roles/{role_id}", json={"name": "Renamed Role"})
    deleted = await superuser_client.delete(f"/api/admin/roles/{role_id}")

    if role == RoleCode.ADMINISTRATOR:
        assert renamed.json()["status"] == "error" and deleted.json()["status"] == "error"
    else:
        assert renamed.status_code == 403 and "defined in code" in renamed.json()["detail"]
        assert deleted.status_code == 403
    assert (await db_session.get(Role, role_id)).name != "Renamed Role"


@pytest.mark.asyncio
async def test_builtin_role_permissions_cannot_be_changed(seeded, db_session, superuser_client):
    role_id = await _role_id(db_session, RoleCode.HR)

    matrix = await superuser_client.put(f"/api/admin/permissions/role/{role_id}", json={"payroll_period": {"can_delete": True}})
    single = await superuser_client.post(
        "/api/admin/permissions/set",
        params={"role_id": role_id, "entity_name": "project", "can_read": True, "can_delete": True},
    )

    assert matrix.status_code == 403
    assert single.status_code == 403


@pytest.mark.asyncio
async def test_builtin_role_cannot_be_changed_through_a_user(seeded, db_session, superuser_client):
    hr = await db_session.scalar(select(Role).where(Role.code == RoleCode.HR.value))
    user = User(id=str(uuid4()), username=f"hr-{uuid4().hex[:6]}", email=f"hr-{uuid4().hex[:6]}@example.com",
                full_name="HR", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.append(hr)
    db_session.add(user)
    await db_session.commit()

    response = await superuser_client.post(
        "/api/admin/users/permissions/set",
        params={"user_id": user.id, "entity_name": "project", "can_read": True, "can_delete": True},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_custom_role_edit_reaches_login_payload_and_route_checks(seeded, db_session, superuser_client, client):
    custom = Role(id=str(uuid4()), code=f"ops_{uuid4().hex[:6]}", name=f"Ops {uuid4().hex[:6]}", is_active=True)
    db_session.add(custom)
    await db_session.flush()
    user = User(id=str(uuid4()), username=f"ops-{uuid4().hex[:6]}", email=f"ops-{uuid4().hex[:6]}@example.com",
                full_name="Ops", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.append(custom)
    db_session.add(user)
    await db_session.commit()

    edited = await superuser_client.post(
        "/api/admin/permissions/set",
        params={"role_id": custom.id, "entity_name": "project", "can_read": True, "can_delete": True},
    )
    login = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})

    assert edited.status_code == 200
    assert login.json()["permissions"]["project"]["can_delete"] is True
    rbac = RBACAppService(AuthRepository(db_session))
    assert await rbac.check_permission(user.id, "project", "delete", [custom.id], is_superuser=False) is True
    assert await rbac.check_permission(user.id, "project", "create", [custom.id], is_superuser=False) is False
