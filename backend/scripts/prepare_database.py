"""Bring a database to the Alembic head. Blank databases are built from the baseline migration."""

import asyncio

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.database import engine


async def prepare_database() -> None:
    async with engine.connect() as connection:
        tables, versioned = await connection.run_sync(
            lambda sync_connection: (
                set(inspect(sync_connection).get_table_names()),
                inspect(sync_connection).has_table("alembic_version"),
            )
        )

    config = Config("alembic.ini")
    if not tables or versioned:
        command.upgrade(config, "head")
    else:
        raise RuntimeError(
            "Refusing to migrate a non-empty unversioned database. "
            "Back it up and establish its Alembic baseline explicitly."
        )


if __name__ == "__main__":
    asyncio.run(prepare_database())
