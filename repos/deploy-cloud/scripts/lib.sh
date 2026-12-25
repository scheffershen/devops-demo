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
# A lab with several VMs (the keys vms, min_vms, max_vms and vm_ips of its instance.yml; guide SCALE-VMS) is listed
# once for its largest size: VM_SLOTS ports of each of its max_vms addresses, 3000 and 3001, so at most MAX_VMS VMs and
# MAX_VMS × VM_SLOTS places. A place whose VM does not exist fails its health check and gets no visitor.
VM_SLOTS=2
MAX_VMS=4

# ── Several VMs for one lab (guide SCALE-VMS): the same module, the same playbooks, the database on the first ──────
# lab_ips FILE : the addresses of the lab's places, the first VM's first: its key `vm_ips`, or `vm_ip` alone.
lab_ips() {
  _ips="$(yaml_get "$1" vm_ips)"
  printf '%s' "${_ips:-$(yaml_get "$1" vm_ip)}"
}

# vm_name NAME INDEX : the name Terraform gives the VM number INDEX (0, 1, 2…): app-demo, app-demo-2, app-demo-3.
vm_name() {
  if [ "$2" -eq 0 ]; then printf '%s' "$1"; else printf '%s-%s' "$1" "$(($2 + 1))"; fi
}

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

# ansible_setup NAME IP [NAME IP]… : deploy_ssh_setup, then an inventory for Ansible: one line per machine, in that
# order. One machine for staging and for a lab with one VM; the first is the one that holds the database.
ansible_setup() {
  deploy_ssh_setup
  : > inventory.ini
  while [ "$#" -ge 2 ]; do
    printf '%s ansible_host=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' "$1" "$2" "$HOME/.ssh/lab_key" >> inventory.ini
    shift 2
  done
  [ "$#" -eq 0 ] || { echo "ansible_setup: a name without its address" >&2; return 1; }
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

# ── Removing a VM (guide AUTOSCALE-VMS) ───────────────────────────────────────────────────────────────────
# drain_vm NAME IP FIRST_IP closed|open : closes a VM's ports to new connections from pfSense and waits for the open
# ones, before Terraform removes it; or opens them again. Called from terraform/vm, where vm_terraform works.
# FIRST_IP is the address of the VM that keeps the database: the playbook refuses that one.
drain_vm() (
  cd ../.. || exit 1
  if [ "$4" = closed ]; then title "Ansible: drain $1"; else title "Ansible: open $1 again"; fi
  ansible_setup "$1" "$2" \
    && ansible-playbook -i inventory.ini ansible/drain.yml -e "door=$4" -e "db_host=$3" -e "ops_ip=$OPS_IP" -e "gateway_ip=$NET_GATEWAY"
)

# ── Terraform: the VMs of one environment, cloned in vSphere (terraform/vm) ───────────────────────────────
# vm_terraform NAME STATE IPS CPU MEMORY_MB DISK_GB MODE [REPLACE] [MEDIA] [COUNT] [AUTOSCALE]
#   NAME   app-staging or app-<lab>      STATE  the name of its state in GitLab (staging, <lab>)
#   IPS    the VM's address; for a lab with several VMs, one address per place, the first VM's first (vm_ips)
#   MODE   plan = show and stop; appliquer = show, then apply
#   REPLACE 1 = accept a plan that destroys or replaces a VM (its disk, so its database, is lost)
#   COUNT  how many VMs (the key vms): NAME, then NAME-2, NAME-3…; 1 when absent
#   AUTOSCALE  the autoscaler's launch (guide AUTOSCALE-VMS): only the number of VMs may change. add = make the missing
#          ones; retire = also remove the newest one, number COUNT, after draining it. Empty for a person and staging
# The plan is always shown first, and summed up in one plain sentence.
vm_terraform() {
  case "$7:${8:-}" in plan:|plan:1|appliquer:|appliquer:1) ;; *) echo "Invalid Terraform launch mode" >&2; return 1 ;; esac
  case "${11:-}:${8:-}" in :*|add:|retire:) ;; *) echo "Invalid autoscaler launch" >&2; return 1 ;; esac
  : "${VSPHERE_USER:?variable VSPHERE_USER missing}" "${VSPHERE_PASSWORD:?variable VSPHERE_PASSWORD missing}"
  : "${PROD_DEPLOY_SSH_KEY:?File variable PROD_DEPLOY_SSH_KEY missing}"
  vm_count="${10:-1}"
  # The VM a removal takes: the first place after the ones that stay.
  leaving_ip="$(printf '%s\n' $3 | sed -n "$((vm_count + 1))p")"
  # State kept in GitLab (Operate ▸ Terraform states), one per environment, locked while a job uses it.
  tf_http_state "$2"
  export TF_VAR_name="$1"
  export TF_VAR_vm="{\"ip\":\"${3%% *}\",\"prefix_len\":$NET_PREFIX,\"gateway\":\"$NET_GATEWAY\",\"dns\":[\"$NET_DNS\"],\"cpu\":$4,\"memory_mb\":$5,\"disk_gb\":$6}"
  # How many VMs, and every address as a list: ["10.10.0.30"] for one VM, ["10.10.0.30","10.10.0.32",…] for several.
  export TF_VAR_vms="$vm_count"
  TF_VAR_ips="$(printf '%s\n' $3 | awk 'NF { printf "%s\"%s\"", (n++ ? "," : "["), $1 } END { printf "]" }')"
  export TF_VAR_ips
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
    if [ "$vm_count" -gt 1 ]; then title "Terraform: plan of the VMs of $2 ($vm_count)"; else title "Terraform: plan of the VM $1"; fi
    terraform init -input=false -no-color
    terraform plan -input=false -no-color -out=tfplan
    terraform show -json tfplan > plan.json
    result=0
    drained=""
    # Whose launch it is decides what the guard lets through: "" a person's, "N" or "N retire" the autoscaler's.
    case "${11:-}" in '') guard="" ;; add) guard="$vm_count" ;; retire) guard="$vm_count retire" ;; esac
    python3 ../../scripts/tf-plan-guard.py $guard < plan.json || result=$?
    case "$result" in
      0) ;;
      4) drained="$(vm_name "$1" "$vm_count")" ;;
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
    if [ -n "$drained" ] && ! drain_vm "$drained" "$leaving_ip" "${3%% *}" closed; then
      echo "$drained is not drained: nothing is removed." >&2; exit 1
    fi
    title "Terraform: apply"
    if ! terraform apply -input=false -no-color tfplan; then
      # The VM may still be there: visitors may come back. If it does not answer, its own timer opens the door.
      [ -z "$drained" ] || drain_vm "$drained" "$leaving_ip" "${3%% *}" open || true
      exit 1
    fi
    if [ "${9:-}" = terraform ]; then tf_verify_clean "$1"; fi
  )
}
