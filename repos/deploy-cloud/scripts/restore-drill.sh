#!/bin/bash
# Run on a recovery workstation with independent S3 read credentials.
set -euo pipefail
umask 077
if [ "$#" != 3 ] || [[ "$1" != s3://*/*.sql.gz.age || -z "$3" ]]; then
  echo "Usage: restore-drill.sh s3://bucket/path/dump.sql.gz.age /path/to/age-identity 'known document title'" >&2
  exit 2
fi
: "${BACKUP_S3_ENDPOINT:?Set the backup bucket HTTPS endpoint}"
: "${AWS_DEFAULT_REGION:?Set the backup bucket region}"
[[ "$BACKUP_S3_ENDPOINT" == https://* ]] || { echo "HTTPS endpoint required" >&2; exit 2; }
work=$(mktemp -d)
cid=
cleanup() {
  if [ -n "$cid" ]; then docker rm -fv "$cid" >/dev/null; fi
  rm -f "$work/copy.age" "$work/dump.gz"
  rmdir "$work"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
aws --endpoint-url "$BACKUP_S3_ENDPOINT" s3 cp --only-show-errors "$1" "$work/copy.age"
age --decrypt -i "$2" -o "$work/dump.gz" "$work/copy.age"
gzip -t "$work/dump.gz"

# Only the returned ID is used; MySQL has a fresh anonymous volume and no network.
cid=$(docker run -d --network none -e MYSQL_ALLOW_EMPTY_PASSWORD=yes -e MYSQL_DATABASE=drill mysql:8.4.13)
mysql=(docker exec "$cid" mysql -uroot --batch --skip-column-names drill)
for ((attempt=0; attempt<90; attempt++)); do
  # The entrypoint's temporary initialization server has no TCP listener.
  if "${mysql[@]}" --protocol=TCP -h127.0.0.1 -e 'SELECT 1' >/dev/null 2>&1; then break; fi
  sleep 1
done
"${mysql[@]}" --protocol=TCP -h127.0.0.1 -e 'SELECT 1' >/dev/null
gzip -dc "$work/dump.gz" | docker exec -i "$cid" mysql -uroot drill
# Encode the operator's title as data, including any quotes and non-ASCII characters.
title_hex=$(printf '%s' "$3" | od -An -v -tx1 | tr -d ' \n')
count=$("${mysql[@]}" -e "SELECT COUNT(*) FROM documents WHERE BINARY title = UNHEX('$title_hex')")
[[ "$count" == 1 ]] || { echo "Expected exactly one matching document; found $count" >&2; exit 1; }
echo "Restore drill passed: recovered the expected document in disposable MySQL."
