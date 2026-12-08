"""The login payload and route-level checks must agree for built-in and custom roles."""

from __future__ import annotations

from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.application.services.access_control.rbac_service import RBACAppService
from app.application.services.access_control.rbac_service import VALID_ACTIONS
from app.core.framework.models.auth import EntityPermission, Role, User
from app.core.permissions import is_superuser_role
from app.core.roles import RoleCode
from app.core.security import hash_password
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles
from app.infrastructure.database.repositories.auth_repository import AuthRepository

PASSWORD = "secret-password-123"
FLAG_TO_ACTION = {
    "can_read": "read",
    "can_create": "create",
    "can_update": "update",
    "can_delete": "delete",
    "can_import": "import",
}


@pytest_asyncio.fixture
async def seeded(db_session):
    await seed_roles(db_session)
    await seed_entity_permissions(db_session)


async def _login_with_role(db_session, client, role: Role):
    user = User(
        id=str(uuid4()),
        username=f"agree-{uuid4().hex[:8]}",
        email=f"agree-{uuid4().hex[:8]}@example.com",
        full_name="Agreement",
        hashed_password=hash_password(PASSWORD),
        is_active=True,
        is_superuser=False,
    )
    user.roles.append(role)
    db_session.add(user)
    await db_session.commit()
    response = await client.post("/api/auth/login", data={"username": user.username, "password": PASSWORD})
    assert response.status_code == 200
    return user, response.json()["permissions"]


async def _assert_agreement(db_session, user, payload):
    rbac = RBACAppService(AuthRepository(db_session))
    role_ids = [role.id for role in user.roles]
    is_superuser = is_superuser_role([role.code for role in user.roles], user.is_superuser)
    entities = set(payload) | {row.entity_name for row in (await db_session.scalars(select(EntityPermission))).all()}
    for entity in entities:
        flags = payload.get(entity, {})
        for flag, action in FLAG_TO_ACTION.items():
            assert action in VALID_ACTIONS
            expected = bool(flags.get(flag, False))
            actual = await rbac.check_permission(user.id, entity, action, role_ids, is_superuser=is_superuser)
            assert actual == expected, f"{entity}.{action}: payload={expected} rbac={actual}"


@pytest.mark.asyncio
@pytest.mark.parametrize("role", list(RoleCode), ids=lambda r: r.value)
async def test_builtin_role_payload_matches_route_checks(role, seeded, db_session, client):
    role_row = await db_session.scalar(select(Role).where(Role.code == role.value))
    user, payload = await _login_with_role(db_session, client, role_row)
    await _assert_agreement(db_session, user, payload)
    if is_superuser_role([role.value]):
        for entity, flags in payload.items():
            assert all(flags[f] for f in FLAG_TO_ACTION), entity


@pytest.mark.asyncio
async def test_custom_role_payload_matches_route_checks(seeded, db_session, client):
    custom = Role(id=str(uuid4()), code=f"custom_{uuid4().hex[:6]}", name=f"Custom {uuid4().hex[:6]}", is_active=True)
    db_session.add(custom)
    await db_session.flush()
    db_session.add(EntityPermission(id=str(uuid4()), role_id=custom.id, entity_name="project", can_read=True, can_create=True, row_scope="all"))
    await db_session.commit()
    user, payload = await _login_with_role(db_session, client, custom)
    await _assert_agreement(db_session, user, payload)
