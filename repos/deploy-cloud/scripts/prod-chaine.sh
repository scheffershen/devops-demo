#!/bin/sh
# One step of a lab's production chain: prod-chaine.sh <lab> infra|socle|deployer|verify-media [peer]
#   infra    : Terraform provisions managed media, then the lab's VM in vSphere
#   socle    : Ansible prepares the VM (Docker, its own MySQL and backups, the monitoring agent)
#   deployer : Ansible puts the release on the VM, starts it and checks it
# A lab with the key `vms` has several VMs (guide SCALE-VMS): the same steps on each, the database on the first only.
# With `autoscale: on` (guide AUTOSCALE-VMS), `vms` is only where it starts: the number is the one Terraform's state holds.
# The mode comes from the FILE lancer.env written by <lab>:lancer, or by <lab>:autoscale in a scheduled pipeline.
# No file, or an odd one = nothing is applied.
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
# Accept exactly one lab and mode, and at most one explicit replacement approval. The autoscaler's own lines go together:
# a number of VMs with the moment it was decided, and at most one removal; never beside a replacement approval.
awk -F= '
  /^APP_LAB=[a-z0-9-]+$/ { lab++; next }
  /^APP_MODE=(plan|appliquer)$/ { mode++; next }
  /^APP_REMPLACER_VM=1$/ { replace++; next }
  /^APP_VMS=[1-9]$/ { vms++; next }
  /^APP_RETIRER_VM=1$/ { retire++; next }
  /^APP_DATE=[1-9][0-9]*$/ { date++; next }
  { bad=1 }
  END { exit (bad || lab != 1 || mode != 1 || replace > 1 || vms > 1 || date != vms || retire > vms || (vms && replace)) }
' lancer.env || unknown_mode "invalid or duplicate entries in lancer.env"
env_get() { sed -n "s/^$1=//p" lancer.env; }
[ "$(env_get APP_LAB)" = "$LAB" ] || unknown_mode "lancer.env was written for another lab"
APP_MODE="$(env_get APP_MODE)"
case "$APP_MODE" in plan|appliquer) ;; *) unknown_mode "APP_MODE='$APP_MODE'" ;; esac
APP_REMPLACER_VM="$(env_get APP_REMPLACER_VM)"
APP_VMS="$(env_get APP_VMS)"
APP_RETIRER_VM="$(env_get APP_RETIRER_VM)"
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
AUTOSCALE="$(yaml_get "$INSTANCE" autoscale)"
if [ "$AUTOSCALE" = on ] && [ -n "$VMS" ]; then
  MIN_VMS="$(yaml_get "$INSTANCE" min_vms)" MAX_VMS="$(yaml_get "$INSTANCE" max_vms)"
  if [ "$STEP" = infra ] && [ -n "$APP_VMS" ]; then
    # The autoscaler's number. It is good for ten minutes: the file is kept longer, and a Retry on yesterday evening's
    # job would remove a VM in this morning's rush. The next scheduled pipeline decides again.
    [ "$APP_VMS" -ge "$MIN_VMS" ] && [ "$APP_VMS" -le "$MAX_VMS" ] \
      || unknown_mode "APP_VMS=$APP_VMS is not between min_vms ($MIN_VMS) and max_vms ($MAX_VMS)"
    age=$(($(date +%s) - $(env_get APP_DATE)))
    [ "$APP_MODE" = plan ] || { [ "$age" -ge -60 ] && [ "$age" -le 600 ]; } \
      || unknown_mode "the autoscaler's decision is $((age / 60)) minutes old, 10 at most: the next run decides again"
    VMS="$APP_VMS"
  else
    # Read now, not when the button was clicked. A person's launch keeps the VMs that exist; socle and deployer work on
    # the ones infra left. No state yet, or fewer VMs than the floor: `vms`, where it starts.
    exist="$(python3 scripts/autoscale-vms.py "$LAB" --count)"
    [ "$exist" -le "$MAX_VMS" ] || { echo "$LAB: $exist VMs exist, more than max_vms ($MAX_VMS): put max_vms back" >&2; exit 1; }
    [ "$exist" -lt "$MIN_VMS" ] || VMS="$exist"
  fi
elif [ -n "$APP_VMS" ]; then
  unknown_mode "APP_VMS, but no 'autoscale: on' in $INSTANCE"
fi
COUNT="${VMS:-1}"
VM_IPS="$(lab_ips "$INSTANCE")"
VM_IP="${VM_IPS%% *}"
# HOSTS: the NAME IP pairs Ansible reaches, the first VM first; NAMES and ADDRS: the same, for the line below.
HOSTS="" NAMES="" ADDRS="" DB_CLIENTS="" EXPECTED=""
i=0
for ip in $VM_IPS; do
  if [ "$i" -lt "$COUNT" ]; then
    HOSTS="$HOSTS $(vm_name "$VM_NAME" "$i") $ip"
    NAMES="${NAMES:+$NAMES, }$(vm_name "$VM_NAME" "$i")"
    ADDRS="${ADDRS:+$ADDRS, }$ip"
  fi
  EXPECTED="${EXPECTED:+$EXPECTED,}$(vm_name "$VM_NAME" "$i"):$([ "$i" -ge "$COUNT" ] && echo 0 || echo 1)"
  # Every place but the first may hold a VM that reaches the database: the first VM's firewall lets those in.
  [ "$i" -eq 0 ] || DB_CLIENTS="${DB_CLIENTS:+$DB_CLIENTS,}$ip"
  i=$((i + 1))
done
[ "$i" -ge "$COUNT" ] || { echo "$LAB: $COUNT VM(s), but $i address(es) in vm_ip or vm_ips" >&2; exit 1; }
# What a lab with several VMs adds to Ansible's command: where the database is, who may reach it, two ports per VM.
SCALE_SOCLE="" SCALE_DEPLOY=""
if [ -n "$VMS" ]; then
  SCALE_SOCLE="-e db_host=$VM_IP -e db_clients=$DB_CLIENTS"
  SCALE_DEPLOY="-e db_host=$VM_IP -e front_ports=3000-$((3000 + VM_SLOTS - 1))"
fi
# What the autoscaler and the monitoring need to know, left on the first VM: which places must hold a VM (app-demo:1,
# app-demo-3:0…), so that a VM removed on purpose raises no alert; and what this launch sends.
if [ "$AUTOSCALE" = on ] && [ -n "$VMS" ]; then
  settings="$(python3 scripts/autoscale-vms.py "$LAB" --settings)"
  SCALE_SOCLE="$SCALE_SOCLE -e vms_expected=$EXPECTED"
  SCALE_DEPLOY="$SCALE_DEPLOY -e launched_settings=$settings -e launched_at=$(date +%s)"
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
    # The autoscaler changes the number of VMs, never the media: it only looks at them.
    SCALE_INFRA="" MEDIA_MODE="$APP_MODE"
    if [ -n "$APP_VMS" ]; then SCALE_INFRA=add MEDIA_MODE=plan; fi
    if [ "$APP_RETIRER_VM" = 1 ]; then SCALE_INFRA=retire; fi
    if [ "$MEDIA" = terraform ]; then provision_media "$LAB" "$MEDIA_MODE"; fi
    # State kept in GitLab (Operate ▸ Terraform states), one state per lab, named after the lab.
    vm_terraform "$VM_NAME" "$LAB" "$VM_IPS" "$(yaml_get "$INSTANCE" vm_cpu)" "$(yaml_get "$INSTANCE" vm_memory_mb)" \
      "$(yaml_get "$INSTANCE" vm_disk_gb)" "$APP_MODE" "$APP_REMPLACER_VM" "$MEDIA" "$VMS" "$SCALE_INFRA"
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
