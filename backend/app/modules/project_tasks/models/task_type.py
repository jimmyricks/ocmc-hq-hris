from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class TaskType(BaseModel):
    """Task Type entity model."""
    __tablename__ = "task_type"
    
    name: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    description: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    unit: Mapped[str] = mapped_column(String(100), nullable=True, default=None)
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=True, default=True)
    submission_mode: Mapped[str] = mapped_column(String(20), nullable=True, default="link", server_default="link")
    default_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True, default=None)
    superseded_by: Mapped[str | None] = mapped_column(
        String(50), ForeignKey("task_type.id"), nullable=True, default=None
    )
