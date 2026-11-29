from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class StockMovement(BaseModel):
    __tablename__ = "inventory_stock_movement"
    __table_args__ = (
        CheckConstraint("quantity_delta != 0", name="ck_inventory_stock_movement_nonzero"),
        UniqueConstraint("source_type", "source_id", name="uq_inventory_stock_movement_source"),
    )

    item_id: Mapped[str] = mapped_column(String(50), ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(30), nullable=False)
    source_id: Mapped[str] = mapped_column(String(50), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
