#!/bin/sh
# Helpers shared by the scripts. Source it: . scripts/lib.sh

# The addresses of this installation (registry, network, vSphere, staging, storage): one file, filled in once.
. ./site.env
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

# ── Gateway: a pfSense VM with HAProxy, configured in its web interface, not by this repo ─────────────────
# For each lab it lists the ports 3000 to 3003 of the lab's VM: the most copies of one front it can serve.
GATEWAY_SLOTS=4

# ── SSH: every VM Terraform creates has one user, `deploy`, who accepts one key ───────────────────────────
# deploy_ssh_setup : installs the deploy key in the job, so that ssh, Ansible and Docker over ssh reach the VMs
# as the user `deploy`. A host met for the first time is trusted and remembered for the length of the job.
deploy_ssh_setup() {
  : "${PROD_DEPLOY_SSH_KEY:?File variable PROD_DEPLOY_SSH_KEY missing}"
  mkdir -p "$HOME/.ssh"
  # A private key must end with a newline and be readable by its owner only.
  { cat "$PROD_DEPLOY_SSH_KEY"; echo; } | sed '/^$/d' > "$HOME/.ssh/lab_key"
  chmod 600 "$HOME/.ssh/lab_key"
  printf 'Host *\n  User deploy\n  IdentityFile %s\n  StrictHostKeyChecking accept-new\n' "$HOME/.ssh/lab_key" > "$HOME/.ssh/config"
  chmod 600 "$HOME/.ssh/config"
}

# ansible_setup NAME IP : deploy_ssh_setup, then an inventory of one machine for Ansible.
ansible_setup() {
  deploy_ssh_setup
  printf '%s ansible_host=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' "$1" "$2" "$HOME/.ssh/lab_key" > inventory.ini
  export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"
}

# labs : the lab identifiers, one per line (the folders under clients/ that hold an instance.yml).
labs() {
  for d in clients/*/; do
    [ -f "$d/instance.yml" ] && basename "$d"
  done
  return 0
}

# db_name LAB : the name of a lab's database, which is also its user's name: demo -> app_demo (a dash becomes "_").
STAGING_DB_NAME=app_staging
db_name() {
  printf 'app_%s' "$1" | tr '-' '_'
}

# site_get HOST PATH : body of https://HOST/PATH asked through the gateway, like a visitor would. Fails on 4xx/5xx.
# The name is a real DNS record and the gateway holds a certificate every browser trusts.
site_get() {
  curl -fsS --max-time 15 "https://$1$2"
}

# site_code HOST PATH : only the HTTP status of the same request (000 when nothing answers).
site_code() {
  curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://$1$2" || true
}

# ── S3 storage: one bucket and one user per environment, created in the Object Storage (see the guide) ──
# s3_status USER SECRET BUCKET : HTTP status of "list this bucket" asked with that key (200 = allowed, 403 = refused).
s3_status() {
  curl -s -o /dev/null -w '%{http_code}' --max-time 15 --aws-sigv4 "aws:amz:$S3_REGION:s3" --user "$1:$2" "$S3_ENDPOINT/$3/"
}

# s3_keys USER SECRET BUCKET : the object keys under documents/ in that bucket, one per line (empty when there is none).
s3_keys() {
  curl -s --max-time 15 --aws-sigv4 "aws:amz:$S3_REGION:s3" --user "$1:$2" "$S3_ENDPOINT/$3/?list-type=2&prefix=documents/" | grep -o '<Key>[^<]*</Key>' | sed 's/<[^>]*>//g'
}

tf_http_state() {
  export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$1"
  export TF_HTTP_LOCK_ADDRESS="$TF_HTTP_ADDRESS/lock" TF_HTTP_UNLOCK_ADDRESS="$TF_HTTP_ADDRESS/lock"
  export TF_HTTP_LOCK_METHOD=POST TF_HTTP_UNLOCK_METHOD=DELETE
  export TF_HTTP_USERNAME=gitlab-ci-token TF_HTTP_PASSWORD="$CI_JOB_TOKEN"
  export TF_IN_AUTOMATION=1
}

tf_verify_clean() {
  title "Verify second Terraform plan ($1)"
  result=0
  terraform plan -input=false -no-color -detailed-exitcode || result=$?
  case "$result" in
    0) echo "$1: clean second plan" ;;
    2) echo "$1: second plan still contains changes" >&2; return 1 ;;
    *) echo "$1: second plan failed" >&2; return 1 ;;
  esac
}

# ── Terraform: one VM per environment, cloned in vSphere (terraform/vm) ───────────────────────────────────
# vm_terraform NAME STATE IP CPU MEMORY_MB DISK_GB MODE [REPLACE]
#   NAME   app-staging or app-<lab>      STATE  the name of its state in GitLab (staging, <lab>)
#   MODE   plan = show and stop; appliquer = show, then apply
#   REPLACE 1 = accept a plan that destroys or replaces the VM (its disk, so its database, is lost)
# The plan is always shown first, and summed up in one plain sentence.
vm_terraform() {
  case "$7:${8:-}" in plan:|plan:1|appliquer:|appliquer:1) ;; *) echo "Invalid Terraform launch mode" >&2; return 1 ;; esac
  : "${VSPHERE_USER:?variable VSPHERE_USER missing}" "${VSPHERE_PASSWORD:?variable VSPHERE_PASSWORD missing}"
  : "${PROD_DEPLOY_SSH_KEY:?File variable PROD_DEPLOY_SSH_KEY missing}"
  # State kept in GitLab (Operate ▸ Terraform states), one per environment, locked while a job uses it.
  tf_http_state "$2"
  export TF_VAR_name="$1"
  export TF_VAR_vm="{\"ip\":\"$3\",\"prefix_len\":$NET_PREFIX,\"gateway\":\"$NET_GATEWAY\",\"dns\":[\"$NET_DNS\"],\"cpu\":$4,\"memory_mb\":$5,\"disk_gb\":$6}"
  export TF_VAR_vsphere="{\"datacenter\":\"$VSPHERE_DATACENTER\",\"cluster\":\"$VSPHERE_CLUSTER\",\"resource_pool\":\"$VSPHERE_RESOURCE_POOL\",\"datastore\":\"$VSPHERE_DATASTORE\",\"network\":\"$VSPHERE_NETWORK\",\"template\":\"$VSPHERE_TEMPLATE\",\"folder\":\"${VSPHERE_FOLDER:-}\"}"
  export TF_VAR_vsphere_server="$VSPHERE_SERVER" TF_VAR_vsphere_user="$VSPHERE_USER" TF_VAR_vsphere_password="$VSPHERE_PASSWORD"
  export TF_VAR_vsphere_allow_unverified_ssl="${VSPHERE_ALLOW_UNVERIFIED_SSL:-false}"
  # The public half of the deploy key, computed from the private one: cloud-init gives it to the user `deploy`.
  chmod 600 "$PROD_DEPLOY_SSH_KEY" 2>/dev/null || true
  TF_VAR_deploy_ssh_public_key="$(ssh-keygen -y -f "$PROD_DEPLOY_SSH_KEY")" \
    || { echo "PROD_DEPLOY_SSH_KEY is not a private SSH key" >&2; return 1; }
  export TF_VAR_deploy_ssh_public_key
  (
    cd terraform/vm
    umask 077
    trap 'rm -f tfplan plan.json' EXIT
    title "Terraform: plan of the VM $1"
    terraform init -input=false -no-color
    terraform plan -input=false -no-color -out=tfplan
    terraform show -json tfplan > plan.json
    result=0
    python3 ../../scripts/tf-plan-guard.py < plan.json || result=$?
    case "$result" in
      0) ;;
      10) echo "No changes for $1."
          if [ "$7" = appliquer ] && [ "${9:-}" = terraform ]; then tf_verify_clean "$1"; fi
          exit 0 ;;
      3) echo "Review the destructive or placement changes above."
         if [ "$7" != plan ] && [ "${8:-}" != 1 ]; then
           echo "Automatic apply blocked for $1." >&2; exit 1
         fi ;;
      *) echo "Invalid Terraform plan; stopping." >&2; exit 1 ;;
    esac
    if [ "$7" = plan ]; then echo "Plan only: nothing is applied."; exit 0; fi
    title "Terraform: apply"
    terraform apply -input=false -no-color tfplan
    if [ "${9:-}" = terraform ]; then tf_verify_clean "$1"; fi
  )
}
