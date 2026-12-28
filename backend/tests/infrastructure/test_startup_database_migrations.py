import asyncio
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import Boolean, Column, Date, DateTime, MetaData, String, Table, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import command
from alembic.config import Config

import app.core.database as database
from tests.conftest import TEST_DATABASE_URL


@pytest.fixture
def scratch_database():
    """Yield (async_url, sync_url) for an empty PostgreSQL database dropped after the test."""
    name = f"migration_test_{uuid4().hex[:10]}"
    base = make_url(TEST_DATABASE_URL)
    admin = create_engine(base.set(drivername="postgresql", database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    scratch = base.set(database=name)
    yield (
        scratch.set(drivername="postgresql+asyncpg").render_as_string(hide_password=False),
        scratch.set(drivername="postgresql").render_as_string(hide_password=False),
    )
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
    admin.dispose()


@pytest.mark.asyncio
async def test_untracked_legacy_schema_reports_missing_workspace_columns(
    scratch_database, monkeypatch
):
    legacy_engine = create_async_engine(scratch_database[0])

    def create_legacy_tables(connection):
        metadata = MetaData()
        for table_name in ("project", "task_type", "task", "payroll_line_item"):
            Table(
                table_name,
                metadata,
                Column("id", String(50), primary_key=True),
                Column("name", String(255)),
            )
        metadata.create_all(connection)

    async with legacy_engine.begin() as connection:
        await connection.run_sync(create_legacy_tables)

    monkeypatch.setattr(database, "engine", legacy_engine)
    try:
        with pytest.raises(
            RuntimeError,
            match="task_type\\(project_type, submission_mode, superseded_by\\).*no Alembic version marker",
        ):
            await database.verify_workspace_schema()
    finally:
        await legacy_engine.dispose()


@pytest.mark.asyncio
async def test_baseline_migration_builds_the_model_schema(scratch_database, monkeypatch):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    from sqlalchemy import create_engine

    async_url, sync_url = scratch_database
    monkeypatch.setattr(database.settings, "DATABASE_URL_SYNC", sync_url)
    backend_dir = Path(__file__).resolve().parents[2]

    def upgrade_and_compare():
        config = Config(str(backend_dir / "alembic.ini"))
        config.set_main_option("script_location", str(backend_dir / "alembic"))
        config.set_main_option("sqlalchemy.url", sync_url)
        command.upgrade(config, "head")
        engine = create_engine(sync_url)
        try:
            with engine.connect() as connection:
                context = MigrationContext.configure(connection)
                return compare_metadata(context, database.Base.metadata)
        finally:
            engine.dispose()

    diffs = await asyncio.to_thread(upgrade_and_compare)
    assert diffs == []

    def downgrade_and_reupgrade():
        config = Config(str(backend_dir / "alembic.ini"))
        config.set_main_option("script_location", str(backend_dir / "alembic"))
        config.set_main_option("sqlalchemy.url", sync_url)
        command.downgrade(config, "b7d2f4a9c1e6")
        engine = create_engine(sync_url)
        try:
            with engine.connect() as connection:
                inspector = inspect(connection)
                assert "core_registration_invites" not in inspector.get_table_names()
                assert "core_registration_verifications" not in inspector.get_table_names()
                user_indexes = {index["name"] for index in inspector.get_indexes("core_users")}
                assert "uq_core_users_lower_email" not in user_indexes
                assert "uq_core_users_lower_username" not in user_indexes
        finally:
            engine.dispose()
        command.upgrade(config, "head")

    await asyncio.to_thread(downgrade_and_reupgrade)


@pytest.mark.asyncio
async def test_registration_migration_rejects_case_insensitive_user_duplicates(scratch_database, monkeypatch):
    async_url, sync_url = scratch_database
    monkeypatch.setattr(database.settings, "DATABASE_URL_SYNC", sync_url)
    backend_dir = Path(__file__).resolve().parents[2]

    def migrate_insert_and_verify_failure():
        config = Config(str(backend_dir / "alembic.ini"))
        config.set_main_option("script_location", str(backend_dir / "alembic"))
        config.set_main_option("sqlalchemy.url", sync_url)
        command.upgrade(config, "b7d2f4a9c1e6")
        engine = create_engine(sync_url)
        try:
            with engine.begin() as connection:
                for suffix, username in (("1", "Bob"), ("2", "bob")):
                    connection.execute(
                        text(
                            "INSERT INTO core_users "
                            "(id, username, email, full_name, hashed_password, is_active, is_superuser, created_at, updated_at) "
                            "VALUES "
                            f"('user-{suffix}', :username, :email, 'Duplicate User', 'hash', true, false, now(), now())"
                        ),
                        {"username": username, "email": f"duplicate{suffix}@example.com"},
                    )
            with pytest.raises(RuntimeError, match="duplicate case-insensitive username"):
                command.upgrade(config, "head")
        finally:
            engine.dispose()

    await asyncio.to_thread(migrate_insert_and_verify_failure)
