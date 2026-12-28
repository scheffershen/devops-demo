# Reading the pipelines: `.gitlab-ci.yml` step by step

**English** · [中文](GITLAB-CI.zh.md) · Back to [the tutorial](TUTORIAL.md)

Each of the three repos has a file named `.gitlab-ci.yml` at its root. This guide explains what that file is and then
reads the three of them line by line, starting with the shortest. You need no DevOps background. If you have done
[the tutorial](TUTORIAL.md), this is its companion: the tutorial shows what happens in GitLab, and this guide shows
the file that makes it happen.

| File | Repo | Lines | What it does in one sentence |
| --- | --- | --- | --- |
| `repos/front/.gitlab-ci.yml` | front | 80 | Checks the code, builds the front image, and tells the deploy repo about it |
| `repos/back/.gitlab-ci.yml` | back | 101 | The same, plus a test of the image against a real database and a real S3 storage |
| `repos/deploy/.gitlab-ci.yml` | deploy | 120 | Builds nothing: it updates the gateway, deploys staging and tests it |
| `repos/deploy/ci/labo.yml` | deploy | 70 | The production buttons of one lab, included by the file above |

**How to read this guide.** Diagrams show what a block of YAML does, with the colours of the tutorial (yellow: a
person, blue: back or front, purple: deploy, green: stored or running, grey: GitLab and the runner, red: a failure).
When the guide sends you to a page of GitLab, a screenshot shows it, with a **📍 path** above it, the same path in its
dark banner, and numbered red boxes on what to click. Each step ends with a **cheatsheet** box; Steps 9 and 10 gather
everything, and [the cheatsheet](CHEATSHEET.md) has the commands.

---

## Step 1 — What is a `.gitlab-ci.yml`?

It is a **recipe**. Each time you push a commit, GitLab reads this file in that commit and follows it: "check the
code, then run the tests, then build an image…". The run is called a **pipeline**. You never start a pipeline by hand
in this lab, except for the production button: a `git push` is enough.

Three things to know before reading one:

1. **The file travels with the code.** It is committed like any other file. The pipeline of a commit uses the
   `.gitlab-ci.yml` *of that commit*, so a branch can try a pipeline change without touching `main`.
2. **The name is fixed.** GitLab looks for exactly `.gitlab-ci.yml` at the root of the repo. The leading dot makes it
   a hidden file: on Windows Explorer it is visible, but `ls` needs `ls -a`.
3. **It is YAML.** YAML is a text format where **indentation means nesting**. Two spaces, never a tab. A wrong
   indentation is the most common pipeline error.

A ten-second YAML lesson:

```yaml
name: value            # a key and its value
list: [a, b, c]        # a list on one line
other_list:            # the same kind of list, one item per line
  - a
  - b
group:                 # a key whose value is more keys (indented)
  inner: 1
script:
  - |                  # "|" = the lines below are kept as they are: a small shell script
    echo one
    echo two
# a comment: GitLab ignores everything after "#"
```

> **Cheatsheet — step 1**
> - 📄 **The file:** exactly `.gitlab-ci.yml`, at the root of the repo, committed with the code
> - ↹ **Indent:** two spaces, never a tab
> - ✅ **Remember:** the pipeline of a commit uses the file *of that commit*

---

## Step 2 — Six words you need

| Word | Meaning | Where you see it in GitLab |
| --- | --- | --- |
| **Pipeline** | One run of the recipe, for one commit | **Build ▸ Pipelines** |
| **Job** | One task of the recipe, for example `lint`. It has a name and a `script` | A box in the pipeline |
| **Stage** | A column of jobs. Columns run left to right; jobs of one column run side by side | The columns of the pipeline |
| **Runner** | The program that actually runs a job. Here: the container `applab-runner` on your PC | **Admin ▸ CI/CD ▸ Runners** |
| **Image** | The Docker image a job runs in: a fresh, clean container for every job | The first lines of a job's log |
| **Variable** | A value given to the job, such as `$CI_COMMIT_SHORT_SHA` (the commit's short hash) | **Settings ▸ CI/CD ▸ Variables** |

📍 **App Lab › back › Build › Pipelines › #20**

![A pipeline: each column is a stage, each box is a job](../img/04-back-pipeline.png)

How a job runs, in order:

1. The runner asks GitLab "anything for me?" and receives the job.
2. It starts a new container from the job's `image`.
3. It copies the repo, at the pipeline's commit, into that container.
4. It runs the lines of `script` one by one. **The first line that fails stops the job, and the job turns red.**
5. It runs `after_script` (if any), even when the job failed.
6. It throws the container away. Nothing survives, except what the job pushed somewhere (an image, a commit) or saved
   as an **artifact** (a file GitLab keeps, see Step 5).

![How one job runs, from start to finish](../diagrams/ci-01-job-run.svg)

One detail of the lab: the runner shares the Docker of your PC with its jobs. That is how a job can run `docker build`
or start a container: it uses the same Docker as you.

> **Cheatsheet — step 2**
> - 📍 **See it:** App Lab › *repo* › Build › Pipelines › *#number*; the runner in Admin › CI/CD › Runners
> - 🔁 **A job:** fresh container from `image` → repo copied → `script` → `after_script` → container deleted
> - ✅ **Remember:** the first failing line stops the job. Only pushed images, commits and artifacts survive it.

---

## Step 3 — The front file, top to bottom

Open `repos/front/.gitlab-ci.yml` next to this page. It is the shortest of the three. We read it block by block.

![From the file to the pipeline: what each block does](../diagrams/ci-03-file-to-pipeline.svg)

### 3.1 `workflow`: should there be a pipeline at all?

```yaml
workflow:
  rules:
    - if: $CI_COMMIT_TAG =~ /^v/
    - if: $CI_COMMIT_BRANCH
```

`workflow` is about the **whole** pipeline, before any job. GitLab tests the rules from the top and stops at the
first one that matches. No rule matches = no pipeline.

- `$CI_COMMIT_TAG =~ /^v/`: the push is a tag that starts with `v` (for example `v1.2.0`). `=~` means "matches this
  pattern".
- `$CI_COMMIT_BRANCH`: the push is on a branch, any branch. A variable alone means "is set and not empty".

So: a pipeline for every branch and for tags `v…`, and none for anything else (another tag, for example).

### 3.2 `stages`: the columns

```yaml
stages: [quality, test, image, scan, staging]
```

Five columns, in this order. A job says which column it belongs to with `stage:`. A column starts only when the column
before it is all green. If `lint` (column `quality`) fails, the tests never run: no time is lost testing code that
does not even parse.

### 3.3 `default`: settings for every job

```yaml
default:
  tags: [front-runner]
```

Everything under `default` is copied into every job. `tags` chooses the runner: only a runner that carries the tag
`front-runner` takes these jobs. In the lab one runner carries the four tags (`back-runner`, `front-runner`,
`staging-runner`, `deploy-runner`). In a real project they are four machines, so the front build never waits behind a
deployment.

📍 **Admin › CI/CD › Runners**

![The lab's runner and its four tags](../img/20-runner.png)

### 3.4 The two smallest jobs

```yaml
lint:
  stage: quality
  image: node:24.24.0-alpine
  script:
    - npm run lint

test:unit:
  stage: test
  image: node:24.24.0-alpine
  script:
    - npm test
```

This is a complete job: a **name** (`lint`), a **column** (`stage`), a **container** (`image`) and **commands**
(`script`). `node:24.24.0-alpine` is the official Node 24 image, small version. The three numbers
name one exact version: [why](UPDATES.md#step-1--pin-write-the-whole-version). `npm run lint` and `npm test` run what
`package.json` defines, exactly as on your PC.

> The colon in `test:unit` is only part of the name. GitLab does not give it any meaning; it is a habit to group
> names (`test:unit`, `test:e2e`…).

### 3.5 `image:build`: build once, prove it works, push it

This is the job that makes the deliverable: a Docker image.

```yaml
image:build:
  stage: image
  image: docker:29.9.3-cli
  variables:
    IMAGE_SHA_TAG: "sha-${CI_COMMIT_SHORT_SHA}"
    PROBE_NAME: "front-ci-${CI_JOB_ID}"
```

- `image: docker:29.9.3-cli`: a container that only holds the `docker` command. It talks to the Docker of your PC.
- `variables`: values set for this job only. `IMAGE_SHA_TAG` becomes for example `sha-206e9b28`: **the image is named
  after the commit**, so you always know which code is inside. `CI_JOB_ID` is unique per job, so two jobs never pick
  the same container name.

Then the `script`, line by line:

```yaml
    - export APP_VERSION="${CI_COMMIT_TAG:-$IMAGE_SHA_TAG}"
```
The version the page will show. `${A:-B}` means "A if it is set, otherwise B": on a tag `v1.2.0` the version is
`v1.2.0`; on a branch it is `sha-…`.

```yaml
    - echo "$CI_REGISTRY_PASSWORD" | docker login -u "$CI_REGISTRY_USER" --password-stdin "$CI_REGISTRY"
```
Logs in to the image registry (`localhost:5050`). The three variables are given by GitLab to every job; nobody wrote
a password in the file. `--password-stdin` keeps the password out of the command line, so it never shows in a log.

```yaml
    - docker build --build-arg APP_VERSION="$APP_VERSION" -t "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG" .
```
Builds the image from the `Dockerfile` and names it `localhost:5050/app-lab/front:sha-…`. The version is the only
thing baked in; the addresses (`API_BASE`…) are read when the container starts.

```yaml
    - docker run -d --name "$PROBE_NAME" -e API_BASE=http://127.0.0.1:9/ "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG"
```
Starts the image once, with an API address that leads nowhere on purpose. The front must still answer `/health`.

```yaml
    - |
      ok=0
      for i in $(seq 1 30); do
        if body=$(docker exec "$PROBE_NAME" wget -qO- http://127.0.0.1:3000/health 2>/dev/null); then ok=1; break; fi
        sleep 1
      done
      ...
```
A small shell script (that is what `|` allows): ask `/health` once per second, for at most 30 seconds. If it never
answers, print the container's logs and `exit 1`, which turns the job red. Then check that `/health` reports the
version we just built. **An image that does not start is never pushed.**

```yaml
    - docker push "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG"
    - |
      if [ -n "${CI_COMMIT_TAG:-}" ]; then
        docker tag ... "$CI_REGISTRY_IMAGE:$CI_COMMIT_TAG"
        docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_TAG"
      fi
```
Pushes the image to the registry (**Deploy ▸ Container Registry** in GitLab). On a tag `v…` the same image gets a
second name, `v1.2.0`. It is the same image, not a rebuild.

📍 **App Lab › back › Deploy › Container registry › back**

![The registry: one tag per commit that was built](../img/06-registry.png)

```yaml
  after_script:
    - docker rm -f "front-ci-${CI_JOB_ID}" >/dev/null 2>&1 || true
```
Cleaning up: remove the test container, whether the job passed or failed. `|| true` means "never fail here". Note
that `after_script` runs in a new shell: what `script` `export`ed is gone, but the values of `variables:` are still
there.

### 3.6 `image:scan`: is there a known fault inside?

```yaml
image:scan:
  stage: scan
  image:
    name: aquasec/trivy:0.77.0@sha256:…
    entrypoint: [""]
  variables: …
  script:
    - trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "$CI_REGISTRY_IMAGE:sha-$CI_COMMIT_SHORT_SHA"
```

[Trivy](https://trivy.dev/) lists the packages inside the image that was just pushed, and compares them with a public
list of known faults. A **critical** fault that **already has a repair** turns the job red, and `staging:bump` does not
start. Nearly always, the repair is a newer base image. [Know what you ship](UPDATES.md) explains each option, what to
do when it is red, and the bot that proposes newer versions.

### 3.7 `staging:bump`: the bridge to the deploy repo

```yaml
staging:bump:
  stage: staging
  image: alpine:3.20.10
  rules:
    - if: $CI_COMMIT_BRANCH == "dev"
  needs: ["image:scan"]
  script:
    - apk add --no-cache curl jq >/dev/null
    - sh scripts/staging-bump.sh
```

- `rules` on a job: the job is **added to the pipeline only if** a rule matches. Here: only on the branch `dev`. On
  any other branch the pipeline stops after `image:scan`.
- `needs: ["image:scan"]`: start as soon as `image:scan` is green, without waiting for the rest of its column. If it
  said `image:build`, staging would receive the image before the scan had an answer.
  The name is quoted because it holds a colon; quoting is the safe habit.
- `apk add`: Alpine's package installer. The job container is fresh, so tools are installed at each run.
- `scripts/staging-bump.sh` calls the GitLab API with the group variable `DEPLOY_REPO_TOKEN` and writes the new tag
  on the `front:` line of `staging.yml` **in the deploy repo**. That commit starts the deploy pipeline (Step 5).

Keeping the long logic in `scripts/` is a choice: the YAML says *when* and *where*, the script says *how*, and you
can read and test a shell script on its own.

**The front pipeline on one line:**
`lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump` (on `dev` only).

> **Cheatsheet — step 3**
> - 🧱 **A job** = a name + `stage` + `image` + `script`
> - 🏷️ **Image name:** `sha-${CI_COMMIT_SHORT_SHA}`, plus `v1.2.0` on a tag (the same image, not a rebuild)
> - 🚦 **Only on dev:** `rules: - if: $CI_COMMIT_BRANCH == "dev"` · **wait for the scan:** `needs: ["image:scan"]`
> - ✅ **Remember:** the YAML says *when* and *where*, `scripts/` says *how*

---

## Step 4 — The back file: same shape, one bigger test

Open `repos/back/.gitlab-ci.yml`. Lines 1 to 22 are the front file with other tools:

| | front | back |
| --- | --- | --- |
| runner tag | `front-runner` | `back-runner` |
| image of `lint` and `test:unit` | `node:24.24.0-alpine` | `php:8.3.38-cli-alpine` |
| `lint` | `npm run lint` | `php -l` on every PHP file (a loop over `public/`, `src/`, `bin/`, `tests/`) |
| `test:unit` | `npm test` | `php tests/run.php` |
| `staging:bump` | writes `front:` | writes `back:` |

The difference is `image:build`. The back owns the data, so "the image starts" is not enough proof: it must also
**reach a database and a storage**. The job builds a small world for itself, tests the image in it, and destroys it:

1. **A private network** for this job only: `docker network create "$NETWORK"` (`back-ci-net-<job id>`).
2. **A throwaway MySQL** on that network, with the dummy values of `docker/ci.env`. They are not secrets: this database
   lives a few minutes and nobody can reach it.
3. **A throwaway MinIO** (S3 storage) on the same network. It creates its bucket at start.
4. **The migrations, run by the image itself**, twice:
   ```yaml
   - docker run --rm --network "$NETWORK" -e DATABASE_URL "$BUILT" php bin/migrate.php
   - docker run --rm --network "$NETWORK" -e DATABASE_URL "$BUILT" php bin/migrate.php | grep "Nothing to migrate"
   ```
   The second run must find nothing to do. That proves a migration is never applied twice, which matters on a real
   database.
5. **The back itself**, then three checks: `/api/v1/health?db=1&storage=1` answers with the right version; recording
   a visit really writes `{"visits":1}`; `php bin/smoke.php` creates, reads, replaces and deletes a document in the
   database **and** the bucket.
6. Only then, `docker push`.
7. `after_script` removes the three containers and the network, even after a failure.

![The back's image:build: a small world, built and destroyed](../diagrams/ci-04-back-image-build.svg)

This is the same idea as the front, pushed further: **never publish an image you have not seen working**.

📍 **App Lab › back › Build › Jobs › image:build**

![Log of the back's image:build: migrations, health check, push](../img/05-back-job-image-build.png)

**The back pipeline on one line:**
`lint` → `test:unit` → `image:build` (with MySQL + MinIO) → `image:scan` → `staging:bump` (on `dev` only).

> **Cheatsheet — step 4**
> - 📍 **See it:** the log of `image:build` in a back pipeline
> - 🔎 **Look for:** `applied …`, then `Nothing to migrate`, then `{"status":"ok",…}`, then `docker push`
> - ✅ **Remember:** never publish an image you have not seen working

---

## Step 5 — The deploy file: deploy, don't build

Open `repos/deploy/.gitlab-ci.yml`. This repo has no application code. Its files say **what runs where**:
`staging.yml` (the pair of images on staging), `releases/*.yml`, `clients/<lab>/instance.yml`, plus Terraform and
Ansible. Its pipeline turns those files into running sites. It brings many new keywords; take them one at a time.
The map first:

![The deploy pipeline: which jobs exist, and what they pass on](../diagrams/ci-05-deploy-jobs.svg)

### 5.1 `workflow` with merge requests

```yaml
workflow:
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
    - if: '$CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS'
      when: never
    - if: '$CI_COMMIT_BRANCH'
```

Read the rules in order:
1. A merge request was opened or updated → pipeline.
2. A push on a branch that **already has** an open merge request → `when: never`, no pipeline. Without this rule you
   would get two identical pipelines for one push (one for the branch, one for the merge request).
3. Any other push on a branch → pipeline.

The rules are in quotes because they contain `"` and `&&`: quoting the whole line keeps YAML from misreading them.

![workflow: rules, tested from the top](../diagrams/ci-02-workflow-rules.svg)

### 5.2 Stages, `include`, `variables`, `default`

```yaml
stages: [validate, prepare, gateway, storage, deploy, e2e, prod, prod:demo]

include:
  - local: ci/labo.yml
    inputs:
      lab: demo

variables:
  STAGING_HOST: staging.localhost

default:
  image: docker:29.9.3-cli
```

- Eight columns. The last two are production; `prod:demo` is the column of the lab `demo`.
- `include` pastes another file into this one when the pipeline is created. `ci/labo.yml` holds the jobs of **one**
  lab; `inputs: lab: demo` fills in its blanks (Step 6). Adding a lab = one more `include` and one more stage.
- `variables` at the top level are given to every job.
- `default: image`: every job runs in the Docker CLI image unless it says otherwise.

### 5.3 A hidden job and `!reference`: write a rule once

```yaml
.on-main:
  rules:
    - if: '$CI_COMMIT_BRANCH == "main" && $CI_PIPELINE_SOURCE != "merge_request_event"'
```

A name that starts with a dot is a **hidden job**: GitLab never runs it. It is a piece of configuration you reuse.
Later jobs write:

```yaml
  rules: !reference [.on-main, rules]
```

which means "the `rules` of `.on-main`, here". Five jobs share one rule: **they only exist on `main`**. On a merge
request or another branch, the pipeline is just `validate`.

### 5.4 `validate`: the check that needs no server

```yaml
validate:
  stage: validate
  tags: [staging-runner]
  before_script:
    - apk add --no-cache openssl >/dev/null
  script:
    - sh scripts/validate.sh
```

No `rules`, so it runs on every pipeline, merge requests included. It reads the files of the repo and refuses a typo
before it reaches a server. `before_script` runs before `script`, in the same shell; it is the usual place to install
tools. [Checking before deploying](VALIDATE.md) explains each of its checks.

### 5.5 `prepare`: passing values to the next jobs

```yaml
prepare:
  stage: prepare
  tags: [staging-runner]
  rules: !reference [.on-main, rules]
  timeout: 20m
  script:
    - sh scripts/staging-wait-images.sh
  after_script:
    - rm -rf "$CI_PROJECT_DIR/.docker-config"
  artifacts:
    reports:
      dotenv: tags.env
    expire_in: 1 day
```

- The script reads `staging.yml`, then waits until both images are in the registry. Why wait? The back and the front
  push on `dev` separately; `staging:bump` of the first one commits here before the second image may be ready.
- `timeout: 20m`: GitLab kills the job after 20 minutes (the default is one hour).
- `artifacts`: files GitLab keeps after the container is thrown away. A `dotenv` report is special: GitLab reads
  `tags.env` (`FRONT_TAG=sha-…`, `BACK_TAG=sha-…`) and **turns each line into a variable** for the jobs that
  `needs: [prepare]`. That is how one job hands values to the next.
- `expire_in: 1 day`: the artifact is deleted after a day.
- The `after_script` deletes the registry login that the script wrote on disk.

### 5.6 `gateway:apply`: one at a time, and an environment

```yaml
gateway:apply:
  stage: gateway
  tags: [deploy-runner]
  rules: !reference [.on-main, rules]
  resource_group: gateway
  environment:
    name: gateway
    url: http://localhost:8404
```

- `resource_group: gateway`: only one job of the group runs at a time, across all pipelines. If two pushes arrive
  together, the second `gateway:apply` waits for the first. Two programs rewriting one HAProxy configuration at the
  same moment would break it.
- `environment`: GitLab records the job as a deployment to "gateway" and shows it in **Operate ▸ Environments**, with
  a link to `url` (the HAProxy status page).

📍 **App Lab › deploy › Operate › Environments**

![Environments: what was deployed last, where, and by whom](../img/12-environments.png)

### 5.7 `storage:staging`: an image with a different start command

```yaml
storage:staging:
  stage: storage
  tags: [staging-runner]
  rules: !reference [.on-main, rules]
  needs: ["gateway:apply"]
  resource_group: storage-staging
  image:
    name: hashicorp/terraform:1.9
    entrypoint: [""]
```

- `image` in its long form, with `name` and `entrypoint`. The Terraform image is built to run `terraform` as soon as
  it starts. The runner wants to run its own shell script instead, so `entrypoint: [""]` cancels that start command.
  You need this trick with any "tool" image (Terraform, many others).
- The script creates **staging's data storage** with Terraform: its bucket, user and policy in MinIO, and its
  database, user and grant on the shared MySQL. Then it proves that staging's key and user reach staging's bucket and
  database, and nothing else. Its `before_script` adds `docker-cli`: the database check runs a throwaway MySQL client
  container.

### 5.8 `deploy:staging` and `e2e:staging`

```yaml
deploy:staging:
  needs: [prepare, "gateway:apply", "storage:staging"]
  resource_group: staging
  environment:
    name: staging
    url: https://staging.localhost
  ...

e2e:staging:
  needs: [prepare, "deploy:staging"]
  resource_group: staging
  allow_failure:
    exit_codes: [3]
  artifacts:
    when: always
    expire_in: 7 days
    paths: [e2e-results/]
    reports:
      junit: e2e-results/junit.xml
```

- `deploy:staging` needs three jobs: the tags from `prepare`, a gateway that knows staging, and a bucket and a
  database that exist. It pulls the pair, migrates the database and restarts what changed. It starts no database:
  staging's lives on the shared MySQL, which is always running.
- Both share `resource_group: staging`: a deployment and a test of staging never run at the same moment.
- `allow_failure: exit_codes: [3]`: if the script ends with code 3, the job shows an orange warning instead of red,
  and the pipeline still passes. Code 3 means "a newer pipeline has already put another pair on staging, so testing
  now would judge the wrong versions". Any other failure is still red.
- `artifacts: when: always`: keep the results **even when the job failed**. That is exactly when you want to read
  them.
- `reports: junit`: GitLab reads this XML file and shows each check in the pipeline's **Tests** tab.

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![The Tests tab: the junit report of e2e:staging](../img/11-tests-report.png)

**The deploy pipeline on `main`:**
`validate` → `prepare` → `gateway:apply` → `storage:staging` → `deploy:staging` → `e2e:staging`, then the
production button of each lab (Step 6), which waits for a person.

> **Cheatsheet — step 5**
> - 📍 **See it:** App Lab › deploy › Build › Pipelines › *#number* (jobs and the Tests tab), and App Lab › deploy ›
>   Operate › Environments
> - 🔑 **Keywords:** `!reference` reuses a rule · `dotenv` passes values · `resource_group` one job at a time ·
>   `entrypoint: [""]` for tool images · `environment` records a deployment
> - ✅ **Remember:** on a merge request or another branch, only `validate` runs

---

## Step 6 — `ci/labo.yml`: one file, one set of buttons per lab

This file is included by `.gitlab-ci.yml` once per lab. It is a **template with blanks**.

![ci/labo.yml: one template, one set of jobs per lab](../diagrams/ci-06-labo-template.svg)

### 6.1 The blanks: `spec: inputs`

```yaml
spec:
  inputs:
    lab:
      description: Lab identifier (folder name under clients/)
      regex: ^[a-z][a-z0-9]*(-[a-z0-9]+)*$
---
```

- The part above `---` declares the blanks. There is one, `lab`. `regex` refuses a bad name (for example with
  capitals or spaces) when the pipeline is created.
- Below `---`, each `$[[ inputs.lab ]]` is replaced by the value given in `include` (`demo`). So
  `$[[ inputs.lab ]]:lancer` becomes the job `demo:lancer`.

> Do not mix up `$[[ inputs.lab ]]` and `$LAB`. The first is filled in **once, when the pipeline is created**. The
> second is an ordinary variable, read **while the job runs**.

### 6.2 A shared base, then `extends`

```yaml
.labo-$[[ inputs.lab ]]:
  tags: [deploy-runner]
  image:
    name: hashicorp/terraform:1.9
    entrypoint: [""]
  resource_group: prod-$[[ inputs.lab ]]
  environment:
    name: prod-$[[ inputs.lab ]]
    action: prepare
  variables:
    LAB: $[[ inputs.lab ]]
  before_script:
    - apk add --no-cache python3 ansible-core openssh-client jq openssl >/dev/null
```

A hidden job again: the base of every job of this lab. `extends: .labo-demo` in a job copies all of it, and the job
adds or overrides what it needs. Three things to notice:

- `resource_group: prod-demo`: the lab `demo` never runs twice at the same time; another lab has its own group, so two
  labs can run side by side.
- `environment` with `action: prepare`: the job belongs to the environment `prod-demo` but **does not count as a
  deployment**. Only the last job says `action: start`.
- One image holds the three tools: Terraform (in the image) plus Python and Ansible (added by `before_script`).

### 6.3 The button: `when: manual`

```yaml
$[[ inputs.lab ]]:lancer:
  extends: .labo-$[[ inputs.lab ]]
  stage: prod
  rules:
    - if: '$CI_COMMIT_BRANCH == "main" && $CI_PIPELINE_SOURCE != "merge_request_event"'
      when: manual
      allow_failure: true
  script:
    - ...
    - sh scripts/lancer-mode.sh "$LAB"
  artifacts:
    paths: [lancer.env]
    expire_in: 7 days
```

- `when: manual`: the job is created but waits for a person to click ▶. **It is the only manual job of the whole
  chain.** Production never changes by itself.
- `allow_failure: true`: without it, the waiting button would leave the pipeline "blocked". With it, the pipeline
  shows green while the button simply waits for its moment.
- The script runs every check again (files, Terraform format, Ansible syntax), then writes the **mode** of this launch
  in `lancer.env`. With **Run job with variables** you can pass `PLAN_SEULEMENT=1` (show the Terraform plan, apply
  nothing) or `PROD_REPLACE_VM=1` (accept a plan that replaces the VM).
- Why a file and not a variable? A variable handed from job to job loses against a project or group variable of the
  same name. A file in `artifacts` cannot be overridden that way.

📍 **App Lab › deploy › Build › Pipelines › #32**

![The manual button of demo:lancer, in the column prod](../img/13-pipeline-manual-button.png)

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![Run job with variables: PLAN_SEULEMENT=1](../img/14-lancer-run-with-variables.png)

### 6.4 The chain that follows by itself: `needs`

```yaml
$[[ inputs.lab ]]:infra:
  needs: ["$[[ inputs.lab ]]:lancer"]
$[[ inputs.lab ]]:socle:
  needs: ["$[[ inputs.lab ]]:infra", "$[[ inputs.lab ]]:lancer"]
$[[ inputs.lab ]]:deployer:
  needs: ["$[[ inputs.lab ]]:socle", "$[[ inputs.lab ]]:lancer"]
  environment:
    name: prod-$[[ inputs.lab ]]
    action: start
```

The three jobs have no `when: manual`, yet they wait. `needs` makes each one start when the one before it is green, so
the click on `demo:lancer` sets off the whole chain:

1. `demo:infra` — Terraform creates or updates the lab's VM, its S3 bucket and its database on the shared MySQL.
2. `demo:socle` — Ansible prepares the VM.
3. `demo:deployer` — Ansible installs the release named in `clients/demo/instance.yml` and checks it. Its
   `action: start` records a real deployment in **Operate ▸ Environments**.

Each job also `needs` `demo:lancer`. In GitLab, `needs` also means "download that job's artifacts", so each job
receives `lancer.env`.

> **Cheatsheet — step 6**
> - 📍 **See it:** App Lab › deploy › Build › Pipelines › *#number*, column `prod` (▸ of `demo:lancer`)
> - 🧩 **Template:** `include` + `inputs: lab: demo` fills each `$[[ inputs.lab ]]` once, when the pipeline is created
> - 🖱️ **The only manual job:** `when: manual` + `allow_failure: true`; the rest follows through `needs`
> - ✅ **Remember:** `$[[ inputs.lab ]]` = when the pipeline is created, `$LAB` = while the job runs

---

## Step 7 — How the four files work together

![The whole delivery chain](../diagrams/00-whole-chain.svg)

The front and back files never deploy. The deploy file never builds. **The only link between them is a one-line commit
on `staging.yml`.** That split is the point of the whole design: building and deploying are owned and checked
separately.

---

## Step 8 — Try it yourself

Each exercise takes a few minutes. Watch the result with `python status.py --wait` in `devops-lab/`, or in
**Build ▸ Pipelines**.

1. **Add your first job.** In `repos/front`, create a branch and add at the end of `.gitlab-ci.yml`:
   ```yaml
   hello:
     stage: quality
     image: alpine:3.20
     script:
       - echo "Hello from commit $CI_COMMIT_SHORT_SHA on branch $CI_COMMIT_BRANCH"
   ```
   ```powershell
   cd repos/front
   git switch dev
   git switch -c try-ci
   # add the job, then:
   git commit -am "ci: try a hello job"
   git push -u origin try-ci
   ```
   `hello` runs next to `lint`, in the same column. There is no `staging:bump` box: the branch is not `dev`.
   Afterwards, delete the branch with `git switch dev`, `git branch -D try-ci` and `git push origin --delete try-ci`.
2. **Break it on purpose.** On the same branch, indent `script:` of `hello` with a tab instead of spaces and push.
   GitLab refuses the file and shows a "yaml invalid" pipeline with no job: this is what a YAML error looks like.
3. **See a column stop.** Make `lint` fail (add `exit 1` as a first `script` line) and push. `test:unit` and
   `image:build` stay grey: a column starts only when the one before is green.
4. **Read the file GitLab really uses.** In the deploy project, open **Build ▸ Pipeline editor**, tab **Full
   configuration** (📍 App Lab › deploy › Build › Pipeline editor). You see `.gitlab-ci.yml` with `ci/labo.yml` already pasted in and every `$[[ inputs.lab ]]`
   replaced by `demo`.
5. **Plan without applying.** On a `main` pipeline of deploy where `demo:lancer` has not run yet, click the job's
   name (not ▶). Its page lets you add variables: add `PLAN_SEULEMENT` = `1` and run it. `demo:infra` shows the
   Terraform plan and nothing changes (lesson 5 of the tutorial has a screenshot of that page).

---

## Step 9 — Keyword cheat sheet

| Keyword | Meaning | Example in the lab |
| --- | --- | --- |
| `workflow: rules` | Should this push get a pipeline at all? | All three files |
| `stages` | The columns, in order | `[quality, test, image, scan, staging]` |
| `default` | Settings copied into every job | `tags: [front-runner]` |
| `stage` | The column of a job | `stage: test` |
| `image` | The container a job runs in | `node:24.24.0-alpine` |
| `image: entrypoint: [""]` | Cancel the image's own start command | Terraform jobs |
| `tags` | Which runner may take the job | `deploy-runner` |
| `variables` | Values given to the job | `IMAGE_SHA_TAG` |
| `before_script` / `script` / `after_script` | Install tools / do the work / clean up, even after a failure | `apk add` / `sh scripts/…` / `docker rm` |
| `rules` (on a job) | Add the job only when a condition is true | `staging:bump` on `dev` |
| `when: manual` | The job waits for a click | `demo:lancer` |
| `when: never` | Explicitly no | `workflow` of deploy |
| `needs` | Start as soon as these jobs pass, and receive their artifacts | `deploy:staging` |
| `allow_failure` | A failure does not fail the pipeline (or only some exit codes) | `e2e:staging`, `demo:lancer` |
| `timeout` | Kill the job after this long | `prepare: 20m` |
| `artifacts: paths` | Files GitLab keeps after the job | `lancer.env`, `e2e-results/` |
| `artifacts: reports: dotenv` | Lines `KEY=value` become variables of the next jobs | `tags.env` |
| `artifacts: reports: junit` | Test results shown in the **Tests** tab | `e2e-results/junit.xml` |
| `resource_group` | Only one job of the group at a time | `staging`, `gateway`, `prod-demo` |
| `environment` | Record a deployment, shown in **Operate ▸ Environments** | `staging`, `prod-demo` |
| `include` + `spec: inputs` | Paste a template file and fill in its blanks | `ci/labo.yml` with `lab: demo` |
| `.hidden-job` + `extends` | A reusable base that never runs by itself | `.labo-demo` |
| `!reference [job, key]` | Reuse one key of another job | `!reference [.on-main, rules]` |

Variables that GitLab gives to every job and that the lab uses: `CI_COMMIT_BRANCH`, `CI_COMMIT_TAG`,
`CI_COMMIT_SHORT_SHA`, `CI_JOB_ID`, `CI_PIPELINE_SOURCE`, `CI_OPEN_MERGE_REQUESTS`, `CI_PROJECT_DIR`,
`CI_REGISTRY`, `CI_REGISTRY_IMAGE`, `CI_REGISTRY_USER`, `CI_REGISTRY_PASSWORD`, `CI_API_V4_URL`. Never define them
yourself.

**Where to see the result of each keyword in GitLab:**

| You want to check… | 📍 Where |
| --- | --- |
| The pipelines, their columns and jobs | App Lab › *repo* › Build › Pipelines |
| That the YAML is valid, while you type | App Lab › *repo* › Build › Pipeline editor |
| The file GitLab really runs (includes pasted in) | App Lab › *repo* › Build › Pipeline editor › Full configuration |
| The runner and its tags | Admin › CI/CD › Runners |
| The variables a job receives | App Lab › deploy › Settings › CI/CD › Variables |
| The images a job pushed | App Lab › *repo* › Deploy › Container registry |
| The junit results | App Lab › deploy › Build › Pipelines › *#number* › Tests |
| Environments and deployments | App Lab › deploy › Operate › Environments |
| The artifacts of a job | the job's page, **Job artifacts** on the right |

The commands to start the lab, push and follow pipelines from the terminal are in [the cheatsheet](CHEATSHEET.md).

---

## Step 10 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The pipeline shows "yaml invalid" and has no job | A tab, or a wrong indentation | Use two spaces; check in **Build ▸ Pipeline editor**, which validates as you type |
| No pipeline at all after a push | No `workflow` rule matched (for example a tag without `v`) | Read the `workflow` rules from the top |
| An error saying a job needs another job that is not in the pipeline | `needs` points at a job that `rules` removed from this pipeline | Give both jobs the same `rules`, as `.on-main` does |
| A job finds nothing installed | Every job starts from a fresh container | Install in `before_script`, or choose an image that has the tool |
| A value set with `export` is empty in `after_script` | `after_script` runs in a new shell | Put the value in `variables:` |
| The Terraform job ends at once with a strange usage message | The image's own start command ran instead of the script | Add `entrypoint: [""]` |
| A password shows in a log | It was written in the file or printed by `echo` | Store it in **Settings ▸ CI/CD ▸ Variables**, masked; never `echo` it |
| Staging runs "something", but nobody knows which version | An image named `latest` | Name images after the commit (`sha-…`), as the lab does |

---

## In a real project

The real files follow the same plan with more of everything. The front and back pipelines add code-quality and
security scans, and tests in a browser. The deploy repo has one `include` per client instance, with sites such as
`https://<client>.example.com`. And four separate runners replace the lab's single one, with production jobs on a
protected runner that only `main` can use. If you can read the four files of the lab, you can read those: the
keywords are the same.
