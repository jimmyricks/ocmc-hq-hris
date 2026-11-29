#!/bin/sh
set -eu

timestamp=$(date -u '+%Y%m%dT%H%M%SZ')
archive="$BACKUP_DIR/${PGDATABASE}-${timestamp}.dump"
target="ocmc_restore_test_${timestamp}"
backup_once=${BACKUP_ONCE_SCRIPT:-/usr/local/bin/backup-once.sh}
restore_disposable=${RESTORE_SCRIPT:-/usr/local/bin/restore-disposable-postgres.sh}

BACKUP_FILE="$archive" /bin/sh "$backup_once"
/bin/sh "$restore_disposable" "$archive" "$target"
pg_restore --list "$archive" >/dev/null
psql --host "$PGHOST" --port "$PGPORT" --username "$PGUSER" --dbname "$target" \
  --command 'SELECT version_num FROM alembic_version'
printf 'Backup and restore smoke passed for %s.\n' "$target"
