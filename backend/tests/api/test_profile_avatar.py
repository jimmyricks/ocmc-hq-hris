"""Profile photo upload and profile field tests for /api/profile."""
import io
import random

import pytest
from httpx import AsyncClient
from PIL import Image

from app.core.config import settings


def _png_bytes(size=(32, 32), color=(200, 30, 30)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_avatar_upload_stores_file_and_returns_url(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    response = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("me.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["avatar_url"] and data["avatar_url"].startswith("/uploads/avatars/")

    stored = list((tmp_path / "avatars").rglob("*.png"))
    assert len(stored) == 1

    profile = await authenticated_client.get("/api/profile")
    assert profile.json()["data"]["avatar_url"] == data["avatar_url"]


@pytest.mark.asyncio
async def test_avatar_upload_accepts_valid_images_up_to_2mb(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    noise = random.Random(0).randbytes(700 * 700 * 3)
    image = Image.frombytes("RGB", (700, 700), noise)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    payload = buffer.getvalue()
    assert 1024 * 1024 < len(payload) < 2 * 1024 * 1024

    response = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("large-but-valid.png", payload, "image/png")},
    )
    assert response.status_code == 200, response.text


@pytest.mark.asyncio
async def test_avatar_upload_rejects_files_over_2mb(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    big = b"\x89PNG" + b"0" * (2 * 1024 * 1024)
    response = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("big.png", big, "image/png")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_avatar_upload_rejects_non_image_content(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    response = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("evil.png", b"not an image at all", "image/png")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_avatar_replacement_removes_old_file(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    first = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("one.png", _png_bytes(), "image/png")},
    )
    first_path = list((tmp_path / "avatars").rglob("*.png"))[0]

    second = await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("two.png", _png_bytes(color=(30, 200, 30)), "image/png")},
    )
    assert second.status_code == 200
    assert not first_path.exists()
    remaining = list((tmp_path / "avatars").rglob("*.png"))
    assert len(remaining) == 1


@pytest.mark.asyncio
async def test_avatar_delete_clears_url(
    authenticated_client: AsyncClient, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("me.png", _png_bytes(), "image/png")},
    )
    response = await authenticated_client.delete("/api/profile/avatar")
    assert response.status_code == 200
    assert response.json()["data"]["avatar_url"] is None


@pytest.mark.asyncio
async def test_profile_update_accepts_nickname_and_contact(authenticated_client: AsyncClient):
    response = await authenticated_client.put(
        "/api/profile",
        json={"nickname": "Ivy", "contact_number": "+63 900 000 0000"},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["nickname"] == "Ivy"
    assert data["contact_number"] == "+63 900 000 0000"

    profile = await authenticated_client.get("/api/profile")
    assert profile.json()["data"]["nickname"] == "Ivy"


@pytest.mark.asyncio
async def test_boot_payload_includes_avatar_and_nickname(
    client: AsyncClient, authenticated_client: AsyncClient, authenticated_user, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    await authenticated_client.post(
        "/api/profile/avatar",
        files={"file": ("me.png", _png_bytes(), "image/png")},
    )
    boot = await client.post(
        "/api/auth/boot",
        data={"username": authenticated_user.username, "password": "secret123"},
    )
    assert boot.status_code == 200, boot.text
    user = boot.json()["user"]
    assert user["avatar_url"] and user["avatar_url"].startswith("/uploads/avatars/")
    assert "nickname" in user
