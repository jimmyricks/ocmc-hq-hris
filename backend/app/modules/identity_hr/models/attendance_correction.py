from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class AttendanceCorrectionRequest(BaseModel):
    __tablename__ = "attendance_correction_request"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_attendance_correction_status",
        ),
        Index(
            "uq_attendance_correction_one_pending_per_record",
            "attendance_record_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
    )

    attendance_record_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("attendance_record.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=False, index=True
    )
    proposed_started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    proposed_ended_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    reviewed_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("core_users.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
