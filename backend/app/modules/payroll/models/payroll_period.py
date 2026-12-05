from datetime import date, datetime
from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class PayrollPeriod(BaseModel):
    """Payroll Period entity model."""
    __tablename__ = "payroll_period"
    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN','LOCKED','IN_REVIEW','APPROVED','PAID')",
            name="ck_payroll_period_state",
        ),
        UniqueConstraint("start_date", "end_date", name="uq_payroll_period_dates"),
    )
    
    label: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    period_type: Mapped[str] = mapped_column(String(100), nullable=True, default="bi_monthly")
    start_date: Mapped[date] = mapped_column(Date, nullable=True, default=None)
    end_date: Mapped[date] = mapped_column(Date, nullable=True, default=None)
    cutoff: Mapped[date] = mapped_column(Date, nullable=True, default=None)
    status: Mapped[str] = mapped_column(String(100), nullable=False, default="OPEN")
    is_auto_generated: Mapped[bool] = mapped_column(Boolean, nullable=True, default=False)
    pay_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    paid_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id")
    )
