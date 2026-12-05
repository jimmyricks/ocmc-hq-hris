"""Allow payslip approval to close locked tasks and carry-over to reopen them."""

from typing import Sequence, Union

from alembic import op


revision: str = "20261206_task_closed_on_payslip"
down_revision: Union[str, None] = "20261205_dtr_punch_overrides"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


NEW_FUNCTION = """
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
"""

PREVIOUS_FUNCTION = """
CREATE OR REPLACE FUNCTION public.reject_locked_task_update()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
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
$function$;
"""


def upgrade() -> None:
    op.execute(NEW_FUNCTION)


def downgrade() -> None:
    op.execute(PREVIOUS_FUNCTION)
