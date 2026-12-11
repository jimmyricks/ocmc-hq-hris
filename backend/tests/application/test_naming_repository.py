import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.infrastructure.database.repositories.naming_repository import NamingRepository


@pytest.mark.asyncio
async def test_concurrent_series_increment_never_conflicts_or_duplicates(db_engine):
    session_maker = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def next_id() -> str:
        async with session_maker() as session:
            generated = await NamingRepository(session).get_next_id("ERR", 5)
            await session.commit()
            return generated

    ids = await asyncio.gather(*(next_id() for _ in range(20)))

    assert len(set(ids)) == 20
    assert sorted(int(item.rsplit("-", 1)[1]) for item in ids) == list(range(1, 21))



@pytest.mark.asyncio
async def test_set_current_value_upserts_without_lowering_existing_counter(db_session):
    repository = NamingRepository(db_session)

    await repository.set_current_value("SYNC", 10)
    assert await repository.get_next_id("SYNC", 4) == "SYNC-0011"

    await repository.set_current_value("SYNC", 3)
    assert await repository.get_next_id("SYNC", 4) == "SYNC-0012"
