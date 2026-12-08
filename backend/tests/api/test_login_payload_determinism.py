"""The login payload must be byte-identical across sign-ins for every built-in role."""

from __future__ import annotations

import json
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.core.framework.models.auth import Role, User
from app.core.roles import RoleCode
from app.core.security import hash_password
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles

PASSWORD = "secret-password-123"
TOKEN_KEYS = {"access_token", "refresh_token", "token_type", "expires_in"}


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


def _canonical(payload: dict) -> str:
    return json.dumps({k: v for k, v in payload.items() if k not in TOKEN_KEYS}, sort_keys=True, separators=(",", ":"))


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_login_payload_is_byte_identical_across_sign_ins(role, seeded, db_session, client):
    row = await db_session.scalar(select(Role).where(Role.code == role.value))
    user = User(id=str(uuid4()), username=f"det-{uuid4().hex[:8]}", email=f"det-{uuid4().hex[:8]}@example.com",
                full_name="Determinism", hashed_password=hash_password(PASSWORD), is_active=True, is_superuser=False)
    user.roles.append(row)
    db_session.add(user)
    await db_session.commit()

    first = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})
    second = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})

    assert first.status_code == second.status_code == 200
    assert _canonical(first.json()) == _canonical(second.json())
