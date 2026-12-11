"""Explicit request schemas for the utils module."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


def _as_naive_utc(value: Optional[datetime]) -> Optional[datetime]:
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


NaiveUtcDateTime = Annotated[Optional[datetime], AfterValidator(_as_naive_utc)]
QrFormat = Literal["svg", "png", "jpg"]
QrSourceType = Literal["url", "text", "short_link"]


class ShortLinkCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    destination_url: str = Field(..., min_length=1, max_length=2048)
    custom_slug: Optional[str] = Field(None, min_length=3, max_length=32)
    title: Optional[str] = Field(None, max_length=255)
    expires_at: NaiveUtcDateTime = None
    password: Optional[str] = Field(None, max_length=128)
    show_preview: bool = False


class ShortLinkUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    destination_url: Optional[str] = Field(None, min_length=1, max_length=2048)
    title: Optional[str] = Field(None, max_length=255)
    expires_at: NaiveUtcDateTime = None
    is_active: Optional[bool] = None
    show_preview: Optional[bool] = None
    password: Optional[str] = Field(None, max_length=128)


class QrCodeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_type: QrSourceType = "url"
    source_value: Optional[str] = Field(None, max_length=4096)
    short_link_id: Optional[str] = None
    error_correction_level: Literal["L", "M", "Q", "H"] = "M"
    size: int = Field(1080, ge=50, le=4096)
    format: QrFormat = "svg"
    fg_color: str = Field("#000000", pattern=r"^#([0-9a-fA-F]{3}){1,2}$")
    bg_color: str = Field("#ffffff", pattern=r"^#([0-9a-fA-F]{3}){1,2}$")


class QrPreviewRequest(QrCodeCreate):
    pass
