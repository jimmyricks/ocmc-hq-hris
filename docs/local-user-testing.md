---
date_created: 2026-11-29
date_modified: 2026-12-10
title: Local User-Testing Environment
description: Docker-based isolated PostgreSQL environment for local user testing
---

# Local User-Testing Environment

The Compose stack uses a new PostgreSQL volume and does not read, migrate, or
overwrite the repository's SQLite files. It serves the app through Caddy at
`http://localhost:8080`; PostgreSQL is bound to loopback only.

## Start

```sh
./scripts/setup-local-env.sh
docker compose up --build -d
```

The setup script creates a random local database password only when the root
`.env` file does not already exist. It never replaces an existing `.env`.
Compose bootstraps the current SQLAlchemy metadata only on a truly blank
database, then stamps the current Alembic head. The repository's migration
chain starts from an existing core schema and cannot upgrade a blank database
directly. Versioned databases run `alembic upgrade head`; non-empty unversioned
databases fail closed. Complete the normal first-admin setup flow, then create
or import local tester accounts.

The optional Sentry integrations remain disabled until `SENTRY_DSN` and
`PUBLIC_SENTRY_DSN` are configured. Do not put a production DSN in a shared
local test environment.

## PostgreSQL and Backups

The `postgres` service owns the isolated `postgres-data` volume. A separate
`backup` service writes compressed `pg_dump` archives to
`backups/postgres/` immediately at startup and every 24 hours, retaining 30
days by default. Change `BACKUP_RETENTION_DAYS` in the ignored root `.env` to
adjust retention.

Create an additional backup on demand:

```sh
docker compose exec backup /bin/sh /usr/local/bin/backup-once.sh
```

Restore is intentionally restricted to a new database whose name starts with
`ocmc_restore_test_`; it never drops or replaces an existing database:

```sh
docker compose exec backup /bin/sh \
  /usr/local/bin/restore-disposable-postgres.sh \
  /backups/oc_hq-YYYYMMDDTHHMMSSZ.dump \
  ocmc_restore_test_restore1
```

Keep backup archives out of source control and verify a restore periodically
using only a disposable target.

## Browser Tests

The `e2e` Compose profile uses a separate PostgreSQL service backed by container
`tmpfs`, so its data is not stored in the local user-testing database volume.
It creates non-superuser accounts `e2e.employee`, `e2e.hr`, and
`e2e.manager` (plus `e2e.admin`) with the disposable password
`test-only-change-me`. Override it with `E2E_TEST_PASSWORD` for a local run.
Start that API before running Playwright:

```sh
docker compose --profile e2e up --build -d \
  test-postgres backend-test backup-test
docker compose exec backup-test \
  /bin/sh /usr/local/bin/backup-restore-smoke.sh
cd frontend
PLAYWRIGHT_BASE_URL=http://127.0.0.1:5174 \
API_URL=http://localhost:8006 \
E2E_TASK_ASSIGNMENT_ID=e2e-assignment \
pnpm test:e2e
```

The test API seed creates an assigned text task with ID `e2e-assignment`.
Tests must never target the main `postgres` service or invoke a real payment
action.
The test service binds to loopback port `8006`; the standard app remains at
`http://localhost:8080`.

## HTTPS Deployment Note

Local Caddy uses plain HTTP for `localhost`. For a non-local deployment, serve
a real hostname through Caddy's automatic HTTPS, set
`REFRESH_TOKEN_COOKIE_SECURE=true`, use a deliberate SameSite policy, and keep
frontend/API traffic same-origin. Never expose the local Compose credentials
or test volumes on a public network.
