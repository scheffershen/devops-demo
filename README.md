# Local DevOps lab

A small delivery chain for a web app ("the app") that runs entirely on this PC, to learn DevOps by using it.
It has the shape of a real one (three repos, images tagged `sha-<commit>`, `staging:bump`, a deploy pipeline,
Terraform, Ansible, one manual button per lab) but builds a tiny demo app, so a pipeline finishes in two or three minutes.

Everything runs on this PC and listens on `127.0.0.1` only: the lab touches no real server and no real project.

**New here? Start with [the tutorial](docs/local/TUTORIAL.md):** eleven lessons with screenshots that follow one change from
your keyboard to production. Also in Chinese: [中文教程](docs/local/TUTORIAL.zh.md).

**Where is everything in GitLab?** [GitLab, page by page](docs/local/GITLAB.md) visits its pages one by one, with a marked
screenshot each: signing in, the repos, commits, branches, merge requests, pipelines, job logs, the registry,
environments, variables and the runner, and which buttons change something ([中文](docs/local/GITLAB.zh.md)).

**And for a company?** [A company GitLab on VMware vSphere](docs/cloud/GITLAB-VSPHERE.md) installs GitLab and its runner
on two VMs of a VMware vSphere, step by step for a beginner: the VMs, the network, HTTPS, the
accounts, the runner, the backups and the upgrades ([中文](docs/cloud/GITLAB-VSPHERE.zh.md)). New to VMware?
[VMware vSphere for beginners](docs/cloud/VSPHERE.md) explains it first, from zero: VMs, ESXi and vCenter, datastores,
port groups, snapshots, templates and permissions, with a first VM to make and delete, and a
[cheatsheet](docs/cloud/VSPHERE-CHEATSHEET.md) ([中文](docs/cloud/VSPHERE.zh.md)).

**And the sites?** [The lab's sites on vSphere](docs/cloud/CLOUD.md) uses that GitLab to give the four other groups
Docker shows here a place of their own: a pfSense firewall for `app-gateway`, one VM for `app-staging`, one VM for
production (`app-demo-vm` and `app-prod-demo`), and a managed MySQL and an S3 storage in place of the two
containers. It has a deploy repo of its own, `repos/deploy-cloud`; `repos/deploy` stays the one of the local lab
([中文](docs/cloud/CLOUD.zh.md)). [The deploy-cloud repo: a tour, file by file](docs/cloud/DEPLOY.md) explains that
repo folder by folder, script by script ([中文](docs/cloud/DEPLOY.zh.md)).
[From the lab's repo to the real one](docs/cloud/PLATFORM.md) compares it with `platform`, the production repo it is
shaped after, with a [cheatsheet](docs/cloud/PLATFORM-CHEATSHEET.md) ([中文](docs/cloud/PLATFORM.zh.md)). New to Terraform?
[Terraform for beginners](docs/cloud/TERRAFORM.md) starts from zero, with a first file to write yourself, then reads the
lab's Terraform files line by line, with a [cheatsheet](docs/cloud/TERRAFORM-CHEATSHEET.md) ([中文](docs/cloud/TERRAFORM.zh.md)).
[Ansible for beginners](docs/cloud/ANSIBLE.md) does the same for the playbooks that fill those VMs, with its own
[cheatsheet](docs/cloud/ANSIBLE-CHEATSHEET.md) ([中文](docs/cloud/ANSIBLE.zh.md)).
[The VM applab for beginners](docs/cloud/APPLAB.md) explains the machine where those jobs run: the GitLab runner, and
the monitoring (Prometheus, Blackbox, Alertmanager, Loki, Grafana, Alloy) you can start on your own PC, with a
[cheatsheet](docs/cloud/APPLAB-CHEATSHEET.md) ([中文](docs/cloud/APPLAB.zh.md)). New to monitoring?
[Monitoring for beginners](docs/cloud/MONITORING.md) explains those six tools first, from zero, and has you build a small
monitoring of your own: a site probed, its logs, an alert raised, silenced and resolved, with a
[cheatsheet](docs/cloud/MONITORING-CHEATSHEET.md) ([中文](docs/cloud/MONITORING.zh.md)).

**What is in a `.gitlab-ci.yml`?** [Reading the pipelines](docs/local/GITLAB-CI.md) reads the pipeline file of each repo line
by line, for a beginner, with exercises ([中文](docs/local/GITLAB-CI.zh.md)).

**What does `compose.yml` start?** [The lab's engine](docs/local/COMPOSE.md) reads it block by block: the four services,
their ports, volumes and networks, and what each `docker compose` command keeps ([中文](docs/local/COMPOSE.zh.md)).

**What is in a Dockerfile?** [Dockerfiles for beginners](docs/local/DOCKERFILES.md) reads the eight Dockerfiles of
`EUROACADEMY-V4` line by line: the lab's three, the real back's two and the real front's three, each built and run for
real, with a [cheatsheet](docs/local/DOCKERFILES-CHEATSHEET.md) ([中文](docs/local/DOCKERFILES.zh.md)).

**And the real project?** Four guides for a beginner on `EUROACADEMY-V4\prod`, each run for real on this PC:
[the map](docs/project/PROJECT.md) (what it is, the folders, one click from the browser to MySQL, one laboratory, from a
commit to a laboratory), [the back](docs/project/SYMFONY.md) (the Symfony API run with a real MySQL, then read layer by
layer), [the front](docs/project/NUXT.md) (the Nuxt site, its sign-in cookies and its proxy) and
[a first change](docs/project/FIRST-CHANGE.md) (a team code, from the entity to the screen, with its migration, tests
and checks). Each has a cheatsheet ([1](docs/project/PROJECT-CHEATSHEET.md), [2](docs/project/SYMFONY-CHEATSHEET.md),
[3](docs/project/NUXT-CHEATSHEET.md), [4](docs/project/FIRST-CHANGE-CHEATSHEET.md)) ([中文](docs/project/PROJECT.zh.md)).

**How was GitLab filled in?** [Setting up GitLab](docs/local/BOOTSTRAP.md) reads `bootstrap.py`: the group, the projects,
the tokens, the CI/CD variables and the runner, and why it is safe to run again ([中文](docs/local/BOOTSTRAP.zh.md)).

**How do I follow a pipeline without the browser?** [Watching the pipelines](docs/local/STATUS.md) explains `status.py`:
the list, `--wait`, `--log` and `--play`, with real output and the code read line by line ([中文](docs/local/STATUS.zh.md)).

**What is in the deploy repo?** [The deploy repo: a guided tour](docs/local/DEPLOY.md) maps `repos/deploy` folder by
folder: the version files, the staging path and the lab path, and how to ship, roll back or add a lab
([中文](docs/local/DEPLOY.zh.md)). [Checking before deploying](docs/local/VALIDATE.md) explains `validate.sh`, the first job of its
pipeline, with every error it can show ([中文](docs/local/VALIDATE.zh.md)). [Launching a lab](docs/local/PROD-CHAINE.md) follows
`prod-chaine.sh`, the script behind the lab's button ([中文](docs/local/PROD-CHAINE.zh.md)).

**How does the API work?** [The back repo: a guided tour](docs/local/BACK.md) follows a request through the PHP code: the
routes, the checks on uploads, the database and its migrations, the S3 client, the three levels of tests and the
image ([中文](docs/local/BACK.zh.md)).

**How are the pages made?** [The front repo: a guided tour](docs/local/FRONT.md) follows a page and a form through the
Node code: settings read at start, calls to the back, post/redirect/get, streamed uploads and downloads, escaping,
the tests against a fake back, and the Claude Code helpers ([中文](docs/local/FRONT.zh.md)).

**How does one door serve every site?** [The gateway: a guided tour](docs/local/GATEWAY.md) reads the HAProxy
configuration line by line: routing by name, HTTPS and the lab's certificate authority, SSH passed through, the
five steps of `gateway:apply`, the status page and the log ([中文](docs/local/GATEWAY.zh.md)).
[Writing the gateway's configuration](docs/local/GATEWAY-RENDER.md) opens `gateway-render.sh`, the script that writes that
configuration from the labs' files ([中文](docs/local/GATEWAY-RENDER.zh.md)), and
[Bringing the gateway up to date](docs/local/GATEWAY-APPLY.md) follows the job that applies it, with real logs
([中文](docs/local/GATEWAY-APPLY.zh.md)).

**How do I try a change before I push it?** [The dev environment: a guided tour](docs/local/DEV.md) reads
`repos/docker-compose.yml`: the front and the back run from their folders, with a database and a bucket of their own
in the lab's shared MySQL and MinIO, a change shows at the next reload, and the tests, migrations and data are one
command away ([中文](docs/local/DEV.zh.md)).

**How does the lab grow under load?** [Scaling the lab](docs/local/SCALING.md) runs several copies of the lab's front and
back behind the gateway, then lets `autoscale.py` add and remove copies while `loadtest.py` sends the load
([中文](docs/local/SCALING.zh.md)). [The autoscaler](docs/local/AUTOSCALE.md) looks inside `autoscale.py`, step by step
([中文](docs/local/AUTOSCALE.zh.md)), and [Load testing](docs/local/LOADTEST.md) shows how to run and read `loadtest.py`
([中文](docs/local/LOADTEST.zh.md)).

**What is inside the image you ship?** [Know what you ship](docs/local/UPDATES.md) writes exact versions, scans each image
for known faults before staging, and lets a bot propose newer versions ([中文](docs/local/UPDATES.zh.md)).

**Need a command or a page fast?** [The cheatsheet](docs/local/CHEATSHEET.md) has the addresses, where each page is in
GitLab, the commands, every job and what to do when something breaks ([中文](docs/local/CHEATSHEET.zh.md)).

> **Quick start**
> 1. ⌨️ `docker compose up -d` in this folder, then wait 3 to 5 minutes
> 2. 🌐 Open http://localhost:8929, log in as `root` (password: `GITLAB_ROOT_PASSWORD` in `.env`)
> 3. 📍 Open the group **App Lab**: the three repos `back`, `front`, `deploy` are there
> 4. ✅ Push a change on `dev` in `repos/front` and follow it with [lesson 1 of the tutorial](docs/local/TUTORIAL.md)

## What runs

![Git pushes and runner requests reach GitLab. The gateway routes site traffic to staging and demo, and SSH to the demo VM.](docs/diagrams/readme-01-what-runs.svg)

| Thing | Address | What it is |
| --- | --- | --- |
| GitLab | http://localhost:8929 | Git server, CI/CD and container registry (registry on `localhost:5050`) |
| Staging | https://staging.localhost | Updated by itself after every push on `dev` |
| Production, lab `demo` | https://demo.localhost | Updated only when you click `demo:lancer` |
| Lab VM | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1` | The "server" of the demo lab, reached through the gateway |
| Gateway | http://localhost:8404 (status page) | The only door to the two sites and to the VM: see [The gateway](#the-gateway) |
| MinIO (S3) | no web console: `docker exec applab-minio mc ls --recursive local/app-staging-media` | Fake S3; one bucket per environment: `app-staging-media`, `app-demo-media`, and `app-dev-media` for [the dev environment](docs/local/DEV.md) |
| Documents | https://staging.localhost/documents, https://demo.localhost/documents | Upload a file with a title: see [Documents](#documents-a-file-in-s3-its-row-in-mysql) |
| MySQL (shared) | `127.0.0.1:3307` (container `applab-mysql`) | One MySQL 8.4 for every environment: databases `app_dev`, `app_staging`, `app_demo`, one user each |

One MySQL serves every environment, like a managed database service: one database and one user per environment,
and a user can open its own database only. Terraform creates staging's and each lab's (passwords: CI/CD variables
`STAGING_DB_PASSWORD` and `PROD_DEMO_DB_PASSWORD` of the deploy project); `bootstrap.py` creates the dev stack's `app_dev`.
The backs reach it as `mysql:3306` on the private network `app-db`; port `3307` on this PC is for Terraform and for
you. To open a SQL prompt: `docker exec -it applab-mysql mysql -uroot -p` (root password: `MYSQL_ROOT_PASSWORD` in
`.env`), or as staging's own user: `docker exec -it applab-mysql mysql -u app_staging -p app_staging`.

Log in to GitLab as `root`; the password is `GITLAB_ROOT_PASSWORD` in `.env`. The MinIO login is in `.env` too.

## The gateway

One container, `app-gateway` (HAProxy), is the only door of the lab. Staging, the lab's site and the lab VM publish
no port of their own: they sit with the gateway on a private Docker network, `app-edge`. Its configuration is read
line by line in [The gateway: a guided tour](docs/local/GATEWAY.md).

| You ask | The gateway |
| --- | --- |
| `https://staging.localhost` | Ends HTTPS and passes the request to the staging front |
| `https://demo.localhost` | Does the same for the lab `demo`, sharing the requests between the copies of its front |
| The same names over `http://` | Redirects to HTTPS |
| Any other name | Answers 404 |
| Port `2222` | Forwards SSH to the lab VM, without being able to read it |
| http://localhost:8404 | Shows its status page (read-only) |

![The gateway: one door for every site and server](docs/diagrams/10-gateway.svg)

Nobody types its configuration. `scripts/gateway-render.sh` of the `deploy` repo writes it from `STAGING_HOST` and
from each `clients/<lab>/instance.yml` (`host` and `ssh_port`), and the job `gateway:apply` applies it in every
pipeline of `main`. HAProxy checks the new file before it replaces the current one, and a run with nothing new
changes nothing. Each site is a `server-template` line: the gateway asks Docker for every copy of the site's front
and sends the requests to each in turn.

Names ending in `.localhost` always lead to this PC in a browser, so there is no hosts file to edit.

📍 **http://localhost:8404**

![The gateway's status page: one block per route, green when the site answers](docs/img/24-gateway-status.png)

**The browser warning.** The HTTPS certificate is signed by the lab's own certificate authority, created for this
lab only (`secrets/gateway_ca.crt`). Your browser does not know it, so it warns you: choose **Advanced ▸ Continue**.
To make the warning go away in Chrome and Edge, trust that authority for your Windows account:

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

To undo it: `certutil -delstore -user Root "App Lab local CA"`. Keep `secrets/gateway_ca.key` on this PC: once the
authority is trusted, whoever holds that key can sign a certificate your browser accepts.

> **Cheatsheet — the gateway**
> - 🌐 **Status page:** http://localhost:8404 · **what it saw:** `docker logs --tail 20 app-gateway`
> - 🔐 **Trust HTTPS once:** `certutil -addstore -user Root secrets\gateway_ca.crt`
> - 🔑 **SSH to the lab VM:** `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1`
> - ✅ **Remember:** change `clients/<lab>/instance.yml`, never the gateway by hand. More in
>   [lesson 10](docs/local/TUTORIAL.md#lesson-10--the-gateway-one-door-for-every-site).

## Documents: a file in S3, its row in MySQL

The demo app has one real feature: **Documents** (link on the home page). You upload a file with a title, and you can
list, download, rename, replace and delete it. Each environment keeps the two halves in its own places:

📍 **https://staging.localhost/documents**

![The documents page: the upload form and the list](docs/img/25-documents.png)

| What | Where | Who creates it |
| --- | --- | --- |
| The row: title, file name, type, size | The environment's database on the shared MySQL (`app_staging`, `app_<lab>`), table `documents` | Migration `002_create_documents` of the back |
| The database, and the user that opens it and only it | A MySQL database and a user of the same name: `app_staging` / `app_<lab>` | Terraform, module `terraform/modules/database` |
| The file itself | The environment's bucket: `app-staging-media` or `app-<lab>-media` | Terraform (`storage:staging`, `<lab>:infra`) |
| The key that opens that bucket, and only it | A MinIO user `app-staging` / `app-<lab>` with its own policy | Terraform, module `terraform/modules/storage` |

The secret of each key is a CI/CD variable of the deploy project (`STAGING_S3_SECRET`, `PROD_DEMO_S3_SECRET`):
Terraform gives it to the user, the deployment gives it to the back, so both always agree. The backs reach MinIO
as `s3:9000` on a private network, `app-s3`, made by `compose.yml` of this folder: that network plays the part of
the internet between a server and its cloud storage.

Accepted: PNG, JPEG, GIF, PDF and text files, 5 MB at most. The type is read from the file's content, not from its
name, and a download is always an attachment, so an uploaded file can never run as a page of the site.

![Uploading a document: file in S3, row in MySQL](docs/diagrams/11-upload.svg)

> **Cheatsheet — documents**
> - 🌐 **The page:** https://staging.localhost/documents · **the files:** `docker exec applab-minio mc ls --recursive local/app-staging-media`
> - 🔎 **The rows:** `docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM documents"'`
> - ✅ **Remember:** the file goes to the bucket first, then the row. One key per environment, proved by
>   `storage:staging`. More in [lesson 11](docs/local/TUTORIAL.md#lesson-11--files-in-s3-one-bucket-per-environment).

## Folders

```
devops-lab/
├── compose.yml          GitLab, the runner, MinIO and the shared MySQL
├── .env                 passwords and the admin token of this lab (generated, local only)
├── secrets/             SSH key of the lab VM, runner token, the gateway's certificate authority
├── bootstrap.py         one-time GitLab setup: group, projects, tokens, CI/CD variables
├── status.py            shows pipelines and job logs from the terminal
├── autoscale.py         adds and removes copies of a lab's front and back, from the load the gateway sees
├── loadtest.py          sends many requests to a lab's site through the gateway
├── images/vm-template/  the "VM template" Terraform makes servers from
├── docs/local/          the guides of this lab, on your PC
├── docs/cloud/            the guides for vSphere: a company GitLab, then the lab's sites
├── patches/             what differs for vSphere, as patch files
└── repos/
    ├── back/            demo API (PHP)      → app-lab/back
    ├── front/           demo site (Node)    → app-lab/front
    ├── deploy/          deployment only     → app-lab/deploy
    ├── updates/         the update bot      → app-lab/updates
    ├── deploy-cloud/    the same, for vSphere → app-lab/deploy of the company GitLab
    └── docker-compose.yml  the dev environment: front and back from these folders (docs/local/DEV.md)
```

## Start and stop

GitLab uses about 2.5 to 3 GB of RAM, so stop the lab when you are not using it. What each command keeps or deletes
is explained in [The lab's engine](docs/local/COMPOSE.md).

```powershell
docker compose up -d      # start (GitLab needs 3 to 5 minutes before it answers)
docker compose stop       # stop GitLab, the runner, MinIO and MySQL; nothing is lost
```

`docker compose` knows only the four containers of `compose.yml`. The gateway, the lab VM, staging and the lab's site
were made by the pipelines, so no `docker compose` command stops or starts them
([who makes which container](docs/local/COMPOSE.md#step-9--what-composeyml-does-not-start)). What happens to a container
when Docker starts is set by its restart policy:

| Containers | Restart policy | When Docker starts |
| --- | --- | --- |
| `applab-mysql`, `applab-minio`, `app-gateway`, `app-demo-vm`, `app-staging-*`, `app-prod-demo-*` | `unless-stopped` | They come back by themselves, unless you stopped them with `docker stop` |
| `applab-gitlab`, `applab-runner` | `no` | They wait for `docker compose up -d` |

The backs need the shared MySQL and MinIO: while those two are stopped, a page that reads the database or a file fails.

### Stop everything tonight, start it again tomorrow

First stop `autoscale.py` and `loadtest.py` if they are running (Ctrl+C in their terminal). Then choose one way.

**The simple way: quit Docker.** Quit Docker Desktop from its icon next to the clock, or shut the PC down: Docker
stops every container cleanly. Tomorrow, start Docker Desktop: every `unless-stopped` container comes back by itself.
Then start GitLab and the runner, in this folder:

```powershell
docker compose up -d      # GitLab answers 3 to 5 minutes later
```

**Without quitting Docker.** A container stopped with `docker stop` stays stopped, even when Docker starts again, so
write down what runs before you stop it. That list also holds every copy the autoscaler added:

```powershell
docker ps --format '{{.Names}}' | Set-Content $HOME\applab-running.txt   # the names of what runs now
docker stop -t 60 (Get-Content $HOME\applab-running.txt)                 # each one gets 60 s to stop cleanly
```

Tomorrow, start what the backs need first, then the rest of the list:

```powershell
docker start applab-mysql applab-minio
docker start (Get-Content $HOME\applab-running.txt)
```

The order of the rest does not matter: the gateway starts even when a site is not there yet (`init-addr none`), and
its status page turns green as each site answers.

**Either way, check.** The first command lists the lab's containers (every name starts with `app`) that did not come
back: start them with `docker start <name>`. The second one answers once GitLab is up again.

```powershell
docker ps -a --filter 'name=^app' --filter status=exited --format '{{.Names}}'
python status.py
```

## The chain, and where to look

![The whole delivery chain](docs/diagrams/00-whole-chain.svg)

1. **You push on `dev`** in `repos/back` or `repos/front`. Pipeline: `lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`.

   📍 App Lab › *repo* › Build › Pipelines
2. **`image:build`** builds the root `Dockerfile` once, tags the image `sha-<commit>` and pushes it to the registry
   (Deploy ▸ Container registry in the project).

   📍 App Lab › *repo* › Deploy › Container registry
3. **`image:scan`** looks for known faults in that image. A critical one that already has a repair turns the job red, and
   staging does not move: [Know what you ship](docs/local/UPDATES.md).
4. **`staging:bump`** writes that tag into `staging.yml` of `deploy` through the GitLab API. Look at the commits of
   `deploy`: they are signed by the bot `pipeline-bot`.

   📍 App Lab › deploy › Code › Commits
5. **That commit starts the deploy pipeline**: `validate` → `prepare` (waits for both images) → `gateway:apply`
   (makes the gateway match the repo) → `storage:staging` (staging's bucket and database, each with its own user) → `deploy:staging`
   (`docker compose pull` and `up`) → `e2e:staging` (smoke checks through the gateway, shown in the pipeline's Tests
   tab).
   If a newer pipeline replaces the pair before the checks run, `e2e:staging` ends with an orange warning, not a
   failure: read the checks of the newer pipeline.

   📍 App Lab › deploy › Build › Pipelines › *#number* (and its Tests tab)
6. **Production waits for you.** In the same pipeline, the `prod` column holds `demo:lancer`. Click ▸ and three jobs run
   by themselves: `demo:infra` (Terraform) → `demo:socle` (Ansible prepares the VM) → `demo:deployer` (Ansible deploys
   the release and checks it).

   📍 App Lab › deploy › Build › Pipelines › *#number*, column `prod`

📍 **App Lab › deploy › Build › Pipelines › #49**

![The deploy pipeline: staging on the left, production on the right](docs/img/09-deploy-pipeline.png)

> **Cheatsheet — the chain**
> - ⌨️ **Follow it from the terminal:** `python status.py --wait`
> - 🔎 **What staging runs:** `staging.yml` of `repos/deploy` · **what a lab runs:** `release:` in
>   `clients/<lab>/instance.yml`, then `releases/<x.y.z>.yml`
> - ✅ **Remember:** everything up to staging is automatic; production waits for the ▸ of `demo:lancer`

### The database in the chain

- **In the back's pipeline**, `image:build` starts a throwaway MySQL next to the new image, runs the migrations with
  the image itself, records a visit, and only then pushes the image. The unit tests (`test:unit`) never need a database.
- **On staging**, `deploy:staging` runs the migrations on staging's database (`app_staging` on the shared MySQL) in a
  throwaway container of the new back image while the old version still serves the site, then starts the new
  version and asks it `health?db=1`.
- **In production**, `demo:deployer` does the same on `app_demo`, and first writes a backup when migrations are
  pending: `mysqldump` in a throwaway MySQL client container, with the lab's own user, into
  `/opt/app/backups/pre-migrate-<release>-<date>.sql.gz` on the lab VM.
- **A schema change** is a new SQL file in `repos/back/migrations/`, applied in file-name order by `bin/migrate.php`
  and recorded in the table `schema_migrations`. A merged migration is never edited.

![One migration file, applied once in every environment](docs/diagrams/09-migration.svg)

What production runs is not decided by the click. It is written in git: `clients/demo/instance.yml` names a release,
and `releases/<x.y.z>.yml` lists the front and back tags of that release.

## Exercises

Do them in order; each one shows one idea.

1. **Change → staging.** In `repos/front/lib/render.js`, change some text. Commit on `dev`, push, and watch the two
   pipelines (front, then deploy). Refresh https://staging.localhost: the front version changed, production did not.
2. **A red test blocks everything.** Break a check in `repos/back/tests/run.php`, push on `dev`. `test:unit` goes red,
   no image is built, staging keeps the old version. Fix it and push again.
3. **Release → production.** In `repos/deploy`, create `releases/1.2.0.yml` with the two tags from `staging.yml`,
   and set `release: 1.2.0` in `clients/demo/instance.yml`. Commit on a branch, open a merge request, merge it
   (the **Merge** button waits until the pipeline of the merge request, with its job `validate`, is green).
   Then click `demo:lancer` in the pipeline of `main`. https://demo.localhost now shows the new versions.
4. **Look before you apply.** On `demo:lancer`, use "Run job with variables" with `PLAN_SEULEMENT=1`. `demo:infra`
   prints the Terraform plan and applies nothing; `socle` and `deployer` do nothing. To apply it, start a new pipeline
   on `main` (**Build › Pipelines › New pipeline**) and click `demo:lancer` there: in the same pipeline, the jobs that
   have passed or failed do not run again.
5. **Roll back.** Set `release: 1.0.0` again in `instance.yml`, merge, click `demo:lancer`. The old images are still
   in the registry, so nothing is rebuilt.
6. **Terraform protects the VM.** Build the VM template under a new name:
   `docker build -t applab/vm-template:24.04-r2 --label rev=2 images/vm-template`. Set `vm_template` to that name in
   `instance.yml`, merge, click `demo:lancer`. The plan wants to replace the VM, so `demo:infra` stops red. To
   accept it, start a new pipeline and run `demo:lancer` there with `PROD_REPLACE_VM=1`: the new VM takes the place
   of the old one behind the same gateway port.
7. **Add a second lab.** Copy `clients/demo` to `clients/acme` (other values: `ssh_port: 2224`,
   `host: acme.localhost`, other bucket), add `prod:acme` to `stages` and a second `include` with `lab: acme` in
   `.gitlab-ci.yml`. `validate` tells you if something is missing or used twice, and `gateway:apply` adds the two
   routes and a new certificate that covers the new name.
8. **Ansible changes nothing the second time.** Run `demo:lancer` twice and compare the `PLAY RECAP` line of
   `demo:socle`: `changed=0` on the second run.
9. **A schema change, from your PC to production.** In `repos/back`, add `migrations/003_add_visit_source.sql`
   (`ALTER TABLE visits ADD COLUMN source VARCHAR(50) NULL;`), commit on `dev`, push. Watch `image:build` apply all three
   migrations on its throwaway database, then `deploy:staging` apply the new one on staging. Then make a new release
   and click `demo:lancer`: the log of `demo:deployer` shows the backup, then `applied 003_add_visit_source`.
10. **A migration that fails stops the deployment.** Push a migration with a SQL error. `image:build` goes red, so no
    image is pushed and staging never sees it: the pipeline caught it before any server did.
11. **Restore a backup.** On the lab VM, list `/opt/app/backups/`, then load one into the database:
    `sudo zcat <file> | sudo docker exec -i applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_demo'`
    (run it from `/opt/app`; the VM drives this PC's Docker, so it reaches the shared MySQL).
12. **Move a door of the gateway.** Change `ssh_port` in `instance.yml` to `2223` and merge. `gateway:apply` replaces
    the gateway container, because the ports a container publishes are fixed when it is created. The VM is not
    touched: `ssh -p 2223` reaches the same server. Put `2222` back afterwards.
13. **Watch the gateway work.** Keep http://localhost:8404 open and run
    `docker stop app-staging-front-1`: the line `staging` turns red within seconds and https://staging.localhost
    answers 503, while https://demo.localhost still works. `docker start app-staging-front-1` brings it back.
14. **Each environment has its own bucket.** Upload a file on https://staging.localhost/documents, then list the
    bucket with `docker exec applab-minio mc ls --recursive local/app-staging-media` (this MinIO build has no web
    console; `mc` is its command line, inside the container): the file is under `documents/`, and
    `local/app-demo-media` does not have it. `docker exec applab-minio mc admin user list local` shows that each
    environment has its own user and policy. The job `storage:staging` ends by proving it: the staging key lists its
    bucket (200) and is refused the lab's (403).
15. **A file that disappeared.** Delete a document's object with
    `docker exec applab-minio mc rm local/app-staging-media/documents/<name>` (the name comes from `mc ls`), then
    click **Download** on the site: it says the file is no longer in the storage, instead of sending an empty file.

**Where to watch each exercise**, and the lesson of [the tutorial](docs/local/TUTORIAL.md) that explains it:

| # | 📍 Watch it here | Lesson |
| --- | --- | --- |
| 1 | App Lab › front › Build › Pipelines, then App Lab › deploy › Build › Pipelines; https://staging.localhost | 1–4 |
| 2 | App Lab › back › Build › Pipelines: `test:unit` red, the rest grey | 2 |
| 3 | App Lab › deploy › Code › Merge requests, then the ▸ of `demo:lancer`; https://demo.localhost | 5 |
| 4 | the name of `demo:lancer` › Variables, then the log of `demo:infra` | 5, 6 |
| 5 | the ▸ of `demo:lancer`; https://demo.localhost | 5 |
| 6 | the log of `demo:infra`: `2 to add, 2 to destroy` | 6 |
| 7 | the logs of `validate` and `gateway:apply` | 10 |
| 8 | the `PLAY RECAP` line of `demo:socle` | 7 |
| 9 | the logs of `image:build`, `deploy:staging`, `demo:deployer` | 9 |
| 10 | the log of `image:build` (red) | 9 |
| 11 | `ssh … -p 2222 deploy@127.0.0.1`, then `/opt/app/backups/` | 7, 9 |
| 12 | the log of `gateway:apply`; `ssh -p 2223 …` | 10 |
| 13 | http://localhost:8404 | 10 |
| 14 | `docker exec applab-minio mc ls --recursive local/app-staging-media`; the log of `storage:staging` | 11 |
| 15 | https://staging.localhost/documents | 11 |

## From the terminal

Each command is explained, with its real output, in [Watching the pipelines](docs/local/STATUS.md).

```powershell
python status.py                               # latest pipelines and their jobs
python status.py --wait                        # same, until nothing is running
python status.py --log deploy demo:infra     # end of a job log
python status.py --play deploy demo:lancer   # same as clicking ▸
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
python autoscale.py --once                     # the lab's load and the copies it would want; changes nothing
python autoscale.py                            # adds and removes copies of the lab demo, until Ctrl+C
python loadtest.py --workers 4 --seconds 60    # load on https://demo.localhost/documents (in another terminal)
```

`autoscale.py` and `loadtest.py` are explained in [Scaling the lab](docs/local/SCALING.md), and each has its own guide:
[The autoscaler](docs/local/AUTOSCALE.md) and [Load testing](docs/local/LOADTEST.md).

To push from `repos/*`, git asks for a login the first time: user `root`, password from `.env`.

## How this differs from a real project

| A real project | This lab |
| --- | --- |
| Four runners on four machines (`back-runner`, `front-runner`, `staging-runner`, `deploy-runner`) | One runner on this PC that carries the four tags |
| Staging runs on the test VM | Staging runs as containers on this PC |
| Terraform creates a VM on a hypervisor and a bucket at a cloud provider | Terraform creates a container that behaves like a server, and a bucket in MinIO |
| Each lab VM has its own Docker engine | The lab VM drives this PC's Docker engine (its Docker socket is shared) |
| A migration framework, scheduled jobs, a database of real data | A home-made migration runner (`bin/migrate.php`), one table, no cron |
| A managed database service, one database and one user per environment | One MySQL container on this PC (`applab-mysql`), one database and one user per environment made by Terraform, reached on the private network `app-db` |
| An orchestrator (Kubernetes, a cloud provider) adds and removes copies of a site | `autoscale.py` reads the gateway's counters and runs `docker compose --scale` on the lab VM |
| Daily encrypted backups copied off the VM | Only the backup taken before a migration, kept on the lab VM |
| A firewall in front of the servers, public DNS names, certificates from a public authority | One HAProxy container as gateway, names in `.localhost`, a certificate authority made for the lab |
| Files at a cloud S3 provider, one access key per environment | MinIO on this PC, one user and policy per environment made by Terraform, reached on the private network `app-s3` |
| Monitoring, alerts, log collection | None of that |
| Protected runner and environments for production | Variables are protected, but there is one user (`root`) who can do everything |

Two things to know about this PC:

- Scripts that call GitLab from Windows use `127.0.0.1`, not `localhost`: here the IPv6 attempt on `localhost` stalls
  for a minute before falling back. Browsers and git are not affected.
- The `minio/minio` image is no longer published on Docker Hub, so the lab uses Bitnami's archived build
  (`bitnamilegacy/minio`), pinned to `latest` because it has no newer tag. Fine for a lab, not for real use.

## Rebuild from nothing

```powershell
docker compose down -v                         # deletes GitLab, the registry, MinIO, the shared MySQL and their data
docker rm -f app-staging-front-1 app-staging-back-1 app-demo-vm app-gateway
docker rm -f $(docker ps -aq --filter name=app-prod-demo-)   # every copy of the lab's front and back
docker volume rm app-gateway-conf; docker network rm app-edge  # the gateway's configuration and its network
```

Then: `docker compose up -d gitlab minio mysql` (the shared MySQL `applab-mysql` is part of `compose.yml`, so a plain
`docker compose up -d` starts it too), wait until http://localhost:8929 answers, create the admin token
(`LAB_ROOT_TOKEN` of `.env`) with `gitlab-rails runner`, delete `secrets/runner_token`, run `python bootstrap.py`,
register the runner with the new `secrets/runner_token`, build `images/vm-template`, and push the four repos again.
The exact commands are in [Setting up GitLab](docs/local/BOOTSTRAP.md), Step 2.
