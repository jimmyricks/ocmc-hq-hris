"""Role tests for session endpoints: refresh, logout, validate, and admin password changes."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.core.security import hash_password
from app.core.seeds.roles import seed_roles

PASSWORD = "secret-password-123"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)


async def _user_with_role(db_session, role_code: RoleCode) -> User:
    role = await db_session.scalar(select(Role).where(Role.code == role_code.value))
    user = User(id=str(uuid4()), username=f"s-{uuid4().hex[:8]}", email=f"s-{uuid4().hex[:8]}@example.com",
                full_name="Session", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.append(role)
    db_session.add(user)
    await db_session.commit()
    return user


async def _login(client, user: User) -> str:
    response = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_refresh_and_validate_work_for_every_role(role, seeded, db_session, client):
    user = await _user_with_role(db_session, role)
    await _login(client, user)

    refreshed = await client.post("/api/auth/refresh", json={})
    token = refreshed.json()["access_token"]
    validated = await client.get("/api/auth/validate", headers={"Authorization": f"Bearer {token}"})

    assert refreshed.status_code == 200
    assert validated.status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_logout_ends_the_session_for_every_role(role, seeded, db_session, client):
    user = await _user_with_role(db_session, role)
    await _login(client, user)

    logout = await client.post("/api/auth/logout")
    after = await client.post("/api/auth/refresh", json={})

    assert logout.status_code == 200
    assert after.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_only_administrators_can_change_another_users_password(role, seeded, db_session, client, superuser_client):
    caller = await _user_with_role(db_session, role)
    target = await _user_with_role(db_session, RoleCode.EMPLOYEE)
    token = await _login(client, caller)

    response = await client.put(
        f"/api/admin/users/{target.id}",
        json={"password": "a-brand-new-password"},
        headers={"Authorization": f"Bearer {token}"},
    )

    if role == RoleCode.ADMINISTRATOR:
        assert response.status_code == 200
    else:
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_password_change_revokes_the_target_session(seeded, db_session, client, superuser_client):
    target = await _user_with_role(db_session, RoleCode.EMPLOYEE)
    await _login(client, target)

    changed = await superuser_client.put(f"/api/admin/users/{target.id}", json={"password": "a-brand-new-password"})
    after = await client.post("/api/auth/refresh", json={})

    assert changed.status_code == 200
    assert after.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_boot_payload_is_served_for_every_role(role, seeded, db_session, client):
    user = await _user_with_role(db_session, role)
    token = await _login(client, user)

    response = await client.get("/api/auth/boot", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.id
    assert "permissions" in response.json()
