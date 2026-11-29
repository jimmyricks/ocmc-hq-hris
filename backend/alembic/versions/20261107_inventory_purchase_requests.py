"""Add shared inventory, purchase requests, receipts, and stock movements."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261107_inventory"
down_revision: Union[str, None] = "20261106_bahandi_integration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _audit_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("created_by", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("last_modified_by", sa.String(50), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "inventory_item_group",
        *_audit_columns(),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.UniqueConstraint("name", name="uq_inventory_item_group_name"),
    )
    op.create_table(
        "inventory_item",
        *_audit_columns(),
        sa.Column("code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("group_id", sa.String(50), sa.ForeignKey("inventory_item_group.id"), nullable=False),
        sa.Column("unit", sa.String(40), nullable=False, server_default="each"),
        sa.Column("on_hand", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("opening_balance_recorded", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("on_hand >= 0", name="ck_inventory_item_on_hand_nonnegative"),
    )
    op.create_index("ix_inventory_item_group_id", "inventory_item", ["group_id"])
    op.create_table(
        "purchase_request",
        *_audit_columns(),
        sa.Column("requester_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=True),
        sa.Column("approved_at", sa.DateTime(), nullable=True),
        sa.Column("approved_by", sa.String(50), sa.ForeignKey("core_users.id"), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft', 'pending_approval', 'approved', 'rejected')",
            name="ck_purchase_request_status",
        ),
    )
    op.create_index("ix_purchase_request_requester_id", "purchase_request", ["requester_id"])
    op.create_index("ix_purchase_request_status", "purchase_request", ["status"])
    op.create_table(
        "purchase_request_line",
        *_audit_columns(),
        sa.Column("request_id", sa.String(50), sa.ForeignKey("purchase_request.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("item_id", sa.String(50), sa.ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(500), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_request_line_quantity"),
        sa.UniqueConstraint("request_id", "item_id", name="uq_purchase_request_line_item"),
    )
    op.create_index("ix_purchase_request_line_request_id", "purchase_request_line", ["request_id"])
    op.create_table(
        "purchase_receipt",
        *_audit_columns(),
        sa.Column("request_id", sa.String(50), sa.ForeignKey("purchase_request.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(), nullable=True),
        sa.Column("confirmed_by", sa.String(50), sa.ForeignKey("core_users.id"), nullable=True),
        sa.CheckConstraint(
            "status IN ('draft', 'pending_confirmation', 'confirmed', 'rejected')",
            name="ck_purchase_receipt_status",
        ),
    )
    op.create_index("ix_purchase_receipt_request_id", "purchase_receipt", ["request_id"])
    op.create_index("ix_purchase_receipt_status", "purchase_receipt", ["status"])
    op.create_table(
        "purchase_receipt_line",
        *_audit_columns(),
        sa.Column("receipt_id", sa.String(50), sa.ForeignKey("purchase_receipt.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("request_line_id", sa.String(50), sa.ForeignKey("purchase_request_line.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("item_id", sa.String(50), sa.ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_purchase_receipt_line_quantity"),
    )
    op.create_index("ix_purchase_receipt_line_receipt_id", "purchase_receipt_line", ["receipt_id"])
    op.create_table(
        "inventory_stock_movement",
        *_audit_columns(),
        sa.Column("item_id", sa.String(50), sa.ForeignKey("inventory_item.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity_delta", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("source_id", sa.String(50), nullable=False),
        sa.Column("reason", sa.String(500), nullable=True),
        sa.CheckConstraint("quantity_delta != 0", name="ck_inventory_stock_movement_nonzero"),
        sa.UniqueConstraint("source_type", "source_id", name="uq_inventory_stock_movement_source"),
    )
    op.create_index("ix_inventory_stock_movement_item_id", "inventory_stock_movement", ["item_id"])


def downgrade() -> None:
    op.drop_index("ix_inventory_stock_movement_item_id", table_name="inventory_stock_movement")
    op.drop_table("inventory_stock_movement")
    op.drop_index("ix_purchase_receipt_line_receipt_id", table_name="purchase_receipt_line")
    op.drop_table("purchase_receipt_line")
    op.drop_index("ix_purchase_receipt_status", table_name="purchase_receipt")
    op.drop_index("ix_purchase_receipt_request_id", table_name="purchase_receipt")
    op.drop_table("purchase_receipt")
    op.drop_index("ix_purchase_request_line_request_id", table_name="purchase_request_line")
    op.drop_table("purchase_request_line")
    op.drop_index("ix_purchase_request_status", table_name="purchase_request")
    op.drop_index("ix_purchase_request_requester_id", table_name="purchase_request")
    op.drop_table("purchase_request")
    op.drop_index("ix_inventory_item_group_id", table_name="inventory_item")
    op.drop_table("inventory_item")
    op.drop_table("inventory_item_group")
