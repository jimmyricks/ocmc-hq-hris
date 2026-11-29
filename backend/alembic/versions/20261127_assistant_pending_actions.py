"""Persist one-time assistant action confirmations."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261127_assistant_actions"
down_revision: Union[str, None] = "20261110_project_types"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "assistant_pending_actions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=50), nullable=False),
        sa.Column("conversation_id", sa.String(length=128), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("tool_name", sa.String(length=80), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        "ix_assistant_pending_actions_user_id",
        "assistant_pending_actions",
        ["user_id"],
    )
    op.create_index(
        "ix_assistant_pending_actions_expires_at",
        "assistant_pending_actions",
        ["expires_at"],
    )
    op.create_index(
        "ix_assistant_pending_owner_conversation",
        "assistant_pending_actions",
        ["user_id", "conversation_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_assistant_pending_owner_conversation", table_name="assistant_pending_actions")
    op.drop_index("ix_assistant_pending_actions_expires_at", table_name="assistant_pending_actions")
    op.drop_index("ix_assistant_pending_actions_user_id", table_name="assistant_pending_actions")
    op.drop_table("assistant_pending_actions")
