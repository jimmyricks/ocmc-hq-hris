"""Explicit request and response schemas for identity_hr departments and attendance."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class DepartmentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class DepartmentCreate(DepartmentBase):
    model_config = ConfigDict(extra="forbid")

    head_user_id: Optional[str] = None


class DepartmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    head_user_id: Optional[str] = None


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: Optional[str] = None
    head_user_id: Optional[str] = None


class DepartmentListItem(DepartmentRead):
    """Row shape for department lists. Same fields as DepartmentRead."""


class AttendanceReviewWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"]
    note: Optional[str] = Field(default=None, max_length=1000)


class AttendanceCorrectionWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    started_at: datetime
    ended_at: datetime
    reason: str = Field(min_length=3, max_length=1000)


class AttendancePeriodRowAdjustment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=50)
    started_at: datetime
    ended_at: datetime


class AttendancePeriodApprovalWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    records: list[AttendancePeriodRowAdjustment] = Field(default_factory=list, max_length=50)
    reason: Optional[str] = Field(default=None, min_length=3, max_length=1000)


class AttendanceRecordRead(BaseModel):
    id: str
    user_id: str
    employee_name: Optional[str] = None
    work_date: date
    kind: Literal["regular", "overtime"]
    status: Literal["open", "pending", "approved", "rejected"]
    started_at: datetime
    ended_at: Optional[datetime] = None
    hours: Optional[float] = None
    elapsed_hours: Optional[float] = None
    timezone: str
    missed_punch: bool
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_note: Optional[str] = None


class AttendanceCorrectionRead(BaseModel):
    id: str
    attendance_record_id: str
    user_id: str
    employee_name: Optional[str] = None
    work_date: date
    status: Literal["pending", "approved", "rejected"]
    reason: str
    started_at: datetime
    ended_at: datetime
    timezone: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_note: Optional[str] = None


class AttendanceRecordWithCorrection(AttendanceRecordRead):
    pending_correction: Optional[AttendanceCorrectionRead] = None


class AttendanceTodayRead(BaseModel):
    work_date: date
    timezone: str
    records: list[AttendanceRecordRead]


class AttendanceEmployeeGroupRead(BaseModel):
    user_id: str
    employee_name: str
    record_count: int
    pending_count: int
    correction_count: int


class AttendancePeriodApprovalResult(BaseModel):
    approved_count: int
    approved_dtr_count: int
    approved_correction_count: int
    records: list[AttendanceRecordRead]
