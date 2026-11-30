"""
Payroll Automation domain services.

Provides application helpers for creating payroll periods, generating payroll
entries from approved task submissions, and recording disbursement.
"""
from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.services.documents.naming_service import NamingAppService
from app.application.services.entity_service import EntityService
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.constants import OFFICIAL_CURRENCY
from app.core.framework.models.auth import User
from app.core.framework.models.infrastructure import WorkflowLedger
from app.core.serialization import record_to_dict
from app.infrastructure.database.repositories.entity_repository import EntityRepository, get_entity_model
from app.infrastructure.database.repositories.naming_repository import NamingRepository
from app.meta.registry import MetaRegistry
from app.modules.collaboration_audit.services import AuditLogService, LedgerService, NotificationService
from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord
from app.modules.payroll.models import (
    Invoice,
    PayrollEntry,
    PayrollLineItem,
    PayrollPeriod,
    UserTaskRate,
)
from app.modules.project_tasks.models import (
    Project,
    Task,
    TaskAssignment,
    TaskSubmission,
    TaskType,
)


def _id_or_uuid(generated_id: str | None) -> str:
    """Return the generated naming id, or a UUID when naming is disabled."""
    return generated_id or str(uuid4())


_CENT = Decimal("0.01")


def _money(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
        if not amount.is_finite():
            raise InvalidOperation
        return amount.quantize(_CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        raise BadRequestError("Payroll rates and amounts must be valid decimals")


class PayrollService:
    """Application helpers for payroll period generation and disbursement."""

    @staticmethod
    async def create_payroll_period(
        db: AsyncSession, user: Any, data: dict[str, Any]
    ) -> PayrollPeriod:
        """Create a payroll period after validating the date range.

        Periods are the 1st–14th and 15th–month-end halves of one month.
        """
        start_date = data.get("start_date")
        end_date = data.get("end_date")
        cutoff = data.get("cutoff")
        period_type = data.get("period_type", "bi_monthly")

        if not start_date or not end_date:
            raise BadRequestError("start_date and end_date are required")
        if period_type != "bi_monthly":
            raise BadRequestError("Payroll periods must use the bi-monthly schedule")
        if cutoff and cutoff != end_date:
            raise BadRequestError("cutoff must match the payroll period end date")
        PayrollService._validate_period_range(start_date, end_date)
        overlap = await db.scalar(
            select(func.count())
            .select_from(PayrollPeriod)
            .where(
                PayrollPeriod.start_date <= end_date,
                PayrollPeriod.end_date >= start_date,
            )
        )
        if overlap:
            raise ConflictError("A payroll period already covers some or all of these dates")

        label = data.get("label")
        if not label:
            label = f"Payroll {start_date} - {end_date}"

        meta = MetaRegistry.get("payroll_period")
        naming_service = NamingAppService(NamingRepository(db))
        period_id = _id_or_uuid(
            await naming_service.generate_id(meta.naming, "payroll_period")
        )

        model = get_entity_model("payroll_period")
        payload = EntityService.coerce_incoming_types(model, data)
        payload.update(
            {
                "id": period_id,
                "label": label,
                "period_type": period_type,
                "start_date": start_date,
                "end_date": end_date,
                "cutoff": cutoff or end_date,
                "status": "open",
                "is_auto_generated": data.get("is_auto_generated", False),
                "created_by": user.id,
                "last_modified_by": user.id,
            }
        )

        record = await EntityRepository(db).create("payroll_period", payload)
        await AuditLogService.log_event(
            db,
            entity="payroll_period",
            record_id=record.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(record),
        )
        await db.commit()
        await db.refresh(record)
        return record

    @staticmethod
    async def _payroll_generation_plan(
        db: AsyncSession,
        payroll_period_id: str,
        *,
        lock_period: bool = False,
    ) -> tuple[PayrollPeriod, dict[str, list[tuple]], list[dict[str, Any]]]:
        """Validate and collect the exact snapshots used by preview and generation."""
        period_query = select(PayrollPeriod).where(
            PayrollPeriod.id == payroll_period_id
        )
        if lock_period:
            period_query = period_query.with_for_update()
        period = await db.scalar(period_query)
        if not period:
            raise NotFoundError("Payroll Period", payroll_period_id)

        blockers: list[dict[str, Any]] = []
        if period.cutoff and period.cutoff != period.end_date:
            blockers.append({
                "code": "invalid_cutoff",
                "message": "Payroll period cutoff must match its end date",
            })
        if period.status == "paid":
            blockers.append({
                "code": "period_paid",
                "message": "Cannot generate payroll for a paid period",
            })
        elif period.status != "open":
            blockers.append({
                "code": "period_closed",
                "message": "Cannot generate payroll for a closed period",
            })

        has_finalized_entries = await db.scalar(
            select(func.count())
            .select_from(PayrollEntry)
            .where(
                PayrollEntry.payroll_period_id == payroll_period_id,
                PayrollEntry.status.notin_(["draft", "under_review"]),
            )
        )
        if has_finalized_entries:
            blockers.append({
                "code": "entries_finalized",
                "message": "Cannot regenerate payroll after an entry has been approved or paid",
            })
        has_adjusted_entries = await db.scalar(
            select(func.count())
            .select_from(PayrollLineItem)
            .join(
                PayrollEntry,
                PayrollEntry.id == PayrollLineItem.payroll_entry_id,
            )
            .where(
                PayrollEntry.payroll_period_id == payroll_period_id,
                PayrollLineItem.adjustment_reason.is_not(None),
            )
        )
        if has_adjusted_entries:
            blockers.append({
                "code": "entries_adjusted",
                "message": (
                    "Cannot regenerate payroll after a rate adjustment; "
                    "the reviewed pay snapshot must be preserved."
                ),
            })
        if blockers:
            return period, {}, blockers

        start_dt = datetime.combine(period.start_date, datetime.min.time())
        end_exclusive = datetime.combine(
            date.fromordinal(period.end_date.toordinal() + 1),
            datetime.min.time(),
        )
        done_transitions = (
            select(
                WorkflowLedger.record_id.label("task_id"),
                func.max(WorkflowLedger.changed_at).label("done_at"),
            )
            .where(
                WorkflowLedger.entity_type == "task",
                WorkflowLedger.previous_state == "approved",
                WorkflowLedger.next_state == "done",
            )
            .group_by(WorkflowLedger.record_id)
            .subquery()
        )
        has_done_transition = select(WorkflowLedger.id).where(
            WorkflowLedger.entity_type == "task",
            WorkflowLedger.record_id == Task.id,
            WorkflowLedger.previous_state == "approved",
            WorkflowLedger.next_state == "done",
        ).exists()
        missing_done_tasks = (
            await db.execute(
                select(Task.id, Task.title)
                .join(TaskAssignment, TaskAssignment.task_id == Task.id)
                .join(
                    TaskSubmission,
                    TaskSubmission.task_assignment_id == TaskAssignment.id,
                )
                .where(
                    Task.status == "done",
                    TaskSubmission.status == "approved",
                    ~has_done_transition,
                )
                .group_by(Task.id, Task.title)
                .limit(20)
            )
        ).all()
        if missing_done_tasks:
            ids = [task_id for task_id, _ in missing_done_tasks]
            blockers.append({
                "code": "missing_done_date",
                "message": (
                    "Approved Done tasks without a recorded Done date need manual review: "
                    + ", ".join(ids[:5])
                ),
                "records": [
                    {"id": task_id, "task_title": title}
                    for task_id, title in missing_done_tasks
                ],
            })

        submissions_result = await db.execute(
            select(
                TaskSubmission,
                TaskAssignment,
                TaskType,
                Project.workspace_id,
                done_transitions.c.done_at,
                Task.title,
                User.full_name,
            )
            .join(
                TaskAssignment,
                TaskSubmission.task_assignment_id == TaskAssignment.id,
            )
            .join(Task, TaskAssignment.task_id == Task.id)
            .join(Project, Project.id == Task.project_id)
            .outerjoin(TaskType, Task.task_type_id == TaskType.id)
            .join(User, User.id == TaskAssignment.user_id)
            .join(done_transitions, done_transitions.c.task_id == Task.id)
            .where(
                TaskSubmission.status == "approved",
                Task.status == "done",
                done_transitions.c.done_at >= start_dt,
                done_transitions.c.done_at < end_exclusive,
            )
            .order_by(done_transitions.c.done_at, TaskSubmission.id)
        )

        # Keep the approval-time snapshot authoritative; never re-resolve today's rates.
        by_user: dict[str, list[tuple]] = {}
        for (
            submission,
            assignment,
            task_type,
            workspace_id,
            _done_at,
            task_title,
            employee_name,
        ) in submissions_result.all():
            record = {
                "submission_id": submission.id,
                "task_title": task_title or "Untitled task",
                "employee_name": employee_name or assignment.user_id,
            }
            if not workspace_id or not task_type or task_type.workspace_id != workspace_id:
                blockers.append({
                    "code": "invalid_workspace_mapping",
                    "message": "Approved work has unmapped or cross-workspace project/task-type data",
                    **record,
                })
                continue
            if (
                submission.approved_rate is None
                or submission.approved_quantity is None
                or submission.approved_amount is None
            ):
                blockers.append({
                    "code": "missing_pay_snapshot",
                    "message": (
                        f"Approved submission {submission.id} has no pay snapshot; "
                        "review its historical rate before payroll generation"
                    ),
                    **record,
                })
                continue
            try:
                rate = _money(submission.approved_rate)
                quantity = _money(submission.approved_quantity)
                amount = _money(submission.approved_amount)
                if rate <= 0 or quantity != Decimal("1.00"):
                    raise BadRequestError(
                        f"Approved submission {submission.id} has an invalid pay snapshot"
                    )
                if _money(rate * quantity) != amount:
                    raise BadRequestError(
                        f"Approved submission {submission.id} has an inconsistent pay snapshot"
                    )
            except BadRequestError as error:
                blockers.append({
                    "code": "invalid_pay_snapshot",
                    "message": str(error),
                    **record,
                })
                continue

            by_user.setdefault(assignment.user_id, []).append(
                (
                    submission,
                    workspace_id,
                    rate,
                    quantity,
                    amount,
                    task_title or "Untitled task",
                    employee_name or assignment.user_id,
                )
            )

        submission_ids = {
            item[0].id
            for user_submissions in by_user.values()
            for item in user_submissions
        }
        duplicate_ids: set[str] = set()
        if submission_ids:
            duplicate_ids = set(
                (
                    await db.scalars(
                        select(PayrollLineItem.task_submission_id)
                        .join(
                            PayrollEntry,
                            PayrollEntry.id == PayrollLineItem.payroll_entry_id,
                        )
                        .where(
                            PayrollLineItem.task_submission_id.in_(submission_ids),
                            PayrollEntry.payroll_period_id != payroll_period_id,
                        )
                    )
                ).all()
            )
        if duplicate_ids:
            for user_id, user_submissions in list(by_user.items()):
                for item in user_submissions:
                    if item[0].id in duplicate_ids:
                        blockers.append({
                            "code": "duplicate_inclusion",
                            "message": (
                                "Approved work is already included in another payroll period: "
                                + item[0].id
                            ),
                            "submission_id": item[0].id,
                            "task_title": item[5],
                            "employee_name": item[6],
                        })
                by_user[user_id] = [
                    item for item in user_submissions if item[0].id not in duplicate_ids
                ]
                if not by_user[user_id]:
                    del by_user[user_id]

        if not by_user and not blockers:
            blockers.append({
                "code": "no_eligible_work",
                "message": "No approved tasks moved to Done during this period; there is no payroll to generate.",
            })

        return period, by_user, blockers

    @staticmethod
    async def preview_payroll(
        db: AsyncSession, payroll_period_id: str
    ) -> dict[str, Any]:
        """Return a read-only run preview using the generation validation rules."""
        period, by_user, blockers = await PayrollService._payroll_generation_plan(
            db, payroll_period_id
        )
        entries = []
        for user_id, items in sorted(
            by_user.items(), key=lambda pair: (pair[1][0][6].casefold(), pair[0])
        ):
            entries.append({
                "user_id": user_id,
                "employee_name": items[0][6],
                "task_count": len(items),
                "total_amount": str(_money(sum((item[4] for item in items), Decimal("0.00")))),
                "tasks": [
                    {
                        "submission_id": item[0].id,
                        "task_title": item[5],
                        "rate": str(item[2]),
                        "quantity": str(item[3]),
                        "amount": str(item[4]),
                    }
                    for item in items
                ],
            })
        task_count = sum(entry["task_count"] for entry in entries)
        total_amount = _money(
            sum((Decimal(entry["total_amount"]) for entry in entries), Decimal("0.00"))
        )
        return {
            "period_id": period.id,
            "period_label": period.label,
            "start_date": period.start_date,
            "end_date": period.end_date,
            "employee_count": len(entries),
            "task_count": task_count,
            "total_amount": str(total_amount),
            "entries": entries,
            "blockers": blockers,
            "can_generate": not blockers,
        }

    @staticmethod
    async def generate_payroll(
        db: AsyncSession, user: Any, payroll_period_id: str
    ) -> list[PayrollEntry]:
        """Generate entries only after the shared payroll preflight passes."""
        period, by_user, blockers = await PayrollService._payroll_generation_plan(
            db, payroll_period_id, lock_period=True
        )
        if blockers:
            raise BadRequestError(blockers[0]["message"])

        # Remove existing draft/under_review entries for this period before regenerating
        old_entries_result = await db.execute(
            select(PayrollEntry).where(
                PayrollEntry.payroll_period_id == payroll_period_id,
                PayrollEntry.status.in_(["draft", "under_review"]),
            )
        )
        old_entries = old_entries_result.scalars().all()
        if old_entries:
            old_entry_ids = [entry.id for entry in old_entries]
            await db.execute(
                delete(PayrollLineItem).where(
                    PayrollLineItem.payroll_entry_id.in_(old_entry_ids)
                )
            )
            for old_entry in old_entries:
                await db.delete(old_entry)

        created_entries: list[PayrollEntry] = []
        naming_service = NamingAppService(NamingRepository(db))
        entry_meta = MetaRegistry.get("payroll_entry")
        line_meta = MetaRegistry.get("payroll_line_item")
        entry_model = get_entity_model("payroll_entry")
        now = datetime.utcnow()

        for user_id, user_submissions in by_user.items():
            entry_id = _id_or_uuid(
                await naming_service.generate_id(entry_meta.naming, "payroll_entry")
            )
            entry_data = EntityService.coerce_incoming_types(
                entry_model,
                {
                    "id": entry_id,
                    "payroll_period_id": payroll_period_id,
                    "user_id": user_id,
                    "total_tasks": len(user_submissions),
                    "total_amount": Decimal("0.00"),
                    "status": "draft",
                    "generated_at": now,
                    "created_by": user.id,
                    "last_modified_by": user.id,
                },
            )
            entry = await EntityRepository(db).create("payroll_entry", entry_data)

            total = Decimal("0.00")
            for idx, (
                submission,
                workspace_id,
                rate,
                quantity,
                amount,
                _task_title,
                _employee_name,
            ) in enumerate(
                user_submissions, start=1
            ):
                total += amount

                line_id = _id_or_uuid(
                    await naming_service.generate_id(line_meta.naming, "payroll_line_item")
                )
                db.add(
                    PayrollLineItem(
                        id=line_id,
                        payroll_entry_id=entry.id,
                        idx=idx,
                        task_submission_id=submission.id,
                        workspace_id=workspace_id,
                        rate=rate,
                        quantity=quantity,
                        amount=amount,
                        created_by=user.id,
                        last_modified_by=user.id,
                    )
                )

            entry.total_amount = _money(total)
            entry.last_modified_by = user.id
            created_entries.append(entry)

            await AuditLogService.log_event(
                db,
                entity="payroll_entry",
                record_id=entry.id,
                action="create",
                actor_id=user.id,
                old_values=None,
                new_values=record_to_dict(entry),
            )

        period.status = "open"
        period.last_modified_by = user.id

        await AuditLogService.log_event(
            db,
            entity="payroll_period",
            record_id=period.id,
            action="update",
            actor_id=user.id,
            old_values=None,
            new_values={"generated_entries": len(created_entries)},
        )
        await db.commit()
        return created_entries

    @staticmethod
    async def adjust_payroll_entry_rates(
        db: AsyncSession,
        user: Any,
        payroll_entry_id: str,
        changes: list[dict[str, Any]],
        reason: str,
    ) -> PayrollEntry:
        """Adjust draft line rates and reconcile the employee ledger delta."""
        reason = reason.strip()
        if not reason:
            raise BadRequestError("An adjustment reason is required")
        if not changes:
            raise BadRequestError("At least one line rate must be provided")

        entry = await db.scalar(
            select(PayrollEntry)
            .where(PayrollEntry.id == payroll_entry_id)
            .with_for_update()
        )
        if not entry:
            raise NotFoundError("Payroll Entry", payroll_entry_id)
        if entry.status not in {"draft", "under_review"}:
            raise BadRequestError("Only unapproved payroll entries can be adjusted")

        period = await db.scalar(
            select(PayrollPeriod)
            .where(PayrollPeriod.id == entry.payroll_period_id)
            .with_for_update()
        )
        if not period:
            raise NotFoundError("Payroll Period", entry.payroll_period_id)
        if period.status != "open":
            raise BadRequestError("Payroll rates can only be adjusted in an open period")

        requested_rates: dict[str, Decimal] = {}
        for change in changes:
            line_item_id = str(change.get("line_item_id") or "")
            if not line_item_id or line_item_id in requested_rates:
                raise BadRequestError("Line rate changes must have unique line item IDs")
            rate = _money(change.get("rate"))
            if rate <= 0:
                raise BadRequestError("Payroll rates must be greater than zero")
            requested_rates[line_item_id] = rate

        line_items = list(
            (
                await db.scalars(
                    select(PayrollLineItem)
                    .where(PayrollLineItem.payroll_entry_id == entry.id)
                    .with_for_update()
                )
            ).all()
        )
        line_items_by_id = {item.id: item for item in line_items}
        if not requested_rates.keys() <= line_items_by_id.keys():
            raise BadRequestError("A line item does not belong to this payroll entry")

        updates: list[tuple[PayrollLineItem, Decimal, Decimal, Decimal, Decimal]] = []
        for line_item_id, rate in requested_rates.items():
            item = line_items_by_id[line_item_id]
            old_rate = _money(item.rate)
            old_amount = _money(item.amount)
            amount = _money(rate * _money(item.quantity or 1))
            if rate != old_rate:
                updates.append((item, old_rate, old_amount, rate, amount))
        if not updates:
            raise BadRequestError("Enter a rate that differs from the current rate")

        old_total = _money(entry.total_amount or 0)
        for item, old_rate, old_amount, rate, amount in updates:
            delta = amount - old_amount
            item.rate = rate
            item.amount = amount
            item.adjustment_reason = reason
            item.last_modified_by = user.id

            await AuditLogService.log_event(
                db,
                entity="payroll_line_item",
                record_id=item.id,
                action="update",
                actor_id=user.id,
                old_values={"rate": old_rate, "amount": old_amount},
                new_values={
                    "rate": rate,
                    "amount": amount,
                    "adjustment_reason": reason,
                },
            )
            if delta:
                await LedgerService.create_ledger_entry(
                    db,
                    reference_entity="payroll_line_item",
                    reference_id=item.id,
                    user_id=entry.user_id,
                    amount=float(abs(delta)),
                    entry_type="credit" if delta > 0 else "debit",
                    description=f"Payroll rate adjustment for {period.label}: {reason}",
                    period=period.end_date,
                    created_by=user.id,
                )

        entry.total_amount = _money(
            sum((_money(item.amount) for item in line_items), Decimal("0.00"))
        )
        if entry.status == "draft":
            entry.status = "under_review"
        entry.last_modified_by = user.id
        await AuditLogService.log_event(
            db,
            entity="payroll_entry",
            record_id=entry.id,
            action="update",
            actor_id=user.id,
            old_values={"total_amount": old_total},
            new_values={
                "total_amount": entry.total_amount,
                "status": entry.status,
                "adjustment_reason": reason,
            },
        )
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def approve_payroll_entry(
        db: AsyncSession, user: Any, payroll_entry_id: str
    ) -> PayrollEntry:
        """Approve one employee's pay without issuing its invoice yet."""
        entry = await db.scalar(
            select(PayrollEntry)
            .where(PayrollEntry.id == payroll_entry_id)
            .with_for_update()
        )
        if not entry:
            raise NotFoundError("Payroll Entry", payroll_entry_id)
        if entry.status not in {"draft", "under_review"}:
            raise BadRequestError("Payroll entry cannot be approved from its current status")
        period = await db.get(PayrollPeriod, entry.payroll_period_id)
        if not period or period.status != "open":
            raise BadRequestError("Employee pay can only be approved in an open period")
        line_total = await db.scalar(
            select(func.coalesce(func.sum(PayrollLineItem.amount), 0)).where(
                PayrollLineItem.payroll_entry_id == entry.id
            )
        )
        total = _money(line_total)
        if total != _money(entry.total_amount or 0):
            raise BadRequestError(
                "Payroll entry total does not match its line items; reconcile before approval"
            )

        old_status = entry.status
        entry.status = "approved"
        entry.approved_by = user.id
        entry.approved_at = datetime.utcnow()
        entry.last_modified_by = user.id

        await AuditLogService.log_event(
            db,
            entity="payroll_entry",
            record_id=entry.id,
            action="update",
            actor_id=user.id,
            old_values={"status": old_status},
            new_values={
                "status": entry.status,
                "approved_by": user.id,
                "approved_amount": total,
            },
        )
        await db.commit()
        return entry

    @staticmethod
    async def approve_payroll_period(
        db: AsyncSession, user: Any, payroll_period_id: str
    ) -> PayrollPeriod:
        """Close an approved period and issue all employee invoices as one batch."""
        period = await db.scalar(
            select(PayrollPeriod)
            .where(PayrollPeriod.id == payroll_period_id)
            .with_for_update()
        )
        if not period:
            raise NotFoundError("Payroll Period", payroll_period_id)
        if period.status in {"closed", "paid"}:
            return period
        if period.status != "open":
            raise BadRequestError("Only open payroll periods can be approved")
        pending_dtrs = await db.scalar(
            select(func.count()).select_from(AttendanceRecord).where(
                AttendanceRecord.work_date >= period.start_date,
                AttendanceRecord.work_date <= period.end_date,
                AttendanceRecord.kind == "regular",
                AttendanceRecord.status == "pending",
            )
        )
        pending_corrections = await db.scalar(
            select(func.count())
            .select_from(AttendanceCorrectionRequest)
            .join(
                AttendanceRecord,
                AttendanceRecord.id
                == AttendanceCorrectionRequest.attendance_record_id,
            )
            .where(
                AttendanceRecord.work_date >= period.start_date,
                AttendanceRecord.work_date <= period.end_date,
                AttendanceCorrectionRequest.status == "pending",
            )
        )
        if pending_dtrs or pending_corrections:
            raise ConflictError(
                "Resolve all DTRs and attendance corrections before approving payroll"
            )

        entries = list(
            (
                await db.scalars(
                    select(PayrollEntry)
                    .where(PayrollEntry.payroll_period_id == period.id)
                    .order_by(PayrollEntry.user_id)
                    .with_for_update()
                )
            ).all()
        )
        if not entries:
            raise BadRequestError("Generate employee entries before approving payroll")
        pending_count = sum(
            entry.status not in {"approved", "paid"} for entry in entries
        )
        if pending_count:
            raise BadRequestError(
                f"Approve all employee pay entries first ({pending_count} remaining)"
            )

        payroll_total = Decimal("0.00")
        invoices_issued = 0
        for entry in entries:
            line_total = _money(
                await db.scalar(
                    select(func.coalesce(func.sum(PayrollLineItem.amount), 0)).where(
                        PayrollLineItem.payroll_entry_id == entry.id
                    )
                )
            )
            if line_total != _money(entry.total_amount or 0):
                raise BadRequestError(
                    f"Payroll total for entry {entry.id} does not match its line items"
                )
            payroll_total += line_total

            if entry.status == "paid":
                continue

            existing_invoice_id = await db.scalar(
                select(Invoice.id).where(Invoice.payroll_entry_id == entry.id)
            )
            invoice = await PayrollService._ensure_invoice(
                db, user, entry, period, line_total, status="issued"
            )
            if not existing_invoice_id:
                invoices_issued += 1
                await NotificationService.create_notification(
                    db,
                    user_id=entry.user_id,
                    reference_entity="invoice",
                    reference_id=invoice.id,
                    type="payroll_invoice_issued",
                    message=(
                        f"Invoice {invoice.invoice_number} for {line_total} is available "
                        f"for {period.label}."
                    ),
                    actor_id=user.id,
                )

        old_status = period.status
        period.status = "closed"
        period.last_modified_by = user.id
        await AuditLogService.log_event(
            db,
            entity="payroll_period",
            record_id=period.id,
            action="update",
            actor_id=user.id,
            old_values={"status": old_status},
            new_values={
                "status": period.status,
                "approved_by": user.id,
                "employee_count": len(entries),
                "payroll_total": _money(payroll_total),
                "invoices_issued": invoices_issued,
            },
        )
        await db.commit()
        await db.refresh(period)
        return period

    @staticmethod
    async def pay_payroll_entry(
        db: AsyncSession, user: Any, payroll_entry_id: str
    ) -> PayrollEntry:
        """Mark a payroll entry as paid and record a ledger debit."""
        entry = await db.scalar(
            select(PayrollEntry)
            .where(PayrollEntry.id == payroll_entry_id)
            .with_for_update()
        )
        if not entry:
            raise NotFoundError("Payroll Entry", payroll_entry_id)
        if entry.status != "approved":
            raise BadRequestError("Payroll entry must be approved before payment")

        period = await db.get(PayrollPeriod, entry.payroll_period_id)
        if not period or period.status != "closed":
            raise BadRequestError(
                "Approve and close the payroll period before recording payment"
            )
        line_total = await db.scalar(
            select(func.coalesce(func.sum(PayrollLineItem.amount), 0)).where(
                PayrollLineItem.payroll_entry_id == entry.id
            )
        )
        total = _money(line_total)
        if total != _money(entry.total_amount or 0):
            raise BadRequestError(
                "Payroll entry total does not match its line items; reconcile before payment"
            )

        invoice = await PayrollService._ensure_invoice(
            db, user, entry, period, total, status="issued"
        )
        if invoice.status != "issued":
            raise BadRequestError("Only an issued invoice can be paid")

        from app.modules.collaboration_audit.models import Ledger

        existing_debit = await db.scalar(
            select(Ledger.id).where(
                Ledger.reference_entity == "payroll_entry",
                Ledger.reference_id == entry.id,
                Ledger.entry_type == "debit",
            )
        )
        if not existing_debit:
            await LedgerService.create_ledger_entry(
                db,
                reference_entity="payroll_entry",
                reference_id=entry.id,
                user_id=entry.user_id,
                amount=total,
                entry_type="debit",
                description=(
                    f"Payroll disbursement for period "
                    f"{period.label if period else entry.payroll_period_id}"
                ),
                period=period.end_date if period else date.today(),
                created_by=user.id,
            )

        old_status = entry.status
        entry.status = "paid"
        entry.last_modified_by = user.id
        invoice.status = "paid"
        invoice.paid_at = datetime.utcnow()
        invoice.last_modified_by = user.id

        await AuditLogService.log_event(
            db,
            entity="invoice",
            record_id=invoice.id,
            action="update",
            actor_id=user.id,
            old_values={"status": "issued", "paid_at": None},
            new_values={"status": "paid", "paid_at": invoice.paid_at},
        )
        await AuditLogService.log_event(
            db,
            entity="payroll_entry",
            record_id=entry.id,
            action="update",
            actor_id=user.id,
            old_values={"status": old_status},
            new_values={"status": "paid"},
        )
        await NotificationService.create_notification(
            db,
            user_id=entry.user_id,
            reference_entity="payroll_entry",
            reference_id=entry.id,
            type="payroll_ready",
            message=(
                f"Your payroll of {total} has been disbursed for period "
                f"{period.label if period else entry.payroll_period_id}."
            ),
            actor_id=user.id,
        )

        if period:
            unpaid_entries = await db.scalar(
                select(func.count())
                .select_from(PayrollEntry)
                .where(
                    PayrollEntry.payroll_period_id == period.id,
                    PayrollEntry.status != "paid",
                )
            )
            period.status = "closed" if unpaid_entries else "paid"
            period.last_modified_by = user.id

        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def _ensure_invoice(
        db: AsyncSession,
        user: Any,
        entry: PayrollEntry,
        period: PayrollPeriod | None,
        total: Decimal,
        status: str,
    ) -> Invoice:
        invoice = await db.scalar(
            select(Invoice)
            .where(Invoice.payroll_entry_id == entry.id)
            .with_for_update()
        )
        if invoice:
            if (
                invoice.user_id != entry.user_id
                or invoice.payroll_period_id != entry.payroll_period_id
                or _money(invoice.total_amount or 0) != total
            ):
                raise BadRequestError(
                    "An existing invoice does not reconcile with this payroll entry"
                )
            if invoice.status != "issued":
                raise BadRequestError("Payroll invoice must be issued before approval or payment")
            return invoice

        naming_service = NamingAppService(NamingRepository(db))
        invoice_meta = MetaRegistry.get("invoice")
        invoice_id = _id_or_uuid(
            await naming_service.generate_id(invoice_meta.naming, "invoice")
        )
        label = period.label if period else entry.payroll_period_id
        invoice = Invoice(
            id=invoice_id,
            payroll_entry_id=entry.id,
            payroll_period_id=entry.payroll_period_id,
            user_id=entry.user_id,
            invoice_number=f"INV-{label.replace(' ', '-').upper()}-{entry.user_id[-6:]}",
            total_tasks=entry.total_tasks or 0,
            total_amount=total,
            currency=OFFICIAL_CURRENCY,
            status=status,
            issued_at=datetime.utcnow(),
            created_by=user.id,
            last_modified_by=user.id,
        )
        db.add(invoice)
        await db.flush()
        await AuditLogService.log_event(
            db,
            entity="invoice",
            record_id=invoice.id,
            action="create",
            actor_id=user.id,
            old_values=None,
            new_values=record_to_dict(invoice),
        )
        return invoice

    @staticmethod
    async def resolve_rate(
        db: AsyncSession,
        task_type: TaskType | None,
        workspace_id: str | None,
        user_id: str,
    ) -> Decimal:
        if not workspace_id:
            raise BadRequestError(
                "Map the project to a workspace before generating payroll"
            )
        if not task_type or task_type.workspace_id != workspace_id:
            raise BadRequestError(
                "Map the task type to the project's workspace before generating payroll"
            )
        if task_type.unit == "per_hour":
            raise BadRequestError(
                "Hourly task types require captured hours; payroll currently pays "
                "one deliverable per approved submission"
            )
        override = await db.scalar(
            select(UserTaskRate).where(
                UserTaskRate.workspace_id == workspace_id,
                UserTaskRate.task_type_id == task_type.id,
                UserTaskRate.user_id == user_id,
            )
        )
        rate = _money(override.rate if override else task_type.unit_rate)
        if rate <= 0:
            raise BadRequestError(
                "A positive employee override or workspace default rate is required"
            )
        return rate

    @staticmethod
    def resolve_snapshot(rate: Any, quantity: Any = Decimal("1.00")) -> tuple[Decimal, Decimal, Decimal]:
        """Validate and calculate the immutable unit snapshot for approved work."""
        applied_rate = _money(rate)
        applied_quantity = _money(quantity)
        if applied_rate <= 0 or applied_quantity != Decimal("1.00"):
            raise BadRequestError(
                "Payroll currently pays one approved deliverable per submission; "
                "the rate must be positive"
            )
        return applied_rate, applied_quantity, _money(applied_rate * applied_quantity)

    @staticmethod
    def bi_monthly_periods(year: int, month: int) -> tuple[dict[str, Any], dict[str, Any]]:
        """Return the 1–14 and 15–month-end periods for a month."""
        _, last_day = monthrange(year, month)
        first = {
            "start_date": date(year, month, 1),
            "end_date": date(year, month, 14),
            "cutoff": date(year, month, 14),
        }
        second = {
            "start_date": date(year, month, 15),
            "end_date": date(year, month, last_day),
            "cutoff": date(year, month, last_day),
        }
        return first, second

    @staticmethod
    def _validate_period_range(start_date: date, end_date: date) -> None:
        if start_date > end_date:
            raise BadRequestError("start_date must be on or before end_date")
        first, second = PayrollService.bi_monthly_periods(
            start_date.year, start_date.month
        )
        valid_ranges = {
            (first["start_date"], first["end_date"]),
            (second["start_date"], second["end_date"]),
        }
        if (start_date, end_date) not in valid_ranges:
            raise BadRequestError(
                "Payroll periods must cover either days 1–14 or day 15 through month-end"
            )
