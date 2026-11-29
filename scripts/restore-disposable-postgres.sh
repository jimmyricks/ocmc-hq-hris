#!/bin/sh
set -eu

archive=${1:?Usage: restore-disposable-postgres.sh BACKUP target_database}
target=${2:?Usage: restore-disposable-postgres.sh BACKUP target_database}

case "$target" in
  ocmc_restore_test_*) ;;
  *) echo "Target must start with ocmc_restore_test_." >&2; exit 2 ;;
esac
test -r "$archive" || { echo "Backup archive is not readable: $archive" >&2; exit 2; }
: "${PGHOST:?Set PGHOST}"
: "${PGPORT:=5432}"
: "${PGUSER:?Set PGUSER}"
: "${PGPASSWORD:?Set PGPASSWORD}"

createdb --host "$PGHOST" --port "$PGPORT" --username "$PGUSER" "$target"
pg_restore --host "$PGHOST" --port "$PGPORT" --username "$PGUSER" --dbname "$target" \
  --no-owner --no-privileges --exit-on-error "$archive"
printf 'Restored into new disposable database %s (no existing DB was overwritten).\n' "$target"
