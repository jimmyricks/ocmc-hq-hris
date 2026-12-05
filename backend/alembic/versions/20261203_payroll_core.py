"""Add payroll runs, raw punch audit, adjustments, and immutable payslips."""

from datetime import timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "20261203_payroll_core"
down_revision: Union[str, None] = "20261202_payroll_adj_reason"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _audit_columns():
    return [
        sa.Column("created_by", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_modified_by", sa.String(50)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    ]


def _create_table_if_missing(table_name, *items, **kwargs):
    if not sa.inspect(op.get_bind()).has_table(table_name):
        op.create_table(table_name, *items, **kwargs)


def _create_index_if_missing(index_name, table_name, columns, **kwargs):
    indexes = sa.inspect(op.get_bind()).get_indexes(table_name)
    if not any(index.get("name") == index_name for index in indexes):
        op.create_index(index_name, table_name, columns, **kwargs)


def upgrade() -> None:
    op.add_column("core_users", sa.Column("employment_type", sa.String(20), nullable=False, server_default="part_time"))
    op.add_column("core_users", sa.Column("base_rate", sa.Numeric(12, 2)))
    op.add_column("core_users", sa.Column("rate_divisor", sa.Integer(), nullable=False, server_default="313"))
    op.add_column("core_users", sa.Column("hours_per_day", sa.Numeric(4, 2), nullable=False, server_default="8"))
    with op.batch_alter_table("core_users") as batch:
        batch.create_check_constraint(
            "ck_core_users_employment_type",
            "employment_type IN ('full_time','part_time')",
        )
    op.add_column("payroll_settings", sa.Column("shift_start", sa.String(5), nullable=False, server_default="09:00"))
    op.add_column("payroll_settings", sa.Column("shift_end", sa.String(5), nullable=False, server_default="18:00"))
    op.add_column("payroll_settings", sa.Column("grace_minutes", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("payroll_settings", sa.Column("overtime_multiplier", sa.Numeric(4, 2), nullable=False, server_default="1.25"))
    op.add_column("payroll_settings", sa.Column("work_week", sa.String(20), nullable=False, server_default="0,1,2,3,4,5"))
    if "default_period_end_day" in {column["name"] for column in sa.inspect(op.get_bind()).get_columns("payroll_settings")}:
        op.execute("UPDATE payroll_settings SET default_period_end_day = 15 WHERE default_period_end_day = 14")

    op.add_column("payroll_period", sa.Column("pay_date", sa.Date()))
    op.add_column("payroll_period", sa.Column("locked_at", sa.DateTime(timezone=True)))
    op.add_column("payroll_period", sa.Column("locked_by", sa.String(50), sa.ForeignKey("core_users.id")))
    op.add_column("payroll_period", sa.Column("approved_at", sa.DateTime(timezone=True)))
    op.add_column("payroll_period", sa.Column("approved_by", sa.String(50), sa.ForeignKey("core_users.id")))
    op.add_column("payroll_period", sa.Column("paid_at", sa.DateTime(timezone=True)))
    op.add_column("payroll_period", sa.Column("paid_by", sa.String(50), sa.ForeignKey("core_users.id")))
    op.execute("UPDATE payroll_period SET status = CASE lower(status) WHEN 'open' THEN 'OPEN' WHEN 'closed' THEN 'APPROVED' WHEN 'paid' THEN 'PAID' ELSE upper(status) END")
    op.execute("UPDATE payroll_period SET pay_date = end_date WHERE pay_date IS NULL")
    op.alter_column("payroll_period", "pay_date", nullable=False)
    with op.batch_alter_table("payroll_period") as batch:
        batch.create_check_constraint(
            "ck_payroll_period_state",
            "status IN ('OPEN','LOCKED','IN_REVIEW','APPROVED','PAID')",
        )
        batch.create_unique_constraint(
            "uq_payroll_period_dates", ["start_date", "end_date"]
        )

    _create_table_if_missing(
        "payroll_runs",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("payroll_period_id", sa.String(50), sa.ForeignKey("payroll_period.id"), nullable=False),
        sa.Column("employee_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("employment_type", sa.String(20), nullable=False),
        sa.Column("base_rate_snapshot", sa.Numeric(12, 2)),
        sa.Column("rate_divisor_snapshot", sa.Integer(), nullable=False, server_default="313"),
        sa.Column("hours_per_day_snapshot", sa.Numeric(4, 2), nullable=False, server_default="8"),
        sa.Column("status", sa.String(20), nullable=False, server_default="DRAFT"),
        sa.Column("dtr_status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("dtr_approved_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("dtr_approved_at", sa.DateTime(timezone=True)),
        sa.Column("anomaly_acknowledged_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("anomaly_acknowledged_at", sa.DateTime(timezone=True)),
        sa.Column("anomaly_acknowledgement_reason", sa.String(1000)),
        sa.Column("approved_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        *_audit_columns(),
        sa.CheckConstraint("status IN ('DRAFT','APPROVED')", name="ck_payroll_run_status"),
        sa.CheckConstraint("dtr_status IN ('N/A','PENDING','APPROVED')", name="ck_payroll_run_dtr_status"),
        sa.UniqueConstraint("payroll_period_id", "employee_id", name="uq_payroll_run_period_employee"),
    )
    _create_index_if_missing("ix_payroll_runs_payroll_period_id", "payroll_runs", ["payroll_period_id"])
    _create_index_if_missing("ix_payroll_runs_employee_id", "payroll_runs", ["employee_id"])

    _create_table_if_missing(
        "payslips",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("payroll_run_id", sa.String(50), sa.ForeignKey("payroll_runs.id"), nullable=False, unique=True),
        sa.Column("employee_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("payroll_period_id", sa.String(50), sa.ForeignKey("payroll_period.id"), nullable=False),
        sa.Column(
            "snapshot",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("gross_pay", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_deductions", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("net_pay", sa.Numeric(12, 2), nullable=False),
        *_audit_columns(),
    )
    _create_table_if_missing(
        "payslip_lines",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("payslip_id", sa.String(50), sa.ForeignKey("payslips.id"), nullable=False),
        sa.Column("line_type", sa.String(20), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reference_type", sa.String(50)),
        sa.Column("reference_id", sa.String(50)),
        *_audit_columns(),
        sa.CheckConstraint("line_type IN ('earning','deduction')", name="ck_payslip_line_type"),
        sa.CheckConstraint("source IN ('base','absence','late','undertime','overtime','task','override')", name="ck_payslip_line_source"),
    )
    _create_index_if_missing("ix_payslip_lines_payslip_id", "payslip_lines", ["payslip_id"])
    _create_index_if_missing(
        "uq_payslip_line_task_reference",
        "payslip_lines",
        ["reference_id"],
        unique=True,
        postgresql_where=sa.text("source = 'task'"),
        sqlite_where=sa.text("source = 'task'"),
    )
    _create_table_if_missing(
        "payroll_run_lines",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("payroll_run_id", sa.String(50), sa.ForeignKey("payroll_runs.id"), nullable=False),
        sa.Column("line_type", sa.String(20), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reference_type", sa.String(50)),
        sa.Column("reference_id", sa.String(50)),
        sa.Column("override_reason", sa.String(1000)),
        *_audit_columns(),
    )
    _create_index_if_missing("ix_payroll_run_lines_payroll_run_id", "payroll_run_lines", ["payroll_run_id"])
    _create_table_if_missing(
        "payroll_run_tasks",
        sa.Column("payroll_run_id", sa.String(50), sa.ForeignKey("payroll_runs.id"), primary_key=True),
        sa.Column("task_id", sa.String(50), sa.ForeignKey("task.id"), primary_key=True),
        sa.Column("included", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("included_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("included_at", sa.DateTime(timezone=True)),
        sa.Column("inclusion_reason", sa.String(1000)),
        sa.Column("carried_over_by", sa.String(50), sa.ForeignKey("core_users.id")),
        sa.Column("carried_over_at", sa.DateTime(timezone=True)),
        sa.Column("carry_over_reason", sa.String(1000)),
    )
    _create_table_if_missing(
        "dtr_adjustments",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("payroll_period_id", sa.String(50), sa.ForeignKey("payroll_period.id"), nullable=False),
        sa.Column("employee_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("adjustment_type", sa.String(30), nullable=False),
        sa.Column("minutes", sa.Integer()),
        sa.Column("reason", sa.String(1000), nullable=False),
        sa.Column("created_by", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        *[column for column in _audit_columns() if column.name != "created_by"],
    )
    _create_index_if_missing("ix_dtr_adjustments_period_employee", "dtr_adjustments", ["payroll_period_id", "employee_id"])
    _create_table_if_missing(
        "time_punches",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("employee_id", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("punch_in", sa.DateTime(timezone=True), nullable=False),
        sa.Column("punch_out", sa.DateTime(timezone=True)),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("source", sa.String(20), nullable=False, server_default="employee"),
        *_audit_columns(),
    )
    _create_index_if_missing("ix_time_punches_employee_work_date", "time_punches", ["employee_id", "work_date"])
    _create_table_if_missing(
        "time_punch_audit",
        sa.Column("id", sa.String(50), primary_key=True),
        sa.Column("punch_id", sa.String(50), sa.ForeignKey("time_punches.id"), nullable=False),
        sa.Column("changed_by", sa.String(50), sa.ForeignKey("core_users.id"), nullable=False),
        sa.Column("changed_by_role", sa.String(20), nullable=False),
        sa.Column("old_punch_in", sa.DateTime(timezone=True)),
        sa.Column("old_punch_out", sa.DateTime(timezone=True)),
        sa.Column("new_punch_in", sa.DateTime(timezone=True)),
        sa.Column("new_punch_out", sa.DateTime(timezone=True)),
        sa.Column("reason", sa.Text()),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        *_audit_columns(),
    )
    _create_index_if_missing("ix_time_punch_audit_punch_id", "time_punch_audit", ["punch_id"])

    op.add_column("task", sa.Column("pay_amount", sa.Numeric(12, 2)))
    op.add_column("task", sa.Column("is_out_of_scope", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("task", sa.Column("approved_by", sa.String(50), sa.ForeignKey("core_users.id")))
    op.add_column("task", sa.Column("approved_at", sa.DateTime(timezone=True)))
    op.add_column("task", sa.Column("payroll_period_id", sa.String(50), sa.ForeignKey("payroll_period.id")))
    op.add_column("task", sa.Column("payslip_id", sa.String(50), sa.ForeignKey("payslips.id")))
    _create_index_if_missing("ix_task_payroll_period_id", "task", ["payroll_period_id"])
    _create_index_if_missing("ix_task_payroll_status_period", "task", ["status", "payroll_period_id"])

    # Existing attendance rows are raw punches in the legacy schema; backfill without rewriting them.
    bind = op.get_bind()
    approved_tasks = bind.execute(sa.text("""
        SELECT ta.task_id, ts.approved_amount, a.approver_id, a.decided_at
        FROM task_assignment ta
        JOIN task_submission ts ON ts.task_assignment_id = ta.id
        JOIN task_approval a ON a.task_submission_id = ts.id
        WHERE ts.status = 'approved' AND a.decision = 'approved'
        ORDER BY a.decided_at DESC
    """)).mappings()
    for row in approved_tasks:
        bind.execute(
            sa.text("""
                UPDATE task SET pay_amount = COALESCE(pay_amount, :amount),
                    approved_by = COALESCE(approved_by, :approver),
                    approved_at = COALESCE(approved_at, :approved_at)
                WHERE id = :task_id
            """),
            {"task_id": row["task_id"], "amount": row["approved_amount"],
             "approver": row["approver_id"], "approved_at": row["decided_at"]},
        )

    rows = bind.execute(sa.text("SELECT id, user_id, started_at, ended_at, work_date FROM attendance_record")).mappings()
    for row in rows:
        punch_id = f"legacy-{row['id']}"[:50]
        punch_in = row["started_at"]
        punch_out = row["ended_at"]
        if punch_in and punch_in.tzinfo is None:
            punch_in = punch_in.replace(tzinfo=timezone.utc)
        if punch_out and punch_out.tzinfo is None:
            punch_out = punch_out.replace(tzinfo=timezone.utc)
        bind.execute(
            sa.text("INSERT INTO time_punches (id, employee_id, punch_in, punch_out, work_date, source, created_at, updated_at) VALUES (:id, :employee_id, :punch_in, :punch_out, :work_date, 'employee', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"),
            {"id": punch_id, "employee_id": row["user_id"], "punch_in": punch_in, "punch_out": punch_out, "work_date": row["work_date"]},
        )
        bind.execute(
            sa.text("""
                INSERT INTO time_punch_audit (
                    id, punch_id, changed_by, changed_by_role,
                    new_punch_in, new_punch_out, changed_at,
                    created_by, last_modified_by, created_at, updated_at
                ) VALUES (
                    :id, :punch_id, :employee_id, 'employee',
                    :punch_in, :punch_out, CURRENT_TIMESTAMP,
                    :employee_id, :employee_id, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                )
            """),
            {
                "id": f"legacy-audit-{row['id']}"[:50],
                "punch_id": punch_id,
                "employee_id": row["user_id"],
                "punch_in": punch_in,
                "punch_out": punch_out,
            },
        )
    _create_index_if_missing(
        "uq_time_punches_one_open_per_employee",
        "time_punches",
        ["employee_id"],
        unique=True,
        postgresql_where=sa.text("punch_out IS NULL"),
        sqlite_where=sa.text("punch_out IS NULL"),
    )

    if bind.dialect.name == "postgresql":
        op.execute("""
        CREATE FUNCTION reject_payslip_mutation() RETURNS trigger AS $$
        BEGIN RAISE EXCEPTION 'approved payslips are immutable'; END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER payslips_immutable BEFORE UPDATE OR DELETE ON payslips
        FOR EACH ROW EXECUTE FUNCTION reject_payslip_mutation();
        CREATE TRIGGER payslip_lines_immutable BEFORE UPDATE OR DELETE ON payslip_lines
        FOR EACH ROW EXECUTE FUNCTION reject_payslip_mutation();
        CREATE FUNCTION reject_locked_punch_update() RETURNS trigger AS $$
        BEGIN
          IF EXISTS (SELECT 1 FROM payroll_period p WHERE p.start_date <= OLD.work_date AND p.end_date >= OLD.work_date AND p.status <> 'OPEN') THEN
            RAISE EXCEPTION 'punches are immutable after payroll lock';
          END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER time_punch_locked BEFORE UPDATE OR DELETE ON time_punches
        FOR EACH ROW EXECUTE FUNCTION reject_locked_punch_update();
        CREATE FUNCTION reject_locked_task_update() RETURNS trigger AS $$
        BEGIN
          IF OLD.payslip_id IS NOT NULL AND NEW.payslip_id IS DISTINCT FROM OLD.payslip_id THEN
            RAISE EXCEPTION 'a task may only be assigned to one payslip';
          END IF;
          IF OLD.payroll_period_id IS NOT NULL AND EXISTS (SELECT 1 FROM payroll_period p WHERE p.id = OLD.payroll_period_id AND p.status <> 'OPEN')
             AND NOT (NEW.payroll_period_id IS NULL AND (to_jsonb(NEW) - 'payroll_period_id' - 'updated_at' - 'last_modified_by') IS NOT DISTINCT FROM (to_jsonb(OLD) - 'payroll_period_id' - 'updated_at' - 'last_modified_by'))
             AND (to_jsonb(NEW) - 'payslip_id' - 'updated_at' - 'last_modified_by') IS DISTINCT FROM (to_jsonb(OLD) - 'payslip_id' - 'updated_at' - 'last_modified_by') THEN
            RAISE EXCEPTION 'payroll-locked tasks are immutable';
          END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER task_payroll_locked BEFORE UPDATE ON task
        FOR EACH ROW EXECUTE FUNCTION reject_locked_task_update();
        CREATE FUNCTION reject_locked_assignment_update() RETURNS trigger AS $$
        DECLARE target_task_id text;
        BEGIN
          IF TG_OP = 'DELETE' THEN
            target_task_id := OLD.task_id;
          ELSE
            target_task_id := NEW.task_id;
          END IF;
          IF EXISTS (
            SELECT 1
            FROM task t
            JOIN payroll_period p ON p.id = t.payroll_period_id
            WHERE t.id = target_task_id AND p.status <> 'OPEN'
          ) THEN
            RAISE EXCEPTION 'payroll-locked task assignments are immutable';
          END IF;
          IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER task_assignment_payroll_locked
        BEFORE INSERT OR UPDATE OR DELETE ON task_assignment
        FOR EACH ROW EXECUTE FUNCTION reject_locked_assignment_update();
        CREATE FUNCTION enforce_payroll_period_transition() RETURNS trigger AS $$
        BEGIN
          IF NEW.status <> OLD.status AND NOT (
            (OLD.status = 'OPEN' AND NEW.status = 'LOCKED') OR
            (OLD.status = 'LOCKED' AND NEW.status = 'IN_REVIEW') OR
            (OLD.status = 'IN_REVIEW' AND NEW.status = 'APPROVED') OR
            (OLD.status = 'APPROVED' AND NEW.status = 'PAID')
          ) THEN RAISE EXCEPTION 'illegal payroll period state transition'; END IF;
          RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        CREATE TRIGGER payroll_period_state_transition BEFORE UPDATE OF status ON payroll_period
        FOR EACH ROW EXECUTE FUNCTION enforce_payroll_period_transition();
        """)


def downgrade() -> None:
    bind = op.get_bind()
    with op.batch_alter_table("payroll_period") as batch:
        batch.drop_constraint("ck_payroll_period_state", type_="check")
        batch.drop_constraint("uq_payroll_period_dates", type_="unique")
    op.execute("""
        UPDATE payroll_period SET status = CASE status
          WHEN 'OPEN' THEN 'open'
          WHEN 'LOCKED' THEN 'open'
          WHEN 'IN_REVIEW' THEN 'open'
          WHEN 'APPROVED' THEN 'closed'
          WHEN 'PAID' THEN 'paid'
          ELSE lower(status)
        END
    """)
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS task_payroll_locked ON task")
        op.execute("DROP FUNCTION IF EXISTS reject_locked_task_update()")
        op.execute("DROP TRIGGER IF EXISTS task_assignment_payroll_locked ON task_assignment")
        op.execute("DROP FUNCTION IF EXISTS reject_locked_assignment_update()")
        op.execute("DROP TRIGGER IF EXISTS time_punch_locked ON time_punches")
        op.execute("DROP FUNCTION IF EXISTS reject_locked_punch_update()")
        op.execute("DROP TRIGGER IF EXISTS payslip_lines_immutable ON payslip_lines")
        op.execute("DROP TRIGGER IF EXISTS payslips_immutable ON payslips")
        op.execute("DROP FUNCTION IF EXISTS reject_payslip_mutation()")
        op.execute("DROP TRIGGER IF EXISTS payroll_period_state_transition ON payroll_period")
        op.execute("DROP FUNCTION IF EXISTS enforce_payroll_period_transition()")
    op.drop_index("uq_time_punches_one_open_per_employee", table_name="time_punches")
    op.drop_index("uq_payslip_line_task_reference", table_name="payslip_lines")
    for column in ("payslip_id", "payroll_period_id", "approved_at", "approved_by", "is_out_of_scope", "pay_amount"):
        op.drop_column("task", column)
    for table in ("time_punch_audit", "time_punches", "dtr_adjustments", "payroll_run_tasks", "payroll_run_lines", "payslip_lines", "payslips", "payroll_runs"):
        op.drop_table(table)
    with op.batch_alter_table("core_users") as batch:
        batch.drop_constraint("ck_core_users_employment_type", type_="check")
    for column in ("hours_per_day", "rate_divisor", "base_rate", "employment_type"):
        op.drop_column("core_users", column)
    for column in ("work_week", "overtime_multiplier", "grace_minutes", "shift_end", "shift_start"):
        op.drop_column("payroll_settings", column)
    for column in ("paid_by", "paid_at", "approved_by", "approved_at", "locked_by", "locked_at", "pay_date"):
        op.drop_column("payroll_period", column)
