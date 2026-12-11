from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.core.base_model import BaseModel


class ShortLinkClick(BaseModel):
    """Short Link Click entity model."""
    __tablename__ = "short_link_click"
    __table_args__ = (
        Index("ix_short_link_click_link_clicked_at", "short_link_id", "clicked_at"),
    )
    
    short_link_id: Mapped[str] = mapped_column(String(50), ForeignKey("short_link.id"), nullable=True, default=None)
    clicked_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    ip_hash: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    user_agent: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    referer: Mapped[str] = mapped_column(Text, nullable=True, default=None)
    country: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
    visitor_hash: Mapped[str] = mapped_column(String(255), nullable=True, default=None, index=True)
    browser: Mapped[str] = mapped_column(String(100), nullable=True, default=None)
    os: Mapped[str] = mapped_column(String(100), nullable=True, default=None)
    device_type: Mapped[str] = mapped_column(String(50), nullable=True, default=None)
    referrer_domain: Mapped[str] = mapped_column(String(255), nullable=True, default=None)
