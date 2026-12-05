"""Anonymous access ratchet for the API surface.

Every route that is not explicitly public must reject an anonymous request with
401 or 403. Routes that do not yet do so are recorded in
tests/fixtures/anonymous_route_known_open.json. The list may shrink but must
not grow. Regenerate with UPDATE_SNAPSHOTS=1 only after reviewing new entries.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

from app.core.database import get_db
from app.main import fastapi_app

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "anonymous_route_known_open.json"
UPDATE = os.getenv("UPDATE_SNAPSHOTS") == "1"
REJECTED = {401, 403}
PUBLIC = {
    ("POST", "/api/auth/login"), ("POST", "/api/auth/boot"), ("POST", "/api/auth/refresh"),
    ("GET", "/api/auth/validate"), ("GET", "/api/setup/status"), ("POST", "/api/setup/create-admin"),
    ("GET", "/api/health"), ("GET", "/api/health/db"), ("GET", "/api/health/cache"),
    ("GET", "/api/version"), ("GET", "/"), ("GET", "/health"), ("GET", "/api/utils/go/{slug}"),
    ("GET", "/api/settings/branding"),
}


def _fill(path: str) -> str:
    return "/".join("1" if segment.startswith("{") else segment for segment in path.split("/"))


async def _audit(db_session):
    async def override_get_db():
        yield db_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=fastapi_app, raise_app_exceptions=False)
    results = {}
    try:
        async with AsyncClient(transport=transport, base_url="http://testserver") as http:
            for route in fastapi_app.routes:
                if not isinstance(route, APIRoute):
                    continue
                for method in route.methods:
                    if (method, route.path) in PUBLIC:
                        continue
                    url = _fill(route.path.replace("{entity}", "task"))
                    try:
                        status = (await http.request(method, url)).status_code
                    except Exception as exc:  # unhandled error: treat as not rejected
                        status = type(exc).__name__
                    results[f"{method} {route.path}"] = status
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
    return results


@pytest.mark.asyncio
async def test_non_public_routes_reject_anonymous_requests(db_session):
    results = await _audit(db_session)
    open_routes = sorted(key for key, status in results.items() if status not in REJECTED)
    if UPDATE:
        FIXTURE.write_text(json.dumps(open_routes, indent=2) + "\n")
        return
    known = set(json.loads(FIXTURE.read_text()))
    new_open = sorted(set(open_routes) - known)
    assert not new_open, f"new routes accept anonymous requests: {new_open}"
