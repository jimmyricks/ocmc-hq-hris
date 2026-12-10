"""Public invite-only registration routes."""
from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies import get_registration_service
from app.api.schemas.registration import (
    InviteValidationResponse,
    MessageResponse,
    RegisterRequest,
    ResendResponse,
    TokenRequest,
)
from app.application.services.registration_service import RegistrationEmailError, RegistrationService
from app.core.config import settings
from app.core.exceptions import APIException
from app.infrastructure.rate_limit import limiter

router = APIRouter(prefix="/auth", tags=["registration"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


def _email_unavailable() -> APIException:
    return APIException(
        503,
        "The registration was saved, but the verification email could not be sent. Try resending it shortly.",
    )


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
    try:
        await service.start_registration(
            data.invite_token,
            data.username,
            data.full_name,
            data.password,
            email=data.email,
            ip_address=_client_ip(request),
        )
    except RegistrationEmailError as exc:
        raise _email_unavailable() from exc
    return MessageResponse(message="Check your email for a verification link. Your account is not created yet.")


@router.post("/verify-email", response_model=MessageResponse)
@limiter.limit(settings.REGISTRATION_RATE_LIMIT)
async def verify_email(
    request: Request,
    data: TokenRequest,
    response: Response,
    service: RegistrationService = Depends(get_registration_service),
):
    _no_store(response)
    await service.verify_email(data.token, ip_address=_client_ip(request))
    return MessageResponse(message="Your email has been verified. You can now sign in.")


@router.post("/resend-verification", response_model=ResendResponse)
@limiter.limit(settings.REGISTRATION_RATE_LIMIT)
async def resend_verification(
    request: Request,
    data: TokenRequest,
    response: Response,
    service: RegistrationService = Depends(get_registration_service),
):
    _no_store(response)
    try:
        result = await service.resend_verification(data.token, ip_address=_client_ip(request))
    except RegistrationEmailError as exc:
        raise _email_unavailable() from exc
    message = (
        "If this link is still associated with a pending registration, we sent a new verification email."
        if result.sent
        else "If this link is still associated with a pending registration, we sent a new verification email."
    )
    return ResendResponse(message=message)
