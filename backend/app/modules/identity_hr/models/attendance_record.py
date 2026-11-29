from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class AttendanceRecord(BaseModel):
    __tablename__ = "attendance_record"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "workspace_id", "work_date", "kind",
            name="uq_attendance_user_workspace_date_kind",
        ),
        Index(
            "uq_attendance_company_user_date_kind",
            "user_id",
            "work_date",
            "kind",
            unique=True,
            postgresql_where=text("workspace_id IS NULL"),
            sqlite_where=text("workspace_id IS NULL"),
        ),
        Index(
            "uq_attendance_one_open_session_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'open'"),
            sqlite_where=text("status = 'open'"),
        ),
    )

    user_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False, index=True
    )
    workspace_id: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("workspace.id"), nullable=True, index=True
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    credited_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 6), nullable=True
    )
    reviewed_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
