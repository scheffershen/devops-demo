# The lab's engine: `compose.yml` step by step

**English** · [中文](COMPOSE.zh.md) · Back to [the tutorial](TUTORIAL.md)

One file starts the whole lab: `devops-lab/compose.yml`. It is under 100 lines long and starts four programs: GitLab,
a runner, MinIO and MySQL. This guide explains what Docker Compose is, then reads the file block by block, and ends
with commands to try and the mistakes beginners make. You need no Docker background.

| Block of the file | Lines | What it does in one sentence |
| --- | --- | --- |
| `name: applab` | 3 | Names the project: every volume and the default network start with `applab_` |
| `gitlab` | 6–29 | The git server, CI/CD and image registry, on http://localhost:8929 |
| `runner` | 31–38 | The program that runs every pipeline job, with the Docker of your PC |
| `minio` | 40–58 | The S3 storage that stands in for cloud buckets, API on `127.0.0.1:9000`, no web console |
| `mysql` | 60–84 | The one MySQL server shared by every environment, one database and one user each, on `127.0.0.1:3307` |
| `networks` | 86–90 | The private networks `app-s3` and `app-db`, shared with the backs of staging, of the labs and of the dev stack |
| `volumes` | 92–98 | Six named stores where the data lives, so it survives a restart |

![What compose.yml creates on this PC](../diagrams/compose-01-what-it-creates.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, grey: GitLab, the runner and
Docker, green: something stored or running, red: danger). When the guide sends you to a page of GitLab, a screenshot
shows it, with a **📍 path** above it, the same path in its dark banner, and numbered red boxes on what to click.
Each step ends with a **cheatsheet** box; Steps 11 and 12 gather everything, and [the cheatsheet](CHEATSHEET.md) has
the other commands of the lab.

---

## Step 1 — Docker Compose in five words

[The pipeline guide](GITLAB-CI.md) showed that `.gitlab-ci.yml` is a recipe that GitLab follows. `compose.yml` is
the same idea one level down: a recipe that **Docker** follows on your PC. It says "run these programs, with these
settings, and keep their data here". You run it with one command, and you can run it again at any time: Docker only
changes what differs from the file.

Five words are enough:

| Word | Meaning | In this lab |
| --- | --- | --- |
| **Image** | A packaged program, read-only, downloaded once | `gitlab/gitlab-ce:19.6.2-ce.0` |
| **Container** | A running copy of an image. You can delete it and create it again | `applab-gitlab` |
| **Service** | One entry under `services:` in the file: "run this image, like this" | `gitlab`, `runner`, `minio`, `mysql` |
| **Volume** | A folder that Docker keeps outside the container. Deleting the container keeps the volume | `applab_gitlab_data` |
| **Network** | A private network between containers. On it, a container reaches another by its name | `app-s3`, `app-db` |

And one rule that explains most of the file: **a container is disposable, a volume is not.** GitLab can be removed
and created again from its image in a minute; your repos, pipelines and images live in its volumes and come back with
it.

![Image, container, volume, network: how they fit](../diagrams/compose-03-five-words.svg)

> **Cheatsheet — step 1**
> - 📄 **The file:** `devops-lab/compose.yml`; Docker reads it from the folder you are in
> - 🧱 **Five words:** image (the program), container (a running copy), service (an entry of the file), volume (the
>   data), network (who can talk to whom)
> - ✅ **Remember:** containers are disposable, volumes are where the data lives

---

## Step 2 — The four commands you use every day

Open PowerShell in `devops-lab` (the folder that holds `compose.yml`):

```powershell
docker compose up -d      # create what is missing and start everything; -d = give me the prompt back
docker compose ps         # what runs, its state, its ports
docker compose logs -f gitlab   # follow GitLab's log (Ctrl+C stops following, not GitLab)
docker compose stop       # stop the four containers; nothing is deleted
```

`docker compose ps` shows something like this:

```
NAME            STATUS                    PORTS
applab-gitlab   Up 22 hours (healthy)     127.0.0.1:5050->5050/tcp, 127.0.0.1:8929->8929/tcp
applab-minio    Up 19 hours               127.0.0.1:9000->9000/tcp
applab-mysql    Up 36 minutes (healthy)   127.0.0.1:3307->3306/tcp
applab-runner   Up 22 hours
```

- `(healthy)`: the GitLab image checks itself every few seconds. Right after `up`, it shows `(health: starting)` for
  three to five minutes. During that time http://localhost:8929 answers "502": GitLab is not broken, it is starting.
  MySQL has a health check too, written in the file (Step 7); it is healthy within a minute.
- `127.0.0.1:8929->8929/tcp`: port 8929 of your PC leads to port 8929 of the container (Step 4).
- The runner has no port: nothing needs to reach it. It goes out to GitLab to ask for jobs.

Once `ps` shows `(healthy)`, http://localhost:8929 opens. Log in as `root`, then open the group **App Lab**:

📍 **App Lab**

![GitLab is up: the group App Lab and its three repos](../img/01-group.png)

> **Cheatsheet — step 2**
> - ▶️ **Start:** `docker compose up -d` · ⏸️ **stop:** `docker compose stop` (nothing lost)
> - 👀 **Look:** `docker compose ps` · `docker compose logs -f gitlab`
> - ⏳ **GitLab answers 502?** It is starting: wait until `ps` shows `(healthy)`

---

## Step 3 — The top of the file: comments and a project name

```yaml
# Local DevOps lab: GitLab (git + CI + registry), one runner, MinIO (fake S3) and one shared MySQL.
# Everything listens on 127.0.0.1 only. Start: docker compose up -d   Stop: docker compose stop
name: applab

services:
```

- Lines that start with `#` are comments. The first two say what the file is and how to use it.
- `name: applab` is the **project name**. Compose puts it in front of everything it names by itself: the volumes
  become `applab_gitlab_data`…, the default network becomes `applab_default`. Without this line, the project would
  be named after the folder (`devops-lab`).
- `services:` opens the list of programs. Each entry below it is one service.

> **Cheatsheet — step 3**
> - 🏷️ **Project name:** `applab` → volumes `applab_*`, network `applab_default`
> - ✅ **Remember:** `#` starts a comment; indentation (two spaces) means "belongs to the line above"

---

## Step 4 — The `gitlab` service

```yaml
  gitlab:
    image: gitlab/gitlab-ce:19.6.2-ce.0
    container_name: applab-gitlab
    shm_size: 256m
```

- `image`: GitLab Community Edition, **exact version** `19.6.2`. Never `latest` here: an upgrade of GitLab changes
  its database, so you choose the day it happens by changing this line.
- `container_name`: the container's name, fixed. Without it Compose would choose `applab-gitlab-1`. A fixed name is
  easier to type: `docker exec -it applab-gitlab bash`.
- `shm_size: 256m`: more shared memory than Docker's default (64 MB). GitLab's own documentation asks for it; with
  less, some of its parts fail in odd ways.

### Ports: how your browser reaches it

```yaml
    ports:
      - "127.0.0.1:8929:8929"   # web + API + git over HTTP
      - "127.0.0.1:5050:5050"   # container registry
```

Read `"127.0.0.1:8929:8929"` from left to right: **address of your PC : port of your PC : port in the container.**

- `127.0.0.1` means "only this PC". Another computer on your network cannot reach the lab. Without it (`"8929:8929"`)
  the port would be open to the whole network.
- `8929`: the web pages, the API and `git push` over HTTP. `5050`: the image registry, where `image:build` pushes.
- The quotes are a YAML habit: a value made of numbers and colons could be misread otherwise.

![Reading a port line and a volume line](../diagrams/compose-04-ports-volumes.svg)

What port 5050 serves: the images that `image:build` pushed, one tag per commit.

📍 **App Lab › back › Deploy › Container registry › back**

![The registry on port 5050: one tag per commit that was built](../img/06-registry.png)

### Environment: settings, and a password from `.env`

```yaml
    environment:
      GITLAB_ROOT_PASSWORD: ${GITLAB_ROOT_PASSWORD}
      GITLAB_OMNIBUS_CONFIG: |
        external_url 'http://localhost:8929'
        registry_external_url 'http://localhost:5050'
        ...
```

- `environment` gives variables to the program in the container.
- `${GITLAB_ROOT_PASSWORD}`: Compose replaces this with the value found in the file **`.env`**, next to
  `compose.yml`. That is how the password stays out of the file, and out of git (`.env` is in `.gitignore`).
- ⚠️ GitLab reads `GITLAB_ROOT_PASSWORD` **only the very first time** it starts, to create the user `root`. Changing
  it in `.env` later changes nothing: change the password in GitLab itself.
- `GITLAB_OMNIBUS_CONFIG` holds GitLab's own settings (Ruby syntax). `|` keeps the lines as they are:

| Line | Meaning |
| --- | --- |
| `external_url 'http://localhost:8929'` | The address GitLab gives in its links and clone URLs. The port in it also makes GitLab listen on 8929 inside the container, which is why the port line says `8929:8929` |
| `registry_external_url 'http://localhost:5050'` | Turns on the image registry, on port 5050. Plain HTTP is accepted because Docker trusts a registry on `localhost` |
| `puma['worker_processes'] = 0` | One web process instead of several: saves several hundred MB of RAM |
| `sidekiq['concurrency'] = 5` | Fewer background workers: enough for one user |
| `prometheus_monitoring['enable'] = false` | No built-in monitoring: saves memory and disk |
| `gitlab_kas['enable'] = false` | No agent for Kubernetes: the lab has no Kubernetes |
| `gitlab_rails['usage_ping_enabled'] = false` | GitLab sends no usage statistics |
| the two `MALLOC_CONF` lines | Ask the memory allocator to give unused memory back to the system sooner |

Even with these settings GitLab uses about 2.5 to 3 GB of RAM: stop the lab when you do not use it.

![The root password: from .env to GitLab, once](../diagrams/compose-05-env-password.svg)

### Volumes: where GitLab keeps everything

```yaml
    volumes:
      - gitlab_config:/etc/gitlab
      - gitlab_logs:/var/log/gitlab
      - gitlab_data:/var/opt/gitlab
```

Read `gitlab_data:/var/opt/gitlab` as **volume : folder in the container**. Whatever GitLab writes in
`/var/opt/gitlab` (the repos, the database, the registry's images, the pipeline logs) really goes into the volume
`applab_gitlab_data`. `/etc/gitlab` holds its configuration and secrets, `/var/log/gitlab` its logs.

> **Cheatsheet — step 4**
> - 🔢 **Version pinned:** `gitlab/gitlab-ce:19.6.2-ce.0`; you upgrade by changing that line
> - 🔌 **Ports:** `"127.0.0.1:8929:8929"` = PC address : PC port : container port; `127.0.0.1` = this PC only
> - 🔑 **Password:** `${GITLAB_ROOT_PASSWORD}` comes from `.env`, read on the first start only
> - 💾 **Data:** three volumes; `gitlab_data` holds the repos, the database and the registry
> - ✅ **Remember:** delete the container, keep the volumes, and GitLab comes back as it was

---

## Step 5 — The `runner` service

```yaml
  # Host network: the runner and its job containers reach GitLab at the same address as your browser (localhost:8929).
  runner:
    image: gitlab/gitlab-runner:alpine-v19.5.3
    container_name: applab-runner
    network_mode: host
    volumes:
      - runner_config:/etc/gitlab-runner
      - /var/run/docker.sock:/var/run/docker.sock
```

The runner is the program that **runs the pipeline jobs**. It is small, but it is the busiest part of the lab.

- `image`: GitLab Runner, version `19.5.3`, small Alpine build. A runner should stay close to GitLab's version.
- `network_mode: host`: the runner does not get a private network; it shares the network of the Docker host. So
  `localhost:8929` means the same thing for the runner as for your browser: GitLab. The comment above the service says
  exactly that.
- `runner_config:/etc/gitlab-runner`: the runner's settings file, `config.toml`, kept in a volume. It was written when
  the runner was registered with the token of `secrets/runner_token` (see [Setting up GitLab](BOOTSTRAP.md)). It
  says, among other things:
  - `executor = "docker"`: each job runs in a **new container**, from the job's `image:` (`alpine:3.20` when the job
    names none).
  - `network_mode = "host"`: job containers share the same network too, so a job reaches GitLab and the registry at
    `127.0.0.1`.
  - `volumes = ["/var/run/docker.sock:/var/run/docker.sock", …]`: job containers get the Docker socket too (next point).
- `/var/run/docker.sock:/var/run/docker.sock`: this is not a volume but a **file of your Docker** handed to the
  container. The socket is the door through which `docker` commands reach Docker. With it, the runner can start job
  containers, and a job can run `docker build`, `docker push`, or start the staging stack. That is how the deploy
  pipeline creates `app-staging`, `app-prod-demo`, `app-demo-vm` and `app-gateway`: **none of them is in
  `compose.yml`.**

⚠️ Whoever holds the Docker socket controls all of Docker on the machine. It is fine in a lab where you are the only
user. In a real project the runners are separate machines, and production jobs run on a protected runner.

![The runner and the Docker socket: how a job reaches Docker](../diagrams/compose-06-runner-socket.svg)

GitLab sees this runner as one machine with four tags. When it shows online, the service is running:

📍 **Admin › CI/CD › Runners**

![The lab's runner, online, with its four tags](../img/20-runner.png)

> **Cheatsheet — step 5**
> - 🏃 **The runner:** asks GitLab for jobs, runs each one in a fresh container (`executor = "docker"`)
> - 🌐 **network_mode: host:** `localhost:8929` means GitLab, for the runner and for its jobs
> - 🔧 **docker.sock:** lets the jobs use the Docker of your PC; that is how the pipeline creates staging and the lab
> - ✅ **Remember:** staging, the lab, its VM and the gateway are made by the pipeline, not by `compose.yml`

---

## Step 6 — The `minio` service

```yaml
  minio:
    image: bitnamilegacy/minio:latest
    container_name: applab-minio
    restart: unless-stopped     # the sites need it, like MySQL: it comes back with Docker
    ports:
      - "127.0.0.1:9000:9000"   # S3 API (this MinIO build has no web console: use mc, see docs/local/COMPOSE.md)
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD}
    volumes:
      - minio_data:/bitnami/minio/data
    networks:
      default:
      s3:
        aliases: [s3]
```

MinIO speaks the same language (the "S3 API") as cloud object storage. The lab uses it for the files uploaded in
the documents pages, with one bucket per environment (`app-dev-media`, `app-staging-media`, `app-demo-media`).

- `image: …:latest`: the one exception to "never `latest`". The official image is no longer published, and this
  archived build will not change any more. In a real project you would pin a version.
- `restart: unless-stopped`: when Docker Desktop starts, MinIO starts too, unless you stopped it yourself. The sites
  restart with Docker and need their files, so their storage comes back with them (MySQL does the same, Step 7).
  GitLab and the runner have no such line: they wait for your `docker compose up -d`.
- One port: `9000`, the S3 API that programs talk to. This MinIO build has **no web console**, so no second port is
  published for it. You look at the files with `mc`, its command line, inside the container:
  `docker exec applab-minio mc ls --recursive local/app-staging-media`.
- `minio_data:/bitnami/minio/data`: the buckets and their files live in the volume `applab_minio_data`.
- `networks`: MinIO joins **two** networks:
  - `default`: the network Compose creates for this project (`applab_default`). Every service is on it unless it
    says otherwise (the runner says `host`).
  - `s3`, with the alias `s3`: on that network, other containers reach MinIO under the name `s3`. That is why the
    backs of staging and of the labs use `S3_ENDPOINT=http://s3:9000`: an address that looks like a storage
    service, not like a container of the lab.

> **Cheatsheet — step 6**
> - 🪣 **MinIO:** fake S3; API `127.0.0.1:9000`, no web console: `docker exec applab-minio mc ls --recursive local/<bucket>`
> - 💾 **Data:** volume `applab_minio_data`
> - 🔁 **restart: unless-stopped:** MinIO comes back with Docker, because the sites need their files
> - 🔗 **Two networks:** `default` (the lab) and `s3`, where its name is `s3` → the backs use `http://s3:9000`
> - ✅ **Remember:** `latest` is acceptable here only because this image is frozen

---

## Step 7 — The `mysql` service

```yaml
  # One MySQL server shared by every environment, like a managed database service: one database and one user per
  # environment (app_dev, app_staging, app_demo), and a user can open its own database only. Terraform creates them
  # for staging and the labs, bootstrap.py for the dev stack. The backs reach it as "mysql:3306" on the network app-db.
  mysql:
    image: mysql:8.4.13
    container_name: applab-mysql
    restart: unless-stopped
    command: ["--innodb-buffer-pool-size=128M", "--performance-schema=OFF", "--max-connections=300"]
    ports:
      - "127.0.0.1:3307:3306"   # for Terraform in the pipeline and for a SQL client (3306 is often taken on a PC)
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
    volumes:
      - mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h 127.0.0.1 -uroot -p\"$$MYSQL_ROOT_PASSWORD\" --silent"]
      interval: 5s
      timeout: 5s
      retries: 30
      start_period: 20s
    networks:
      default:
      # The private network of the database: only the backs (and the dev stack) join it.
      db:
        aliases: [mysql]
```

MySQL holds the demo app's tables: the documents, the visits, the list of applied migrations. The lab runs **one**
MySQL server for every environment, like a managed database service in the cloud, and gives each environment its
own database and its own user inside it.

| Line | Meaning |
| --- | --- |
| `image: mysql:8.4.13` | An exact version, as for GitLab: a new MySQL version can change the files of the data, so you choose the day |
| `container_name: applab-mysql` | A fixed name, easy to type: `docker exec -it applab-mysql mysql -uroot -p` |
| `restart: unless-stopped` | When Docker Desktop starts, MySQL starts too, unless you stopped it yourself. The sites need it even when GitLab is off (MinIO has the same line, Step 6) |
| `command: [...]` | Settings for MySQL itself: a 128 MB memory cache, no performance statistics (saves memory), up to 300 connections at once (every back of every environment opens its own) |
| `"127.0.0.1:3307:3306"` | MySQL listens on 3306 in the container; this PC publishes it as **3307**, because a MySQL installed on Windows often holds 3306. Terraform uses it in the pipeline to create databases and users, and you can use it with a SQL client. The backs never do: they are on the network `app-db` |
| `MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}` | The password of `root`, MySQL's administrator, from `.env` (written by `bootstrap.py`). Like GitLab's, it is read at the **first** start only, when the volume is still empty |
| `mysql_data:/var/lib/mysql` | Every database lives in the volume `applab_mysql_data` |
| `healthcheck` | Every 5 s, `mysqladmin ping`: `(healthy)` means MySQL accepts connections. `start_period: 20s` gives it time to start before a failed check counts |
| `$$MYSQL_ROOT_PASSWORD` | `$$` is a plain `$` for Compose: the variable is read **inside** the container, not filled in from `.env` |
| `networks`, alias `mysql` | Like MinIO: on the network `app-db`, the backs reach it under the name `mysql`, so their address is `mysql:3306` |

### One server, one database and one user per environment

| Environment | Database | User | Password | Created by |
| --- | --- | --- | --- | --- |
| dev | `app_dev` | `app_dev` | `dev-password` (a dummy) | `bootstrap.py` (`python bootstrap.py dev`), with MySQL's own root login ([the dev environment](DEV.md)) |
| staging | `app_staging` | `app_staging` | CI/CD variable `STAGING_DB_PASSWORD` | Terraform (`terraform/staging`), job `storage:staging` |
| lab demo | `app_demo` | `app_demo` | CI/CD variable `PROD_DEMO_DB_PASSWORD` | Terraform (`terraform/instances/labo`), job `demo:infra` |

A user can open **its own database only** (`GRANT ALL` on that database, nothing else): staging's back cannot read
the lab's data, even by mistake. The job `storage:staging` proves it at every run (`app_staging -> database
app_demo : refused`). A new lab named `<lab>` gets the database and the user `app_<lab>` (a dash becomes an
underscore). Each back receives `DATABASE_URL=mysql://<user>:<password>@mysql:3306/<database>`.

![One MySQL server, one database and one user per environment](../diagrams/compose-08-one-mysql.svg)

Open a SQL prompt as the dev user (password `dev-password`), and see that it has only its own database:

```powershell
docker exec -it applab-mysql mysql -u app_dev -p app_dev
```
```
mysql> SHOW DATABASES;
+--------------------+
| Database           |
+--------------------+
| app_dev            |
| information_schema |
| performance_schema |
+--------------------+
mysql> USE app_staging;
ERROR 1044 (42000): Access denied for user 'app_dev'@'%' to database 'app_staging'
```

Type `exit` to leave.

`docker exec -it applab-mysql mysql -uroot -p` opens it as `root`, with the password `MYSQL_ROOT_PASSWORD` of
`.env`: every database, so be careful there.

> **Cheatsheet — step 7**
> - 🐬 **MySQL:** one server for every environment; `127.0.0.1:3307` from this PC, `mysql:3306` on `app-db`
> - 🗄️ **Per environment:** database and user `app_dev`, `app_staging`, `app_demo`; each user opens its own only
> - 💾 **Data:** volume `applab_mysql_data`; root password `MYSQL_ROOT_PASSWORD` in `.env`, read at the first start
> - ✅ **Remember:** `restart: unless-stopped`: MySQL comes back with Docker, because the sites need it

---

## Step 8 — The `networks` and `volumes` blocks

The bottom of the file declares the networks and volumes the services use.

```yaml
networks:
  s3:
    name: app-s3
  db:
    name: app-db

volumes:
  gitlab_config:
  gitlab_logs:
  gitlab_data:
  runner_config:
  minio_data:
  mysql_data:
```

**`networks`.** The services say `s3` and `db`; this block says their real names are `app-s3` and `app-db`. With
`name:` a network does **not** get the `applab_` prefix, so other Compose files can find it by a fixed name. The
staging and lab stacks of the deploy repo (`repos/deploy/compose/staging/compose.yml`, `…/prod/compose.yml`) and the
dev stack (`repos/docker-compose.yml`) join them like this:

```yaml
networks:
  s3:
    name: app-s3
    external: true      # "it exists already, created by someone else: do not create it, do not delete it"
  db:
    name: app-db
    external: true
```

Each of the two networks holds one service of this file and the backs (and a few short-lived helpers, such as the
container that runs the migrations), nothing else: the fronts and the gateway cannot reach the database or the storage. The network
`default` needs no declaration: Compose always creates it.

![The networks: who can reach whom, and by which name](../diagrams/compose-07-networks.svg)

**`volumes`.** Each name listed here becomes a **named volume**, `applab_<name>`. An empty value (nothing after the
colon) means "Docker's default settings". The files live inside Docker's own disk; you do not open them from Windows
Explorer. To see them:

```powershell
docker volume ls                                  # every volume, applab_* among them
docker volume inspect applab_gitlab_data          # details, and where Docker stores it
docker system df -v                               # the size of each volume
```

> **Cheatsheet — step 8**
> - 🔗 **name: app-s3, name: app-db:** fixed names with no `applab_` prefix, so other stacks can join them with
>   `external: true`
> - 💾 **Six volumes:** `applab_gitlab_config`, `_logs`, `_data`, `applab_runner_config`, `applab_minio_data`,
>   `applab_mysql_data`
> - ✅ **Remember:** `docker volume ls` and `docker system df -v` show what you would lose

---

## Step 9 — What `compose.yml` does not start

Look again at the diagram at the top of this guide: its right-hand column. Run `docker ps` and you see more containers than the four of this file:

| Container | Created by | How it starts again |
| --- | --- | --- |
| `applab-gitlab`, `applab-runner` | `compose.yml` | `docker compose up -d` |
| `applab-minio`, `applab-mysql` | `compose.yml` | with Docker, by itself (`restart: unless-stopped`) |
| `app-staging-front-1`, `-back-1` | the job `deploy:staging` (deploy repo) | with Docker, by itself |
| `app-prod-demo-front-1`, `-front-2`, `-back-1`, `-back-2` (more while [the autoscaler](SCALING.md) adds copies) | the job `demo:deployer` (Ansible), inside the VM `app-demo-vm` that `demo:infra` creates | with Docker, by itself |
| `app-demo-vm` | the job `demo:infra` (Terraform) | with Docker, by itself |
| `app-gateway` | the job `gateway:apply` | with Docker, by itself |
| `app-dev-front-1`, `-back-1` | you, in `repos/` ([the dev environment](DEV.md)) | `docker compose up -d` in `repos/` |

None of the sites has a database container of its own: their data is in `applab-mysql` (Step 7) and `applab-minio`.

That is the whole point of the lab: `compose.yml` builds the **tools** (GitLab, a runner, a storage, a database).
Everything else is built by **pipelines**, from the files of the deploy repo, as it would be in a real project. So
`docker compose stop` stops the tools, not the sites: https://staging.localhost keeps answering. But the sites use
two of these tools: while MinIO and MySQL are stopped, their pages that read files or data fail. The README's
**Start and stop** section has the command that stops the sites too.

> **Cheatsheet — step 9**
> - 🧰 **compose.yml:** the tools (GitLab, runner, MinIO, MySQL)
> - 🚀 **The pipelines:** staging, the lab, its VM, the gateway
> - ✅ **Remember:** `docker compose stop` does not stop the sites, but it stops their database and storage

---

## Step 10 — Start, stop, remove: what each command keeps

![Start, stop, remove: what each command keeps](../diagrams/compose-02-lifecycle.svg)

| Command | Containers | Volumes (your data) | Use it when |
| --- | --- | --- | --- |
| `docker compose up -d` | created if missing, started | kept | Every morning; after you change `compose.yml` |
| `docker compose stop` | stopped | kept | Every evening: it frees 3 GB of RAM |
| `docker compose start` | the same ones started | kept | After `stop` (`up -d` works too) |
| `docker compose restart gitlab` | stopped and started | kept | A service misbehaves |
| `docker compose down` | **deleted**, with `applab_default` | kept | Rarely: `up -d` recreates them from the images |
| `docker compose down -v` | **deleted** | **deleted** | Only to rebuild the lab from nothing |

⚠️ `down -v` deletes the six volumes: every repo, pipeline, image, bucket and database of the lab, staging's, the
lab demo's and the dev stack's included. There is no undo. The README's **Rebuild from nothing** section lists what
to do next.

Two details:

- After you edit `compose.yml`, `docker compose up -d` recreates **only** the services whose settings changed.
  Their volumes are kept, so a recreated GitLab still has your repos.
- `down` also tries to remove the networks `app-s3` and `app-db`. While the backs of staging, of the lab or of the
  dev stack are attached to them, Docker refuses and prints `Resource is still in use`: that is expected, and nothing
  else is affected.

> **Cheatsheet — step 10**
> - ⏸️ **Daily:** `stop` in the evening, `up -d` in the morning
> - ♻️ **Recreate:** `down` then `up -d` keeps your data
> - 🧨 **down -v:** deletes all data, no undo
> - ✅ **Remember:** `up -d` after an edit changes only what the edit touched

---

## Step 11 — Try it yourself

Each exercise takes a few minutes and breaks nothing. Run them in PowerShell in `devops-lab`.

1. **Read the state.** Run `docker compose ps`. Which services have a health check? Which one has no port, and why?
2. **Follow a log.** Run `docker compose logs -f --tail 20 runner`, then push any commit in `repos/front`. Watch the
   runner pick the jobs up (`Checking for jobs... received`) while the jobs start in GitLab (📍 App Lab › front ›
   Build › Pipelines). Press Ctrl+C to stop following.
3. **See the file as Docker sees it.** Run:
   ```powershell
   docker compose config --services
   docker compose config --no-interpolate
   ```
   The first lists the services. The second prints the whole file with `${…}` left as they are.
   ⚠️ Plain `docker compose config` prints the file **with the values of `.env` filled in**, passwords included:
   do not paste its output anywhere.
4. **Run it twice.** Run `docker compose up -d` while the lab is running. Compose prints `Running` for each service
   and changes nothing: the file already matches.
5. **Cut the storage, watch the back notice.** Stop MinIO, ask staging's back, start MinIO again:
   ```powershell
   docker compose stop minio
   docker exec app-staging-back-1 wget -qO- "http://127.0.0.1/api/v1/health?storage=1"
   docker compose start minio
   docker exec app-staging-back-1 wget -qO- "http://127.0.0.1/api/v1/health?storage=1"
   ```
   The first call fails with an error 503: the back still runs, but it cannot reach its bucket. The second answers
   `{"status":"ok", … "storage":{"status":"ok"}}`.
6. **Measure what you would lose.** Run `docker system df -v` and find the six `applab_*` volumes. The biggest one
   is `applab_gitlab_data`.
7. **See who is on the database's network.** Run:
   ```powershell
   docker network inspect app-db --format "{{range .Containers}}{{.Name}} {{end}}"
   ```
   It lists `applab-mysql` and the backs (`app-staging-back-1`, `app-prod-demo-back-1`, `-back-2` and any copy the
   autoscaler added, and `app-dev-back-1` when the dev stack runs): no front, no gateway.

---

## Step 12 — Keyword cheat sheet

| Keyword | Meaning | Example in the lab |
| --- | --- | --- |
| `name` (top level) | Project name, prefix of the volumes and of the default network | `applab` |
| `services` | The list of programs to run | `gitlab`, `runner`, `minio`, `mysql` |
| `image` | Which image, which version | `gitlab/gitlab-ce:19.6.2-ce.0` |
| `container_name` | A fixed name for the container | `applab-gitlab` |
| `ports` | `"PC address:PC port:container port"` | `"127.0.0.1:8929:8929"` |
| `environment` | Variables for the program in the container | `MINIO_ROOT_USER` |
| `${NAME}` | Replaced by the value in `.env` | `${GITLAB_ROOT_PASSWORD}` |
| `\|` | Keep the lines below as they are | `GITLAB_OMNIBUS_CONFIG: \|` |
| `volumes` (in a service) | `volume:folder in the container`, or `PC file:container file` | `gitlab_data:/var/opt/gitlab`, `/var/run/docker.sock:…` |
| `volumes` (top level) | Declares the named volumes | `gitlab_data:` |
| `networks` (in a service) | Which networks the container joins | `default`, `s3`, `db` |
| `aliases` | Another name for the container on that network | `s3`, `mysql` |
| `networks` (top level) + `name` | Declares a network, with a fixed name | `app-s3`, `app-db` |
| `external: true` | "Already exists: use it, do not create or delete it" | the staging and lab stacks of the deploy repo, the dev stack |
| `network_mode: host` | No private network: share the host's | `runner` |
| `shm_size` | Shared memory for the container | `256m` |
| `restart` | Whether Docker starts the container again by itself | `unless-stopped` (`minio`, `mysql`) |
| `command` | Replaces the image's default command, or adds options to it | `--max-connections=300` |
| `healthcheck` | A command Docker runs to know the service is ready: `(healthy)` | `mysqladmin ping` |
| `$$` | A plain `$` for the container, not read by Compose | `$$MYSQL_ROOT_PASSWORD` |

---

## Step 13 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `no configuration file provided: not found` | The command was run in another folder | `cd devops-lab` first, where `compose.yml` is |
| `The "GITLAB_ROOT_PASSWORD" variable is not set` | `.env` is missing or misspelled | Create `.env` next to `compose.yml`: [Setting up GitLab](BOOTSTRAP.md), Step 2, says how |
| `The "MYSQL_ROOT_PASSWORD" variable is not set`, and `applab-mysql` keeps restarting | On a new PC, MySQL was started before `bootstrap.py` wrote its root password into `.env` | `docker compose stop mysql`, run `python bootstrap.py`, then `docker compose up -d mysql` ([Setting up GitLab](BOOTSTRAP.md), Step 2) |
| http://localhost:8929 answers 502 | GitLab is still starting | Wait until `docker compose ps` shows `(healthy)`: three to five minutes |
| `Bind for 127.0.0.1:8929 failed: port is already allocated` | Another program uses that port | Stop it, or change the **left** number of the port line (and `external_url`) |
| `Bind for 127.0.0.1:3307 failed: port is already allocated` | A local MySQL, or an old dev stack that still has its own MySQL on 3307 | `docker ps` shows who holds it; stop it (an old dev stack: `docker compose down` in `repos/`), then `docker compose up -d mysql` |
| Staging answers, but a page with data fails | `applab-mysql` is stopped (`docker compose stop`) | `docker compose up -d mysql`; check with `docker compose ps` that it is `(healthy)` |
| The new root password in `.env` does not work | GitLab reads it on the first start only | Change it in GitLab: 📍 User settings › Password (your avatar, top right) |
| `docker` commands fail: `cannot connect to the Docker daemon` | Docker Desktop is not running | Start Docker Desktop, wait for it, try again |
| Pipelines stay `pending` | The runner is stopped | `docker compose up -d` (or `start runner`); check with `docker compose ps`, and in 📍 Admin › CI/CD › Runners |
| The PC is slow | GitLab uses about 3 GB of RAM | `docker compose stop` when you do not use the lab |
| Everything is gone after a `down` | It was `down -v` | Only `-v` deletes the volumes; rebuild with the README |

---

## In a real project

GitLab, its runners, the storage and the database are not started by one file on a laptop. GitLab runs on its own
server (for example `https://gitlab.example.com`) with backups. Each runner is a separate machine with its own
`config.toml`, and production jobs go to a protected runner. The storage is a cloud S3 service, with one bucket and
one key per environment, and the database a managed MySQL service, with one database and one user per environment,
as here. The ideas of this file still apply there: pinned versions, data in volumes and not in containers, secrets
in a file that is never committed, ports open only where they must be. Docker Compose itself is common for
small servers and for each developer's local copy of an application.
