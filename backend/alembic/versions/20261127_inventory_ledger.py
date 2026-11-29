"""Derive inventory balances from stock movements."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261127_inventory_ledger"
down_revision: Union[str, None] = "20261127_assistant_actions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "inventory_item",
        sa.Column("reorder_level", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_check_constraint(
        "ck_inventory_item_reorder_level_nonnegative",
        "inventory_item",
        "reorder_level >= 0",
    )
    op.execute(
        """
        INSERT INTO inventory_stock_movement
            (id, item_id, quantity_delta, source_type, source_id, reason,
             created_by, created_at, last_modified_by, updated_at)
        SELECT md5('legacy-reconciliation:' || item.id),
               item.id,
               item.on_hand - COALESCE(SUM(movement.quantity_delta), 0),
               'legacy_reconciliation',
               item.id,
               'Opening ledger balance migrated from inventory_item.on_hand',
               item.created_by,
               item.created_at,
               item.last_modified_by,
               item.updated_at
        FROM inventory_item AS item
        LEFT JOIN inventory_stock_movement AS movement
            ON movement.item_id = item.id
        GROUP BY item.id
        HAVING item.on_hand - COALESCE(SUM(movement.quantity_delta), 0) <> 0
        """
    )
    op.execute(
        "UPDATE inventory_item SET opening_balance_recorded = TRUE WHERE on_hand > 0"
    )
    op.drop_constraint(
        "ck_inventory_item_on_hand_nonnegative",
        "inventory_item",
        type_="check",
    )
    op.drop_column("inventory_item", "on_hand")


def downgrade() -> None:
    op.add_column(
        "inventory_item",
        sa.Column("on_hand", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute(
        """
        UPDATE inventory_item AS item
        SET on_hand = COALESCE((
            SELECT SUM(movement.quantity_delta)
            FROM inventory_stock_movement AS movement
            WHERE movement.item_id = item.id
        ), 0)
        """
    )
    op.create_check_constraint(
        "ck_inventory_item_on_hand_nonnegative",
        "inventory_item",
        "on_hand >= 0",
    )
    op.drop_constraint(
        "ck_inventory_item_reorder_level_nonnegative",
        "inventory_item",
        type_="check",
    )
    op.drop_column("inventory_item", "reorder_level")
