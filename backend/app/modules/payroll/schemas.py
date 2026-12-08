"""Explicit request and response schemas for payroll settings and periods."""

from datetime import time
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class PayrollSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    currency: Optional[str] = None
    cutoff_rule: Optional[str] = None
    default_period_start_day: Optional[int] = None
    default_period_end_day: Optional[int] = None
    auto_approve_threshold: Optional[Decimal] = None
    require_hr_approval: Optional[bool] = None
    notify_users_on_payment: Optional[bool] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    grace_minutes: Optional[int] = None
    overtime_multiplier: Optional[Decimal] = None
    work_week: Optional[str] = None


class PayrollSettingsUpdate(BaseModel):
    """Editable payroll settings. Unknown fields are rejected."""

    model_config = ConfigDict(extra="forbid")

    currency: Optional[str] = Field(None, min_length=1, max_length=100)
    cutoff_rule: Optional[str] = Field(None, min_length=1, max_length=100)
    default_period_start_day: Optional[int] = Field(None, ge=1, le=31)
    default_period_end_day: Optional[int] = Field(None, ge=1, le=31)
    auto_approve_threshold: Optional[Decimal] = Field(None, ge=0)
    require_hr_approval: Optional[bool] = None
    notify_users_on_payment: Optional[bool] = None
    shift_start: Optional[time] = None
    shift_end: Optional[time] = None
    grace_minutes: Optional[int] = Field(None, ge=0, le=180)
    overtime_multiplier: Optional[Decimal] = Field(None, ge=1)
    work_week: Optional[str] = Field(None, min_length=1, max_length=100)
