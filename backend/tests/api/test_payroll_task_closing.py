import json
from copy import deepcopy
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text

from app.core.exceptions import ConflictError
from app.modules.payroll.core_service import PayrollCoreService
from app.modules.payroll.models import (
    PayrollPeriod,
    PayrollRun,
    PayrollRunLine,
    PayrollRunTask,
    PayslipLine,
)
from app.modules.project_tasks.models import (
    Project,
    Task,
    TaskAssignment,
    TaskSubmission,
)
from app.modules.project_tasks.services import SubtaskService, TaskApprovalService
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


def make_task_worker(record_id_factory, name: str):
    return User(
        id=record_id_factory("user"),
        username=record_id_factory("login"),
        email=f"{record_id_factory('mail')}@example.test",
        full_name=name,
        hashed_password="unused",
        is_active=True,
        is_monthly=False,
        is_task_based=True,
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

    workflow_rows = (
        await db_session.execute(
            text(
                "SELECT entity_type, record_id, previous_state, next_state, action, notes"
                " FROM core_workflow_ledger"
            )
        )
    ).all()
    assert any(
        row.entity_type == "task"
        and row.record_id == excluded_id
        and row.previous_state == "closed"
        and row.next_state == "approved"
        and row.action == "carry_over"
        and row.notes == "Client asked for revisions"
        for row in workflow_rows
    )

    audit_rows = (
        await db_session.execute(
            text(
                "SELECT reference_entity, reference_id, action, old_values, new_values"
                " FROM oc_audit_log"
            )
        )
    ).all()
    assert any(
        row.reference_entity == "payroll_run"
        and row.reference_id == run_id
        and row.action == "update"
        and json.loads(row.new_values)["status"] == "APPROVED"
        for row in audit_rows
    )
    assert any(
        row.reference_entity == "payslip"
        and row.reference_id == payslip_id
        and row.action == "create"
        for row in audit_rows
    )
    assert any(
        row.reference_entity == "task"
        and row.reference_id == excluded_id
        and row.action == "update"
        and json.loads(row.new_values)["status"] == "approved"
        and json.loads(row.new_values)["carry_over_reason"] == "Client asked for revisions"
        for row in audit_rows
    )
    assert any(
        row.reference_entity == "payroll_run_task"
        and row.reference_id == excluded_id
        and row.action == "update"
        and json.loads(row.new_values)["carry_over_reason"] == "Client asked for revisions"
        for row in audit_rows
    )


@pytest.mark.asyncio
async def test_payroll_period_approval_writes_audit_and_workflow_ledger(
    db_session, authenticated_user, record_id_factory
):
    worker = make_task_worker(record_id_factory, "Period Worker")
    period = make_period(record_id_factory)
    period.status = "IN_REVIEW"
    run = PayrollRun(
        id=record_id_factory("run"),
        payroll_period_id=period.id,
        employee_id=worker.id,
        is_monthly=False,
        is_task_based=True,
        status="APPROVED",
        dtr_status="N/A",
    )
    db_session.add_all([worker, period, run])
    await db_session.flush()

    await PayrollCoreService.approve_period(db_session, period.id, authenticated_user.id)

    assert period.status == "APPROVED"
    workflow_row = (
        await db_session.execute(
            text(
                "SELECT previous_state, next_state, action FROM core_workflow_ledger"
                " WHERE entity_type = 'payroll_period' AND record_id = :record_id"
            ).bindparams(record_id=period.id)
        )
    ).one()
    assert workflow_row.previous_state == "IN_REVIEW"
    assert workflow_row.next_state == "APPROVED"
    assert workflow_row.action == "approved"
    audit_row = (
        await db_session.execute(
            text(
                "SELECT old_values, new_values FROM oc_audit_log"
                " WHERE reference_entity = 'payroll_period' AND reference_id = :record_id"
            ).bindparams(record_id=period.id)
        )
    ).one()
    assert json.loads(audit_row.old_values)["status"] == "IN_REVIEW"
    assert json.loads(audit_row.new_values)["status"] == "APPROVED"


@pytest.mark.asyncio
async def test_subtasks_lock_individually_group_and_close_on_payslip(
    db_session, authenticated_client, authenticated_user, record_id_factory
):
    """Approved album subtasks are paid individually; their parent song is not."""
    worker = make_task_worker(record_id_factory, "Subtask Worker")
    project = Project(
        id=record_id_factory("project"),
        name="Subtask Payroll Project",
        project_type="album_ep",
        manager_id=authenticated_user.id,
        status="active",
    )
    approved_at = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
    song = Task(
        id=record_id_factory("task"),
        project_id=project.id,
        title="Song Parent",
        status="approved",
        pay_amount=Decimal("999.00"),
        approved_by=authenticated_user.id,
        approved_at=approved_at,
    )
    period = make_period(record_id_factory)
    db_session.add_all([worker, project, song, period])
    await db_session.flush()

    subtask_amounts = [
        Decimal("111.00"),
        Decimal("222.00"),
        Decimal("333.00"),
        Decimal("444.00"),
    ]
    subtasks = [
        Task(
            id=record_id_factory("task"),
            project_id=project.id,
            parent_task_id=song.id,
            title=f"Subtask {index}",
            status="approved",
            pay_amount=amount,
            approved_by=authenticated_user.id,
            approved_at=approved_at,
        )
        for index, amount in enumerate(subtask_amounts, start=1)
    ]
    unapproved_subtask = Task(
        id=record_id_factory("task"),
        project_id=project.id,
        parent_task_id=song.id,
        title="Unapproved subtask",
        status="in_progress",
        pay_amount=Decimal("555.00"),
    )
    db_session.add_all([*subtasks, unapproved_subtask])
    await db_session.flush()

    first_assignment = None
    approved_submissions = []
    expected_submission_snapshots = {}
    for index, (subtask, amount) in enumerate(zip(subtasks, subtask_amounts), start=1):
        assignment = TaskAssignment(
            id=record_id_factory("assignment"),
            task_id=subtask.id,
            user_id=worker.id,
            idx=1,
            assigned_by=authenticated_user.id,
            assigned_at=datetime(2026, 3, 1),
            is_active=True,
            status="active",
        )
        submission = TaskSubmission(
            id=record_id_factory("submission"),
            task_assignment_id=assignment.id,
            version=1,
            status="approved",
            submitted_by=worker.id,
            submitted_at=datetime(2026, 3, 9, index),
            external_link=f"https://example.test/subtask-{index}",
            approved_rate=amount,
            approved_quantity=Decimal("1.00"),
            approved_amount=amount,
        )
        first_assignment = first_assignment or assignment
        approved_submissions.append(submission)
        expected_submission_snapshots[submission.id] = (amount, amount)
        db_session.add_all([assignment, submission])
    pending_submission = TaskSubmission(
        id=record_id_factory("submission"),
        task_assignment_id=first_assignment.id,
        version=2,
        status="submitted",
        submitted_by=worker.id,
        submitted_at=datetime(2026, 3, 10, 8),
        external_link="https://example.test/revision",
    )
    parent_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=song.id,
        user_id=worker.id,
        idx=1,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    parent_submission = TaskSubmission(
        id=record_id_factory("submission"),
        task_assignment_id=parent_assignment.id,
        version=1,
        status="approved",
        submitted_by=worker.id,
        submitted_at=datetime(2026, 3, 9, 12),
        external_link="https://example.test/song-parent",
        approved_rate=Decimal("999.00"),
        approved_quantity=Decimal("1.00"),
        approved_amount=Decimal("999.00"),
    )
    db_session.add_all([pending_submission, parent_assignment, parent_submission])
    await db_session.flush()

    summary_response = await authenticated_client.get("/api/payroll/hr/summary")
    assert summary_response.status_code == 200, summary_response.text
    assert summary_response.json()["data"]["approved_submission_count"] == 4

    runs = await PayrollCoreService.lock_period(db_session, period.id, authenticated_user.id)
    assert len(runs) == 1
    run = runs[0]
    assert run.employee_id == worker.id

    links = list(
        (
            await db_session.scalars(
                select(PayrollRunTask).where(PayrollRunTask.payroll_run_id == run.id)
            )
        ).all()
    )
    assert {link.task_id for link in links} == {subtask.id for subtask in subtasks}
    assert len(links) == 4
    assert song.id not in {link.task_id for link in links}
    assert unapproved_subtask.id not in {link.task_id for link in links}

    rows_response = await authenticated_client.get(f"/api/payroll/runs/{run.id}/tasks")
    assert rows_response.status_code == 200, rows_response.text
    rows = {row["task_id"]: row for row in rows_response.json()["data"]}
    assert set(rows) == {subtask.id for subtask in subtasks}
    assert all(row["parent_task_id"] == song.id for row in rows.values())
    assert all(row["parent_task_name"] == song.title for row in rows.values())
    assert {subtask_id: Decimal(row["amount"]) for subtask_id, row in rows.items()} == {
        subtask.id: subtask.pay_amount for subtask in subtasks
    }

    await PayrollCoreService.set_tasks(
        db_session,
        run.id,
        authenticated_user.id,
        [{"task_id": subtask.id, "included": True} for subtask in subtasks],
    )
    draft_lines = list(
        (
            await db_session.scalars(
                select(PayrollRunLine).where(
                    PayrollRunLine.payroll_run_id == run.id,
                    PayrollRunLine.source == "task",
                )
            )
        ).all()
    )
    assert {line.reference_id for line in draft_lines} == {subtask.id for subtask in subtasks}
    assert sum((line.amount for line in draft_lines), Decimal("0.00")) == sum(
        subtask_amounts, Decimal("0.00")
    )

    payslip = await PayrollCoreService.approve_run(
        db_session, run.id, authenticated_user.id
    )
    snapshot_before = deepcopy(payslip.snapshot)
    total = sum(subtask_amounts, Decimal("0.00"))
    assert payslip.gross_pay == total
    assert payslip.net_pay == total

    payslip_lines = list(
        (
            await db_session.scalars(
                select(PayslipLine).where(
                    PayslipLine.payslip_id == payslip.id,
                    PayslipLine.source == "task",
                )
            )
        ).all()
    )
    assert len(payslip_lines) == 4
    assert {line.reference_id for line in payslip_lines} == {subtask.id for subtask in subtasks}
    assert {line.reference_id: line.amount for line in payslip_lines} == {
        subtask.id: subtask.pay_amount for subtask in subtasks
    }

    for subtask in subtasks:
        await db_session.refresh(subtask)
        assert subtask.status == "closed"
        assert subtask.payroll_period_id == period.id
        assert subtask.payslip_id == payslip.id
    subtask_ledger_rows = (
        await db_session.execute(
            text(
                "SELECT record_id, next_state, action FROM core_workflow_ledger"
                " WHERE entity_type = 'task'"
            )
        )
    ).all()
    assert {
        row.record_id
        for row in subtask_ledger_rows
        if row.next_state == "closed" and row.action == "close"
    } >= {subtask.id for subtask in subtasks}
    await db_session.refresh(song)
    await db_session.refresh(unapproved_subtask)
    assert song.status == "approved"
    assert song.payroll_period_id is None
    assert unapproved_subtask.status == "in_progress"
    assert unapproved_subtask.payroll_period_id is None

    stored_submissions = list(
        (
            await db_session.scalars(
                select(TaskSubmission).where(
                    TaskSubmission.id.in_([submission.id for submission in approved_submissions])
                )
            )
        ).all()
    )
    amounts_by_submission = {
        submission.id: (submission.approved_rate, submission.approved_amount)
        for submission in stored_submissions
    }
    assert amounts_by_submission == expected_submission_snapshots

    with pytest.raises(ConflictError, match="payroll-locked"):
        await SubtaskService.update_subtask(
            db_session,
            authenticated_user,
            subtasks[0],
            {"title": "Changed after payroll"},
            None,
        )
    with pytest.raises(ConflictError, match="payroll-locked"):
        await SubtaskService.update_subtask(
            db_session,
            authenticated_user,
            subtasks[0],
            {},
            [authenticated_user.id],
        )
    with pytest.raises(ConflictError, match="payroll-locked"):
        await TaskApprovalService.create_approval(
            db_session,
            authenticated_user,
            pending_submission.id,
            "approved",
        )

    await db_session.refresh(payslip)
    assert payslip.snapshot == snapshot_before
    assert payslip.gross_pay == total
    assert payslip.net_pay == total


@pytest.mark.asyncio
async def test_deterministic_payee_uses_approved_submission_then_first_active_assignment(
    db_session, authenticated_user, record_id_factory
):
    """A subtask has one payee even with several assignees, including legacy rows."""
    submission_payee = make_task_worker(record_id_factory, "Submission Payee")
    other_assignee = make_task_worker(record_id_factory, "Other Assignee")
    legacy_payee = make_task_worker(record_id_factory, "Legacy Payee")
    legacy_second = make_task_worker(record_id_factory, "Legacy Second")
    project = Project(
        id=record_id_factory("project"),
        name="Deterministic Payee Project",
        project_type="album_ep",
        manager_id=authenticated_user.id,
        status="active",
    )
    approved_at = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)
    song = Task(
        id=record_id_factory("task"),
        project_id=project.id,
        title="Payee Song",
        status="in_progress",
    )
    subtask = Task(
        id=record_id_factory("task"),
        project_id=project.id,
        parent_task_id=song.id,
        title="Multi-assignee subtask",
        status="approved",
        pay_amount=Decimal("321.00"),
        approved_by=authenticated_user.id,
        approved_at=approved_at,
    )
    ordinary = Task(
        id=record_id_factory("task"),
        project_id=project.id,
        title="Ordinary approved task",
        status="approved",
        pay_amount=Decimal("123.00"),
        approved_by=authenticated_user.id,
        approved_at=approved_at,
    )
    period = make_period(record_id_factory)
    db_session.add_all([
        submission_payee,
        other_assignee,
        legacy_payee,
        legacy_second,
        project,
        song,
        subtask,
        ordinary,
        period,
    ])
    await db_session.flush()

    inactive_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=subtask.id,
        user_id=submission_payee.id,
        idx=1,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=False,
        status="reassigned",
    )
    active_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=subtask.id,
        user_id=other_assignee.id,
        idx=2,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 2),
        is_active=True,
        status="active",
    )
    approved_submission = TaskSubmission(
        id=record_id_factory("submission"),
        task_assignment_id=inactive_assignment.id,
        version=1,
        status="approved",
        submitted_by=submission_payee.id,
        submitted_at=datetime(2026, 3, 9, 12),
        external_link="https://example.test/approved-subtask",
        approved_rate=Decimal("321.00"),
        approved_quantity=Decimal("1.00"),
        approved_amount=Decimal("321.00"),
    )
    # Insert the higher-idx assignment first; selection must come from explicit
    # idx/id ordering rather than physical row order.
    legacy_second_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=ordinary.id,
        user_id=legacy_second.id,
        idx=2,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    legacy_first_assignment = TaskAssignment(
        id=record_id_factory("assignment"),
        task_id=ordinary.id,
        user_id=legacy_payee.id,
        idx=1,
        assigned_by=authenticated_user.id,
        assigned_at=datetime(2026, 3, 1),
        is_active=True,
        status="active",
    )
    db_session.add_all([
        inactive_assignment,
        active_assignment,
        approved_submission,
        legacy_second_assignment,
        legacy_first_assignment,
    ])
    await db_session.flush()

    runs = await PayrollCoreService.lock_period(db_session, period.id, authenticated_user.id)

    assert {run.employee_id for run in runs} == {submission_payee.id, legacy_payee.id}
    all_links = list((await db_session.scalars(select(PayrollRunTask))).all())
    assert len(all_links) == 2
    assert len({link.task_id for link in all_links}) == 2
    run_by_employee = {run.employee_id: run for run in runs}
    subtask_link = await db_session.get(
        PayrollRunTask, (run_by_employee[submission_payee.id].id, subtask.id)
    )
    ordinary_link = await db_session.get(
        PayrollRunTask, (run_by_employee[legacy_payee.id].id, ordinary.id)
    )
    assert subtask_link is not None
    assert ordinary_link is not None
    assert await db_session.scalar(
        select(func.count()).select_from(PayrollRunTask).where(
            PayrollRunTask.task_id == subtask.id
        )
    ) == 1
