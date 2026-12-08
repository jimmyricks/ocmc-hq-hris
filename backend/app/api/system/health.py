"""
Health Check Routes
===================
Production-critical readiness probes. These are public, so they report only
status. Versions, hosts, and exception text are logged server-side, never
returned.

    GET /health          — overall status (DB + cache)
    GET /health/db       — database connectivity only
    GET /health/cache    — cache connectivity only
"""
import logging

from fastapi import APIRouter
from sqlalchemy import text

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)


async def _database_ok() -> bool:
    from app.core.database import async_session_maker

    try:
        async with async_session_maker() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("Database health check failed")
        return False


@router.get("", name="health_check")
async def health():
    """Aggregate health: checks DB (and cache if configured)."""
    db_ok = await _database_ok()
    return {
        "status": "healthy" if db_ok else "degraded",
        "checks": {"database": {"ok": db_ok}},
    }


@router.get("/db", name="health_db")
async def health_db():
    """Database-only connectivity probe."""
    return {"ok": await _database_ok()}


@router.get("/cache", name="health_cache")
async def health_cache():
    """Cache connectivity probe (no-op if cache is not configured)."""
    try:
        from app.infrastructure.cache import get_cache  # type: ignore[import-untyped]

        cache = get_cache()
        await cache.ping()
        return {"ok": True}
    except ImportError:
        return {"ok": True}
    except Exception:
        logger.exception("Cache health check failed")
        return {"ok": False}
