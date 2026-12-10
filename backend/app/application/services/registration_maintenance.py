"""Registration data retention and purge jobs."""
from datetime import datetime, timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import async_session_maker
from app.core.framework.models.auth import RegistrationInvite, RegistrationVerification


def _utcnow() -> datetime:
    return datetime.utcnow()


async def purge_registration_data(db: AsyncSession) -> int:
    """Delete stale consumed/expired registration rows. Caller owns the transaction."""
    cutoff = _utcnow() - timedelta(days=settings.REGISTRATION_DATA_RETENTION_DAYS)
    removed = 0

    result = await db.execute(
        delete(RegistrationVerification).where(
            or_(
                RegistrationVerification.consumed_at < cutoff,
                (RegistrationVerification.consumed_at.is_(None))
                & (RegistrationVerification.expires_at < cutoff),
            )
        )
    )
    removed += result.rowcount or 0

    stale_invites = list(
        (
            await db.scalars(
                select(RegistrationInvite).where(
                    or_(
                        RegistrationInvite.consumed_at < cutoff,
                        RegistrationInvite.revoked_at < cutoff,
                        RegistrationInvite.expires_at < cutoff,
                    )
                )
            )
        ).all()
    )
    now = _utcnow()
    for invite in stale_invites:
        active_count = await db.scalar(
            select(func.count())
            .select_from(RegistrationVerification)
            .where(
                RegistrationVerification.invite_id == invite.id,
                RegistrationVerification.consumed_at.is_(None),
                RegistrationVerification.expires_at > now,
            )
        )
        if not active_count:
            await db.delete(invite)
            removed += 1
    await db.flush()
    return removed


async def purge_registration_data_job() -> int:
    """Daily scheduler entry point."""
    async with async_session_maker() as db:
        removed = await purge_registration_data(db)
        await db.commit()
        return removed
