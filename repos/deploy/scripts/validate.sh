#!/bin/sh
# Checks made without touching any server, run on every merge request and every push: no secret needed.
# A red `validate` blocks the merge (GitLab's "Pipelines must succeed", turned on by devops-lab/bootstrap.py),
# so a typo never reaches a server.
set -eu
. scripts/lib.sh

errors=0
fail() { echo "ERROR: $1" >&2; errors=$((errors + 1)); }
# result NAME BEFORE [DETAIL] : "NAME ok", or how many errors NAME added since the counter was BEFORE.
result() {
  if [ "$errors" -eq "$2" ]; then echo "$1 ok${3:+ ($3)}"; else echo "$1: $((errors - $2)) error(s)"; fi
}
tag_ok() { printf '%s' "$1" | grep -Eq '^(sha-[0-9a-f]{8}|v[0-9]+\.[0-9]+\.[0-9]+)$'; }

title "staging.yml"
for c in front back; do
  t="$(yaml_get staging.yml "$c")"
  [ -n "$t" ] || { fail "staging.yml: line '$c:' missing"; continue; }
  tag_ok "$t" || fail "staging.yml: $c: '$t' is not sha-<8 hex> or vX.Y.Z (never latest)"
  echo "$c: $t"
done

title "releases"
for f in releases/*.yml; do
  before=$errors
  for c in front back; do
    t="$(yaml_get "$f" "$c")"
    tag_ok "$t" || fail "$f: $c: '$t' is not a valid tag"
  done
  result "$f" "$before"
done

# Two sites with the same name, or two VMs behind the same port, would hide each other on the gateway.
host_ok() { printf '%s' "$1" | grep -Eq '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$'; }
seen_hosts=" $STAGING_HOST "
seen_ports=" 80 443 $GATEWAY_STATS_PORT "
seen_buckets=" $STAGING_S3_BUCKET "
host_ok "$STAGING_HOST" || fail "STAGING_HOST '$STAGING_HOST' is not a host name"

title "clients"
for d in clients/*/; do
  lab="$(basename "$d")"
  before=$errors
  f="$d/instance.yml"
  [ -f "$f" ] || { fail "$lab: instance.yml missing"; continue; }
  for k in name release vm_template ssh_port host bucket; do
    [ -n "$(yaml_get "$f" "$k")" ] || fail "$lab: key '$k' missing in instance.yml"
  done
  rel="$(yaml_get "$f" release)"
  [ -f "releases/$rel.yml" ] || fail "$lab: release '$rel' has no file releases/$rel.yml"
  host="$(yaml_get "$f" host)"
  port="$(yaml_get "$f" ssh_port)"
  host_ok "$host" || fail "$lab: host '$host' is not a host name (lower case letters, digits, dashes, dots)"
  case "$seen_hosts" in *" $host "*) fail "$lab: host '$host' is already used by another site" ;; esac
  seen_hosts="$seen_hosts$host "
  if printf '%s' "$port" | grep -Eq '^[0-9]+$' && [ "$port" -ge 1024 ] && [ "$port" -le 65535 ]; then
    case "$seen_ports" in *" $port "*) fail "$lab: ssh_port $port is already used on the gateway" ;; esac
  else
    fail "$lab: ssh_port '$port' is not a port between 1024 and 65535"
  fi
  seen_ports="$seen_ports$port "
  bucket="$(yaml_get "$f" bucket)"
  printf '%s' "$bucket" | grep -Eq '^[a-z0-9][a-z0-9.-]{2,62}$' || fail "$lab: bucket '$bucket' is not a valid S3 bucket name"
  case "$seen_buckets" in *" $bucket "*) fail "$lab: bucket '$bucket' is already used by another environment" ;; esac
  seen_buckets="$seen_buckets$bucket "
  # Copies of the front and of the back: optional, 1 by default; autoscale.py stays between replicas and max_replicas.
  # The gateway has $GATEWAY_SLOTS slots per site, so a lab never runs more copies of its front than that.
  replicas="$(yaml_get "$f" replicas)"; replicas="${replicas:-1}"
  max="$(yaml_get "$f" max_replicas)"; max="${max:-$replicas}"
  if printf '%s %s' "$replicas" "$max" | grep -Eq '^[0-9]+ [0-9]+$' \
    && [ "$replicas" -ge 1 ] && [ "$max" -ge "$replicas" ] && [ "$max" -le "$GATEWAY_SLOTS" ]; then :; else
    fail "$lab: replicas '$replicas' and max_replicas '$max' must be numbers with 1 <= replicas <= max_replicas <= $GATEWAY_SLOTS"
  fi
  grep -q "lab: $lab\$" .gitlab-ci.yml || fail "$lab: no include of ci/labo.yml with 'lab: $lab' in .gitlab-ci.yml"
  result "$lab" "$before" "release $rel"
done

title "no 'latest' in compose files"
if grep -rnE 'image:.*:latest' compose/; then fail "an image is pinned to latest"; else echo "ok"; fi

title "docker compose config"
BACK_TAG=sha-00000000 FRONT_TAG=sha-00000000 DB_NAME=x DB_PASSWORD=x S3_ENDPOINT=x S3_BUCKET=x S3_ACCESS_KEY=x S3_SECRET_KEY=x \
  docker compose -f compose/staging/compose.yml config -q \
  && echo "compose/staging ok" || fail "compose/staging/compose.yml is invalid"
BACK_TAG=sha-00000000 FRONT_TAG=sha-00000000 BRAND_NAME=x COMPOSE_PROJECT_NAME=app-prod-x FRONT_REPLICAS=2 BACK_REPLICAS=2 DB_NAME=x DB_PASSWORD=x S3_ENDPOINT=x S3_BUCKET=x S3_ACCESS_KEY=x S3_SECRET_KEY=x \
  docker compose -f compose/prod/compose.yml config -q \
  && echo "compose/prod ok" || fail "compose/prod/compose.yml is invalid"

# The gateway's configuration is written, then read by HAProxy itself without starting it.
# HAProxy wants to see a certificate file: a throwaway one is made here. The real one never leaves the gateway.
title "gateway configuration"
if [ "$errors" -eq 0 ]; then
  tmp="$(mktemp -d)"
  sh scripts/gateway-render.sh > "$tmp/haproxy.cfg"
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1 -subj "/CN=validate" \
    -keyout "$tmp/key.pem" -out "$tmp/crt.pem" 2>/dev/null
  # Both files travel through stdin, split on the line "#####": a job container shares no folder
  # with the containers it starts.
  if { cat "$tmp/crt.pem" "$tmp/key.pem"; echo "#####"; cat "$tmp/haproxy.cfg"; } \
    | docker run --rm -i -u 0 --entrypoint sh "$GATEWAY_IMAGE" -c \
      "cat > /tmp/in && sed '/^#####\$/,\$d' /tmp/in > $GATEWAY_CONF/site.pem && sed '1,/^#####\$/d' /tmp/in > /tmp/haproxy.cfg && haproxy -c -f /tmp/haproxy.cfg"; then
    grep -E '^(backend|listen) ' "$tmp/haproxy.cfg"
  else
    fail "HAProxy refuses the configuration written by scripts/gateway-render.sh"
  fi
  rm -rf "$tmp"
else
  echo "skipped: fix the errors above first"
fi

if [ "$errors" -gt 0 ]; then
  echo "$errors error(s)." >&2
  exit 1
fi
echo
echo "Everything is valid."
