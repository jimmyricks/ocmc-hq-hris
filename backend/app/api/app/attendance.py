from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.framework.models.auth import User
from app.core.security import CurrentUser, require_authenticated_user
from app.modules.collaboration_audit.services import AuditLogService
from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord
from app.modules.workspaces.services import WorkspaceService

router = APIRouter(prefix="/attendance", tags=["attendance"])
ATTENDANCE_ZONE = ZoneInfo(settings.ATTENDANCE_TIMEZONE)
REGULAR_HOURS_CAP = Decimal("8")
MISSED_PUNCH_AFTER = timedelta(hours=24)


class ReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=1000)


class CorrectionRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    started_at: datetime
    ended_at: datetime
    reason: str = Field(min_length=3, max_length=1000)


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


@router.get("/today")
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


@router.get("/mine")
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


@router.post("/{record_id}/correction-requests")
async def request_correction(
    record_id: str,
    payload: CorrectionRequestPayload,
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


@router.get("/correction-requests/mine")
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


@router.get("/hr/corrections/pending")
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


@router.post("/hr/corrections/{correction_id}/decision")
async def review_correction(
    correction_id: str,
    payload: ReviewRequest,
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    if not _is_hr(current_user):
        raise ForbiddenError("Only HR or system administrators can review attendance")
    correction = await db.scalar(
        select(AttendanceCorrectionRequest)
        .where(AttendanceCorrectionRequest.id == correction_id)
        .with_for_update()
    )
    if not correction:
        raise NotFoundError("Attendance correction", correction_id)
    if correction.status != "pending":
        raise ConflictError("Only pending correction requests can be reviewed")
    record = await db.scalar(
        select(AttendanceRecord)
        .where(AttendanceRecord.id == correction.attendance_record_id)
        .with_for_update()
    )
    if not record:
        raise NotFoundError("Attendance record", correction.attendance_record_id)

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


@router.post("/time-in")
@router.post("/regular/time-in", include_in_schema=False)
async def time_in(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"status": "success", "data": await _start(current_user, db)}


@router.post("/time-out")
@router.post("/regular/time-out", include_in_schema=False)
async def time_out(
    current_user: CurrentUser = Depends(require_authenticated_user),
    db: AsyncSession = Depends(get_db),
):
    return {"status": "success", "data": await _finish(current_user, db)}


@router.get("/hr/pending")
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


@router.post("/hr/{record_id}/decision")
async def review_record(
    record_id: str,
    payload: ReviewRequest,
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
