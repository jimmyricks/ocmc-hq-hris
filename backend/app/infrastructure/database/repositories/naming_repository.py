"""
Naming Repository
==================
Concrete SQLAlchemy implementation for naming series data access.
"""
from typing import Any, Optional
from sqlalchemy import desc, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.framework.models.series import Series


class NamingRepository:
    """Concrete naming repository backed by SQLAlchemy."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_next_id(self, prefix: str, digits: int) -> str:
        series_table = Series.__table__
        statement = insert(Series).values(name=prefix, current=1)
        statement = statement.on_conflict_do_update(
            index_elements=[series_table.c.name],
            set_={"current": series_table.c.current + 1},
        ).returning(series_table.c.current)
        current = await self.db.scalar(statement)

        return f"{prefix}-{str(current).zfill(digits)}"

    async def get_current_value(self, prefix: str) -> Optional[int]:
        result = await self.db.execute(select(Series).where(Series.name == prefix))
        series = result.scalar_one_or_none()
        return series.current if series else None

    async def set_current_value(self, prefix: str, value: int) -> None:
        """Force the series counter for *prefix* to *value*.

        Used by NamingAppService to re-sync the in-DB counter when existing
        records have higher IDs than what the Series table tracks.
        """
        series_table = Series.__table__
        statement = insert(Series).values(name=prefix, current=value)
        statement = statement.on_conflict_do_update(
            index_elements=[series_table.c.name],
            set_={"current": func.greatest(series_table.c.current, value)},
        )
        await self.db.execute(statement)
        await self.db.flush()

    async def get_latest_id_for_prefix(self, model: Any, prefix: str) -> Optional[str]:
        """Return the highest existing ID in *model*'s table that starts with *prefix*.

        Queries the entity's own table so the naming series stays in sync with
        actual data even after manual imports or DB restores.
        """
        try:
            result = await self.db.execute(
                select(model.id)
                .where(model.id.like(f"{prefix}-%"))
                .order_by(desc(model.id))
                .limit(1)
            )
            return result.scalar_one_or_none()
        except Exception:
            return None

    async def id_exists(self, model: Any, id: str) -> bool:
        """Check if a specific ID already exists in *model*'s table."""
        try:
            result = await self.db.execute(select(model.id).where(model.id == id))
            return result.scalar_one_or_none() is not None
        except Exception:
            return False
