from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.models import PayrollPeriod, PayrollRunTask
from app.modules.project_tasks.models import Task, TaskAssignment
from app.core.framework.models.auth import User

PAYROLL_FUNCTION = """
CREATE OR REPLACE FUNCTION public.reject_locked_task_update()
RETURNS trigger LANGUAGE plpgsql AS $function$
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
$function$
"""
PAYROLL_TRIGGER = (
    "CREATE OR REPLACE TRIGGER task_payroll_locked BEFORE UPDATE ON public.task "
    "FOR EACH ROW EXECUTE FUNCTION reject_locked_task_update()"
)


def make_period(record_id_factory):
    return PayrollPeriod(
        id=record_id_factory("period"),
        label="March 1-15",
        period_type="bi_monthly",
        start_date=date(2026, 3, 1),
        end_date=date(2026, 3, 15),
        cutoff=date(2026, 3, 15),
        status="OPEN",
    )


@pytest.mark.asyncio
async def test_payslip_approval_closes_every_run_task_and_carry_over_reopens_it(
    db_session, authenticated_user, record_id_factory
):
    await db_session.execute(text(PAYROLL_FUNCTION))
    await db_session.execute(text(PAYROLL_TRIGGER))
    actor_id = authenticated_user.id
    contractor = User(
        id=record_id_factory("user"),
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name="Part-time Contractor",
        hashed_password="unused",
        is_active=True,
        is_monthly=False, is_task_based=True,
    )
    period = make_period(record_id_factory)
    approved_at = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
    included = Task(
        id=record_id_factory("task"), title="Included deliverable", status="approved",
        pay_amount=Decimal("250.00"), approved_by=actor_id, approved_at=approved_at,
    )
    excluded = Task(
        id=record_id_factory("task"), title="Excluded deliverable", status="approved",
        pay_amount=Decimal("100.00"), approved_by=actor_id, approved_at=approved_at,
    )
    assignments = [
        TaskAssignment(
            id=record_id_factory("assignment"), task_id=task.id, user_id=contractor.id,
            assigned_by=actor_id, assigned_at=datetime(2026, 3, 1), is_active=True, status="active",
        )
        for task in (included, excluded)
    ]
    db_session.add_all([contractor, period, included, excluded, *assignments])
    await db_session.flush()

    runs = await PayrollCoreService.lock_period(db_session, period.id, actor_id)
    assert len(runs) == 1
    run_id, period_id = runs[0].id, period.id
    included_id, excluded_id = included.id, excluded.id
    await db_session.refresh(included)
    await db_session.refresh(excluded)
    assert included.status == "approved" and included.payroll_period_id is None

    await PayrollCoreService.set_tasks(
        db_session, run_id, actor_id,
        [
            {"task_id": included_id, "included": True},
            {"task_id": excluded_id, "included": False},
        ],
    )
    payslip_id = (await PayrollCoreService.approve_run(db_session, run_id, actor_id)).id

    await db_session.refresh(included)
    await db_session.refresh(excluded)
    assert included.status == "closed"
    assert excluded.status == "closed"

    ledger_rows = (
        await db_session.execute(
            text(
                "SELECT record_id, previous_state, next_state, action"
                " FROM core_workflow_ledger"
                " WHERE entity_type = 'task' AND record_id IN (:a, :b)"
            ).bindparams(a=included_id, b=excluded_id)
        )
    ).all()
    closed_entries = [row for row in ledger_rows if row.next_state == "closed"]
    assert {row.record_id for row in closed_entries} == {included_id, excluded_id}
    assert all(row.action == "close" for row in closed_entries)
    assert included.payroll_period_id == period_id
    assert excluded.payroll_period_id == period_id
    assert included.payslip_id == payslip_id
    assert excluded.payslip_id is None

    with pytest.raises(Exception):
        excluded.pay_amount = Decimal("999.00")
        await db_session.flush()
    await db_session.rollback()

    await PayrollCoreService.carry_over(
        db_session, run_id, excluded_id, actor_id, "Client asked for revisions"
    )
    await db_session.refresh(excluded)
    link = await db_session.get(PayrollRunTask, (run_id, excluded_id))
    assert excluded.status == "approved"
    assert excluded.payroll_period_id is None
    assert link.carried_over_at is not None
