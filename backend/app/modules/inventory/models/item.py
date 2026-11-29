from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, false, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class InventoryItem(BaseModel):
    __tablename__ = "inventory_item"
    __table_args__ = (
        CheckConstraint("reorder_level >= 0", name="ck_inventory_item_reorder_level_nonnegative"),
    )

    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    group_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("inventory_item_group.id"), nullable=False, index=True
    )
    unit: Mapped[str] = mapped_column(String(40), nullable=False, default="each")
    reorder_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    opening_balance_recorded: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
