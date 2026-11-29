from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class PurchaseRequest(BaseModel):
    __tablename__ = "purchase_request"
    __table_args__ = (CheckConstraint("status IN ('draft', 'pending_approval', 'approved', 'rejected')", name="ck_purchase_request_status"),)

    requester_id: Mapped[str] = mapped_column(String(50), ForeignKey("core_users.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft", index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(50), ForeignKey("core_users.id"), nullable=True)


class PurchaseRequestLine(BaseModel):
    __tablename__ = "purchase_request_line"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_purchase_request_line_quantity"),
        UniqueConstraint("request_id", "item_id", name="uq_purchase_request_line_item"),
    )

    request_id: Mapped[str] = mapped_column(String(50), ForeignKey("purchase_request.id", ondelete="RESTRICT"), nullable=False, index=True)
    item_id: Mapped[str] = mapped_column(String(50), ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
