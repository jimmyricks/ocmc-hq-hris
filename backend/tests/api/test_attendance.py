from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.database import Base
from app.core.security import CurrentUser, get_current_user_from_token, get_password_hash
from app.core.framework.models.auth import User
from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord
from app.modules.payroll.models import PayrollPeriod
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.services import WorkspaceService


@pytest_asyncio.fixture(autouse=True)
async def _attendance_tables(db_engine):
    async with db_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(db_engine, expire_on_commit=False)() as db:
        await WorkspaceService.seed_defaults(db)
    yield


class FrozenDateTime(datetime):
    current = datetime(2026, 10, 31, 9, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.current.astimezone(tz) if tz else cls.current.replace(tzinfo=None)


@pytest.mark.asyncio
async def test_employee_period_review_groups_dtrs_and_accepts_corrections_atomically(
    superuser_client, db_session, record_id_factory
):
    employee = User(
        id=record_id_factory("employee"),
        username=record_id_factory("employee"),
        email=f"{uuid4().hex[:10]}@example.com",
        full_name="Period Review Employee",
        hashed_password=get_password_hash("secret123"),
        is_active=True,
        is_superuser=False,
    )
    period = PayrollPeriod(
        id=record_id_factory("period"),
        label="November 1–15",
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 15),
        status="OPEN",
    )
    pending_record = AttendanceRecord(
        id=record_id_factory("attendance"),
        user_id=employee.id,
        work_date=date(2026, 11, 3),
        kind="regular",
        status="pending",
        started_at=datetime(2026, 11, 3, 0),
        ended_at=datetime(2026, 11, 3, 8),
        credited_hours=Decimal("8"),
    )
    correction_record = AttendanceRecord(
        id=record_id_factory("attendance"),
        user_id=employee.id,
        work_date=date(2026, 11, 4),
        kind="regular",
        status="approved",
        started_at=datetime(2026, 11, 4, 0),
        ended_at=datetime(2026, 11, 4, 8),
        credited_hours=Decimal("8"),
    )
    correction = AttendanceCorrectionRequest(
        id=record_id_factory("correction"),
        attendance_record_id=correction_record.id,
        user_id=employee.id,
        proposed_started_at=datetime(2026, 11, 4, 1),
        proposed_ended_at=datetime(2026, 11, 4, 9),
        reason="Forgot to record the updated start time",
        status="pending",
    )
    db_session.add_all([employee, period, pending_record, correction_record])
    await db_session.flush()
    db_session.add(correction)
    await db_session.commit()

    groups = await superuser_client.get(
        f"/api/attendance/hr/payroll-periods/{period.id}/employees"
    )
    assert groups.status_code == 200, groups.text
    assert groups.json()["total"] == 1
    assert groups.json()["data"][0]["pending_count"] == 1
    assert groups.json()["data"][0]["correction_count"] == 1

    records = await superuser_client.get(
        f"/api/attendance/hr/payroll-periods/{period.id}/employees/{employee.id}/records"
    )
    assert records.status_code == 200, records.text
    rows = records.json()["data"]
    assert len(rows) == 2
    correction_row = next(row for row in rows if row["id"] == correction_record.id)
    assert correction_row["pending_correction"]["reason"] == correction.reason

    approval = await superuser_client.post(
        f"/api/attendance/hr/payroll-periods/{period.id}/employees/{employee.id}/approve",
        json={
            "records": [
                {
                    "record_id": pending_record.id,
                    "started_at": "2026-11-03T09:00",
                    "ended_at": "2026-11-03T17:00",
                },
                {
                    "record_id": correction_record.id,
                    "started_at": "2026-11-04T08:00",
                    "ended_at": "2026-11-04T16:00",
                },
            ],
            "reason": "Confirmed against the biometric log",
        },
    )
    assert approval.status_code == 200, approval.text
    assert approval.json()["data"]["approved_dtr_count"] == 1
    assert approval.json()["data"]["approved_correction_count"] == 1

    await db_session.refresh(pending_record)
    await db_session.refresh(correction_record)
    await db_session.refresh(correction)
    assert pending_record.status == "approved"
    assert pending_record.credited_hours == Decimal("8")
    assert correction_record.status == "approved"
    assert correction_record.started_at == datetime(2026, 11, 4, 0)
    assert correction.status == "approved"
    remaining = await superuser_client.get(
        f"/api/attendance/hr/payroll-periods/{period.id}/employees"
    )
    assert remaining.json()["total"] == 0


@pytest.mark.asyncio
async def test_employee_period_batch_rejects_invalid_row_without_partial_approval(
    superuser_client, db_session, record_id_factory
):
    employee = User(
        id=record_id_factory("employee"),
        username=record_id_factory("employee"),
        email=f"{uuid4().hex[:10]}@example.com",
        full_name="Atomic Review Employee",
        hashed_password=get_password_hash("secret123"),
        is_active=True,
        is_superuser=False,
    )
    period = PayrollPeriod(
        id=record_id_factory("period"),
        label="November review",
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 15),
        status="OPEN",
    )
    records = [
        AttendanceRecord(
            id=record_id_factory("attendance"),
            user_id=employee.id,
            work_date=date(2026, 11, day),
            kind="regular",
            status="pending",
            started_at=datetime(2026, 11, day, 0),
            ended_at=datetime(2026, 11, day, 8),
            credited_hours=Decimal("8"),
        )
        for day in (5, 6)
    ]
    correction = AttendanceCorrectionRequest(
        id=record_id_factory("correction"),
        attendance_record_id=records[0].id,
        user_id=employee.id,
        proposed_started_at=datetime(2026, 11, 5, 1),
        proposed_ended_at=datetime(2026, 11, 5, 9),
        reason="Correct missed time",
        status="pending",
    )
    db_session.add_all([employee, period, *records])
    await db_session.flush()
    db_session.add(correction)
    await db_session.commit()

    response = await superuser_client.post(
        f"/api/attendance/hr/payroll-periods/{period.id}/employees/{employee.id}/approve",
        json={
            "records": [
                {
                    "record_id": records[0].id,
                    "started_at": "2026-11-05T09:00",
                    "ended_at": "2026-11-05T17:00",
                },
                {
                    "record_id": records[1].id,
                    "started_at": "2026-11-06T18:00",
                    "ended_at": "2026-11-06T17:00",
                },
            ]
        },
    )
    assert response.status_code == 409
    await db_session.refresh(records[0])
    await db_session.refresh(records[1])
    await db_session.refresh(correction)
    assert records[0].status == "pending"
    assert records[0].started_at == datetime(2026, 11, 5, 0)
    assert records[1].status == "pending"
    assert correction.status == "pending"


@pytest.mark.asyncio
async def test_dtr_credits_elapsed_hours_up_to_eight_and_preserves_longer_times(
    superuser_client, monkeypatch
):
    from app.api.app import attendance

    monkeypatch.setattr(attendance, "datetime", FrozenDateTime)
    FrozenDateTime.current = datetime(2026, 10, 31, 9, tzinfo=timezone.utc)
    short_start = await superuser_client.post("/api/attendance/time-in")
    assert short_start.status_code == 200, short_start.text
    assert short_start.json()["data"]["started_at"].startswith("2026-10-31T17:00:00+08:00")

    FrozenDateTime.current = datetime(2026, 10, 31, 15, 30, tzinfo=timezone.utc)
    short_end = await superuser_client.post("/api/attendance/time-out")
    assert short_end.status_code == 200, short_end.text
    short_dtr = short_end.json()["data"]
    assert short_dtr["hours"] == 6.5
    assert short_dtr["elapsed_hours"] == 6.5
    assert short_dtr["ended_at"].startswith("2026-10-31T23:30:00+08:00")

    FrozenDateTime.current = datetime(2026, 11, 1, 9, tzinfo=timezone.utc)
    long_start = await superuser_client.post("/api/attendance/time-in")
    assert long_start.status_code == 200, long_start.text
    FrozenDateTime.current = datetime(2026, 11, 1, 22, tzinfo=timezone.utc)
    long_end = await superuser_client.post("/api/attendance/time-out")
    assert long_end.status_code == 200, long_end.text
    long_dtr = long_end.json()["data"]
    assert long_dtr["hours"] == 8
    assert long_dtr["elapsed_hours"] == 13
    assert long_dtr["started_at"].startswith("2026-11-01T17:00:00+08:00")
    assert long_dtr["ended_at"].startswith("2026-11-02T06:00:00+08:00")

    queue = await superuser_client.get("/api/attendance/hr/pending")
    assert queue.status_code == 200
    assert queue.json()["total"] == 2
    long_review = next(
        item for item in queue.json()["data"] if item["elapsed_hours"] == 13
    )
    decision = await superuser_client.post(
        f"/api/attendance/hr/{long_review['id']}/decision",
        json={"decision": "approved", "note": "Reviewed"},
    )
    assert decision.status_code == 200, decision.text
    assert decision.json()["data"]["hours"] == 8
    repeat_decision = await superuser_client.post(
        f"/api/attendance/hr/{long_review['id']}/decision",
        json={"decision": "rejected"},
    )
    assert repeat_decision.status_code == 409


@pytest.mark.asyncio
async def test_missed_punch_stays_unmodified_until_hr_approves_correction(
    superuser_client, monkeypatch
):
    from app.api.app import attendance

    monkeypatch.setattr(attendance, "datetime", FrozenDateTime)
    FrozenDateTime.current = datetime(2026, 11, 15, 9, tzinfo=timezone.utc)
    started = await superuser_client.post("/api/attendance/time-in")
    assert started.status_code == 200, started.text
    record_id = started.json()["data"]["id"]

    FrozenDateTime.current = datetime(2026, 11, 16, 9, tzinfo=timezone.utc)
    today = await superuser_client.get("/api/attendance/today")
    missed = next(item for item in today.json()["data"]["records"] if item["id"] == record_id)
    assert missed["missed_punch"] is True
    assert missed["ended_at"] is None
    late_punch = await superuser_client.post("/api/attendance/time-out")
    assert late_punch.status_code == 409

    correction = await superuser_client.post(
        f"/api/attendance/{record_id}/correction-requests",
        json={
            "started_at": "2026-11-15T17:00",
            "ended_at": "2026-11-16T00:00",
            "reason": "Forgot to clock out",
        },
    )
    assert correction.status_code == 200, correction.text
    assert correction.json()["data"]["status"] == "pending"
    pending = await superuser_client.get("/api/attendance/hr/corrections/pending")
    assert len(pending.json()["data"]) == 1

    decision = await superuser_client.post(
        f"/api/attendance/hr/corrections/{correction.json()['data']['id']}/decision",
        json={"decision": "approved"},
    )
    assert decision.status_code == 200, decision.text
    mine = await superuser_client.get("/api/attendance/mine")
    corrected = next(
        item for item in mine.json()["data"] if item["id"] == record_id
    )
    assert corrected["status"] == "approved"
    assert corrected["missed_punch"] is False
    assert corrected["ended_at"].startswith("2026-11-16T00:00:00+08:00")


@pytest.mark.asyncio
async def test_dtr_is_company_wide_and_prevents_duplicate_or_open_punches(
    authenticated_client, authenticated_user
):
    from app.main import fastapi_app

    async def employee_without_workspace():
        return CurrentUser(
            id=authenticated_user.id,
            username=authenticated_user.username,
            roles=[],
            is_superuser=False,
        )

    fastapi_app.dependency_overrides[get_current_user_from_token] = employee_without_workspace
    try:
        first = await authenticated_client.post("/api/attendance/time-in")
        assert first.status_code == 200, first.text
        duplicate = await authenticated_client.post("/api/attendance/time-in")
        assert duplicate.status_code == 409
        open_dtr = first.json()["data"]
        assert "workspace_id" not in open_dtr
        assert open_dtr["timezone"] == "Asia/Manila"
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)


@pytest.mark.asyncio
async def test_non_hr_cannot_review_attendance(
    authenticated_client, authenticated_user
):
    from app.main import fastapi_app

    async def non_hr_user():
        return CurrentUser(
            id=authenticated_user.id,
            username=authenticated_user.username,
            roles=[],
            is_superuser=False,
        )

    fastapi_app.dependency_overrides[get_current_user_from_token] = non_hr_user
    try:
        response = await authenticated_client.get("/api/attendance/hr/pending")
        decision = await authenticated_client.post(
            "/api/attendance/hr/not-a-record/decision",
            json={"decision": "approved"},
        )
        period_groups = await authenticated_client.get(
            "/api/attendance/hr/payroll-periods/not-a-period/employees"
        )
        period_records = await authenticated_client.get(
            "/api/attendance/hr/payroll-periods/not-a-period/employees/not-an-employee/records"
        )
        period_approval = await authenticated_client.post(
            "/api/attendance/hr/payroll-periods/not-a-period/employees/not-an-employee/approve",
            json={"records": []},
        )
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)
    assert response.status_code == 403
    assert decision.status_code == 403
    assert period_groups.status_code == 403
    assert period_records.status_code == 403
    assert period_approval.status_code == 403


@pytest.mark.asyncio
async def test_employee_history_is_private(
    authenticated_client, authenticated_user, db_session
):
    other_user = User(
        id=f"other-{uuid4().hex[:8]}",
        username=f"other-{uuid4().hex[:8]}",
        email=f"{uuid4().hex[:8]}@example.com",
        full_name="Another employee",
        hashed_password=get_password_hash("secret123"),
        is_active=True,
        is_superuser=False,
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db_session.add(other_user)
    db_session.add(
        AttendanceRecord(
            id=f"attendance-{uuid4().hex[:8]}",
            user_id=other_user.id,
            work_date=now.date(),
            kind="regular",
            status="pending",
            started_at=now - timedelta(hours=9),
            ended_at=now,
            credited_hours=8,
        )
    )
    await db_session.commit()
    response = await authenticated_client.get("/api/attendance/mine")
    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.asyncio
async def test_planner_restricts_special_day_types_to_all_day_events(superuser_client):
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    response = await superuser_client.post(
        "/api/planner/events",
        json={
            "title": "Public holiday",
            "event_type": "holiday",
            "starts_at": start.isoformat(),
            "ends_at": end.isoformat(),
            "timezone": "UTC",
        },
    )
    assert response.status_code == 400
    response = await superuser_client.post(
        "/api/planner/events",
        json={
            "title": "Public holiday",
            "event_type": "holiday",
            "starts_at": start.replace(tzinfo=None).isoformat(),
            "ends_at": end.replace(tzinfo=None).isoformat(),
            "timezone": "UTC",
            "all_day": True,
        },
    )
    assert response.status_code == 200, response.text
