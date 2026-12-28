"""
Invites Router
==============
Admin endpoints for invite-only registration invitations.

The raw invite token is returned exactly once at creation time. Only the
SHA-256 hash is stored, so list responses can never leak a usable link.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr
from sqlalchemy import case, func, select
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


def _serialize(
    invite: RegistrationInvite,
    verification: RegistrationVerification | None = None,
) -> dict:
    awaiting = verification is not None and verification.consumed_at is None
    return {
        "id": invite.id,
        "email": invite.email,
        "status": _status(invite, awaiting),
        "created_at": invite.created_at,
        "expires_at": invite.expires_at,
        "consumed_at": invite.consumed_at,
        "revoked_at": invite.revoked_at,
        "applicant": (
            {"username": verification.username, "full_name": verification.full_name, "email": verification.email}
            if verification is not None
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
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    sort: str | None = Query(None),
    order: str = Query("asc", pattern="^(asc|desc)$"),
    current_user: CurrentUser = Depends(get_current_user_from_token),
    db: AsyncSession = Depends(get_db),
):
    """List invitations with pagination, including the applicant for registered or pending registrations."""
    now = datetime.utcnow()
    pending_request = (
        select(RegistrationVerification.id)
        .where(
            RegistrationVerification.invite_id == RegistrationInvite.id,
            RegistrationVerification.consumed_at.is_(None),
        )
        .exists()
    )
    status_rank = case(
        (RegistrationInvite.revoked_at.isnot(None), 4),
        (RegistrationInvite.consumed_at.isnot(None), 2),
        (pending_request, 1),
        (RegistrationInvite.expires_at <= now, 3),
        else_=0,
    )
    sortable_columns = {
        "email": RegistrationInvite.email,
        "status": status_rank,
        "created_at": RegistrationInvite.created_at,
        "expires_at": RegistrationInvite.expires_at,
    }
    sort_column = sortable_columns.get(sort or "")
    if sort_column is None:
        order_by = [RegistrationInvite.created_at.desc(), RegistrationInvite.id]
    else:
        direction = sort_column.desc() if order == "desc" else sort_column.asc()
        order_by = [direction.nulls_last(), RegistrationInvite.created_at.desc(), RegistrationInvite.id]

    total = await db.scalar(select(func.count()).select_from(RegistrationInvite))
    invites = (
        await db.scalars(
            select(RegistrationInvite)
            .order_by(*order_by)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()

    verifications = {}
    if invites:
        rows = (
            await db.scalars(
                select(RegistrationVerification).where(
                    RegistrationVerification.invite_id.in_([invite.id for invite in invites])
                )
            )
        ).all()
        verifications = {row.invite_id: row for row in rows}

    rows = [_serialize(invite, verifications.get(invite.id)) for invite in invites]
    return api_response(
        status="success",
        message="Invitations retrieved",
        data={
            "invites": rows,
            "total": total or 0,
            "page": page,
            "page_size": page_size,
        },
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


@router.post("/invites/{invite_id}/rotate-link")
async def rotate_invite_link(
    invite_id: str,
    current_user: CurrentUser = Depends(get_current_user_from_token),
    service: RegistrationService = Depends(get_registration_service),
):
    """Rotate the invitation token and return a fresh registration link.

    The previous link stops working immediately, so the list responses can
    keep withholding usable tokens while admins can still recover a link.
    """
    result = await service.rotate_invitation_token(invite_id, actor_id=current_user.id)
    registration_url = f"{settings.PUBLIC_APP_URL.rstrip('/')}/register#token={result.token}"
    return api_response(
        status="success",
        message="New invitation link generated. Any previously shared link no longer works.",
        data={**_serialize(result.invite), "registration_url": registration_url},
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
