from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class PurchaseReceipt(BaseModel):
    __tablename__ = "purchase_receipt"
    __table_args__ = (CheckConstraint("status IN ('draft', 'pending_confirmation', 'confirmed', 'rejected')", name="ck_purchase_receipt_status"),)

    request_id: Mapped[str] = mapped_column(String(50), ForeignKey("purchase_request.id", ondelete="RESTRICT"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft", index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    confirmed_by: Mapped[str | None] = mapped_column(String(50), ForeignKey("core_users.id"), nullable=True)


class PurchaseReceiptLine(BaseModel):
    __tablename__ = "purchase_receipt_line"
    __table_args__ = (CheckConstraint("quantity > 0", name="ck_purchase_receipt_line_quantity"),)

    receipt_id: Mapped[str] = mapped_column(String(50), ForeignKey("purchase_receipt.id", ondelete="RESTRICT"), nullable=False, index=True)
    request_line_id: Mapped[str] = mapped_column(String(50), ForeignKey("purchase_request_line.id", ondelete="RESTRICT"), nullable=False)
    item_id: Mapped[str] = mapped_column(String(50), ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
