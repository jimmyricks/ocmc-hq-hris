"""Routes exempt from the default user-authentication dependency.

Every API route requires an authenticated user unless it is listed here.

PUBLIC_ROUTES need no credentials at all.
SELF_AUTHENTICATED_ROUTES authenticate inside the handler: the refresh cookie
for /api/auth/refresh and /api/auth/logout, per-artist integration tokens, or
a worker shared secret. The user JWT check must not run for them. They still
have to reject anonymous requests, and the access test checks that.

Paths are full paths, including the /api prefix, and methods are uppercase.
"""

PUBLIC_ROUTES: frozenset[tuple[str, str]] = frozenset({
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/boot"),
    ("POST", "/api/auth/resend-verification"),
    ("POST", "/api/auth/verify-email"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/register/validate-invite"),
    ("GET", "/api/setup/status"),
    ("POST", "/api/setup/create-admin"),
    ("GET", "/api/health"),
    ("GET", "/api/health/db"),
    ("GET", "/api/health/cache"),
    ("GET", "/api/version"),
    ("GET", "/api/utils/go/{slug}"),
    ("GET", "/api/settings/branding"),
    ("GET", "/"),
    ("GET", "/health"),
})

SELF_AUTHENTICATED_ROUTES: frozenset[tuple[str, str]] = frozenset({
    ("POST", "/api/auth/refresh"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/integrations/bahandi/v1/artists/{artist_id}/feed"),
    ("POST", "/api/integrations/bahandi/v1/press-outbox/process"),
    ("POST", "/api/integrations/bahandi/v1/press-outbox/{outbox_id}/retry"),
})
