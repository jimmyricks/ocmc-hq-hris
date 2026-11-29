"""Bootstrap only a blank database; migrate databases with an Alembic version."""

import asyncio

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.database import Base, engine
from app.core.framework.models.auth import Role, User
from app.core.loader import load_modules
from app.entities import load_all_entities
from app.infrastructure.database.repositories.entity_repository import register_core_models


def load_application_metadata() -> None:
    load_modules()
    load_all_entities()
    register_core_models()


def install_append_only_triggers(connection) -> None:
    if connection.dialect.name != "postgresql":
        return
    connection.exec_driver_sql(
        """
        CREATE OR REPLACE FUNCTION reject_immutable_record_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'Records in % are append-only', TG_TABLE_NAME
                USING ERRCODE = 'integrity_constraint_violation';
        END;
        $$
        """
    )
    for table in ("oc_audit_log", "ledger", "inventory_stock_movement"):
        connection.exec_driver_sql(
            f"""
            CREATE TRIGGER {table}_append_only
            BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION reject_immutable_record_mutation()
            """
        )


async def prepare_database() -> None:
    load_application_metadata()
    async with engine.connect() as connection:
        tables, versioned = await connection.run_sync(
            lambda sync_connection: (
                set(inspect(sync_connection).get_table_names()),
                inspect(sync_connection).has_table("alembic_version"),
            )
        )

    config = Config("alembic.ini")
    if not tables:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
            await connection.run_sync(install_append_only_triggers)
        command.stamp(config, "head")
    elif versioned:
        command.upgrade(config, "head")
    else:
        raise RuntimeError(
            "Refusing to migrate a non-empty unversioned database. "
            "Back it up and establish its Alembic baseline explicitly."
        )


if __name__ == "__main__":
    asyncio.run(prepare_database())
