"""
Invites Router
==============
Admin endpoints for invite-only registration invitations.

The raw invite token is returned exactly once at creation time. Only the
SHA-256 hash is stored, so list responses can never leak a usable link.
"""
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_registration_service
from app.application.services.registration_service import RegistrationService
from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import BadRequestError
from app.core.framework.models.auth import RegistrationInvite
from app.core.security import get_current_user_from_token, CurrentUser
from .common import api_response

router = APIRouter(tags=["admin-invites"])


class InviteCreate(BaseModel):
    email: EmailStr | None = None


def _status(invite: RegistrationInvite) -> str:
    if invite.revoked_at is not None:
        return "revoked"
    if invite.consumed_at is not None:
        return "registered"
    if invite.expires_at <= datetime.utcnow():
        return "expired"
    return "pending"


def _serialize(invite: RegistrationInvite) -> dict:
    return {
        "id": invite.id,
        "email": invite.email,
        "status": _status(invite),
        "created_at": invite.created_at,
        "expires_at": invite.expires_at,
        "consumed_at": invite.consumed_at,
        "revoked_at": invite.revoked_at,
    }


@router.post("/invites")
async def create_invite(
    data: InviteCreate,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
):
    """Create an invitation and return its one-time registration link."""
    email = str(data.email) if data.email else None
    result = await service.create_invitation(email, created_by=current_user.id)
    registration_url = f"{settings.PUBLIC_APP_URL.rstrip('/')}/register#token={result.token}"
    return api_response(
        status="success",
        message="Invitation created. Copy the link now; it cannot be shown again.",
        data={**_serialize(result.invite), "registration_url": registration_url},
    )


@router.get("/invites")
async def list_invites(
    current_user: CurrentUser = Depends(get_current_user_from_token),
    db: AsyncSession = Depends(get_db),
):
    """List all invitations newest-first for tracking and audit."""
    invites = (
        await db.scalars(select(RegistrationInvite).order_by(RegistrationInvite.created_at.desc()))
    ).all()
    rows = [_serialize(invite) for invite in invites]
    return api_response(
        status="success",
        message="Invitations retrieved",
        data={"invites": rows, "total": len(rows)},
    )


@router.post("/invites/{invite_id}/revoke")
async def revoke_invite(
    invite_id: str,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
    db: AsyncSession = Depends(get_db),
):
    """Revoke an invitation, invalidating any pending verification for it."""
    invite = await db.get(RegistrationInvite, invite_id)
    if invite is None:
        raise BadRequestError("Invitation not found")
    await service.revoke_invitation(invite_id)
    await db.refresh(invite)
    return api_response(
        status="success",
        message="Invitation revoked",
        data=_serialize(invite),
    )
