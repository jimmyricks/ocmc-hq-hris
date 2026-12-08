"""Explicit request and response schemas for payroll settings, periods, runs, and payslips."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# Money is a Decimal in Python and a JSON number on the wire, as it has always been.
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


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


class StatusOnly(BaseModel):
    status: Literal["success"]


class _RecordBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_by: Optional[str] = None
    created_at: datetime
    last_modified_by: Optional[str] = None
    updated_at: datetime


class PayrollPeriodRead(_RecordBase):
    label: Optional[str] = None
    period_type: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    cutoff: Optional[date] = None
    status: str
    is_auto_generated: Optional[bool] = None
    pay_date: Optional[date] = None
    locked_at: Optional[datetime] = None
    locked_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    paid_at: Optional[datetime] = None
    paid_by: Optional[str] = None


class PayrollRunRead(_RecordBase):
    payroll_period_id: str
    employee_id: str
    is_monthly: bool
    is_task_based: bool
    base_rate_snapshot: Optional[Money] = None
    rate_divisor_snapshot: int
    hours_per_day_snapshot: Money
    status: str
    dtr_status: str
    dtr_approved_by: Optional[str] = None
    dtr_approved_at: Optional[datetime] = None
    anomaly_acknowledged_by: Optional[str] = None
    anomaly_acknowledged_at: Optional[datetime] = None
    anomaly_acknowledgement_reason: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None


class PayrollRunLockBody(BaseModel):
    count: int
    runs: list[PayrollRunRead]


class PayrollRunSummary(PayrollRunRead):
    employee_name: str
    tasks_pending_count: int
    draft_net: str


class RunEmployee(BaseModel):
    id: str
    full_name: str
    is_monthly: bool
    is_task_based: bool


class RunSummary(BaseModel):
    gross_pay: str
    total_deductions: str
    net_pay: str
    anomalies: list[dict[str, Any]]


class PayrollRunDetail(BaseModel):
    run: PayrollRunRead
    period: PayrollPeriodRead
    timezone: str
    employee: RunEmployee
    summary: RunSummary


class DtrAdjustmentRead(_RecordBase):
    payroll_period_id: str
    employee_id: str
    work_date: date
    adjustment_type: str
    minutes: Optional[int] = None
    punch_in_override: Optional[datetime] = None
    punch_out_override: Optional[datetime] = None
    reason: str


class DtrAdjustmentEntry(BaseModel):
    id: Optional[str] = None
    adjustment_type: Optional[str] = None
    minutes: Optional[int] = None
    reason: Optional[str] = None


class DtrDay(BaseModel):
    work_date: str
    punch_in: Optional[str] = None
    punch_out: Optional[str] = None
    worked_minutes: int
    late_minutes: int
    undertime_minutes: int
    potential_overtime_minutes: int
    absent: bool
    anomalies: list[str]
    adjustments: list[DtrAdjustmentEntry]


class AnomalyRow(BaseModel):
    work_date: str
    code: str


class DtrBody(BaseModel):
    dtr_status: str
    rows: list[DtrDay]
    anomalies: list[AnomalyRow]


class RunTaskRow(BaseModel):
    task_id: str
    task_name: str
    project_name: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    amount: str
    included: bool
    carried_over: bool
    included_by: Optional[str] = None
    included_at: Optional[datetime] = None
    inclusion_reason: Optional[str] = None


class PayrollRunLineRead(_RecordBase):
    payroll_run_id: str
    line_type: str
    source: str
    description: str
    amount: Money
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    override_reason: Optional[str] = None


class PayslipRead(_RecordBase):
    payroll_run_id: str
    employee_id: str
    payroll_period_id: str
    snapshot: dict[str, Any]
    gross_pay: Money
    total_deductions: Money
    net_pay: Money


class PayslipLineRead(_RecordBase):
    payslip_id: str
    line_type: str
    source: str
    description: str
    amount: Money
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None


class FinalLineRead(_RecordBase):
    """A payslip line or, before approval, a draft run line. The route excludes unset keys."""

    payslip_id: Optional[str] = None
    payroll_run_id: Optional[str] = None
    line_type: str
    source: str
    description: str
    amount: Money
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    override_reason: Optional[str] = None


class FinalBody(BaseModel):
    run_status: str
    period_status: str
    lines: list[FinalLineRead]
    gross_pay: str
    total_deductions: str
    net_pay: str
    payslip: Optional[PayslipRead] = None


class PayslipListItem(PayslipRead):
    period_label: Optional[str] = None
    period_start_date: Optional[date] = None
    period_end_date: Optional[date] = None
    period_status: str
    status: Literal["paid", "approved"]
    line_items: list[PayslipLineRead]


class PayProfile(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    is_monthly: bool
    is_task_based: bool
    base_rate: Optional[str] = None
    rate_divisor: int
    hours_per_day: str


class PayProfileListItem(PayProfile):
    task_rate_count: int


class PayrollPeriodActionResponse(BaseModel):
    status: str
    message: str
    data: PayrollPeriodRead
    errors: Optional[dict[str, str]] = None


class PayrollGenerateActionResponse(BaseModel):
    status: str
    message: str
    data: PayrollRunLockBody
    errors: Optional[dict[str, str]] = None


class PayrollSettingsSaved(BaseModel):
    status: str
    message: str
    data: PayrollSettingsRead
