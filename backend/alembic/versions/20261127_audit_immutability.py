"""Prevent mutation of audit and stock-ledger records."""

from typing import Sequence, Union

from alembic import op


revision: str = "20261127_audit_immutability"
down_revision: Union[str, None] = "20261127_inventory_ledger"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION reject_immutable_record_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'Records in % are append-only', TG_TABLE_NAME
                USING ERRCODE = 'integrity_constraint_violation';
        END;
        $$
        """
    )
    for table in ("oc_audit_log", "ledger", "inventory_stock_movement"):
        op.execute(
            f"""
            CREATE TRIGGER {table}_append_only
            BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_record_mutation()
            """
        )


def downgrade() -> None:
    for table in ("oc_audit_log", "ledger", "inventory_stock_movement"):
        op.execute(f"DROP TRIGGER {table}_append_only ON {table}")
    op.execute("DROP FUNCTION reject_immutable_record_mutation()")
