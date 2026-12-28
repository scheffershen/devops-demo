# Setting up GitLab: `bootstrap.py` step by step

**English** · [中文](BOOTSTRAP.zh.md) · Back to [the tutorial](TUTORIAL.md)

`compose.yml` starts an **empty** GitLab: no group, no project, no password for the pipelines, no runner. One script
fills it: `devops-lab/bootstrap.py`. It is about 260 lines of plain Python, and it talks to GitLab the way a program
does, through its API. At the end it also gives the dev environment its database and bucket on the shared MySQL and
MinIO. This guide reads it block by block, shows where it fits in the first setup, and explains why
you can run it again at any time. You need no Python background.

| Block of the script | Lines | What it does in one sentence |
| --- | --- | --- |
| Reading `.env` | 1–35 | Loads the lab's passwords and admin token, and adds a missing password when needed |
| Talking to GitLab | 38–84 | Five small helper functions: send a request, stop on an error, create or update a variable |
| The dev environment | 87–144 | The database `app_dev` and the bucket `app-dev-media` on the shared services; `python bootstrap.py dev` runs only this |
| Settings, group, projects | 146–171 | Turns off public sign-up, creates the group `app-lab` with `back`, `front`, `deploy` and `updates`, and lets `deploy` merge only green merge requests |
| Two tokens | 173–196 | A bot that may commit in the deploy repo, and a read-only key to pull images |
| Production variables | 198–205 | The SSH key of the lab's server and the MinIO login, for the deploy pipeline |
| Databases and S3 | 207–229 | The shared MySQL's root password, then one password per database and one key per bucket, created once and never changed |
| Gateway | 231–244 | The lab's certificate authority, which signs the HTTPS certificate |
| Runner | 246–263 | Creates the runner in GitLab and writes its token to `secrets/runner_token`, then calls the dev block |

![What bootstrap.py reads, and what it creates](../diagrams/bootstrap-02-what-it-does.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (green: something stored, grey: GitLab and the
runner, purple: the script, yellow: you, red: danger). When the guide sends you to a page of GitLab, a screenshot
shows what the script made there, with a **📍 path** above it, the same path in its dark banner, and numbered red
boxes on what to click. Each step ends with a **cheatsheet** box; Steps 13 and 14 gather everything, and
[the compose guide](COMPOSE.md) explains the containers this script works with.

---

## Step 1 — Why a script, and three words

You could do everything this script does by clicking in GitLab: create a group, four projects, two tokens, fourteen
variables with the right options, a runner. That is about forty clicks, and one forgotten option (a variable not
**protected**, a token with too many rights) breaks the chain in a way that is hard to find. A script does the same
thing every time, says what it does, and can be read by the next person.

Three words are enough to follow it:

| Word | Meaning | In this script |
| --- | --- | --- |
| **API** | The door GitLab offers to programs: each action of the web pages is also a web address that a program can call | `http://127.0.0.1:8929/api/v4/groups`, `/projects`, `/variables`… |
| **Token** | A long password given to a program instead of a person. It has **scopes** (what it may do) and an expiry date | The admin token `LAB_ROOT_TOKEN`, and two tokens the script creates |
| **Idempotent** | Running it twice gives the same result as running it once | Every block first asks "does it exist?" and creates only what is missing |

> **Cheatsheet — step 1**
> - 🤖 **The script:** fills an empty GitLab through its API, as root, with `LAB_ROOT_TOKEN`
> - 🔁 **Idempotent:** look first, create only what is missing; safe to run again
> - ✅ **Remember:** a script is repeatable and readable; forty clicks are neither

---

## Step 2 — Where it fits: the first setup, in order

![The first setup of the lab, in order](../diagrams/bootstrap-01-first-setup.svg)

`bootstrap.py` is step 6 of 8. You will normally never do the other steps: the lab is already built. They are here
so you know what the script expects to find, and for the day you rebuild the lab from nothing (the README's
**Rebuild from nothing** section). Steps 1 to 5 and 7 use **Git Bash** (installed with Git for Windows), in
`devops-lab`.

**1. `.env`: the lab's own secrets.** Random values, written once:

```bash
r() { openssl rand -hex "$1"; }
cat > .env <<EOF
# Local lab secrets. Generated once; never commit, never reuse elsewhere.
GITLAB_ROOT_PASSWORD=Lab-$(r 12)
LAB_ROOT_TOKEN=glpat-$(r 10)
MINIO_ROOT_USER=applab
MINIO_ROOT_PASSWORD=$(r 16)
EOF
```

`LAB_ROOT_TOKEN` is chosen here, before GitLab knows it: step 5 tells GitLab to accept it. The shared MySQL's root
password, the database passwords and the S3 keys are not in this list: `bootstrap.py` adds them itself (Step 8).

**2. The SSH key of the lab's server.** The deploy pipeline uses it to log in to `app-demo-vm`:

```bash
ssh-keygen -q -t ed25519 -N "" -C "applab-deploy" -f secrets/lab_ssh_key
```

**3. The gateway's certificate authority.** The command is written in the script itself, in the comment above the
gateway block (lines 233–235). Join its three lines into one.

**4. Start GitLab and MinIO**, then wait until `docker compose ps` shows `(healthy)`:

```bash
docker compose up -d gitlab minio
```

**5. Give GitLab the admin token.** GitLab has no API yet for its very first token, so this one goes through
`gitlab-rails runner`, which runs a line of Ruby inside GitLab:

```bash
set -a; . ./.env; set +a
MSYS_NO_PATHCONV=1 docker exec -e T="$LAB_ROOT_TOKEN" applab-gitlab gitlab-rails runner "u = User.find_by_username('root'); t = u.personal_access_tokens.find_by(name: 'lab-setup') || u.personal_access_tokens.build(name: 'lab-setup', scopes: [:api, :read_repository, :write_repository, :create_runner], expires_at: 300.days.from_now); t.set_token(ENV['T']); t.save!; puts 'token saved, scopes: ' + t.scopes.join(',')"
```

The token goes in through the variable `T`, never on the command line, so it shows in no process list.
`MSYS_NO_PATHCONV=1` stops Git Bash from rewriting the arguments as Windows paths. The token lasts 300 days.

#### What `gitlab-rails runner` is

The name is confusing: it has nothing to do with **GitLab Runner**, the program that runs the pipeline jobs.

GitLab is a web application written in **Ruby**, with the **Ruby on Rails** framework. Inside the GitLab container,
the command `gitlab-rails` gives access to that application from the command line, and its `runner` subcommand
means: **start the GitLab application, run this piece of Ruby code inside it, then stop.** That code runs *as GitLab
itself*: it works directly on GitLab's users, tokens and projects, and on its database, with no web page, no API and
no login.

That is what step 5 needs. `bootstrap.py` talks to GitLab through its API, and the API wants a token. A token is
normally created in the web pages (**User settings › Access tokens**), by clicking. Code that runs inside GitLab needs
no token, so it can create the very first one; every later step then uses the API with it.

The command, piece by piece:

| Part | Meaning |
| --- | --- |
| `set -a; . ./.env; set +a` | Load the lines of `.env` as variables, so `$LAB_ROOT_TOKEN` holds the value chosen in step 1 |
| `docker exec … applab-gitlab` | Run a command inside the GitLab container |
| `-e T="$LAB_ROOT_TOKEN"` | Hand the token to the container as the variable `T`, never as text in the command |
| `u = User.find_by_username('root')` | Find the user `root` |
| `t = u.personal_access_tokens.find_by(name: 'lab-setup') \|\| u.personal_access_tokens.build(…)` | Take root's token named `lab-setup` if it exists; otherwise prepare a new one (`\|\|` means "or else") |
| `scopes: [:api, :read_repository, :write_repository, :create_runner]` | What the token may do: use the API, read and push repos, create runners |
| `expires_at: 300.days.from_now` | It expires in 300 days |
| `t.set_token(ENV['T'])` | Give it **exactly** the value of `.env`, instead of letting GitLab invent one |
| `t.save!` | Save it in GitLab's database (`!` = fail loudly if it cannot) |
| `puts 'token saved, scopes: ' + …` | Print a confirmation, never the token itself |

`set_token` is why the token can be chosen *before* GitLab exists: step 1 writes a random value into `.env`, and step 5
makes GitLab accept that exact value, so the secret is never copied from a web page by hand. And because the code
first looks for an existing `lab-setup` token, running step 5 again renews the same token instead of making a second
one: that is how an expired admin token is fixed (`HTTP 401`, Step 14).

Three things to keep in mind:

- **It is powerful.** Code run this way can change anything in GitLab, with no permission check. Only someone who can
  run commands inside the GitLab container can use it: in the lab, you.
- **It is slow.** It starts the whole GitLab application each time: expect 30 seconds to a minute before it prints.
- **There is a manual way.** Log in as `root`, open **User settings › Access tokens**, create a token with the same
  four scopes, and paste it into `.env` as `LAB_ROOT_TOKEN`.

In a real project, administrators use `gitlab-rails runner` (or its interactive cousin, `gitlab-rails console`) for
rare repairs and first setups; everyday tokens are made in the web pages or through the API.

| Name | What it is |
| --- | --- |
| `gitlab-rails runner` | A command that runs Ruby code inside the GitLab application (step 5) |
| GitLab Runner (`gitlab-runner`) | The program that runs pipeline jobs: the container `applab-runner` (step 7) |

**6. Run the script** (PowerShell or Git Bash), **then start the shared MySQL**, then run the script's dev part:

```powershell
python bootstrap.py
docker compose up -d mysql
python bootstrap.py dev     # once docker compose ps shows applab-mysql (healthy)
```

MySQL comes after the script, not with GitLab in item 4: its root password, `MYSQL_ROOT_PASSWORD`, is created by the
script in `.env`, and `compose.yml` reads it from there. MySQL takes that password once, at its very first start.
That is also why the first run ends with `skipped` for the dev environment: MySQL is not running yet. The last line
creates the dev environment's database and bucket once MySQL is up (Step 8).

**7. Register the runner** with the token the script wrote, then let it run two jobs at a time:

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm runner register --non-interactive --url http://localhost:8929 --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-network-mode host --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present
MSYS_NO_PATHCONV=1 docker compose run --rm --entrypoint sh runner -c "sed -i 's/^concurrent = .*/concurrent = 2/' /etc/gitlab-runner/config.toml"
docker compose up -d runner
```

These options are the `config.toml` described in [the compose guide](COMPOSE.md), Step 5.

**8. Push the four repos** from `repos/back`, `repos/front`, `repos/deploy` and `repos/updates`. The first three start
their first pipeline; a push to `updates` starts nothing ([the update bot](UPDATES.md), Step 3, needs a token first).

> **Cheatsheet — step 2**
> - 🧭 **Order:** `.env` → SSH key → gateway CA → start GitLab → admin token → **bootstrap.py** + start MySQL + **bootstrap.py dev** → runner → push
> - 🔑 **The admin token:** chosen in `.env`, given to GitLab with `gitlab-rails runner`, valid 300 days
> - ✅ **Remember:** only step 6 is meant to be run again; the others are done once

---

## Step 3 — The top of the script: reading `.env`

```python
#!/usr/bin/env python3
"""One-time setup of the lab's GitLab: group, projects, tokens, CI/CD variables and the runner token; then the dev
environment's database and bucket on the shared MySQL and MinIO.

Safe to run again: everything that already exists is kept.
...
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
```

- The first line (`#!`) tells Linux and macOS which program runs the file. Windows ignores it.
- The text between `"""` is the **docstring**: what the script is for. "Safe to run again" is its main promise. Its
  last two lines are the two ways to run it.
- The `import` lines load seven modules of Python's **standard library** (`subprocess` runs `docker`, `sys` reads
  the word `dev` after the script's name). Nothing to install with `pip`: any Python 3
  runs it.

```python
LAB = pathlib.Path(__file__).resolve().parent
ENV = dict(
    line.split("=", 1)
    for line in (LAB / ".env").read_text(encoding="utf-8").splitlines()
    if "=" in line and not line.startswith("#")
)
```

- `LAB` is the folder of the script (`devops-lab`), wherever you run it from.
- `ENV` reads `.env` line by line, skips comments and lines without `=`, and cuts each line **at the first `=`**:
  `MINIO_ROOT_USER=applab` becomes the pair `MINIO_ROOT_USER` → `applab`. The result is a **dictionary**: a table
  where `ENV["MINIO_ROOT_USER"]` gives `applab`.

```python
def ensure_secret(key):
    """Generates a password once and keeps it in .env, so a re-run never changes the password of a live database."""
    if not ENV.get(key):
        import secrets

        ENV[key] = secrets.token_hex(16)
        with (LAB / ".env").open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{key}={ENV[key]}\n")
    return ENV[key]
```

A **function** (`def`) is a named piece of code you can call again. This one returns the value of `key` from `.env`.
If it is missing, it makes one (`secrets.token_hex(16)`: 32 random hexadecimal characters) and **adds it at the end
of `.env`** (`"a"` = append). Next time the value is found and nothing changes.

> **Cheatsheet — step 3**
> - 📚 **No install:** only Python's standard library
> - 📄 **`.env` → `ENV`:** each `KEY=value` line becomes `ENV["KEY"]`
> - 🎲 **`ensure_secret`:** reads a password from `.env`, or creates it once and appends it there
> - ✅ **Remember:** `.env` is the only copy of the lab's secrets on your PC; never commit it

---

## Step 4 — Talking to GitLab: five helper functions

```python
API = "http://127.0.0.1:8929/api/v4"  # 127.0.0.1, not localhost: on Windows the IPv6 try (::1) stalls before falling back
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy", "updates"]
```

Three **constants**, written in capitals by habit. `127.0.0.1` instead of `localhost` saves a minute per request on
Windows: `localhost` is tried first as the IPv6 address `::1`, which the lab does not answer.

```python
def api(method, path, data=None, ok=(200, 201, 204)):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("PRIVATE-TOKEN", ENV["LAB_ROOT_TOKEN"])
    ...
    return res.status, (json.loads(raw) if raw else None)
```

`api` sends one request to GitLab and returns two things: the **HTTP status** and the answer.

- `method`: `GET` (read), `POST` (create), `PUT` (change).
- `data`: what to send, turned into **JSON**, the text format of the API.
- The header `PRIVATE-TOKEN` carries the admin token: that is how GitLab knows the request comes from root.
- It never crashes on an error: a missing group gives the status `404`, and the code that called `api` decides.

The HTTP statuses you will meet: `200` OK, `201` created, `204` done with nothing to return, `401` the token is
refused, `404` not found, `400` the request is wrong (the answer says why).

```python
def must(result, what):
    status, body = result
    if status not in (200, 201, 204):
        raise SystemExit(f"{what}: HTTP {status} {body}")
    return body
```

`must` wraps a call that **has to** work. If it fails, the script stops with a message such as
`create group: HTTP 401 {...}`. Stopping at the first failure keeps you from a half-built GitLab.

```python
def quote(path):
    return urllib.parse.quote(path, safe="")
```

The API names a project by its path, but `app-lab/back` contains a `/`, which would break the address. `quote`
turns it into `app-lab%2Fback`.

```python
def set_variable(scope, key, value, **options):
    payload = {"key": key, "value": value, **options}
    status, _ = api("GET", f"{scope}/variables/{key}")
    if status == 200:
        must(api("PUT", ...), ...)      # it exists: update it
    else:
        must(api("POST", ...), ...)     # it does not: create it

def has_variable(scope, key):
    return api("GET", f"{scope}/variables/{key}")[0] == 200
```

- `set_variable` **creates or updates** a CI/CD variable. `scope` is `/groups/<id>` or `/projects/<id>`.
  `**options` passes the options on as they are: `masked=True`, `protected=True`, `variable_type="file"`.
- `has_variable` only asks "does it exist?". The script uses it to **leave some variables alone** (Step 8).

> **Cheatsheet — step 4**
> - 📮 **`api`:** one request (`GET` read · `POST` create · `PUT` change), with the header `PRIVATE-TOKEN`
> - 🛑 **`must`:** stop at the first failure, with the status and GitLab's answer
> - 🔤 **`quote`:** `app-lab/back` → `app-lab%2Fback`
> - ✅ **Remember:** `set_variable` creates or updates; `has_variable` just looks

---

## Step 5 — Settings, group and projects: look first, then create

```python
print("Instance settings")
must(api("PUT", "/application/settings", {"signup_enabled": False, "auto_devops_enabled": False}), "settings")
```

Two settings of the whole GitLab, applied every time:

- `signup_enabled: False`: nobody can create an account from the login page. The lab has one user, `root`.
- `auto_devops_enabled: False`: GitLab's **Auto DevOps** would start a pipeline of its own in any project without a
  `.gitlab-ci.yml`. The lab wants only its own pipelines.

```python
print(f"Group {GROUP}")
status, group = api("GET", f"/groups/{GROUP}")
if status != 200:
    group = must(api("POST", "/groups", {"name": "App Lab", "path": GROUP, "visibility": "private"}), "create group")
gid = group["id"]
```

This is the **pattern of the whole script**: ask (`GET`); if the answer is not `200`, create (`POST`). Either way
the script ends up with the group, and keeps its number in `gid` for later requests.

![The pattern of the whole script: look first, then create](../diagrams/bootstrap-04-look-then-create.svg)

```python
for name in PROJECTS:
    status, project = api("GET", f"/projects/{quote(GROUP + '/' + name)}")
    if status != 200:
        project = must(api("POST", "/projects", {"name": name, "path": name, "namespace_id": gid,
                                                 "visibility": "private", "initialize_with_readme": False,
                                                 "container_registry_access_level": "enabled"}), ...)
```

A `for` loop does the same for the four projects. Three options matter:

- `visibility: private`: only members see the project.
- `initialize_with_readme: False`: the project starts **empty**, so the first `git push` of the local history is
  accepted as it is.
- `container_registry_access_level: enabled`: the project gets its image registry, where `image:build` pushes.

Then one setting for `deploy` alone, sent on every run:

```python
must(api("PUT", f"/projects/{ids['deploy']}", {"only_allow_merge_if_pipeline_succeeds": True}), "merge check of deploy")
```

This is GitLab's **Pipelines must succeed**: a merge request of the deploy repo can be merged only when its pipeline
(the job `validate`) is green. Without it, GitLab would only show the red mark and still offer **Merge**
([Checking before deploying](VALIDATE.md), Step 10).

What this block makes, as GitLab shows it (here after the repos were pushed):

📍 **App Lab**

![The group App Lab and its projects, created by the script](../img/01-group.png)

The picture is older than the project `updates`, which holds [the update bot](UPDATES.md).

> **Cheatsheet — step 5**
> - 🔒 **Settings:** no sign-up, no Auto DevOps, applied every run
> - 🔍 **The pattern:** `GET` → not `200`? → `POST`
> - 📦 **Projects:** private, empty, with a registry
> - 🔒 **deploy:** merges only when its pipeline is green
> - ✅ **Remember:** `gid` and `ids` keep the numbers GitLab gave, for the next requests

---

## Step 6 — Two tokens, each with the smallest rights

### The pipeline bot: `DEPLOY_REPO_TOKEN`

```python
token = must(api("POST", f"/projects/{ids['deploy']}/access_tokens",
                 {"name": "pipeline-bot", "scopes": ["api"], "access_level": 40,
                  "expires_at": ENV.get("TOKEN_EXPIRY", "2027-09-01")}), "create project access token")
set_variable(f"/groups/{gid}", "DEPLOY_REPO_TOKEN", token["token"], masked=True, protected=False)
```

The job `staging:bump` of back and front must commit `staging.yml` **in another repo**, the deploy repo. Its own job
token cannot do that, so the script creates a **project access token**: a bot member of the deploy project only.

- `access_level: 40` = Maintainer of `deploy`, and of nothing else.
- `expires_at`: `2027-09-01`, unless `.env` has a line `TOKEN_EXPIRY=…`.
- It is stored as a **group** variable, so both `back` and `front` receive it.
- `masked=True`: hidden in job logs. `protected=False`: `staging:bump` runs on the branch `dev`, which is not
  protected. A protected variable would never reach it.

### The read-only registry key: `REGISTRY_PULL_USER` / `REGISTRY_PULL_TOKEN`

```python
pull_token = must(api("POST", f"/groups/{gid}/deploy_tokens",
                      {"name": "registry-pull", "scopes": ["read_registry"]}), "create deploy token")
set_variable(deploy_project, "REGISTRY_PULL_USER", pull_token["username"], masked=False, protected=True)
set_variable(deploy_project, "REGISTRY_PULL_TOKEN", pull_token["token"], masked=True, protected=True)
```

Staging and the lab must **download** images, never push them. A **deploy token** with the one scope
`read_registry` does exactly that, for every project of the group. The deploy scripts log in with it
(`registry_login` in `repos/deploy/scripts/lib.sh`). It is `protected`: only pipelines of `main` receive it.

Both blocks start with `has_variable(...)`: if the variable exists, the script prints `already set` and creates no
second token.

![Three tokens: where each lives, who uses it, what it may do](../diagrams/bootstrap-05-tokens.svg)

The bot at work: every `chore(staging)` commit of the deploy repo is written by `pipeline-bot`, with the token this
block created.

📍 **App Lab › deploy › Code › Commits**

![Commits of the deploy repo, written by pipeline-bot](../img/07-deploy-commits.png)

> **Cheatsheet — step 6**
> - 🤖 **pipeline-bot:** project access token, Maintainer of `deploy` only → group variable `DEPLOY_REPO_TOKEN`,
>   masked, not protected (it runs on `dev`)
> - 📥 **registry-pull:** deploy token, `read_registry` only → `REGISTRY_PULL_*` in `deploy`, protected
> - ✅ **Remember:** each program gets its own token, with the smallest rights that work

---

## Step 7 — The production variables

```python
private_key = (LAB / "secrets" / "lab_ssh_key").read_text(encoding="utf-8").replace("\r\n", "\n")
public_key = (LAB / "secrets" / "lab_ssh_key.pub").read_text(encoding="utf-8").strip()
set_variable(deploy_project, "PROD_DEPLOY_SSH_KEY", private_key, variable_type="file", protected=True)
set_variable(deploy_project, "PROD_DEPLOY_SSH_PUBLIC_KEY", public_key, protected=True)
set_variable(deploy_project, "MINIO_ROOT_USER", ENV["MINIO_ROOT_USER"], protected=True)
set_variable(deploy_project, "MINIO_ROOT_PASSWORD", ENV["MINIO_ROOT_PASSWORD"], masked=True, protected=True)
```

- `.replace("\r\n", "\n")`: Windows may save files with `\r\n` line endings; an SSH key with them is refused.
  This keeps `\n` only.
- `variable_type="file"`: a **File** variable. GitLab writes the value into a temporary file and gives the job the
  file's **path**. `ssh -i` wants a file, so that is what it gets.
- A File variable cannot be masked: GitLab cannot hide a multi-line value in a log. It is still `protected`.
- The MinIO login lets Terraform create the buckets, users and policies (the jobs `storage:staging` and
  `demo:infra`).

These four lines run with `set_variable` and no `has_variable` before them, so **every run sends the values again**
from your files. If you replace the SSH key in `secrets/`, a run of the script updates GitLab.

The variables as GitLab shows them, with their labels: `PROD_DEPLOY_SSH_KEY` is **File** and **Protected**, the
passwords and tokens are **Masked** too.

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![The CI/CD variables of the deploy project, with their labels](../img/19-variables.png)

> **Cheatsheet — step 7**
> - 📁 **File variable:** the job gets a file path; used for the SSH key (and the gateway CA)
> - ↩️ **`\r\n` → `\n`:** Windows line endings would break the key
> - 🔄 **Sent again every run:** the files on your PC are the truth for these four
> - ✅ **Remember:** `protected=True` = only pipelines of `main` receive them

---

## Step 8 — Database passwords and S3 keys: created once, never changed

The lab has **one shared MySQL**, the container `applab-mysql` of `compose.yml`, with one database and one user per
environment (`app_staging`, `app_demo`). The block starts with the server's own password:

```python
print("Shared MySQL root password")
set_variable(deploy_project, "MYSQL_ROOT_PASSWORD", ensure_secret("MYSQL_ROOT_PASSWORD"), masked=True, protected=True)
```

- `ensure_secret` creates `MYSQL_ROOT_PASSWORD` once and keeps it in `.env`, where `compose.yml` reads it to start
  MySQL (Step 2, item 6).
- `set_variable` with no `has_variable` before it: like the MinIO login, it is **sent again on every run**. Terraform
  uses it in the jobs `storage:staging` and `<lab>:infra` to create each environment's database and user.

Then one password per environment's database user:

```python
print("Database passwords")
for key in ("STAGING_DB_PASSWORD", "PROD_DEMO_DB_PASSWORD"):
    if has_variable(deploy_project, key):
        print(f"  variable {key}: already set")
    else:
        set_variable(deploy_project, key, ensure_secret(key), masked=True, protected=True)
```

Two passwords: the users `app_staging` and `app_demo`. The comment above the block gives the reason for
`has_variable` here:

> The user's password is created once and never updated: the back and the user created by Terraform must always
> agree.

The password lives in two places: Terraform gives it to the database user, and the deployment gives it to the back.
If the script changed the variable later, the back could get a new password that the user in MySQL does not have,
and MySQL would refuse it.

There are no `root` passwords per environment any more: staging and the lab used to have a MySQL each, with
`STAGING_DB_ROOT_PASSWORD` and `PROD_DEMO_DB_ROOT_PASSWORD`. The script no longer creates them, and they have been
deleted from GitLab.

The two S3 keys (`STAGING_S3_SECRET`, `PROD_DEMO_S3_SECRET`) follow the same rule. Terraform gives each key to the
environment's MinIO user, and the deployment gives the same key to the back, so both always agree.

`ensure_secret(key)` (Step 3) makes each value and keeps it in `.env`: you can find it there if you ever need it.

![Why a database password is created once and never changed](../diagrams/bootstrap-06-db-password-once.svg)

### The dev environment: its own database and bucket

Staging and the labs get their database and bucket from Terraform, in their pipelines. The dev environment
([the dev environment](DEV.md)) has no pipeline, so the script makes them, at the end of every run, or alone with
`python bootstrap.py dev`:

```python
def dev_setup():
    print("Dev environment (database app_dev, bucket app-dev-media)")
    if not (ready("applab-mysql", "healthy") and ready("applab-minio", "running")):
        print("  skipped: the shared MySQL and MinIO are not running yet; in devops-lab/:")
        ...
        return
    ok, out = docker("exec", "-i", "applab-mysql", "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot',
                     stdin=DEV_DB_SQL)
    ...
    ok, out = docker("exec", "-i", "applab-minio", "sh", "-c", script, stdin=DEV_S3_POLICY)
```

- `ready(...)` asks Docker for the state of each container. Before MySQL is `healthy`, the block prints `skipped` and
  the run goes on: that is what happens on the first run (Step 2, item 6).
- `docker exec -i applab-mysql …` runs the `mysql` client **inside** the MySQL container, as `root`, with the
  container's own `MYSQL_ROOT_PASSWORD`. `DEV_DB_SQL`, sent on its input, is three statements: `CREATE DATABASE IF
  NOT EXISTS app_dev`, `CREATE USER IF NOT EXISTS 'app_dev'` with the password `dev-password`, and `GRANT ALL ON
  app_dev.*`, on that database only.
- `docker exec -i applab-minio …` runs `mc` inside the MinIO container, with its ready-made alias `local` (the root
  login): the bucket `app-dev-media`, a policy that opens that bucket only, the user `app-dev` with the key
  `dev-secret-key`, and the policy attached to it.
- No secret passes through the script: each container uses its own root login. The dev user and key are dummy values,
  written in the dev stack's file in plain text, because the dev stack is local and holds no real data.
- Every statement says "if it does not exist" (or does the same thing again), so a second run changes nothing. After
  a reset of the dev data (drop `app_dev`, empty the bucket), `python bootstrap.py dev` makes them again. It does not
  need GitLab: `dev` stops the script before the first call to the API.

> **Cheatsheet — step 8**
> - 🐬 **MYSQL_ROOT_PASSWORD:** the shared MySQL's root password, kept in `.env`, sent again every run
> - 🗄️ **2 database passwords** and 🪣 **2 S3 keys**, masked and protected
> - 🧪 **Dev environment:** `app_dev` and `app-dev-media` with `docker exec`; `python bootstrap.py dev` alone, GitLab may be off
> - 🧊 **Created once:** `has_variable` → `already set`; a new value would lock the back out
> - ✅ **Remember:** to change one, change it in the database or in MinIO **and** in GitLab, together

---

## Step 9 — The gateway's certificate authority

```python
ca_key, ca_cert = LAB / "secrets" / "gateway_ca.key", LAB / "secrets" / "gateway_ca.crt"
if ca_key.exists() and ca_cert.exists():
    for key, path in (("GATEWAY_CA_KEY", ca_key), ("GATEWAY_CA_CERT", ca_cert)):
        pem = "\n".join(path.read_text(encoding="utf-8").splitlines()) + "\n"  # LF only, whatever the checkout did
        set_variable(deploy_project, key, pem, variable_type="file", protected=True)
else:
    print("  secrets/gateway_ca.key or .crt missing: create them with the openssl command above, then run again")
```

The job `gateway:apply` signs one HTTPS certificate for `staging.localhost` and `demo.localhost` with the lab's own
**certificate authority** (CA). The script sends its key and its certificate as two File variables.

- The line endings are made `\n` again, for the same reason as the SSH key.
- If the two files are missing, the script **does not stop**: it says how to create them, and goes on. Run it again
  once they exist.

> **Cheatsheet — step 9**
> - 🔏 **GATEWAY_CA_KEY / GATEWAY_CA_CERT:** File variables, protected, sent again every run
> - ⚠️ **Files missing:** a message, not a failure; create them, run again
> - ✅ **Remember:** the openssl command is in the script's comment, lines 233–235

---

## Step 10 — The runner's token

```python
token_file = LAB / "secrets" / "runner_token"
if token_file.exists():
    print("  token already created (secrets/runner_token)")
else:
    runner = must(api("POST", "/user/runners",
                      {"runner_type": "instance_type", "description": "applab-runner (local PC)",
                       "tag_list": "back-runner,front-runner,staging-runner,deploy-runner", "run_untagged": False}),
                  "create runner")
    token_file.write_text(runner["token"], encoding="utf-8")
```

A runner is created in two halves: **GitLab** first gets an entry for it (this block), then the **runner program** is
registered with the token of that entry (Step 2, item 7).

- `instance_type`: a runner for every project of this GitLab.
- `tag_list`: the four tags. A job runs on this runner only if the runner has every tag the job asks for.
- `run_untagged: False`: a job with no tag is never picked. Every job of the lab names its runner.
- The token is written to `secrets/runner_token`, which git ignores. Here the test is the **file**, not GitLab: if
  you delete the file, the next run creates a **second** runner, and the old one stays in **Admin ▸ CI/CD ▸ Runners**
  until you delete it.

![A runner is made of two halves](../diagrams/bootstrap-07-runner-halves.svg)

Once both halves exist, GitLab shows the runner online, with the four tags of `tag_list`:

📍 **Admin › CI/CD › Runners**

![The lab's runner, online, with its four tags](../img/20-runner.png)

> **Cheatsheet — step 10**
> - 🏃 **Two halves:** an entry in GitLab (this block), then `gitlab-runner register` with its token
> - 🏷️ **Tags:** `back-runner`, `front-runner`, `staging-runner`, `deploy-runner`; untagged jobs never run
> - ✅ **Remember:** delete `secrets/runner_token` only when you want a new runner

---

## Step 11 — Running it again

![Running bootstrap.py again: what happens to each thing](../diagrams/bootstrap-03-run-again.svg)

This is the real output of a second run on the finished lab:

```
Instance settings
Group app-lab
Project back: exists
Project front: exists
Project deploy: exists
Merge check of deploy: Pipelines must succeed
Token of the pipeline bot (DEPLOY_REPO_TOKEN)
  already set
Read-only registry token (REGISTRY_PULL_USER / REGISTRY_PULL_TOKEN)
  already set
Production variables
  variable PROD_DEPLOY_SSH_KEY: updated
  variable PROD_DEPLOY_SSH_PUBLIC_KEY: updated
  variable MINIO_ROOT_USER: updated
  variable MINIO_ROOT_PASSWORD: updated
Shared MySQL root password
  variable MYSQL_ROOT_PASSWORD: updated
Database passwords
  variable STAGING_DB_PASSWORD: already set
  variable PROD_DEMO_DB_PASSWORD: already set
S3 secret keys
  variable STAGING_S3_SECRET: already set
  variable PROD_DEMO_S3_SECRET: already set
Gateway certificate authority
  variable GATEWAY_CA_KEY: updated
  variable GATEWAY_CA_CERT: updated
Runner
  token already created (secrets/runner_token)
Dev environment (database app_dev, bucket app-dev-media)
  database app_dev and user app_dev: ready
  bucket app-dev-media and user app-dev: ready
Done.
```

- `exists` / `already set` / `token already created`: kept as they are.
- `Merge check of deploy`: the setting of Step 5, sent again; it changes nothing when it is already on.
- `ready`: the dev database and bucket exist, made now or kept from before (Step 8).
- `updated`: sent again from your files. With unchanged files, the values in GitLab do not change.
- The output shows **names only**. The script never prints a password or a token.

So you can run it whenever you are unsure the setup is complete: it fills in only what is missing.

> **Cheatsheet — step 11**
> - ✅ **already set / exists:** kept · 🔄 **updated:** sent again from your files
> - 🙈 **Output:** names only, never a value
> - ✅ **Remember:** in doubt, run it again

---

## Step 12 — Try it yourself

Run these in PowerShell, in `devops-lab`. None of them breaks anything.

1. **Run it.** `python bootstrap.py`. Compare with Step 11: which lines say `updated`, and why?
2. **See what it made.** In GitLab, open 📍 **App Lab › deploy › Settings › CI/CD › Variables**: 13 variables,
   all created by the script (the two old `*_DB_ROOT_PASSWORD` of Step 8 are gone). Check which are
   **Masked**, which are **Protected**, which are of type **File**. Then 📍 **App Lab › Settings › CI/CD ›
   Variables** for the group: one, `DEPLOY_REPO_TOKEN`.
3. **Find the bot.** 📍 **App Lab › deploy › Settings › Access tokens** lists `pipeline-bot` and its expiry date.
   Then open 📍 **App Lab › deploy › Code › Commits**: the commits on `staging.yml` are made by that bot.
4. **Call the API yourself**, like `api()` does:
   ```powershell
   $token = (Select-String '^LAB_ROOT_TOKEN=' .env).Line.Split('=', 2)[1]
   Invoke-RestMethod -Headers @{ 'PRIVATE-TOKEN' = $token } http://127.0.0.1:8929/api/v4/groups/app-lab/projects | Select-Object name, web_url
   ```
   The token stays in the variable `$token`: it is never printed.
5. **Add your own variable.** Add one line in the "Production variables" block:
   ```python
   set_variable(deploy_project, "LAB_GREETING", "hello", protected=False)
   ```
   Run the script: `variable LAB_GREETING: created`. Run it again: `updated`. Find it in GitLab, then delete it there
   and remove the line from the script.

---

## Step 13 — Key ideas

| Idea | Meaning | In the lab |
| --- | --- | --- |
| API | Web addresses a program calls instead of clicking | `http://127.0.0.1:8929/api/v4` |
| `gitlab-rails runner` | Runs Ruby code inside the GitLab application, with no API and no token | step 5: the first token |
| Personal access token | A token that acts as a user | `LAB_ROOT_TOKEN` (`lab-setup`, as root) |
| Project access token | A bot member of one project | `pipeline-bot` → `DEPLOY_REPO_TOKEN` |
| Deploy token | Read-only access to the registry (or the repos) | `registry-pull` → `REGISTRY_PULL_*` |
| Runner authentication token | Links a runner program to its entry in GitLab | `secrets/runner_token` |
| Scope | What a token may do | `api`, `read_registry` |
| Group / project variable | Given to the jobs of every project of the group / of one project | `DEPLOY_REPO_TOKEN` / the variables of `deploy` |
| Masked | Hidden in job logs | passwords, tokens, S3 keys |
| Protected | Given only to pipelines of protected branches (`main`) | every variable of `deploy` |
| File variable | The job gets a file path instead of the value | SSH key, gateway CA |
| Idempotent | Running it again changes nothing that is already right | the whole script |

---

## Step 14 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `FileNotFoundError: ... .env` | The script cannot find `.env` | Create it (Step 2, item 1); it must be next to `bootstrap.py` |
| `KeyError: 'LAB_ROOT_TOKEN'` | `.env` has no such line | Add it, then give it to GitLab (Step 2, item 5) |
| `URLError: ... refused` or a timeout | GitLab is stopped or still starting | `docker compose up -d`, wait for `(healthy)` |
| `settings: HTTP 401` | GitLab refuses the admin token: wrong, or expired after 300 days | Run Step 2, item 5 again: it renews the token |
| Step 2, item 5 prints nothing for a minute | `gitlab-rails runner` starts the whole GitLab application first | Wait; it prints `token saved, scopes: …` |
| `FileNotFoundError: ... lab_ssh_key` | The SSH key was never created | Step 2, item 2 |
| `create variable …: HTTP 400 … masked` | A masked value must be one line of at least 8 characters, without unusual characters | Use a hexadecimal value, as `ensure_secret` does |
| A new database password in `.env` changes nothing | The variable is `already set`, on purpose | Change it in MySQL and in GitLab together, or rebuild the environment |
| `docker compose up -d` warns `The "MYSQL_ROOT_PASSWORD" variable is not set`, and `applab-mysql` keeps restarting | MySQL was started before the script created its root password | Run `python bootstrap.py`, then `docker compose up -d mysql` (Step 2, item 6) |
| `Dev environment …` then `skipped: the shared MySQL and MinIO are not running yet` | `applab-mysql` is stopped or still starting, or `applab-minio` is stopped | `docker compose up -d mysql minio`, wait for `(healthy)`, then `python bootstrap.py dev` |
| `staging:bump` fails with 401 after September 2027 | `pipeline-bot` has expired | Delete `DEPLOY_REPO_TOKEN` in the group's variables (📍 App Lab › Settings › CI/CD › Variables), run the script: a new bot is created |
| Two runners in 📍 Admin › CI/CD › Runners | `secrets/runner_token` was deleted, and the script created another | Delete the old one in GitLab |

---

## In a real project

A real GitLab is set up once by an administrator and changes slowly, so the same work is usually done with
**Terraform** (its GitLab provider describes groups, projects, variables and runners as code) or kept in a reviewed
script like this one. Secrets do not come from a file on a laptop but from a vault (for example
`https://vault.example.com`), and tokens are renewed on a schedule before they expire. The ideas stay the same:
one token per program with the smallest rights, protected variables for production, File variables for keys, and a
setup you can run again without fear.
