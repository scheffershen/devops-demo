#!/usr/bin/env python3
"""Exercise an isolated Compose deployment, its gateway and the deployed Alloy/Prometheus rules."""
import argparse
from collections import Counter
from http.client import HTTPException
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen
import uuid

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/replica-failover"


def wait_for(description, check, timeout=100):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(1)
    raise RuntimeError(f"Timed out waiting for {description}")


def haproxy(project):
    servers = [f"  server front{i} {project}-front-{i}:3000 check" for i in range(1, 4)]
    return """defaults
  mode http
  timeout connect 1s
  timeout client 5s
  timeout server 5s
  option redispatch
frontend visitors
  bind :8080
  default_backend fronts
backend fronts
  balance roundrobin
  option httpchk GET /health
  http-check expect status 200
  http-response set-header X-Replica %[srv_name]
""" + "\n".join(servers) + "\n"


def drill(directory, registry):
    project = "replica-drill-" + uuid.uuid4().hex[:12]
    metrics = directory / "metrics"
    metrics.mkdir()
    (directory / "haproxy.cfg").write_text(haproxy(project), encoding="utf-8")
    release = dict(line.split(": ", 1) for line in (ROOT / "releases/1.1.0.yml").read_text().splitlines()
                   if line and not line.startswith("#"))
    env = dict(os.environ, DRILL_PROJECT=project, DRILL_DIR=directory.as_posix(),
               DRILL_FIXTURES=FIXTURES.as_posix(), DRILL_RULES=(ROOT / "compose/ops/prometheus/rules").as_posix(),
               DRILL_ALLOY=(ROOT / "compose/agent/config.alloy").as_posix(), REGISTRY=registry,
               FRONT_TAG=release["front"], BACK_TAG=release["back"], FRONT_REPLICAS="3", BACK_REPLICAS="1",
               BRAND_NAME="Replica drill", DB_NAME="drill", DB_PASSWORD="disposable", S3_ACCESS_KEY="drill",
               S3_SECRET_KEY="disposable", S3_ENDPOINT="http://unused.invalid", S3_BUCKET="drill", S3_REGION="gra")
    cmd = ["docker", "compose", "-p", project, "-f", str(ROOT / "compose/prod/compose.yml"),
           "-f", str(FIXTURES / "compose.yml")]

    def compose(*args):
        return subprocess.check_output([*cmd, *args], env=env, text=True).strip()

    def collect():
        subprocess.run([sys.executable, str(ROOT / "scripts/replica-metrics.py"), project, str(metrics)], check=True)

    expected = [f'app_replicas_expected{{project="{project}",service="{service}"}} {count}'
                for service, count in (("front", 3), ("back", 1))]
    (metrics / "expected.prom").write_bytes(("\n".join(expected) + "\n").encode())
    try:
        compose("up", "-d", "--wait", "--wait-timeout", "120")
        compose("exec", "-T", "back", "php", "bin/migrate.php")
        gateway = f"http://{compose('port', 'gateway', '8080')}/versions"
        prometheus = f"http://{compose('port', 'prometheus', '9090')}/api/v1/query?"

        def query(expr):
            with urlopen(prometheus + urlencode({"query": expr}), timeout=3) as response:
                return json.load(response)["data"]["result"]

        def visitor():
            with urlopen(gateway, timeout=5) as response:
                body = json.load(response)
                if (body.get("front"), body.get("back"), body.get("database")) != (release["front"], release["back"], "ok"):
                    raise ValueError(f"unexpected /versions response: {body}")
                return response.headers["X-Replica"]

        def sample():
            try:
                return visitor()
            except (HTTPException, URLError, OSError, ValueError) as error:
                return f"FAILED {error}"

        selector = f'host="drill-site",project="{project}",service="front"'
        ready = f'app_replica_ready{{{selector}}} == 1'
        victim = f"{project}-front-2"
        alert = (f'ALERTS{{{selector},container="{victim}",alertname="AppReplicaUnavailable",'
                 'alertstate="firing"}')
        collect()
        wait_for("three ready replicas in Prometheus", lambda: len(query(ready)) == 3)
        wait_for("all three gateway routes", lambda: {sample() for _ in range(6)} == {"front1", "front2", "front3"})
        print("Baseline: Prometheus sees three ready fronts; HAProxy serves /versions through all three.", flush=True)

        # Sample in parallel with docker stop and every rule evaluation, including HAProxy's transition.
        samples = []
        done = threading.Event()

        def watch():
            while not done.is_set():
                samples.append(sample())
                done.wait(0.25)

        watcher = threading.Thread(target=watch)
        watcher.start()
        try:
            subprocess.run(["docker", "stop", victim], check=True, stdout=subprocess.DEVNULL)
            collect()
            after_stop = len(samples)
            last_collection = time.monotonic()

            def alert_firing():
                nonlocal last_collection
                if time.monotonic() - last_collection >= 30:
                    collect()
                    last_collection = time.monotonic()
                return bool(query(alert))

            wait_for("the stopped replica's firing alert", alert_firing, timeout=240)
            if len(query(ready)) != 2 or set(samples[after_stop:]) != {"front1", "front3"}:
                raise RuntimeError(f"Unexpected traffic or ready count during failure: {Counter(samples[after_stop:])}")
            print(f"Firing: AppReplicaUnavailable identifies {victim}. Two fronts remain ready.", flush=True)
        finally:
            done.set()
            watcher.join()
        if any(value not in {"front1", "front2", "front3"} for value in samples):
            raise RuntimeError(f"Gateway failure during the drill: {Counter(samples)}")
        print(f"Gateway: {len(samples)} successful requests across the failure; after stop: "
              f"{dict(Counter(samples[after_stop:]))}.", flush=True)

        subprocess.run(["docker", "start", victim], check=True, stdout=subprocess.DEVNULL)

        def restored():
            collect()
            return len(query(ready)) == 3 and not query(alert)

        wait_for("three ready replicas and a resolved alert", restored)
        wait_for("restored gateway rotation", lambda: {sample() for _ in range(6)} == {"front1", "front2", "front3"})
        print("Recovered: the alert cleared and all three replicas served /versions again.", flush=True)
    finally:
        compose("down", "--volumes", "--timeout", "3")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True, help="registry holding the app-lab release 1.1.0 images")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="replica-drill-") as directory:
        drill(Path(directory), args.registry)
