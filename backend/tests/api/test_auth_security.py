"""Authentication security: tokens, sessions, refresh rotation, lockout, and credential exposure."""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.core.security import open_session

PASSWORD = "secret123"
NEW_PASSWORD = "a-much-longer-password-1"


async def _login(client, user):
    response = await client.post(
        "/api/auth/login",
        data={"username": user.username, "password": PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_refresh_token_is_rejected_as_bearer(client, db_session, authenticated_user):
    """Assert a refresh token cannot authenticate API requests."""
    tokens = await open_session(db_session, authenticated_user)
    await db_session.commit()

    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {tokens.refresh_token}"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_deactivated_user_token_is_rejected(client, db_session, authenticated_user):
    """Assert an access token stops working once its user is deactivated."""
    tokens = await open_session(db_session, authenticated_user)
    await db_session.commit()
    authenticated_user.is_active = False
    await db_session.commit()

    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {tokens.access_token}"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_the_access_token(client, authenticated_user):
    """Assert signing out revokes the session behind the access token."""
    access_token = await _login(client, authenticated_user)

    logout = await client.post("/api/auth/logout")
    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert logout.status_code == 200
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rotates_and_reuse_revokes_the_session(client, authenticated_user):
    """Assert a reused refresh token revokes the session, including the newest token."""
    await _login(client, authenticated_user)
    first_refresh = client.cookies.get("refresh_token")

    rotated = await client.post("/api/auth/refresh")
    second_refresh = client.cookies.get("refresh_token")

    client.cookies.set("refresh_token", first_refresh)
    reused = await client.post("/api/auth/refresh")
    client.cookies.set("refresh_token", second_refresh)
    after_reuse = await client.post("/api/auth/refresh")

    assert rotated.status_code == 200
    assert second_refresh != first_refresh
    assert reused.status_code == 401
    assert after_reuse.status_code == 401


@pytest.mark.asyncio
async def test_repeated_failed_logins_lock_the_account(client, authenticated_user):
    """Assert the account is locked after the configured number of failed attempts."""
    for _ in range(settings.LOGIN_MAX_FAILED_ATTEMPTS):
        await client.post(
            "/api/auth/login",
            data={"username": authenticated_user.username, "password": "wrong-password"},
        )

    locked = await client.post(
        "/api/auth/login",
        data={"username": authenticated_user.username, "password": PASSWORD},
    )

    assert locked.status_code == 429
    assert "Retry-After" in locked.headers


@pytest.mark.asyncio
async def test_password_change_revokes_existing_sessions(client, authenticated_user):
    """Assert changing the password signs out every existing session."""
    access_token = await _login(client, authenticated_user)

    changed = await client.put(
        "/api/profile/password",
        json={
            "current_password": PASSWORD,
            "new_password": NEW_PASSWORD,
            "confirm_password": NEW_PASSWORD,
        },
        headers={"Authorization": f"Bearer {access_token}"},
    )
    response = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert changed.json()["status"] == "success"
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_generic_user_list_never_returns_password_hashes(superuser_client):
    """Assert the generic user entity omits hashed_password from every row."""
    response = await superuser_client.get("/api/entity/user/list")

    assert response.status_code == 200
    rows = response.json()["data"]
    assert rows
    assert all("hashed_password" not in row for row in rows)


@pytest.mark.asyncio
async def test_create_admin_requires_setup_token(client):
    """Assert the first-admin endpoint refuses requests without the configured setup token."""
    response = await client.post(
        "/api/setup/create-admin",
        json={
            "username": "first-admin",
            "email": "first-admin@example.com",
            "full_name": "First Admin",
            "password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 403
