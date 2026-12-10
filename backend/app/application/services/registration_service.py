"""Invite-only registration and email verification service."""
from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.application.services.registration_maintenance import purge_registration_data
from app.core.config import settings
from app.core.exceptions import APIException, BadRequestError, ConflictError
from app.core.framework.models.auth import RegistrationInvite, RegistrationVerification, User
from app.core.security import hash_password
from app.domain.protocols.email_service import EmailMessage
from app.modules.collaboration_audit.services import AuditLogService

_EMAIL_ADAPTER = TypeAdapter(EmailStr)
INVALID_INVITATION = "This invitation link is invalid or expired."
INVALID_VERIFICATION = "This verification link is invalid or expired."


class RegistrationEmailError(Exception):
    """The pending registration exists, but email delivery failed."""


@dataclass(frozen=True)
class InvitationCreateResult:
    invite: RegistrationInvite
    token: str


@dataclass(frozen=True)
class ResendResult:
    sent: bool
    retry_after: int = 0


class RegistrationService:
    def __init__(self, db: AsyncSession, email_service: Any, template_renderer: Any):
        self.db = db
        self.email_service = email_service
        self.template_renderer = template_renderer

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _new_token() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def _public_url(path: str, token: str) -> str:
        base = settings.PUBLIC_APP_URL.rstrip("/")
        return f"{base}{path}#token={token}"

    @staticmethod
    def _normalize_email(email: str) -> str:
        try:
            return str(_EMAIL_ADAPTER.validate_python(email.strip())).lower()
        except ValidationError as exc:
            raise BadRequestError("Enter a valid email address") from exc

    async def _audit(self, invite_id: str, action: str, actor_id: str | None, ip_address: str | None) -> None:
        await AuditLogService.log_event(
            self.db,
            entity="registration_invite",
            record_id=invite_id,
            action=action,
            actor_id=actor_id,
            new_values={"source": "registration"},
            ip_address=ip_address,
        )

    async def _send_invitation_email(self, invite: RegistrationInvite, token: str) -> None:
        url = self._public_url("/register", token)
        html = self.template_renderer.render(
            "registration_invitation.html",
            {"invited_email": invite.email, "registration_url": url, "expires_at": invite.expires_at},
        )
        plain = (
            "You have been invited to OC HQ.\n\n"
            f"Create your account: {url}\n\n"
            "This invitation can be used once and expires after the configured invitation lifetime."
        )
        result = await self.email_service.send(
            EmailMessage(to=[invite.email], subject="Your OC HQ invitation", html_body=html, plain_body=plain)
        )
        if not result.success:
            raise RegistrationEmailError(result.message)

    async def _send_verification_email(self, pending: RegistrationVerification, token: str) -> None:
        url = self._public_url("/verify-email", token)
        html = self.template_renderer.render(
            "registration_verification.html",
            {"full_name": pending.full_name, "verification_url": url, "expires_at": pending.expires_at},
        )
        plain = (
            f"Hello {pending.full_name},\n\n"
            "Confirm your email address to create your OC HQ account:\n"
            f"{url}\n\n"
            "The account is not created until you open the link and select Verify email."
        )
        result = await self.email_service.send(
            EmailMessage(to=[pending.email], subject="Verify your OC HQ email", html_body=html, plain_body=plain)
        )
        if not result.success:
            raise RegistrationEmailError(result.message)

    async def create_invitation(self, email: str | None = None, created_by: str | None = None) -> InvitationCreateResult:
        normalized = self._normalize_email(email) if email else None
        token = self._new_token()
        invite = RegistrationInvite(
            email=normalized,
            token_hash=self.token_hash(token),
            created_by=created_by,
            expires_at=datetime.utcnow() + timedelta(days=settings.REGISTRATION_INVITE_EXPIRE_DAYS),
        )
        self.db.add(invite)
        await self.db.flush()
        await self._audit(invite.id, "registration_invite_created", created_by, None)
        await self.db.commit()
        return InvitationCreateResult(invite=invite, token=token)

    async def send_invitation(self, invite: RegistrationInvite, token: str) -> None:
        if not invite.email:
            raise RegistrationEmailError("This invitation has no email address; share the link directly.")
        await self._send_invitation_email(invite, token)

    async def revoke_invitation(self, invite_id: str) -> None:
        invite = await self.db.get(RegistrationInvite, invite_id)
        if invite and invite.revoked_at is None:
            invite.revoked_at = datetime.utcnow()
            await self._audit(invite.id, "registration_invite_revoked", None, None)
            await self.db.commit()

    async def validate_invite(self, token: str) -> RegistrationInvite:
        invite = await self.db.scalar(
            select(RegistrationInvite).where(RegistrationInvite.token_hash == self.token_hash(token))
        )
        now = datetime.utcnow()
        if (
            invite is None
            or invite.consumed_at is not None
            or invite.revoked_at is not None
            or invite.expires_at <= now
        ):
            raise BadRequestError(INVALID_INVITATION)
        return invite

    async def _validate_account_unique(self, invite: RegistrationInvite, username: str, email: str) -> None:
        username_lower = username.lower()
        email_lower = email.lower()
        existing = await self.db.scalar(
            select(User).where(
                or_(func.lower(User.username) == username_lower, func.lower(User.email) == email_lower)
            )
        )
        if existing:
            field = "username" if existing.username.lower() == username_lower else "email"
            raise ConflictError(
                "That username is already taken." if field == "username" else "An account already exists for this email address.",
                {"field": field},
            )

        now = datetime.utcnow()
        pending = await self.db.scalar(
            select(RegistrationVerification).where(
                RegistrationVerification.invite_id != invite.id,
                RegistrationVerification.consumed_at.is_(None),
                RegistrationVerification.expires_at > now,
                or_(
                    func.lower(RegistrationVerification.username) == username_lower,
                    func.lower(RegistrationVerification.email) == email_lower,
                ),
            )
        )
        if pending:
            field = "username" if pending.username.lower() == username_lower else "email"
            raise ConflictError(
                "That username is already reserved by another pending registration."
                if field == "username"
                else "A registration is already pending for this email address.",
                {"field": field},
            )

    async def start_registration(
        self,
        invite_token: str,
        username: str,
        full_name: str,
        password: str,
        email: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        await purge_registration_data(self.db)
        token_hash = self.token_hash(invite_token)
        invite = await self.db.scalar(
            select(RegistrationInvite).where(RegistrationInvite.token_hash == token_hash).with_for_update()
        )
        now = datetime.utcnow()
        if (
            invite is None
            or invite.consumed_at is not None
            or invite.revoked_at is not None
            or invite.expires_at <= now
        ):
            raise BadRequestError(INVALID_INVITATION)

        username = username.strip()
        full_name = full_name.strip()
        if password.casefold() == username.casefold():
            raise BadRequestError("Password must not be the same as the username", {"field": "password"})
        effective_email = invite.email
        if effective_email is None:
            if not email:
                raise BadRequestError("Enter your email address", {"field": "email"})
            effective_email = self._normalize_email(email)
        await self._validate_account_unique(invite, username, effective_email)

        hashed_password = await run_in_threadpool(hash_password, password)
        verification_token = self._new_token()
        expires_at = datetime.utcnow() + timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS)
        pending = await self.db.scalar(
            select(RegistrationVerification).where(RegistrationVerification.invite_id == invite.id)
        )
        if pending is None:
            pending = RegistrationVerification(invite_id=invite.id, email=effective_email)
            self.db.add(pending)
        pending.email = effective_email
        pending.username = username
        pending.full_name = full_name
        pending.hashed_password = hashed_password
        pending.token_hash = self.token_hash(verification_token)
        pending.expires_at = expires_at
        pending.consumed_at = None
        pending.last_sent_at = datetime.utcnow()
        pending.send_count = (pending.send_count or 0) + 1
        await self.db.flush()
        await self._audit(invite.id, "registration_started", None, ip_address)
        await self.db.commit()
        await self._send_verification_email(pending, verification_token)

    async def verify_email(self, token: str, ip_address: str | None = None) -> User:
        await purge_registration_data(self.db)
        token_hash = self.token_hash(token)
        pending = await self.db.scalar(
            select(RegistrationVerification).where(RegistrationVerification.token_hash == token_hash)
        )
        if pending is None:
            raise BadRequestError(INVALID_VERIFICATION)
        invite = await self.db.get(RegistrationInvite, pending.invite_id)
        if invite is None or invite.consumed_at is not None or invite.revoked_at is not None:
            raise BadRequestError(INVALID_VERIFICATION)

        now = datetime.utcnow()
        stmt = (
            update(RegistrationVerification)
            .where(
                RegistrationVerification.token_hash == token_hash,
                RegistrationVerification.consumed_at.is_(None),
                RegistrationVerification.expires_at > now,
            )
            .values(consumed_at=now)
            .returning(RegistrationVerification.id)
            .execution_options(synchronize_session=False)
        )
        consumed_id = (await db_execute_returning(self.db, stmt)).scalar_one_or_none()
        if consumed_id is None:
            raise BadRequestError(INVALID_VERIFICATION)

        user = User(
            username=pending.username,
            email=pending.email,
            full_name=pending.full_name,
            hashed_password=pending.hashed_password or "",
            is_active=True,
            is_superuser=False,
        )
        self.db.add(user)
        constraint_name = ""
        try:
            await self.db.flush()
        except IntegrityError as exc:
            constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or str(exc.orig)
            await self.db.rollback()
            field = "username" if "username" in constraint_name.lower() else "email"
            raise ConflictError(
                "That username or email is already taken. Use your original invitation link to register again.",
                {"field": field},
            ) from exc

        invite.consumed_at = datetime.utcnow()
        pending.consumed_at = invite.consumed_at
        pending.hashed_password = None
        await self._audit(invite.id, "registration_verified", user.id, ip_address)
        await self.db.commit()
        return user

    async def resend_verification(self, token: str, ip_address: str | None = None) -> ResendResult:
        await purge_registration_data(self.db)
        token_hash = self.token_hash(token)
        pending = await self.db.scalar(
            select(RegistrationVerification).where(RegistrationVerification.token_hash == token_hash).with_for_update()
        )
        if pending is None:
            invite = await self.db.scalar(
                select(RegistrationInvite).where(RegistrationInvite.token_hash == token_hash).with_for_update()
            )
            if invite is not None:
                pending = await self.db.scalar(
                    select(RegistrationVerification).where(RegistrationVerification.invite_id == invite.id).with_for_update()
                )
        else:
            invite = await self.db.get(RegistrationInvite, pending.invite_id)

        if pending is None or invite is None or pending.consumed_at is not None or invite.revoked_at is not None or invite.consumed_at is not None:
            return ResendResult(sent=False)

        now = datetime.utcnow()
        if pending.last_sent_at:
            elapsed = (now - pending.last_sent_at).total_seconds()
            if elapsed < settings.REGISTRATION_RESEND_COOLDOWN_SECONDS:
                retry = int(settings.REGISTRATION_RESEND_COOLDOWN_SECONDS - elapsed) + 1
                raise APIException(
                    429,
                    "Please wait before requesting another verification email.",
                    {"retry_after": retry},
                )
        if pending.send_count >= settings.REGISTRATION_MAX_SENDS:
            raise APIException(
                429,
                "Too many verification emails have been requested. Contact an administrator.",
                {"retry_after": 0},
            )

        verification_token = self._new_token()
        pending.token_hash = self.token_hash(verification_token)
        pending.expires_at = now + timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS)
        pending.last_sent_at = now
        pending.send_count += 1
        await self.db.flush()
        await self._audit(invite.id, "registration_resend", None, ip_address)
        await self.db.commit()
        await self._send_verification_email(pending, verification_token)
        return ResendResult(sent=True)


async def db_execute_returning(db: AsyncSession, stmt):
    """Execute a RETURNING statement (kept separate for easy database adaptation)."""
    return await db.execute(stmt)
