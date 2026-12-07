#!/bin/sh
# Job `ops:apply`: installs or updates the monitoring on the ops VM, and that VM's own agent.
#   1. writes the list of sites to probe, from site.env and clients/ (no list to keep by hand)
#   2. Ansible (ansible/ops.yml), over SSH as `deploy`, to the ops VM
# The ops VM is made by hand: the user `deploy` and its key must exist there before the first run (see the guide).
# Secret: the CI/CD variable GRAFANA_ADMIN_PASSWORD (the password of Grafana's user `admin`).
set -eu
. scripts/lib.sh

: "${GRAFANA_ADMIN_PASSWORD:?variable GRAFANA_ADMIN_PASSWORD missing}"

title "1/2 The sites to probe"
# Prometheus reads this file by itself (file_sd): one JSON list of addresses. Staging first, then one line per lab.
{
  printf '[{"targets": ["https://%s"' "$STAGING_HOST"
  for lab in $(labs); do
    printf ', "https://%s"' "$(yaml_get "clients/$lab/instance.yml" host)"
  done
  printf ']}]\n'
} > compose/ops/prometheus/targets/sites.json
cat compose/ops/prometheus/targets/sites.json

title "2/2 Ansible: the ops VM"
export GRAFANA_ADMIN_PASSWORD
ansible_setup app-ops "$OPS_IP"
ansible-playbook -i inventory.ini ansible/ops.yml -e "ops_ip=$OPS_IP" -e "grafana_host=$GRAFANA_HOST"
