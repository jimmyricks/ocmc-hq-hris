"""Contract tests for the explicit identity routes: admin users and roles."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_admin_creates_lists_and_updates_a_user(superuser_client, record_id_factory):
    username = record_id_factory("user").replace("-", "_")
    created = await superuser_client.post(
        "/api/admin/users",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "full_name": "Identity Test",
            "password": "a-long-enough-password",
        },
    )
    user_id = created.json()["data"]["id"]

    listed = await superuser_client.get("/api/admin/users")
    updated = await superuser_client.put(f"/api/admin/users/{user_id}", json={"full_name": "Renamed User"})

    assert created.json()["status"] == "success"
    assert username in {row["username"] for row in listed.json()["data"]["users"]}
    assert updated.json()["data"]["full_name"] == "Renamed User"


@pytest.mark.asyncio
async def test_admin_rejects_a_short_password(superuser_client, record_id_factory):
    username = record_id_factory("user").replace("-", "_")

    response = await superuser_client.post(
        "/api/admin/users",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "full_name": "Short Password",
            "password": "short",
        },
    )

    assert response.status_code == 422 or response.json()["status"] == "error"


@pytest.mark.asyncio
async def test_admin_creates_and_deletes_a_role(superuser_client, record_id_factory):
    name = record_id_factory("role").replace("-", " ")
    created = await superuser_client.post(
        "/api/admin/roles",
        json={"name": name, "description": "Identity test role", "is_active": True},
    )
    role_id = created.json()["data"]["id"]

    deleted = await superuser_client.delete(f"/api/admin/roles/{role_id}")

    assert created.json()["data"]["code"] == name.lower().replace(" ", "_")
    assert deleted.json()["status"] == "success"


@pytest.mark.asyncio
async def test_administrator_role_cannot_be_deleted(superuser_client):
    roles = (await superuser_client.get("/api/admin/roles")).json()["data"]
    administrator = next(role for role in roles if role["code"] == "administrator")

    response = await superuser_client.delete(f"/api/admin/roles/{administrator['id']}")

    assert response.json()["status"] == "error"
