#!/bin/sh
# Terraform 1.9 mock-provider test. No OVH account or GitLab state is used here.
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export TF_DATA_DIR="$work/init"
terraform -chdir=terraform/media init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform/media validate
if ! terraform -chdir=terraform/media test -json -verbose > "$work/report"; then
  jq -r 'select(.type == "diagnostic") | .["@message"], .diagnostic.detail' "$work/report" >&2
  exit 1
fi
jq -es '
  [.[] | select(.type == "test_plan" and .["@testrun"] == "second_plan") | .test_plan]
  | length == 1 and all(.[];
      (.resource_changes | length == 4) and
      all(.resource_changes[]; .change.actions == ["no-op"]) and
      .output_changes.media.actions == ["no-op"])
' "$work/report" >/dev/null || { echo "Second mock-provider plan missing or contains changes" >&2; exit 1; }
echo "Mock OVH apply, clean second plan and optional DNS passed."
