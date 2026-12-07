# Source after scripts/lib.sh. Manual clients keep their existing credentials.
provision_media() (
  set -eu
  lab=$1
  mode=$2
  instance="clients/$lab/instance.yml"
  : "${TF_VAR_ovh_service_name:?OVH Public Cloud project ID required}"
  tf_http_state "media.$lab"
  export TF_VAR_lab="$lab" TF_VAR_region="$S3_REGION"
  TF_VAR_bucket=$(yaml_get "$instance" bucket)
  TF_VAR_host=$(yaml_get "$instance" host)
  export TF_VAR_bucket TF_VAR_host TF_VAR_dns_zone="${DNS_ZONE:-}" TF_VAR_public_ip="${PUBLIC_IP:-}"
  case "$(yaml_get "$instance" dns)" in
    terraform) export TF_VAR_manage_dns=true ;;
    ''|manual) export TF_VAR_manage_dns=false ;;
    *) echo "Invalid DNS mode for $lab" >&2; exit 1 ;;
  esac
  cd terraform/media
  umask 077
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  export TF_DATA_DIR="$work/init"
  terraform init -input=false -no-color -lockfile=readonly
  terraform plan -input=false -no-color -out="$work/plan"
  terraform show -json "$work/plan" > "$work/plan.json"
  rc=0
  python3 ../../scripts/tf-plan-guard.py < "$work/plan.json" || rc=$?
  case "$rc" in 0|3|10) ;; *) exit 1 ;; esac
  case "$mode" in
    plan) echo "Media plan only for $lab"; exit 0 ;;
    appliquer) ;;
    *) echo "Invalid media launch mode" >&2; exit 1 ;;
  esac
  case "$rc" in
    0) terraform apply -input=false -no-color "$work/plan" ;;
    3) echo "OVH deletion/replacement blocked. Review the dedicated media state." >&2; exit 1 ;;
  esac
  tf_verify_clean "media.$lab"
)

load_media_keys() {
  # Outputs set S3_ACCESS_KEY and S3_SECRET_KEY in this process only.
  case "$(yaml_get "clients/$1/instance.yml" media)" in
    terraform)
      media_json=$(curl --fail --silent --show-error --max-time 30 --user "gitlab-ci-token:$CI_JOB_TOKEN" \
        "$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/media.$1" | \
        jq -ce --arg bucket "$(yaml_get "clients/$1/instance.yml" bucket)" \
          '.outputs.media.value | select(.bucket == $bucket and (.access_key | strings | length > 0) and (.secret_key | strings | length > 0))') \
        || { echo "Missing or mismatched media state for $1" >&2; return 1; }
      S3_ACCESS_KEY=$(printf '%s' "$media_json" | jq -er .access_key)
      S3_SECRET_KEY=$(printf '%s' "$media_json" | jq -er .secret_key)
      unset media_json ;;
    ''|manual)
      media_prefix=$(printf '%s' "$1" | tr 'a-z-' 'A-Z_')
      eval "S3_ACCESS_KEY=\${PROD_${media_prefix}_S3_ACCESS_KEY:-}"
      eval "S3_SECRET_KEY=\${PROD_${media_prefix}_S3_SECRET:-}" ;;
    *) echo "Invalid media mode for $1" >&2; return 1 ;;
  esac
  [ -n "$S3_ACCESS_KEY" ] && [ -n "$S3_SECRET_KEY" ] || { echo "$1: missing media credentials" >&2; return 1; }
}
