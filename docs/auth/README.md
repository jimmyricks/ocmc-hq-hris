---
date_created: 2026-12-07
date_modified: 2026-12-07
title: Authentication and Authorization
description: Sessions, tokens, roles, login protection, and route protection
---

# Authentication and authorization

This document describes how users sign in, how sessions and tokens work, how
roles are modeled, and what is still open. It is the reference for the next
phase of the backend migration (see `docs/migration/`).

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
  `employee`, `technician`, `viewer`). Display names can change without touching
  code or stored rules. The retired `SystemManager` role is removed.

## Roles

| Code | Display name | Notes |
| --- | --- | --- |
| `administrator` | Administrator | Superuser. Holding this role makes a user a superuser. |
| `project_manager` | Project Manager | Workspace supervisor. |
| `hr` | HR | Global directory and payroll operations. |
| `employee` | Employee | Workspace member. |
| `technician` | Technician | Operational CRUD, no administration. |
| `viewer` | Viewer | Read-only. |

- `core_roles.code` is the stable identifier used in code and in the permission
  map (`app/core/permissions.py`). `core_roles.name` is the display label.
- Codes are derived from the name when a role is created through the API or the
  entity endpoint (`role_code_from_name`). The code never changes after
  creation.
- `Administrator` is protected: it cannot be renamed, edited, or deleted through
  the admin API.
- A user is a superuser if `is_superuser` is set **or** they hold the
  `administrator` role (`build_current_user` in `app/core/security.py`).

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
- Minimum length `PASSWORD_MIN_LENGTH` (12), enforced when a password is set:
  setup, user create and update, and the profile password change.
- A password change or an admin reset revokes every session for that user.
- The hash is never returned by the generic entity API (`record_to_dict`
  excludes it) and cannot be written through it.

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

- Generic entity routes check the entity permission from the role matrix
  (`rbac.check_permission`). Superusers bypass it.
- Record-level scope is enforced by `RowScopeService`.
- Generic entity **updates** no longer skip the permission check for workspace
  entities.
- Generic `user` writes: `hashed_password` is dropped, and only system
  administrators can change `is_superuser`.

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
`core_user_sessions.jti` to `refresh_jti`. The migration has been applied and
reversed on the scratch database `oc_hq_test`.

The live `oc_hq` database is not migrated. Its `alembic_version` still points
at a deleted revision, and it has schema drift (see
`docs/migration/phase0-findings.md`). Stamp and migrate it deliberately.

## Testing

- The suite runs only against PostgreSQL. Set `TEST_DATABASE_URL` to a database
  whose name ends in `_test`. Every test truncates all tables first.
- Scratch database used so far: `oc_hq_test` (migrated to head).
- Run: `cd backend && TEST_DATABASE_URL=postgresql+asyncpg://localhost:5432/oc_hq_test .venv/bin/python -m pytest -q`
- `tests/api/test_auth_security.py` covers refresh rejection as a bearer token,
  deactivated users, logout revocation, refresh rotation with reuse detection,
  lockout, password-change revocation, and hash exposure.
- `tests/api/test_permission_snapshots.py` snapshots the role matrix and login
  payloads. Regenerate with `UPDATE_SNAPSHOTS=1` only after reviewing the diff.

## Open items (next phase)

1. **Dead code.** These files still import `jose` and are unused:
   `app/infrastructure/auth/jwt_service.py`,
   `app/infrastructure/auth/password_service.py`,
   `app/application/services/auth/auth_service.py`, and
   `app/infrastructure/database/repositories/auth_repository_old.py`. Delete them
   once confirmed. The stray `backend/test_confirm_receipt.py` also needs a
   decision. `pytest.ini` already excludes it from the suite.
2. **First-run admin.** `POST /api/setup/create-admin` requires the `SETUP_TOKEN`
   environment value in the `X-Setup-Token` header. Without it the endpoint
   refuses every request. Remove `SETUP_TOKEN` from the environment once the
   first admin exists.
3. **Create path.** Creates need the create permission. The only exception is a
   workspace supervisor in the workspace they are working in, for the workspace
   entities in `WORKSPACE_SUPERVISOR_CREATES`.
4. **Entity actions.** `entity_actions.py` skips the permission check for
   workspace entities in the same way the update path did. Review each action.
5. **Idle timeout and session list.** Add an idle timeout and expose the user's
   sessions in the profile.
6. **Login audit log.** Record sign-in, lockout, and reuse events.
7. **Multi-factor authentication** for administrators.
8. **Shared rate-limit storage** (Redis) for multi-worker deployments.
9. **Status-code consistency.** Some profile and admin endpoints return HTTP 200
   with `status: "error"`. They should return 4xx.
10. **Live database.** Stamp, migrate, and verify drift on `oc_hq`.
