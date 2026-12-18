"""Shared fixtures for the backend test suite."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from uuid import uuid4

import pytest
import pytest_asyncio
from fastapi import Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("REFRESH_TOKEN_COOKIE_SECURE", "false")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

from app.core.framework.models.auth import Role, User
from app.core.loader import load_modules
from app.core.roles import RoleCode
from app.core.security import CurrentUser, get_current_user_from_token, hash_password


load_modules()

# Tests use minimum-cost Argon2 parameters: hashing correctness does not depend on
# cost, and production-strength parameters add ~100ms per hash/verify across hundreds
# of fixture setups for no benefit in a disposable test database.
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher
from app.core import security as _security

_security._password_hasher = PasswordHash((
    Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),
    BcryptHasher(),
))


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://localhost:5432/oc_hq_test",
)


async def truncate_all(conn) -> None:
    from app.core.database import Base

    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    await conn.execute(text(f"TRUNCATE {tables} CASCADE"))


@pytest.fixture
def disposable_test_database():
    """Refuse to truncate tables unless TEST_DATABASE_URL names a database ending in `_test`.

    The application database is never truncated by the suite.
    """
    if not make_url(TEST_DATABASE_URL).database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must name a disposable database ending in '_test'")


@pytest.fixture
def record_id_factory():
    """Return a helper that generates deterministic-enough unique test identifiers."""

    def factory(prefix: str) -> str:
        return f"{prefix}-{uuid4().hex[:8]}"

    return factory


@pytest.fixture
def query_counter(db_engine):
    """Collect every SQL statement executed on the test engine.

    Use ``len(query_counter)`` before and after a request to assert that the
    number of queries stays constant as row counts grow.
    """
    from sqlalchemy import event

    statements: list[str] = []

    def _record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    sync_engine = db_engine.sync_engine
    event.listen(sync_engine, "before_cursor_execute", _record)
    try:
        yield statements
    finally:
        event.remove(sync_engine, "before_cursor_execute", _record)


@pytest_asyncio.fixture
async def db_engine(disposable_test_database):
    """Create a shared async engine for the Postgres test database.

    The schema is expected to already exist (migrated with Alembic). Tables are
    truncated before each test so committed rows never leak between tests.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await truncate_all(conn)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncSession:
    """Yield a function-scoped async session and roll back uncommitted state after each test."""
    session_maker = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        try:
            yield session
        finally:
            await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """Yield an async HTTP client that uses the function-scoped database session."""
    from app.core import database as app_database
    from app.core.database import get_db
    from app.main import fastapi_app

    async def override_get_db(request: Request):
        request.state.database_engine = db_session.bind
        yield db_session

    await app_database.engine.dispose()
    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client
    fastapi_app.dependency_overrides.clear()
    await app_database.engine.dispose()


@pytest_asyncio.fixture
async def authenticated_user(db_session: AsyncSession, record_id_factory) -> User:
    """Create a function-scoped user record that can back authenticated HTTP tests."""
    role = Role(
        id=record_id_factory("role"),
        code=record_id_factory("role_code"),
        name=record_id_factory("Role"),
        description="Role for backend test authentication.",
        is_active=True,
    )
    user = User(
        id=record_id_factory("user"),
        username=record_id_factory("tester"),
        email=f"{uuid4().hex[:10]}@example.com",
        full_name="Backend Test User",
        hashed_password=hash_password("secret123"),
        is_active=True,
        is_superuser=True,
    )
    user.roles.append(role)
    db_session.add_all([role, user])
    await db_session.flush()
    return user


@pytest_asyncio.fixture
async def authenticated_client(client: AsyncClient, authenticated_user: User) -> AsyncClient:
    """Yield an async client that resolves the current user from an override instead of a JWT."""
    from app.main import fastapi_app

    async def override_current_user():
        return CurrentUser(
            id=authenticated_user.id,
            username=authenticated_user.username,
            roles=[role.code for role in authenticated_user.roles],
            role_ids=[role.id for role in authenticated_user.roles],
            is_superuser=authenticated_user.is_superuser,
        )

    fastapi_app.dependency_overrides[get_current_user_from_token] = override_current_user
    try:
        yield client
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)


# ---------------------------------------------------------------------------
# Superuser client: logs in with the real Administrator account so requests
# carry a valid JWT.  This fixture obtains a real token through the test
# client itself, so all requests share the same function-scoped database
# session and the session rollback still applies at test teardown.
# ---------------------------------------------------------------------------

ADMIN_USERNAME = "Administrator"
ADMIN_PASSWORD = uuid4().hex


@pytest_asyncio.fixture
async def superuser_client(client: AsyncClient, db_session: AsyncSession) -> AsyncClient:
    """Yield an async client that carries a real Administrator JWT.

    The token is obtained via /api/auth/login through the same test client,
    so all requests (login + entity actions) share the same function-scoped
    database session and the session rollback still applies at test teardown.
    """
    # Ensure the Administrator account exists in the test database
    from sqlalchemy import select

    admin = await db_session.execute(select(User).where(User.username == ADMIN_USERNAME))
    admin = admin.scalar_one_or_none()
    if not admin:
        admin_role = await db_session.execute(select(Role).where(Role.code == RoleCode.ADMINISTRATOR))
        admin_role = admin_role.scalar_one_or_none()
        if not admin_role:
            admin_role = Role(
                id=str(uuid4()),
                code=RoleCode.ADMINISTRATOR,
                name="Administrator",
                description="System administrator",
                is_active=True,
            )
            db_session.add(admin_role)
            await db_session.flush()
        admin = User(
            id=str(uuid4()),
            username=ADMIN_USERNAME,
            email=f"admin-{uuid4().hex[:8]}@example.com",
            full_name="Administrator",
            hashed_password=hash_password(ADMIN_PASSWORD),
            is_active=True,
            is_superuser=True,
        )
        admin.roles.append(admin_role)
        db_session.add(admin)
        await db_session.flush()
    else:
        admin.hashed_password = hash_password(ADMIN_PASSWORD)
        await db_session.flush()

    # /api/auth/login uses OAuth2PasswordRequestForm → must send form data
    response = await client.post(
        "/api/auth/login",
        data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200, (
        f"superuser_client: login failed with HTTP {response.status_code}: {response.text}"
    )
    payload = response.json()
    # Login returns {"access_token": "...", ...} at the top level
    token = payload.get("access_token")
    assert token, f"superuser_client: no access_token in login response: {payload}"

    client.headers = {**client.headers, "Authorization": f"Bearer {token}"}
    client.headers["X-Workspace-ID"] = "workspace-oc-clothing"
    return client