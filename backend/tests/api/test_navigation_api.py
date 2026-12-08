"""Sidebar navigation is filtered by effective permissions, including custom roles edited in the admin API."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.navigation import NAV_ITEMS
from app.core.security import hash_password
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles

PASSWORD = "secret-password-123"


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


async def _custom_user(db_session):
    role = Role(id=str(uuid4()), code=f"nav_{uuid4().hex[:6]}", name=f"Nav {uuid4().hex[:6]}", is_active=True)
    db_session.add(role)
    await db_session.flush()
    user = User(id=str(uuid4()), username=f"nav-{uuid4().hex[:6]}", email=f"nav-{uuid4().hex[:6]}@example.com",
                full_name="Nav", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.append(role)
    db_session.add(user)
    await db_session.commit()
    return role, user


async def _sidebar_names(client, user) -> set[str]:
    login = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})
    token = login.json()["access_token"]
    response = await client.get("/api/meta", headers={"Authorization": f"Bearer {token}"})
    return {item["name"] for item in response.json()["data"]}


@pytest.mark.asyncio
async def test_custom_role_sidebar_follows_admin_edits(seeded, db_session, superuser_client, client):
    role, user = await _custom_user(db_session)
    assert "project" not in await _sidebar_names(client, user)

    await superuser_client.post(
        "/api/admin/permissions/set",
        params={"role_id": role.id, "entity_name": "project", "can_read": True, "in_sidebar": True},
    )
    assert "project" in await _sidebar_names(client, user)

    await superuser_client.post(
        "/api/admin/permissions/set",
        params={"role_id": role.id, "entity_name": "project", "can_read": True, "in_sidebar": False},
    )
    assert "project" not in await _sidebar_names(client, user)


@pytest.mark.asyncio
async def test_administrator_sidebar_lists_every_navigation_item(seeded, superuser_client):
    response = await superuser_client.get("/api/meta")
    names = {item["name"] for item in response.json()["data"]}

    assert names == {item.name for item in NAV_ITEMS if item.name != "user_task_rate"}
