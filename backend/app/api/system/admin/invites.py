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
from app.core.framework.models.auth import RegistrationInvite, RegistrationVerification
from app.core.security import get_current_user_from_token, CurrentUser
from .common import api_response

router = APIRouter(tags=["admin-invites"])


class InviteCreate(BaseModel):
    email: EmailStr | None = None


def _status(invite: RegistrationInvite, awaiting_approval: bool) -> str:
    if invite.revoked_at is not None:
        return "revoked"
    if invite.consumed_at is not None:
        return "registered"
    if awaiting_approval:
        return "awaiting_approval"
    if invite.expires_at <= datetime.utcnow():
        return "expired"
    return "pending"


def _serialize(invite: RegistrationInvite, request: RegistrationVerification | None = None) -> dict:
    return {
        "id": invite.id,
        "email": invite.email,
        "status": _status(invite, request is not None),
        "created_at": invite.created_at,
        "expires_at": invite.expires_at,
        "consumed_at": invite.consumed_at,
        "revoked_at": invite.revoked_at,
        "applicant": (
            {"username": request.username, "full_name": request.full_name, "email": request.email}
            if request is not None
            else None
        ),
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
    service: RegistrationService = Depends(get_registration_service),
    db: AsyncSession = Depends(get_db),
):
    """List all invitations newest-first, with the applicant for any registration awaiting approval."""
    invites = (
        await db.scalars(select(RegistrationInvite).order_by(RegistrationInvite.created_at.desc()))
    ).all()
    requests = await service.pending_requests()
    rows = [_serialize(invite, requests.get(invite.id)) for invite in invites]
    return api_response(
        status="success",
        message="Invitations retrieved",
        data={"invites": rows, "total": len(rows)},
    )


@router.post("/invites/{invite_id}/approve")
async def approve_invite(
    invite_id: str,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
    db: AsyncSession = Depends(get_db),
):
    """Approve a submitted registration and create the account."""
    user = await service.approve_registration(invite_id, actor_id=current_user.id)
    invite = await db.get(RegistrationInvite, invite_id)
    await db.refresh(invite)
    return api_response(
        status="success",
        message=f"Account approved for {user.username}",
        data=_serialize(invite),
    )


@router.post("/invites/{invite_id}/reject")
async def reject_invite(
    invite_id: str,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
    db: AsyncSession = Depends(get_db),
):
    """Reject a submitted registration. The invitation cannot be used again."""
    await service.reject_registration(invite_id, actor_id=current_user.id)
    invite = await db.get(RegistrationInvite, invite_id)
    await db.refresh(invite)
    return api_response(
        status="success",
        message="Registration rejected",
        data=_serialize(invite),
    )


@router.post("/invites/{invite_id}/revoke")
async def revoke_invite(
    invite_id: str,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
    db: AsyncSession = Depends(get_db),
):
    """Revoke an invitation, discarding any submitted registration for it."""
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
