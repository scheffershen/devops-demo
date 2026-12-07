#!/bin/sh
# One step of a lab's production chain: prod-chaine.sh <lab> infra|socle|deployer
#   infra    : Terraform creates or updates the lab's VM and its S3 bucket
#   socle    : Ansible prepares the VM (packages, folders)
#   deployer : Ansible puts the release on the VM, starts it and checks it
# The mode comes from the FILE lancer.env written by <lab>:lancer. No file, or an odd one = nothing is applied.
set -eu
. scripts/lib.sh

LAB="${1:?usage: prod-chaine.sh <lab> <step>}"
STEP="${2:?usage: prod-chaine.sh <lab> <step>}"
INSTANCE="clients/$LAB/instance.yml"
[ -f "$INSTANCE" ] || { echo "unknown lab '$LAB' (no $INSTANCE)" >&2; exit 1; }

# ── Mode ──────────────────────────────────────────────────────────────────────────────────
unknown_mode() { echo "MODE INCONNU : RIEN N'EST APPLIQUÉ ($1)" >&2; exit 1; }
[ -f lancer.env ] || unknown_mode "lancer.env missing: relaunch $LAB:lancer"
env_get() { sed -n "s/^$1=//p" lancer.env | head -n 1; }
[ "$(env_get APP_LAB)" = "$LAB" ] || unknown_mode "lancer.env was written for another lab"
APP_MODE="$(env_get APP_MODE)"
case "$APP_MODE" in plan|appliquer) ;; *) unknown_mode "APP_MODE='$APP_MODE'" ;; esac
APP_REMPLACER_VM="$(env_get APP_REMPLACER_VM)"

# ── What this lab must run ────────────────────────────────────────────────────────────────
RELEASE="$(yaml_get "$INSTANCE" release)"
FRONT_TAG="$(yaml_get "releases/$RELEASE.yml" front)"
BACK_TAG="$(yaml_get "releases/$RELEASE.yml" back)"
SSH_PORT="$(yaml_get "$INSTANCE" ssh_port)"
HOST="$(yaml_get "$INSTANCE" host)"
BUCKET="$(yaml_get "$INSTANCE" bucket)"
# How many copies of the front and of the back a deployment starts (autoscale.py may change it between deployments).
REPLICAS="$(yaml_get "$INSTANCE" replicas)"
REPLICAS="${REPLICAS:-1}"
# This lab's S3 user is app-<lab>; its secret key is the variable PROD_<LAB>_S3_SECRET.
LAB_UPPER="$(printf '%s' "$LAB" | tr 'a-z-' 'A-Z_')"
S3_ACCESS_KEY="app-$LAB"
eval "S3_SECRET_KEY=\${PROD_${LAB_UPPER}_S3_SECRET:-}"
# This lab's database and its user on the shared MySQL are both app_<lab>; the password is PROD_<LAB>_DB_PASSWORD.
DB_NAME="$(db_name "$LAB")"
eval "DB_PASSWORD=\${PROD_${LAB_UPPER}_DB_PASSWORD:-}"
echo "lab $LAB · mode $APP_MODE · release $RELEASE (front:$FRONT_TAG back:$BACK_TAG) · $REPLICAS copies of each"

ansible_setup() {
  : "${PROD_DEPLOY_SSH_KEY:?File variable PROD_DEPLOY_SSH_KEY missing}"
  mkdir -p "$HOME/.ssh"
  # A private key must end with a newline and be readable by its owner only.
  { cat "$PROD_DEPLOY_SSH_KEY"; echo; } | sed '/^$/d' > "$HOME/.ssh/lab_key"
  chmod 600 "$HOME/.ssh/lab_key"
  # The VM publishes no port: its SSH server is reached through the gateway, on the port of instance.yml.
  printf 'app-%s ansible_host=127.0.0.1 ansible_port=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' \
    "$LAB" "$SSH_PORT" "$HOME/.ssh/lab_key" > inventory.ini
  export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"
}

case "$STEP" in
  infra)
    : "${PROD_DEPLOY_SSH_PUBLIC_KEY:?variable PROD_DEPLOY_SSH_PUBLIC_KEY missing}"
    : "${MINIO_ROOT_USER:?variable MINIO_ROOT_USER missing}" "${MINIO_ROOT_PASSWORD:?variable MINIO_ROOT_PASSWORD missing}"
    # State kept in GitLab (Operate ▸ Terraform states), one state per lab, locked while a job uses it.
    export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$LAB"
    export TF_HTTP_LOCK_ADDRESS="$TF_HTTP_ADDRESS/lock" TF_HTTP_UNLOCK_ADDRESS="$TF_HTTP_ADDRESS/lock"
    export TF_HTTP_LOCK_METHOD=POST TF_HTTP_UNLOCK_METHOD=DELETE
    export TF_HTTP_USERNAME=gitlab-ci-token TF_HTTP_PASSWORD="$CI_JOB_TOKEN"
    export TF_IN_AUTOMATION=1
    : "${S3_SECRET_KEY:?variable PROD_${LAB_UPPER}_S3_SECRET missing}"
    export TF_VAR_lab="$LAB" TF_VAR_bucket="$BUCKET" TF_VAR_edge_network="$GATEWAY_NETWORK"
    export TF_VAR_s3_access_key="$S3_ACCESS_KEY" TF_VAR_s3_secret_key="$S3_SECRET_KEY"
    export TF_VAR_vm_template="$(yaml_get "$INSTANCE" vm_template)"
    export TF_VAR_ssh_public_key="$PROD_DEPLOY_SSH_PUBLIC_KEY"
    export TF_VAR_minio_user="$MINIO_ROOT_USER" TF_VAR_minio_password="$MINIO_ROOT_PASSWORD"
    : "${MYSQL_ROOT_PASSWORD:?variable MYSQL_ROOT_PASSWORD missing}"
    : "${DB_PASSWORD:?variable PROD_${LAB_UPPER}_DB_PASSWORD missing}"
    export TF_VAR_db_name="$DB_NAME" TF_VAR_db_user="$DB_NAME" TF_VAR_db_password="$DB_PASSWORD"
    export TF_VAR_mysql_root_password="$MYSQL_ROOT_PASSWORD"
    cd terraform/instances/labo

    title "1/2 Terraform: plan"
    terraform init -input=false -no-color
    terraform plan -input=false -no-color -out=tfplan
    terraform show -json tfplan > plan.json
    changes="$(jq '[.resource_changes[]? | select(.change.actions != ["no-op"])] | length' plan.json)"
    deletes="$(jq '[.resource_changes[]? | select(.change.actions | index("delete"))] | length' plan.json)"
    echo "In plain words: $changes resource(s) to create or change, of which $deletes to destroy or replace."

    title "2/2 Terraform: apply"
    if [ "$APP_MODE" = plan ]; then echo "Plan only (PLAN_SEULEMENT=1): nothing is applied."; exit 0; fi
    if [ "$changes" -eq 0 ]; then echo "No change: nothing to apply."; exit 0; fi
    if [ "$deletes" -gt 0 ] && [ "$APP_REMPLACER_VM" != 1 ]; then
      echo "This plan destroys or replaces $deletes resource(s). Read it above, then relaunch $LAB:lancer with PROD_REPLACE_VM=1 to accept it." >&2
      exit 1
    fi
    terraform apply -input=false -no-color tfplan
    ;;

  socle)
    title "1/1 Ansible: socle"
    if [ "$APP_MODE" = plan ]; then echo "Plan only: nothing to do."; exit 0; fi
    ansible_setup
    ansible-playbook -i inventory.ini ansible/socle.yml
    ;;

  deployer)
    title "1/1 Ansible: deploy release $RELEASE"
    if [ "$APP_MODE" = plan ]; then echo "Plan only: nothing to do."; exit 0; fi
    : "${REGISTRY_PULL_USER:?variable REGISTRY_PULL_USER missing}" "${REGISTRY_PULL_TOKEN:?variable REGISTRY_PULL_TOKEN missing}"
    # Each lab has its own database password (PROD_<LAB>_DB_PASSWORD, read above, for its user app_<lab> on the
    # shared MySQL) and its own S3 secret key (S3_SECRET_KEY). They reach Ansible through the environment
    # (lookup('env', …)), never on the command line.
    : "${DB_PASSWORD:?variable PROD_${LAB_UPPER}_DB_PASSWORD missing}"
    : "${S3_SECRET_KEY:?variable PROD_${LAB_UPPER}_S3_SECRET missing}"
    export DB_PASSWORD S3_SECRET_KEY
    # The final check asks the site like a visitor: https://<host>, certificate checked against the lab's authority.
    # The job container has no DNS for that name, so it gets a line in /etc/hosts; a real project has a DNS record.
    : "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"
    # (the leading newline matters: the file of a container does not always end with one)
    grep -q "^127\.0\.0\.1[[:space:]]\+$HOST\$" /etc/hosts || printf '\n127.0.0.1 %s\n' "$HOST" >> /etc/hosts
    ansible_setup
    ansible-playbook -i inventory.ini ansible/deployer.yml \
      -e "lab=$LAB" -e "release=$RELEASE" -e "front_tag=$FRONT_TAG" -e "back_tag=$BACK_TAG" \
      -e "host=$HOST" -e "bucket=$BUCKET" -e "s3_endpoint=$S3_ENDPOINT" -e "s3_access_key=$S3_ACCESS_KEY" -e "brand_name='$(yaml_get "$INSTANCE" name)'" \
      -e "db_name=$DB_NAME" -e "replicas=$REPLICAS" -e "registry=$REGISTRY"
    ;;

  *)
    echo "unknown step '$STEP'" >&2
    exit 1
    ;;
esac
