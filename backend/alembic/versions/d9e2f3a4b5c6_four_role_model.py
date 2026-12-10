"""Four-role model: rename display names, remove technician and viewer

Revision ID: d9e2f3a4b5c6
Revises: c8f1a2b3d4e5
Create Date: 2026-12-11

Data migration. Display names are cosmetic; role codes are unchanged.
The technician and viewer roles are removed entirely: their user assignments
and entity permission rows are deleted first to satisfy foreign keys.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d9e2f3a4b5c6"
down_revision: Union[str, None] = "c8f1a2b3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RENAMES = {
    "administrator": "Admin",
    "project_manager": "Supervisor",
    "hr": "Human Resource Admin",
    "employee": "Employee",
}
REMOVED = ("technician", "viewer")


def upgrade() -> None:
    bind = op.get_bind()
    for code, name in RENAMES.items():
        bind.execute(
            sa.text("UPDATE core_roles SET name = :name WHERE code = :code"),
            {"name": name, "code": code},
        )
    for code in REMOVED:
        role_id = bind.execute(
            sa.text("SELECT id FROM core_roles WHERE code = :code"), {"code": code}
        ).scalar()
        if role_id is None:
            continue
        bind.execute(sa.text("DELETE FROM core_user_roles WHERE role_id = :rid"), {"rid": role_id})
        bind.execute(sa.text("DELETE FROM core_entity_permissions WHERE role_id = :rid"), {"rid": role_id})
        bind.execute(sa.text("DELETE FROM core_roles WHERE id = :rid"), {"rid": role_id})


def downgrade() -> None:
    bind = op.get_bind()
    reverse = {
        "administrator": "Administrator",
        "project_manager": "Project Manager",
        "hr": "HR",
        "employee": "Employee",
    }
    for code, name in reverse.items():
        bind.execute(
            sa.text("UPDATE core_roles SET name = :name WHERE code = :code"),
            {"name": name, "code": code},
        )
    # Removed roles are not recreated on downgrade; reseeding restores them
    # only if the code-level role map is also reverted.
