"""Avatar storage for user profile photos.

Files live under ``UPLOAD_DIR/avatars/<user_id>/<random>.<ext>`` and are served
through the public ``/uploads`` static mount. The random component makes URLs
unguessable and naturally cache-busting: a replacement upload gets a new name
and the old file is removed.
"""
from __future__ import annotations

import io
import secrets
from pathlib import Path

from PIL import Image

from app.core.config import settings
from app.core.exceptions import BadRequestError

MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB
_ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "GIF": ".gif"}
_MAX_DIMENSION = 512


def avatar_url_for(avatar_path: str | None) -> str | None:
    """Public URL for a stored avatar path, or None when no avatar exists."""
    if not avatar_path:
        return None
    return f"/uploads/{avatar_path}"


def save_avatar(user_id: str, content: bytes, content_type: str | None) -> str:
    """Validate, normalize, and store an avatar image. Returns the relative path."""
    if len(content) > MAX_AVATAR_BYTES:
        raise BadRequestError("Photo must be smaller than 2 MB")
    if not (content_type or "").startswith("image/"):
        raise BadRequestError("Only image files are allowed")

    try:
        image = Image.open(io.BytesIO(content))
        # Avatars are resized to 512px; anything beyond a large-photo pixel
        # count can only be a decompression bomb, not a real profile photo.
        if image.width * image.height > 40_000_000:
            raise BadRequestError("Image dimensions are too large for a profile photo")
        image.load()
    except BadRequestError:
        raise
    except Exception:
        raise BadRequestError("File is not a valid image")

    ext = _ALLOWED_FORMATS.get(image.format or "")
    if not ext:
        raise BadRequestError("Photo must be a JPEG, PNG, WebP, or GIF image")

    if max(image.size) > _MAX_DIMENSION:
        image = image.copy()
        image.thumbnail((_MAX_DIMENSION, _MAX_DIMENSION), Image.LANCZOS)
        buffer = io.BytesIO()
        save_format = image.format or "PNG"
        if save_format == "JPEG":
            image = image.convert("RGB")
        image.save(buffer, format=save_format)
        content = buffer.getvalue()
        if len(content) > MAX_AVATAR_BYTES:
            raise BadRequestError("Photo must be smaller than 2 MB")

    avatars_dir = Path(settings.UPLOAD_DIR) / "avatars" / user_id
    avatars_dir.mkdir(parents=True, exist_ok=True)
    for stale in avatars_dir.iterdir():
        if stale.is_file():
            stale.unlink()

    filename = f"{secrets.token_hex(8)}{ext}"
    file_path = avatars_dir / filename
    file_path.write_bytes(content)
    return f"avatars/{user_id}/{filename}"


def remove_avatar(user_id: str) -> None:
    avatars_dir = Path(settings.UPLOAD_DIR) / "avatars" / user_id
    if avatars_dir.is_dir():
        for stale in avatars_dir.iterdir():
            if stale.is_file():
                stale.unlink()
