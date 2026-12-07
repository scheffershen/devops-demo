# Checking before deploying: `validate.sh` step by step

**English** · [中文](VALIDATE.zh.md) · Back to [the tutorial](TUTORIAL.md)

The deploy repo holds files that decide what runs where: which versions go to staging, which labs exist, how the
gateway routes visitors. A typo in one of them could break a deployment halfway, on a real server. `validate.sh`
reads every one of these files and checks them **before** anything is deployed, in about 5 seconds, without touching
a server and without any secret. This guide explains each of its six checks, runs it for real, and breaks a copy of
the repo on purpose so you can see every error message. You need no shell background.

| How | Command or action | What it does |
| --- | --- | --- |
| On your PC | `docker run … sh scripts/validate.sh` (Step 3) | Checks your files before you commit |
| Push a branch or open a merge request | `git push` | A pipeline with the single job `validate` |
| Push on `main` | `git push` (or merge) | `validate` first; the deployment starts only if it is green |

![validate.sh: six checks, in order, without touching a server](../diagrams/validate-01-six-checks.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, purple: the checks and the
pipeline, grey: the gateway, green: success, red: an error). Each step ends with a **cheatsheet** box; Step 13
gathers every command. The script is `repos/deploy/scripts/validate.sh`; the guide [The deploy repo](DEPLOY.md)
explains the files it checks.

---

## Step 1 — Why check before deploying?

Imagine `staging.yml` says `front: sha-ce78123` (one character missing). Without a check, the pipeline would start
the deployment, ask the registry for an image that does not exist, and fail in the middle, with staging half
updated. With `validate`, the same mistake turns the pipeline red in its **first** job, before anything moved.

This idea has a name: **fail fast**. Cheap checks run first, on every change; slow and risky work (servers,
databases, deployments) runs only after them. It is spell-checking a letter before printing a thousand copies.

`validate.sh` can only check what files **say**, not whether the servers will agree: it does not know if an image
really exists in the registry, or if a port is free on your PC. Those are found later, by the jobs that do the work.

> **Cheatsheet — step 1**
> - 🚦 **Fail fast:** cheap checks first, servers after
> - 📄 **Checks files:** what they say, not what servers will do
> - ✅ **Remember:** a red `validate` means nothing was touched

---

## Step 2 — What it reads, and what it needs

| File | What is checked |
| --- | --- |
| `staging.yml` | The two tags of the pair on staging (check 1) |
| `releases/*.yml` | The tags of every release (check 2) |
| `clients/<lab>/instance.yml` | Every lab's settings (check 3) |
| `.gitlab-ci.yml` | That every lab has its jobs (check 3) |
| `compose/staging/compose.yml`, `compose/prod/compose.yml` | No `latest`, and a valid Compose file (checks 4 and 5) |
| `scripts/gateway-render.sh` | The gateway configuration it writes (check 6) |

It needs only the tools of a small Linux: `sh`, `grep`, `sed`, plus `docker` (to ask Docker Compose and HAProxy for
their opinion) and `openssl` (for check 6). It needs **no secret**: no password, no key, no token. That is why it can
run on any branch and any merge request, even from someone who may not deploy.

It also uses two helpers from `scripts/lib.sh`: `yaml_get FILE KEY` reads one `key: value` line, and `title TEXT`
prints a visible step title like `===== clients =====`.

> **Cheatsheet — step 2**
> - 📄 **Reads:** staging.yml, releases/, clients/, compose/, gateway-render.sh, .gitlab-ci.yml
> - 🧰 **Needs:** sh, grep, sed, docker, openssl
> - 🔓 **No secret:** safe on every branch
> - ✅ **Remember:** helpers come from `scripts/lib.sh`

---

## Step 3 — Run it on your PC

In PowerShell, in `repos/deploy`:

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
```

| Part | Meaning |
| --- | --- |
| `docker run --rm` | Start a throw-away container, deleted at the end |
| `-v "${PWD}:/repo" -w /repo` | Show it the current folder as `/repo`, and start there |
| `-v /var/run/docker.sock:…` | Let it talk to your Docker, to run Compose and HAProxy |
| `docker:29.9.3-cli` | The same image as the pipeline's job: the same tools, the same result |
| `apk add --no-cache openssl` | Add `openssl`, as the job does before the script |
| `sh scripts/validate.sh` | The script itself |

Why a container rather than Git Bash? The pipeline runs the script in exactly this image, so a green run here means
a green job there. In Git Bash, check 6 also breaks: the Windows `openssl` does not understand paths like `/tmp/…`.

The real output on the repo as it is:

```
===== staging.yml =====
front: sha-ce78123c
back: sha-d07c2d11

===== releases =====
releases/1.0.0.yml ok
releases/1.1.0.yml ok

===== clients =====
demo ok (release 1.1.0)

===== no 'latest' in compose files =====
ok

===== docker compose config =====
compose/staging ok
compose/prod ok

===== gateway configuration =====
backend no-site
backend staging
backend lab-demo
listen ssh-demo

Everything is valid.
```

Each `=====` title is one check. The last line, `Everything is valid.`, and the exit code `0` (PowerShell shows it in
`$LASTEXITCODE`) are what the pipeline looks at.

> **Cheatsheet — step 3**
> - 🐳 **Run:** the `docker run … docker:29.9.3-cli … validate.sh` line, in `repos/deploy`
> - 🧪 **Same image as the job:** same result
> - ✅ **Remember:** `Everything is valid.` + exit code 0 = green

---

## Step 4 — Checks 1 and 2: pinned tags

Every image tag in `staging.yml` and in `releases/*.yml` must look like one of two shapes:

| Shape | Example | Meaning |
| --- | --- | --- |
| `sha-` + 8 hexadecimal characters | `sha-ce78123c` | The image built from that commit |
| `vX.Y.Z` | `v1.1.0` | A released version |

Anything else is refused, and above all **`latest`**. `latest` is a label that moves: today it points to one image,
tomorrow to another. A deployment of `latest` cannot be repeated, cannot be rolled back, and nobody can say what is
running. A pinned tag always means the same image.

Here is what happens with `front: latest` in `staging.yml` (a broken copy of the repo, real output):

```
===== staging.yml =====
front: latest
ERROR: staging.yml: front: 'latest' is not sha-<8 hex> or vX.Y.Z (never latest)
back: sha-d07c2d11
```

> **Cheatsheet — step 4**
> - 🏷️ **Allowed:** `sha-xxxxxxxx` or `vX.Y.Z`
> - 🚫 **Never:** `latest`, which moves
> - ✅ **Remember:** a pinned tag can be repeated and rolled back

---

## Step 5 — Check 3: each lab's file

For every folder under `clients/`, the script reads `instance.yml` and checks:

| Rule | Why |
| --- | --- |
| The keys `name`, `release`, `vm_template`, `ssh_port`, `host`, `bucket` exist | Every deployment job reads them |
| `releases/<release>.yml` exists | The lab would deploy a version nobody wrote down |
| `host` is a host name: lower case letters, digits, dashes, dots | The gateway and the certificate need a real name |
| `ssh_port` is a number from 1024 to 65535 | Lower ports are reserved for the system |
| `bucket` is a valid S3 name: 3 to 63 lower case letters, digits, dots, dashes | MinIO refuses other names |
| `1 <= replicas <= max_replicas <= 8` (both optional, 1 by default) | The gateway has 8 places per site |
| `.gitlab-ci.yml` contains `lab: <lab>` | Without it, the lab has no deployment button |
| The host, the port and the bucket are not used by anything else | Step 6 |

A broken copy with four mistakes in `clients/demo/instance.yml` (`release: 1.2.0`, `host: Demo.Localhost`,
`ssh_port: 8404`, `replicas: 9`), real output:

```
===== clients =====
ERROR: demo: release '1.2.0' has no file releases/1.2.0.yml
ERROR: demo: host 'Demo.Localhost' is not a host name (lower case letters, digits, dashes, dots)
ERROR: demo: ssh_port 8404 is already used on the gateway
ERROR: demo: replicas '9' and max_replicas '4' must be numbers with 1 <= replicas <= max_replicas <= 8
demo: 4 error(s)
```

Two things to notice:

- **All four mistakes are reported at once.** The script does not stop at the first error: it counts them and goes
  on, so you fix everything in one go.
- **The last line sums up the lab:** `demo: 4 error(s)`. A lab without mistakes ends with `demo ok (release 1.1.0)`
  instead, and a release file the same way (`releases/1.1.0.yml ok`).

> **Cheatsheet — step 5**
> - 📋 **Required keys:** name, release, vm_template, ssh_port, host, bucket
> - 🔢 **Ranges:** ports 1024–65535 · replicas 1 to 8
> - 🧾 **Release file and CI include** must exist
> - ✅ **Remember:** each lab ends with `<lab> ok` or `<lab>: N error(s)`

---

## Step 6 — Nothing used twice

![Three lists of what is already taken: a lab may not reuse a value](../diagrams/validate-03-already-used.svg)

Two sites with the same name, or two labs behind the same gateway port, would hide each other. So the script keeps
three lists of what is already taken, and adds each lab's values after checking it:

| List | Starts with | Why these |
| --- | --- | --- |
| Host names | `staging.localhost` | Staging's site |
| Gateway ports | `80`, `443`, `8404` | The gateway's web ports and its status page |
| Buckets | `app-staging-media` | Staging's bucket |

That is why `ssh_port: 8404` was refused in Step 5: the status page already uses it.

A classic mistake when adding a lab is to copy an existing folder and forget to change it. A broken copy with
`clients/demo2` copied from `clients/demo`, real output:

```
===== clients =====
demo ok (release 1.1.0)
ERROR: demo2: host 'demo.localhost' is already used by another site
ERROR: demo2: ssh_port 2222 is already used on the gateway
ERROR: demo2: bucket 'app-demo-media' is already used by another environment
demo2: 4 error(s)
ERROR: demo2: no include of ci/labo.yml with 'lab: demo2' in .gitlab-ci.yml
```

(The fourth `ERROR` line arrives after the summary only because the two output streams are mixed on screen: Step 9.)

Four errors, one per thing to do: a new host, a new port, a new bucket, and the lab's line in `.gitlab-ci.yml`
([The deploy repo](DEPLOY.md) lists every step of adding a lab).

> **Cheatsheet — step 6**
> - 📒 **Three lists:** hosts, gateway ports, buckets
> - 🚫 **Taken from the start:** staging.localhost · 80, 443, 8404 · app-staging-media
> - ✅ **Remember:** a copied lab folder needs a new host, port and bucket

---

## Step 7 — Checks 4 and 5: the Compose files

**Check 4** searches `compose/` for any `image: …:latest`, for the reason of Step 4.

**Check 5** asks Docker Compose itself whether each file is valid:

```
docker compose -f compose/staging/compose.yml config -q
```

`config` reads the file, fills in the variables and checks its shape; `-q` (quiet) prints nothing when all is well.
The real values (passwords, tags) only exist during a deployment, so the script gives **fake** ones, like
`BACK_TAG=sha-00000000` and `DB_PASSWORD=x`: enough to check the shape, without any secret.

A broken copy with an image pinned to `latest` in `compose/prod/compose.yml`, and a **tab** instead of spaces before
`back:` in `compose/staging/compose.yml`, real output:

```
===== no 'latest' in compose files =====
compose/prod/compose.yml:12:    image: busybox:latest

ERROR: an image is pinned to latest
===== docker compose config =====
yaml: line 8: found character that cannot start any token
ERROR: compose/staging/compose.yml is invalid
compose/prod ok
```

`found character that cannot start any token` is YAML's way of saying "a tab": YAML allows only spaces for indentation.
Line 8 is where to look.

> **Cheatsheet — step 7**
> - 🔍 **Check 4:** no `image: …:latest` in `compose/`
> - 🐳 **Check 5:** `docker compose config -q` with fake values
> - ✅ **Remember:** "cannot start any token" = a tab in YAML

---

## Step 8 — Check 6: the gateway's configuration

The gateway's configuration is not stored in the repo: `scripts/gateway-render.sh` **writes** it from the labs'
files ([Writing the gateway's configuration](GATEWAY-RENDER.md)). Check 6 makes sure HAProxy will accept what it
writes:

1. Write the configuration to a temporary file.
2. Make a throw-away certificate with `openssl` (HAProxy refuses to read a configuration whose certificate file is
   missing; the real certificate never leaves the gateway).
3. Start the gateway's own image, `haproxy:3.0-alpine`, and run `haproxy -c` (c for "check"): it reads the
   configuration and stops, without starting anything.
4. If HAProxy is happy, print the routes it found (`backend …`, `listen …`).

The files travel to the HAProxy container through its input rather than through a shared folder: the container is
started by your Docker, next to the job's container, and cannot see the job's folder.

**Check 6 runs only when checks 1 to 5 found nothing**, otherwise it prints `skipped: fix the errors above first`:
a broken lab file would produce a broken configuration, and the HAProxy messages would only repeat the first error.

A broken copy with a typo in `scripts/gateway-render.sh` (`balance roundrbin`), real output:

```
===== gateway configuration =====
[NOTICE]   (1) : haproxy version is 3.0.31-f286fee
[ALERT]    (1) : config : parsing [/tmp/haproxy.cfg:61] : balance only supports 'roundrobin', 'static-rr', 'leastconn', … options.
[ALERT]    (1) : config : parsing [/tmp/haproxy.cfg:68] : balance only supports 'roundrobin', 'static-rr', 'leastconn', … options.
[ALERT]    (1) : config : Error(s) found in configuration file : /tmp/haproxy.cfg
[ALERT]    (1) : config : Fatal errors found in configuration.
ERROR: HAProxy refuses the configuration written by scripts/gateway-render.sh
```

The line numbers (61, 68) are lines of the **written** configuration, not of `gateway-render.sh`. To see that file,
print it:

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
```

Line 61 is `balance` in the route `staging`, line 68 the same in `lab-demo`: one typo in the template, two broken
routes.

> **Cheatsheet — step 8**
> - 🧩 **Render** with gateway-render.sh, then **`haproxy -c`** in the gateway's image
> - 🔐 **Throw-away certificate:** the real one stays on the gateway
> - ⏭️ **Skipped** while checks 1–5 have errors
> - ✅ **Remember:** HAProxy's line numbers point into the written file

---

## Step 9 — Reading the result

At the end, the script either prints `Everything is valid.` and stops with exit code **0**, or prints
`N error(s).` and stops with exit code **1**. GitLab marks a job green or red from that number alone.

`ERROR` lines go to the error stream (`stderr`) and the other lines to the normal stream (`stdout`). A terminal shows
both, but not always in the order they were written. In one of the broken runs the count came out early:

```
===== docker compose config =====
compose/staging ok
5 error(s).
compose/prod ok
```

Nothing is wrong: the count is still the last thing the script did. When the order looks strange, count the
`ERROR` lines yourself.

> **Cheatsheet — step 9**
> - ✅ **0:** `Everything is valid.` · ❌ **1:** `N error(s).`
> - 🔀 **Two streams:** ERROR lines may appear out of order
> - ✅ **Remember:** the exit code decides green or red

---

## Step 10 — In the pipeline

![Where validate.sh runs](../diagrams/validate-02-where-it-runs.svg)

The job, in `repos/deploy/.gitlab-ci.yml`:

```yaml
validate:
  stage: validate
  tags: [staging-runner]
  before_script:
    - apk add --no-cache openssl >/dev/null
  script:
    - sh scripts/validate.sh
```

It has no `rules:`, so it runs in **every** pipeline of the deploy repo:

- **A branch or a merge request:** the other jobs only run on `main`, so the pipeline is just `validate`. A red or
  green mark appears on the merge request.
- **`main`:** `validate` is the first stage. If it is red, `prepare`, `gateway:apply`, the deployment and the tests
  never start.

To read its log from the terminal (see [Watching the pipelines](STATUS.md)):

```powershell
python status.py --log deploy validate
```

**A red `validate` blocks the merge.** The deploy project has GitLab's setting **Pipelines must succeed** turned on
(**Settings ▸ Merge requests ▸ Merge checks**), and `bootstrap.py` turns it on again at every run. Without it, GitLab
would only show the red mark and still offer **Merge**.

The real test: a merge request with `front: latest` in `staging.yml`. Its pipeline ran only `validate`, which failed
with `1 error(s).`; GitLab then refused to merge it. Asked through GitLab's API, the merge answered
`405 Method Not Allowed`, and the merge request's status was `ci_must_pass`: its pipeline must pass first. The only
way forward is to fix the file and push again, which starts a new pipeline.

> **Cheatsheet — step 10**
> - 🌿 **Branch / merge request:** a pipeline with only `validate`
> - 🚀 **main:** `validate` first; red stops everything after it
> - 🔒 **Real block:** Settings ▸ Merge requests ▸ Pipelines must succeed (on, set by `bootstrap.py`)
> - ✅ **Remember:** `python status.py --log deploy validate`

---

## Step 11 — Reading the code

The first lines set the rules of the game:

```sh
set -eu
. scripts/lib.sh

errors=0
fail() { echo "ERROR: $1" >&2; errors=$((errors + 1)); }
tag_ok() { printf '%s' "$1" | grep -Eq '^(sha-[0-9a-f]{8}|v[0-9]+\.[0-9]+\.[0-9]+)$'; }
```

- `set -eu`: stop on an unexpected failure (`-e`) and on a variable that does not exist (`-u`). The checks themselves
  never stop the script: they call `fail`.
- `fail` prints `ERROR: …` to the error stream and adds 1 to `errors`. A small helper, `result`, compares the counter
  before and after a lab or a release file, and prints `<name> ok` or `<name>: N error(s)`.
- `tag_ok` answers yes or no with a **regular expression**, a pattern for text: `sha-` and exactly 8 characters from
  `0-9a-f`, or `v`, digits, a dot, digits, a dot, digits.

The "already used" lists of Step 6 are plain text with spaces around each value, and a `case` looks for the value
inside:

```sh
case "$seen_hosts" in *" $host "*) fail "$lab: host '$host' is already used by another site" ;; esac
seen_hosts="$seen_hosts$host "
```

And the end turns the counter into the exit code:

```sh
if [ "$errors" -gt 0 ]; then
  echo "$errors error(s)." >&2
  exit 1
fi
```

> **Cheatsheet — step 11**
> - 🛑 **set -eu:** stop on surprises · **fail:** count and go on
> - 🔤 **Regular expressions:** the shape of a tag, a host, a bucket
> - ✅ **Remember:** the counter becomes the exit code

---

## Step 12 — Try it yourself

Break a file, run the check, then undo with git. In PowerShell, in `repos/deploy`:

1. **A moving tag.** In `staging.yml`, change the `front:` line to `front: latest`. Run the command of Step 3: one
   `ERROR`, and check 6 is skipped. Undo: `git restore staging.yml`.
2. **Too many copies.** In `clients/demo/instance.yml`, set `max_replicas: 12`. Which rule fails? Undo with
   `git restore clients/demo/instance.yml`.
3. **A tab.** In `compose/prod/compose.yml`, replace the two spaces before one key by a tab. Read the YAML message
   and the line number. Undo with `git restore compose/prod/compose.yml`.
4. **A copied lab.** Copy `clients/demo` to `clients/demo2` (`Copy-Item -Recurse clients/demo clients/demo2`). Count
   the errors and say what each one asks you to change. Undo: `Remove-Item -Recurse clients/demo2`.

Always finish with `git status`: it should show nothing changed.

---

## Step 13 — Command cheat sheet

| I want to… | Command (PowerShell, in `repos/deploy`) |
| --- | --- |
| Run every check | `docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"` |
| See if it passed | `$LASTEXITCODE` (0 = green) |
| See the gateway configuration it checks | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` |
| Read the job's log in the pipeline | `python status.py --log deploy validate` (in `devops-lab`) |
| Undo a test change | `git restore <file>` |

---

## Step 14 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Validation | Checking files before using them | `validate.sh` |
| Fail fast | Run cheap checks first, so mistakes stop early | the first stage |
| Pinned tag | An image name that always means the same image | `sha-ce78123c`, `v1.1.0` |
| `latest` | A label that moves from image to image | refused everywhere |
| Regular expression | A pattern that describes the shape of text | `tag_ok`, `host_ok` |
| Exit code | The number a program ends with: 0 = success | `exit 1` after errors |
| stdout / stderr | The normal and the error output streams | `ERROR` lines go to stderr |
| Dry check | Asking a tool to read a file without acting on it | `compose config -q`, `haproxy -c` |
| Merge check | A rule a merge request must pass before merging | "Pipelines must succeed" |

---

## Step 15 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `'latest' is not sha-<8 hex> or vX.Y.Z (never latest)` | A tag that moves | Use the `sha-…` tag of the image |
| `release '1.2.0' has no file releases/1.2.0.yml` | The lab names a release that does not exist | Create the release file in the same commit |
| `host 'Demo.Localhost' is not a host name` | Upper case letters, spaces or `_` in the name | Lower case letters, digits, dashes and dots only |
| `ssh_port 8404 is already used on the gateway` | The port belongs to the status page, or to another lab | Choose a free port from 1024 to 65535 |
| `… is already used by another site / environment` | A lab folder copied without changes | A new host, port and bucket |
| `no include of ci/labo.yml with 'lab: <lab>'` | A lab without its jobs | Add its stage and include in `.gitlab-ci.yml` |
| `yaml: line 8: found character that cannot start any token` | A tab in a YAML file | Spaces only |
| `HAProxy refuses the configuration written by scripts/gateway-render.sh` | A mistake in the template | Read the `[ALERT]` lines; print the written file (Step 8) |
| `skipped: fix the errors above first` | Earlier checks failed | Fix them; check 6 runs next time |
| Errors about `/tmp` or `openssl` when run in Git Bash | Windows programs do not understand Linux paths | Use the `docker run` command of Step 3 |
| The merge request cannot be merged | `validate` is red, and "Pipelines must succeed" is on | Fix the file and push again: a new pipeline runs |

---

## In a real project

Every serious repo has a first job like this one, and usually several tools in it: **yamllint** for YAML files,
**shellcheck** for shell scripts, `terraform validate` and `terraform fmt -check` for Terraform, `docker compose
config` and `haproxy -c` as here, or `helm lint` and schema checks for Kubernetes files. Teams add **policy checks**
("no image without a pinned tag", "no public bucket") with tools like Conftest, and run the fastest checks even
before the push, on the developer's PC, with **pre-commit hooks**. The main branch is **protected**: nobody pushes
to it directly, and a merge request to the `main` of a repo on `gitlab.example.com` cannot be merged until its
pipeline is green. The principle is the one of this guide: let a machine read every file before a server ever does.
