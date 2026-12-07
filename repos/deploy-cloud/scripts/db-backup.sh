#!/bin/bash
# Backup of the VM's own MySQL (the container of compose/mysql). It runs ON THE VM, as root:
#   - every night, started by the systemd timer app-db-backup.timer (installed by ansible/tasks/localdb.yml);
#   - before a migration, called by ansible/deployer.yml with `pre-migrate`.
#
#   db-backup.sh [daily|pre-migrate]
#
# mysqldump runs INSIDE the container, as root, with the password the container already holds: it never appears on a
# command line. The dump is compressed into /srv/app-mysql/backups/<kind>/<database>-YYYYMMDD-HHMMSS.sql.gz.
# Kept: the last KEEP_DAILY daily backups (7 unless /opt/app-mysql/.env says otherwise) and the last 5 pre-migrate.
# With OFFSITE_BACKUP=1 each complete dump also goes to the environment's backup bucket.
set -euo pipefail
umask 077

KIND="${1:-daily}"
case "$KIND" in daily|pre-migrate) ;; *) echo "usage: db-backup.sh [daily|pre-migrate]" >&2; exit 2 ;; esac

ENV_FILE=/opt/app-mysql/.env
[ -f "$ENV_FILE" ] || { echo "$ENV_FILE missing: has ansible/socle.yml run on this VM?" >&2; exit 1; }
# Only the two names this script needs are read from the file; it is never executed.
DB_NAME="$(sed -n 's/^DB_NAME=//p' "$ENV_FILE" | head -n 1)"
KEEP_DAILY="$(sed -n 's/^KEEP_DAILY=//p' "$ENV_FILE" | head -n 1)"
KEEP_DAILY="${KEEP_DAILY:-7}"
OFFSITE_BACKUP="$(sed -n 's/^OFFSITE_BACKUP=//p' "$ENV_FILE")"
: "${DB_NAME:?DB_NAME missing in $ENV_FILE}"

ROOT=/srv/app-mysql/backups
DIR="$ROOT/$KIND"
METRICS=/var/lib/app-metrics
mkdir -p "$DIR"
# A migration and the timer can start together. Serialize the dump, rotation and upload.
exec 9>"$ROOT/.lock"
flock 9
tmp=$(mktemp "$DIR/.dump.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT
FILE="$DIR/$DB_NAME-$(date -u +%Y%m%d-%H%M%S)-${tmp##*.}.sql.gz"

# One number for the monitoring: when the last run of this kind ended, and whether it worked.
metric() { # metric 0|1
  [ -d "$METRICS" ] || return 0
  printf 'app_db_backup_last_run_success{kind="%s"} %s\napp_db_backup_last_run_timestamp_seconds{kind="%s"} %s\n' \
    "$KIND" "$1" "$KIND" "$(date +%s)" > "$METRICS/db_backup_$KIND.prom.tmp" \
    && chmod 644 "$METRICS/db_backup_$KIND.prom.tmp" && mv "$METRICS/db_backup_$KIND.prom.tmp" "$METRICS/db_backup_$KIND.prom"
}
fail() { echo "ERROR: $1" >&2; metric 0 || true; exit 1; }
[[ "$KEEP_DAILY" =~ ^[1-9][0-9]*$ ]] || fail "invalid KEEP_DAILY"

docker inspect app-mysql-mysql-1 >/dev/null 2>&1 || fail "the container app-mysql-mysql-1 does not exist"

# --single-transaction: a consistent copy without blocking the site. The dump is written under a temporary name and
# renamed only when it is complete: a file with the final name is always a whole backup.
docker exec app-mysql-mysql-1 sh -c \
  'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump -uroot --single-transaction --routines --triggers "$MYSQL_DATABASE"' \
  | gzip > "$tmp" || fail "mysqldump or gzip failed"
gzip -t "$tmp" || fail "the dump is not a valid gzip file"
gzip -dc "$tmp" | tail -n 1 | grep -q '^-- Dump completed' || fail "the dump is incomplete"
mv "$tmp" "$FILE"
echo "Local backup written: $FILE"

# Rotation: the oldest files beyond the number kept are removed.
keep="$KEEP_DAILY"
[ "$KIND" = pre-migrate ] && keep=5
ls -1t "$DIR"/*.sql.gz 2>/dev/null | tail -n +"$((keep + 1))" | while IFS= read -r old; do rm -f "$old"; done

case "${OFFSITE_BACKUP:-0}" in
  0) echo "Local backup only. Configure the environment's backup File variable for off-VM recovery." ;;
  1) python3 /usr/local/lib/app-lab/offsite-backup.py /etc/app-lab/backup.env upload "$DB_NAME" "$FILE" \
       || fail "off-VM backup failed; local dump retained at $FILE" ;;
  *) fail "invalid OFFSITE_BACKUP setting" ;;
esac
metric 1 || true
echo "backup written: $FILE ($(du -h "$FILE" | cut -f1)); kept: the last $keep of kind $KIND"
