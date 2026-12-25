#!/bin/sh
# Job `<lab>:lancer`: writes the MODE of this launch into the file lancer.env, read by infra, socle and deployer.
# In a scheduled pipeline, scripts/autoscale-vms.py writes that file instead, with the number of VMs (guide AUTOSCALE-VMS).
# A file and not a variable: a variable passed between jobs loses to a project or group variable of the same name.
#   PLAN_SEULEMENT=1  (set with "Run job with variables") -> APP_MODE=plan : show the Terraform plan, apply nothing
#   PROD_REPLACE_VM=1                                     -> APP_REMPLACER_VM=1 : accept a plan that destroys or replaces the VM
set -eu

LAB="${1:?usage: lancer-mode.sh <lab>}"
rm -f lancer.env
case "${PLAN_SEULEMENT:-}" in ''|0|1) ;; *) echo "PLAN_SEULEMENT must be 0 or 1" >&2; exit 1 ;; esac
case "${PROD_REPLACE_VM:-}" in ''|0|1) ;; *) echo "PROD_REPLACE_VM must be 0 or 1" >&2; exit 1 ;; esac
MODE=appliquer
[ "${PLAN_SEULEMENT:-}" = 1 ] && MODE=plan

{
  echo "APP_LAB=$LAB"
  echo "APP_MODE=$MODE"
  if [ "${PROD_REPLACE_VM:-}" = 1 ]; then echo "APP_REMPLACER_VM=1"; fi
} > lancer.env

echo "Mode of this launch:"
cat lancer.env
