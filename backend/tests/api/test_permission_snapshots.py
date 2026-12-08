"""Phase 0 snapshots: seeded permission matrix and per-role login payloads.

Each test runs against its own temporary SQLite database so seeded rows never
leak into the shared suite database. Regenerate the committed fixtures with:

    UPDATE_SNAPSHOTS=1 pytest tests/api/test_permission_snapshots.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from tests.conftest import TEST_DATABASE_URL, truncate_all
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.framework.models.auth import EntityPermission, Role, User
from app.core.security import hash_password
from app.core.seeds.permissions import seed_entity_permissions
from app.core.seeds.roles import seed_roles

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
UPDATE = os.getenv("UPDATE_SNAPSHOTS") == "1"
PERMISSION_FIELDS = [
    "can_read", "can_create", "can_update", "can_delete", "can_select",
    "can_export", "can_import", "in_sidebar", "row_scope",
]
TOKEN_KEYS = {"access_token", "refresh_token", "token_type", "expires_in"}


def _compare_or_write(path: Path, data) -> None:
    text = json.dumps(data, indent=2, sort_keys=True, default=str) + "\n"
    if UPDATE:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return
    assert path.exists(), f"missing snapshot {path}; run with UPDATE_SNAPSHOTS=1"
    assert path.read_text() == text, f"snapshot drift in {path.name}"


@pytest.fixture(autouse=True)
def isolated_branding(tmp_path, monkeypatch):
    """Keep the login payload independent of the developer's uploads/settings/branding.json.

    The snapshots record the organization name below. The file is written into a per-test
    directory, so the test does not read or depend on any local runtime file.
    """
    settings_dir = tmp_path / "settings"
    settings_dir.mkdir()
    (settings_dir / "branding.json").write_text(
        json.dumps({"organization_name": "EAM 2.1", "description": "", "logo_url": None}),
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))


@pytest_asyncio.fixture
async def seeded_session(tmp_path):
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await truncate_all(conn)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session
    await engine.dispose()


@pytest.mark.asyncio
async def test_seeded_permission_matrix_snapshot(seeded_session: AsyncSession):
    await seed_roles(seeded_session)
    await seed_entity_permissions(seeded_session)

    roles = (await seeded_session.scalars(select(Role).order_by(Role.code))).all()
    role_names = {role.id: role.name for role in roles}
    rows = sorted(
        (
            {"role": role_names[p.role_id], "entity": p.entity_name,
             **{field: getattr(p, field) for field in PERMISSION_FIELDS}}
            for p in (await seeded_session.scalars(select(EntityPermission))).all()
        ),
        key=lambda row: (row["role"], row["entity"]),
    )
    _compare_or_write(
        FIXTURES / "permissions_snapshot.json",
        {"roles": sorted(role_names.values()), "entity_permissions": rows},
    )


@pytest.mark.asyncio
async def test_login_payload_snapshot_per_role(seeded_session: AsyncSession):
    from app.main import fastapi_app

    await seed_roles(seeded_session)
    await seed_entity_permissions(seeded_session)
    roles = (await seeded_session.scalars(select(Role).order_by(Role.code))).all()
    for role in roles:
        seeded_session.add(User(
            id=f"snap-user-{role.name.lower()}",
            username=f"snap_{role.name.lower()}",
            email=f"snap_{role.name.lower()}@example.com",
            full_name=f"Snapshot {role.name}",
            hashed_password=hash_password("secret123"),
            is_active=True,
            is_superuser=False,
            roles=[role],
        ))
    await seeded_session.commit()

    async def override_get_db():
        yield seeded_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    try:
        transport = ASGITransport(app=fastapi_app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as http:
            for role in roles:
                response = await http.post(
                    "/api/auth/login",
                    data={"username": f"snap_{role.name.lower()}", "password": "secret123"},
                )
                assert response.status_code == 200, response.text
                payload = {k: v for k, v in response.json().items() if k not in TOKEN_KEYS}
                _compare_or_write(
                    FIXTURES / f"login_permissions_{role.code}.json",
                    payload,
                )
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
