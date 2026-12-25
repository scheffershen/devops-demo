#!/usr/bin/env python3
"""Job `<lab>:autoscale`, in a scheduled pipeline: decides how many VMs a lab runs, from how busy they are
(guide AUTOSCALE-VMS). The same loop as devops-lab/autoscale.py, with VMs in place of copies:

  1. measure   Terraform's state (kept in GitLab) says which VMs exist; Prometheus, on the ops VM, says which of them
               serve (app_replica_ready) and how busy their CPUs were, averaged over WINDOW minutes.
  2. decide    VMs wanted = VMs up x busy / --target, rounded up, kept between min_vms and max_vms.
               More VMs at once. Fewer: one at a time, after --cooldown minutes of low load on the same VMs.
  3. act       writes lancer.env, as <lab>:lancer does: <lab>:infra, <lab>:socle and <lab>:deployer do the rest.

It changes the number of VMs, never the release: a release or a setting merged and not launched yet waits for a person.
A VM that exists and does not serve gets the chain again, with the same number.
Any doubt decides nothing: no lancer.env is left, and the three jobs that follow do not start.

  python3 scripts/autoscale-vms.py demo [--target 60] [--cooldown 30]
  python3 scripts/autoscale-vms.py demo --count      only prints how many VMs the state holds (prod-chaine.sh)
  python3 scripts/autoscale-vms.py demo --settings   only prints the fingerprint of what a launch sends (prod-chaine.sh)
Reads CI_JOB_TOKEN (for the state), never prints it. PLAN_SEULEMENT=1 in the schedule: decides, and applies nothing.
"""
import argparse
import base64
import glob
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TARGET = 60     # % busy: what one VM should carry. The rest is room for the minutes a new VM takes
WINDOW = 10     # minutes: the average that one measure covers
COOLDOWN = 30   # minutes of low load, and of an unchanged set of VMs, before one is removed
STEP = 60       # seconds between two points of the last COOLDOWN minutes
PROMETHEUS = "http://{ops_ip}:9090"
SITE = "https://{host}"
FILE = Path("lancer.env")

# Per VM: how busy its CPUs were; how many of its fronts were ready in the last 3 minutes, by a fresh Docker snapshot.
BUSY = '100 * (1 - avg by (host) (rate(node_cpu_seconds_total{{job="node", mode="idle", host=~"{hosts}"}}[{window}m])))'
READY = ('sum by (host) (max_over_time(app_replica_ready{{job="node", project="{project}", service="front"}}[3m])) '
         'and on (host) (time() - app_replica_collection_timestamp_seconds{{job="node", project="{project}"}} < 180)')
# The fingerprint a person's launch left on the lab's first VM (ansible/deployer.yml); its value is the launch's time.
LAUNCHED = 'app_lab_launched{{job="node", lab="{lab}"}}'

# What a launch sends to the VMs, besides the lines of instance.yml that are not about the number of VMs.
NUMBER_KEYS = ("vms", "min_vms", "max_vms", "autoscale")
SENT = ("releases/{release}.yml", "ansible/socle.yml", "ansible/deployer.yml", "ansible/tasks/*", "ansible/templates/*",
        "compose/agent/*", "compose/mysql/*", "compose/prod/*", "scripts/db-backup.sh", "scripts/offsite-backup.py",
        "scripts/replica-metrics.py", "scripts/check-gateway-replicas.py")


class Nothing(Exception):
    """An answer that is missing, partial or odd: nothing is decided."""


def flat(path, separator=":"):
    """The flat `key: value` lines of a file (or KEY=value, for site.env), as a dictionary."""
    values = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if separator in line and not line.startswith(("#", " ")):
            key, value = line.split(separator, 1)
            values.setdefault(key.strip(), re.sub(r"\s*#.*$", "", value).strip().strip("\"'"))
    return values


# -- 1. measure --------------------------------------------------------------------------------------------------------
class NoRedirect(urllib.request.HTTPRedirectHandler):
    """The job's token goes to GitLab only: an answer that sends elsewhere is an error."""
    def redirect_request(self, *args):
        return None


def get(what, url, headers=None):
    """(HTTP status, JSON body or None) of a GET. No answer, or one that is not JSON: Nothing."""
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=15) as answer:
            body = answer.read()
            return answer.status, json.loads(body) if body.strip() else None
    except urllib.error.HTTPError as error:
        return error.code, None
    except (OSError, ValueError, http.client.HTTPException) as error:
        raise Nothing(f"{what} gives no valid answer ({type(error).__name__})") from None


def existing(lab):
    """The VMs of the lab in Terraform's state, in order: [(name, marked to be made again)]. [] when there is no state."""
    token = base64.b64encode(f'gitlab-ci-token:{os.environ["CI_JOB_TOKEN"]}'.encode()).decode()
    status, state = get("Terraform's state in GitLab", f'{os.environ["CI_API_V4_URL"]}/projects/'
                        f'{os.environ["CI_PROJECT_ID"]}/terraform/state/{lab}', {"Authorization": f"Basic {token}"})
    if status in (204, 404):
        return []
    if status != 200 or not isinstance(state, dict) or state.get("version") != 4:
        raise Nothing(f"Terraform's state cannot be read (HTTP {status})")
    found = {}
    for resource in state["resources"]:
        if resource["mode"] != "managed" or resource["type"] != "vsphere_virtual_machine":
            continue
        # module.instance alone is a VM older than `count` (guide SCALE-VMS): number 0.
        place = re.fullmatch(r"module\.instance(?:\[(\d+)\])?", resource.get("module", ""))
        number = int(place[1] or 0) if place else None
        instances = resource["instances"]
        if number is None or number in found or not instances:
            raise Nothing("Terraform's state holds a VM this lab does not know")
        # "tainted", or more than one object for one place: the next plan destroys and creates.
        again = len(instances) > 1 or instances[0].get("status") == "tainted" or "deposed" in instances[0]
        found[number] = (instances[0]["attributes"]["name"], again)
    vms = [found[number] for number in sorted(found)]
    if [name for name, _ in vms] != [vm_name(lab, number) for number in range(len(found))]:
        raise Nothing("the VMs of Terraform's state are not numbered or named one after the other")
    return vms


def vm_name(lab, number):
    return f"app-{lab}" if number == 0 else f"app-{lab}-{number + 1}"


def ask(prometheus, path, **parameters):
    """The `result` of a Prometheus answer: only a whole one (a warning means that a part may be missing)."""
    status, answer = get("Prometheus", f"{prometheus}/api/v1/{path}?{urllib.parse.urlencode(parameters)}")
    if status != 200 or not isinstance(answer, dict) or answer.get("status") != "success" or answer.get("warnings"):
        raise Nothing(f"Prometheus did not give a whole answer (HTTP {status})")
    return answer["data"]["result"]


def last_minutes(prometheus, query, minutes, now):
    """The query, minute by minute, up to now: one dictionary {host: value} per point, the oldest first."""
    start = now - minutes * 60
    points = [{} for _ in range(minutes + 1)]
    for series in ask(prometheus, "query_range", query=query, start=start, end=now, step=STEP):
        for moment, value in series["values"]:
            place = round((float(moment) - start) / STEP)
            if not 0 <= place <= minutes:
                raise Nothing("Prometheus answers for another moment than the one asked")
            points[place][series["metric"]["host"]] = float(value)
    return points


def average(point, names):
    """How busy the lab's VMs were at one point, in %; None when one of them is missing or its number makes no sense."""
    values = [point.get(name, math.nan) for name in names]
    if not all(-5 <= value <= 105 for value in values):     # rate() may pass 0 and 100 by a little
        return None
    return min(100.0, max(0.0, sum(values) / len(values)))


def minutes_true(answers):
    """For how many minutes, back from now, every point says yes. A gap says no."""
    count = 0
    while count < len(answers) and answers[-1 - count]:
        count += 1
    return max(0, count - 1)


# -- before acting: what waits for a person -----------------------------------------------------------------------------
def fingerprint(lab, settings):
    """A short hash of everything a launch sends to the VMs, but the number of VMs."""
    digest = hashlib.sha256(json.dumps({key: value for key, value in settings.items() if key not in NUMBER_KEYS},
                                       sort_keys=True).encode())
    for pattern in SENT:
        for path in sorted(glob.glob(pattern.format(release=settings["release"]))):
            digest.update(f"\n{path}\n".encode() + Path(path).read_bytes())
    return digest.hexdigest()[:12]


def waiting(lab, settings, prometheus):
    """Why the chain cannot start by itself: what it would deploy is not what a person launched last. None: it can."""
    release = flat(f'releases/{settings["release"]}.yml')
    status, serves = get("the site", SITE.format(host=settings["host"]) + "/versions")
    if status != 200 or not isinstance(serves, dict):
        raise Nothing(f"the site does not say which release it serves (/versions, HTTP {status})")
    if (serves.get("front"), serves.get("back")) != (release["front"], release["back"]):
        return f'a release waits for a person: {settings["release"]}'
    launches = ask(prometheus, "query", query=LAUNCHED.format(lab=lab))
    if not launches:
        return f"no launch is known yet: a person clicks {lab}:lancer once"
    last = max(launches, key=lambda series: float(series["value"][1]))
    if last["metric"].get("settings") != fingerprint(lab, settings):
        return "a change of the lab's settings waits for a person"
    return None


# -- 3. act --------------------------------------------------------------------------------------------------------------
def write(lab, act, vms=None, retire=False):
    """lancer.env, read by the three jobs of the chain. Not to act = APP_MODE=plan: they look, and change nothing."""
    lines = [f"APP_LAB={lab}", f'APP_MODE={"appliquer" if act and os.environ.get("PLAN_SEULEMENT") != "1" else "plan"}']
    if vms is not None:
        lines += [f"APP_VMS={vms}"] + ["APP_RETIRER_VM=1"] * retire + [f"APP_DATE={int(time.time())}"]
    FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("  lancer.env: " + " · ".join(lines))


def scale(lab, args):
    settings = flat(f"clients/{lab}/instance.yml")
    if settings.get("autoscale") != "on":
        print(f"lab {lab}: no line `autoscale: on` in clients/{lab}/instance.yml: nothing to decide")
        return write(lab, act=False)
    low, high = int(settings["min_vms"]), int(settings["max_vms"])
    prometheus = PROMETHEUS.format(ops_ip=flat("site.env", "=")["OPS_IP"])
    print(f"lab {lab}: between {low} and {high} VMs, {args.target:g} % busy per VM, measure over {WINDOW} min, "
          f"remove a VM after {args.cooldown} min of low load")

    vms = existing(lab)
    names, up = [name for name, _ in vms], len(vms)
    if not vms:
        raise Nothing(f"no VM in Terraform's state: a person clicks {lab}:lancer first")
    for name, again in vms:
        if again:
            raise Nothing(f"Terraform will destroy {name} and make it again: a person reads the plan, then launches "
                          f"{lab}:lancer with PROD_REPLACE_VM=1")
    if up > high:
        raise Nothing(f"{up} VMs exist, more than max_vms ({high}): a person looks")
    print(f"  Terraform's state: {up} VMs: {', '.join(names)}")

    now = int(time.time())
    ready = [{host for host, fronts in point.items() if fronts >= 1} for point in
             last_minutes(prometheus, READY.format(project=f"app-prod-{lab}"), args.cooldown, now)]
    if not ready[-1]:
        raise Nothing("Prometheus knows no VM that serves: the monitoring or the whole site is down, a person looks")
    absent = [name for name in names if name not in ready[-1]]
    clock = time.strftime("%H:%M:%S", time.localtime(now))
    if absent:
        # The last chain stopped half way (a VM made, its socle or its deployment failed), or a VM fell since.
        line, decision, new = f"{clock}  {up - len(absent)} of {up} VMs up", f"keep {up}, again: {', '.join(absent)} not ready", up
    else:
        load = [average(point, names) for point in
                last_minutes(prometheus, BUSY.format(hosts="|".join(names), window=WINDOW), args.cooldown, now)]
        busy = load[-1]
        if busy is None:
            raise Nothing("Prometheus does not know how busy every VM is")
        print(f"  Prometheus {prometheus.removeprefix('http://')}: {up} VMs up, {busy:.1f} % busy over {WINDOW} min")

        # -- 2. decide -------------------------------------------------------------------------------------------------
        asked = math.ceil(up * busy / args.target)
        wanted = min(high, max(low, asked))
        ceiling = f" ({asked} wanted: the ceiling)" if asked > high else ""
        if wanted > up:
            decision, new = f"scale up to {wanted}{ceiling}", wanted
        elif wanted < up:
            low_for = minutes_true([b is not None and max(low, math.ceil(up * b / args.target)) < up for b in load])
            calm_for = minutes_true([hosts == set(names) for hosts in ready])
            print(f"  last {args.cooldown} min: low load for {low_for} min · {up} VMs, unchanged for {calm_for} min")
            if min(low_for, calm_for) >= args.cooldown:
                decision, new = f"scale down to {up - 1}", up - 1
            elif low_for < args.cooldown:
                decision, new = f"low load for {low_for} min of {args.cooldown} min: keep {up}", None
            else:
                decision, new = f"{up} VMs for {calm_for} min of {args.cooldown} min: keep {up}", None
        else:
            decision, new = f"keep {up}{ceiling}", None
        line = f"{clock}  {busy:6.1f} % busy  {up} VMs up"

    reason = waiting(lab, settings, prometheus) if new is not None else None
    if reason:
        decision, new = f"keep {up}: {reason} (not done: {decision})", None
    print(f"{line}  -> {decision}")
    write(lab, new is not None, up if new is None else new, retire=new is not None and new < up)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Decide how many VMs a lab runs, from how busy they are.")
    parser.add_argument("lab")
    parser.add_argument("--target", type=float, default=TARGET, help="%% busy one VM should carry")
    parser.add_argument("--cooldown", type=int, default=COOLDOWN, help="minutes of low load before a VM is removed")
    parser.add_argument("--count", action="store_true", help="print how many VMs Terraform's state holds")
    parser.add_argument("--settings", action="store_true", help="print the fingerprint of what a launch sends")
    args = parser.parse_args(argv)
    if not 1 <= args.target <= 100 or not 1 <= args.cooldown <= 1440:
        parser.error("--target goes from 1 to 100 (%), --cooldown from 1 to 1440 (minutes)")
    try:
        if args.count:
            print(len(existing(args.lab)))
        elif args.settings:
            print(fingerprint(args.lab, flat(f"clients/{args.lab}/instance.yml")))
        else:
            FILE.unlink(missing_ok=True)
            if os.environ.get("PLAN_SEULEMENT", "") not in ("", "0", "1"):
                raise Nothing("PLAN_SEULEMENT must be 0 or 1")
            scale(args.lab, args)
    except Nothing as doubt:
        sys.exit(f"NOTHING IS DECIDED: {doubt}")
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, OSError) as error:
        sys.exit(f"NOTHING IS DECIDED: an answer or a file is not as expected ({type(error).__name__}: {error})")


if __name__ == "__main__":
    main()
