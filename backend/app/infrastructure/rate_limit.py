"""
Rate Limiting
=============
Shared slowapi limiter, keyed by client IP. Storage defaults to process memory;
set RATE_LIMIT_STORAGE_URI (for example redis://...) when running several
workers so limits are enforced across processes.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings

limiter = Limiter(
    key_func=get_remote_address,
    enabled=settings.RATE_LIMIT_ENABLED,
    storage_uri=settings.RATE_LIMIT_STORAGE_URI,
    default_limits=[settings.RATE_LIMIT_DEFAULT],
)
