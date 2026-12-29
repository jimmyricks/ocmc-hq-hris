from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class UserTaskRate(BaseModel):
    """Employee pay rate for a global task type. Required before approval."""

    __tablename__ = "user_task_rate"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "task_type_id",
            name="uq_user_task_rate_user_type",
        ),
        CheckConstraint("rate > 0", name="ck_user_task_rate_positive"),
    )

    task_type_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("task_type.id"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("core_users.id"), nullable=False, index=True
    )
    rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    is_assigned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
