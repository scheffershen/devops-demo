#!/usr/bin/env python3
"""Shows the latest pipelines of the three lab projects and their jobs.

  python status.py              latest pipeline of each project
  python status.py --wait       same, repeated until nothing is running any more (max 15 min)
  python status.py --log back image:build      end of the log of that job in the latest pipeline of `back`
  python status.py --play deploy demo:lancer [KEY=VALUE ...]   click a manual job (like the ▸ button)
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

LAB = pathlib.Path(__file__).resolve().parent
ENV = dict(
    line.split("=", 1)
    for line in (LAB / ".env").read_text(encoding="utf-8").splitlines()
    if "=" in line and not line.startswith("#")
)
API = "http://127.0.0.1:8929/api/v4"
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy"]
BUSY = {"created", "waiting_for_resource", "preparing", "pending", "running"}


def api(path, method="GET", data=None, raw=False):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("PRIVATE-TOKEN", ENV["LAB_ROOT_TOKEN"])
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            content = res.read()
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{method} {path}: HTTP {err.code} {err.read().decode(errors='replace')[:300]}")
    return content.decode(errors="replace") if raw else json.loads(content or b"null")


def pid(name):
    return urllib.parse.quote(f"{GROUP}/{name}", safe="")


def latest(name, count=1):
    return api(f"/projects/{pid(name)}/pipelines?per_page={count}")


def jobs(name, pipeline_id):
    return sorted(api(f"/projects/{pid(name)}/pipelines/{pipeline_id}/jobs?per_page=100"), key=lambda j: j["id"])


def show():
    busy = False
    for name in PROJECTS:
        for p in latest(name, 2):
            print(f"{name:9} #{p['id']:<4} {p['ref']:6} {p['sha'][:8]}  {p['status']}")
            for j in jobs(name, p["id"]):
                # A manual job waiting for its click is not "running": the chain behind it stays `created`.
                waiting_click = j["status"] in ("manual", "skipped", "created") and p["status"] not in BUSY
                if j["status"] in BUSY and not waiting_click:
                    busy = True
                print(f"            {j['stage']:10} {j['name']:16} {j['status']}")
    return busy


def find_job(project, job_name):
    for p in latest(project, 5):
        for j in jobs(project, p["id"]):
            if j["name"] == job_name:
                return j
    raise SystemExit(f"no job {job_name} in the last pipelines of {project}")


# A log can hold characters that a Windows pipe or file cannot encode (the table of image:scan): show "?", do not stop.
sys.stdout.reconfigure(errors="replace")

args = sys.argv[1:]
if args[:1] == ["--log"]:
    job = find_job(args[1], args[2])
    log = api(f"/projects/{pid(args[1])}/jobs/{job['id']}/trace", raw=True)
    print(f"--- {args[1]} {job['name']} #{job['id']} ({job['status']})")
    print("\n".join(log.splitlines()[-int(args[3]) if len(args) > 3 else -60:]))
elif args[:1] == ["--play"]:
    job = find_job(args[1], args[2])
    variables = [{"key": k, "value": v} for k, v in (pair.split("=", 1) for pair in args[3:])]
    api(f"/projects/{pid(args[1])}/jobs/{job['id']}/play", "POST", {"job_variables_attributes": variables})
    print(f"played {args[2]} (job #{job['id']}) with {len(variables)} variable(s)")
elif args[:1] == ["--wait"]:
    deadline = time.time() + 15 * 60
    while True:
        print(time.strftime("--- %H:%M:%S"))
        if not show() or time.time() > deadline:
            break
        time.sleep(20)
else:
    show()
