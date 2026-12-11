"""Contracts for short-link telemetry and QR generation."""

from __future__ import annotations

from datetime import datetime, timedelta
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy import func, select

from app.core.config import settings
from app.modules.utils.models import QrCode
from app.modules.utils.services import _short_url


@pytest.mark.asyncio
async def test_short_link_click_telemetry_is_recorded_and_serialized_safely(
    authenticated_client,
):
    create = await authenticated_client.post(
        "/api/utils/links",
        json={
            "destination_url": "https://example.com/landing",
            "title": "Campaign landing",
            "password": "secret",
        },
    )
    assert create.status_code == 200, create.text
    created = create.json()["data"]
    assert created["short_url"].endswith(f"/s/{created['slug']}")
    assert created["has_password"] is True
    assert "password_hash" not in created

    redirect = await authenticated_client.get(
        f"/api/utils/go/{created['slug']}",
        params={"password": "secret"},
        headers={
            "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1",
            "referer": "https://newsletter.example.com/campaign?utm_source=private",
        },
        follow_redirects=False,
    )
    assert redirect.status_code == 307
    assert redirect.headers["location"] == "https://example.com/landing"

    detail = await authenticated_client.get(f"/api/utils/links/{created['id']}")
    assert detail.status_code == 200
    payload = detail.json()["data"]
    assert "password_hash" not in payload["record"]
    analytics = payload["analytics"]
    assert analytics["total_clicks"] == 1
    assert analytics["unique_visitors"] == 1
    assert analytics["last_clicked_at"]
    assert analytics["devices"] == [{"name": "mobile", "count": 1}]
    assert analytics["browsers"] == [{"name": "Safari", "count": 1}]
    assert analytics["operating_systems"] == [{"name": "iOS", "count": 1}]
    assert analytics["referrers"] == [{"name": "newsletter.example.com", "count": 1}]
    recent = analytics["recent_clicks"][0]
    assert recent["visitor_hash"]
    assert recent["referer"] == "https://newsletter.example.com/campaign"
    assert "utm_source" not in recent["referer"]


@pytest.mark.asyncio
async def test_qr_preview_create_expiry_and_jpg_download(
    authenticated_client,
    db_session,
):
    preview = await authenticated_client.post(
        "/api/utils/qr/preview",
        json={
            "source_type": "url",
            "source_value": "https://www.oneearthfestival.org.uk/",
            "size": 1080,
            "format": "png",
        },
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["data"]["data_url"].startswith("data:image/png;base64,")
    qr_count = (await db_session.execute(select(func.count()).select_from(QrCode))).scalar() or 0
    assert qr_count == 0

    create = await authenticated_client.post(
        "/api/utils/qr/generate",
        json={
            "source_type": "url",
            "source_value": "https://www.oneearthfestival.org.uk/",
            "size": 1080,
            "format": "png",
        },
    )
    assert create.status_code == 200, create.text
    record = create.json()["data"]["record"]
    assert record["size"] == 1080
    assert record["status"] == "active"
    expires_at = datetime.fromisoformat(record["expires_at"])
    assert timedelta(days=6, hours=23) < expires_at - datetime.utcnow() < timedelta(days=7, minutes=1)

    download = await authenticated_client.get(f"/api/utils/qr/{record['id']}/download?format=jpg")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("image/jpeg")
    assert download.content.startswith(b"\xff\xd8")
    with Image.open(BytesIO(download.content)) as image:
        assert image.size == (1080, 1080)

    svg_download = await authenticated_client.get(f"/api/utils/qr/{record['id']}/download?format=svg")
    assert svg_download.status_code == 200
    assert 'width="1080"' in svg_download.text
    assert 'height="1080"' in svg_download.text


@pytest.mark.asyncio
async def test_short_link_status_filters_separate_inactive_and_expired(authenticated_client):
    async def create(slug: str, **extra):
        response = await authenticated_client.post(
            "/api/utils/links",
            json={
                "destination_url": "https://example.com/landing",
                "custom_slug": slug,
                **extra,
            },
        )
        assert response.status_code == 200, response.text
        return response.json()["data"]

    await create("activeone")
    inactive = await create("inactiveone")
    await create("expiredone", expires_at=(datetime.utcnow() - timedelta(days=1)).isoformat())
    update = await authenticated_client.patch(
        f"/api/utils/links/{inactive['id']}",
        json={"is_active": False},
    )
    assert update.status_code == 200, update.text

    async def slugs_for(status_filter: str) -> set[str]:
        response = await authenticated_client.get(f"/api/utils/links?status={status_filter}")
        assert response.status_code == 200, response.text
        return {item["slug"] for item in response.json()["data"]["data"]}

    assert await slugs_for("active") == {"activeone"}
    assert await slugs_for("inactive") == {"inactiveone"}
    assert await slugs_for("expired") == {"expiredone"}


def test_custom_short_domain_still_uses_compact_slug_path(monkeypatch):
    monkeypatch.setattr(settings, "PUBLIC_SHORT_URL", "https://go.example.com/")
    assert _short_url("abc123") == "https://go.example.com/s/abc123"

    monkeypatch.setattr(settings, "PUBLIC_SHORT_URL", "https://go.example.com/s/")
    assert _short_url("abc123") == "https://go.example.com/s/abc123"
