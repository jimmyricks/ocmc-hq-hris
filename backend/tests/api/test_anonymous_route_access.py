"""Anonymous access guard for the API surface.

Every route outside PUBLIC_ROUTES must reject an anonymous request with 401 or
403. This covers self-authenticated integration routes, which check their own
credentials and must still reject callers without them.
"""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

from app.api.public_routes import PUBLIC_ROUTES
from app.core.database import get_db
from app.main import fastapi_app

REJECTED = {401, 403}


def _fill(path: str) -> str:
    return "/".join("1" if segment.startswith("{") else segment for segment in path.split("/"))


@pytest.mark.asyncio
async def test_non_public_routes_reject_anonymous_requests(db_session):
    async def override_get_db():
        yield db_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=fastapi_app, raise_app_exceptions=False)
    accepted = []
    try:
        async with AsyncClient(transport=transport, base_url="http://testserver") as http:
            for route in fastapi_app.routes:
                if not isinstance(route, APIRoute):
                    continue
                for method in route.methods:
                    if (method, route.path) in PUBLIC_ROUTES:
                        continue
                    url = _fill(route.path.replace("{entity}", "task"))
                    try:
                        status = (await http.request(method, url)).status_code
                    except Exception as exc:
                        status = type(exc).__name__
                    if status not in REJECTED:
                        accepted.append(f"{status} {method} {route.path}")
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
    assert not accepted, f"routes accept anonymous requests: {sorted(accepted)}"
