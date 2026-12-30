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
    currency: Optional[str]
    cutoff_rule: Optional[str]
    default_period_start_day: Optional[int]
    default_period_end_day: Optional[int]
    auto_approve_threshold: Optional[Decimal]
    require_hr_approval: Optional[bool]
    notify_users_on_payment: Optional[bool]
    shift_start: Optional[str]
    shift_end: Optional[str]
    grace_minutes: Optional[int]
    overtime_multiplier: Optional[Decimal]
    work_week: Optional[str]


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
    created_by: Optional[str]
    created_at: datetime
    last_modified_by: Optional[str]
    updated_at: datetime


class PayrollPeriodRead(_RecordBase):
    label: Optional[str]
    period_type: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    cutoff: Optional[date]
    status: str
    is_auto_generated: Optional[bool]
    pay_date: Optional[date]
    locked_at: Optional[datetime]
    locked_by: Optional[str]
    approved_at: Optional[datetime]
    approved_by: Optional[str]
    paid_at: Optional[datetime]
    paid_by: Optional[str]


class PayrollRunRead(_RecordBase):
    payroll_period_id: str
    employee_id: str
    is_monthly: bool
    is_task_based: bool
    base_rate_snapshot: Optional[Money]
    rate_divisor_snapshot: int
    hours_per_day_snapshot: Money
    status: str
    dtr_status: str
    dtr_approved_by: Optional[str]
    dtr_approved_at: Optional[datetime]
    anomaly_acknowledged_by: Optional[str]
    anomaly_acknowledged_at: Optional[datetime]
    anomaly_acknowledgement_reason: Optional[str]
    approved_by: Optional[str]
    approved_at: Optional[datetime]


class PayrollRunLockBody(BaseModel):
    count: int
    runs: list[PayrollRunRead]


class PayrollRerunResult(BaseModel):
    new_runs: int
    new_tasks: int
    recomputed_runs: int


class PayrollRunSummary(PayrollRunRead):
    employee_name: str
    avatar_url: str | None = None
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
    minutes: Optional[int]
    punch_in_override: Optional[datetime]
    punch_out_override: Optional[datetime]
    reason: str


class DtrAdjustmentEntry(BaseModel):
    id: Optional[str]
    adjustment_type: Optional[str]
    minutes: Optional[int]
    reason: Optional[str]


class DtrDay(BaseModel):
    work_date: str
    punch_in: Optional[str]
    punch_out: Optional[str]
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
    parent_task_id: Optional[str] = None
    parent_task_name: Optional[str] = None
    project_id: Optional[str] = None
    project_name: Optional[str]
    reviewable: bool = False
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    amount: str
    included: bool
    carried_over: bool
    included_by: Optional[str]
    included_at: Optional[datetime]
    inclusion_reason: Optional[str]


class PayrollRunLineRead(_RecordBase):
    payroll_run_id: str
    line_type: str
    source: str
    description: str
    amount: Money
    reference_type: Optional[str]
    reference_id: Optional[str]
    override_reason: Optional[str]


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
    reference_type: Optional[str]
    reference_id: Optional[str]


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
    payslip: Optional[PayslipRead]


class PayslipListItem(PayslipRead):
    period_label: Optional[str]
    period_start_date: Optional[date]
    period_end_date: Optional[date]
    period_pay_date: Optional[date] = None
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
    base_rate: Optional[str]
    rate_divisor: int
    hours_per_day: str


class PayProfileListItem(PayProfile):
    task_rate_count: int
    updated_at: Optional[datetime] = None


class PayrollSetupStatus(BaseModel):
    active_employee_count: int
    task_type_count: int
    missing_pay_type_count: int
    missing_monthly_base_rate_count: int
    missing_task_rate_count: int


class PayrollPeriodActionResponse(BaseModel):
    status: str
    message: str
    data: PayrollPeriodRead
    errors: Optional[dict[str, str]]


class PayrollGenerateActionResponse(BaseModel):
    status: str
    message: str
    data: PayrollRunLockBody
    errors: Optional[dict[str, str]]


class PayrollSettingsSaved(BaseModel):
    status: str
    message: str
    data: PayrollSettingsRead


class UserTaskRateRead(_RecordBase):
    task_type_id: str
    user_id: str
    rate: Optional[Money]
    is_assigned: bool


class PayrollTaskTypeListItem(_RecordBase):
    name: Optional[str]
    description: Optional[str]
    unit: Optional[str]
    requires_approval: Optional[bool]
    submission_mode: Optional[str]
    project_type: Optional[str]
    default_rate: Optional[Money]
    superseded_by: Optional[str]
    employee_rate_count: int


class RateOptionWorkspace(BaseModel):
    id: str
    name: Optional[str]


class RateOptionUser(BaseModel):
    id: str
    full_name: str
    email: str
    workspace_ids: list[str]


class RateOptionTaskType(BaseModel):
    id: str
    name: Optional[str]
    unit: Optional[str]
    default_rate: Optional[Money]


class RateOptions(BaseModel):
    workspaces: list[RateOptionWorkspace]
    users: list[RateOptionUser]
    task_types: list[RateOptionTaskType]


class DeletedRef(BaseModel):
    id: str


class HrPayrollSummary(BaseModel):
    period_count: int
    run_count: int
    approved_submission_count: int
    payroll_total: Money
    payslip_total: Money


class PeriodEmployee(BaseModel):
    user_id: str
    name: str
    avatar_url: str | None = None


class PeriodOverviewRow(PayrollPeriodRead):
    run_count: int
    task_count: int
    employees: list[PeriodEmployee] = []
    review_run_count: int
    awaiting_payment_run_count: int
    paid_run_count: int
    payroll_total: str
    awaiting_payment_total: str
    paid_total: str


class PeriodOverviewSummary(BaseModel):
    period_count: int
    open_period_count: int
    paid_period_count: int
    review_run_count: int
    awaiting_payment_run_count: int
    paid_run_count: int
    payroll_total: str
    awaiting_payment_total: str
    paid_total: str


class PayrollTaskTypeCatalogSummary(BaseModel):
    total: int
    requires_approval_count: int
    employee_rate_total: int


class PayrollTaskTypeCatalogPage(BaseModel):
    status: str
    data: list[PayrollTaskTypeListItem]
    total: int
    page: int
    page_size: int
    summary: PayrollTaskTypeCatalogSummary


class PeriodsOverviewPage(BaseModel):
    status: str
    data: list[PeriodOverviewRow]
    total: int
    page: int
    page_size: int
    summary: PeriodOverviewSummary
