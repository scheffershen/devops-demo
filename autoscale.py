#!/usr/bin/env python3
"""Adds and removes copies of a lab's front and back, from the load the gateway measures. A small autoscaler for
learning: a real project leaves this to an orchestrator (Kubernetes, a cloud provider), with the same rules.

  python autoscale.py                       watch the lab demo, scale it, until Ctrl+C
  python autoscale.py --once                one measure and the decision, without changing anything
  python autoscale.py --lab demo --target 20 --cooldown 60 --interval 10

Every --interval seconds:
  1. measure   the gateway's status page (http://localhost:8404/;csv) gives the requests the lab has received so far
               (req_tot of backend lab-<lab>) and how many copies of its front answer (servers UP).
               requests per second = the difference since the last measure, divided by the time.
  2. decide    copies wanted = requests per second / --target (requests per second one copy should handle), rounded
               up, kept between `replicas` and `max_replicas` of clients/<lab>/instance.yml.
               More copies are added at once. Copies are removed one at a time, and only after the load has stayed
               low for --cooldown seconds: short dips do not create and kill copies every few seconds.
  3. act       over SSH, through the gateway (like Ansible): on the lab's VM,
               docker compose up -d --no-recreate --scale front=N --scale back=N
               The gateway finds new copies by itself (server-template); a removed copy stops getting requests.

The next deployment of the lab (<lab>:lancer) sets the number of copies back to `replicas`.
Reads nothing secret except the lab's SSH key (secrets/lab_ssh_key); prints no secret.
"""
import argparse
import csv
import io
import math
import pathlib
import subprocess
import sys
import time
import urllib.request

LAB_DIR = pathlib.Path(__file__).resolve().parent
STATS = "http://127.0.0.1:8404/;csv"


def instance(lab):
    """The flat `key: value` lines of clients/<lab>/instance.yml, as a dictionary."""
    path = LAB_DIR / "repos" / "deploy" / "clients" / lab / "instance.yml"
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            values[key.strip()] = value.split("#", 1)[0].strip()
    return values


def measure(lab):
    """(requests received so far by the lab, copies of its front that answer), from the gateway's status page."""
    text = urllib.request.urlopen(STATS, timeout=5).read().decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(text.lstrip("# "))))
    backend = f"lab-{lab}"
    total = next(int(r["req_tot"] or 0) for r in rows if r["pxname"] == backend and r["svname"] == "BACKEND")
    up = sum(1 for r in rows if r["pxname"] == backend and r["svname"] not in ("BACKEND", "FRONTEND")
             and r["status"].startswith("UP"))
    return total, up


def scale(ssh_port, copies):
    """Asks the lab's VM, over SSH through the gateway, to run that many copies of the front and of the back."""
    command = (f"cd /opt/app && sudo -n docker compose up -d --no-recreate "
               f"--scale front={copies} --scale back={copies} 2>&1 | tail -n 3")
    result = subprocess.run(
        ["ssh", "-i", str(LAB_DIR / "secrets" / "lab_ssh_key"), "-p", str(ssh_port),
         "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new", "-o", "LogLevel=ERROR",
         "deploy@127.0.0.1", command],
        capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        print(f"  scaling failed: {result.stderr.strip() or result.stdout.strip()}", file=sys.stderr)
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="Scale a lab's front and back from the load seen by the gateway.")
    parser.add_argument("--lab", default="demo")
    parser.add_argument("--target", type=float, default=20.0, help="requests per second one copy should handle")
    parser.add_argument("--interval", type=int, default=10, help="seconds between two measures")
    parser.add_argument("--cooldown", type=int, default=60, help="seconds of low load before a copy is removed")
    parser.add_argument("--once", action="store_true", help="measure and decide once, change nothing")
    args = parser.parse_args()

    settings = instance(args.lab)
    low = int(settings.get("replicas", 1))
    high = int(settings.get("max_replicas", low))
    ssh_port = int(settings["ssh_port"])
    print(f"lab {args.lab}: between {low} and {high} copies, {args.target:g} requests/s per copy, "
          f"measure every {args.interval}s, remove a copy after {args.cooldown}s of low load")

    last_total, copies = measure(args.lab)
    last_time = time.time()
    low_since = None
    while True:
        time.sleep(args.interval)
        total, copies = measure(args.lab)
        now = time.time()
        rate = max(0, total - last_total) / (now - last_time)
        last_total, last_time = total, now
        wanted = min(high, max(low, math.ceil(rate / args.target)))

        if wanted > copies:
            decision, new = f"scale up to {wanted}", wanted
            low_since = None
        elif wanted < copies:
            low_since = low_since or now
            waited = now - low_since
            if waited >= args.cooldown:
                decision, new = f"scale down to {copies - 1}", copies - 1
                low_since = now  # one copy at a time, then wait again
            else:
                decision, new = f"low load for {waited:.0f}s of {args.cooldown}s: keep {copies}", None
        else:
            decision, new = f"keep {copies}", None
            low_since = None

        print(f"{time.strftime('%H:%M:%S')}  {rate:6.1f} requests/s  {copies} copies up  -> {decision}")
        if args.once:
            break
        if new is not None:
            scale(ssh_port, new)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nstopped: the lab keeps the copies it has now")
