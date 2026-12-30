"""Attendance attention queue rules shared by attendance and dashboard APIs."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity_hr.models import AttendanceCorrectionRequest, AttendanceRecord


class AttendanceAttentionService:
    """Counts of attendance work waiting for HR/administrator review."""

    @staticmethod
    async def pending_record_count(db: AsyncSession) -> int:
        return int(
            await db.scalar(
                select(func.count())
                .select_from(AttendanceRecord)
                .where(AttendanceRecord.status == "pending")
            )
            or 0
        )

    @staticmethod
    async def pending_correction_count(db: AsyncSession) -> int:
        return int(
            await db.scalar(
                select(func.count())
                .select_from(AttendanceCorrectionRequest)
                .where(AttendanceCorrectionRequest.status == "pending")
            )
            or 0
        )
