from sqlalchemy import Boolean, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class Notification(BaseModel):
    """Notification entity model."""
    __tablename__ = "notification"
    __table_args__ = (
        Index("ix_notification_user_created_id", "user_id", "created_at", "id"),
        Index("ix_notification_user_read_created", "user_id", "is_read", "created_at"),
    )

    user_id: Mapped[str] = mapped_column(String(50), ForeignKey("core_users.id"), nullable=True, default=None)
    reference_entity: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    reference_id: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    type: Mapped[str] = mapped_column(String(100), nullable=True, default=None)
    message: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=True, default=False)
    dedupe_key: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True, default=None)
