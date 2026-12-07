#!/usr/bin/env python3
"""Verify that each running front sends a fresh HTTP success response to pfSense."""
import argparse
import json
import subprocess
import time


def output(*args):
    return subprocess.check_output(args, text=True)


def front_ports(project, expected, vm):
    ids = output("docker", "ps", "-q", "--filter", f"label=com.docker.compose.project={project}",
                 "--filter", "label=com.docker.compose.service=front",
                 "--filter", "label=com.docker.compose.oneoff=False").split()
    if len(ids) != expected:
        raise ValueError(f"{project}: expected {expected} running fronts, found {len(ids)}")
    ports = {}
    for container in ids:
        bindings = json.loads(output("docker", "inspect", "--format",
                                     "{{json .NetworkSettings.Ports}}", container))
        published = [int(item["HostPort"]) for item in bindings.get("3000/tcp") or []
                     if item["HostIp"] in (vm, "0.0.0.0")]
        if len(published) != 1 or published[0] not in range(3000, 3004) or published[0] in ports:
            raise ValueError(f"{container}: unexpected or duplicate IPv4 port mapping {published}")
        ports[published[0]] = container
    return ports


def reply_counts():
    rules = json.loads(output("nft", "-j", "list", "table", "inet", "app_lab_site"))
    return {entry["counter"]["name"]: entry["counter"]["packets"]
            for entry in rules["nftables"] if "counter" in entry}


def verify(project, expected, vm, timeout=60):
    fronts = front_ports(project, expected, vm)
    baseline = reply_counts()
    deadline = time.monotonic() + timeout
    while True:
        current = reply_counts()
        missing = [port for port in sorted(fronts)
                   if current[f"gateway_{port}"] <= baseline[f"gateway_{port}"]]
        if not missing:
            if front_ports(project, expected, vm) != fronts:
                raise ValueError("front replicas changed during the gateway check; retry deployment verification")
            for port, container in sorted(fronts.items()):
                print(f"pfSense received an HTTP 2xx reply from {project} front {container} on {vm}:{port}")
            return
        if time.monotonic() >= deadline:
            raise ValueError(f"{project}: no fresh HTTP 2xx reply to pfSense on {vm}, ports {missing}. "
                             "Check those HAProxy backend slots and their /health probes.")
        time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("expected", type=int, choices=range(1, 5))
    parser.add_argument("vm")
    args = parser.parse_args()
    try:
        verify(args.project, args.expected, args.vm)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Gateway check failed: {error}") from None
