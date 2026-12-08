"""Role tests for auth endpoints: sign-in, session identity, and the admin-only area."""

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


async def _user(db_session, role_code: RoleCode | None, *, active: bool = True) -> User:
    user = User(
        id=str(uuid4()),
        username=f"u-{uuid4().hex[:8]}",
        email=f"u-{uuid4().hex[:8]}@example.com",
        full_name="Role Test",
        hashed_password=hash_password(PASSWORD),
        is_active=active,
        is_superuser=False,
    )
    if role_code is not None:
        user.roles.append(await db_session.scalar(select(Role).where(Role.code == role_code.value)))
    db_session.add(user)
    await db_session.commit()
    return user


async def _login(client, user: User):
    return await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_sign_in_reports_the_role_code(role, seeded, db_session, client):
    user = await _user(db_session, role)

    response = await _login(client, user)

    assert response.status_code == 200
    assert role.value in response.json()["user"]["roles"]


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_session_identity_resolves_for_every_role(role, seeded, db_session, client):
    user = await _user(db_session, role)
    token = (await _login(client, user)).json()["access_token"]

    response = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["user"]["id"] == user.id


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_admin_user_list_is_limited_to_administrators(role, seeded, db_session, client):
    user = await _user(db_session, role)
    token = (await _login(client, user)).json()["access_token"]

    response = await client.get("/api/admin/users", headers={"Authorization": f"Bearer {token}"})

    if role == RoleCode.ADMINISTRATOR:
        assert response.status_code == 200
    else:
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_deactivated_user_cannot_sign_in(seeded, db_session, client):
    user = await _user(db_session, RoleCode.EMPLOYEE, active=False)

    response = await _login(client, user)

    assert response.status_code == 401
