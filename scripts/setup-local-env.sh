#!/bin/sh
set -eu

if [ -e .env ]; then
  echo ".env already exists; leaving it untouched."
  exit 0
fi

password=$(openssl rand -hex 24)
umask 077
cat > .env <<EOF
POSTGRES_DB=oc_hq
POSTGRES_USER=ocmc
POSTGRES_PASSWORD=$password
E2E_POSTGRES_DB=oc_hq_test
BACKUP_RETENTION_DAYS=30
SENTRY_DSN=
PUBLIC_SENTRY_DSN=
SENTRY_ENVIRONMENT=local
EOF
echo "Created local .env with a random PostgreSQL password."
