"""Infrastructure tests for settings, middleware, and application wiring."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from fastapi.routing import APIRoute
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings, settings
from app.main import TimingMiddleware, fastapi_app


def test_sync_database_url_property_converts_async_urls(monkeypatch):
    """Assert that Settings.sync_database_url converts async SQLAlchemy URLs into the sync variants required by migration tooling."""
    monkeypatch.delenv("DATABASE_URL_SYNC", raising=False)
    config = Settings(DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/eam")

    assert config.sync_database_url == "postgresql://user:pass@localhost:5432/eam"


def test_socketio_cors_origins_falls_back_to_http_cors_origins():
    """Assert that socket.io CORS origins default to the standard HTTP CORS origin list when no dedicated override is configured."""
    config = Settings(CORS_ORIGINS=["http://localhost:3000"], SOCKETIO_CORS_ORIGINS=None)

    assert config.socketio_cors_origins == ["http://localhost:3000"]


@pytest.mark.asyncio
async def test_timing_middleware_passes_through_response():
    """Assert that TimingMiddleware returns the downstream response unchanged after timing the request."""
    middleware = TimingMiddleware(app=AsyncMock())
    request = Request({"type": "http", "method": "GET", "path": "/health", "headers": []})

    async def call_next(_: Request) -> Response:
        return Response(content="ok", status_code=204)

    response = await middleware.dispatch(request, call_next)

    assert response.status_code == 204


def test_fastapi_app_mounts_uploads_and_api_routes():
    """Assert that the main FastAPI application exposes both the static uploads mount and the consolidated API router."""
    route_paths = [route.path for route in fastapi_app.routes if isinstance(route, APIRoute)]
    mount_paths = [route.path for route in fastapi_app.routes if not isinstance(route, APIRoute)]

    assert "/uploads" in mount_paths
    assert any(path.startswith("/api/") for path in route_paths)
    assert settings.UPLOAD_DIR
