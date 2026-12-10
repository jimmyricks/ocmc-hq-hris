"""Registration API schemas."""
import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.config import settings


class TokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=1, max_length=512)


class InviteValidationResponse(BaseModel):
    status: str = "success"
    email: str | None
    expires_at: datetime


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    invite_token: str = Field(..., min_length=1, max_length=512)
    email: EmailStr | None = None
    username: str = Field(..., min_length=3, max_length=100)
    full_name: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=settings.PASSWORD_MIN_LENGTH, max_length=settings.PASSWORD_MAX_LENGTH)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        value = value.strip()
        if not re.match(r"^[a-zA-Z0-9_.-]+$", value):
            raise ValueError("Username can only contain letters, numbers, dots, underscores, and hyphens")
        return value

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required")
        return value


class MessageResponse(BaseModel):
    status: str = "success"
    message: str


class ResendResponse(MessageResponse):
    cooldown_seconds: int = settings.REGISTRATION_RESEND_COOLDOWN_SECONDS
