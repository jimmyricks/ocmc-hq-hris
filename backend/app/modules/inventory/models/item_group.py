from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.base_model import BaseModel


class ItemGroup(BaseModel):
    __tablename__ = "inventory_item_group"
    __table_args__ = (UniqueConstraint("name", name="uq_inventory_item_group_name"),)

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
