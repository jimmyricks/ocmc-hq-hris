"""baseline

Revision ID: 0aca5dfea056
Revises: 
Create Date: 2026-12-06 02:24:39.092771

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0aca5dfea056'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Database-level guards that autogenerate cannot express: append-only and
# payroll-lock triggers and their functions. Captured verbatim from the live
# schema. Partial unique indexes come from the model __table_args__ instead.
GUARDS_SQL = r"""
-- Functions

CREATE OR REPLACE FUNCTION public.enforce_payroll_period_transition()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
        BEGIN
          IF NEW.status <> OLD.status AND NOT (
            (OLD.status = 'OPEN' AND NEW.status = 'LOCKED') OR
            (OLD.status = 'LOCKED' AND NEW.status = 'IN_REVIEW') OR
            (OLD.status = 'IN_REVIEW' AND NEW.status = 'APPROVED') OR
            (OLD.status = 'APPROVED' AND NEW.status = 'PAID')
          ) THEN RAISE EXCEPTION 'illegal payroll period state transition'; END IF;
          RETURN NEW;
        END;
        $function$;

CREATE OR REPLACE FUNCTION public.reject_immutable_record_mutation()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
        BEGIN
            RAISE EXCEPTION 'Records in % are append-only', TG_TABLE_NAME
                USING ERRCODE = 'integrity_constraint_violation';
        END;
        $function$;

CREATE OR REPLACE FUNCTION public.reject_locked_assignment_update()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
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
        $function$;

CREATE OR REPLACE FUNCTION public.reject_locked_punch_update()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
        BEGIN
          IF EXISTS (SELECT 1 FROM payroll_period p WHERE p.start_date <= OLD.work_date AND p.end_date >= OLD.work_date AND p.status <> 'OPEN') THEN
            RAISE EXCEPTION 'punches are immutable after payroll lock';
          END IF;
          RETURN NEW;
        END;
        $function$;

CREATE OR REPLACE FUNCTION public.reject_locked_task_update()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
BEGIN
  IF OLD.payslip_id IS NOT NULL AND NEW.payslip_id IS DISTINCT FROM OLD.payslip_id THEN
    RAISE EXCEPTION 'a task may only be assigned to one payslip';
  END IF;
  IF OLD.payroll_period_id IS NOT NULL AND EXISTS (
       SELECT 1 FROM payroll_period p WHERE p.id = OLD.payroll_period_id AND p.status <> 'OPEN') THEN
    IF (to_jsonb(NEW) - 'payroll_period_id' - 'status' - 'payslip_id' - 'updated_at' - 'last_modified_by')
       IS DISTINCT FROM
       (to_jsonb(OLD) - 'payroll_period_id' - 'status' - 'payslip_id' - 'updated_at' - 'last_modified_by') THEN
      RAISE EXCEPTION 'payroll-locked tasks are immutable';
    END IF;
    IF NEW.payroll_period_id IS DISTINCT FROM OLD.payroll_period_id AND NEW.payroll_period_id IS NOT NULL THEN
      RAISE EXCEPTION 'payroll-locked tasks are immutable';
    END IF;
    IF NEW.status IS DISTINCT FROM OLD.status AND NOT (
         (OLD.status = 'approved' AND NEW.status = 'closed' AND NEW.payroll_period_id = OLD.payroll_period_id)
         OR (OLD.status = 'closed' AND NEW.status = 'approved' AND NEW.payroll_period_id IS NULL)) THEN
      RAISE EXCEPTION 'payroll-locked tasks are immutable';
    END IF;
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION public.reject_payslip_mutation()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
        BEGIN RAISE EXCEPTION 'approved payslips are immutable'; END;
        $function$;

-- Triggers

CREATE TRIGGER inventory_stock_movement_append_only BEFORE DELETE OR UPDATE ON public.inventory_stock_movement FOR EACH ROW EXECUTE FUNCTION reject_immutable_record_mutation();

CREATE TRIGGER ledger_append_only BEFORE DELETE OR UPDATE ON public.ledger FOR EACH ROW EXECUTE FUNCTION reject_immutable_record_mutation();

CREATE TRIGGER oc_audit_log_append_only BEFORE DELETE OR UPDATE ON public.oc_audit_log FOR EACH ROW EXECUTE FUNCTION reject_immutable_record_mutation();

CREATE TRIGGER payroll_period_state_transition BEFORE UPDATE OF status ON public.payroll_period FOR EACH ROW EXECUTE FUNCTION enforce_payroll_period_transition();

CREATE TRIGGER payslip_lines_immutable BEFORE DELETE OR UPDATE ON public.payslip_lines FOR EACH ROW EXECUTE FUNCTION reject_payslip_mutation();

CREATE TRIGGER payslips_immutable BEFORE DELETE OR UPDATE ON public.payslips FOR EACH ROW EXECUTE FUNCTION reject_payslip_mutation();

CREATE TRIGGER task_payroll_locked BEFORE UPDATE ON public.task FOR EACH ROW EXECUTE FUNCTION reject_locked_task_update();

CREATE TRIGGER task_assignment_payroll_locked BEFORE INSERT OR DELETE OR UPDATE ON public.task_assignment FOR EACH ROW EXECUTE FUNCTION reject_locked_assignment_update();

CREATE TRIGGER time_punch_locked BEFORE DELETE OR UPDATE ON public.time_punches FOR EACH ROW EXECUTE FUNCTION reject_locked_punch_update();

-- Partial unique indexes







"""


def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table('assistant_daily_usage',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=50), nullable=False),
    sa.Column('usage_date', sa.Date(), nullable=False),
    sa.Column('message_count', sa.Integer(), nullable=False),
    sa.Column('provider_calls', sa.Integer(), nullable=False),
    sa.Column('input_tokens', sa.Integer(), nullable=False),
    sa.Column('output_tokens', sa.Integer(), nullable=False),
    sa.Column('cached_input_tokens', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'usage_date', name='uq_assistant_daily_usage_user_date')
    )
    op.create_index(op.f('ix_assistant_daily_usage_usage_date'), 'assistant_daily_usage', ['usage_date'], unique=False)
    op.create_index(op.f('ix_assistant_daily_usage_user_id'), 'assistant_daily_usage', ['user_id'], unique=False)
    op.create_table('assistant_pending_actions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=50), nullable=False),
    sa.Column('conversation_id', sa.String(length=128), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('tool_name', sa.String(length=80), nullable=False),
    sa.Column('arguments', sa.JSON(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('token_hash')
    )
    op.create_index(op.f('ix_assistant_pending_actions_expires_at'), 'assistant_pending_actions', ['expires_at'], unique=False)
    op.create_index(op.f('ix_assistant_pending_actions_user_id'), 'assistant_pending_actions', ['user_id'], unique=False)
    op.create_index('ix_assistant_pending_owner_conversation', 'assistant_pending_actions', ['user_id', 'conversation_id'], unique=False)
    op.create_table('bahandi_feed_credential',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('artist_id', sa.Integer(), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('artist_id'),
    sa.UniqueConstraint('token_hash')
    )
    op.create_table('bahandi_press_outbox',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('source_task_id', sa.String(length=50), nullable=False),
    sa.Column('source_submission_id', sa.String(length=50), nullable=False),
    sa.Column('payload', sa.JSON(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('run_at', sa.DateTime(), nullable=False),
    sa.Column('locked_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("status IN ('queued', 'processing', 'retrying', 'completed', 'failed')", name='ck_bahandi_press_outbox_status'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source_task_id', name='uq_bahandi_press_outbox_task')
    )
    op.create_index(op.f('ix_bahandi_press_outbox_status'), 'bahandi_press_outbox', ['status'], unique=False)
    op.create_table('core_attachment',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=100), nullable=False),
    sa.Column('file_name', sa.String(length=255), nullable=False),
    sa.Column('original_name', sa.String(length=255), nullable=False),
    sa.Column('file_path', sa.String(length=500), nullable=False),
    sa.Column('file_size', sa.Integer(), nullable=False),
    sa.Column('mime_type', sa.String(length=100), nullable=True),
    sa.Column('uploaded_by', sa.String(length=100), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_attachment_entity_name'), 'core_attachment', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_attachment_record_id'), 'core_attachment', ['record_id'], unique=False)
    op.create_table('core_audit_log',
    sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=50), nullable=False),
    sa.Column('action', sa.String(length=20), nullable=False),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('username', sa.String(length=100), nullable=True),
    sa.Column('before_snapshot', sa.Text(), nullable=True),
    sa.Column('after_snapshot', sa.Text(), nullable=True),
    sa.Column('changed_fields', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_audit_log_entity_name'), 'core_audit_log', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_audit_log_record_id'), 'core_audit_log', ['record_id'], unique=False)
    op.create_table('core_comment',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=100), nullable=False),
    sa.Column('parent_id', sa.String(length=36), nullable=True),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('author_id', sa.String(length=36), nullable=False),
    sa.Column('author_username', sa.String(length=100), nullable=False),
    sa.Column('is_edited', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['parent_id'], ['core_comment.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_comment_author_id'), 'core_comment', ['author_id'], unique=False)
    op.create_index(op.f('ix_core_comment_entity_name'), 'core_comment', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_comment_parent_id'), 'core_comment', ['parent_id'], unique=False)
    op.create_index(op.f('ix_core_comment_record_id'), 'core_comment', ['record_id'], unique=False)
    op.create_table('core_diagram_layout',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('filters', sa.Text(), nullable=True),
    sa.Column('created_by', sa.String(length=100), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_diagram_layout_created_by'), 'core_diagram_layout', ['created_by'], unique=False)
    op.create_table('core_email_log',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('subject', sa.String(length=255), nullable=True),
    sa.Column('recipients', sa.Text(), nullable=True),
    sa.Column('cc', sa.Text(), nullable=True),
    sa.Column('bcc', sa.Text(), nullable=True),
    sa.Column('from_address', sa.String(length=255), nullable=True),
    sa.Column('entity_name', sa.String(length=255), nullable=True),
    sa.Column('record_id', sa.String(length=255), nullable=True),
    sa.Column('event_type', sa.String(length=255), nullable=True),
    sa.Column('status', sa.String(length=255), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('error_traceback', sa.Text(), nullable=True),
    sa.Column('html_body', sa.Text(), nullable=True),
    sa.Column('recipient_count', sa.Integer(), nullable=True),
    sa.Column('sent_at', sa.DateTime(), nullable=True),
    sa.Column('sent_by', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('core_entity_orders',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('module_name', sa.String(length=100), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('entity_name', name='uq_core_entity_name')
    )
    op.create_table('core_error_log',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('status', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=True),
    sa.Column('message', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('core_module_orders',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('module_name', sa.String(length=100), nullable=False),
    sa.Column('sort_order', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('module_name', name='uq_core_module_name')
    )
    op.create_table('core_roles',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=True),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name')
    )
    op.create_table('core_scheduled_job_log',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('job_id', sa.String(length=255), nullable=True),
    sa.Column('job_name', sa.String(length=255), nullable=True),
    sa.Column('status', sa.String(length=255), nullable=True),
    sa.Column('started_at', sa.DateTime(), nullable=True),
    sa.Column('completed_at', sa.DateTime(), nullable=True),
    sa.Column('duration_seconds', sa.Float(), nullable=True),
    sa.Column('records_created', sa.Integer(), nullable=True),
    sa.Column('records_updated', sa.Integer(), nullable=True),
    sa.Column('error_message', sa.Text(), nullable=True),
    sa.Column('error_traceback', sa.Text(), nullable=True),
    sa.Column('details', sa.Text(), nullable=True),
    sa.Column('trigger_type', sa.String(length=255), nullable=True),
    sa.Column('cron_expression', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('core_tag',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('color', sa.String(length=20), nullable=True),
    sa.Column('created_by', sa.String(length=100), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name', 'created_by', name='uq_core_tag_name_user')
    )
    op.create_index(op.f('ix_core_tag_created_by'), 'core_tag', ['created_by'], unique=False)
    op.create_index(op.f('ix_core_tag_name'), 'core_tag', ['name'], unique=False)
    op.create_table('core_users',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('username', sa.String(length=100), nullable=False),
    sa.Column('email', sa.String(length=255), nullable=False),
    sa.Column('full_name', sa.String(length=255), nullable=False),
    sa.Column('hashed_password', sa.String(length=255), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('is_superuser', sa.Boolean(), nullable=False),
    sa.Column('first_name', sa.String(length=100), nullable=True),
    sa.Column('last_name', sa.String(length=100), nullable=True),
    sa.Column('contact_number', sa.String(length=50), nullable=True),
    sa.Column('department', sa.String(length=100), nullable=True),
    sa.Column('site', sa.String(length=100), nullable=True),
    sa.Column('employee_id', sa.String(length=36), nullable=True),
    sa.Column('is_monthly', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('is_task_based', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('base_rate', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('rate_divisor', sa.Integer(), server_default='313', nullable=False),
    sa.Column('hours_per_day', sa.Numeric(precision=4, scale=2), server_default='8', nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('email'),
    sa.UniqueConstraint('username')
    )
    op.create_table('core_workflow_actions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('label', sa.String(length=255), nullable=True),
    sa.Column('slug', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('core_workflow_ledger',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('entity_type', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=50), nullable=False),
    sa.Column('previous_state', sa.String(length=255), nullable=True),
    sa.Column('next_state', sa.String(length=255), nullable=False),
    sa.Column('action', sa.String(length=255), nullable=True),
    sa.Column('changed_by', sa.String(length=36), nullable=True),
    sa.Column('changed_at', sa.DateTime(), nullable=False),
    sa.Column('triggered_by_entity_type', sa.String(length=100), nullable=True),
    sa.Column('triggered_by_record_id', sa.String(length=50), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_workflow_ledger_changed_by'), 'core_workflow_ledger', ['changed_by'], unique=False)
    op.create_index(op.f('ix_core_workflow_ledger_entity_type'), 'core_workflow_ledger', ['entity_type'], unique=False)
    op.create_index(op.f('ix_core_workflow_ledger_record_id'), 'core_workflow_ledger', ['record_id'], unique=False)
    op.create_table('core_workflow_states',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('label', sa.String(length=255), nullable=True),
    sa.Column('slug', sa.String(length=100), nullable=True),
    sa.Column('color', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('inventory_item_group',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('name', name='uq_inventory_item_group_name')
    )
    op.create_table('payroll_settings',
    sa.Column('currency', sa.String(length=100), nullable=True),
    sa.Column('cutoff_rule', sa.String(length=100), nullable=True),
    sa.Column('default_period_start_day', sa.Integer(), nullable=True),
    sa.Column('default_period_end_day', sa.Integer(), nullable=True),
    sa.Column('auto_approve_threshold', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('require_hr_approval', sa.Boolean(), nullable=True),
    sa.Column('notify_users_on_payment', sa.Boolean(), nullable=True),
    sa.Column('shift_start', sa.String(length=5), nullable=False),
    sa.Column('shift_end', sa.String(length=5), nullable=False),
    sa.Column('grace_minutes', sa.Integer(), nullable=False),
    sa.Column('overtime_multiplier', sa.Numeric(precision=4, scale=2), nullable=False),
    sa.Column('work_week', sa.String(length=20), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('series',
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.Column('current', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('name')
    )
    op.create_table('short_link',
    sa.Column('slug', sa.String(length=255), nullable=True),
    sa.Column('destination_url', sa.Text(), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('expires_at', sa.DateTime(), nullable=True),
    sa.Column('password_hash', sa.Text(), nullable=True),
    sa.Column('show_preview', sa.Boolean(), nullable=True),
    sa.Column('click_count', sa.Integer(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('task_category',
    sa.Column('name', sa.String(length=255), nullable=True),
    sa.Column('color', sa.String(length=255), nullable=True),
    sa.Column('icon', sa.String(length=255), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('task_type',
    sa.Column('name', sa.String(length=255), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('unit', sa.String(length=100), nullable=True),
    sa.Column('requires_approval', sa.Boolean(), nullable=True),
    sa.Column('submission_mode', sa.String(length=20), server_default='link', nullable=True),
    sa.Column('superseded_by', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['superseded_by'], ['task_type.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('user_settings',
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('dashboard_card_filter', sa.String(length=50), nullable=True),
    sa.Column('dashboard_card_type', sa.String(length=50), nullable=True),
    sa.Column('dashboard_field_config', sa.JSON(), nullable=True),
    sa.Column('dashboard_selections', sa.JSON(), nullable=True),
    sa.Column('theme', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_settings_user_id'), 'user_settings', ['user_id'], unique=True)
    op.create_table('workspace',
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('slug', sa.String(length=100), nullable=False),
    sa.Column('color', sa.String(length=7), nullable=False),
    sa.Column('timezone', sa.String(length=100), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('slug')
    )
    op.create_table('assistant_conversations',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=50), nullable=False),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_message_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('provider_calls', sa.Integer(), nullable=False),
    sa.Column('input_tokens', sa.Integer(), nullable=False),
    sa.Column('output_tokens', sa.Integer(), nullable=False),
    sa.Column('cached_input_tokens', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_assistant_conversations_expires_at'), 'assistant_conversations', ['expires_at'], unique=False)
    op.create_index(op.f('ix_assistant_conversations_user_id'), 'assistant_conversations', ['user_id'], unique=False)
    op.create_index('ix_assistant_conversations_user_last', 'assistant_conversations', ['user_id', 'last_message_at'], unique=False)
    op.create_index(op.f('ix_assistant_conversations_workspace_id'), 'assistant_conversations', ['workspace_id'], unique=False)
    op.create_table('attendance_record',
    sa.Column('user_id', sa.String(length=50), nullable=False),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('work_date', sa.Date(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('started_at', sa.DateTime(), nullable=False),
    sa.Column('ended_at', sa.DateTime(), nullable=True),
    sa.Column('credited_hours', sa.Numeric(precision=10, scale=6), nullable=True),
    sa.Column('reviewed_by', sa.String(length=50), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('review_note', sa.String(length=1000), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['reviewed_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'workspace_id', 'work_date', 'kind', name='uq_attendance_user_workspace_date_kind')
    )
    op.create_index(op.f('ix_attendance_record_user_id'), 'attendance_record', ['user_id'], unique=False)
    op.create_index(op.f('ix_attendance_record_work_date'), 'attendance_record', ['work_date'], unique=False)
    op.create_index(op.f('ix_attendance_record_workspace_id'), 'attendance_record', ['workspace_id'], unique=False)
    op.create_index('uq_attendance_company_user_date_kind', 'attendance_record', ['user_id', 'work_date', 'kind'], unique=True, postgresql_where=sa.text('workspace_id IS NULL'), sqlite_where=sa.text('workspace_id IS NULL'))
    op.create_index('uq_attendance_one_open_session_per_user', 'attendance_record', ['user_id'], unique=True, postgresql_where=sa.text("status = 'open'"), sqlite_where=sa.text("status = 'open'"))
    op.create_table('core_api_keys',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('key_hash', sa.String(length=128), nullable=False),
    sa.Column('key_prefix', sa.String(length=12), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('created_by', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=True),
    sa.Column('last_used_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('key_hash')
    )
    op.create_index(op.f('ix_core_api_keys_user_id'), 'core_api_keys', ['user_id'], unique=False)
    op.create_table('core_entity_permissions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('role_id', sa.String(length=36), nullable=True),
    sa.Column('entity_name', sa.String(length=100), nullable=True),
    sa.Column('can_read', sa.Boolean(), nullable=False),
    sa.Column('can_create', sa.Boolean(), nullable=False),
    sa.Column('can_update', sa.Boolean(), nullable=False),
    sa.Column('can_delete', sa.Boolean(), nullable=False),
    sa.Column('can_select', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('can_export', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('can_import', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('in_sidebar', sa.Boolean(), nullable=False),
    sa.Column('row_scope', sa.String(length=20), server_default='all', nullable=False),
    sa.ForeignKeyConstraint(['role_id'], ['core_roles.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('core_favorite',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=100), nullable=False),
    sa.Column('label', sa.String(length=200), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'entity_name', 'record_id', name='uq_core_favorite_user_entity_record')
    )
    op.create_index(op.f('ix_core_favorite_entity_name'), 'core_favorite', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_favorite_record_id'), 'core_favorite', ['record_id'], unique=False)
    op.create_index(op.f('ix_core_favorite_user_id'), 'core_favorite', ['user_id'], unique=False)
    op.create_table('core_notification_subscription',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('entity_type', sa.String(length=100), nullable=False),
    sa.Column('entity_id', sa.String(length=100), nullable=True),
    sa.Column('event', sa.String(length=100), nullable=False),
    sa.Column('recipient_email', sa.String(length=255), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'entity_type', 'event', name='uq_core_notification_subscription_user_entity_event')
    )
    op.create_index(op.f('ix_core_notification_subscription_entity_id'), 'core_notification_subscription', ['entity_id'], unique=False)
    op.create_index(op.f('ix_core_notification_subscription_entity_type'), 'core_notification_subscription', ['entity_type'], unique=False)
    op.create_index(op.f('ix_core_notification_subscription_event'), 'core_notification_subscription', ['event'], unique=False)
    op.create_index(op.f('ix_core_notification_subscription_recipient_email'), 'core_notification_subscription', ['recipient_email'], unique=False)
    op.create_index(op.f('ix_core_notification_subscription_user_id'), 'core_notification_subscription', ['user_id'], unique=False)
    op.create_table('core_record_tag',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('tag_id', sa.String(length=36), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=False),
    sa.Column('record_id', sa.String(length=100), nullable=False),
    sa.Column('tagged_by', sa.String(length=100), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['tag_id'], ['core_tag.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tag_id', 'entity_name', 'record_id', name='uq_core_record_tag')
    )
    op.create_index(op.f('ix_core_record_tag_entity_name'), 'core_record_tag', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_record_tag_record_id'), 'core_record_tag', ['record_id'], unique=False)
    op.create_index(op.f('ix_core_record_tag_tag_id'), 'core_record_tag', ['tag_id'], unique=False)
    op.create_table('core_user_activity',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('username', sa.String(length=100), nullable=False),
    sa.Column('activity_type', sa.String(length=50), nullable=False),
    sa.Column('entity_name', sa.String(length=100), nullable=True),
    sa.Column('page_path', sa.String(length=500), nullable=True),
    sa.Column('page_label', sa.String(length=255), nullable=True),
    sa.Column('visit_count', sa.Integer(), nullable=False),
    sa.Column('score', sa.Float(), nullable=False),
    sa.Column('last_visited_at', sa.DateTime(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'activity_type', 'entity_name', 'page_path', name='uq_core_user_activity_unique')
    )
    op.create_index(op.f('ix_core_user_activity_activity_type'), 'core_user_activity', ['activity_type'], unique=False)
    op.create_index(op.f('ix_core_user_activity_entity_name'), 'core_user_activity', ['entity_name'], unique=False)
    op.create_index(op.f('ix_core_user_activity_last_visited_at'), 'core_user_activity', ['last_visited_at'], unique=False)
    op.create_index(op.f('ix_core_user_activity_user_id'), 'core_user_activity', ['user_id'], unique=False)
    op.create_index(op.f('ix_core_user_activity_username'), 'core_user_activity', ['username'], unique=False)
    op.create_table('core_user_roles',
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('role_id', sa.String(length=36), nullable=False),
    sa.ForeignKeyConstraint(['role_id'], ['core_roles.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('user_id', 'role_id')
    )
    op.create_table('core_user_sessions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('jti', sa.String(length=64), nullable=False),
    sa.Column('ip_address', sa.String(length=45), nullable=True),
    sa.Column('user_agent', sa.String(length=500), nullable=True),
    sa.Column('is_revoked', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('revoked_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_user_sessions_jti'), 'core_user_sessions', ['jti'], unique=True)
    op.create_index(op.f('ix_core_user_sessions_user_id'), 'core_user_sessions', ['user_id'], unique=False)
    op.create_table('core_workflows',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('target_entity', sa.String(length=255), nullable=False),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('is_default', sa.Boolean(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_core_workflows_workspace_id'), 'core_workflows', ['workspace_id'], unique=False)
    op.create_index('uq_core_workflows_default_scope', 'core_workflows', ['workspace_id', 'target_entity'], unique=True, sqlite_where=sa.text('is_default = 1'), postgresql_where=sa.text('is_default'))
    op.create_table('department',
    sa.Column('name', sa.String(length=255), nullable=True),
    sa.Column('head_user_id', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['head_user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('inventory_item',
    sa.Column('code', sa.String(length=50), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('group_id', sa.String(length=50), nullable=False),
    sa.Column('unit', sa.String(length=40), nullable=False),
    sa.Column('reorder_level', sa.Integer(), server_default='0', nullable=False),
    sa.Column('opening_balance_recorded', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint('reorder_level >= 0', name='ck_inventory_item_reorder_level_nonnegative'),
    sa.ForeignKeyConstraint(['group_id'], ['inventory_item_group.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code'),
    sa.UniqueConstraint('name')
    )
    op.create_index(op.f('ix_inventory_item_group_id'), 'inventory_item', ['group_id'], unique=False)
    op.create_table('ledger',
    sa.Column('reference_entity', sa.String(length=255), nullable=True),
    sa.Column('reference_id', sa.String(length=255), nullable=True),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('entry_type', sa.String(length=100), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('period', sa.Date(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('notification',
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('reference_entity', sa.String(length=255), nullable=True),
    sa.Column('reference_id', sa.String(length=255), nullable=True),
    sa.Column('type', sa.String(length=100), nullable=True),
    sa.Column('message', sa.Text(), nullable=True),
    sa.Column('is_read', sa.Boolean(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('oc_audit_log',
    sa.Column('reference_entity', sa.String(length=255), nullable=True),
    sa.Column('reference_id', sa.String(length=255), nullable=True),
    sa.Column('action', sa.String(length=100), nullable=True),
    sa.Column('old_values', sa.Text(), nullable=True),
    sa.Column('new_values', sa.Text(), nullable=True),
    sa.Column('actor_id', sa.String(length=50), nullable=True),
    sa.Column('ip_address', sa.String(length=255), nullable=True),
    sa.Column('timestamp', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['actor_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('oc_comment',
    sa.Column('reference_entity', sa.String(length=255), nullable=True),
    sa.Column('reference_id', sa.String(length=255), nullable=True),
    sa.Column('comment_by', sa.String(length=50), nullable=True),
    sa.Column('comment_text', sa.Text(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['comment_by'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('payroll_period',
    sa.Column('label', sa.String(length=255), nullable=True),
    sa.Column('period_type', sa.String(length=100), nullable=True),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('cutoff', sa.Date(), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=False),
    sa.Column('is_auto_generated', sa.Boolean(), nullable=True),
    sa.Column('pay_date', sa.Date(), nullable=True),
    sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('locked_by', sa.String(length=50), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('approved_by', sa.String(length=50), nullable=True),
    sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('paid_by', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("status IN ('OPEN','LOCKED','IN_REVIEW','APPROVED','PAID')", name='ck_payroll_period_state'),
    sa.ForeignKeyConstraint(['approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['locked_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['paid_by'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('start_date', 'end_date', name='uq_payroll_period_dates')
    )
    op.create_table('purchase_request',
    sa.Column('requester_id', sa.String(length=50), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('approved_by', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'pending_approval', 'approved', 'rejected')", name='ck_purchase_request_status'),
    sa.ForeignKeyConstraint(['approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['requester_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_purchase_request_requester_id'), 'purchase_request', ['requester_id'], unique=False)
    op.create_index(op.f('ix_purchase_request_status'), 'purchase_request', ['status'], unique=False)
    op.create_table('qr_code',
    sa.Column('source_type', sa.String(length=100), nullable=True),
    sa.Column('source_value', sa.Text(), nullable=True),
    sa.Column('short_link_id', sa.String(length=50), nullable=True),
    sa.Column('error_correction_level', sa.String(length=100), nullable=True),
    sa.Column('size', sa.Integer(), nullable=True),
    sa.Column('format', sa.String(length=100), nullable=True),
    sa.Column('fg_color', sa.String(length=255), nullable=True),
    sa.Column('bg_color', sa.String(length=255), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['short_link_id'], ['short_link.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('short_link_click',
    sa.Column('short_link_id', sa.String(length=50), nullable=True),
    sa.Column('clicked_at', sa.DateTime(), nullable=True),
    sa.Column('ip_hash', sa.String(length=255), nullable=True),
    sa.Column('user_agent', sa.Text(), nullable=True),
    sa.Column('referer', sa.Text(), nullable=True),
    sa.Column('country', sa.String(length=255), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['short_link_id'], ['short_link.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('time_punches',
    sa.Column('employee_id', sa.String(length=50), nullable=False),
    sa.Column('punch_in', sa.DateTime(timezone=True), nullable=False),
    sa.Column('punch_out', sa.DateTime(timezone=True), nullable=True),
    sa.Column('work_date', sa.Date(), nullable=False),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['employee_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_time_punches_employee_work_date', 'time_punches', ['employee_id', 'work_date'], unique=False)
    op.create_index('uq_time_punches_one_open_per_employee', 'time_punches', ['employee_id'], unique=True, postgresql_where=sa.text('punch_out IS NULL'), sqlite_where=sa.text('punch_out IS NULL'))
    op.create_table('user_task_rate',
    sa.Column('task_type_id', sa.String(length=50), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('rate', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('is_assigned', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint('rate > 0', name='ck_user_task_rate_positive'),
    sa.ForeignKeyConstraint(['task_type_id'], ['task_type.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'task_type_id', name='uq_user_task_rate_user_type')
    )
    op.create_index(op.f('ix_user_task_rate_task_type_id'), 'user_task_rate', ['task_type_id'], unique=False)
    op.create_index(op.f('ix_user_task_rate_user_id'), 'user_task_rate', ['user_id'], unique=False)
    op.create_table('workspace_membership',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('membership_role', sa.String(length=30), nullable=False),
    sa.Column('is_home', sa.Boolean(), nullable=False),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('joined_at', sa.DateTime(), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('workspace_id', 'user_id', name='uq_workspace_membership_user')
    )
    op.create_index(op.f('ix_workspace_membership_user_id'), 'workspace_membership', ['user_id'], unique=False)
    op.create_index(op.f('ix_workspace_membership_workspace_id'), 'workspace_membership', ['workspace_id'], unique=False)
    op.create_index('uq_workspace_membership_home_user', 'workspace_membership', ['user_id'], unique=True, sqlite_where=sa.text('is_home = 1'), postgresql_where=sa.text('is_home'))
    op.create_table('workspace_resource',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('resource_type', sa.String(length=50), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workspace_resource_workspace_id'), 'workspace_resource', ['workspace_id'], unique=False)
    op.create_table('workspace_team',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('slug', sa.String(length=100), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('workspace_id', 'slug', name='uq_workspace_team_slug')
    )
    op.create_index(op.f('ix_workspace_team_workspace_id'), 'workspace_team', ['workspace_id'], unique=False)
    op.create_table('assistant_messages',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('conversation_id', sa.String(length=36), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['assistant_conversations.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_assistant_messages_conversation_created', 'assistant_messages', ['conversation_id', 'created_at'], unique=False)
    op.create_table('attendance_correction_request',
    sa.Column('attendance_record_id', sa.String(length=50), nullable=False),
    sa.Column('user_id', sa.String(length=50), nullable=False),
    sa.Column('proposed_started_at', sa.DateTime(), nullable=False),
    sa.Column('proposed_ended_at', sa.DateTime(), nullable=False),
    sa.Column('reason', sa.String(length=1000), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('reviewed_by', sa.String(length=50), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('review_note', sa.String(length=1000), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("status IN ('pending', 'approved', 'rejected')", name='ck_attendance_correction_status'),
    sa.ForeignKeyConstraint(['attendance_record_id'], ['attendance_record.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reviewed_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_attendance_correction_request_user_id'), 'attendance_correction_request', ['user_id'], unique=False)
    op.create_index('uq_attendance_correction_one_pending_per_record', 'attendance_correction_request', ['attendance_record_id'], unique=True, postgresql_where=sa.text("status = 'pending'"), sqlite_where=sa.text("status = 'pending'"))
    op.create_table('core_workflow_state_links',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('workflow_id', sa.String(length=36), nullable=True),
    sa.Column('state_id', sa.String(length=36), nullable=True),
    sa.Column('is_initial', sa.Boolean(), nullable=True),
    sa.Column('sort_order', sa.Integer(), nullable=True),
    sa.Column('visual_config', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['state_id'], ['core_workflow_states.id'], ),
    sa.ForeignKeyConstraint(['workflow_id'], ['core_workflows.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('dtr_adjustments',
    sa.Column('payroll_period_id', sa.String(length=50), nullable=False),
    sa.Column('employee_id', sa.String(length=50), nullable=False),
    sa.Column('work_date', sa.Date(), nullable=False),
    sa.Column('adjustment_type', sa.String(length=30), nullable=False),
    sa.Column('minutes', sa.Integer(), nullable=True),
    sa.Column('punch_in_override', sa.DateTime(timezone=True), nullable=True),
    sa.Column('punch_out_override', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reason', sa.String(length=1000), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['employee_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_dtr_adjustments_period_employee', 'dtr_adjustments', ['payroll_period_id', 'employee_id'], unique=False)
    op.create_table('inventory_stock_movement',
    sa.Column('item_id', sa.String(length=50), nullable=False),
    sa.Column('quantity_delta', sa.Integer(), nullable=False),
    sa.Column('source_type', sa.String(length=30), nullable=False),
    sa.Column('source_id', sa.String(length=50), nullable=False),
    sa.Column('reason', sa.String(length=500), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint('quantity_delta != 0', name='ck_inventory_stock_movement_nonzero'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_item.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('source_type', 'source_id', name='uq_inventory_stock_movement_source')
    )
    op.create_index(op.f('ix_inventory_stock_movement_item_id'), 'inventory_stock_movement', ['item_id'], unique=False)
    op.create_table('payroll_entry',
    sa.Column('payroll_period_id', sa.String(length=50), nullable=True),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('total_tasks', sa.Integer(), nullable=True),
    sa.Column('total_amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('generated_at', sa.DateTime(), nullable=True),
    sa.Column('approved_by', sa.String(length=50), nullable=True),
    sa.Column('approved_at', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('payroll_runs',
    sa.Column('payroll_period_id', sa.String(length=50), nullable=False),
    sa.Column('employee_id', sa.String(length=50), nullable=False),
    sa.Column('is_monthly', sa.Boolean(), nullable=False),
    sa.Column('is_task_based', sa.Boolean(), nullable=False),
    sa.Column('base_rate_snapshot', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('rate_divisor_snapshot', sa.Integer(), nullable=False),
    sa.Column('hours_per_day_snapshot', sa.Numeric(precision=4, scale=2), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('dtr_status', sa.String(length=20), nullable=False),
    sa.Column('dtr_approved_by', sa.String(length=50), nullable=True),
    sa.Column('dtr_approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('anomaly_acknowledged_by', sa.String(length=50), nullable=True),
    sa.Column('anomaly_acknowledged_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('anomaly_acknowledgement_reason', sa.String(length=1000), nullable=True),
    sa.Column('approved_by', sa.String(length=50), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("dtr_status IN ('N/A','PENDING','APPROVED')", name='ck_payroll_run_dtr_status'),
    sa.CheckConstraint("status IN ('DRAFT','APPROVED')", name='ck_payroll_run_status'),
    sa.ForeignKeyConstraint(['anomaly_acknowledged_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['dtr_approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['employee_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('payroll_period_id', 'employee_id', name='uq_payroll_run_period_employee')
    )
    op.create_index(op.f('ix_payroll_runs_employee_id'), 'payroll_runs', ['employee_id'], unique=False)
    op.create_index(op.f('ix_payroll_runs_payroll_period_id'), 'payroll_runs', ['payroll_period_id'], unique=False)
    op.create_table('project',
    sa.Column('name', sa.String(length=255), nullable=True),
    sa.Column('project_type', sa.String(length=30), server_default='general', nullable=True),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('team_id', sa.String(length=50), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('color', sa.String(length=255), nullable=True),
    sa.Column('icon', sa.String(length=255), nullable=True),
    sa.Column('manager_id', sa.String(length=50), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('start_date', sa.Date(), nullable=True),
    sa.Column('end_date', sa.Date(), nullable=True),
    sa.Column('is_continuous', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('bahandi_artist_id', sa.Integer(), nullable=True),
    sa.Column('integration_kind', sa.String(length=30), nullable=True),
    sa.Column('artist_portal_visible', sa.Boolean(), server_default=sa.text('false'), nullable=True),
    sa.Column('public_summary', sa.String(length=2000), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("integration_kind IS NULL OR integration_kind IN ('album', 'photoshoot', 'other')", name='ck_project_integration_kind'),
    sa.CheckConstraint("project_type IS NOT NULL AND project_type IN ('album_ep', 'event', 'general')", name='ck_project_project_type'),
    sa.ForeignKeyConstraint(['manager_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['workspace_team.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('id', 'workspace_id', name='uq_project_id_workspace')
    )
    op.create_index(op.f('ix_project_bahandi_artist_id'), 'project', ['bahandi_artist_id'], unique=False)
    op.create_index(op.f('ix_project_team_id'), 'project', ['team_id'], unique=False)
    op.create_index(op.f('ix_project_workspace_id'), 'project', ['workspace_id'], unique=False)
    op.create_table('purchase_receipt',
    sa.Column('request_id', sa.String(length=50), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('rejection_reason', sa.Text(), nullable=True),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('confirmed_at', sa.DateTime(), nullable=True),
    sa.Column('confirmed_by', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("status IN ('draft', 'pending_confirmation', 'confirmed', 'rejected')", name='ck_purchase_receipt_status'),
    sa.ForeignKeyConstraint(['confirmed_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['request_id'], ['purchase_request.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_purchase_receipt_request_id'), 'purchase_receipt', ['request_id'], unique=False)
    op.create_index(op.f('ix_purchase_receipt_status'), 'purchase_receipt', ['status'], unique=False)
    op.create_table('purchase_request_line',
    sa.Column('request_id', sa.String(length=50), nullable=False),
    sa.Column('item_id', sa.String(length=50), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('note', sa.String(length=500), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint('quantity > 0', name='ck_purchase_request_line_quantity'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_item.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['request_id'], ['purchase_request.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('request_id', 'item_id', name='uq_purchase_request_line_item')
    )
    op.create_index(op.f('ix_purchase_request_line_request_id'), 'purchase_request_line', ['request_id'], unique=False)
    op.create_table('time_punch_audit',
    sa.Column('punch_id', sa.String(length=50), nullable=False),
    sa.Column('changed_by', sa.String(length=50), nullable=False),
    sa.Column('changed_by_role', sa.String(length=20), nullable=False),
    sa.Column('old_punch_in', sa.DateTime(timezone=True), nullable=True),
    sa.Column('old_punch_out', sa.DateTime(timezone=True), nullable=True),
    sa.Column('new_punch_in', sa.DateTime(timezone=True), nullable=True),
    sa.Column('new_punch_out', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reason', sa.Text(), nullable=True),
    sa.Column('changed_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['changed_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['punch_id'], ['time_punches.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_time_punch_audit_punch_id'), 'time_punch_audit', ['punch_id'], unique=False)
    op.create_table('core_workflow_transitions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('from_state_link_id', sa.String(length=36), nullable=False),
    sa.Column('action_id', sa.String(length=36), nullable=True),
    sa.Column('to_state_link_id', sa.String(length=36), nullable=False),
    sa.Column('allowed_roles', sa.Text(), nullable=True),
    sa.Column('sort_order', sa.Integer(), nullable=True),
    sa.Column('visual_config', sa.Text(), nullable=True),
    sa.ForeignKeyConstraint(['action_id'], ['core_workflow_actions.id'], ),
    sa.ForeignKeyConstraint(['from_state_link_id'], ['core_workflow_state_links.id'], ),
    sa.ForeignKeyConstraint(['to_state_link_id'], ['core_workflow_state_links.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('invoice',
    sa.Column('invoice_number', sa.String(length=255), nullable=True),
    sa.Column('payroll_entry_id', sa.String(length=50), nullable=True),
    sa.Column('payroll_period_id', sa.String(length=50), nullable=True),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('total_tasks', sa.Integer(), nullable=True),
    sa.Column('total_amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('currency', sa.String(length=100), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('issued_at', sa.DateTime(), nullable=True),
    sa.Column('paid_at', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['payroll_entry_id'], ['payroll_entry.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('payroll_entry_id', name='uq_invoice_payroll_entry_id')
    )
    op.create_table('payroll_run_lines',
    sa.Column('payroll_run_id', sa.String(length=50), nullable=False),
    sa.Column('line_type', sa.String(length=20), nullable=False),
    sa.Column('source', sa.String(length=30), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=False),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('reference_type', sa.String(length=50), nullable=True),
    sa.Column('reference_id', sa.String(length=50), nullable=True),
    sa.Column('override_reason', sa.String(length=1000), nullable=True),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_run_id'], ['payroll_runs.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payroll_run_lines_payroll_run_id'), 'payroll_run_lines', ['payroll_run_id'], unique=False)
    op.create_table('payslips',
    sa.Column('payroll_run_id', sa.String(length=50), nullable=False),
    sa.Column('employee_id', sa.String(length=50), nullable=False),
    sa.Column('payroll_period_id', sa.String(length=50), nullable=False),
    sa.Column('snapshot', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('gross_pay', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('total_deductions', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('net_pay', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['employee_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.ForeignKeyConstraint(['payroll_run_id'], ['payroll_runs.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('payroll_run_id')
    )
    op.create_table('planner_event',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('team_id', sa.String(length=50), nullable=True),
    sa.Column('project_id', sa.String(length=50), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('event_type', sa.String(length=50), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('starts_at', sa.DateTime(), nullable=False),
    sa.Column('ends_at', sa.DateTime(), nullable=False),
    sa.Column('timezone', sa.String(length=100), nullable=False),
    sa.Column('all_day', sa.Boolean(), nullable=False),
    sa.Column('artist_portal_visible', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['project.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['workspace_team.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_planner_event_ends_at'), 'planner_event', ['ends_at'], unique=False)
    op.create_index(op.f('ix_planner_event_project_id'), 'planner_event', ['project_id'], unique=False)
    op.create_index(op.f('ix_planner_event_starts_at'), 'planner_event', ['starts_at'], unique=False)
    op.create_index(op.f('ix_planner_event_team_id'), 'planner_event', ['team_id'], unique=False)
    op.create_index(op.f('ix_planner_event_workspace_id'), 'planner_event', ['workspace_id'], unique=False)
    op.create_table('project_member',
    sa.Column('project_id', sa.String(length=50), nullable=True),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('role', sa.String(length=100), nullable=True),
    sa.Column('joined_at', sa.DateTime(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['project.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('purchase_receipt_line',
    sa.Column('receipt_id', sa.String(length=50), nullable=False),
    sa.Column('request_line_id', sa.String(length=50), nullable=False),
    sa.Column('item_id', sa.String(length=50), nullable=False),
    sa.Column('quantity', sa.Integer(), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint('quantity > 0', name='ck_purchase_receipt_line_quantity'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_item.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['receipt_id'], ['purchase_receipt.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['request_line_id'], ['purchase_request_line.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_purchase_receipt_line_receipt_id'), 'purchase_receipt_line', ['receipt_id'], unique=False)
    op.create_table('schedule_series',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('team_id', sa.String(length=50), nullable=True),
    sa.Column('project_id', sa.String(length=50), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('event_type', sa.String(length=50), nullable=False),
    sa.Column('frequency', sa.String(length=20), nullable=False),
    sa.Column('interval', sa.Integer(), nullable=False),
    sa.Column('weekdays', sa.String(length=20), nullable=True),
    sa.Column('starts_at', sa.DateTime(), nullable=False),
    sa.Column('ends_at', sa.DateTime(), nullable=False),
    sa.Column('until_date', sa.Date(), nullable=False),
    sa.Column('timezone', sa.String(length=100), nullable=False),
    sa.Column('artist_portal_visible', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['project.id'], ),
    sa.ForeignKeyConstraint(['team_id'], ['workspace_team.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_schedule_series_project_id'), 'schedule_series', ['project_id'], unique=False)
    op.create_index(op.f('ix_schedule_series_team_id'), 'schedule_series', ['team_id'], unique=False)
    op.create_index(op.f('ix_schedule_series_workspace_id'), 'schedule_series', ['workspace_id'], unique=False)
    op.create_table('payslip_lines',
    sa.Column('payslip_id', sa.String(length=50), nullable=False),
    sa.Column('line_type', sa.String(length=20), nullable=False),
    sa.Column('source', sa.String(length=30), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=False),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=False),
    sa.Column('reference_type', sa.String(length=50), nullable=True),
    sa.Column('reference_id', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("line_type IN ('earning','deduction')", name='ck_payslip_line_type'),
    sa.CheckConstraint("source IN ('base','absence','late','undertime','overtime','task','override')", name='ck_payslip_line_source'),
    sa.ForeignKeyConstraint(['payslip_id'], ['payslips.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payslip_lines_payslip_id'), 'payslip_lines', ['payslip_id'], unique=False)
    op.create_index('uq_payslip_line_task_reference', 'payslip_lines', ['reference_id'], unique=True, postgresql_where=sa.text("source = 'task'"), sqlite_where=sa.text("source = 'task'"))
    op.create_table('schedule_occurrence',
    sa.Column('series_id', sa.String(length=50), nullable=False),
    sa.Column('starts_at', sa.DateTime(), nullable=False),
    sa.Column('ends_at', sa.DateTime(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('title_override', sa.String(length=255), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['series_id'], ['schedule_series.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('series_id', 'starts_at', name='uq_schedule_occurrence_start')
    )
    op.create_index(op.f('ix_schedule_occurrence_series_id'), 'schedule_occurrence', ['series_id'], unique=False)
    op.create_table('task',
    sa.Column('project_id', sa.String(length=50), nullable=True),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('task_type_id', sa.String(length=50), nullable=True),
    sa.Column('category_id', sa.String(length=50), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('priority', sa.String(length=100), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('due_date', sa.DateTime(), nullable=True),
    sa.Column('artist_portal_kind', sa.String(length=30), nullable=True),
    sa.Column('public_summary', sa.String(length=2000), nullable=True),
    sa.Column('integration_kind', sa.String(length=30), nullable=True),
    sa.Column('pay_amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('approved_by', sa.String(length=50), nullable=True),
    sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('payroll_period_id', sa.String(length=50), nullable=True),
    sa.Column('payslip_id', sa.String(length=50), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.CheckConstraint("artist_portal_kind IS NULL OR artist_portal_kind IN ('song', 'milestone')", name='ck_task_artist_portal_kind'),
    sa.CheckConstraint("integration_kind IS NULL OR integration_kind = 'press_release'", name='ck_task_integration_kind'),
    sa.CheckConstraint('workspace_id IS NULL OR project_id IS NOT NULL', name='ck_task_workspace_requires_project'),
    sa.ForeignKeyConstraint(['approved_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['category_id'], ['task_category.id'], ),
    sa.ForeignKeyConstraint(['payroll_period_id'], ['payroll_period.id'], ),
    sa.ForeignKeyConstraint(['payslip_id'], ['payslips.id'], ),
    sa.ForeignKeyConstraint(['project_id', 'workspace_id'], ['project.id', 'project.workspace_id'], name='fk_task_project_workspace'),
    sa.ForeignKeyConstraint(['project_id'], ['project.id'], ),
    sa.ForeignKeyConstraint(['task_type_id'], ['task_type.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], name='fk_task_workspace'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_task_payroll_period_id'), 'task', ['payroll_period_id'], unique=False)
    op.create_index(op.f('ix_task_payslip_id'), 'task', ['payslip_id'], unique=False)
    op.create_index('ix_task_workspace_id', 'task', ['workspace_id'], unique=False)
    op.create_table('payroll_run_tasks',
    sa.Column('payroll_run_id', sa.String(length=50), nullable=False),
    sa.Column('task_id', sa.String(length=50), nullable=False),
    sa.Column('included', sa.Boolean(), nullable=False),
    sa.Column('included_by', sa.String(length=50), nullable=True),
    sa.Column('included_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('inclusion_reason', sa.String(length=1000), nullable=True),
    sa.Column('carried_over_by', sa.String(length=50), nullable=True),
    sa.Column('carried_over_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('carry_over_reason', sa.String(length=1000), nullable=True),
    sa.ForeignKeyConstraint(['carried_over_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['included_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['payroll_run_id'], ['payroll_runs.id'], ),
    sa.ForeignKeyConstraint(['task_id'], ['task.id'], ),
    sa.PrimaryKeyConstraint('payroll_run_id', 'task_id')
    )
    op.create_table('resource_booking',
    sa.Column('workspace_id', sa.String(length=50), nullable=False),
    sa.Column('resource_id', sa.String(length=50), nullable=False),
    sa.Column('event_id', sa.String(length=50), nullable=True),
    sa.Column('occurrence_id', sa.String(length=50), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('starts_at', sa.DateTime(), nullable=False),
    sa.Column('ends_at', sa.DateTime(), nullable=False),
    sa.Column('status', sa.String(length=30), nullable=False),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['event_id'], ['planner_event.id'], ),
    sa.ForeignKeyConstraint(['occurrence_id'], ['schedule_occurrence.id'], ),
    sa.ForeignKeyConstraint(['resource_id'], ['workspace_resource.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('resource_id', 'starts_at', 'ends_at', name='uq_resource_booking_interval')
    )
    op.create_index(op.f('ix_resource_booking_ends_at'), 'resource_booking', ['ends_at'], unique=False)
    op.create_index(op.f('ix_resource_booking_resource_id'), 'resource_booking', ['resource_id'], unique=False)
    op.create_index(op.f('ix_resource_booking_starts_at'), 'resource_booking', ['starts_at'], unique=False)
    op.create_index(op.f('ix_resource_booking_workspace_id'), 'resource_booking', ['workspace_id'], unique=False)
    op.create_table('task_assignment',
    sa.Column('task_id', sa.String(length=50), nullable=True),
    sa.Column('idx', sa.Integer(), nullable=True),
    sa.Column('user_id', sa.String(length=50), nullable=True),
    sa.Column('assigned_by', sa.String(length=50), nullable=True),
    sa.Column('assigned_at', sa.DateTime(), nullable=True),
    sa.Column('unassigned_at', sa.DateTime(), nullable=True),
    sa.Column('is_active', sa.Boolean(), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['assigned_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['task_id'], ['task.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['core_users.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('task_link',
    sa.Column('task_id', sa.String(length=50), nullable=True),
    sa.Column('url', sa.String(length=255), nullable=True),
    sa.Column('label', sa.String(length=255), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['task_id'], ['task.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('task_submission',
    sa.Column('task_assignment_id', sa.String(length=50), nullable=True),
    sa.Column('version', sa.Integer(), nullable=True),
    sa.Column('previous_submission_id', sa.String(length=50), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('status', sa.String(length=100), nullable=True),
    sa.Column('submitted_by', sa.String(length=50), nullable=True),
    sa.Column('submitted_at', sa.DateTime(), nullable=True),
    sa.Column('external_link', sa.String(length=255), nullable=True),
    sa.Column('content', sa.Text(), nullable=True),
    sa.Column('approved_rate', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('approved_quantity', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('approved_amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['previous_submission_id'], ['task_submission.id'], ),
    sa.ForeignKeyConstraint(['submitted_by'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['task_assignment_id'], ['task_assignment.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('payroll_line_item',
    sa.Column('payroll_entry_id', sa.String(length=50), nullable=True),
    sa.Column('idx', sa.Integer(), nullable=True),
    sa.Column('task_submission_id', sa.String(length=50), nullable=True),
    sa.Column('workspace_id', sa.String(length=50), nullable=True),
    sa.Column('rate', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('quantity', sa.Float(), nullable=True),
    sa.Column('amount', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('adjustment_reason', sa.Text(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['payroll_entry_id'], ['payroll_entry.id'], ),
    sa.ForeignKeyConstraint(['task_submission_id'], ['task_submission.id'], ),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspace.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_payroll_line_item_workspace_id'), 'payroll_line_item', ['workspace_id'], unique=False)
    op.create_table('task_approval',
    sa.Column('task_submission_id', sa.String(length=50), nullable=True),
    sa.Column('idx', sa.Integer(), nullable=True),
    sa.Column('approver_id', sa.String(length=50), nullable=True),
    sa.Column('decision', sa.String(length=100), nullable=True),
    sa.Column('remarks', sa.Text(), nullable=True),
    sa.Column('decided_at', sa.DateTime(), nullable=True),
    sa.Column('id', sa.String(length=50), nullable=False),
    sa.Column('created_by', sa.String(length=50), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('last_modified_by', sa.String(length=50), nullable=True),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['approver_id'], ['core_users.id'], ),
    sa.ForeignKeyConstraint(['task_submission_id'], ['task_submission.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    # ### end Alembic commands ###
    op.execute(GUARDS_SQL)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS enforce_payroll_period_transition() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS reject_immutable_record_mutation() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS reject_locked_assignment_update() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS reject_locked_punch_update() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS reject_locked_task_update() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS reject_payslip_mutation() CASCADE")
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_table('task_approval')
    op.drop_index(op.f('ix_payroll_line_item_workspace_id'), table_name='payroll_line_item')
    op.drop_table('payroll_line_item')
    op.drop_table('task_submission')
    op.drop_table('task_link')
    op.drop_table('task_assignment')
    op.drop_index(op.f('ix_resource_booking_workspace_id'), table_name='resource_booking')
    op.drop_index(op.f('ix_resource_booking_starts_at'), table_name='resource_booking')
    op.drop_index(op.f('ix_resource_booking_resource_id'), table_name='resource_booking')
    op.drop_index(op.f('ix_resource_booking_ends_at'), table_name='resource_booking')
    op.drop_table('resource_booking')
    op.drop_table('payroll_run_tasks')
    op.drop_index('ix_task_workspace_id', table_name='task')
    op.drop_index(op.f('ix_task_payslip_id'), table_name='task')
    op.drop_index(op.f('ix_task_payroll_period_id'), table_name='task')
    op.drop_table('task')
    op.drop_index(op.f('ix_schedule_occurrence_series_id'), table_name='schedule_occurrence')
    op.drop_table('schedule_occurrence')
    op.drop_index('uq_payslip_line_task_reference', table_name='payslip_lines', postgresql_where=sa.text("source = 'task'"), sqlite_where=sa.text("source = 'task'"))
    op.drop_index(op.f('ix_payslip_lines_payslip_id'), table_name='payslip_lines')
    op.drop_table('payslip_lines')
    op.drop_index(op.f('ix_schedule_series_workspace_id'), table_name='schedule_series')
    op.drop_index(op.f('ix_schedule_series_team_id'), table_name='schedule_series')
    op.drop_index(op.f('ix_schedule_series_project_id'), table_name='schedule_series')
    op.drop_table('schedule_series')
    op.drop_index(op.f('ix_purchase_receipt_line_receipt_id'), table_name='purchase_receipt_line')
    op.drop_table('purchase_receipt_line')
    op.drop_table('project_member')
    op.drop_index(op.f('ix_planner_event_workspace_id'), table_name='planner_event')
    op.drop_index(op.f('ix_planner_event_team_id'), table_name='planner_event')
    op.drop_index(op.f('ix_planner_event_starts_at'), table_name='planner_event')
    op.drop_index(op.f('ix_planner_event_project_id'), table_name='planner_event')
    op.drop_index(op.f('ix_planner_event_ends_at'), table_name='planner_event')
    op.drop_table('planner_event')
    op.drop_table('payslips')
    op.drop_index(op.f('ix_payroll_run_lines_payroll_run_id'), table_name='payroll_run_lines')
    op.drop_table('payroll_run_lines')
    op.drop_table('invoice')
    op.drop_table('core_workflow_transitions')
    op.drop_index(op.f('ix_time_punch_audit_punch_id'), table_name='time_punch_audit')
    op.drop_table('time_punch_audit')
    op.drop_index(op.f('ix_purchase_request_line_request_id'), table_name='purchase_request_line')
    op.drop_table('purchase_request_line')
    op.drop_index(op.f('ix_purchase_receipt_status'), table_name='purchase_receipt')
    op.drop_index(op.f('ix_purchase_receipt_request_id'), table_name='purchase_receipt')
    op.drop_table('purchase_receipt')
    op.drop_index(op.f('ix_project_workspace_id'), table_name='project')
    op.drop_index(op.f('ix_project_team_id'), table_name='project')
    op.drop_index(op.f('ix_project_bahandi_artist_id'), table_name='project')
    op.drop_table('project')
    op.drop_index(op.f('ix_payroll_runs_payroll_period_id'), table_name='payroll_runs')
    op.drop_index(op.f('ix_payroll_runs_employee_id'), table_name='payroll_runs')
    op.drop_table('payroll_runs')
    op.drop_table('payroll_entry')
    op.drop_index(op.f('ix_inventory_stock_movement_item_id'), table_name='inventory_stock_movement')
    op.drop_table('inventory_stock_movement')
    op.drop_index('ix_dtr_adjustments_period_employee', table_name='dtr_adjustments')
    op.drop_table('dtr_adjustments')
    op.drop_table('core_workflow_state_links')
    op.drop_index('uq_attendance_correction_one_pending_per_record', table_name='attendance_correction_request', postgresql_where=sa.text("status = 'pending'"), sqlite_where=sa.text("status = 'pending'"))
    op.drop_index(op.f('ix_attendance_correction_request_user_id'), table_name='attendance_correction_request')
    op.drop_table('attendance_correction_request')
    op.drop_index('ix_assistant_messages_conversation_created', table_name='assistant_messages')
    op.drop_table('assistant_messages')
    op.drop_index(op.f('ix_workspace_team_workspace_id'), table_name='workspace_team')
    op.drop_table('workspace_team')
    op.drop_index(op.f('ix_workspace_resource_workspace_id'), table_name='workspace_resource')
    op.drop_table('workspace_resource')
    op.drop_index('uq_workspace_membership_home_user', table_name='workspace_membership', sqlite_where=sa.text('is_home = 1'), postgresql_where=sa.text('is_home'))
    op.drop_index(op.f('ix_workspace_membership_workspace_id'), table_name='workspace_membership')
    op.drop_index(op.f('ix_workspace_membership_user_id'), table_name='workspace_membership')
    op.drop_table('workspace_membership')
    op.drop_index(op.f('ix_user_task_rate_user_id'), table_name='user_task_rate')
    op.drop_index(op.f('ix_user_task_rate_task_type_id'), table_name='user_task_rate')
    op.drop_table('user_task_rate')
    op.drop_index('uq_time_punches_one_open_per_employee', table_name='time_punches', postgresql_where=sa.text('punch_out IS NULL'), sqlite_where=sa.text('punch_out IS NULL'))
    op.drop_index('ix_time_punches_employee_work_date', table_name='time_punches')
    op.drop_table('time_punches')
    op.drop_table('short_link_click')
    op.drop_table('qr_code')
    op.drop_index(op.f('ix_purchase_request_status'), table_name='purchase_request')
    op.drop_index(op.f('ix_purchase_request_requester_id'), table_name='purchase_request')
    op.drop_table('purchase_request')
    op.drop_table('payroll_period')
    op.drop_table('oc_comment')
    op.drop_table('oc_audit_log')
    op.drop_table('notification')
    op.drop_table('ledger')
    op.drop_index(op.f('ix_inventory_item_group_id'), table_name='inventory_item')
    op.drop_table('inventory_item')
    op.drop_table('department')
    op.drop_index('uq_core_workflows_default_scope', table_name='core_workflows', sqlite_where=sa.text('is_default = 1'), postgresql_where=sa.text('is_default'))
    op.drop_index(op.f('ix_core_workflows_workspace_id'), table_name='core_workflows')
    op.drop_table('core_workflows')
    op.drop_index(op.f('ix_core_user_sessions_user_id'), table_name='core_user_sessions')
    op.drop_index(op.f('ix_core_user_sessions_jti'), table_name='core_user_sessions')
    op.drop_table('core_user_sessions')
    op.drop_table('core_user_roles')
    op.drop_index(op.f('ix_core_user_activity_username'), table_name='core_user_activity')
    op.drop_index(op.f('ix_core_user_activity_user_id'), table_name='core_user_activity')
    op.drop_index(op.f('ix_core_user_activity_last_visited_at'), table_name='core_user_activity')
    op.drop_index(op.f('ix_core_user_activity_entity_name'), table_name='core_user_activity')
    op.drop_index(op.f('ix_core_user_activity_activity_type'), table_name='core_user_activity')
    op.drop_table('core_user_activity')
    op.drop_index(op.f('ix_core_record_tag_tag_id'), table_name='core_record_tag')
    op.drop_index(op.f('ix_core_record_tag_record_id'), table_name='core_record_tag')
    op.drop_index(op.f('ix_core_record_tag_entity_name'), table_name='core_record_tag')
    op.drop_table('core_record_tag')
    op.drop_index(op.f('ix_core_notification_subscription_user_id'), table_name='core_notification_subscription')
    op.drop_index(op.f('ix_core_notification_subscription_recipient_email'), table_name='core_notification_subscription')
    op.drop_index(op.f('ix_core_notification_subscription_event'), table_name='core_notification_subscription')
    op.drop_index(op.f('ix_core_notification_subscription_entity_type'), table_name='core_notification_subscription')
    op.drop_index(op.f('ix_core_notification_subscription_entity_id'), table_name='core_notification_subscription')
    op.drop_table('core_notification_subscription')
    op.drop_index(op.f('ix_core_favorite_user_id'), table_name='core_favorite')
    op.drop_index(op.f('ix_core_favorite_record_id'), table_name='core_favorite')
    op.drop_index(op.f('ix_core_favorite_entity_name'), table_name='core_favorite')
    op.drop_table('core_favorite')
    op.drop_table('core_entity_permissions')
    op.drop_index(op.f('ix_core_api_keys_user_id'), table_name='core_api_keys')
    op.drop_table('core_api_keys')
    op.drop_index('uq_attendance_one_open_session_per_user', table_name='attendance_record', postgresql_where=sa.text("status = 'open'"), sqlite_where=sa.text("status = 'open'"))
    op.drop_index('uq_attendance_company_user_date_kind', table_name='attendance_record', postgresql_where=sa.text('workspace_id IS NULL'), sqlite_where=sa.text('workspace_id IS NULL'))
    op.drop_index(op.f('ix_attendance_record_workspace_id'), table_name='attendance_record')
    op.drop_index(op.f('ix_attendance_record_work_date'), table_name='attendance_record')
    op.drop_index(op.f('ix_attendance_record_user_id'), table_name='attendance_record')
    op.drop_table('attendance_record')
    op.drop_index(op.f('ix_assistant_conversations_workspace_id'), table_name='assistant_conversations')
    op.drop_index('ix_assistant_conversations_user_last', table_name='assistant_conversations')
    op.drop_index(op.f('ix_assistant_conversations_user_id'), table_name='assistant_conversations')
    op.drop_index(op.f('ix_assistant_conversations_expires_at'), table_name='assistant_conversations')
    op.drop_table('assistant_conversations')
    op.drop_table('workspace')
    op.drop_index(op.f('ix_user_settings_user_id'), table_name='user_settings')
    op.drop_table('user_settings')
    op.drop_table('task_type')
    op.drop_table('task_category')
    op.drop_table('short_link')
    op.drop_table('series')
    op.drop_table('payroll_settings')
    op.drop_table('inventory_item_group')
    op.drop_table('core_workflow_states')
    op.drop_index(op.f('ix_core_workflow_ledger_record_id'), table_name='core_workflow_ledger')
    op.drop_index(op.f('ix_core_workflow_ledger_entity_type'), table_name='core_workflow_ledger')
    op.drop_index(op.f('ix_core_workflow_ledger_changed_by'), table_name='core_workflow_ledger')
    op.drop_table('core_workflow_ledger')
    op.drop_table('core_workflow_actions')
    op.drop_table('core_users')
    op.drop_index(op.f('ix_core_tag_name'), table_name='core_tag')
    op.drop_index(op.f('ix_core_tag_created_by'), table_name='core_tag')
    op.drop_table('core_tag')
    op.drop_table('core_scheduled_job_log')
    op.drop_table('core_roles')
    op.drop_table('core_module_orders')
    op.drop_table('core_error_log')
    op.drop_table('core_entity_orders')
    op.drop_table('core_email_log')
    op.drop_index(op.f('ix_core_diagram_layout_created_by'), table_name='core_diagram_layout')
    op.drop_table('core_diagram_layout')
    op.drop_index(op.f('ix_core_comment_record_id'), table_name='core_comment')
    op.drop_index(op.f('ix_core_comment_parent_id'), table_name='core_comment')
    op.drop_index(op.f('ix_core_comment_entity_name'), table_name='core_comment')
    op.drop_index(op.f('ix_core_comment_author_id'), table_name='core_comment')
    op.drop_table('core_comment')
    op.drop_index(op.f('ix_core_audit_log_record_id'), table_name='core_audit_log')
    op.drop_index(op.f('ix_core_audit_log_entity_name'), table_name='core_audit_log')
    op.drop_table('core_audit_log')
    op.drop_index(op.f('ix_core_attachment_record_id'), table_name='core_attachment')
    op.drop_index(op.f('ix_core_attachment_entity_name'), table_name='core_attachment')
    op.drop_table('core_attachment')
    op.drop_index(op.f('ix_bahandi_press_outbox_status'), table_name='bahandi_press_outbox')
    op.drop_table('bahandi_press_outbox')
    op.drop_table('bahandi_feed_credential')
    op.drop_index('ix_assistant_pending_owner_conversation', table_name='assistant_pending_actions')
    op.drop_index(op.f('ix_assistant_pending_actions_user_id'), table_name='assistant_pending_actions')
    op.drop_index(op.f('ix_assistant_pending_actions_expires_at'), table_name='assistant_pending_actions')
    op.drop_table('assistant_pending_actions')
    op.drop_index(op.f('ix_assistant_daily_usage_user_id'), table_name='assistant_daily_usage')
    op.drop_index(op.f('ix_assistant_daily_usage_usage_date'), table_name='assistant_daily_usage')
    op.drop_table('assistant_daily_usage')
    # ### end Alembic commands ###
