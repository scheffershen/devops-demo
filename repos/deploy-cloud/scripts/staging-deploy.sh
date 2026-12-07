#!/bin/sh
# Job `deploy:staging`: pulls the pair, migrates the database, restarts what changed, then checks the result.
# FRONT_TAG / BACK_TAG come from the dotenv report of `prepare`.
# The job runs on the lab's runner, the stack on the staging VM (created and prepared by the job infra:staging):
# every `docker` command below travels over SSH
# (DOCKER_HOST) and is executed by the staging VM's own Docker.
set -eu
. scripts/lib.sh

: "${FRONT_TAG:?FRONT_TAG missing (job prepare)}" "${BACK_TAG:?BACK_TAG missing (job prepare)}"
: "${STAGING_DB_PASSWORD:?variable STAGING_DB_PASSWORD missing}"
export FRONT_TAG BACK_TAG REGISTRY
# Staging's own database: the MySQL container of the staging VM, started by the job infra:staging.
export DB_NAME="$STAGING_DB_NAME" DB_PASSWORD="$STAGING_DB_PASSWORD"
# Staging's own bucket and key in the Object Storage; the secret key is the variable STAGING_S3_SECRET.
: "${STAGING_S3_SECRET:?variable STAGING_S3_SECRET missing}"
export S3_ENDPOINT S3_REGION S3_BUCKET="$STAGING_S3_BUCKET" S3_ACCESS_KEY="$STAGING_S3_ACCESS_KEY" S3_SECRET_KEY="$STAGING_S3_SECRET"
COMPOSE="docker compose -p app-staging -f compose/staging/compose.yml"

# From here on, `docker` means the Docker of the staging VM.
deploy_ssh_setup
export DOCKER_HOST="ssh://deploy@$STAGING_VM_IP"
docker version --format 'staging VM: Docker {{.Server.Version}}' \
  || { echo "the staging VM $STAGING_VM_IP does not answer over SSH as deploy, or deploy cannot use Docker there: is the job infra:staging green?" >&2; exit 1; }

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
$COMPOSE up -d --remove-orphans --wait --wait-timeout 120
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
    echo "If the containers below are healthy, look at the gateway: its route for $STAGING_HOST must lead to $STAGING_VM_IP:3000." >&2
    $COMPOSE logs --tail=30 >&2 || true
    exit 1
  fi
  sleep 2
done
echo "$body"
ssh "deploy@$STAGING_VM_IP" sudo /usr/local/sbin/app-lab-check-gateway app-staging 1 "$STAGING_VM_IP"
# Asked to the back itself, inside its container: 200 only if it reaches its database, the schema is migrated,
# and its key opens its bucket.
$COMPOSE exec -T back wget -qO- 'http://127.0.0.1/api/v1/health?db=1&storage=1' \
  || { echo "the back does not reach its database or its bucket" >&2; exit 1; }
echo
echo "staging serves front:$FRONT_TAG back:$BACK_TAG with its database and its bucket on https://$STAGING_HOST"
