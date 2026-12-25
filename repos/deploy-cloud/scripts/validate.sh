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

# site.env ships with example values: a deployment would aim at addresses that do not exist.
title "site.env"
if grep -nE '^[^#]*(example\.com|xxxxxxxx|replace-with)' site.env clients/*/instance.yml; then
  fail "an example value is left in the lines above: put the addresses of your installation"
else
  echo "ok"
fi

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

# Two sites with the same name would hide each other on the gateway; two VMs with one address would fight for it.
ip_ok() {
  printf '%s\n' "$1" | awk -F. 'NF != 4 { exit 1 } { for (i=1; i<=4; i++) if ($i !~ /^(0|[1-9][0-9]?[0-9]?)$/ || $i+0 > 255) exit 1 }'
}
number_ok() { printf '%s' "$1" | grep -Eq '^[0-9]+$' && [ "$1" -ge "$2" ]; }
host_ok() { printf '%s' "$1" | grep -Eq '^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$'; }
seen_hosts=" $STAGING_HOST "
seen_servers=" $OPS_IP $NET_GATEWAY $STAGING_VM_IP "
seen_buckets=" $STAGING_S3_BUCKET "
host_ok "$STAGING_HOST" || fail "STAGING_HOST '$STAGING_HOST' is not a host name"
host_ok "$GRAFANA_HOST" || fail "GRAFANA_HOST '$GRAFANA_HOST' is not a host name"

title "site.env: network and staging VM"
before=$errors
for v in NET_GATEWAY NET_DNS OPS_IP STAGING_VM_IP; do
  eval "value=\${$v:-}"
  ip_ok "$value" || fail "site.env: $v '$value' is not an IPv4 address"
done
[ "$OPS_IP" != "$NET_GATEWAY" ] && [ "$STAGING_VM_IP" != "$OPS_IP" ] && [ "$STAGING_VM_IP" != "$NET_GATEWAY" ] \
  || fail "the runner, pfSense and staging must have distinct addresses"
number_ok "${NET_PREFIX:-}" 8 || fail "site.env: NET_PREFIX '${NET_PREFIX:-}' is not a prefix length (24 for a /24)"
number_ok "${STAGING_VM_CPU:-}" 1 || fail "site.env: STAGING_VM_CPU must be a number, 1 or more"
number_ok "${STAGING_VM_MEMORY_MB:-}" 2048 || fail "site.env: STAGING_VM_MEMORY_MB must be 2048 or more"
number_ok "${STAGING_VM_DISK_GB:-}" 20 || fail "site.env: STAGING_VM_DISK_GB must be 20 or more"
for v in VSPHERE_SERVER VSPHERE_DATACENTER VSPHERE_CLUSTER VSPHERE_RESOURCE_POOL VSPHERE_DATASTORE VSPHERE_NETWORK VSPHERE_TEMPLATE; do
  eval "value=\${$v:-}"
  [ -n "$value" ] || fail "site.env: $v is empty"
done
result "network and staging VM" "$before"

title "clients"
for d in clients/*/; do
  lab="$(basename "$d")"
  before=$errors
  f="$d/instance.yml"
  [ -f "$f" ] || { fail "$lab: instance.yml missing"; continue; }
  # One VM at vm_ip; or several (guide SCALE-VMS): any of vms, min_vms, max_vms, vm_ips asks for all four, and no vm_ip.
  several="$(yaml_get "$f" vms)$(yaml_get "$f" min_vms)$(yaml_get "$f" max_vms)$(yaml_get "$f" vm_ips)"
  if [ -n "$several" ]; then where="vms min_vms max_vms vm_ips"; else where="vm_ip"; fi
  for k in name release $where vm_cpu vm_memory_mb vm_disk_gb host bucket; do
    [ -n "$(yaml_get "$f" "$k")" ] || fail "$lab: key '$k' missing in instance.yml"
  done
  rel="$(yaml_get "$f" release)"
  [ -f "releases/$rel.yml" ] || fail "$lab: release '$rel' has no file releases/$rel.yml"
  host="$(yaml_get "$f" host)"
  host_ok "$host" || fail "$lab: host '$host' is not a host name (lower case letters, digits, dashes, dots)"
  case "$seen_hosts" in *" $host "*) fail "$lab: host '$host' is already used by another site" ;; esac
  seen_hosts="$seen_hosts$host "
  # autoscale: on = a scheduled pipeline changes the number of VMs (guide AUTOSCALE-VMS); absent or off = nobody does.
  autoscale="$(yaml_get "$f" autoscale)"
  case "$autoscale" in ''|on|off) ;; *) fail "$lab: autoscale '$autoscale' must be on or off" ;; esac
  if [ "$autoscale" = on ] && [ -z "$several" ]; then fail "$lab: autoscale: on needs vms, min_vms, max_vms and vm_ips"; fi
  if [ -z "$several" ]; then
    server="$(yaml_get "$f" vm_ip)"
    ip_ok "$server" || fail "$lab: vm_ip '$server' is not an IPv4 address"
    case "$seen_servers" in *" $server "*) fail "$lab: vm_ip '$server' is already used (the gateway, the ops VM, staging or another lab)" ;; esac
    seen_servers="$seen_servers$server "
    slots=$GATEWAY_SLOTS
    size=""
  else
    # pfSense lists every place once, for the largest size: max_vms addresses, VM_SLOTS ports each.
    [ -z "$(yaml_get "$f" vm_ip)" ] || fail "$lab: vm_ip and vm_ips together: keep vm_ips alone, its first address is the first VM's"
    vms="$(yaml_get "$f" vms)"; min_vms="$(yaml_get "$f" min_vms)"; max_vms="$(yaml_get "$f" max_vms)"
    if printf '%s %s %s' "$min_vms" "$vms" "$max_vms" | grep -Eq '^[0-9]+ [0-9]+ [0-9]+$' \
      && [ "$min_vms" -ge 1 ] && [ "$vms" -ge "$min_vms" ] && [ "$max_vms" -ge "$vms" ] && [ "$max_vms" -le "$MAX_VMS" ]; then :; else
      fail "$lab: min_vms '$min_vms', vms '$vms' and max_vms '$max_vms' must be numbers with 1 <= min_vms <= vms <= max_vms <= $MAX_VMS"
    fi
    n=0
    for server in $(yaml_get "$f" vm_ips); do
      n=$((n + 1))
      ip_ok "$server" || fail "$lab: vm_ips: '$server' is not an IPv4 address"
      case "$seen_servers" in *" $server "*) fail "$lab: vm_ips: '$server' is already used (the gateway, the ops VM, staging, another lab or this one)" ;; esac
      seen_servers="$seen_servers$server "
    done
    [ "$n" = "$max_vms" ] || fail "$lab: vm_ips holds $n address(es): it must hold max_vms ($max_vms), one per VM pfSense lists"
    slots=$VM_SLOTS
    size=", $vms VMs ($min_vms to $max_vms)"
    if [ "$autoscale" = on ]; then size="$size, autoscale on"; fi
  fi
  number_ok "$(yaml_get "$f" vm_cpu)" 1 || fail "$lab: vm_cpu must be a number, 1 or more"
  number_ok "$(yaml_get "$f" vm_memory_mb)" 2048 || fail "$lab: vm_memory_mb must be 2048 or more"
  number_ok "$(yaml_get "$f" vm_disk_gb)" 20 || fail "$lab: vm_disk_gb must be 20 or more"
  bucket="$(yaml_get "$f" bucket)"
  media="$(yaml_get "$f" media)"
  dns="$(yaml_get "$f" dns)"
  case "$media" in ''|manual|terraform) ;; *) fail "$lab: media must be manual or terraform" ;; esac
  case "$dns" in
    ''|manual) ;;
    terraform)
      [ "$media" = terraform ] || fail "$lab: managed DNS needs managed media"
      host_ok "${DNS_ZONE:-}" && ip_ok "${PUBLIC_IP:-}" || fail "$lab: set DNS_ZONE and PUBLIC_IP"
      case "$host" in *."${DNS_ZONE:-}") ;; *) fail "$lab: host is outside DNS_ZONE" ;; esac ;;
    *) fail "$lab: dns must be manual or terraform" ;;
  esac
  printf '%s' "$bucket" | grep -Eq '^[a-z0-9][a-z0-9.-]{2,62}$' || fail "$lab: bucket '$bucket' is not a valid S3 bucket name"
  case "$seen_buckets" in *" $bucket "*) fail "$lab: bucket '$bucket' is already used by another environment" ;; esac
  seen_buckets="$seen_buckets$bucket "
  # Copies of the front and of the back on each VM: optional, 1 by default, never more than max_replicas.
  # The gateway lists $GATEWAY_SLOTS servers for a lab with one VM (ports 3000 to 3003 of its VM), and $VM_SLOTS for each VM
  # of a lab with several (ports 3000 and 3001): never more copies of a front on a VM than that.
  replicas="$(yaml_get "$f" replicas)"; replicas="${replicas:-1}"
  max="$(yaml_get "$f" max_replicas)"; max="${max:-$replicas}"
  if printf '%s %s' "$replicas" "$max" | grep -Eq '^[0-9]+ [0-9]+$' \
    && [ "$replicas" -ge 1 ] && [ "$max" -ge "$replicas" ] && [ "$max" -le "$slots" ]; then :; else
    fail "$lab: replicas '$replicas' and max_replicas '$max' must be numbers with 1 <= replicas <= max_replicas <= $slots"
  fi
  grep -q "lab: $lab\$" .gitlab-ci.yml || fail "$lab: no include of ci/labo.yml with 'lab: $lab' in .gitlab-ci.yml"
  result "$lab" "$before" "release $rel$size"
done

title "no 'latest' in compose files"
if grep -rnE 'image:.*:latest' compose/; then fail "an image is pinned to latest"; else echo "ok"; fi

title "docker compose config"
export REGISTRY S3_ENDPOINT S3_REGION
BACK_TAG=sha-00000000 FRONT_TAG=sha-00000000 DB_NAME=x DB_PASSWORD=x S3_BUCKET=x S3_ACCESS_KEY=x S3_SECRET_KEY=x \
  docker compose -f compose/staging/compose.yml config -q \
  && echo "compose/staging ok" || fail "compose/staging/compose.yml is invalid"
BACK_TAG=sha-00000000 FRONT_TAG=sha-00000000 BRAND_NAME=x COMPOSE_PROJECT_NAME=app-prod-x FRONT_REPLICAS=2 BACK_REPLICAS=2 DB_NAME=x DB_PASSWORD=x S3_BUCKET=x S3_ACCESS_KEY=x S3_SECRET_KEY=x \
  docker compose -f compose/prod/compose.yml config -q \
  && echo "compose/prod ok" || fail "compose/prod/compose.yml is invalid"
MYSQL_ROOT_PASSWORD=x DB_NAME=x DB_PASSWORD=x docker compose -f compose/mysql/compose.yml config -q \
  && echo "compose/mysql ok" || fail "compose/mysql/compose.yml is invalid"
MYSQL_ROOT_PASSWORD=x DB_NAME=x DB_PASSWORD=x DB_PUBLISH_IP=192.0.2.30 \
  docker compose -f compose/mysql/compose.yml -f compose/mysql/publish.yml config -q \
  && echo "compose/mysql/publish ok" || fail "compose/mysql/publish.yml is invalid"
AGENT_HOST=x OPS_IP=x docker compose -f compose/agent/compose.yml config -q \
  && echo "compose/agent ok" || fail "compose/agent/compose.yml is invalid"
GRAFANA_HOST=x GRAFANA_ADMIN_PASSWORD=x docker compose -f compose/ops/compose.yml config -q \
  && echo "compose/ops ok" || fail "compose/ops/compose.yml is invalid"

if [ "$errors" -gt 0 ]; then
  echo "$errors error(s)." >&2
  exit 1
fi
echo
echo "Everything is valid."
