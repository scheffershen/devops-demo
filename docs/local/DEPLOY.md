# The deploy repo: a guided tour

**English** · [中文](DEPLOY.zh.md) · Back to [the tutorial](TUTORIAL.md)

The lab has three repos. `back` and `front` hold application code and build images. The third, `repos/deploy`
(project `app-lab/deploy`), holds **no application code at all**. Its 38 files say **which versions run where**, and
**how** they get there. This guide is a map of that repo: every folder, the files you edit, the files you only read,
and the everyday tasks, such as shipping a release, rolling back or adding a lab. You need no background in
Terraform or Ansible.

| Folder or file | What it holds | Who changes it |
| --- | --- | --- |
| `staging.yml` | The pair of images (front + back) that staging runs | The pipeline bot, after every push on `dev` |
| `releases/` | One file per release: a pair validated on staging, frozen | You, when you ship |
| `clients/<lab>/instance.yml` | Everything about one lab: its release, its name, its port, its bucket, its number of copies | You |
| `compose/` | How the containers of staging and of a lab are run | Rarely |
| `terraform/` | The infrastructure: the lab's "VM", and each environment's S3 storage and database | Rarely |
| `ansible/` | What is done on the lab's VM: prepare it, deploy a release | Rarely |
| `scripts/` | The shell scripts the jobs run | Rarely |
| `.gitlab-ci.yml`, `ci/labo.yml` | The pipeline ([the pipeline guide](GITLAB-CI.md), Steps 5 and 6) | Rarely |

![Three kinds of file decide what runs where](../diagrams/deploy-01-what-runs-where.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (green: a file or something running, purple: a
deploy job, blue: the back/front pipeline, yellow: you, red: a failure). Screenshots show the same things in GitLab,
with a **📍 path** above them, the same path in their dark banner, and numbered red boxes on what to click. Each step
ends with a **cheatsheet** box; Steps 10 and 11 gather everything. The tutorial's lessons 4 to 7 show the same things
from the GitLab side.

---

## Step 1 — Why a repo that builds nothing?

Two reasons, both about trust.

1. **Building and deploying are separate.** `back` and `front` prove that an image works (Steps 3 and 4 of
   [the pipeline guide](GITLAB-CI.md)). This repo decides where that image runs. The only link between them is a
   one-line commit on `staging.yml`.
2. **Every deployment is a commit.** To know what a lab ran last Tuesday, read `git log` here. To change production,
   change a file here, have it reviewed, and click one button. No one types a command on a server.

So the repo is mostly **files that describe a wanted state** (versions, names, ports), plus the tools that make the
world match them.

> **Cheatsheet — step 1**
> - 🧱 **back / front:** build and test images · 🚚 **deploy:** says which image runs where
> - 📜 **History:** `git log` of this repo = the history of every deployment
> - ✅ **Remember:** you change production by changing a file, never by hand on a server

---

## Step 2 — The map

```
repos/deploy/
├── staging.yml                  the pair staging runs (written by the bot)
├── releases/
│   ├── 1.0.0.yml                a frozen pair
│   └── 1.1.0.yml                a frozen pair
├── clients/
│   └── demo/instance.yml        the lab "demo": its release, host, SSH port, bucket, copies
├── compose/
│   ├── staging/compose.yml      the containers of staging
│   └── prod/compose.yml         the containers of one lab (copied to its VM)
├── terraform/
│   ├── modules/storage/         one bucket + one user + one policy (shared)
│   ├── modules/database/        one database + one user + one grant (shared)
│   ├── staging/                 staging's storage and database
│   └── instances/labo/          one lab's VM, storage and database
├── ansible/
│   ├── ansible.cfg              Ansible's settings
│   ├── socle.yml                prepares a lab VM
│   ├── deployer.yml             deploys a release on a lab VM
│   └── templates/env.j2         the lab's .env file, filled in at each deployment
├── scripts/                     one script per job, plus lib.sh (shared helpers)
├── ci/labo.yml                  the production jobs of one lab
├── .gitlab-ci.yml               the pipeline
├── .gitignore                   files the jobs create, never committed
├── .gitattributes               LF line endings for every file
└── README.md, README-zh.md      a one-page summary of this repo
```

Two small files at the bottom matter more than they look:

- `.gitignore` lists what the jobs **create** while they run: `tags.env`, `lancer.env`, `inventory.ini`,
  `e2e-results/`, `.terraform/`, `tfplan`, `plan.json`, `.docker-config/`. They must never end up in a commit.
- `.gitattributes` says `* text=auto eol=lf`: every text file is stored with Linux line endings. The scripts run in
  Linux containers, where a Windows line ending (`\r\n`) breaks a shell script.

> **Cheatsheet — step 2**
> - ✏️ **You edit:** `releases/`, `clients/`; the bot edits `staging.yml`
> - 🛠️ **The machinery:** `compose/`, `terraform/`, `ansible/`, `scripts/`, the pipeline
> - ✅ **Remember:** `.gitattributes` keeps LF line endings: scripts break with `\r\n`

---

## Step 3 — The three version files

### `staging.yml`: what staging runs

```yaml
# Pair of versions deployed on staging (https://staging.localhost, through the gateway).
# Written by the `staging:bump` jobs of back and front (commits by the pipeline bot). Never `latest`.
front: sha-206e9b28
back: sha-4627c4cb
```

- Two lines, two **image tags**. `sha-206e9b28` is the front image built from commit `206e9b28`.
- You do not edit it: the job `staging:bump` of `back` and `front` does, through the GitLab API. Its commits are
  called `chore(staging): …` and are made by the bot `pipeline-bot`.
- Every change of this file on `main` starts the deploy pipeline, which puts that pair on staging.
- The bot replaces only the `front:` and `back:` lines, so the comments above them stay as they are.

One bot commit, as GitLab shows it: the whole change is one line of `staging.yml`.

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![A commit of pipeline-bot: one line of staging.yml](../img/08-bump-commit.png)

### `releases/<version>.yml`: a frozen pair

```yaml
# Release 1.1.0: documents (a title and a file, stored in the database and in the lab's own S3 bucket).
# The pair validated together on staging by deploy pipeline 48. A release never changes once written.
front: sha-206e9b28
back: sha-4627c4cb
```

A **release** is a pair that passed on staging, given a name. It **never changes** once written: if `1.1.0` meant
something else next month, nobody could trust "the lab runs 1.1.0". To ship something new, you write `1.2.0`.

### `clients/<lab>/instance.yml`: one lab

```yaml
name: Demo Lab
release: 1.1.0
vm_template: applab/vm-template:24.04
ssh_port: 2222
host: demo.localhost
bucket: app-demo-media
replicas: 2
max_replicas: 4
```

| Key | Meaning |
| --- | --- |
| `name` | The name shown on the lab's site (`BRAND_NAME`) |
| `release` | Which `releases/<release>.yml` the lab runs. **This line is what you change to ship** |
| `vm_template` | The image the lab's "VM" is made from (built once in `devops-lab/images/vm-template`) |
| `ssh_port` | The port of the **gateway** that leads to this VM's SSH server |
| `host` | The lab's public name: https://demo.localhost |
| `bucket` | The lab's S3 bucket |
| `replicas` | Optional. How many copies of the front and of the back a deployment starts (1 when absent) |
| `max_replicas` | Optional. The most copies `devops-lab/autoscale.py` may run under load (= `replicas` when absent) |

The lab's database needs no key: its name is always `app_<lab>` (a `-` becomes `_`), and so is its user's.
[The scaling guide](SCALING.md) explains the copies and `autoscale.py`.

All three files use **flat `key: value` lines only**: no nesting, no lists. The scripts read them with `sed`
(`yaml_get` in `scripts/lib.sh`), not with a YAML library, so a nested value would not be found.

`validate` checks these files on every push: a tag must look like `sha-` + 8 hexadecimal characters, or `vX.Y.Z`,
and never `latest`; a lab's release must have its file; two labs cannot share a host, a port or a bucket; and
`1 <= replicas <= max_replicas <= 8` (the gateway has 8 places per site).

> **Cheatsheet — step 3**
> - 🔁 **staging.yml:** written by the bot, deployed on every change
> - 🧊 **releases/X.yml:** a validated pair, frozen forever
> - 🏷️ **instance.yml:** `release:` is the line you change to ship to a lab
> - ✅ **Remember:** flat `key: value` lines only: the scripts read them with `sed`

---

## Step 4 — Two ways to deploy

![Staging and a lab are deployed in two different ways](../diagrams/deploy-02-two-ways.svg)

Staging and a lab do not get their versions the same way:

| | Staging | A lab |
| --- | --- | --- |
| When | On every change of `staging.yml` on `main`, by itself | When a person clicks ▶ `<lab>:lancer` |
| Where | Containers on your PC's Docker, project `app-staging` | Containers started from the lab's "VM", `app-<lab>-vm` |
| Tool | `docker compose`, run directly by the job | Terraform creates the VM, then Ansible works on it over SSH |
| Files used | `compose/staging/compose.yml`, `scripts/staging-deploy.sh` | `terraform/instances/labo`, `ansible/*.yml`, `compose/prod/compose.yml` |

Why two ways? Staging is a test bench: it must follow every change, fast. A lab stands for a **real client
server**: it is created once, then reached from outside like any server, and changed only on purpose. The lab path
is the one you would use in a real project.

> **Cheatsheet — step 4**
> - ⚡ **Staging:** automatic, `docker compose` straight from the job
> - 🖥️ **A lab:** on a click, Terraform (the server) then Ansible over SSH (what runs on it)
> - ✅ **Remember:** the lab path is the "real server" path

---

## Step 5 — The staging path: `compose/staging` and `staging-deploy.sh`

### The Compose file

`compose/staging/compose.yml` describes two services, like `devops-lab/compose.yml` does for the tools
([the compose guide](COMPOSE.md)):

```yaml
name: app-staging

services:
  back:
    image: localhost:5050/app-lab/back:${BACK_TAG:?BACK_TAG required}
    environment:
      DATABASE_URL: mysql://${DB_NAME:?DB_NAME required}:${DB_PASSWORD:?DB_PASSWORD required}@mysql:3306/${DB_NAME}
    networks: [internal, s3, db]
  front:
    image: localhost:5050/app-lab/front:${FRONT_TAG:?FRONT_TAG required}
    networks:
      internal:
      edge:
        aliases: [app-staging-front]
```

What is new compared with the tools' Compose file:

- `${BACK_TAG:?BACK_TAG required}`: the value comes from the job's environment, and if it is missing, Compose
  **refuses to start** with that message. Nothing runs with an empty tag or an empty password.
- **No database in this file.** Staging's data lives outside its stack, like at a cloud provider: its database
  `app_staging` (user `app_staging`) on the shared MySQL `applab-mysql`, and its bucket in MinIO. The job
  `storage:staging` creates both (Step 7); `DB_NAME` and `DB_PASSWORD` come from `staging-deploy.sh`.
- Four networks: `internal` (front and back talk to each other), `edge` = `app-edge` (the gateway reaches the
  front under the name `app-staging-front`), `s3` = `app-s3` (the back reaches MinIO as `s3:9000`), `db` = `app-db`
  (the back reaches the shared MySQL as `mysql:3306`). The last three are `external`: they belong to the gateway,
  to the storage and to the database, not to staging.
- No `ports:` at all. Nothing of staging is published on your PC: the only way in is the gateway.

![Staging's networks: the gateway is the only way in](../diagrams/deploy-04-staging-networks.svg)

### The script: `scripts/staging-deploy.sh`

The job `deploy:staging` first checks that the networks `app-edge`, `app-s3` and `app-db` exist, then runs four
steps, each with a title in the log (`===== 1/4 pull =====`…):

1. **pull**: log in to the registry with the read-only key, download the pair.
2. **migrations**: run the migrations in a **throwaway container of the new back image**, while the old containers
   still serve the site. There is no database to start: the shared MySQL is always running. If a migration fails,
   the job stops here and staging keeps its current version.
3. **start**: `docker compose up -d --remove-orphans`. Only containers whose image or settings changed are recreated.
4. **check**: ask `https://staging.localhost/versions` through the gateway, like a visitor, until it shows the new
   pair (60 s at most); then ask the back whether it reaches its database and its bucket.

Then `e2e:staging` runs its checks, and staging is done.

![deploy:staging in four titled steps](../diagrams/deploy-05-staging-steps.svg)

The four titles, as they appear in the job's log.

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![The log of deploy:staging: one title per step](../img/10-deploy-staging-log.png)

> **Cheatsheet — step 5**
> - 🧩 **`${X:?message}`:** a missing value stops Compose instead of starting a broken stack
> - 🔒 **No `ports:`:** staging is reached through the gateway only
> - 🪜 **4 steps:** pull → migrate in a throwaway container → start what changed → check like a visitor
> - ✅ **Remember:** a failed migration leaves staging on its current version

---

## Step 6 — The lab path: Terraform, then Ansible

### `terraform/instances/labo`: the server, its storage and its database

**Terraform** reads files that describe infrastructure (`.tf` files), compares them with what exists, shows a
**plan** of the differences, and applies it. For one lab, `main.tf` describes three things:

- `docker_container "vm"`: the lab's "VM", named `app-<lab>-vm`, made from `vm_template`. Like a real server, the
  public SSH key of the `deploy` user is given at first boot, and **no port is published**: the VM is only on the
  gateway's network. (Lab shortcut: the VM drives your PC's Docker through its socket instead of running its own.)
- `module "storage"`: the lab's bucket, user and policy, from the shared module (Step 7).
- `module "database"`: the lab's database `app_<lab>`, its user `app_<lab>` and the grant that lets that user use
  that database only, on the shared MySQL, from the other shared module (Step 7).
- `moved { … }`: the bucket used to be declared directly in this file. This block tells Terraform it is the same
  bucket, now inside the module; without it, the plan would destroy the bucket and create another.

The **state**, Terraform's memory of what it created, is kept in GitLab, one per lab: 📍 **App Lab › deploy › Operate ›
Terraform states**. `scripts/prod-chaine.sh` sets that up, then refuses any plan that **destroys or replaces**
something unless `demo:lancer` was started with `PROD_REPLACE_VM=1`. With `PLAN_SEULEMENT=1`, it shows the plan and
stops ([Launching a lab](PROD-CHAINE.md) follows the script step by step).

![Terraform: plan, check, apply, remember](../diagrams/06-terraform.svg)

📍 **App Lab › deploy › Operate › Terraform states**

![Terraform's states in GitLab: its memory, kept by GitLab](../img/18-terraform-states.png)

### `ansible/`: what is done on the server

**Ansible** connects to a server over SSH and runs a list of **tasks** written in a **playbook**. It connects to
`127.0.0.1` on the lab's `ssh_port` (2222): the gateway forwards it to the VM.

- `ansible.cfg`: settings. `host_key_checking = False` because the lab's VM can be recreated at will and its key
  changes; the comment warns to keep it on with real servers.
- `socle.yml` ("base"): what every lab VM needs before any deployment. It waits for SSH, switches the package mirror
  to HTTPS, installs Docker and Compose, creates `/opt/app`. **Run it twice, nothing changes**.
- `deployer.yml`: deploys one release. Read its order; it is the heart of the lab path:

| # | Task | Why |
| --- | --- | --- |
| 1 | Copy `compose/prod/compose.yml` to `/opt/app/compose.yml` | The lab runs the repo's Compose file, not a copy edited by hand |
| 2 | Write `/opt/app/.env` from `templates/env.j2` (`no_log`) | Tags, name, copies, bucket, database and passwords for this lab and this release; `no_log` keeps the passwords out of the log |
| 3 | Log in to the registry, pull the images | Download first: until step 7, the old version keeps serving |
| 4 | Ask the **new** back image how many migrations are pending | Decide whether a backup is needed |
| 5 | If some are pending: back up the database to `/opt/app/backups/pre-migrate-<release>-<time>.sql.gz` | Every migration has a way back |
| 6 | Apply the migrations | |
| 7 | `docker compose up -d --remove-orphans` | The new version starts, with `replicas` copies of the front and of the back |
| 8 | Ask `https://<host>/versions` through the gateway until it shows the release's pair | The check a visitor would make |
| 9 | Ask the back whether it reaches its database and its bucket | |

There is no "start the database" task: the lab's database lives on the shared MySQL, which is always running. The
backup (task 5) runs a throwaway MySQL client container on the network `app-db` and dumps the lab's database with
the lab's own user, whose password stays in the environment (`MYSQL_PWD`), never on a command line:

```
docker run --rm --network app-db -e MYSQL_PWD mysql:8.4.13 mysqldump --single-transaction --no-tablespaces \
  -h mysql -u app_<lab> app_<lab> | gzip > backups/pre-migrate-<release>-<time>.sql.gz
```

![deployer.yml: the order that keeps the lab safe](../diagrams/deploy-06-deployer-order.svg)

The same order in the log of `demo:deployer`: the backup comes before the migration, the start after it. (In
this run no migration was pending, so the backup and the migration say `skipping`.)

📍 **App Lab › deploy › Build › Jobs › demo:deployer**

![The log of demo:deployer: backup, migration, start, checks](../img/17-deployer-log.png)

`templates/env.j2` is a **template**: `{{ front_tag }}` is replaced by the value given to Ansible, and
`{{ lookup('env', 'DB_PASSWORD') }}` by a value from the job's environment. Secrets reach Ansible through the
environment, never on the command line. The file it writes holds, among others, `FRONT_REPLICAS` and
`BACK_REPLICAS` (both = the lab's `replicas`), `DB_NAME` (`app_<lab>`) and `DB_PASSWORD` (the variable
`PROD_<LAB>_DB_PASSWORD`).

`compose/prod/compose.yml` is the staging file with four differences: no `name:` (the project name,
`app-prod-<lab>`, comes from `.env`), `APP_ENV: production`, the front's alias on `app-edge` is
`app-prod-<lab>-front`, and the front and the back have `deploy: replicas: ${FRONT_REPLICAS:-1}` /
`${BACK_REPLICAS:-1}`: several copies can run side by side, and every copy of the front carries the alias, so the
gateway finds them all ([the scaling guide](SCALING.md)).

> **Cheatsheet — step 6**
> - 🏗️ **Terraform:** plan → apply; state in GitLab, one per lab; a destroying plan needs `PROD_REPLACE_VM=1`
> - 🔧 **socle.yml:** prepares the VM, safe to run again
> - 🚀 **deployer.yml:** copy, `.env`, pull, **backup if migrating**, migrate, start, check
> - 🗄️ **The database:** on the shared MySQL, reached on `app-db` with the lab's own user `app_<lab>`
> - ✅ **Remember:** until "start", a failure changes nothing on the lab

---

## Step 7 — Storage, database and the scripts

### `terraform/modules/storage`, `terraform/modules/database` and `terraform/staging`

A **module** is a piece of Terraform used in several places. `modules/storage` creates, for one environment, a
**bucket**, a **user**, and a **policy** that lets that user list, read, write and delete in that bucket **and
nothing else**. Next to it, `modules/database` creates, on the shared MySQL `applab-mysql`, a **database**, a
**user** and a **grant** that gives that user everything on that database **and nothing on any other**. Staging
(`terraform/staging`, job `storage:staging`) and each lab (`terraform/instances/labo`, job `<lab>:infra`) use the
same two modules, so they are built the same way and none can read another's files or data. (Terraform reaches the
shared MySQL from the pipeline's jobs on `127.0.0.1:3307`, as `root`, with the variable `MYSQL_ROOT_PASSWORD`.)

So the job `storage:staging` builds **staging's data storage**: its bucket, user and policy in MinIO, and its
database, user and grant in MySQL. It even proves the isolation: staging's key and user must be refused on the
lab's bucket and database.

![The storage and database modules, used for staging and for every lab](../diagrams/deploy-07-storage-module.svg)

The proof at the end of the job's log (the database lines use a throwaway MySQL client container on `app-db`):

```
app-staging -> app-staging-media : 200 (allowed)
app_staging -> database app_staging : allowed
app-staging -> app-demo-media : 403 (refused)
app_staging -> database app_demo : refused
```

📍 **App Lab › deploy › Build › Jobs › storage:staging**

![The log of storage:staging: the isolation proof](../img/27-storage-log.png)

### `scripts/`

The YAML of the pipeline says *when*; each script says *how*. One script per job:

| Script | Job | What it does |
| --- | --- | --- |
| `validate.sh` | `validate` | Checks every file without touching a server (Step 3, and the gateway configuration; [its own guide](VALIDATE.md)) |
| `staging-wait-images.sh` | `prepare` | Reads `staging.yml`, waits until both images exist, writes `tags.env` |
| `gateway-render.sh` | (used by others) | Prints the gateway's HAProxy configuration from `STAGING_HOST` and every `instance.yml` ([its own guide](GATEWAY-RENDER.md)) |
| `gateway-apply.sh` | `gateway:apply` | Network, certificate, configuration, container: makes the gateway match the repo ([its own guide](GATEWAY-APPLY.md)) |
| `storage-staging.sh` | `storage:staging` | Terraform for staging's bucket and database, then the isolation check |
| `staging-deploy.sh` | `deploy:staging` | Step 5 |
| `staging-e2e.sh` | `e2e:staging` | Checks staging from outside, writes a JUnit report |
| `lancer-mode.sh` | `<lab>:lancer` | Writes the mode of the launch (`plan` or `appliquer`) into `lancer.env` |
| `prod-chaine.sh` | `<lab>:infra`, `:socle`, `:deployer` | Step 6: one script, three steps ([its own guide](PROD-CHAINE.md)) |
| `lib.sh` | (shared) | `yaml_get`, `title`, `registry_login`, `site_get`, `labs`, `db_name`, `db_status`, the gateway, storage and database names |

> **Cheatsheet — step 7**
> - 🪣 **modules/storage:** bucket + user + policy limited to that bucket, for staging and every lab
> - 🗄️ **modules/database:** database + user + grant limited to that database, on the shared MySQL
> - 📜 **scripts/:** one per job; `lib.sh` holds what they share
> - ✅ **Remember:** `gateway-render.sh` builds the gateway from the repo: nobody edits it by hand

---

## Step 8 — Everyday tasks

### Ship a change to staging

Nothing to do in this repo. Push on `dev` in `back` or `front`: their pipeline builds the image, `staging:bump`
writes `staging.yml`, and the deploy pipeline does the rest.

### Ship to the lab: a new release

Only once the deploy pipeline of that pair is green, `e2e:staging` included:

1. Create `releases/1.2.0.yml` with the two lines of `staging.yml`, and a comment saying what it brings.
2. In `clients/demo/instance.yml`, set `release: 1.2.0`.
3. Commit both on `main`, push, and wait until `validate` … `e2e:staging` are green.
4. On that pipeline, click ▶ `demo:lancer`. To read the plan before applying it, add `PLAN_SEULEMENT=1`; then start a new
   pipeline on `main` (**Build ▸ Pipelines ▸ New pipeline**) and click ▶ there, without the variable.

![Production changes only through a release and a click](../diagrams/05-release.svg)

📍 **App Lab › deploy › Build › Pipelines › #32**

![The ▶ button of demo:lancer, in the column prod](../img/13-pipeline-manual-button.png)

### Roll back the lab

Set `release:` back to the previous release (for example `1.1.0`), commit, push, click ▶ `demo:lancer`. The images
go back; **the database does not**: a migration already applied stays applied. If the data itself must go back, the
file written before the migration is in `/opt/app/backups/` on the VM.

### Add a lab

![Adding a lab, in five steps](../diagrams/deploy-03-add-a-lab.svg)

1. Create `clients/<lab>/instance.yml` with the six keys (plus `replicas` and `max_replicas` if the lab needs more
   than one copy). `host`, `ssh_port` (1024–65535) and `bucket` must be new.
2. In `.gitlab-ci.yml`, add the stage `prod:<lab>` to `stages:` and one more `include` of `ci/labo.yml` with
   `lab: <lab>`. `validate` refuses a lab that has no include.
3. In 📍 **App Lab › deploy › Settings › CI/CD › Variables**, add `PROD_<LAB>_DB_PASSWORD` and
   `PROD_<LAB>_S3_SECRET` (masked, protected; `<LAB>` in capitals, `-` becomes `_`). `bootstrap.py` creates them
   for `demo` only; you can add yours to its lists instead. No root password: the lab gets a database on the shared
   MySQL, not a MySQL of its own.
4. Push on `main`. `validate` checks the new file, and `gateway:apply` adds the lab's two routes: its host name
   and its SSH port.
5. Click ▶ `<lab>:lancer`: Terraform creates the VM, the bucket and the database, the socle prepares the VM, and
   the release is deployed.

### Run more copies of a lab

Set `replicas` (and `max_replicas`) in the lab's `instance.yml`, push on `main`, click ▶ `<lab>:lancer`: the
deployment starts that many copies of the front and of the back, and the gateway spreads the visitors over them.
`devops-lab/autoscale.py` can add copies under load, up to `max_replicas`; the next deployment sets the number back
to `replicas`. [The scaling guide](SCALING.md) tells the whole story.

### Change the gateway

Do not. The gateway's configuration is written by `gateway-render.sh` from the repo, on every pipeline of `main`. To
change a route, change `instance.yml` (or `STAGING_HOST` in `.gitlab-ci.yml`).

> **Cheatsheet — step 8**
> - ⚡ **Staging:** push on `dev` in back or front; nothing here
> - 🚢 **Ship:** `releases/X.yml` + `release: X` → push on main → ▶ `demo:lancer`
> - ⏪ **Roll back:** the same with the old release; the database stays migrated
> - ➕ **New lab:** `instance.yml` + stage + include + 2 variables → push → ▶
> - 📈 **More copies:** `replicas` / `max_replicas` in `instance.yml` → push → ▶
> - ✅ **Remember:** release only a pair whose `e2e:staging` is green

---

## Step 9 — Try it yourself

None of these changes anything that is deployed.

1. **Read the history.** In `repos/deploy`, run `git log --oneline -10`. Which commits came from the bot, and
   which ones shipped a release?
2. **Run the repo's checks like the pipeline does**, in a Linux container (PowerShell, in `repos/deploy`):
   ```powershell
   docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
   ```
   It ends with `Everything is valid.` (Run directly from Git Bash on Windows, its last check fails: Windows' `openssl`
   cannot write to `/tmp`. The container avoids that.)
3. **Break a rule on purpose.** In `staging.yml`, change the front tag to `latest`, run the command of exercise 2,
   read the error, then undo with `git checkout staging.yml`.
4. **See the gateway the repo describes.** In Git Bash: `sh scripts/gateway-render.sh`. Find the lines
   `use_backend lab-demo if … demo.localhost` and `server vm app-demo-vm:22`.
5. **Look at the lab's server.** From `devops-lab`:
   ```powershell
   ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 "ls /opt/app /opt/app/backups"
   ```
   The first time, answer `yes` to trust the server's key. You see `compose.yml` and one backup per release that
   had a migration, such as `pre-migrate-1.1.0-20261130T162943Z.sql.gz`. `.env` is there too but hidden (`ls -a`
   shows it); do not print it, it holds the lab's passwords.
6. **See Terraform's memory.** In GitLab, open 📍 **App Lab › deploy › Operate › Terraform states**: one state per lab,
   plus `staging`.

---

## Step 10 — Words

| Word | Meaning | In this repo |
| --- | --- | --- |
| Pair | One front tag + one back tag, tested together | `staging.yml`, `releases/*.yml` |
| Release | A pair validated on staging, given a name, never changed | `releases/1.1.0.yml` |
| Pin | Name an exact version instead of `latest` | every tag, every image |
| Instance | One client lab | `clients/demo/instance.yml` |
| Plan / apply | Terraform shows the differences, then makes them | `<lab>:infra` |
| State | Terraform's memory of what it created | **Operate › Terraform states** |
| Module | Terraform code reused in several places | `terraform/modules/storage`, `terraform/modules/database` |
| Grant | What a database user may do, and on which database | `modules/database`: everything on `app_<lab>`, nothing else |
| Replica | One copy of a service; several copies share the work | `replicas` in `instance.yml`, `deploy: replicas` in `compose/prod` |
| Playbook / task | Ansible's list of steps / one step | `ansible/deployer.yml` |
| Inventory | The list of servers Ansible connects to | `inventory.ini`, written by `prod-chaine.sh` |
| Template | A file with blanks, filled in at deployment | `ansible/templates/env.j2` |
| Socle | The base every lab VM needs before any release | `ansible/socle.yml` |

---

## Step 11 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `validate`: `'latest' is not sha-<8 hex> or vX.Y.Z (never latest)` | A tag that is not pinned | Use the `sha-…` tag of the image |
| `validate`: `release '1.2.0' has no file releases/1.2.0.yml` | `instance.yml` names a release that does not exist | Create the release file in the same commit |
| `validate`: `ssh_port 2222 is already used on the gateway` | Two labs on the same port (or host, or bucket) | Choose a new value |
| `validate`: `no include of ci/labo.yml with 'lab: <lab>'` | A lab folder without its jobs | Add the stage and the include (Step 8) |
| The lab did not change after a push | A lab changes only on a click | Click ▶ `<lab>:lancer` |
| Staging did not change after a release | A release changes labs, not staging | Staging follows `staging.yml` only |
| `validate`: `replicas '…' and max_replicas '…' must be numbers with 1 <= replicas <= max_replicas <= 8` | Fewer than 1 copy, `max_replicas` below `replicas`, or more than the gateway's 8 places | Fix the two keys in `instance.yml` |
| `This plan destroys or replaces 1 resource(s)` | The plan would remove the VM, the bucket or the database | Read the plan; if it is wanted, start a new pipeline and run ▶ `<lab>:lancer` there with `PROD_REPLACE_VM=1` |
| `MODE INCONNU : RIEN N'EST APPLIQUÉ` | `lancer.env` is missing: a job of the chain was retried more than 7 days after `<lab>:lancer`, when its artifact had expired | Start a new pipeline on `main` and run ▶ `<lab>:lancer` there |
| `variable PROD_<LAB>_DB_PASSWORD missing` | A new lab without its variables | Step 8, item 3 |
| `Docker network app-edge missing` | The gateway has never been applied | Let `gateway:apply` run (it runs on every `main` pipeline) |
| `Docker network app-db missing` | The shared MySQL has never been started | In `devops-lab`: `docker compose up -d mysql`, then retry the job |
| `variable MYSQL_ROOT_PASSWORD missing` | `bootstrap.py` has not been run since the shared MySQL arrived | Run `python bootstrap.py` in `devops-lab` ([the bootstrap guide](BOOTSTRAP.md)) |
| `… does not serve front:… back:… after 60s` | The new containers did not start, or the gateway does not reach them | Read the log above the message: it prints the containers' and the gateway's last lines |

---

## In a real project

The real deploy repo has the same three kinds of file: the staging pair, frozen releases, one folder per client.
The differences are of size and safety. Each client instance is a real server at a hosting provider, reached at an
address such as `https://<client>.example.com`, and its database is on a managed database service instead of one
shared MySQL container. Terraform drives that provider's API instead of Docker, and its state
is in a protected backend. Changes to `main` go through a merge request with a review, and production jobs run on a
protected runner. If you can follow a release through this repo, from `releases/` to ▶ to the `/versions` check, you
can follow it in the real one.
