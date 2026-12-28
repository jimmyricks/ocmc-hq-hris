"""Contract tests for admin invitation management endpoints."""

from __future__ import annotations

import re

import pytest
from sqlalchemy import select

from app.core.framework.models.auth import RegistrationInvite
from app.modules.collaboration_audit.models.oc_audit_log import OcAuditLog

pytestmark = pytest.mark.asyncio

TOKEN_RE = re.compile(r"token=([A-Za-z0-9_\-]+)")


async def test_admin_creates_lists_and_revokes_an_invite(superuser_client, db_session):
    created = await superuser_client.post(
        "/api/admin/invites", json={"email": "invited.person@example.com"}
    )
    assert created.status_code == 200, created.text
    data = created.json()["data"]
    assert data["email"] == "invited.person@example.com"
    assert data["status"] == "pending"
    url = data["registration_url"]
    token = TOKEN_RE.search(url).group(1)

    # The link works against the public validation endpoint.
    validated = await superuser_client.post("/api/auth/register/validate-invite", json={"token": token})
    assert validated.status_code == 200
    assert validated.json()["email"] == "invited.person@example.com"

    # List tracks the invite; the stored record never contains the raw token.
    listed = await superuser_client.get("/api/admin/invites")
    rows = listed.json()["data"]["invites"]
    row = next(r for r in rows if r["id"] == data["id"])
    assert row["status"] == "pending"
    assert "registration_url" not in row
    invite = await db_session.scalar(select(RegistrationInvite).where(RegistrationInvite.id == data["id"]))
    assert token not in invite.token_hash

    # Ledger: creation is audited with the admin as actor.
    actions = (
        await db_session.scalars(select(OcAuditLog.action).where(OcAuditLog.reference_id == data["id"]))
    ).all()
    assert "registration_invite_created" in actions

    # Revoke blocks further validation.
    revoked = await superuser_client.post(f"/api/admin/invites/{data['id']}/revoke")
    assert revoked.status_code == 200
    assert revoked.json()["data"]["status"] == "revoked"
    invalid = await superuser_client.post("/api/auth/register/validate-invite", json={"token": token})
    assert invalid.status_code == 400
    actions = (
        await db_session.scalars(select(OcAuditLog.action).where(OcAuditLog.reference_id == data["id"]))
    ).all()
    assert "registration_invite_revoked" in actions


async def test_admin_rotates_an_invite_link(superuser_client, db_session):
    created = await superuser_client.post(
        "/api/admin/invites", json={"email": "rotate.me@example.com"}
    )
    assert created.status_code == 200, created.text
    data = created.json()["data"]
    original_token = TOKEN_RE.search(data["registration_url"]).group(1)

    rotated = await superuser_client.post(f"/api/admin/invites/{data['id']}/rotate-link")
    assert rotated.status_code == 200, rotated.text
    rotated_data = rotated.json()["data"]
    assert rotated_data["status"] == "pending"
    new_token = TOKEN_RE.search(rotated_data["registration_url"]).group(1)
    assert new_token != original_token

    # The old link dies immediately; the new link validates.
    old = await superuser_client.post("/api/auth/register/validate-invite", json={"token": original_token})
    assert old.status_code == 400
    new = await superuser_client.post("/api/auth/register/validate-invite", json={"token": new_token})
    assert new.status_code == 200
    assert new.json()["email"] == "rotate.me@example.com"

    # Rotation is audited with the admin as actor.
    actions = (
        await db_session.scalars(select(OcAuditLog.action).where(OcAuditLog.reference_id == data["id"]))
    ).all()
    assert "registration_invite_link_regenerated" in actions

    # Revoked invites cannot be rotated.
    await superuser_client.post(f"/api/admin/invites/{data['id']}/revoke")
    revoked = await superuser_client.post(f"/api/admin/invites/{data['id']}/rotate-link")
    assert revoked.status_code == 400

    # Unknown invites cannot be rotated.
    missing = await superuser_client.post("/api/admin/invites/does-not-exist/rotate-link")
    assert missing.status_code == 400


async def test_non_admin_cannot_manage_invites(client):
    from app.core.security import CurrentUser, get_current_user_from_token
    from app.main import fastapi_app

    async def override_current_user():
        return CurrentUser(id="plain-user", username="plain", roles=["employee"], role_ids=[])

    fastapi_app.dependency_overrides[get_current_user_from_token] = override_current_user
    try:
        created = await client.post("/api/admin/invites", json={"email": "x@example.com"})
        listed = await client.get("/api/admin/invites")
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)
    assert created.status_code == 403
    assert listed.status_code == 403


async def test_unauthenticated_cannot_manage_invites(client):
    created = await client.post("/api/admin/invites", json={"email": "x@example.com"})
    assert created.status_code == 401


async def test_non_admin_cannot_approve_or_reject_registrations(client):
    from app.core.security import CurrentUser, get_current_user_from_token
    from app.main import fastapi_app

    async def override_current_user():
        return CurrentUser(id="plain-user", username="plain", roles=["employee"], role_ids=[])

    fastapi_app.dependency_overrides[get_current_user_from_token] = override_current_user
    try:
        approved = await client.post("/api/admin/invites/any-id/approve")
        rejected = await client.post("/api/admin/invites/any-id/reject")
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)
    assert approved.status_code == 403
    assert rejected.status_code == 403
