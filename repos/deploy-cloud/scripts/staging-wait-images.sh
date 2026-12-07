#!/bin/sh
# Job `prepare`: reads the pair of staging.yml and waits until both images exist in the registry.
# Needed because `staging:bump` commits here as soon as ONE image is pushed: the other may still be building.
# Output: tags.env (dotenv report), which GitLab turns into the variables FRONT_TAG / BACK_TAG of the next jobs
# (and STAGING_HOST, for the link of the environment `staging`).
set -eu
. scripts/lib.sh

FRONT_TAG="$(yaml_get staging.yml front)"
BACK_TAG="$(yaml_get staging.yml back)"
: "${FRONT_TAG:?staging.yml: front missing}" "${BACK_TAG:?staging.yml: back missing}"
echo "staging.yml asks for front:$FRONT_TAG back:$BACK_TAG"

registry_login

WAIT_MAX="${WAIT_MAX_SECONDS:-600}"
waited=0
for image in "front:$FRONT_TAG" "back:$BACK_TAG"; do
  ref="$REGISTRY/$REGISTRY_GROUP/$image"
  until docker manifest inspect --insecure "$ref" >/dev/null 2>&1; do
    if [ "$waited" -ge "$WAIT_MAX" ]; then
      echo "image $ref still missing after ${WAIT_MAX}s: is its image:build job green?" >&2
      exit 1
    fi
    echo "waiting for $ref (${waited}s)"
    sleep 15
    waited=$((waited + 15))
  done
  echo "found $ref"
done

printf 'FRONT_TAG=%s\nBACK_TAG=%s\nSTAGING_HOST=%s\n' "$FRONT_TAG" "$BACK_TAG" "$STAGING_HOST" > tags.env
cat tags.env
