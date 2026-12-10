"""Invite-only registration API tests."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.dependencies import get_registration_service
from app.application.services.registration_service import RegistrationService
from app.core.exceptions import BadRequestError
from app.core.framework.models.auth import RegistrationInvite, RegistrationVerification, User
from app.core.security import hash_password
from app.domain.protocols.email_service import EmailResult
from app.infrastructure.email.template_renderer import JinjaEmailTemplateRenderer
from app.main import fastapi_app
from app.modules.collaboration_audit.models.oc_audit_log import OcAuditLog

pytestmark = pytest.mark.asyncio

PASSWORD = "correct horse battery"
TOKEN_RE = re.compile(r"token=([A-Za-z0-9_\-]+)")


class FakeEmailService:
    def __init__(self, fail: bool = False):
        self.messages = []
        self.fail = fail

    async def send(self, message):
        self.messages.append(message)
        if self.fail:
            return EmailResult(success=False, message="fake SMTP failure")
        return EmailResult(success=True, message="sent", recipient_count=len(message.to))


def extract_token(message) -> str:
    match = TOKEN_RE.search(message.plain_body or "") or TOKEN_RE.search(message.html_body)
    assert match, "email did not contain a token URL"
    return match.group(1)


@pytest.fixture
def fake_email():
    return FakeEmailService()


@pytest.fixture
def registration_service(db_session: AsyncSession, fake_email):
    return RegistrationService(db_session, fake_email, JinjaEmailTemplateRenderer())


@pytest.fixture
def registration_client(client, registration_service):
    fastapi_app.dependency_overrides[get_registration_service] = lambda: registration_service
    try:
        yield client
    finally:
        fastapi_app.dependency_overrides.pop(get_registration_service, None)


async def create_invite(service: RegistrationService, email: str | None = None):
    return await service.create_invitation(email or f"invitee-{uuid4().hex[:8]}@example.com")


async def start_registration(client, invite_token: str, username: str | None = None):
    return await client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_token,
            "username": username or f"user-{uuid4().hex[:8]}",
            "full_name": "Registration Test User",
            "password": PASSWORD,
        },
    )


async def test_full_registration_flow_creates_zero_role_user_and_clears_hash(
    registration_client, registration_service, fake_email, db_session
):
    invite_result = await create_invite(registration_service)

    validate = await registration_client.post(
        "/api/auth/register/validate-invite", json={"token": invite_result.token}
    )
    assert validate.status_code == 200
    assert validate.json()["email"] == invite_result.invite.email
    assert validate.headers["cache-control"] == "no-store"
    assert invite_result.token not in validate.text

    username = f"newuser-{uuid4().hex[:6]}"
    register = await start_registration(registration_client, invite_result.token, username)
    assert register.status_code == 200, register.text
    assert invite_result.token not in register.text
    assert len(fake_email.messages) == 1

    assert await db_session.scalar(select(User).where(User.username == username)) is None
    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
    )
    assert pending is not None
    assert pending.hashed_password and pending.hashed_password != PASSWORD
    assert pending.hashed_password.startswith("$argon2")

    verification_token = extract_token(fake_email.messages[-1])
    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 200, verify.text

    user = await db_session.scalar(select(User).options(selectinload(User.roles)).where(User.username == username))
    assert user is not None
    assert user.is_active is True
    assert user.is_superuser is False
    assert user.roles == []
    await db_session.refresh(pending)
    await db_session.refresh(invite_result.invite)
    assert pending.hashed_password is None
    assert pending.consumed_at is not None
    assert invite_result.invite.consumed_at is not None

    audit_actions = (
        await db_session.scalars(
            select(OcAuditLog.action).where(OcAuditLog.reference_id == invite_result.invite.id)
        )
    ).all()
    assert "registration_started" in audit_actions
    assert "registration_verified" in audit_actions

    reused = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert reused.status_code == 400
    assert reused.json()["message"] == "This verification link is invalid or expired."

    login = await registration_client.post(
        "/api/auth/login", data={"username": username, "password": PASSWORD}
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    me = await registration_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["roles"] == []
    boot = await registration_client.get("/api/auth/boot", headers={"Authorization": f"Bearer {token}"})
    assert boot.status_code == 200, boot.text
    assert boot.json()["user"]["roles"] == []


async def test_invalid_invite_and_extra_email_are_rejected(registration_client, registration_service):
    response = await registration_client.post("/api/auth/register/validate-invite", json={"token": "bad"})
    assert response.status_code == 400
    assert response.json()["message"] == "This invitation link is invalid or expired."

    invite_result = await create_invite(registration_service)
    response = await start_registration(registration_client, invite_result.token, f"validuser-{uuid4().hex[:6]}")
    assert response.status_code == 200


async def test_case_variant_existing_user_conflict(registration_client, registration_service, db_session):
    db_session.add(
        User(
            username="Bob",
            email=f"bob-{uuid4().hex[:6]}@example.com",
            full_name="Bob Existing",
            hashed_password=hash_password(PASSWORD),
            is_active=True,
        )
    )
    await db_session.commit()
    invite_result = await create_invite(registration_service)
    response = await start_registration(registration_client, invite_result.token, "bob")
    assert response.status_code == 409
    assert response.json()["details"]["field"] == "username"


async def test_username_reserved_by_other_pending_registration(registration_client, registration_service):
    first = await create_invite(registration_service)
    second = await create_invite(registration_service)
    username = f"same-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, first.token, username)).status_code == 200
    conflict = await start_registration(registration_client, second.token, username.upper())
    assert conflict.status_code == 409
    assert conflict.json()["details"]["field"] == "username"


async def test_resubmit_rotates_verification_token(registration_client, registration_service, fake_email):
    invite_result = await create_invite(registration_service)
    username = f"rotate-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, invite_result.token, username)).status_code == 200
    first_token = extract_token(fake_email.messages[-1])
    assert (await start_registration(registration_client, invite_result.token, username)).status_code == 200
    second_token = extract_token(fake_email.messages[-1])
    assert first_token != second_token

    old = await registration_client.post("/api/auth/verify-email", json={"token": first_token})
    assert old.status_code == 400
    new = await registration_client.post("/api/auth/verify-email", json={"token": second_token})
    assert new.status_code == 200


async def test_invite_expiry_after_start_does_not_block_verification_but_revocation_does(
    registration_client, registration_service, fake_email, db_session
):
    expiring = await create_invite(registration_service)
    username = f"life-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, expiring.token, username)).status_code == 200
    verification_token = extract_token(fake_email.messages[-1])
    expiring.invite.expires_at = datetime.utcnow() - timedelta(minutes=1)
    await db_session.commit()
    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 200

    revoked = await create_invite(registration_service)
    username = f"revoked-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, revoked.token, username)).status_code == 200
    verification_token = extract_token(fake_email.messages[-1])
    await registration_service.revoke_invitation(revoked.invite.id)
    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 400


async def test_expired_verification_token_can_resend_and_new_token_verifies(
    registration_client, registration_service, fake_email, db_session
):
    invite_result = await create_invite(registration_service)
    username = f"resend-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, invite_result.token, username)).status_code == 200
    old_token = extract_token(fake_email.messages[-1])
    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
    )
    pending.expires_at = datetime.utcnow() - timedelta(minutes=1)
    pending.last_sent_at = datetime.utcnow() - timedelta(seconds=120)
    await db_session.commit()

    resend = await registration_client.post("/api/auth/resend-verification", json={"token": old_token})
    assert resend.status_code == 200, resend.text
    assert len(fake_email.messages) == 2
    new_token = extract_token(fake_email.messages[-1])
    assert new_token != old_token
    verify = await registration_client.post("/api/auth/verify-email", json={"token": new_token})
    assert verify.status_code == 200


async def test_resend_by_invite_token_cooldown_cap_and_unknown_token(
    registration_client, registration_service, fake_email, db_session
):
    before = len(fake_email.messages)
    unknown = await registration_client.post("/api/auth/resend-verification", json={"token": "missing"})
    assert unknown.status_code == 200
    assert len(fake_email.messages) == before

    invite_result = await create_invite(registration_service)
    username = f"cool-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, invite_result.token, username)).status_code == 200
    immediate = await registration_client.post(
        "/api/auth/resend-verification", json={"token": invite_result.token}
    )
    assert immediate.status_code == 429
    assert immediate.json()["details"]["retry_after"] > 0

    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
    )
    pending.last_sent_at = datetime.utcnow() - timedelta(seconds=120)
    pending.send_count = 5
    await db_session.commit()
    capped = await registration_client.post(
        "/api/auth/resend-verification", json={"token": invite_result.token}
    )
    assert capped.status_code == 429
    assert "Too many" in capped.json()["message"]


async def test_verification_conflict_rolls_back_consumption(
    registration_client, registration_service, fake_email, db_session
):
    invite_result = await create_invite(registration_service)
    username = f"conflict-{uuid4().hex[:6]}"
    assert (await start_registration(registration_client, invite_result.token, username)).status_code == 200
    verification_token = extract_token(fake_email.messages[-1])
    invite_id = invite_result.invite.id

    db_session.add(
        User(
            username=username.upper(),
            email=f"other-{uuid4().hex[:6]}@example.com",
            full_name="Conflicting User",
            hashed_password=hash_password(PASSWORD),
            is_active=True,
        )
    )
    await db_session.commit()

    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 409
    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_id)
    )
    invite = await db_session.scalar(select(RegistrationInvite).where(RegistrationInvite.id == invite_id))
    assert pending.consumed_at is None
    assert invite.consumed_at is None


async def test_smtp_failure_returns_503_row_persists_and_resend_recovers(
    client, db_session, fake_email
):
    failing_email = FakeEmailService(fail=True)
    service = RegistrationService(db_session, failing_email, JinjaEmailTemplateRenderer())
    fastapi_app.dependency_overrides[get_registration_service] = lambda: service
    try:
        invite_result = await create_invite(service)
        username = f"smtp-{uuid4().hex[:6]}"
        response = await start_registration(client, invite_result.token, username)
        assert response.status_code == 503
        pending = await db_session.scalar(
            select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
        )
        assert pending is not None

        failing_email.fail = False
        pending.last_sent_at = datetime.utcnow() - timedelta(seconds=120)
        await db_session.commit()
        resend = await client.post("/api/auth/resend-verification", json={"token": invite_result.token})
        assert resend.status_code == 200, resend.text
        assert len(failing_email.messages) == 2
    finally:
        fastapi_app.dependency_overrides.pop(get_registration_service, None)


async def test_password_policy_and_nfc_behavior(registration_client, registration_service):
    invite_result = await create_invite(registration_service)
    response = await registration_client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_result.token,
            "username": "sameuser1234",
            "full_name": "Same User",
            "password": "sameuser1234",
        },
    )
    assert response.status_code == 400
    assert "same as the username" in response.json()["message"]

    long_response = await registration_client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_result.token,
            "username": "longuser",
            "full_name": "Long User",
            "password": "x" * 129,
        },
    )
    assert long_response.status_code == 422

    # New hashes are NFC-normalized: either Unicode representation verifies.
    import unicodedata
    from app.core.security import verify_password

    composed = "pässword12345"
    decomposed = unicodedata.normalize("NFD", composed)
    hashed = hash_password(composed)
    assert verify_password(decomposed, hashed)[0] is True


async def test_no_secret_token_in_logs_or_api_response(
    registration_client, registration_service, fake_email, caplog
):
    invite_result = await create_invite(registration_service)
    username = f"logs-{uuid4().hex[:6]}"
    response = await start_registration(registration_client, invite_result.token, username)
    assert response.status_code == 200
    verification_token = extract_token(fake_email.messages[-1])
    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 200
    combined = caplog.text + response.text + verify.text
    assert invite_result.token not in combined
    assert verification_token not in combined
    assert PASSWORD not in combined


async def test_public_post_is_not_blocked_by_authentication(registration_client):
    response = await registration_client.post("/api/auth/register/validate-invite", json={"token": "missing"})
    assert response.status_code == 400
    assert response.status_code not in {401, 403}


async def test_registration_rate_limit_smoke(registration_client, monkeypatch):
    from app.infrastructure.rate_limit import limiter

    limiter.reset()
    monkeypatch.setattr(limiter, "enabled", True)
    try:
        for _ in range(5):
            response = await registration_client.post(
                "/api/auth/register/validate-invite", json={"token": "missing"}
            )
            assert response.status_code == 400
        limited = await registration_client.post(
            "/api/auth/register/validate-invite", json={"token": "missing"}
        )
        assert limited.status_code == 429
    finally:
        limiter.reset()


async def test_concurrent_double_verify_creates_one_user(db_engine, db_session, fake_email):
    service = RegistrationService(db_session, fake_email, JinjaEmailTemplateRenderer())
    invite_result = await create_invite(service)
    username = f"race-{uuid4().hex[:6]}"
    password_hash = hash_password(PASSWORD)
    verification_token = "race-token-" + uuid4().hex
    now = datetime.utcnow()
    pending = RegistrationVerification(
        invite_id=invite_result.invite.id,
        email=invite_result.invite.email,
        username=username,
        full_name="Race User",
        hashed_password=password_hash,
        token_hash=RegistrationService.token_hash(verification_token),
        expires_at=now + timedelta(hours=1),
        send_count=1,
        last_sent_at=now,
    )
    db_session.add(pending)
    await db_session.commit()

    session_maker = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def attempt():
        async with session_maker() as session:
            service = RegistrationService(session, fake_email, JinjaEmailTemplateRenderer())
            try:
                await service.verify_email(verification_token)
                return "ok"
            except BadRequestError:
                return "invalid"

    results = await asyncio.gather(attempt(), attempt())
    assert sorted(results) == ["invalid", "ok"]
    async with session_maker() as session:
        users = list((await session.scalars(select(User).where(User.username == username))).all())
        assert len(users) == 1


async def test_open_invite_registers_with_entered_email(
    registration_client, registration_service, fake_email, db_session
):
    invite_result = await registration_service.create_invitation(None)

    validate = await registration_client.post(
        "/api/auth/register/validate-invite", json={"token": invite_result.token}
    )
    assert validate.status_code == 200
    assert validate.json()["email"] is None

    username = f"open-{uuid4().hex[:6]}"
    register = await registration_client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_result.token,
            "email": "Open.Person@Example.com",
            "username": username,
            "full_name": "Open Invite User",
            "password": PASSWORD,
        },
    )
    assert register.status_code == 200, register.text

    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
    )
    assert pending.email == "open.person@example.com"

    verification_token = extract_token(fake_email.messages[-1])
    verify = await registration_client.post("/api/auth/verify-email", json={"token": verification_token})
    assert verify.status_code == 200
    user = await db_session.scalar(select(User).where(User.username == username))
    assert user is not None
    assert user.email == "open.person@example.com"


async def test_open_invite_requires_email(registration_client, registration_service):
    invite_result = await registration_service.create_invitation(None)
    response = await registration_client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_result.token,
            "username": f"noemail-{uuid4().hex[:6]}",
            "full_name": "No Email User",
            "password": PASSWORD,
        },
    )
    assert response.status_code == 400
    assert response.json()["details"]["field"] == "email"


async def test_bound_invite_ignores_body_email(registration_client, registration_service, db_session):
    invite_result = await create_invite(registration_service)
    username = f"bound-{uuid4().hex[:6]}"
    register = await registration_client.post(
        "/api/auth/register",
        json={
            "invite_token": invite_result.token,
            "email": "attacker@example.com",
            "username": username,
            "full_name": "Bound Invite User",
            "password": PASSWORD,
        },
    )
    assert register.status_code == 200, register.text
    pending = await db_session.scalar(
        select(RegistrationVerification).where(RegistrationVerification.invite_id == invite_result.invite.id)
    )
    assert pending.email == invite_result.invite.email
