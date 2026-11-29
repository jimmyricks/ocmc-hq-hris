#!/bin/sh
set -eu

: "${BACKUP_RETENTION_DAYS:=30}"
: "${BACKUP_DIR:=/backups}"
mkdir -p "$BACKUP_DIR"

while ! pg_isready -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -d "$PGDATABASE"; do
  sleep 5
done

while true; do
  timestamp=$(date -u '+%Y%m%dT%H%M%SZ')
  archive="$BACKUP_DIR/${PGDATABASE}-${timestamp}.dump"
  pg_dump --format=custom --no-owner --no-privileges --file="$archive"
  find "$BACKUP_DIR" -type f -name "${PGDATABASE}-*.dump" \
    -mtime "+$BACKUP_RETENTION_DAYS" -delete
  sleep 86400
done
