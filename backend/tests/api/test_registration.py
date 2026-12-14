"""Invite-only registration API tests: submission, then administrator approval or rejection."""
from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.application.services.registration_service import RegistrationService, SUBMITTED_INVITATION
from app.core.framework.models.auth import User
from app.core.security import hash_password
from app.modules.collaboration_audit.models.oc_audit_log import OcAuditLog

pytestmark = pytest.mark.asyncio

PASSWORD = "correct horse battery"


async def create_invite(db_session: AsyncSession, email: str | None = None):
    return await RegistrationService(db_session).create_invitation(email or f"invitee-{uuid4().hex[:8]}@example.com")


async def submit(client, token: str, username: str | None = None, email: str | None = None):
    body = {
        "invite_token": token,
        "username": username or f"user-{uuid4().hex[:8]}",
        "full_name": "Registration Test User",
        "password": PASSWORD,
    }
    if email:
        body["email"] = email
    return await client.post("/api/auth/register", json=body)


async def test_submitted_registration_waits_for_admin_approval_then_signs_in(
    client, superuser_client, db_session
):
    result = await create_invite(db_session)

    validate = await client.post("/api/auth/register/validate-invite", json={"token": result.token})
    assert validate.status_code == 200
    assert validate.headers["cache-control"] == "no-store"
    assert result.token not in validate.text

    username = f"newuser-{uuid4().hex[:6]}"
    register = await submit(client, result.token, username)
    assert register.status_code == 200, register.text
    assert result.token not in register.text
    assert await db_session.scalar(select(User).where(User.username == username)) is None

    listed = await superuser_client.get("/api/admin/invites")
    row = next(r for r in listed.json()["data"]["invites"] if r["id"] == result.invite.id)
    assert row["status"] == "awaiting_approval"
    assert row["applicant"]["username"] == username
    assert "registration_url" not in row

    approved = await superuser_client.post(f"/api/admin/invites/{result.invite.id}/approve")
    assert approved.status_code == 200, approved.text
    assert approved.json()["data"]["status"] == "registered"

    user = await db_session.scalar(select(User).options(selectinload(User.roles)).where(User.username == username))
    assert user is not None
    assert user.is_active is True
    assert user.is_superuser is False
    assert user.roles == []
    assert user.email == result.invite.email

    actions = (
        await db_session.scalars(select(OcAuditLog.action).where(OcAuditLog.reference_id == result.invite.id))
    ).all()
    assert "registration_submitted" in actions
    assert "registration_approved" in actions

    by_username = await client.post("/api/auth/login", data={"username": username, "password": PASSWORD})
    assert by_username.status_code == 200, by_username.text
    by_email = await client.post("/api/auth/login", data={"username": user.email, "password": PASSWORD})
    assert by_email.status_code == 200, by_email.text

    reused = await client.post("/api/auth/register/validate-invite", json={"token": result.token})
    assert reused.status_code == 400


async def test_rejected_registration_never_creates_an_account(client, superuser_client, db_session):
    result = await create_invite(db_session)
    username = f"rejected-{uuid4().hex[:6]}"
    assert (await submit(client, result.token, username)).status_code == 200

    rejected = await superuser_client.post(f"/api/admin/invites/{result.invite.id}/reject")
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["data"]["status"] == "revoked"

    assert (await client.post("/api/auth/register/validate-invite", json={"token": result.token})).status_code == 400
    assert await db_session.scalar(select(User).where(User.username == username)) is None
    assert (await superuser_client.post(f"/api/admin/invites/{result.invite.id}/approve")).status_code == 400


async def test_submitted_invite_cannot_be_submitted_twice(client, db_session):
    result = await create_invite(db_session)
    assert (await submit(client, result.token)).status_code == 200

    again = await submit(client, result.token)
    assert again.status_code == 400

    validate = await client.post("/api/auth/register/validate-invite", json={"token": result.token})
    assert validate.status_code == 400
    assert validate.json()["message"] == SUBMITTED_INVITATION


async def test_approval_fails_when_username_is_taken_meanwhile(client, superuser_client, db_session):
    result = await create_invite(db_session)
    username = f"taken-{uuid4().hex[:6]}"
    assert (await submit(client, result.token, username)).status_code == 200

    db_session.add(
        User(
            username=username,
            email=f"other-{uuid4().hex[:6]}@example.com",
            full_name="Other Person",
            hashed_password=hash_password(PASSWORD),
            is_active=True,
            is_superuser=False,
        )
    )
    await db_session.commit()

    approved = await superuser_client.post(f"/api/admin/invites/{result.invite.id}/approve")
    assert approved.status_code == 409

    rejected = await superuser_client.post(f"/api/admin/invites/{result.invite.id}/reject")
    assert rejected.status_code == 200


async def test_revoking_a_submitted_registration_releases_its_username(client, superuser_client, db_session):
    username = f"shared-{uuid4().hex[:6]}"
    first = await create_invite(db_session)
    assert (await submit(client, first.token, username)).status_code == 200

    revoked = await superuser_client.post(f"/api/admin/invites/{first.invite.id}/revoke")
    assert revoked.status_code == 200

    second = await create_invite(db_session)
    assert (await submit(client, second.token, username)).status_code == 200


async def test_open_invite_requires_an_email_address(client, db_session):
    result = await RegistrationService(db_session).create_invitation(None)

    missing = await submit(client, result.token)
    assert missing.status_code == 400

    provided = await submit(client, result.token, email=f"person-{uuid4().hex[:6]}@example.com")
    assert provided.status_code == 200, provided.text


async def test_invalid_invite_is_rejected(client):
    response = await client.post("/api/auth/register/validate-invite", json={"token": "bad"})
    assert response.status_code == 400
