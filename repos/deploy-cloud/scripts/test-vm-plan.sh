#!/bin/sh
# Terraform 1.9 mock-provider test of terraform/vm: one VM as before, three VMs from one module, the limits.
# No vCenter or GitLab state is used here.
set -eu
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export TF_DATA_DIR="$work/init"
terraform -chdir=terraform/vm init -backend=false -input=false -no-color >/dev/null
terraform -chdir=terraform/vm validate -no-color
terraform -chdir=terraform/vm test -no-color
