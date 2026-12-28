"""
Core Layer: Database Setup

SQLAlchemy async engine, session factory, and Base model.

Clean Architecture Layer: Core
Responsibility: Provide database connection and ORM configuration
"""
import time
import logging

from fastapi import Request
from sqlalchemy import event, inspect
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

slow_query_logger = logging.getLogger("slow_queries")

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DB_ECHO,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,
)

# ---------------------------------------------------------------------------
# Slow-query event listeners (logs any query taking >100ms) - DISABLED
# ---------------------------------------------------------------------------
# @event.listens_for(engine.sync_engine, "before_cursor_execute")
# def _before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
#     conn.info.setdefault("query_start_time", []).append(time.time())

# @event.listens_for(engine.sync_engine, "after_cursor_execute")
# def _after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
#     total = time.time() - conn.info["query_start_time"].pop(-1)
#     if total > 0.1:  # 100ms threshold
#         slow_query_logger.warning(
#             "SLOW QUERY (%dms):\n%s\nParams: %s", int(total * 1000), statement, parameters
#         )

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


async def get_db(request: Request):
    async with async_session_maker() as session:
        request.state.database_engine = session.bind
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def verify_workspace_schema() -> None:
    """Fail before create_all/seeders obscure an unapplied workspace migration."""
    required_columns = {
        "project": {"workspace_id", "team_id", "is_continuous", "project_type"},
        "task_type": {"submission_mode", "superseded_by", "project_type"},
        "task_submission": {"content"},
        "core_users": {"is_monthly", "is_task_based", "base_rate", "rate_divisor", "hours_per_day"},
        "payroll_period": {"pay_date", "locked_at", "approved_at", "paid_at"},
        "payroll_settings": {
            "shift_start",
            "shift_end",
            "grace_minutes",
            "overtime_multiplier",
            "work_week",
        },
        "task": {
            "workspace_id",
            "parent_task_id",
            "pay_amount",
            "approved_at",
            "approved_by",
            "payroll_period_id",
            "payslip_id",
        },
        "core_workflows": {"workspace_id", "is_default"},
        "qr_code": {"expires_at"},
        "short_link_click": {"visitor_hash", "browser", "os", "device_type", "referrer_domain"},
    }
    async with engine.connect() as conn:
        schema_state = await conn.run_sync(
            lambda sync_conn: (
                set(inspect(sync_conn).get_table_names()),
                inspect(sync_conn).has_table("alembic_version"),
            )
        )
        tables, is_versioned = schema_state
        if not tables.intersection(required_columns):
            return
        missing = await conn.run_sync(
            lambda sync_conn: {
                table_name: sorted(
                    column_name
                    for column_name in columns
                    if column_name
                    not in {
                        column["name"]
                        for column in inspect(sync_conn).get_columns(table_name)
                    }
                )
                for table_name, columns in required_columns.items()
                if table_name in tables
            }
        )

    missing = {table: columns for table, columns in missing.items() if columns}
    if missing:
        details = ", ".join(
            f"{table}({', '.join(columns)})"
            for table, columns in sorted(missing.items())
        )
        if is_versioned:
            remediation = "Run `cd backend && .venv/bin/alembic upgrade head`."
        else:
            remediation = (
                "This legacy database has no Alembic version marker; verify its "
                "baseline before applying or stamping migrations."
            )
        raise RuntimeError(
            f"Database schema is behind the application migrations: {details}. "
            f"{remediation}"
        )
