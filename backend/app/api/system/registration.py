"""Public invite-only registration routes."""
from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies import get_registration_service
from app.api.schemas.registration import (
    InviteValidationResponse,
    MessageResponse,
    RegisterRequest,
    TokenRequest,
)
from app.application.services.registration_service import RegistrationService
from app.core.config import settings
from app.infrastructure.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["registration"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.post("/register/validate-invite", response_model=InviteValidationResponse)
@limiter.limit(settings.REGISTRATION_RATE_LIMIT)
async def validate_invite(
    request: Request,
    data: TokenRequest,
    response: Response,
    service: RegistrationService = Depends(get_registration_service),
):
    _no_store(response)
    invite = await service.validate_invite(data.token)
    return InviteValidationResponse(email=invite.email, expires_at=invite.expires_at)


@router.post("/register", response_model=MessageResponse)
@limiter.limit(settings.REGISTRATION_RATE_LIMIT)
async def register(
    request: Request,
    data: RegisterRequest,
    response: Response,
    service: RegistrationService = Depends(get_registration_service),
):
    _no_store(response)
    await service.start_registration(
        data.invite_token,
        data.username,
        data.full_name,
        data.password,
        email=data.email,
        ip_address=_client_ip(request),
    )
    return MessageResponse(
        message="Your registration was submitted. An administrator will review it, and you can sign in once it is approved."
    )
