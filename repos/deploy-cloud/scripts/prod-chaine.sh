#!/bin/sh
# One step of a lab's production chain: prod-chaine.sh <lab> infra|socle|deployer|verify-media [peer]
#   infra    : Terraform provisions managed media, then the lab's VM in vSphere
#   socle    : Ansible prepares the VM (Docker, its own MySQL and backups, the monitoring agent)
#   deployer : Ansible puts the release on the VM, starts it and checks it
# A lab with the key `vms` has several VMs (guide SCALE-VMS): the same steps on each, the database on the first only.
# The mode comes from the FILE lancer.env written by <lab>:lancer. No file, or an odd one = nothing is applied.
set -eu
. scripts/lib.sh
. scripts/client-media.sh

LAB="${1:?usage: prod-chaine.sh <lab> <step>}"
STEP="${2:?usage: prod-chaine.sh <lab> <step>}"
INSTANCE="clients/$LAB/instance.yml"
[ -f "$INSTANCE" ] || { echo "unknown lab '$LAB' (no $INSTANCE)" >&2; exit 1; }

# ── Mode ──────────────────────────────────────────────────────────────────────────────────
unknown_mode() { echo "MODE INCONNU : RIEN N'EST APPLIQUÉ ($1)" >&2; exit 1; }
[ -f lancer.env ] || unknown_mode "lancer.env missing: relaunch $LAB:lancer"
# Accept exactly one lab and mode, and at most one explicit replacement approval.
awk -F= '
  /^APP_LAB=[a-z0-9-]+$/ { lab++; next }
  /^APP_MODE=(plan|appliquer)$/ { mode++; next }
  /^APP_REMPLACER_VM=1$/ { replace++; next }
  { bad=1 }
  END { exit (bad || lab != 1 || mode != 1 || replace > 1) }
' lancer.env || unknown_mode "invalid or duplicate entries in lancer.env"
env_get() { sed -n "s/^$1=//p" lancer.env; }
[ "$(env_get APP_LAB)" = "$LAB" ] || unknown_mode "lancer.env was written for another lab"
APP_MODE="$(env_get APP_MODE)"
case "$APP_MODE" in plan|appliquer) ;; *) unknown_mode "APP_MODE='$APP_MODE'" ;; esac
APP_REMPLACER_VM="$(env_get APP_REMPLACER_VM)"
case "${PLAN_SEULEMENT:-}" in
  ''|0) ;;
  1) [ "$APP_MODE" = plan ] || unknown_mode "PLAN_SEULEMENT conflicts with lancer.env" ;;
  *) unknown_mode "invalid PLAN_SEULEMENT" ;;
esac

# ── What this lab must run ────────────────────────────────────────────────────────────────
RELEASE="$(yaml_get "$INSTANCE" release)"
FRONT_TAG="$(yaml_get "releases/$RELEASE.yml" front)"
BACK_TAG="$(yaml_get "releases/$RELEASE.yml" back)"
VM_NAME="app-$LAB"
# Several VMs: `vms` of them, at the first addresses of `vm_ips`, named app-<lab>, app-<lab>-2…; the first holds the
# database. Without the key `vms`: one VM at `vm_ip`, as before.
VMS="$(yaml_get "$INSTANCE" vms)"
VM_IPS="$(lab_ips "$INSTANCE")"
VM_IP="${VM_IPS%% *}"
# HOSTS: the NAME IP pairs Ansible reaches, the first VM first; NAMES and ADDRS: the same, for the line below.
HOSTS="" NAMES="" ADDRS="" DB_CLIENTS=""
i=0
for ip in $VM_IPS; do
  if [ "$i" -lt "$(lab_vms "$INSTANCE")" ]; then
    HOSTS="$HOSTS $(vm_name "$VM_NAME" "$i") $ip"
    NAMES="${NAMES:+$NAMES, }$(vm_name "$VM_NAME" "$i")"
    ADDRS="${ADDRS:+$ADDRS, }$ip"
  fi
  # Every place but the first may hold a VM that reaches the database: the first VM's firewall lets those in.
  [ "$i" -eq 0 ] || DB_CLIENTS="${DB_CLIENTS:+$DB_CLIENTS,}$ip"
  i=$((i + 1))
done
[ "$i" -ge "$(lab_vms "$INSTANCE")" ] || { echo "$LAB: $(lab_vms "$INSTANCE") VM(s), but $i address(es) in vm_ip or vm_ips" >&2; exit 1; }
# What a lab with several VMs adds to Ansible's command: where the database is, who may reach it, two ports per VM.
SCALE_SOCLE="" SCALE_DEPLOY=""
if [ -n "$VMS" ]; then
  SCALE_SOCLE="-e db_host=$VM_IP -e db_clients=$DB_CLIENTS"
  SCALE_DEPLOY="-e db_host=$VM_IP -e front_ports=3000-$((3000 + VM_SLOTS - 1))"
fi
HOST="$(yaml_get "$INSTANCE" host)"
BUCKET="$(yaml_get "$INSTANCE" bucket)"
# How many copies of the front and of the back a deployment starts.
REPLICAS="$(yaml_get "$INSTANCE" replicas)"
REPLICAS="${REPLICAS:-1}"
MEDIA="$(yaml_get "$INSTANCE" media)"
case "$MEDIA" in ''|manual|terraform) ;; *) echo "Invalid media mode for $LAB" >&2; exit 1 ;; esac
LAB_UPPER="$(printf '%s' "$LAB" | tr 'a-z-' 'A-Z_')"
# This lab's database and its user, in the MySQL of its (first) VM, are both app_<lab>; the password is PROD_<LAB>_DB_PASSWORD.
DB_NAME="$(db_name "$LAB")"
eval "DB_PASSWORD=\${PROD_${LAB_UPPER}_DB_PASSWORD:-}"
if [ -n "$VMS" ]; then
  echo "lab $LAB · mode $APP_MODE · VMs $NAMES ($ADDRS) · release $RELEASE (front:$FRONT_TAG back:$BACK_TAG) · $REPLICAS copies of each, on each VM"
else
  echo "lab $LAB · mode $APP_MODE · VM $VM_NAME ($VM_IP) · release $RELEASE (front:$FRONT_TAG back:$BACK_TAG) · $REPLICAS copies of each"
fi

case "$STEP" in
  infra)
    if [ "$MEDIA" = terraform ]; then provision_media "$LAB" "$APP_MODE"; fi
    # State kept in GitLab (Operate ▸ Terraform states), one state per lab, named after the lab.
    vm_terraform "$VM_NAME" "$LAB" "$VM_IPS" "$(yaml_get "$INSTANCE" vm_cpu)" "$(yaml_get "$INSTANCE" vm_memory_mb)" \
      "$(yaml_get "$INSTANCE" vm_disk_gb)" "$APP_MODE" "$APP_REMPLACER_VM" "$MEDIA" "$VMS"
    ;;

  verify-media)
    if [ "$APP_MODE" = plan ]; then echo "Plan only: isolation probes skipped."; exit 0; fi
    peer="${3:?second client required}"
    [ "$peer" != "$LAB" ] && [ -f "clients/$peer/instance.yml" ] || exit 1
    load_media_keys "$peer"
    export PEER_S3_ACCESS_KEY="$S3_ACCESS_KEY" PEER_S3_SECRET_KEY="$S3_SECRET_KEY"
    load_media_keys "$LAB"
    export S3_ACCESS_KEY S3_SECRET_KEY S3_REGION S3_ENDPOINT
    python3 scripts/check-media-isolation.py "$BUCKET" "$(yaml_get "clients/$peer/instance.yml" bucket)"
    ;;

  socle)
    if [ -n "$VMS" ]; then title "Ansible: socle of the VMs of $LAB ($VMS)"; else title "Ansible: socle of the VM $VM_NAME"; fi
    if [ "$APP_MODE" = plan ]; then echo "Plan only: nothing to do."; exit 0; fi
    : "${MYSQL_ROOT_PASSWORD:?variable MYSQL_ROOT_PASSWORD missing}"
    : "${DB_PASSWORD:?variable PROD_${LAB_UPPER}_DB_PASSWORD missing}"
    # The two passwords reach Ansible through the environment (lookup('env', …)), never on the command line.
    export MYSQL_ROOT_PASSWORD DB_PASSWORD
    eval "APP_BACKUP_CONFIG=\${PROD_${LAB_UPPER}_BACKUP_ENV:-}"
    export APP_BACKUP_CONFIG
    # $HOSTS and $SCALE_SOCLE without quotes: lists of words, none with a space inside.
    ansible_setup $HOSTS
    ansible-playbook -i inventory.ini ansible/socle.yml -e "db_name=$DB_NAME" -e "ops_ip=$OPS_IP" -e "gateway_ip=$NET_GATEWAY" -e "media_bucket=$BUCKET" \
      -e "replica_project=app-prod-$LAB" -e "replica_count=$REPLICAS" $SCALE_SOCLE
    ;;

  deployer)
    title "Ansible: deploy release $RELEASE"
    if [ "$APP_MODE" = plan ]; then echo "Plan only: nothing to do."; exit 0; fi
    : "${REGISTRY_PULL_USER:?variable REGISTRY_PULL_USER missing}" "${REGISTRY_PULL_TOKEN:?variable REGISTRY_PULL_TOKEN missing}"
    : "${DB_PASSWORD:?variable PROD_${LAB_UPPER}_DB_PASSWORD missing}"
    load_media_keys "$LAB"
    export DB_PASSWORD S3_ACCESS_KEY S3_SECRET_KEY
    # The final check asks the site like a visitor: https://<host>, a real DNS record and a certificate that is trusted.
    # $HOSTS and $SCALE_DEPLOY without quotes: lists of words, none with a space inside.
    ansible_setup $HOSTS
    ansible-playbook -i inventory.ini ansible/deployer.yml \
      -e "lab=$LAB" -e "release=$RELEASE" -e "front_tag=$FRONT_TAG" -e "back_tag=$BACK_TAG" \
      -e "host=$HOST" -e "bucket=$BUCKET" -e "s3_endpoint=$S3_ENDPOINT" -e "brand_name='$(yaml_get "$INSTANCE" name)'" \
      -e "db_name=$DB_NAME" -e "s3_region=$S3_REGION" -e "replicas=$REPLICAS" -e "registry=$REGISTRY" $SCALE_DEPLOY
    ;;

  *)
    echo "unknown step '$STEP'" >&2
    exit 1
    ;;
esac
