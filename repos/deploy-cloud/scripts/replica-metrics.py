#!/usr/bin/env python3
"""Publish a complete Docker snapshot for one site's Alloy textfile collector."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def collect(project):
    ids = subprocess.check_output([
        "docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={project}",
        "--filter", "label=com.docker.compose.oneoff=False",
    ], text=True).split()
    # Inspect only status and identity. Application credentials live in Config.Env.
    fields = ('{{index .Config.Labels "com.docker.compose.service"}} {{.Name}} '
              '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}')
    rows = subprocess.check_output(["docker", "inspect", "--format", fields, *ids],
                                   text=True).splitlines() if ids else []
    counts = {"front": 0, "back": 0}
    lines = ["# TYPE app_replica_ready gauge", "# TYPE app_replicas_observed gauge",
             "# TYPE app_replica_collection_timestamp_seconds gauge"]
    for row in rows:
        service, name, status, health = row.split()
        if service not in counts:
            continue
        counts[service] += 1
        labels = f'project={json.dumps(project)},service="{service}",container={json.dumps(name.lstrip("/"))}'
        ready = status == "running" and health in ("healthy", "none")
        lines.append(f'app_replica_ready{{{labels}}} {int(ready)}')
    for service, count in counts.items():
        lines.append(f'app_replicas_observed{{project={json.dumps(project)},service="{service}"}} {count}')
    lines.append(f'app_replica_collection_timestamp_seconds{{project={json.dumps(project)}}} {int(time.time())}')
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("directory", nargs="?", type=Path, default=Path("/var/lib/app-metrics"))
    args = parser.parse_args()
    snapshot = collect(args.project)
    with tempfile.NamedTemporaryFile(dir=args.directory, delete=False, mode="w", newline="\n") as temp:
        try:
            temp.write(snapshot)
            temp.close()
            os.chmod(temp.name, 0o644)
            os.replace(temp.name, args.directory / "replicas.prom")
        finally:
            Path(temp.name).unlink(missing_ok=True)
