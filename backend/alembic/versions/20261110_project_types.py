"""Add the product-level project type taxonomy."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261110_project_types"
down_revision: Union[str, None] = "20261109_company_attendance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("project"):
        return

    columns = {column["name"] for column in inspector.get_columns("project")}
    if "project_type" not in columns:
        with op.batch_alter_table("project") as batch:
            batch.add_column(
                sa.Column(
                    "project_type",
                    sa.String(length=30),
                    nullable=True,
                    server_default="general",
                )
            )

    op.execute(
        sa.text(
            "UPDATE project SET project_type = 'album_ep' "
            "WHERE integration_kind = 'album'"
        )
    )

    constraints = {
        constraint["name"]
        for constraint in sa.inspect(bind).get_check_constraints("project")
    }
    if "ck_project_project_type" not in constraints:
        with op.batch_alter_table("project") as batch:
            batch.create_check_constraint(
                "ck_project_project_type",
                "project_type IS NOT NULL AND project_type IN ('album_ep', 'event', 'general')",
            )


def downgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("project"):
        return

    columns = {column["name"] for column in sa.inspect(bind).get_columns("project")}
    if "project_type" not in columns:
        return

    constraints = {
        constraint["name"]
        for constraint in sa.inspect(bind).get_check_constraints("project")
    }
    with op.batch_alter_table("project") as batch:
        if "ck_project_project_type" in constraints:
            batch.drop_constraint("ck_project_project_type", type_="check")
        batch.drop_column("project_type")
