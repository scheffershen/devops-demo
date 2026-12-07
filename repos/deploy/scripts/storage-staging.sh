#!/bin/sh
# Job `storage:staging`: makes staging's data storage match terraform/staging:
#   - its S3 bucket, its S3 user and its policy (MinIO)
#   - its database, its database user and its grant (the shared MySQL)
#   1. Terraform plan   2. apply (refuses a plan that destroys something)   3. proves that each key reaches staging's data only
# The secrets are the CI/CD variables STAGING_S3_SECRET and STAGING_DB_PASSWORD: Terraform gives them to the users,
# the deployment gives them to the back.
set -eu
. scripts/lib.sh

: "${STAGING_S3_SECRET:?variable STAGING_S3_SECRET missing}" "${STAGING_DB_PASSWORD:?variable STAGING_DB_PASSWORD missing}"
: "${MINIO_ROOT_USER:?variable MINIO_ROOT_USER missing}" "${MINIO_ROOT_PASSWORD:?variable MINIO_ROOT_PASSWORD missing}"
: "${MYSQL_ROOT_PASSWORD:?variable MYSQL_ROOT_PASSWORD missing}"

# State kept in GitLab (Operate ▸ Terraform states), one state called "staging", locked while a job uses it.
export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/staging"
export TF_HTTP_LOCK_ADDRESS="$TF_HTTP_ADDRESS/lock" TF_HTTP_UNLOCK_ADDRESS="$TF_HTTP_ADDRESS/lock"
export TF_HTTP_LOCK_METHOD=POST TF_HTTP_UNLOCK_METHOD=DELETE
export TF_HTTP_USERNAME=gitlab-ci-token TF_HTTP_PASSWORD="$CI_JOB_TOKEN"
export TF_IN_AUTOMATION=1
export TF_VAR_bucket="$STAGING_S3_BUCKET" TF_VAR_access_key="$STAGING_S3_USER" TF_VAR_secret_key="$STAGING_S3_SECRET"
export TF_VAR_minio_user="$MINIO_ROOT_USER" TF_VAR_minio_password="$MINIO_ROOT_PASSWORD"
export TF_VAR_db_name="$STAGING_DB_NAME" TF_VAR_db_user="$STAGING_DB_NAME" TF_VAR_db_password="$STAGING_DB_PASSWORD"
export TF_VAR_mysql_root_password="$MYSQL_ROOT_PASSWORD"

(
  cd terraform/staging
  title "1/3 Terraform: plan"
  terraform init -input=false -no-color
  terraform plan -input=false -no-color -out=tfplan
  terraform show -json tfplan > plan.json
  changes="$(jq '[.resource_changes[]? | select(.change.actions != ["no-op"])] | length' plan.json)"
  deletes="$(jq '[.resource_changes[]? | select(.change.actions | index("delete"))] | length' plan.json)"
  echo "In plain words: $changes resource(s) to create or change, of which $deletes to destroy or replace."

  title "2/3 Terraform: apply"
  if [ "$changes" -eq 0 ]; then
    echo "No change: nothing to apply."
  elif [ "$deletes" -gt 0 ]; then
    echo "This plan destroys or replaces $deletes resource(s) of staging's storage: files or data could be lost. Read it above and apply it by hand if it is intended." >&2
    exit 1
  else
    terraform apply -input=false -no-color tfplan
  fi
)

# What the policy and the grant promise, checked with the keys themselves: staging's own bucket and database are open,
# every lab's are closed.
title "3/3 Isolation: these keys reach staging's data only"
code="$(s3_status "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$STAGING_S3_BUCKET")"
[ "$code" = 200 ] || { echo "the staging key cannot list its own bucket $STAGING_S3_BUCKET (status $code)" >&2; exit 1; }
echo "$STAGING_S3_USER -> $STAGING_S3_BUCKET : $code (allowed)"
db="$(db_status "$STAGING_DB_NAME" "$STAGING_DB_PASSWORD" "$STAGING_DB_NAME")"
[ "$db" = ok ] || { echo "the staging user cannot open its own database $STAGING_DB_NAME" >&2; exit 1; }
echo "$STAGING_DB_NAME -> database $STAGING_DB_NAME : allowed"
for lab in $(labs); do
  other="$(yaml_get "clients/$lab/instance.yml" bucket)"
  code="$(s3_status "$STAGING_S3_USER" "$STAGING_S3_SECRET" "$other")"
  [ "$code" = 403 ] || { echo "the staging key can reach the bucket $other of lab $lab (status $code): the policy is wrong" >&2; exit 1; }
  echo "$STAGING_S3_USER -> $other : $code (refused)"
  other_db="$(db_name "$lab")"
  db="$(db_status "$STAGING_DB_NAME" "$STAGING_DB_PASSWORD" "$other_db")"
  [ "$db" = refused ] || { echo "the staging user can open the database $other_db of lab $lab: the grant is wrong" >&2; exit 1; }
  echo "$STAGING_DB_NAME -> database $other_db : refused"
done
