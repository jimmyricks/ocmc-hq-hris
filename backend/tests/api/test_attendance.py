from datetime import datetime, time, timedelta, timezone
from uuid import uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.database import Base
from app.core.security import CurrentUser, get_current_user_from_token, get_password_hash
from app.core.framework.models.auth import User
from app.modules.identity_hr.models import AttendanceRecord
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
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user_from_token, None)
    assert response.status_code == 403
    assert decision.status_code == 403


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
