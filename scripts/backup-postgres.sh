#!/bin/sh
set -eu

: "${PGHOST:?Set PGHOST}"
: "${PGDATABASE:?Set PGDATABASE}"
: "${PGUSER:?Set PGUSER}"
: "${PGPASSWORD:?Set PGPASSWORD}"
: "${BACKUP_DIR:?Set BACKUP_DIR}"

umask 077
mkdir -p "$BACKUP_DIR"
timestamp=$(date -u '+%Y%m%dT%H%M%SZ')
archive=${BACKUP_FILE:-"$BACKUP_DIR/${PGDATABASE}-${timestamp}.dump"}
pg_dump --format=custom --no-owner --no-privileges --file="$archive"
printf 'Created %s\n' "$archive"
