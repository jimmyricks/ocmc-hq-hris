from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.api.schemas.envelope import DataEnvelope, ListPage
from app.core.config import settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.core.framework.models.auth import User
from app.core.security import CurrentUser, require_authenticated_user
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord
from app.modules.identity_hr.schemas import (
    AttendanceCorrectionRead,
    AttendanceCorrectionWrite,
    AttendanceEmployeeGroupRead,
    AttendancePeriodApprovalResult,
    AttendancePeriodApprovalWrite,
    AttendanceRecordRead,
    AttendanceRecordWithCorrection,
    AttendanceReviewWrite,
    AttendanceTodayRead,
)
from app.modules.payroll.models import PayrollPeriod, TimePunch, TimePunchAudit
from app.modules.workspaces.services import WorkspaceService

router = APIRouter(prefix="/attendance", tags=["attendance"])
ATTENDANCE_ZONE = ZoneInfo(settings.ATTENDANCE_TIMEZONE)
REGULAR_HOURS_CAP = Decimal("8")
MISSED_PUNCH_AFTER = timedelta(hours=24)


def _is_hr(user: CurrentUser) -> bool:
    return WorkspaceService.is_payroll_admin(user.roles, user.is_superuser)


def _local_time(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc).astimezone(ATTENDANCE_ZONE)


def _workplace_time_to_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    local = value.replace(tzinfo=ATTENDANCE_ZONE, fold=0)
    alternate = value.replace(tzinfo=ATTENDANCE_ZONE, fold=1)
    if local.utcoffset() != alternate.utcoffset():
        raise ConflictError("Ambiguous local time; provide an explicit UTC offset")
    round_trip = local.astimezone(timezone.utc).astimezone(ATTENDANCE_ZONE)
    if round_trip.replace(tzinfo=None) != value:
        raise ConflictError("This local time does not exist in the attendance timezone")
    return local.astimezone(timezone.utc).replace(tzinfo=None)


async def _ensure_attendance_period_open(db: AsyncSession, work_date: date) -> None:
    period = await db.scalar(
        select(PayrollPeriod)
        .where(
            PayrollPeriod.start_date <= work_date,
            PayrollPeriod.end_date >= work_date,
        )
        .with_for_update()
    )
    if period and period.status not in {"open", "OPEN"}:
        raise ConflictError("Attendance cannot be changed after payroll is closed")


def _record_dict(record: AttendanceRecord, user: User | None = None) -> dict:
    elapsed_hours = (
        (record.ended_at - record.started_at).total_seconds() / 3600
        if record.ended_at
        else None
    )
    return {
        "id": record.id,
        "user_id": record.user_id,
        "employee_name": user.full_name if user else None,
        "work_date": record.work_date.isoformat(),
        "kind": record.kind,
        "status": record.status,
        "started_at": _local_time(record.started_at).isoformat(),
        "ended_at": _local_time(record.ended_at).isoformat() if record.ended_at else None,
        "hours": float(record.credited_hours) if record.credited_hours is not None else None,
        "elapsed_hours": elapsed_hours,
        "timezone": settings.ATTENDANCE_TIMEZONE,
        "missed_punch": (
            record.status == "open"
            and datetime.now(timezone.utc).replace(tzinfo=None) - record.started_at
            >= MISSED_PUNCH_AFTER
        ),
        "reviewed_by": record.reviewed_by,
        "reviewed_at": record.reviewed_at.isoformat() if record.reviewed_at else None,
        "review_note": record.review_note,
    }


async def _start(current_user: CurrentUser, db: AsyncSession) -> dict:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    work_date = _local_time(now).date()
    await _ensure_attendance_period_open(db, work_date)
    open_record = await db.scalar(
        select(AttendanceRecord).where(
            AttendanceRecord.user_id == current_user.id,
            AttendanceRecord.status == "open",
        )
    )
    if open_record:
        if datetime.now(timezone.utc).replace(tzinfo=None) - open_record.started_at >= MISSED_PUNCH_AFTER:
            raise ConflictError("This is a missed time-out; request an HR correction")
        raise ConflictError("Time out of your open DTR first")
    exists_for_day = await db.scalar(
        select(AttendanceRecord.id).where(
            AttendanceRecord.user_id == current_user.id,
            AttendanceRecord.work_date == work_date,
            AttendanceRecord.kind == "regular",
        )
    )
    if exists_for_day:
        raise ConflictError("A DTR has already been started for this date")

    record = AttendanceRecord(
        id=str(uuid4()),
        user_id=current_user.id,
        workspace_id=None,
        work_date=work_date,
        kind="regular",
        status="open",
        started_at=now,
        created_by=current_user.id,
        last_modified_by=current_user.id,
    )
    db.add(record)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError("A DTR has already been started for this date") from exc
    punch = TimePunch(
        id=str(uuid4()), employee_id=current_user.id, punch_in=now.replace(tzinfo=timezone.utc),
        punch_out=None, work_date=work_date, source="employee", created_by=current_user.id,
    )
    db.add(punch)
    await db.flush()
    db.add(TimePunchAudit(
        id=str(uuid4()), punch_id=punch.id, changed_by=current_user.id,
        changed_by_role="employee", new_punch_in=punch.punch_in,
        new_punch_out=None, changed_at=datetime.now(timezone.utc),
        created_by=current_user.id,
    ))
    await AuditLogService.log_event(
        db,
        "attendance_record",
        record.id,
        "time_in",
        current_user.id,
        new_values={"started_at": now, "work_date": work_date},
    )
    await db.commit()
    await db.refresh(record)
    return _record_dict(record, await db.get(User, current_user.id))


async def _finish(current_user: CurrentUser, db: AsyncSession) -> dict:
    record = await db.scalar(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.user_id == current_user.id,
            AttendanceRecord.kind == "regular",
            AttendanceRecord.status == "open",
        )
        .order_by(AttendanceRecord.started_at.desc())
        .with_for_update()
    )
    if not record:
        raise NotFoundError("Open DTR")
    await _ensure_attendance_period_open(db, record.work_date)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if now - record.started_at >= MISSED_PUNCH_AFTER:
        raise ConflictError("This is a missed time-out; request an HR correction")
    if now <= record.started_at:
        raise ConflictError("Time-out must be later than time-in")

    elapsed = Decimal(str((now - record.started_at).total_seconds() / 3600)).quantize(
        Decimal("0.000001")
    )
    record.ended_at = now
    record.status = "pending"
    record.credited_hours = min(elapsed, REGULAR_HOURS_CAP)
    record.last_modified_by = current_user.id
    punch = await db.scalar(
        select(TimePunch).where(
            TimePunch.employee_id == current_user.id,
            TimePunch.work_date == record.work_date,
            TimePunch.punch_out.is_(None),
        ).with_for_update()
    )
    if punch:
        punch.punch_out = now.replace(tzinfo=timezone.utc)
        punch.last_modified_by = current_user.id
        db.add(TimePunchAudit(
            id=str(uuid4()), punch_id=punch.id, changed_by=current_user.id,
            changed_by_role="employee", old_punch_in=punch.punch_in,
            old_punch_out=None, new_punch_in=punch.punch_in,
            new_punch_out=punch.punch_out, changed_at=datetime.now(timezone.utc),
            created_by=current_user.id,
        ))
    await AuditLogService.log_event(
        db,
        "attendance_record",
        record.id,
        "time_out",
        current_user.id,
        old_values={"status": "open"},
        new_values={
            "status": "pending",
            "ended_at": now,
            "hours": record.credited_hours,
            "elapsed_hours": elapsed,
        },
    )
    await db.commit()
    await db.refresh(record)
    return _record_dict(record, await db.get(User, current_user.id))


@router.get("/today", response_model=DataEnvelope[AttendanceTodayRead])
async def get_today(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    work_date = _local_time(datetime.now(timezone.utc)).date()
    rows = await db.scalars(
        select(AttendanceRecord)
        .where(
            AttendanceRecord.user_id == current_user.id,
            (AttendanceRecord.work_date == work_date)
            | (AttendanceRecord.status == "open"),
        )
        .order_by(AttendanceRecord.started_at)
    )
    user = await db.get(User, current_user.id)
    return {
        "status": "success",
        "data": {
            "work_date": work_date.isoformat(),
            "timezone": settings.ATTENDANCE_TIMEZONE,
            "records": [_record_dict(record, user) for record in rows],
        },
    }


@router.get("/mine", response_model=ListPage[AttendanceRecordRead])
async def list_mine(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(AttendanceRecord).where(
        AttendanceRecord.user_id == current_user.id,
    )
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    rows = await db.scalars(
        query.order_by(AttendanceRecord.work_date.desc(), AttendanceRecord.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    user = await db.get(User, current_user.id)
    return {
        "status": "success",
        "data": [_record_dict(row, user) for row in rows],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


def _correction_dict(
    correction: AttendanceCorrectionRequest,
    record: AttendanceRecord,
    user: User | None = None,
) -> dict:
    return {
        "id": correction.id,
        "attendance_record_id": record.id,
        "user_id": correction.user_id,
        "employee_name": user.full_name if user else None,
        "work_date": record.work_date.isoformat(),
        "status": correction.status,
        "reason": correction.reason,
        "started_at": _local_time(correction.proposed_started_at).isoformat(),
        "ended_at": _local_time(correction.proposed_ended_at).isoformat(),
        "timezone": settings.ATTENDANCE_TIMEZONE,
        "reviewed_by": correction.reviewed_by,
        "reviewed_at": correction.reviewed_at.isoformat() if correction.reviewed_at else None,
        "review_note": correction.review_note,
    }


@router.post(
    "/{record_id}/correction-requests",
    response_model=DataEnvelope[AttendanceCorrectionRead],
)
async def request_correction(
    record_id: str,
    payload: AttendanceCorrectionWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    record = await db.scalar(
        select(AttendanceRecord)
        .where(AttendanceRecord.id == record_id)
        .with_for_update()
    )
    if not record:
        raise NotFoundError("Attendance record", record_id)
    if record.user_id != current_user.id:
        raise ForbiddenError("You can only request corrections to your own attendance")
    await _ensure_attendance_period_open(db, record.work_date)
    today = _local_time(datetime.now(timezone.utc)).date()
    if record.kind != "regular" or (record.status == "open" and record.work_date >= today):
        raise ConflictError("Only completed or missed regular DTRs can be corrected")

    started_at = _workplace_time_to_utc(payload.started_at)
    ended_at = _workplace_time_to_utc(payload.ended_at)
    if (
        _local_time(started_at).date() != record.work_date
        or ended_at <= started_at
        or ended_at - started_at > timedelta(hours=24)
        or len(payload.reason.strip()) < 3
    ):
        raise ConflictError("Correction times must be valid for this work date")

    correction = AttendanceCorrectionRequest(
        id=str(uuid4()),
        attendance_record_id=record.id,
        user_id=current_user.id,
        proposed_started_at=started_at,
        proposed_ended_at=ended_at,
        reason=payload.reason.strip(),
        status="pending",
        created_by=current_user.id,
        last_modified_by=current_user.id,
    )
    db.add(correction)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError("A correction request is already pending for this DTR") from exc
    await AuditLogService.log_event(
        db,
        "attendance_correction_request",
        correction.id,
        "submitted",
        current_user.id,
        new_values={
            "attendance_record_id": record.id,
            "started_at": started_at,
            "ended_at": ended_at,
            "reason": correction.reason,
        },
    )
    await db.commit()
    return {
        "status": "success",
        "data": _correction_dict(correction, record, await db.get(User, current_user.id)),
    }


@router.get(
    "/correction-requests/mine",
    response_model=DataEnvelope[list[AttendanceCorrectionRead]],
)
async def list_my_corrections(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await db.execute(
        select(AttendanceCorrectionRequest, AttendanceRecord)
        .join(
            AttendanceRecord,
            AttendanceRecord.id == AttendanceCorrectionRequest.attendance_record_id,
        )
        .where(AttendanceCorrectionRequest.user_id == current_user.id)
        .order_by(AttendanceCorrectionRequest.created_at.desc())
    )
    return {
        "status": "success",
        "data": [
            _correction_dict(correction, record)
            for correction, record in rows
        ],
    }


@router.get(
    "/hr/corrections/pending",
    response_model=DataEnvelope[list[AttendanceCorrectionRead]],
)
async def list_pending_corrections(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    rows = await db.execute(
        select(AttendanceCorrectionRequest, AttendanceRecord, User)
        .join(
            AttendanceRecord,
            AttendanceRecord.id == AttendanceCorrectionRequest.attendance_record_id,
        )
        .join(User, User.id == AttendanceCorrectionRequest.user_id)
        .where(AttendanceCorrectionRequest.status == "pending")
        .order_by(AttendanceCorrectionRequest.created_at)
    )
    return {
        "status": "success",
        "data": [
            _correction_dict(correction, record, user)
            for correction, record, user in rows
        ],
    }


@router.post(
    "/hr/corrections/{correction_id}/decision",
    response_model=DataEnvelope[AttendanceCorrectionRead],
)
async def review_correction(
    correction_id: str,
    payload: AttendanceReviewWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    correction_record_result = await db.execute(
        select(AttendanceCorrectionRequest.attendance_record_id).where(
            AttendanceCorrectionRequest.id == correction_id
        )
    )
    attendance_record_id = correction_record_result.scalar_one_or_none()
    if not attendance_record_id:
        raise NotFoundError("Attendance correction", correction_id)
    record = await db.scalar(
        select(AttendanceRecord)
        .where(AttendanceRecord.id == attendance_record_id)
        .with_for_update()
    )
    if not record:
        raise NotFoundError("Attendance record", attendance_record_id)
    await _ensure_attendance_period_open(db, record.work_date)
    correction = await db.scalar(
        select(AttendanceCorrectionRequest)
        .where(AttendanceCorrectionRequest.id == correction_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not correction:
        raise NotFoundError("Attendance correction", correction_id)
    if correction.status != "pending":
        raise ConflictError("Only pending correction requests can be reviewed")

    reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    correction.status = payload.decision
    correction.reviewed_by = current_user.id
    correction.reviewed_at = reviewed_at
    correction.review_note = payload.note
    correction.last_modified_by = current_user.id
    if payload.decision == "approved":
        elapsed = Decimal(
            str((correction.proposed_ended_at - correction.proposed_started_at).total_seconds() / 3600)
        ).quantize(Decimal("0.000001"))
        record.started_at = correction.proposed_started_at
        record.ended_at = correction.proposed_ended_at
        record.credited_hours = min(elapsed, REGULAR_HOURS_CAP)
        record.status = "approved"
        record.reviewed_by = current_user.id
        record.reviewed_at = reviewed_at
        record.review_note = payload.note or f"Approved correction {correction.id}"
        record.last_modified_by = current_user.id

    await AuditLogService.log_event(
        db,
        "attendance_correction_request",
        correction.id,
        payload.decision,
        current_user.id,
        new_values={"status": correction.status, "note": correction.review_note},
    )
    if payload.decision == "approved":
        await AuditLogService.log_event(
            db,
            "attendance_record",
            record.id,
            "correction_approved",
            current_user.id,
            new_values={
                "started_at": record.started_at,
                "ended_at": record.ended_at,
                "hours": record.credited_hours,
            },
        )
    await db.commit()
    return {
        "status": "success",
        "data": _correction_dict(
            correction,
            record,
            await db.get(User, correction.user_id),
        ),
    }


async def _get_payroll_period(db: AsyncSession, payroll_period_id: str) -> PayrollPeriod:
    period = await db.get(PayrollPeriod, payroll_period_id)
    if not period:
        raise NotFoundError("Payroll Period", payroll_period_id)
    if not period.start_date or not period.end_date or period.start_date > period.end_date:
        raise ConflictError("Payroll period has an invalid date range")
    return period


@router.get(
    "/hr/payroll-periods/{payroll_period_id}/employees",
    response_model=ListPage[AttendanceEmployeeGroupRead],
)
async def list_period_attendance_employees(
    payroll_period_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    period = await _get_payroll_period(db, payroll_period_id)
    pending_count = func.sum(
        case(
            (
                and_(
                    AttendanceRecord.status == "pending",
                    AttendanceRecord.kind == "regular",
                ),
                1,
            ),
            else_=0,
        )
    )
    correction_count = func.count(
        case((AttendanceRecord.kind == "regular", AttendanceCorrectionRequest.id))
    )
    query = (
        select(
            User.id.label("user_id"),
            User.full_name.label("employee_name"),
            func.count(AttendanceRecord.id).label("record_count"),
            pending_count.label("pending_count"),
            correction_count.label("correction_count"),
        )
        .join(AttendanceRecord, AttendanceRecord.user_id == User.id)
        .outerjoin(
            AttendanceCorrectionRequest,
            and_(
                AttendanceCorrectionRequest.attendance_record_id == AttendanceRecord.id,
                AttendanceCorrectionRequest.status == "pending",
                AttendanceRecord.kind == "regular",
            ),
        )
        .where(
            AttendanceRecord.work_date >= period.start_date,
            AttendanceRecord.work_date <= period.end_date,
        )
        .group_by(User.id, User.full_name)
        .having((pending_count > 0) | (correction_count > 0))
    )
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    rows = await db.execute(
        query.order_by(User.full_name, User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return {
        "status": "success",
        "data": [
            {
                "user_id": row.user_id,
                "employee_name": row.employee_name,
                "record_count": row.record_count,
                "pending_count": row.pending_count,
                "correction_count": row.correction_count,
            }
            for row in rows
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get(
    "/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/records",
    response_model=DataEnvelope[list[AttendanceRecordWithCorrection]],
)
async def list_employee_period_attendance(
    payroll_period_id: str,
    user_id: str,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    period = await _get_payroll_period(db, payroll_period_id)
    if period.status not in {"open", "OPEN"}:
        raise ConflictError("DTRs cannot be approved after payroll is closed")
    user = await db.get(User, user_id)
    if not user:
        raise NotFoundError("Employee", user_id)
    rows = await db.execute(
        select(AttendanceRecord, AttendanceCorrectionRequest)
        .outerjoin(
            AttendanceCorrectionRequest,
            and_(
                AttendanceCorrectionRequest.attendance_record_id == AttendanceRecord.id,
                AttendanceCorrectionRequest.status == "pending",
                AttendanceRecord.kind == "regular",
            ),
        )
        .where(
            AttendanceRecord.user_id == user_id,
            AttendanceRecord.work_date >= period.start_date,
            AttendanceRecord.work_date <= period.end_date,
        )
        .order_by(AttendanceRecord.work_date, AttendanceRecord.started_at)
    )
    return {
        "status": "success",
        "data": [
            {
                **_record_dict(record, user),
                "pending_correction": (
                    _correction_dict(correction, record, user)
                    if correction
                    else None
                ),
            }
            for record, correction in rows
        ],
    }


@router.post(
    "/hr/payroll-periods/{payroll_period_id}/employees/{user_id}/approve",
    response_model=DataEnvelope[AttendancePeriodApprovalResult],
)
async def approve_employee_period_attendance(
    payroll_period_id: str,
    user_id: str,
    payload: AttendancePeriodApprovalWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    period = await _get_payroll_period(db, payroll_period_id)
    user = await db.get(User, user_id)
    if not user:
        raise NotFoundError("Employee", user_id)

    submitted_ids = [row.record_id for row in payload.records]
    if len(set(submitted_ids)) != len(submitted_ids):
        raise ConflictError("The review contains duplicate attendance records")
    submitted_by_id = {row.record_id: row for row in payload.records}

    period_records = list(
        (
            await db.scalars(
                select(AttendanceRecord)
                .where(
                    AttendanceRecord.user_id == user_id,
                    AttendanceRecord.work_date >= period.start_date,
                    AttendanceRecord.work_date <= period.end_date,
                )
                .order_by(AttendanceRecord.work_date, AttendanceRecord.started_at)
                .with_for_update()
            )
        ).all()
    )
    record_by_id = {record.id: record for record in period_records}
    regular_record_ids = [
        record.id for record in period_records if record.kind == "regular"
    ]
    pending_corrections = list(
        (
            await db.scalars(
                select(AttendanceCorrectionRequest)
                .where(
                    AttendanceCorrectionRequest.attendance_record_id.in_(regular_record_ids),
                    AttendanceCorrectionRequest.status == "pending",
                )
                .with_for_update()
            )
        ).all()
    )
    corrections_by_record = {
        correction.attendance_record_id: correction
        for correction in pending_corrections
    }
    action_ids = [
        record.id
        for record in period_records
        if record.kind == "regular"
        and (record.status == "pending" or record.id in corrections_by_record)
    ]
    action_id_set = set(action_ids)
    if not action_id_set:
        raise ConflictError("There are no pending DTRs or corrections to approve")
    if action_id_set != set(submitted_ids):
        raise ConflictError(
            "Pending DTRs or corrections changed; reload the employee's records"
        )

    changes: list[
        tuple[AttendanceRecord, datetime, datetime, Decimal, AttendanceCorrectionRequest | None]
    ] = []
    for record_id in action_ids:
        record = record_by_id[record_id]
        correction = corrections_by_record.get(record_id)
        adjustment = submitted_by_id[record.id]
        started_at = _workplace_time_to_utc(adjustment.started_at)
        ended_at = _workplace_time_to_utc(adjustment.ended_at)
        elapsed_delta = ended_at - started_at
        if (
            _local_time(started_at).date() != record.work_date
            or (record.status == "pending" and not record.ended_at and not correction)
            or elapsed_delta <= timedelta(0)
            or elapsed_delta > timedelta(hours=24)
        ):
            raise ConflictError(
                f"Adjusted times are invalid for {record.work_date.isoformat()}"
            )
        if (
            (started_at != record.started_at or ended_at != record.ended_at)
            and not correction
            and not (payload.reason and payload.reason.strip())
        ):
            raise BadRequestError("A reason is required when adjusting DTR times")
        elapsed_hours = Decimal(
            str(elapsed_delta.total_seconds() / 3600)
        ).quantize(Decimal("0.000001"))
        credited_hours = min(elapsed_hours, REGULAR_HOURS_CAP)
        changes.append((record, started_at, ended_at, credited_hours, correction))

    reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    pending_dtr_count = sum(
        1
        for record in period_records
        if record.kind == "regular" and record.status == "pending"
    )
    for record, started_at, ended_at, credited_hours, correction in changes:
        old_record_status = record.status
        old_values = {
            "status": record.status,
            "started_at": record.started_at,
            "ended_at": record.ended_at,
            "credited_hours": record.credited_hours,
        }
        record.started_at = started_at
        record.ended_at = ended_at
        record.credited_hours = credited_hours
        if not correction and payload.reason:
            record.review_note = payload.reason.strip()
        record.status = "approved"
        record.reviewed_by = current_user.id
        record.reviewed_at = reviewed_at
        record.last_modified_by = current_user.id
        old_values["review_note"] = record.review_note
        if correction:
            correction.status = "approved"
            correction.reviewed_by = current_user.id
            correction.reviewed_at = reviewed_at
            correction.last_modified_by = current_user.id
            await AuditLogService.log_event(
                db,
                "attendance_correction_request",
                correction.id,
                "period_review_approved",
                current_user.id,
                old_values={
                    "status": "pending",
                    "proposed_started_at": correction.proposed_started_at,
                    "proposed_ended_at": correction.proposed_ended_at,
                    "reason": correction.reason,
                },
                new_values={
                    "status": "approved",
                    "attendance_record_id": record.id,
                    "applied_started_at": started_at,
                    "applied_ended_at": ended_at,
                },
            )
        await AuditLogService.log_event(
            db,
            "attendance_record",
            record.id,
            (
                "period_correction_approved"
                if correction and old_record_status != "pending"
                else "period_review_approved"
            ),
            current_user.id,
            old_values=old_values,
            new_values={
                "status": record.status,
                "started_at": record.started_at,
                "ended_at": record.ended_at,
                "credited_hours": record.credited_hours,
                "review_note": record.review_note,
            },
        )

    await db.commit()
    return {
        "status": "success",
        "data": {
            "approved_count": len(changes),
            "approved_dtr_count": pending_dtr_count,
            "approved_correction_count": len(pending_corrections),
            "records": [_record_dict(record, user) for record, *_ in changes],
        },
    }


@router.post("/time-in", response_model=DataEnvelope[AttendanceRecordRead])
@router.post(
    "/regular/time-in",
    include_in_schema=False,
    name="regular_time_in",
    response_model=DataEnvelope[AttendanceRecordRead],
)
async def time_in(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"status": "success", "data": await _start(current_user, db)}


@router.post("/time-out", response_model=DataEnvelope[AttendanceRecordRead])
@router.post(
    "/regular/time-out",
    include_in_schema=False,
    name="regular_time_out",
    response_model=DataEnvelope[AttendanceRecordRead],
)
async def time_out(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"status": "success", "data": await _finish(current_user, db)}


@router.get("/hr/pending", response_model=ListPage[AttendanceRecordRead])
async def list_pending(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    query = (
        select(AttendanceRecord, User)
        .join(User, User.id == AttendanceRecord.user_id)
        .where(AttendanceRecord.status == "pending")
    )
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    rows = await db.execute(
        query.order_by(AttendanceRecord.work_date, User.full_name)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return {
        "status": "success",
        "data": [
            _record_dict(record, user)
            for record, user in rows
        ],
        "total": total or 0,
        "page": page,
        "page_size": page_size,
    }


@router.post(
    "/hr/{record_id}/decision",
    response_model=DataEnvelope[AttendanceRecordRead],
)
async def review_record(
    record_id: str,
    payload: AttendanceReviewWrite,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    record = await db.get(AttendanceRecord, record_id, with_for_update=True)
    if not record:
        raise NotFoundError("Attendance record", record_id)
    if record.status != "pending" or not record.ended_at:
        raise ConflictError("Only completed pending DTRs can be reviewed")
    await _ensure_attendance_period_open(db, record.work_date)
    old_status = record.status
    record.status = payload.decision
    record.reviewed_by = current_user.id
    record.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    record.review_note = payload.note
    record.last_modified_by = current_user.id
    await AuditLogService.log_event(
        db,
        "attendance_record",
        record.id,
        "review",
        current_user.id,
        old_values={"status": old_status},
        new_values={"status": record.status, "note": record.review_note},
    )
    await db.commit()
    return {
        "status": "success",
        "data": _record_dict(record, await db.get(User, record.user_id)),
    }
