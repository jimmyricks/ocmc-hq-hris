"""Invite-only registration with administrator approval."""
from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.application.services.registration_maintenance import purge_registration_data
from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError
from app.core.framework.models.auth import RegistrationInvite, RegistrationVerification, User
from app.core.security import hash_password
from app.modules.collaboration_audit.services import AuditLogService

_EMAIL_ADAPTER = TypeAdapter(EmailStr)
INVALID_INVITATION = "This invitation link is invalid or expired."
SUBMITTED_INVITATION = "This invitation has already been submitted and is waiting for approval."
NOT_AWAITING_APPROVAL = "This registration is no longer waiting for approval."


@dataclass(frozen=True)
class InvitationCreateResult:
    invite: RegistrationInvite
    token: str


class RegistrationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _new_token() -> str:
        return secrets.token_urlsafe(32)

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

    async def _pending_for(self, invite_id: str, lock: bool = False) -> RegistrationVerification | None:
        stmt = select(RegistrationVerification).where(
            RegistrationVerification.invite_id == invite_id,
            RegistrationVerification.consumed_at.is_(None),
        )
        if lock:
            stmt = stmt.with_for_update()
        return await self.db.scalar(stmt)

    async def pending_requests(self) -> dict[str, RegistrationVerification]:
        rows = await self.db.scalars(
            select(RegistrationVerification).where(RegistrationVerification.consumed_at.is_(None))
        )
        return {row.invite_id: row for row in rows}

    async def _usable_invite(self, token: str, lock: bool = False) -> RegistrationInvite:
        stmt = select(RegistrationInvite).where(RegistrationInvite.token_hash == self.token_hash(token))
        if lock:
            stmt = stmt.with_for_update()
        invite = await self.db.scalar(stmt)
        if (
            invite is None
            or invite.consumed_at is not None
            or invite.revoked_at is not None
            or invite.expires_at <= datetime.utcnow()
        ):
            raise BadRequestError(INVALID_INVITATION)
        if await self._pending_for(invite.id) is not None:
            raise BadRequestError(SUBMITTED_INVITATION)
        return invite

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

    async def rotate_invitation_token(self, invite_id: str, actor_id: str | None = None) -> InvitationCreateResult:
        invite = await self.db.get(RegistrationInvite, invite_id)
        if invite is None:
            raise BadRequestError("Invitation not found")
        if (
            invite.consumed_at is not None
            or invite.revoked_at is not None
            or invite.expires_at <= datetime.utcnow()
        ):
            raise BadRequestError("Only a pending invitation can get a new link")
        if await self._pending_for(invite.id) is not None:
            raise BadRequestError(SUBMITTED_INVITATION)
        token = self._new_token()
        invite.token_hash = self.token_hash(token)
        await self._audit(invite.id, "registration_invite_link_regenerated", actor_id, None)
        await self.db.commit()
        return InvitationCreateResult(invite=invite, token=token)

    async def revoke_invitation(self, invite_id: str) -> None:
        invite = await self.db.get(RegistrationInvite, invite_id)
        if invite and invite.revoked_at is None:
            now = datetime.utcnow()
            invite.revoked_at = now
            pending = await self._pending_for(invite.id)
            if pending is not None:
                pending.consumed_at = now
                pending.hashed_password = None
            await self._audit(invite.id, "registration_invite_revoked", None, None)
            await self.db.commit()

    async def validate_invite(self, token: str) -> RegistrationInvite:
        return await self._usable_invite(token)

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

        pending = await self.db.scalar(
            select(RegistrationVerification).where(
                RegistrationVerification.invite_id != invite.id,
                RegistrationVerification.consumed_at.is_(None),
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
        invite = await self._usable_invite(invite_token, lock=True)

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
        self.db.add(
            RegistrationVerification(
                invite_id=invite.id,
                email=effective_email,
                username=username,
                full_name=full_name,
                hashed_password=hashed_password,
                token_hash=self.token_hash(self._new_token()),
                expires_at=invite.expires_at,
            )
        )
        await self.db.flush()
        await self._audit(invite.id, "registration_submitted", None, ip_address)
        await self.db.commit()

    async def approve_registration(self, invite_id: str, actor_id: str | None, ip_address: str | None = None) -> User:
        invite = await self.db.scalar(
            select(RegistrationInvite).where(RegistrationInvite.id == invite_id).with_for_update()
        )
        pending = await self._pending_for(invite_id, lock=True) if invite else None
        if invite is None or pending is None or invite.consumed_at is not None or invite.revoked_at is not None:
            raise BadRequestError(NOT_AWAITING_APPROVAL)
        await self._validate_account_unique(invite, pending.username, pending.email)

        user = User(
            username=pending.username,
            email=pending.email,
            full_name=pending.full_name,
            hashed_password=pending.hashed_password or "",
            is_active=True,
            is_superuser=False,
        )
        self.db.add(user)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            constraint_name = getattr(getattr(exc.orig, "diag", None), "constraint_name", "") or str(exc.orig)
            await self.db.rollback()
            field = "username" if "username" in constraint_name.lower() else "email"
            raise ConflictError(
                "That username or email is already taken. Reject this registration and send a new invitation.",
                {"field": field},
            ) from exc

        now = datetime.utcnow()
        invite.consumed_at = now
        pending.consumed_at = now
        pending.hashed_password = None
        await self._audit(invite.id, "registration_approved", actor_id, ip_address)
        await self.db.commit()
        return user

    async def reject_registration(self, invite_id: str, actor_id: str | None, ip_address: str | None = None) -> None:
        invite = await self.db.scalar(
            select(RegistrationInvite).where(RegistrationInvite.id == invite_id).with_for_update()
        )
        pending = await self._pending_for(invite_id, lock=True) if invite else None
        if invite is None or pending is None or invite.consumed_at is not None or invite.revoked_at is not None:
            raise BadRequestError(NOT_AWAITING_APPROVAL)

        now = datetime.utcnow()
        invite.revoked_at = now
        pending.consumed_at = now
        pending.hashed_password = None
        await self._audit(invite.id, "registration_rejected", actor_id, ip_address)
        await self.db.commit()
