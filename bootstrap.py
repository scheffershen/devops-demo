#!/usr/bin/env python3
"""One-time setup of the lab's GitLab: group, projects, tokens, CI/CD variables and the runner token; then the dev
environment's database and bucket on the shared MySQL and MinIO.

Safe to run again: everything that already exists is kept.
Reads devops-lab/.env (LAB_ROOT_TOKEN = admin token created with gitlab-rails) and the SSH key in secrets/.
Prints names only, never a secret value.

    python bootstrap.py        everything
    python bootstrap.py dev    the dev environment's database and bucket only (GitLab may be stopped)
"""
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

LAB = pathlib.Path(__file__).resolve().parent
ENV = dict(
    line.split("=", 1)
    for line in (LAB / ".env").read_text(encoding="utf-8").splitlines()
    if "=" in line and not line.startswith("#")
)

def ensure_secret(key):
    """Generates a password once and keeps it in .env, so a re-run never changes the password of a live database."""
    if not ENV.get(key):
        import secrets

        ENV[key] = secrets.token_hex(16)
        with (LAB / ".env").open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{key}={ENV[key]}\n")
    return ENV[key]


API = "http://127.0.0.1:8929/api/v4"  # 127.0.0.1, not localhost: on Windows the IPv6 try (::1) stalls before falling back
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy", "updates"]


def api(method, path, data=None, ok=(200, 201, 204)):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("PRIVATE-TOKEN", ENV["LAB_ROOT_TOKEN"])
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            raw = res.read()
            return res.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as err:
        raw = err.read()
        if err.code in ok:
            return err.code, None
        return err.code, (json.loads(raw) if raw.startswith((b"{", b"[")) else raw.decode(errors="replace"))


def must(result, what):
    status, body = result
    if status not in (200, 201, 204):
        raise SystemExit(f"{what}: HTTP {status} {body}")
    return body


def quote(path):
    return urllib.parse.quote(path, safe="")


def set_variable(scope, key, value, **options):
    """scope = '/groups/<id>' or '/projects/<id>'. Creates the variable, or updates it if it exists."""
    payload = {"key": key, "value": value, **options}
    status, _ = api("GET", f"{scope}/variables/{key}")
    if status == 200:
        must(api("PUT", f"{scope}/variables/{key}", payload), f"update variable {key}")
        print(f"  variable {key}: updated")
    else:
        must(api("POST", f"{scope}/variables", payload), f"create variable {key}")
        print(f"  variable {key}: created")


def has_variable(scope, key):
    return api("GET", f"{scope}/variables/{key}")[0] == 200


# ── Dev environment: its own database and bucket on the shared services (repos/docker-compose.yml) ──
# Like Terraform does for staging and the labs, but with docker exec: each container uses its own root login (MySQL's
# MYSQL_ROOT_PASSWORD, MinIO's ready-made mc alias "local"), so no secret passes through this script. The dev user
# and key get dummy values: the dev stack is local and holds no real data, and it never sees a root password.
DEV_DB_SQL = """
CREATE DATABASE IF NOT EXISTS app_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'app_dev'@'%' IDENTIFIED BY 'dev-password';
GRANT ALL ON app_dev.* TO 'app_dev'@'%';
"""
DEV_S3_POLICY = json.dumps({"Version": "2012-10-17", "Statement": [
    {"Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation"], "Resource": ["arn:aws:s3:::app-dev-media"]},
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
     "Resource": ["arn:aws:s3:::app-dev-media/*"]},
]})


def docker(*args, stdin=None):
    """Runs docker, returns (ok, output). The output is shown on failure: it never holds a secret here."""
    try:
        res = subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        return False, "docker not found"
    return res.returncode == 0, (res.stdout + res.stderr).strip()


def ready(container, health):
    ok, state = docker("inspect", "-f", "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}",
                       container)
    return ok and state == health


def dev_setup():
    print("Dev environment (database app_dev, bucket app-dev-media)")
    if not (ready("applab-mysql", "healthy") and ready("applab-minio", "running")):
        print("  skipped: the shared MySQL and MinIO are not running yet; in devops-lab/:")
        print("  docker compose up -d mysql minio, wait until applab-mysql is (healthy), then: python bootstrap.py dev")
        return
    ok, out = docker("exec", "-i", "applab-mysql", "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot',
                     stdin=DEV_DB_SQL)
    if not ok:
        raise SystemExit(f"  database app_dev: failed\n{out}")
    print("  database app_dev and user app_dev: ready")
    script = """set -e
cat > /tmp/app-dev-media.json
mc mb --ignore-existing local/app-dev-media >/dev/null
mc admin policy create local app-dev-media /tmp/app-dev-media.json >/dev/null
mc admin user add local app-dev dev-secret-key >/dev/null
mc admin policy attach local app-dev-media --user app-dev >/dev/null 2>&1 || true
rm -f /tmp/app-dev-media.json"""
    ok, out = docker("exec", "-i", "applab-minio", "sh", "-c", script, stdin=DEV_S3_POLICY)
    if not ok:
        raise SystemExit(f"  bucket app-dev-media: failed\n{out}")
    print("  bucket app-dev-media and user app-dev: ready")


if sys.argv[1:] == ["dev"]:
    dev_setup()
    raise SystemExit(0)

print("Instance settings")
must(api("PUT", "/application/settings", {"signup_enabled": False, "auto_devops_enabled": False}), "settings")

print(f"Group {GROUP}")
status, group = api("GET", f"/groups/{GROUP}")
if status != 200:
    group = must(api("POST", "/groups", {"name": "App Lab", "path": GROUP, "visibility": "private"}), "create group")
gid = group["id"]

ids = {}
for name in PROJECTS:
    status, project = api("GET", f"/projects/{quote(GROUP + '/' + name)}")
    if status != 200:
        project = must(
            api("POST", "/projects", {"name": name, "path": name, "namespace_id": gid, "visibility": "private",
                                      "initialize_with_readme": False, "container_registry_access_level": "enabled"}),
            f"create project {name}",
        )
        print(f"Project {name}: created")
    else:
        print(f"Project {name}: exists")
    ids[name] = project["id"]

# ── deploy: a merge request can be merged only when its pipeline (the job validate) is green ──────
print("Merge check of deploy: Pipelines must succeed")
must(api("PUT", f"/projects/{ids['deploy']}", {"only_allow_merge_if_pipeline_succeeds": True}), "merge check of deploy")

# ── staging:bump : a bot of the deploy project, allowed to commit staging.yml on main ─────────────
print("Token of the pipeline bot (DEPLOY_REPO_TOKEN)")
if has_variable(f"/groups/{gid}", "DEPLOY_REPO_TOKEN"):
    print("  already set")
else:
    token = must(
        api("POST", f"/projects/{ids['deploy']}/access_tokens",
            {"name": "pipeline-bot", "scopes": ["api"], "access_level": 40, "expires_at": ENV.get("TOKEN_EXPIRY", "2027-09-01")}),
        "create project access token",
    )
    set_variable(f"/groups/{gid}", "DEPLOY_REPO_TOKEN", token["token"], masked=True, protected=False)

# ── Registry: a read-only deploy token, used by the servers to pull images ─────────────────────────
print("Read-only registry token (REGISTRY_PULL_USER / REGISTRY_PULL_TOKEN)")
deploy_project = f"/projects/{ids['deploy']}"
if has_variable(deploy_project, "REGISTRY_PULL_TOKEN"):
    print("  already set")
else:
    pull_token = must(
        api("POST", f"/groups/{gid}/deploy_tokens", {"name": "registry-pull", "scopes": ["read_registry"]}),
        "create deploy token",
    )
    set_variable(deploy_project, "REGISTRY_PULL_USER", pull_token["username"], masked=False, protected=True)
    set_variable(deploy_project, "REGISTRY_PULL_TOKEN", pull_token["token"], masked=True, protected=True)

# ── Production variables of the deploy project (protected: only pipelines of main receive them) ──
print("Production variables")
private_key = (LAB / "secrets" / "lab_ssh_key").read_text(encoding="utf-8").replace("\r\n", "\n")
public_key = (LAB / "secrets" / "lab_ssh_key.pub").read_text(encoding="utf-8").strip()
set_variable(deploy_project, "PROD_DEPLOY_SSH_KEY", private_key, variable_type="file", protected=True)
set_variable(deploy_project, "PROD_DEPLOY_SSH_PUBLIC_KEY", public_key, protected=True)
set_variable(deploy_project, "MINIO_ROOT_USER", ENV["MINIO_ROOT_USER"], protected=True)
set_variable(deploy_project, "MINIO_ROOT_PASSWORD", ENV["MINIO_ROOT_PASSWORD"], masked=True, protected=True)

# ── Databases: one shared MySQL (applab-mysql, devops-lab/compose.yml), one database and one user per environment ──
# The root password belongs to the shared server: compose.yml reads it from .env, and Terraform uses it (CI/CD
# variable) to create each environment's database and user. The user's password is created once and never updated:
# the back and the user created by Terraform must always agree.
print("Shared MySQL root password")
set_variable(deploy_project, "MYSQL_ROOT_PASSWORD", ensure_secret("MYSQL_ROOT_PASSWORD"), masked=True, protected=True)
print("Database passwords")
for key in ("STAGING_DB_PASSWORD", "PROD_DEMO_DB_PASSWORD"):
    if has_variable(deploy_project, key):
        print(f"  variable {key}: already set")
    else:
        set_variable(deploy_project, key, ensure_secret(key), masked=True, protected=True)

# ── Storage: one S3 key per environment ────────────────────────────────────────────────────────────
# Terraform creates, per environment, a user named app-staging / app-<lab> whose policy reaches that environment's
# bucket only; this is the user's secret key. Created once: the pipeline gives it to the user (Terraform) and to
# the back (Ansible / Compose), so both always agree.
print("S3 secret keys")
for key in ("STAGING_S3_SECRET", "PROD_DEMO_S3_SECRET"):
    if has_variable(deploy_project, key):
        print(f"  variable {key}: already set")
    else:
        set_variable(deploy_project, key, ensure_secret(key), masked=True, protected=True)

# ── Gateway: the lab's own certificate authority, used to sign the HTTPS certificate of the gateway ──
# Create it once (Git Bash):
#   MSYS_NO_PATHCONV=1 openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650
#     -subj "/CN=App Lab local CA" -addext "basicConstraints=critical,CA:TRUE"
#     -addext "keyUsage=critical,keyCertSign,cRLSign" -keyout secrets/gateway_ca.key -out secrets/gateway_ca.crt
# (one command: join the three lines)
print("Gateway certificate authority")
ca_key, ca_cert = LAB / "secrets" / "gateway_ca.key", LAB / "secrets" / "gateway_ca.crt"
if ca_key.exists() and ca_cert.exists():
    for key, path in (("GATEWAY_CA_KEY", ca_key), ("GATEWAY_CA_CERT", ca_cert)):
        pem = "\n".join(path.read_text(encoding="utf-8").splitlines()) + "\n"  # LF only, whatever the checkout did
        set_variable(deploy_project, key, pem, variable_type="file", protected=True)
else:
    print("  secrets/gateway_ca.key or .crt missing: create them with the openssl command above, then run again")

# ── Runner: one machine, registered with the four tags the real project spreads over four runners ──
print("Runner")
token_file = LAB / "secrets" / "runner_token"
if token_file.exists():
    print("  token already created (secrets/runner_token)")
else:
    runner = must(
        api("POST", "/user/runners",
            {"runner_type": "instance_type", "description": "applab-runner (local PC)",
             "tag_list": "back-runner,front-runner,staging-runner,deploy-runner", "run_untagged": False}),
        "create runner",
    )
    token_file.write_text(runner["token"], encoding="utf-8")
    print("  created, token written to secrets/runner_token")

dev_setup()

print("Done.")
