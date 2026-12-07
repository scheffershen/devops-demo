#!/bin/sh
# Job `deploy:staging`: pulls the pair, migrates the database, restarts what changed, then checks the result.
# FRONT_TAG / BACK_TAG come from the dotenv report of `prepare`.
set -eu
. scripts/lib.sh

: "${FRONT_TAG:?FRONT_TAG missing (job prepare)}" "${BACK_TAG:?BACK_TAG missing (job prepare)}"
: "${STAGING_DB_PASSWORD:?variable STAGING_DB_PASSWORD missing}"
export FRONT_TAG BACK_TAG
# Staging's own database and user on the shared MySQL: created by the job storage:staging.
export DB_NAME="$STAGING_DB_NAME" DB_PASSWORD="$STAGING_DB_PASSWORD"
# Staging's own bucket and key: created by the job storage:staging, whose secret is the variable STAGING_S3_SECRET.
: "${STAGING_S3_SECRET:?variable STAGING_S3_SECRET missing}"
export S3_ENDPOINT S3_BUCKET="$STAGING_S3_BUCKET" S3_ACCESS_KEY="$STAGING_S3_USER" S3_SECRET_KEY="$STAGING_S3_SECRET"
COMPOSE="docker compose -p app-staging -f compose/staging/compose.yml"
# The front joins the gateway's network: without it, nothing can reach staging.
docker network inspect "$GATEWAY_NETWORK" >/dev/null 2>&1 \
  || { echo "Docker network $GATEWAY_NETWORK missing: the job gateway:apply creates it" >&2; exit 1; }
# The back joins the storage's network: without it, it cannot reach its bucket.
docker network inspect app-s3 >/dev/null 2>&1 \
  || { echo "Docker network app-s3 missing: it is created with the storage (docker compose up -d minio, in devops-lab)" >&2; exit 1; }
# The back joins the database's network: without it, it cannot reach the shared MySQL.
docker network inspect "$DB_NETWORK" >/dev/null 2>&1 \
  || { echo "Docker network $DB_NETWORK missing: it is created with the database (docker compose up -d mysql, in devops-lab)" >&2; exit 1; }

title "1/4 pull"
registry_login
$COMPOSE pull

# The migrations run in a throwaway container of the NEW back image, while the old containers still serve the site.
# If one fails, the job stops here: nothing has been restarted, staging keeps its current version.
title "2/4 migrations"
$COMPOSE run --rm --no-deps back sh -c \
  'if [ -f bin/migrate.php ]; then php bin/migrate.php; else echo "this back image has no migrations"; fi'

# Only containers whose image or settings changed are recreated; the others keep running.
title "3/4 start"
$COMPOSE up -d --remove-orphans
$COMPOSE ps

# Asked through the gateway, over HTTPS, under the public name: the whole path a visitor takes.
title "4/4 check"
i=0
until body="$(site_get "$STAGING_HOST" /versions 2>/dev/null)" \
  && printf '%s' "$body" | grep -q "\"front\":\"$FRONT_TAG\"" \
  && printf '%s' "$body" | grep -q "\"back\":\"$BACK_TAG\""; do
  i=$((i + 1))
  if [ "$i" -ge 30 ]; then
    echo "https://$STAGING_HOST does not serve front:$FRONT_TAG back:$BACK_TAG after 60s. Last answer: ${body:-none} (status $(site_code "$STAGING_HOST" /versions))" >&2
    $COMPOSE logs --tail=30 >&2 || true
    docker logs --tail 10 "$GATEWAY_NAME" >&2 || true
    exit 1
  fi
  sleep 2
done
echo "$body"
# Asked to the back itself, inside its container: 200 only if it reaches its database, the schema is migrated,
# and its key opens its bucket.
$COMPOSE exec -T back wget -qO- 'http://127.0.0.1/api/v1/health?db=1&storage=1' \
  || { echo "the back does not reach its database or its bucket" >&2; exit 1; }
echo
echo "staging serves front:$FRONT_TAG back:$BACK_TAG with its database and its bucket on https://$STAGING_HOST"
