#!/bin/sh
# Helpers shared by the scripts. Source it: . scripts/lib.sh

REGISTRY="${REGISTRY:-localhost:5050}"
REGISTRY_GROUP="${REGISTRY_GROUP:-app-lab}"

# yaml_get FILE KEY : value of a flat `key: value` line (quotes and trailing comment removed), empty if absent.
yaml_get() {
  sed -n "s/^$2:[[:space:]]*//p" "$1" | head -n 1 | sed -e 's/[[:space:]]*#.*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'\$/\1/"
}

# title TEXT : a visible step title in the job log (the last one before an error names the step that broke).
title() {
  printf '\n===== %s =====\n' "$1"
}

# registry_login : logs in with the read-only deploy token, credentials kept in the job folder only.
registry_login() {
  : "${REGISTRY_PULL_USER:?variable REGISTRY_PULL_USER missing}"
  : "${REGISTRY_PULL_TOKEN:?variable REGISTRY_PULL_TOKEN missing}"
  export DOCKER_CONFIG="${CI_PROJECT_DIR:-$PWD}/.docker-config"
  mkdir -p "$DOCKER_CONFIG"
  printf '%s' "$REGISTRY_PULL_TOKEN" | docker login -u "$REGISTRY_PULL_USER" --password-stdin "$REGISTRY" >/dev/null 2>&1 \
    || { echo "registry login refused for $REGISTRY" >&2; return 1; }
}

# ── Gateway: the HAProxy container in front of every site and every lab VM ────────────────
GATEWAY_NAME=app-gateway
GATEWAY_IMAGE="${GATEWAY_IMAGE:-haproxy:3.0-alpine}"
GATEWAY_NETWORK=app-edge
GATEWAY_VOLUME=app-gateway-conf
GATEWAY_CONF=/usr/local/etc/haproxy
GATEWAY_STATS_PORT=8404
# The most copies of one site's front the gateway can spread requests over (servers front1 … front8).
GATEWAY_SLOTS=8
STAGING_HOST="${STAGING_HOST:-staging.localhost}"

# labs : the lab identifiers, one per line (the folders under clients/ that hold an instance.yml).
labs() {
  for d in clients/*/; do
    [ -f "$d/instance.yml" ] && basename "$d"
  done
  return 0
}

# site_get HOST PATH : body of https://HOST/PATH asked through the gateway, like a visitor would. Fails on 4xx/5xx.
# The certificate is checked against the lab's authority. The job container has no DNS for these names: --resolve
# says where the gateway is; in a real project a DNS record does that.
site_get() {
  : "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"
  curl -fsS --max-time 15 --cacert "$GATEWAY_CA_CERT" --resolve "$1:443:127.0.0.1" "https://$1$2"
}

# site_code HOST PATH : only the HTTP status of the same request (000 when nothing answers).
site_code() {
  : "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"
  curl -s -o /dev/null -w '%{http_code}' --max-time 15 --cacert "$GATEWAY_CA_CERT" --resolve "$1:443:127.0.0.1" "https://$1$2" || true
}

# ── S3 storage: one bucket and one key per environment, built by Terraform (terraform/modules/storage) ──
# The backs reach the storage by this address, on the private network app-s3.
S3_ENDPOINT="${S3_ENDPOINT:-http://s3:9000}"
# The same server as seen from the pipeline's jobs (they run on the PC's network).
S3_ADMIN_ENDPOINT="${S3_ADMIN_ENDPOINT:-http://127.0.0.1:9000}"
STAGING_S3_BUCKET=app-staging-media
STAGING_S3_USER=app-staging

# s3_status USER SECRET BUCKET : HTTP status of "list this bucket" asked with that key (200 = allowed, 403 = refused).
s3_status() {
  curl -s -o /dev/null -w '%{http_code}' --max-time 15 --aws-sigv4 "aws:amz:us-east-1:s3" --user "$1:$2" "$S3_ADMIN_ENDPOINT/$3/"
}

# ── Database: one shared MySQL (applab-mysql, devops-lab/compose.yml), one database and one user per environment ──
# The backs reach it by this name, on the private network app-db; Terraform reaches it from the pipeline's jobs.
DB_HOST=mysql
DB_NETWORK=app-db
DB_IMAGE=mysql:8.4.13
STAGING_DB_NAME=app_staging

# db_name LAB : the name of a lab's database, which is also its user's name: demo -> app_demo (a dash becomes "_").
db_name() {
  printf 'app_%s' "$1" | tr '-' '_'
}

# db_status USER PASSWORD DATABASE : "ok" when that user can open that database, "refused" otherwise.
# The password travels in the environment of the client container, never on its command line.
db_status() {
  if MYSQL_PWD="$2" docker run --rm --network "$DB_NETWORK" -e MYSQL_PWD "$DB_IMAGE" \
    mysql -h "$DB_HOST" -u "$1" -e 'SELECT 1' "$3" >/dev/null 2>&1; then echo ok; else echo refused; fi
}

# s3_keys USER SECRET BUCKET : the object keys under documents/ in that bucket, one per line (empty when there is none).
s3_keys() {
  curl -s --max-time 15 --aws-sigv4 "aws:amz:us-east-1:s3" --user "$1:$2" "$S3_ADMIN_ENDPOINT/$3/?list-type=2&prefix=documents/" | grep -o '<Key>[^<]*</Key>' | sed 's/<[^>]*>//g'
}
