#!/usr/bin/env python3
"""Classify a saved VM plan. 0 = apply, 10 = unchanged, 3 = needs approval.

  tf-plan-guard.py               a person's launch, and staging: a delete, a replace or a new placement needs approval
  tf-plan-guard.py N             the autoscaler's launch, to have N VMs: it may add the missing ones, and nothing else
  tf-plan-guard.py N retire      the same, but it may remove the newest VM, module.instance[N]: 4 = apply, once the VM
                                 is drained (guide AUTOSCALE-VMS). Never two VMs, never module.instance[0]
"""
import json
import re
import sys

PLACEMENT = ("network_interface", "datastore_id", "resource_pool_id")
PLACE = re.compile(r"module\.instance\[([0-9]+)\]\.vsphere_virtual_machine\.vm")


def has_unknown(value):
    if isinstance(value, dict):
        return any(has_unknown(item) for item in value.values())
    if isinstance(value, list):
        return any(has_unknown(item) for item in value)
    return value is True


def autoscaler_may(resource, vms, retire):
    """"create" or "delete" when this change only brings the number of VMs to vms; None when a person must decide."""
    place = PLACE.fullmatch(resource["address"])
    # No previous address (a moved VM), no deposed object (what a replacement left behind): one plain create or delete.
    if not place or resource.get("deposed") or resource.get("previous_address", place[0]) != place[0]:
        return None
    number = int(place[1])
    if resource["change"]["actions"] == ["create"] and 1 <= number < vms:
        return "create"
    if resource["change"]["actions"] == ["delete"] and retire and number == vms and vms >= 1:
        return "delete"
    return None


def classify(plan, vms=None, retire=False):
    if not str(plan["format_version"]).startswith("1.") or plan.get("errored"):
        raise ValueError("unsupported or failed Terraform plan")
    changes = False
    risky = False
    added = retired = 0
    for resource in plan.get("resource_changes", []):
        change = resource["change"]
        actions = change["actions"]
        # A `moved` block gives an object a new address (module.instance -> module.instance[0], guide SCALE-VMS):
        # the same VM, nothing done to it in vSphere. Applied, so that the state remembers the new address.
        previous = resource.get("previous_address")
        moved = previous is not None and previous != resource["address"]
        if actions in (["no-op"], ["read"]) and not moved:
            continue
        reason = "/".join(actions)
        risk = False
        if moved:
            reason = f"moved from {previous}" + ("" if actions in (["no-op"], ["read"]) else f", then {reason}")
        if actions in (["delete"], ["delete", "create"], ["create", "delete"]):
            # A lower `vms` deletes the VMs of the highest numbers, module.instance[N]: blocked like any delete.
            # Only the autoscaler may remove one, below (guide AUTOSCALE-VMS).
            risk = True
        elif actions == ["update"] and resource["type"] == "vsphere_virtual_machine":
            before, after = change["before"], change["after"]
            unknown = change.get("after_unknown", {})
            fields = [key for key in PLACEMENT if before.get(key) != after.get(key)
                      or unknown is True or has_unknown(unknown.get(key))]
            if fields:
                reason = "in-place change to " + ", ".join(fields)
                risk = True
        elif actions not in (["update"], ["create"], ["no-op"], ["read"]):
            raise ValueError("unrecognized resource action")
        if vms is not None:
            allowed = autoscaler_may(resource, vms, retire)
            risk = allowed is None
            if allowed == "delete":
                retired += 1
                reason += ", the newest VM: allowed (APP_RETIRER_VM)"
            elif allowed == "create":
                added += 1
            elif actions != ["delete"]:
                reason += ": not the number of VMs, a person must launch it"
        risky = risky or risk
        changes = True
        print(f'{resource["address"]}: {reason}')
    for output in plan.get("output_changes", {}).values():
        if output["actions"] != ["no-op"]:
            changes = True
    if risky or retired > 1 or (retired and added):
        return 3
    if retired:
        return 4
    return 0 if changes else 10


if __name__ == "__main__":
    options = sys.argv[1:]
    if options and not (options[0].isdecimal() and int(options[0]) >= 1 and options[1:] in ([], ["retire"])):
        sys.exit("usage: tf-plan-guard.py [N [retire]] < plan.json")
    try:
        sys.exit(classify(json.load(sys.stdin), int(options[0]) if options else None, options[1:] == ["retire"]))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Cannot classify Terraform plan: {error}")
