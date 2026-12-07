#!/usr/bin/env python3
"""Classify a saved VM plan. 0 = apply, 10 = unchanged, 3 = needs approval."""
import json
import sys

PLACEMENT = ("network_interface", "datastore_id", "resource_pool_id")


def has_unknown(value):
    if isinstance(value, dict):
        return any(has_unknown(item) for item in value.values())
    if isinstance(value, list):
        return any(has_unknown(item) for item in value)
    return value is True


def classify(plan):
    if not str(plan["format_version"]).startswith("1.") or plan.get("errored"):
        raise ValueError("unsupported or failed Terraform plan")
    changes = False
    risky = False
    for resource in plan.get("resource_changes", []):
        change = resource["change"]
        actions = change["actions"]
        if actions in (["no-op"], ["read"]):
            continue
        reason = "/".join(actions)
        if actions in (["delete"], ["delete", "create"], ["create", "delete"]):
            risky = True
        elif actions == ["update"] and resource["type"] == "vsphere_virtual_machine":
            before, after = change["before"], change["after"]
            unknown = change.get("after_unknown", {})
            fields = [key for key in PLACEMENT if before.get(key) != after.get(key)
                      or unknown is True or has_unknown(unknown.get(key))]
            if fields:
                reason = "in-place change to " + ", ".join(fields)
                risky = True
        elif actions not in (["update"], ["create"]):
            raise ValueError("unrecognized resource action")
        changes = True
        print(f'{resource["address"]}: {reason}')
    for output in plan.get("output_changes", {}).values():
        if output["actions"] != ["no-op"]:
            changes = True
    if risky:
        return 3
    return 0 if changes else 10


if __name__ == "__main__":
    try:
        sys.exit(classify(json.load(sys.stdin)))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit(f"Cannot classify Terraform plan: {error}")
