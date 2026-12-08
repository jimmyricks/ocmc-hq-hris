"""Drop the retired payroll_entry, payroll_line_item, and invoice tables.

These tables held the pre-run payroll model. They were empty in every
environment (checked before this revision), and payroll runs and payslips
replaced them. The downgrade recreates the empty tables with the same DDL.

Revision ID: d4e8a1f7b2c9
Revises: c2a7f4e9d1b3
Create Date: 2026-12-08
"""

from alembic import op

revision = "d4e8a1f7b2c9"
down_revision = "c2a7f4e9d1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP TABLE invoice")
    op.execute("DROP TABLE payroll_line_item")
    op.execute("DROP TABLE payroll_entry")


def downgrade() -> None:
    op.execute("""
CREATE TABLE payroll_entry (
    payroll_period_id character varying(50),
    user_id character varying(50),
    total_tasks integer,
    total_amount numeric(12,2),
    status character varying(100),
    generated_at timestamp without time zone,
    approved_by character varying(50),
    approved_at timestamp without time zone,
    id character varying(50) NOT NULL,
    created_by character varying(50),
    created_at timestamp without time zone NOT NULL,
    last_modified_by character varying(50),
    updated_at timestamp without time zone NOT NULL,
    CONSTRAINT payroll_entry_pkey PRIMARY KEY (id),
    CONSTRAINT payroll_entry_approved_by_fkey FOREIGN KEY (approved_by) REFERENCES core_users(id),
    CONSTRAINT payroll_entry_payroll_period_id_fkey FOREIGN KEY (payroll_period_id) REFERENCES payroll_period(id),
    CONSTRAINT payroll_entry_user_id_fkey FOREIGN KEY (user_id) REFERENCES core_users(id)
)""")
    op.execute("""
CREATE TABLE payroll_line_item (
    payroll_entry_id character varying(50),
    idx integer,
    task_submission_id character varying(50),
    workspace_id character varying(50),
    rate numeric(12,2),
    quantity double precision,
    amount numeric(12,2),
    adjustment_reason text,
    id character varying(50) NOT NULL,
    created_by character varying(50),
    created_at timestamp without time zone NOT NULL,
    last_modified_by character varying(50),
    updated_at timestamp without time zone NOT NULL,
    CONSTRAINT payroll_line_item_pkey PRIMARY KEY (id),
    CONSTRAINT payroll_line_item_payroll_entry_id_fkey FOREIGN KEY (payroll_entry_id) REFERENCES payroll_entry(id),
    CONSTRAINT payroll_line_item_task_submission_id_fkey FOREIGN KEY (task_submission_id) REFERENCES task_submission(id),
    CONSTRAINT payroll_line_item_workspace_id_fkey FOREIGN KEY (workspace_id) REFERENCES workspace(id)
)""")
    op.execute("CREATE INDEX ix_payroll_line_item_workspace_id ON payroll_line_item USING btree (workspace_id)")
    op.execute("""
CREATE TABLE invoice (
    invoice_number character varying(255),
    payroll_entry_id character varying(50),
    payroll_period_id character varying(50),
    user_id character varying(50),
    total_tasks integer,
    total_amount numeric(12,2),
    currency character varying(100),
    status character varying(100),
    issued_at timestamp without time zone,
    paid_at timestamp without time zone,
    id character varying(50) NOT NULL,
    created_by character varying(50),
    created_at timestamp without time zone NOT NULL,
    last_modified_by character varying(50),
    updated_at timestamp without time zone NOT NULL,
    CONSTRAINT invoice_pkey PRIMARY KEY (id),
    CONSTRAINT uq_invoice_payroll_entry_id UNIQUE (payroll_entry_id),
    CONSTRAINT invoice_payroll_entry_id_fkey FOREIGN KEY (payroll_entry_id) REFERENCES payroll_entry(id),
    CONSTRAINT invoice_payroll_period_id_fkey FOREIGN KEY (payroll_period_id) REFERENCES payroll_period(id),
    CONSTRAINT invoice_user_id_fkey FOREIGN KEY (user_id) REFERENCES core_users(id)
)""")
