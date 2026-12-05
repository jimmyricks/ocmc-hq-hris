from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel
from app.core.database import Base


class TimePunch(BaseModel):
    __tablename__ = "time_punches"
    __table_args__ = (
        Index("ix_time_punches_employee_work_date", "employee_id", "work_date"),
        Index(
            "uq_time_punches_one_open_per_employee",
            "employee_id",
            unique=True,
            postgresql_where=text("punch_out IS NULL"),
            sqlite_where=text("punch_out IS NULL"),
        ),
    )

    employee_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False
    )
    punch_in: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    punch_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="employee")


class TimePunchAudit(BaseModel):
    __tablename__ = "time_punch_audit"

    punch_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("time_punches.id"), nullable=False, index=True
    )
    changed_by: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False
    )
    changed_by_role: Mapped[str] = mapped_column(String(20), nullable=False)
    old_punch_in: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    old_punch_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    new_punch_in: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    new_punch_out: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str | None] = mapped_column(Text)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class DtrAdjustment(BaseModel):
    __tablename__ = "dtr_adjustments"
    __table_args__ = (
        Index("ix_dtr_adjustments_period_employee", "payroll_period_id", "employee_id"),
    )

    payroll_period_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_period.id"), nullable=False
    )
    employee_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    adjustment_type: Mapped[str] = mapped_column(String(30), nullable=False)
    minutes: Mapped[int | None] = mapped_column(Integer)
    punch_in_override: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    punch_out_override: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    created_by: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False
    )


class PayrollRun(BaseModel):
    __tablename__ = "payroll_runs"
    __table_args__ = (
        UniqueConstraint(
            "payroll_period_id", "employee_id", name="uq_payroll_run_period_employee"
        ),
        CheckConstraint("status IN ('DRAFT','APPROVED')", name="ck_payroll_run_status"),
        CheckConstraint(
            "dtr_status IN ('N/A','PENDING','APPROVED')",
            name="ck_payroll_run_dtr_status",
        ),
    )

    payroll_period_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_period.id"), nullable=False, index=True
    )
    employee_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False, index=True
    )
    is_monthly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_task_based: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    base_rate_snapshot: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    rate_divisor_snapshot: Mapped[int] = mapped_column(Integer, nullable=False, default=313)
    hours_per_day_snapshot: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, default=Decimal("8")
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    dtr_status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    dtr_approved_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    dtr_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    anomaly_acknowledged_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    anomaly_acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    anomaly_acknowledgement_reason: Mapped[str | None] = mapped_column(String(1000))
    approved_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Payslip(BaseModel):
    __tablename__ = "payslips"

    payroll_run_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_runs.id"), nullable=False, unique=True
    )
    employee_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False
    )
    payroll_period_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_period.id"), nullable=False
    )
    snapshot: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"), nullable=False
    )
    gross_pay: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    total_deductions: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    net_pay: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class PayslipLine(BaseModel):
    __tablename__ = "payslip_lines"
    __table_args__ = (
        Index(
            "uq_payslip_line_task_reference",
            "reference_id",
            unique=True,
            postgresql_where=text("source = 'task'"),
            sqlite_where=text("source = 'task'"),
        ),
        CheckConstraint("line_type IN ('earning','deduction')", name="ck_payslip_line_type"),
        CheckConstraint(
            "source IN ('base','absence','late','undertime','overtime','task','override')",
            name="ck_payslip_line_source",
        ),
    )

    payslip_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payslips.id"), nullable=False, index=True
    )
    line_type: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(50))
    reference_id: Mapped[str | None] = mapped_column(String(50))


class PayrollRunLine(BaseModel):
    __tablename__ = "payroll_run_lines"

    payroll_run_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_runs.id"), nullable=False, index=True
    )
    line_type: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reference_type: Mapped[str | None] = mapped_column(String(50))
    reference_id: Mapped[str | None] = mapped_column(String(50))
    override_reason: Mapped[str | None] = mapped_column(String(1000))
    created_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )


class PayrollRunTask(Base):
    __tablename__ = "payroll_run_tasks"

    payroll_run_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("payroll_runs.id"), primary_key=True
    )
    task_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("task.id"), primary_key=True
    )
    included: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    included_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    included_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    inclusion_reason: Mapped[str | None] = mapped_column(String(1000))
    carried_over_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    carried_over_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    carry_over_reason: Mapped[str | None] = mapped_column(String(1000))
