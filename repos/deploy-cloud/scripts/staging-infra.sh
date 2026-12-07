#!/bin/sh
# Job `infra:staging`: makes the staging VM exist and be ready, before anything is deployed on it.
#   1. Terraform: the VM, cloned in vSphere (terraform/vm, state "staging"). A plan that destroys it is refused.
#   2. Ansible: the socle (Docker, the VM's own MySQL and its nightly backup, the monitoring agent).
#   3. Isolation: proves that staging's S3 key opens staging's bucket and no lab's.
# The second and later runs change nothing: Terraform finds the VM as described, Ansible finds every task done.
# Secrets are CI/CD variables: VSPHERE_USER, VSPHERE_PASSWORD, PROD_DEPLOY_SSH_KEY (File), MYSQL_ROOT_PASSWORD,
# STAGING_DB_PASSWORD, STAGING_S3_SECRET.
set -eu
. scripts/lib.sh

: "${MYSQL_ROOT_PASSWORD:?variable MYSQL_ROOT_PASSWORD missing}" "${STAGING_DB_PASSWORD:?variable STAGING_DB_PASSWORD missing}"
: "${STAGING_S3_SECRET:?variable STAGING_S3_SECRET missing}"

# ── 1. The VM ─────────────────────────────────────────────────────────────────────────────────────────────
vm_terraform app-staging staging "$STAGING_VM_IP" "$STAGING_VM_CPU" "$STAGING_VM_MEMORY_MB" "$STAGING_VM_DISK_GB" appliquer

# ── 2. What the VM needs ──────────────────────────────────────────────────────────────────────────────────
title "Ansible: socle of the staging VM"
ansible_setup app-staging "$STAGING_VM_IP"
# The two passwords reach Ansible through the environment (lookup('env', …)), never on the command line.
export MYSQL_ROOT_PASSWORD DB_PASSWORD="$STAGING_DB_PASSWORD"
export APP_BACKUP_CONFIG="${STAGING_BACKUP_ENV:-}"
ansible-playbook -i inventory.ini ansible/socle.yml -e "db_name=$STAGING_DB_NAME" -e "ops_ip=$OPS_IP" -e "gateway_ip=$NET_GATEWAY" -e "media_bucket=$STAGING_S3_BUCKET" \
  -e "replica_project=app-staging" -e "replica_count=1"

# ── 3. Isolation ──────────────────────────────────────────────────────────────────────────────────────────
# What the S3 policy promises, checked with the key itself: staging's own bucket is open, every lab's is closed.
# The databases need no such proof: each one is a container on its own VM, with no port open to the others.
title "Isolation: staging's S3 key reaches staging's bucket only"
code="$(s3_status "$STAGING_S3_ACCESS_KEY" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")"
[ "$code" = 200 ] || { echo "the staging key cannot list its own bucket $STAGING_S3_BUCKET (status $code)" >&2; exit 1; }
echo "staging's S3 key -> $STAGING_S3_BUCKET : $code (allowed)"
for lab in $(labs); do
  # A newly declared managed client has no bucket until its first manual launch.
  if [ "$(yaml_get "clients/$lab/instance.yml" media)" = terraform ]; then
    status=$(curl --silent --show-error --max-time 30 --output /dev/null --write-out '%{http_code}' \
      --user "gitlab-ci-token:$CI_JOB_TOKEN" "$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/media.$lab")
    case "$status" in
      200) ;;
      404) echo "$lab: no managed media state yet"; continue ;;
      *) echo "$lab: cannot check media state (HTTP $status)" >&2; exit 1 ;;
    esac
  fi
  other="$(yaml_get "clients/$lab/instance.yml" bucket)"
  code="$(s3_status "$STAGING_S3_ACCESS_KEY" "$STAGING_S3_SECRET" "$other")"
  [ "$code" = 403 ] || { echo "the staging key can reach the bucket $other of lab $lab (status $code): the policy is wrong" >&2; exit 1; }
  echo "staging's S3 key -> $other : $code (refused)"
done
