---
date_created: 2026-12-07
date_modified: 2026-12-11
title: Authentication and Authorization
description: Sessions, tokens, roles, login protection, and route protection
---

# Authentication and authorization

This document describes how users sign in, how sessions and tokens work, how
roles are modeled, and what is still open.

## Summary

- Passwords are hashed with **Argon2id** (`pwdlib`). Legacy bcrypt hashes are
  accepted at login and upgraded to Argon2id.
- Every signed-in browser holds a **server-side session** (`core_user_sessions`).
- The **access token** is a short-lived JWT (15 minutes) kept only in memory in
  the browser. It is sent as `Authorization: Bearer`.
- The **refresh token** is a 7-day JWT stored in an **httponly cookie** scoped to
  `/api/auth`. JavaScript cannot read it, and it is never returned in a response
  body.
- Refresh tokens **rotate** on every use. Reusing an old refresh token revokes
  the whole session.
- Login is **rate limited per IP** and **locks an account** after repeated
  failures.
- Every API route requires a signed-in user unless it is explicitly listed as
  public or self-authenticated (default deny).
- Roles have **stable codes** (`administrator`, `project_manager`, `hr`,
  `employee`). Display names can change without touching
  code or stored rules. The retired `SystemManager` role is removed, and the
  former `technician` and `viewer` roles are removed.

## Roles

| Code | Display name | Notes |
| --- | --- | --- |
| `administrator` | Admin | Superuser. Holding this role makes a user a superuser. |
| `project_manager` | Supervisor | Workspace supervisor. |
| `hr` | Human Resource Admin | Global directory and payroll operations. |
| `employee` | Employee | Workspace member. |

- `core_roles.code` is the stable identifier used in code and in the permission
  map (`app/core/permissions.py`). `core_roles.name` is the display label.
- Codes are derived from the name when a role is created through the admin API
  (`role_code_from_name`). The code never changes after creation.
- `Administrator` is protected: it cannot be renamed, edited, or deleted through
  the admin API.
- A user is a superuser if `is_superuser` is set **or** they hold the
  `administrator` role (`build_current_user` in `app/core/security.py`).


## Invite-only registration

Registration is invitation-only; there is no open sign-up form. An operator
creates an invitation with the backend CLI, optionally sending the invitation
email in the same step:

```bash
cd backend
.venv/bin/python -m scripts.create_registration_invite user@example.com
.venv/bin/python -m scripts.create_registration_invite user@example.com --send
```

The invitation and verification links place tokens in the URL fragment
(`/register#token=...` and `/verify-email#token=...`), not the query string.
Fragments are not sent to the server or reverse proxy. The pages copy the token
into memory and immediately remove it from the address bar with
`history.replaceState`. The pages send `Referrer-Policy: no-referrer` and the
API responses send `Cache-Control: no-store`.

Flow:

1. `/register` validates the invitation without consuming it.
2. The user chooses a username and enters their full name and password. The
   email always comes from the invitation; the request body cannot override it.
3. The backend stores a pending row in `core_registration_verifications` with
   an Argon2id hash and a SHA-256 hash of a one-time verification token, then
   sends the verification email. Raw tokens are never stored or logged.
4. `/verify-email` does not consume the token on page load. The user explicitly
   clicks **Verify email**, which POSTs the token.
5. Verification and invitation consumption happen in the same database
   transaction as user creation. Concurrent double verification can create only
   one user.
6. The new user is active, is not a superuser, and has no roles. They can sign
   in, but the shell sends them to `/awaiting-access` until an administrator
   assigns access.

Re-submitting an invitation before verification rotates the verification token,
invalidating earlier verification links. If a username race is only discovered
at verification, the transaction rolls back and the invitation remains
unconsumed so the user can register again from the original invitation.

The registration and verification pages do not redirect away an existing
signed-in session, because invitations are sometimes tested by an administrator
on the same machine. Verification never logs anyone in or switches the current
session; sign out first when using the new account in the same browser.

Invite expiry is checked when registration starts, but not again during
verification; once registration has started, the verification token lifetime is
what matters. Revoking an invitation does block a pending verification. There
is no admin revocation UI yet; the service method is the internal hook for that
future surface.

Resend is token-based, not email-based. The client may supply either the invite
token (immediately after registering) or the latest verification token. Unknown
tokens receive a generic response. Sends are limited by
`REGISTRATION_RESEND_COOLDOWN_SECONDS` and `REGISTRATION_MAX_SENDS`; the send
count counts attempts because failed SMTP attempts still consume resources.
Consumed or expired registration data is purged after
`REGISTRATION_DATA_RETENTION_DAYS`, and the pending password hash is cleared
immediately after successful verification.

Registration audit events (`registration_started`, `registration_verified`,
`registration_resend`) are written to `oc_audit_log` keyed by invitation ID.
They never contain a raw token, token hash, password, or password hash.

### Local email testing

`docker compose up mailpit` starts Mailpit with SMTP on localhost port 1025 and
its web UI at `http://localhost:8025`. The containerized backend is configured
to use it. If `backend/.env` already contains another SMTP configuration, that
existing local configuration takes precedence for `./start.sh`; adjust those
local values deliberately if you want the non-container backend to use Mailpit.

## Tokens

Both tokens are HS256 JWTs signed with `SECRET_KEY`.

| Claim | Access token | Refresh token |
| --- | --- | --- |
| `typ` | `access` | `refresh` |
| `sub` | user id | user id |
| `sid` | session id | session id |
| `jti` | unique per token | the session's current refresh id |
| `iss` / `aud` | `oc-hq` / `oc-hq-api` | `oc-hq` / `oc-hq-api` |
| Lifetime | `ACCESS_TOKEN_EXPIRE_MINUTES` (15) | `REFRESH_TOKEN_EXPIRE_DAYS` (7) |

Validation (`decode_token`) pins the algorithm, requires every claim, and checks
the token type. A refresh token presented as a bearer token is rejected.

On every authenticated request the server also checks that the session is not
revoked and not expired, and that the user is active. Revoking a session takes
effect immediately, without waiting for the access token to expire.

## Sessions and refresh rotation

```
login      -> open session S (refresh_jti = R1), issue access A1 + refresh cookie R1
refresh    -> R1 matches S.refresh_jti        -> S.refresh_jti = R2, issue A2 + cookie R2
refresh    -> R1 again (reuse)                -> revoke S, 401
```

- A session is revoked by logout, by a password change (all sessions), by an
  admin revoking it, by a deactivated user, or by refresh-token reuse.
- A session's absolute lifetime equals the refresh lifetime (7 days). There is no
  idle timeout yet (see open items).
- Deleting a user cascades to their sessions.

## Endpoints

| Method and path | Access | Purpose |
| --- | --- | --- |
| `POST /api/auth/login` | public, rate limited | Form login. Returns access token and shell payload. Sets refresh cookie. |
| `POST /api/auth/boot` | public, rate limited | Same as login. |
| `POST /api/auth/register/validate-invite` | public, rate limited | Validates an invitation token without consuming it. |
| `POST /api/auth/register` | public, rate limited | Creates a pending registration and sends verification email. |
| `POST /api/auth/verify-email` | public, rate limited | Explicit-click verification; creates the no-role user. |
| `POST /api/auth/resend-verification` | public, rate limited | Token-based verification resend with cooldown and cap. |
| `POST /api/auth/refresh` | refresh cookie | Rotates the refresh cookie and returns a new access token. |
| `POST /api/auth/logout` | refresh cookie (401 without one) | Revokes the session and clears the cookie. |
| `GET /api/auth/boot` | access token | Shell payload for a restored session. |
| `GET /api/auth/me` | access token | Current user. |
| `GET /api/auth/validate` | access token | Current user (kept for compatibility). |
| `PUT /api/profile/password` | access token | Changes the password and revokes all sessions. |

Refresh and logout check the `Origin` header. If it is present and not an
allowed origin (`CORS_ORIGINS`, or the localhost pattern when
`CORS_ALLOW_LOCALHOST=true`), the request gets 403.

## Login protection

- **Rate limit:** `LOGIN_RATE_LIMIT` (default `10/minute`) per client IP, applied
  to `/login` and `/boot` through slowapi.
- **Account lockout:** after `LOGIN_MAX_FAILED_ATTEMPTS` (5) consecutive failures
  the account is locked for `LOGIN_LOCKOUT_MINUTES` (15). Login returns 429 with a
  `Retry-After` header. A successful login resets the counter.
- **Enumeration:** an unknown username and a wrong password return the same 401,
  and the server runs a dummy hash so timing does not reveal which case it was.
- The lockout is stored in the database, so it holds across workers. The rate
  limiter's counters are per process unless `RATE_LIMIT_STORAGE_URI` points to a
  shared store (see configuration).

## Passwords

- Argon2id hashing, with bcrypt verification for legacy hashes and an automatic
  upgrade on login.
- Minimum length `PASSWORD_MIN_LENGTH` (12) and maximum length
  `PASSWORD_MAX_LENGTH` (128), enforced when a password is set: setup, user
  create and update, registration, and the profile password change. New hashes
  are NFC-normalized; verification remains backward-compatible with existing
  unnormalized hashes.
- A password change or an admin reset revokes every session for that user.
- The hash is never returned in an API response and cannot be written through
  user or profile update routes.

## Route protection

- `api/router.py` attaches `require_authenticated_user` to every route, except
  the ones listed in `api/public_routes.py`.
- `PUBLIC_ROUTES`: login, boot, setup status and create-admin, health, version,
  branding, the short-link redirect, and the root path.
- `SELF_AUTHENTICATED_ROUTES`: refresh and logout (cookie based), and the Bahandi
  integration routes (their own credentials). These must still reject anonymous
  callers. `tests/api/test_anonymous_route_access.py` checks every route.
- Health endpoints return status only. Versions and error text are logged on the
  server.

### Permissions inside handlers

Authentication answers "who". Authorization answers "may they do this".

- Explicit module routes check the relevant role-matrix permission, capability,
  or ownership rule in the router or service. Superusers bypass role-matrix
  checks where the shared RBAC service is used.
- Record-level and workspace scope are enforced by `RowScopeService` and
  module services.
- User create/update schemas do not accept `hashed_password`; password changes
  go through dedicated controlled paths, and only system administrators can
  change administrative user fields.

## Frontend session handling

- The access token is held in memory (`src/lib/auth/index.ts`). Nothing secret is
  written to `localStorage`. Legacy `token`, `refresh_token`, and `user` keys are
  removed on load.
- `localStorage.session_active` is a non-secret hint that a session may exist.
  On reload the app calls `POST /api/auth/refresh` (the cookie is sent
  automatically) and then `GET /api/auth/boot`.
- A 401 on an API call triggers one shared refresh and a retry. If the refresh
  fails, the client signs out and redirects to `/login`.
- Sign-out calls `POST /api/auth/logout`, then clears local state.
- The quick-login shortcuts exist only in development builds (`dev`).

## Configuration

| Variable | Default | Notes |
| --- | --- | --- |
| `SECRET_KEY` | none (required) | At least 32 characters and not the placeholder, or startup fails. |
| `DATABASE_URL` | `postgresql+asyncpg://localhost:5432/oc_hq` | PostgreSQL only. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 15 | |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Also the session lifetime. |
| `REFRESH_TOKEN_COOKIE_NAME` | `refresh_token` | |
| `REFRESH_TOKEN_COOKIE_SECURE` | `true` | Set `false` only for plain-HTTP local development. Browsers ignore `Secure` cookies over plain HTTP, and the test suite sets this to `false`. |
| `REFRESH_TOKEN_COOKIE_SAMESITE` | `lax` | |
| `CORS_ORIGINS` | list in `config.py` | Allowed origins, also used for the refresh and logout origin check. |
| `CORS_ALLOW_LOCALHOST` | `false` | Adds any `localhost` and `127.0.0.1` origin. Development only. |
| `PASSWORD_MIN_LENGTH` | 12 | |
| `PASSWORD_MAX_LENGTH` | 128 | |
| `REGISTRATION_INVITE_EXPIRE_DAYS` | 7 | |
| `EMAIL_VERIFICATION_EXPIRE_HOURS` | 24 | |
| `REGISTRATION_RATE_LIMIT` | `5/minute` | Per client IP. |
| `REGISTRATION_RESEND_COOLDOWN_SECONDS` | 60 | Counted per pending registration. |
| `REGISTRATION_MAX_SENDS` | 5 | Counts send attempts. |
| `REGISTRATION_DATA_RETENTION_DAYS` | 7 | Retention after consumption/expiry before purge. |
| `SMTP_TIMEOUT_SECONDS` | 10 | Bounds SMTP waits. |
| `PUBLIC_APP_URL` | `http://localhost:3000/` in code | Canonical origin for email links; set to the real frontend origin. Production startup warns for localhost/non-HTTPS. Never derive links from `Host`. |
| `LOGIN_MAX_FAILED_ATTEMPTS` | 5 | |
| `LOGIN_LOCKOUT_MINUTES` | 15 | |
| `LOGIN_RATE_LIMIT` | `10/minute` | Per client IP. |
| `RATE_LIMIT_ENABLED` | `true` | The test suite sets this to `false`. |
| `RATE_LIMIT_STORAGE_URI` | `memory://` | Use `redis://...` when running more than one worker. |

Behind a reverse proxy, run uvicorn with proxy headers enabled and trust only
the proxy, so the rate limiter sees the real client IP.

## Migrations

`alembic/versions/b3e9a1c7d2f4_auth_role_codes_and_sessions.py` adds the role
code, removes `SystemManager` (its users move to `administrator` and become
superusers), adds the lockout and password-change columns, and renames
`core_user_sessions.jti` to `refresh_jti`.

Keep the scratch `oc_hq_test` database at the current Alembic head before
running the suite. Do not migrate the live `oc_hq` database without explicit
approval. Apply future schema changes with a new revision; never edit an
applied revision.

## Testing

- The suite runs only against PostgreSQL. Set `TEST_DATABASE_URL` to a database
  whose name ends in `_test`. Every test truncates all tables first.
- Scratch database used so far: `oc_hq_test` (migrated to head).
- Run: `cd backend && TEST_DATABASE_URL=postgresql+asyncpg://localhost:5432/oc_hq_test .venv/bin/python -m pytest -q`
- `tests/api/test_registration.py` covers the invite-only registration flow,
  token rotation, resend throttling, SMTP failure recovery, lifecycle rules,
  race safety, audit metadata, zero-role login/boot, and token redaction.
- `tests/api/test_auth_security.py` covers refresh rejection as a bearer token,
  deactivated users, logout revocation, refresh rotation with reuse detection,
  lockout, password-change revocation, and hash exposure.
- `tests/api/test_permission_snapshots.py` snapshots the role matrix and login
  payloads. Regenerate with `UPDATE_SNAPSHOTS=1` only after reviewing the diff.

## Open items

1. **First-run admin.** `POST /api/setup/create-admin` requires the `SETUP_TOKEN`
   environment value in the `X-Setup-Token` header. Without it the endpoint
   refuses every request. Remove `SETUP_TOKEN` from the environment once the
   first admin exists.
2. **Create path.** Creates need the create permission. The only exception is a
   workspace supervisor in the workspace they are working in, for the workspace
   entities in `WORKSPACE_SUPERVISOR_CREATES`.
3. **Idle timeout and session list.** Add an idle timeout and expose the user's
   sessions in the profile.
4. **Login audit log.** Record sign-in, lockout, and reuse events.
5. **Multi-factor authentication** for administrators.
6. **Shared rate-limit storage** (Redis) for multi-worker deployments.
7. **Status-code consistency.** Some profile and admin endpoints return HTTP 200
   with `status: "error"`. They should return 4xx.
