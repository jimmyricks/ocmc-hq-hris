---
date_created: 2026-12-10
date_modified: 2026-12-10
title: Production Deployment
description: Isolated Docker deployment and GitHub Actions release process for OC HQ
---

# Production Deployment

The production stack uses PostgreSQL 18 and the Compose project
`ocmc-hq-hris-prod`, a private Compose network, named data volumes, and a single
loopback-published port:
`127.0.0.1:4180`. PostgreSQL and the API are not published on host ports. This
keeps the stack separate from Bahandi Entertainment (`127.0.0.1:4176`) and from
the repository's local development Compose stack.

The local development and production Compose stacks now both use PostgreSQL
18, but keep their volumes separate. If a development volume was initialized
with PostgreSQL 16, migrate or recreate that local database before using it
with PostgreSQL 18; major-version data directories are not directly
interchangeable.

## Initial server setup

The host needs Docker Compose, Nginx, and GitHub SSH access for
`git@github.com:jimmyricks/ocmc-hq-hris.git`. Clone the repository to
`/srv/www/ocmc-hq-hris`, then create the ignored production environment file:

```sh
cd /srv/www/ocmc-hq-hris
cp .env.production.example .env.production
chmod 600 .env.production
```

Replace every placeholder in `.env.production`. Generate independent values
for `POSTGRES_PASSWORD` and `SECRET_KEY`, for example with
`openssl rand -hex 32`. Keep the database password URL-safe because it is used
in the SQLAlchemy connection URL. Set `PUBLIC_APP_URL` and `CORS_ORIGINS` to the
actual HTTPS hostname before starting the public site.

Start or update the stack:

```sh
docker compose --project-name ocmc-hq-hris-prod \
  --env-file .env.production \
  -f docker-compose.prod.yml up -d --build
```

The app applies Alembic migrations during backend startup. PostgreSQL data,
uploads, and database backup archives live in separate Docker named volumes.
The backup service runs the repository's scheduled PostgreSQL backup scripts;
periodically copy backup archives off-host and test restores.

## Nginx hostname

Nginx has a separate vhost for both names. Until a certificate is issued, it
serves only ACME HTTP-01 challenge files and returns `503` for other requests,
so the HRIS app is not served over plaintext HTTP. Once public DNS resolvers
consistently return this server's IP, issue and install the certificate:

```sh
certbot --nginx --non-interactive --agree-tos \
  --register-unsafely-without-email --redirect \
  -d oneearthmusicfestival.com -d www.oneearthmusicfestival.com
```

The HTTPS vhost should proxy to `http://127.0.0.1:4180`. Use the apex hostname
as `PUBLIC_APP_URL`; both names are allowed in `CORS_ORIGINS`. Do not reuse the
Bahandi server name.

## GitHub Actions deployment

`.github/workflows/ci-cd.yml` runs the backend test suite, frontend checks/build,
and production Docker build on pull requests and pushes to `main`. A push to
`main` deploys only when these repository values are configured:

| Repository variable | Value / purpose |
| --- | --- |
| `DEPLOY_HOST` | `167.172.82.182` |
| `DEPLOY_USER` | `root` on this host; use a dedicated account if provisioned |
| `DEPLOY_PORT` | `22` |
| `DEPLOY_KNOWN_HOSTS` | Verified SSH host-key entry for `167.172.82.182` |

Add `DEPLOY_SSH_KEY` as a repository secret. It must contain the private key
whose public key is authorized for `DEPLOY_USER`. Prefer a dedicated deployment
account over root; the current root-owned checkout and mode-`600`
`.env.production` require root access unless their permissions are deliberately
reconfigured.

The workflow updates the server clone with fast-forward-only Git and runs
`docker compose up -d --build` for the production project. Provision
`.env.production` on the server before enabling deployment. The action does not
create or replace that file.
