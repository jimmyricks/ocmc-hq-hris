from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class TaskType(BaseModel):
    """Task Type entity model."""
    __tablename__ = "task_type"
    __table_args__ = (
        CheckConstraint(
            "project_type IS NULL OR project_type IN ('album_ep', 'event', 'general')",
            name="ck_task_type_project_type",
        ),
    )
    
    name: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    description: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    unit: Mapped[str] = mapped_column(String(100), nullable=True, default=None)
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=True, default=True)
    submission_mode: Mapped[str] = mapped_column(String(20), nullable=True, default="link", server_default="link")
    project_type: Mapped[str | None] = mapped_column(String(30), nullable=True, default=None)
    default_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True, default=None)
    superseded_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("task_type.id"), nullable=True, default=None
    )
