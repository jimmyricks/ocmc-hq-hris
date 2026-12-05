"""Make task types global and rates per employee per task type.

Revision ID: 20261208_global_task_types
Revises: 20261207_done_tasks_to_approved

Snapshot tables ``task_type_pre_global``, ``user_task_rate_pre_global`` and the
``task_type_id_map`` old-ID-to-global-ID mapping are kept so the downgrade can
restore every workspace-scoped task type ID and rate row exactly.
"""
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261208_global_task_types"
down_revision: Union[str, None] = "20261207_done_tasks_to_approved"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _group_key(row) -> str:
    name = (row["name"] or "").strip().lower()
    return name or f"id:{row['id']}"


def upgrade() -> None:
    bind = op.get_bind()
    op.execute("CREATE TABLE task_type_pre_global AS SELECT * FROM task_type")
    op.execute("CREATE TABLE user_task_rate_pre_global AS SELECT * FROM user_task_rate")
    op.create_table(
        "task_type_id_map",
        sa.Column("old_id", sa.String(length=50), nullable=False),
        sa.Column("global_id", sa.String(length=50), nullable=False),
        sa.Column("workspace_id", sa.String(length=50), nullable=True),
        sa.PrimaryKeyConstraint("old_id"),
    )

    rows = bind.execute(
        sa.text(
            "SELECT id, name, workspace_id, unit, requires_approval, submission_mode, "
            "description, created_at FROM task_type ORDER BY created_at, id"
        )
    ).mappings().all()
    groups: dict[str, list] = {}
    for row in rows:
        groups.setdefault(_group_key(row), []).append(row)

    unit_conflicts = []
    approval_conflicts = []
    mapping: dict[str, str] = {}
    for members in groups.values():
        canonical = members[0]
        if len({m["unit"] for m in members}) > 1:
            unit_conflicts.append(canonical["name"])
        if len({bool(m["requires_approval"]) for m in members}) > 1:
            approval_conflicts.append(canonical["name"])
        for member in members:
            mapping[member["id"]] = canonical["id"]
        modes = {m["submission_mode"] or "link" for m in members}
        bind.execute(
            sa.text(
                "UPDATE task_type SET submission_mode = :mode, description = :description "
                "WHERE id = :id"
            ),
            {
                "id": canonical["id"],
                "mode": "link" if "link" in modes else "text",
                "description": next((m["description"] for m in members if m["description"]), None),
            },
        )
    if unit_conflicts or approval_conflicts:
        raise RuntimeError(
            "Duplicate task types disagree on unit or approval rule and must be "
            f"reconciled first. Unit conflicts: {unit_conflicts}. "
            f"Approval conflicts: {approval_conflicts}."
        )

    rate_rows = bind.execute(
        sa.text("SELECT id, user_id, task_type_id, workspace_id, rate FROM user_task_rate")
    ).mappings().all()
    rate_groups: dict[tuple[str, str], list] = {}
    for rate in rate_rows:
        global_id = mapping.get(rate["task_type_id"], rate["task_type_id"])
        rate_groups.setdefault((rate["user_id"], global_id), []).append(rate)
    for (user_id, global_id), members in rate_groups.items():
        if len({Decimal(str(m["rate"])) for m in members}) > 1:
            raise RuntimeError(
                f"Conflicting employee rates for user {user_id} on task type {global_id}: "
                + ", ".join(f"{m['workspace_id']}={m['rate']}" for m in members)
                + ". Resolve the rate before migrating."
            )
        for duplicate in members[1:]:
            bind.execute(sa.text("DELETE FROM user_task_rate WHERE id = :id"), {"id": duplicate["id"]})
        keeper = members[0]
        if keeper["task_type_id"] != global_id:
            bind.execute(
                sa.text("UPDATE user_task_rate SET task_type_id = :global_id WHERE id = :id"),
                {"global_id": global_id, "id": keeper["id"]},
            )

    with op.batch_alter_table("task") as batch:
        batch.drop_constraint("fk_task_task_type_workspace", type_="foreignkey")
    with op.batch_alter_table("task_type") as batch:
        batch.add_column(sa.Column("superseded_by", sa.String(length=50), nullable=True))
        batch.create_foreign_key("fk_task_type_superseded_by", "task_type", ["superseded_by"], ["id"])

    by_id = {row["id"]: row for row in rows}
    for old_id, global_id in mapping.items():
        bind.execute(
            sa.text(
                "INSERT INTO task_type_id_map (old_id, global_id, workspace_id) "
                "VALUES (:old_id, :global_id, :workspace_id)"
            ),
            {
                "old_id": old_id,
                "global_id": global_id,
                "workspace_id": by_id[old_id]["workspace_id"],
            },
        )
        if old_id == global_id:
            continue
        # Tasks locked to a non-open payroll period are immutable (trigger
        # task_payroll_locked); they keep their historical type row instead.
        bind.execute(
            sa.text(
                "UPDATE task SET task_type_id = :global_id WHERE task_type_id = :old_id "
                "AND NOT EXISTS (SELECT 1 FROM payroll_period p "
                "WHERE p.id = task.payroll_period_id AND p.status <> 'OPEN')"
            ),
            {"global_id": global_id, "old_id": old_id},
        )
        still_referenced = bind.scalar(
            sa.text("SELECT count(*) FROM task WHERE task_type_id = :old_id"), {"old_id": old_id}
        )
        if still_referenced:
            bind.execute(
                sa.text("UPDATE task_type SET superseded_by = :global_id WHERE id = :old_id"),
                {"global_id": global_id, "old_id": old_id},
            )
        else:
            bind.execute(sa.text("DELETE FROM task_type WHERE id = :old_id"), {"old_id": old_id})

    with op.batch_alter_table("task_type") as batch:
        batch.drop_constraint("uq_task_type_id_workspace", type_="unique")
        batch.drop_index("ix_task_type_workspace_id")
        batch.drop_column("workspace_id")
        batch.drop_column("unit_rate")

    with op.batch_alter_table("user_task_rate") as batch:
        batch.drop_constraint("uq_user_task_rate_workspace_type_user", type_="unique")
        batch.drop_index("ix_user_task_rate_user_workspace")
        batch.drop_index("ix_user_task_rate_workspace_id")
        batch.drop_column("workspace_id")
        batch.create_unique_constraint("uq_user_task_rate_user_type", ["user_id", "task_type_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    pre_type_columns = [c["name"] for c in inspector.get_columns("task_type_pre_global")]
    pre_rate_columns = [c["name"] for c in inspector.get_columns("user_task_rate_pre_global")]

    with op.batch_alter_table("task_type") as batch:
        batch.drop_constraint("fk_task_type_superseded_by", type_="foreignkey")
        batch.drop_column("superseded_by")
        batch.add_column(sa.Column("workspace_id", sa.String(length=50), nullable=True))
        batch.add_column(sa.Column("unit_rate", sa.Numeric(12, 2), nullable=True))
    with op.batch_alter_table("user_task_rate") as batch:
        batch.drop_constraint("uq_user_task_rate_user_type", type_="unique")
        batch.add_column(sa.Column("workspace_id", sa.String(length=50), nullable=True))

    type_cols = ", ".join(pre_type_columns)
    bind.execute(
        sa.text(
            f"INSERT INTO task_type ({type_cols}) SELECT {type_cols} FROM task_type_pre_global "
            "WHERE id NOT IN (SELECT id FROM task_type)"
        )
    )
    pre_types = bind.execute(sa.text("SELECT * FROM task_type_pre_global")).mappings().all()
    for pre in pre_types:
        bind.execute(
            sa.text(
                "UPDATE task_type SET workspace_id = :workspace_id, unit_rate = :unit_rate, "
                "name = :name, description = :description, unit = :unit, "
                "requires_approval = :requires_approval, submission_mode = :submission_mode "
                "WHERE id = :id"
            ),
            dict(pre),
        )

    rate_cols = ", ".join(pre_rate_columns)
    pre_rates = bind.execute(sa.text("SELECT * FROM user_task_rate_pre_global")).mappings().all()
    for pre in pre_rates:
        existing = bind.scalar(sa.text("SELECT 1 FROM user_task_rate WHERE id = :id"), {"id": pre["id"]})
        if existing:
            bind.execute(
                sa.text(
                    "UPDATE user_task_rate SET workspace_id = :workspace_id, "
                    "task_type_id = :task_type_id, user_id = :user_id, rate = :rate WHERE id = :id"
                ),
                dict(pre),
            )
        else:
            bind.execute(
                sa.text(
                    f"INSERT INTO user_task_rate ({rate_cols}) VALUES ("
                    + ", ".join(f":{c}" for c in pre_rate_columns)
                    + ")"
                ),
                dict(pre),
            )
    bind.execute(
        sa.text(
            "UPDATE user_task_rate SET workspace_id = (SELECT MIN(m.workspace_id) "
            "FROM task_type_id_map m WHERE m.global_id = user_task_rate.task_type_id) "
            "WHERE workspace_id IS NULL"
        )
    )

    bind.execute(
        sa.text(
            "UPDATE task SET task_type_id = (SELECT MIN(m.old_id) FROM task_type_id_map m "
            "WHERE m.global_id = task.task_type_id "
            "AND m.workspace_id IS NOT DISTINCT FROM task.workspace_id) "
            "WHERE task_type_id IS NOT NULL AND EXISTS (SELECT 1 FROM task_type_id_map m "
            "WHERE m.global_id = task.task_type_id "
            "AND m.workspace_id IS NOT DISTINCT FROM task.workspace_id "
            "AND m.old_id <> m.global_id)"
        )
    )

    with op.batch_alter_table("task_type") as batch:
        batch.create_unique_constraint("uq_task_type_id_workspace", ["id", "workspace_id"])
        batch.create_index("ix_task_type_workspace_id", ["workspace_id"])
    with op.batch_alter_table("task") as batch:
        batch.create_foreign_key(
            "fk_task_task_type_workspace",
            "task_type",
            ["task_type_id", "workspace_id"],
            ["id", "workspace_id"],
        )
    with op.batch_alter_table("user_task_rate") as batch:
        batch.alter_column("workspace_id", existing_type=sa.String(length=50), nullable=False)
        batch.create_unique_constraint(
            "uq_user_task_rate_workspace_type_user",
            ["workspace_id", "task_type_id", "user_id"],
        )
        batch.create_index("ix_user_task_rate_workspace_id", ["workspace_id"])
        batch.create_index("ix_user_task_rate_user_workspace", ["user_id", "workspace_id"])

    op.drop_table("task_type_id_map")
    op.drop_table("user_task_rate_pre_global")
    op.drop_table("task_type_pre_global")
