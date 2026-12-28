# Dockerfiles for beginners: the eight images of EUROACADEMY-V4, line by line

**English** · [中文](DOCKERFILES.zh.md) · Cheatsheet: [DOCKERFILES-CHEATSHEET.md](DOCKERFILES-CHEATSHEET.md) · The lab's demo images in context: [The back repo](BACK.md#step-8--the-image-dockerfile) · [The front repo](FRONT.md) · Back to [the tutorial](TUTORIAL.md)

A **Dockerfile** is a recipe: a short text file that says how to build an **image**, the frozen box that holds a
program and everything it needs. The folder `D:\Sandbox\EUROACADEMY-V4` holds eight of them: two in the real back
(`back/`), three in the real front (`front/`), and three in the lab (`devops-lab/`). This page reads all eight, line
by line, from the smallest to the biggest, for someone who has never written one. You build each image on your PC,
run it, and see what each line did.

You need **Docker Desktop** and the four folders `back`, `front`, `platform` and `devops-lab` side by side in
`D:\Sandbox\EUROACADEMY-V4`, as they are on this PC. Nothing else: no GitLab, no VM, no account.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | image, container, build context, registry | read |
| 2 | the eight Dockerfiles: where, what, who builds them | read |
| 3 | the twelve instructions, once | read |
| 4 | layers and the cache | read |
| 5 | `devops-lab/images/vm-template/Dockerfile`: a fake VM | build it, run it with and without a key |
| 6 | `devops-lab/repos/back/Dockerfile`: the demo API | build it, call its health |
| 7 | `devops-lab/repos/front/Dockerfile`: the demo pages | build it, call its health |
| 8 | `.dockerignore`: what Docker gets to see | read the back's and the front's |
| 9 | `back/Dockerfile` (1): arguments and stages | read |
| 10 | `back/Dockerfile` (2): the `build` stage | read |
| 11 | `back/Dockerfile` (3): the `runtime` stage | build it, run it, test its cron |
| 12 | `back/docker/php/Dockerfile`: the old dev image | watch it fail, and why |
| 13 | `front/Dockerfile`: build, then keep only the result | build it, run it |
| 14 | `front/Dockerfile.dev`: an image for coding | read it with its compose file |
| 15 | `front/Dockerfile.e2e`: an image of tests | build it, run it |
| 16 | the eight side by side | read |
| 17 | the mistakes every beginner makes | keep it for later |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says
at its bottom what its colours mean. Every Dockerfile is shown whole, with its line numbers; the tables named
**Line** point at those numbers. The comments of the real back and front are in French: the tables say what they mean.
Each step ends with a **cheatsheet** box; the [cheatsheet page](DOCKERFILES-CHEATSHEET.md) gathers them.

**What was tested.** On 4 December 2026, on a Windows PC with Docker Desktop 29.10, every Dockerfile was built from
the folders as they are, every image was run, and every output on this page comes from those runs. The images were
named `tut/…` so they do not mix with the lab's own. Your times, sizes and IDs will differ.

---

## Step 1 — What a Dockerfile is

![From a Dockerfile to a running container](../diagrams/df-01-build-run.svg)

Four words carry the whole page:

| Word | Meaning | Like |
| --- | --- | --- |
| **image** | a read-only box: a small Linux, a program, its libraries, its settings, and the command that starts it | a VM template, a frozen disk |
| **container** | an image that runs: a process on your machine that sees only the image's files, plus what you give it | a VM started from the template |
| **Dockerfile** | the recipe of an image: one instruction per line, read from the top | a cooking recipe |
| **build context** | the folder you hand to `docker build`; the recipe can copy only files from it | the ingredients on the table |

You turn a Dockerfile into an image with **`docker build`**, and an image into a container with **`docker run`**:

```powershell
docker build -t my-image:1.0 .        # . = the build context: this folder, and its Dockerfile
docker run --rm my-image:1.0          # start a container; --rm: delete it when it stops
```

`-t` gives the image a **name** and a **tag** (`name:tag`); the tag is usually a version, like `4.1.0` or
`sha-1a2b3c4d`. To reach another machine, an image is **pushed** to a **registry** (Docker Hub, GitLab's registry at
`localhost:5050` in the lab), and **pulled** from it. The image itself never changes: what changes from one
environment to the next comes from outside at `docker run`: **environment variables** (`-e`), **ports** (`-p`) and
**volumes** (`-v`). That is how staging and production run **the same image**: you will see this idea in all eight
Dockerfiles.

> **Cheatsheet — step 1**
> - 📦 **image** = recipe built · **container** = image running · **context** = the folder Docker may copy from
> - 🔨 `docker build -t name:tag .` · ▶️ `docker run --rm name:tag`
> - 🌍 one image everywhere; settings come at `docker run`: `-e` `-p` `-v`

---

## Step 2 — The eight Dockerfiles of EUROACADEMY-V4

| # | File | Makes | Starts from | Stages | Built by | Lines |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `devops-lab/images/vm-template/Dockerfile` | a fake "VM": Ubuntu, SSH, a user `deploy` | `ubuntu:24.04` | 1 | Terraform, in the lab | 19 |
| 2 | `devops-lab/repos/back/Dockerfile` | the lab's demo API (PHP, no framework) | `php:8.3.38-cli-alpine` | 1 | the lab's GitLab pipeline | 26 |
| 3 | `devops-lab/repos/front/Dockerfile` | the lab's demo pages (Node, no package) | `node:24.24.0-alpine` | 1 | the lab's GitLab pipeline | 15 |
| 4 | `back/Dockerfile` | the real API: Symfony on FrankenPHP | `dunglas/frankenphp` | 4 | the back's pipeline (`docker build` in `.gitlab-ci.yml`) | 93 |
| 5 | `back/docker/php/Dockerfile` | an old development image: PHP-FPM | `php:8.2-fpm-alpine` | 1 | nobody any more | 52 |
| 6 | `front/Dockerfile` | the real site: Nuxt, served by Node | `node:20.20.2-alpine` | 2 | the front's pipeline | 77 |
| 7 | `front/Dockerfile.dev` | the site in development mode, on your PC | `node:20.20.2-alpine` | 1 | `docker-compose.dev.yml` | 30 |
| 8 | `front/Dockerfile.e2e` | the end-to-end tests (Playwright), without the site | `mcr.microsoft.com/playwright` | 1 | the front's pipeline | 54 |

Two more files matter: **`back/.dockerignore`** and **`front/.dockerignore`**, the lists of what Docker must not
see (Step 8). The lab's Dockerfiles are short on purpose: read them first, then the real ones, which use the same
instructions and a few more tricks.

> **Cheatsheet — step 2**
> - 🧪 lab: `vm-template` · demo `back` · demo `front` (15 to 26 lines)
> - 🏭 real: `back/Dockerfile` (4 stages) · `front/Dockerfile` (2 stages) · `.dev` · `.e2e` · old `docker/php`
> - 📄 a Dockerfile not named `Dockerfile` is built with `-f`: `docker build -f Dockerfile.e2e .`

---

## Step 3 — The twelve instructions, once

![Build time or run time: when each instruction acts](../diagrams/df-05-build-or-run.svg)

A Dockerfile is a list of **instructions**, one per line, in capitals by habit. A line that ends with `\` goes on on
the next line. A line that starts with `#` is a comment. These twelve cover all eight files:

| Instruction | What it does | Example from this page |
| --- | --- | --- |
| `FROM` | the image to start from; a second `FROM` starts a new **stage** | `FROM ubuntu:24.04` |
| `ARG` | a value given at **build** time with `--build-arg`, with a default; gone in the running container | `ARG APP_VERSION=dev` |
| `ENV` | an environment variable **kept in the image**: every container has it | `ENV NODE_ENV=production` |
| `WORKDIR` | the current folder for what follows, created if missing | `WORKDIR /app` |
| `COPY` | copy files from the build context (or `--from` another stage) into the image | `COPY src src` |
| `RUN` | run a command **during the build**; its result becomes part of the image | `RUN apt-get install …` |
| `USER` | the user for what follows and for the container | `USER node` |
| `EXPOSE` | says which port the program listens on; documentation only, it opens nothing | `EXPOSE 3000` |
| `HEALTHCHECK` | a command Docker runs every so often to say `healthy` or `unhealthy` | `CMD wget … /health` |
| `LABEL` | a note stuck on the image (`docker inspect` shows it) | `LABEL org.opencontainers.image.version=…` |
| `CMD` | the command a container runs **by default**; `docker run image other-command` replaces it | `CMD ["node", "server.js"]` |
| `ENTRYPOINT` | the program that always runs; `CMD` or the words after `docker run image` become its arguments | `ENTRYPOINT ["/entrypoint.sh"]` |

**`RUN` happens once, at build time; `CMD` happens every time a container starts.** That is the first thing to know.

**Two ways to write a command.** `CMD ["node", "server.js"]` (the **exec form**, a JSON list) starts `node` directly:
it is process number 1 and receives Docker's stop signal. `CMD node server.js` (the **shell form**) starts `/bin/sh -c
"node server.js"`: a shell in between. All eight files use the exec form for `CMD` and `ENTRYPOINT`, and the shell
form for `RUN`, where shell features (`&&`, `|`, `>`) are welcome.

> **Cheatsheet — step 3**
> - 🏗️ build time: `FROM` `ARG` `COPY` `RUN` · ▶️ run time: `ENV` `USER` `CMD` `ENTRYPOINT` `HEALTHCHECK`
> - ⏱️ `RUN` = once, when building · `CMD` = each start, replaceable
> - 📝 `CMD ["prog", "arg"]` (exec form) for what runs; shell form for `RUN`

---

## Step 4 — Layers and the cache

![Each step is kept in the cache; a change rebuilds that step and every step after it](../diagrams/df-02-layers.svg)

Each `RUN`, `COPY` and `ADD` adds a **layer**: the files it changed, stacked on the layers before. Docker **keeps every
step in a cache**. On the next build, a step whose instruction and input files did not change is not run again: the
log says `CACHED`. The first step that changed is run again, **and every step after it**, because they sit on top of
it.

Hence the one rule that shapes every Dockerfile on this page: **what changes rarely goes first, what changes often
goes last.** System packages, then the list of dependencies (`composer.json`, `package.json`), then the install, then
your code. You will see `back/Dockerfile` and `front/Dockerfile` copy their dependency lists **alone** before the rest,
just for this.

Two more facts about layers:

- A file deleted in a later layer still weighs in the earlier one. So a `RUN` that downloads and then cleans up
  (`apt-get … && rm -rf /var/lib/apt/lists/*`) does both **in the same line**.
- `docker history <image>` lists the layers and their size. You will use it in Step 5.

> **Cheatsheet — step 4**
> - 🧱 each `RUN` / `COPY` = a layer · unchanged step = `CACHED`
> - 🔁 one change rebuilds **that step and all after it** → stable things first, your code last
> - 🧹 download and clean up **in the same `RUN`**

---

## Step 5 — `devops-lab/images/vm-template/Dockerfile`: a fake VM

In the lab, Terraform makes "VMs" that are in fact containers of this image
(`repos/deploy/terraform/instances/labo/main.tf`, `resource "docker_container" "vm"`). Ansible then logs in by SSH as
`deploy` and configures them like real servers. The image must therefore look like a fresh server: SSH, Python, a
user with `sudo`.

```dockerfile
 1  # "VM template" of the lab: a small Ubuntu server with SSH, Python (for Ansible) and a `deploy` user with sudo.
 2  # Terraform makes one container per lab from this image; Ansible then configures it like any server.
 3  # Build:  docker build -t applab/vm-template:24.04 images/vm-template
 4  FROM ubuntu:24.04
 5
 6  RUN apt-get update \
 7   && apt-get install -y --no-install-recommends openssh-server python3 python3-apt sudo ca-certificates \
 8   && rm -rf /var/lib/apt/lists/* \
 9   && mkdir -p /run/sshd \
10   && useradd --create-home --shell /bin/bash deploy \
11   && echo 'deploy ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/deploy \
12   && chmod 440 /etc/sudoers.d/deploy \
13   && printf 'PasswordAuthentication no\nPermitRootLogin no\n' > /etc/ssh/sshd_config.d/lab.conf
14
15  COPY entrypoint.sh /entrypoint.sh
16  RUN chmod 755 /entrypoint.sh
17
18  EXPOSE 22
19  ENTRYPOINT ["/entrypoint.sh"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1–3 | comments | what the image is, and how to build it: a good habit, copied by every file on this page |
| 4 | `FROM ubuntu:24.04` | start from the official Ubuntu 24.04: the same system as the lab's real VMs on vSphere |
| 6 | `apt-get update` | download the list of packages: a fresh image has none |
| 7 | `apt-get install -y --no-install-recommends …` | `-y`: answer yes, nobody is there to type it; `--no-install-recommends`: only what is needed, a smaller image. `openssh-server` for SSH, `python3` and `python3-apt` because Ansible runs Python on the server, `sudo`, `ca-certificates` for HTTPS |
| 8 | `rm -rf /var/lib/apt/lists/*` | delete the package lists **in the same `RUN`**: 50 MB that would stay in the layer otherwise (Step 4) |
| 9 | `mkdir -p /run/sshd` | the SSH server refuses to start without this folder |
| 10 | `useradd --create-home --shell /bin/bash deploy` | the user Ansible logs in as |
| 11–12 | `echo 'deploy ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/deploy` · `chmod 440` | `deploy` may run anything as root without a password, like the default user of a cloud VM; `sudo` ignores a rule file that others may write, hence 440 |
| 13 | `printf '…' > /etc/ssh/sshd_config.d/lab.conf` | SSH by key only, and never as `root` |
| 6–13 | one `RUN`, joined by `&&` | one layer, and the build stops at the first command that fails |
| 15–16 | `COPY entrypoint.sh /entrypoint.sh` · `RUN chmod 755` | the start script, from the build context (this folder), made executable |
| 18 | `EXPOSE 22` | SSH listens on 22; the lab's gateway forwards a port to it |
| 19 | `ENTRYPOINT ["/entrypoint.sh"]` | every container of this image starts with that script |

The script, `devops-lab/images/vm-template/entrypoint.sh`:

```sh
 1  #!/bin/sh
 2  # First boot of the "VM": installs the public key given by Terraform (like cloud-init), then runs the SSH server.
 3  set -eu
 4
 5  : "${AUTHORIZED_KEY:?AUTHORIZED_KEY missing: the public key allowed to log in as deploy}"
 6  install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
 7  printf '%s\n' "$AUTHORIZED_KEY" > /home/deploy/.ssh/authorized_keys
 8  chown deploy:deploy /home/deploy/.ssh/authorized_keys
 9  chmod 600 /home/deploy/.ssh/authorized_keys
10
11  exec /usr/sbin/sshd -D -e
```

| Line | Code | What it means |
| --- | --- | --- |
| 3 | `set -eu` | stop at the first error (`-e`) or unknown variable (`-u`) |
| 5 | `${AUTHORIZED_KEY:?…}` | no variable `AUTHORIZED_KEY`: print the message and stop. The key is **not** in the image: Terraform gives it at start (`env = ["AUTHORIZED_KEY=…"]`) |
| 6–9 | `install -d -m 700 …` · `chmod 600` | the key file, with the rights SSH demands, or it ignores it |
| 11 | `exec /usr/sbin/sshd -D -e` | `exec`: sshd **replaces** the shell and becomes process 1; `-D` stays in the foreground (a container stops when process 1 ends), `-e` logs to the screen, so `docker logs` shows it |

![docker run: the start script checks, then hands over to the program](../diagrams/df-06-entrypoint.svg)

**Build it.** From `D:\Sandbox\EUROACADEMY-V4\devops-lab`, in PowerShell:

```powershell
docker build --no-cache -t tut/vm-template:24.04 images/vm-template
```

`--no-cache` here only to see every step really run. The end of the log:

```text
#6 [2/4] RUN apt-get update  && apt-get install -y --no-install-recommends openssh-server python3 ...
#6 DONE 86.3s
#7 [3/4] COPY entrypoint.sh /entrypoint.sh
#7 DONE 0.8s
#8 [4/4] RUN chmod 755 /entrypoint.sh
#8 DONE 1.7s
#9 naming to docker.io/tut/vm-template:24.04 0.1s done
```

`[2/4]` is step 2 of 4: the `FROM` is step 1, and the comments, `EXPOSE` and `ENTRYPOINT` are not steps. Run the same
command again without `--no-cache`: every step says `CACHED` and the build takes a second.

**Look at the layers.**

```powershell
docker history tut/vm-template:24.04 --format "{{.Size}}`t{{.CreatedBy}}"
```

```text
0B      ENTRYPOINT ["/entrypoint.sh"]
0B      EXPOSE 22/tcp
4.1kB   RUN /bin/sh -c chmod 755 /entrypoint.sh # bu…
8.19kB  COPY entrypoint.sh /entrypoint.sh # buildkit
59.8MB  RUN /bin/sh -c apt-get update  && apt-get in…
0B      /bin/sh -c #(nop)  CMD ["/bin/bash"]
87.6MB  /bin/sh -c #(nop) ADD file:7121eb4a5ba391efb…
```

Read it from the bottom: Ubuntu's own 87.6 MB, then our packages (59.8 MB), then the script. `EXPOSE` and
`ENTRYPOINT` weigh nothing: they are settings, not files. (These numbers come from the first, cached build; the
`--no-cache` build above gave 205 MB in all, with newer packages.)

**Run it without a key, then with one.**

```powershell
docker run --rm tut/vm-template:24.04
```

```text
/entrypoint.sh: 5: AUTHORIZED_KEY: AUTHORIZED_KEY missing: the public key allowed to log in as deploy
```

Line 5 of the script did its job: no key, no start. With a key (here a fake one, enough to see the file appear):

```powershell
docker run -d --name tut-vm -e AUTHORIZED_KEY="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIExampleOnly tutorial" tut/vm-template:24.04
docker logs tut-vm
docker exec tut-vm ls -la /home/deploy/.ssh
docker exec tut-vm sh -c "sshd -T | grep -Ei '^(passwordauthentication|permitrootlogin)'"
docker rm -f tut-vm
```

```text
Server listening on 0.0.0.0 port 22.
Server listening on :: port 22.

drwx------ 2 deploy deploy 4096 Dec  4 10:56 .
drwxr-x--- 1 deploy deploy 4096 Dec  4 10:56 ..
-rw------- 1 deploy deploy   58 Dec  4 10:56 authorized_keys

permitrootlogin no
passwordauthentication no
```

`docker exec` runs a command **inside** a running container: the way to check what the Dockerfile did.

> **Cheatsheet — step 5**
> - 🖥️ `vm-template` = Ubuntu + SSH + Python + `deploy` with `sudo` · key given at start, never in the image
> - 🧹 `apt-get update && install --no-install-recommends … && rm -rf /var/lib/apt/lists/*` in **one** `RUN`
> - 🔍 `docker history` = the layers · `docker exec` = look inside · `exec` in a script = process 1

---

## Step 6 — `devops-lab/repos/back/Dockerfile`: the demo API

The lab's back is a small PHP API with no framework ([The back repo](BACK.md)). Its image is one stage, 26 lines.

```dockerfile
 1  # Production image of the demo back. One image for every environment:
 2  # nothing about staging or a lab is baked in, it all comes from environment variables at start
 3  # (DATABASE_URL, APP_ENV, BRAND_NAME, S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY, S3_SECRET_KEY). The same image also runs
 4  # the migrations (php bin/migrate.php) and a check of the documents API (php bin/smoke.php).
 5  # Build:  docker build --build-arg APP_VERSION=sha-12345678 -t back:sha-12345678 .
 6  FROM php:8.3.38-cli-alpine
 7
 8  # MySQL driver for PDO.
 9  RUN docker-php-ext-install pdo_mysql
10
11  ARG APP_VERSION=dev
12  ENV APP_VERSION=${APP_VERSION}
13
14  WORKDIR /app
15  COPY public public
16  COPY src src
17  COPY bin bin
18  COPY migrations migrations
19
20  # Files up to 5 MB are accepted (the API refuses what is bigger); the server limits sit a little above.
21  # Several workers: a download or an upload does not block the health check.
22  ENV PHP_CLI_SERVER_WORKERS=4
23
24  EXPOSE 80
25  HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health || exit 1
26  CMD ["php", "-d", "upload_max_filesize=6M", "-d", "post_max_size=7M", "-d", "display_errors=0", "-d", "log_errors=1", "-S", "0.0.0.0:80", "public/index.php"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1–5 | comments | the promise of the image: **one image for every environment**, settings at start |
| 6 | `FROM php:8.3.38-cli-alpine` | the official PHP 8.3 image, command-line variant, on **Alpine**, a Linux of a few MB: the image weighs 149 MB in all |
| 9 | `RUN docker-php-ext-install pdo_mysql` | a helper of the official PHP images: compiles and enables a PHP extension, here the MySQL driver |
| 11 | `ARG APP_VERSION=dev` | a build argument: the pipeline gives `--build-arg APP_VERSION=sha-…`; without it, `dev` |
| 12 | `ENV APP_VERSION=${APP_VERSION}` | copy it into an `ENV`, so the **running** container knows its version (`/api/v1/health` shows it). An `ARG` alone would be gone |
| 14 | `WORKDIR /app` | the folder of the code; the `COPY` below write into it |
| 15–18 | `COPY public public` … | four folders only. `tests/`, `scripts/` and `docker/` stay out: what is not copied cannot leak or weigh |
| 22 | `ENV PHP_CLI_SERVER_WORKERS=4` | PHP's built-in server answers four requests at a time |
| 24 | `EXPOSE 80` | the API listens on 80 inside the container |
| 25 | `HEALTHCHECK …` | every 10 s, call the API's own health page; 5 failures in a row = `unhealthy`. `wget` comes with Alpine |
| 26 | `CMD ["php", "-d", …, "-S", "0.0.0.0:80", "public/index.php"]` | start PHP's built-in web server on every address, port 80, every request going to `public/index.php`; `-d` sets a PHP setting on the command line |

Lines 11 and 12 come **after** line 9 on purpose: a new version changes the `ARG`, and everything after it runs again
(Step 4). Placed before line 9, each version would compile the MySQL driver again.

**Build it and run it.** From `D:\Sandbox\EUROACADEMY-V4\devops-lab`:

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/lab-back:tut-1 repos/back
docker run -d --name tut-back -p 127.0.0.1:18080:80 tut/lab-back:tut-1
curl.exe -i http://127.0.0.1:18080/api/v1/health
docker ps --filter name=tut-back --format "{{.Names}}  {{.Status}}"
```

```text
HTTP/1.1 200 OK
{"status":"ok","version":"tut-1"}

tut-back  Up 17 seconds (healthy)
```

`-p 127.0.0.1:18080:80` = port 18080 of your PC, on `127.0.0.1` only, goes to port 80 of the container. The version
`tut-1` went in by `--build-arg`, through the `ARG`, into the `ENV`, and out by the health page. `(healthy)` is the
`HEALTHCHECK` at work. No `DATABASE_URL` was given, yet the plain health answers: it only says "the process answers".

**One thing missing.** Ask who runs the server:

```powershell
docker exec tut-back id
docker rm -f tut-back
```

```text
uid=0(root) gid=0(root) groups=0(root),...
```

This Dockerfile has no `USER`: the API runs as **root** inside its container. In a demo it is acceptable; the real
back (Step 11) and every Node image on this page run as an ordinary user.

> **Cheatsheet — step 6**
> - 🏷️ `ARG APP_VERSION` → `ENV APP_VERSION` = the version reaches the running container
> - 📂 `COPY` only what runs · `HEALTHCHECK` → `(healthy)` in `docker ps`
> - ⚠️ no `USER` = root · `-p 127.0.0.1:host:container` = reachable from your PC only

---

## Step 7 — `devops-lab/repos/front/Dockerfile`: the demo pages

The lab's front is a Node program with no package ([The front repo](FRONT.md)). 15 lines:

```dockerfile
 1  # Production image of the demo front. Configuration (API_BASE, APP_ENV, BRAND_NAME) is read at start, never baked in.
 2  # Build:  docker build --build-arg APP_VERSION=sha-12345678 -t front:sha-12345678 .
 3  FROM node:24.24.0-alpine
 4
 5  ARG APP_VERSION=dev
 6  ENV APP_VERSION=${APP_VERSION} NODE_ENV=production
 7
 8  WORKDIR /app
 9  COPY package.json server.js ./
10  COPY lib lib
11
12  USER node
13  EXPOSE 3000
14  HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1:3000/health || exit 1
15  CMD ["node", "server.js"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 3 | `FROM node:24.24.0-alpine` | Node 24 on Alpine, **pinned**: every build takes 24.24.0. A short tag such as `24-alpine` **moves**: each build takes the newest Node 24 (the real front pins too, `20.20.2`, Step 13) |
| 5–6 | `ARG` · `ENV APP_VERSION=… NODE_ENV=production` | the version, as in Step 6; one `ENV` may set several variables. `NODE_ENV=production` is the usual signal "no development helpers" |
| 9 | `COPY package.json server.js ./` | two files into `/app` (`./` = the `WORKDIR`); a `COPY` of several files ends with a folder and a `/` |
| 10 | `COPY lib lib` | the rest of the code. No `npm install`: this front uses no package |
| 12 | `USER node` | the official Node images come with a user `node` (uid 1000); from here on, nothing runs as root |
| 13–15 | `EXPOSE` · `HEALTHCHECK` · `CMD` | port 3000 (above 1024: an ordinary user may listen on it), the health page, and the start |

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/lab-front:tut-1 repos/front
docker run -d --name tut-front -p 127.0.0.1:13000:3000 -e APP_ENV=tutorial tut/lab-front:tut-1
curl.exe http://127.0.0.1:13000/health
docker logs tut-front
docker exec tut-front id
docker rm -f tut-front
```

```text
{"status":"ok","version":"tut-1"}
front tut-1 listening on 3000, API_BASE=http://localhost:8000/api/v1/
uid=1000(node) gid=1000(node) groups=1000(node)
```

`-e APP_ENV=tutorial` is a setting given at start, the way staging and production get theirs; `API_BASE` was not
given, so the program used its own default.

> **Cheatsheet — step 7**
> - 👤 `USER node` = no root; ports above 1024 need no privilege
> - 🎯 `24-alpine` moves · `24.24.0-alpine` is pinned
> - ⚙️ `-e NAME=value` at `docker run` = the setting of one environment

---

## Step 8 — `.dockerignore`: what Docker gets to see

![What the build sees: your folder minus .dockerignore](../diagrams/df-07-dockerignore.svg)

At `docker build`, the whole build context is sent to Docker **before** the first line is read. A `.dockerignore`, at
the root of the context, lists what is left out, with the same patterns as `.gitignore`. Three reasons:

1. **Secrets.** A `COPY . .` copies everything it sees, an `.env` with passwords or a private key included.
2. **Speed.** `node_modules` or `vendor` can be hundreds of MB, sent for nothing.
3. **The cache.** A file that changes all the time (a log, a cache folder) in the context makes `COPY . .` run again.

**`back/.dockerignore`** (67 lines, the main ones):

| Line | Pattern | Why |
| --- | --- | --- |
| 2–14 | `.git`, `.claude`, `.vscode`, `.php-cs-fixer*` … | the history and the tools of developers |
| 17–18 | `.env` · `.env.*` | **never** a settings file in the image: everything comes from environment variables |
| 21–23 | `vendor` · `var` · `node_modules` | rebuilt inside the image by `composer install`; a local copy could be for another PHP |
| 26–40 | `tests`, `docs`, `tools`, `scripts`, `phpunit.xml*` … | useful to develop, useless to run |
| 42 | `!resources/migration/*.csv` | `!` = an **exception**: line 39 left out every `*.csv`, these come back in |
| 45–52 | `*.sql`, `*.dump`, `*.pem`, `*.key`, `config/jwt` | dumps of the database, keys: never in an image |
| 55–58 | `public/uploads` … | files of users |
| 61–67 | `Dockerfile`, `.dockerignore`, `docker/php`, `docker/mysql`, `docker/nginx` … | the files of the old development setup (Step 12) |

Line 61 leaves out `Dockerfile` itself: no harm, `docker build` reads the Dockerfile apart from the context. But line 65,
`docker/php`, has a consequence you will meet in Step 12.

**`front/.dockerignore`** (12 lines): `node_modules` at every level (`.app/node_modules`, `layers/*/node_modules`…),
the build outputs `.nuxt`, `.output`, the logs, `.git` and `test-results`. Without it, the front's context would carry
the `node_modules` of your PC, made for Windows, into a Linux image.

The lab's three folders have no `.dockerignore`: their Dockerfiles copy named folders only, never `.`.

> **Cheatsheet — step 8**
> - 🚫 `.dockerignore` = what the build never sees · same patterns as `.gitignore` · `!` = exception
> - 🔐 always out: `.env*`, keys, dumps, `.git` · 🐘 out: `vendor`, `node_modules`
> - 📌 with `COPY . .`, a `.dockerignore` is **mandatory**

---

## Step 9 — `back/Dockerfile` (1): arguments and stages

![The real back: four stages, only the last one is the image](../diagrams/df-03-back-stages.svg)

The real API is a Symfony application served by **FrankenPHP** (a web server with PHP built in). Its Dockerfile has
93 lines and **four stages**. A **stage** begins at each `FROM … AS name`; a later stage can copy files from an
earlier one with `COPY --from=name`. Only the **last** stage becomes the image: the others are scaffolding, thrown away
with everything they installed. This is a **multi-stage build**.

```dockerfile
 1  # syntax=docker/dockerfile:1
 2  # Image de production de l'API EuroAcademy v4 (docs/DOCKER.md) : FrankenPHP (mode classique) + PHP 8.3.
 3  # Une seule image, deux commandes : web (défaut) et cron (`env TZ=Europe/Paris supercronic /etc/supercronic/crontab`).
 4  # Construire :  docker build --build-arg APP_VERSION=4.1.0 -t euroacademy-back:4.1.0 .
 5
 6  ARG FRANKENPHP_VERSION=1.13.5
 7  ARG COMPOSER_VERSION=2.11.1
 8
 9  FROM composer:${COMPOSER_VERSION} AS composer-bin
10
11  # ─── Base : FrankenPHP + extensions PHP + binaires système utilisés par l'application ──────────────────────
12  FROM dunglas/frankenphp:${FRANKENPHP_VERSION}-php8.3-bookworm AS base
13
14  # ffmpeg : remux « faststart » des vidéos MP4 (VideoFaststartService, fail-open) ; ghostscript : import PDF d'un
15  # chapitre (ChapterService, fail-open) ; tzdata : crontab en heure de Paris ; curl : HEALTHCHECK.
16  RUN apt-get update \
17      && apt-get install -y --no-install-recommends ca-certificates curl tzdata ghostscript ffmpeg \
18      && rm -rf /var/lib/apt/lists/*
19
20  # pdo_mysql (Doctrine), intl, zip (SCORM, exports), gd (images, logos PDF, variantes WebP), bcmath/exif
21  # (PhpSpreadsheet, métadonnées d'images), opcache. mbstring, iconv, ctype, fileinfo, xml, dom sont déjà dans l'image.
22  RUN install-php-extensions pdo_mysql intl zip gd bcmath exif opcache
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `# syntax=docker/dockerfile:1` | not a plain comment: a **parser directive**, on the very first line. Docker downloads the newest Dockerfile syntax 1.x before reading the rest (the log shows `docker/dockerfile:pull token`) |
| 2–4 | comments | "Production image of the API. One image, two commands: web (default) and cron. Build: …" |
| 6–7 | `ARG FRANKENPHP_VERSION=1.13.5` · `ARG COMPOSER_VERSION=2.11.1` | arguments placed **before any `FROM`**: they may be used **only** in `FROM` lines. One place to change a version |
| 9 | `FROM composer:${COMPOSER_VERSION} AS composer-bin` | stage 1, named `composer-bin`: the official Composer image. Nothing is done in it: it is there to lend its `composer` program to a later stage (line 26) |
| 12 | `FROM dunglas/frankenphp:…-php8.3-bookworm AS base` | stage 2, `base`: FrankenPHP 1.13.5 with PHP 8.3 on Debian 12 ("bookworm"). Everything both later stages need goes here |
| 14–15 | comment | why each package: `ffmpeg` to make MP4 videos start fast, `ghostscript` to import PDFs, `tzdata` for the Paris time of the cron, `curl` for the `HEALTHCHECK` |
| 16–18 | `RUN apt-get update && apt-get install … && rm -rf …` | the same pattern as Step 5. `ffmpeg` and `ghostscript` pull in many libraries: this layer weighs 481 MB, the biggest of the image's 1.81 GB |
| 20–21 | comment | what each PHP extension is for; `mbstring`, `iconv`, `xml`… are already in the base image |
| 22 | `RUN install-php-extensions pdo_mysql intl zip gd bcmath exif opcache` | a helper shipped in the FrankenPHP image: installs the system libraries an extension needs, compiles it, enables it, and removes the compilers. It was the slowest step here: 233 s |

On this PC the whole first build took **567 s**, nearly ten minutes; the time per stage from the log:

```text
composer-bin 1/1   20.5 s   FROM composer:2.11.1
base 1/3           50.6 s   FROM dunglas/frankenphp:1.13.5-php8.3-bookworm  (download)
base 2/3          137.7 s   RUN apt-get update && apt-get install ...
base 3/3          233.1 s   RUN install-php-extensions ...
build 4/6          25.1 s   RUN composer install ...
build 6/6          11.3 s   RUN composer dump-autoload ... cache:warmup
runtime 7/7         5.8 s   COPY --from=build /app /app
```

Docker builds stages **in parallel** when they do not depend on each other: in the log, `runtime 1/7` (the download of
supercronic) ran while `build` was installing the PHP packages. A second build, with only code changed, reuses all of
`base` from the cache and takes a minute.

> **Cheatsheet — step 9**
> - 🪜 `FROM … AS name` = a stage · `COPY --from=name` = take files from it · last stage = the image
> - 📌 `ARG` before the first `FROM` = usable in `FROM` lines only
> - 🧩 `install-php-extensions` (FrankenPHP image) · `docker-php-ext-install` (official PHP images)

---

## Step 10 — `back/Dockerfile` (2): the `build` stage

```dockerfile
24  # ─── Build : dépendances de production + cache prod chauffé ────────────────────────────────────────────────
25  FROM base AS build
26  COPY --from=composer-bin /usr/bin/composer /usr/local/bin/composer
27  ENV COMPOSER_ALLOW_SUPERUSER=1 APP_ENV=prod APP_DEBUG=0 APP_RUNTIME_OPTIONS='{"disable_dotenv":true}'
28  WORKDIR /app
29
30  COPY composer.json composer.lock symfony.lock ./
31  RUN composer install --no-dev --no-interaction --no-progress --no-scripts --prefer-dist
32
33  COPY . .
34  # Valeurs FACTICES, seulement pour cette commande (jamais dans une couche ENV de l'image) : le conteneur de
35  # compilation a besoin que les paramètres d'environnement se résolvent, pas de joindre quoi que ce soit.
36  RUN composer dump-autoload --no-dev --optimize --classmap-authoritative \
37      && APP_SECRET=build-only-not-a-secret \
38         DATABASE_URL='mysql://build:build@127.0.0.1:3306/build?serverVersion=8.0.45&charset=utf8mb4' \
39         JWT_SECRET_KEY=/nonexistent/private.pem JWT_PUBLIC_KEY=/nonexistent/public.pem JWT_PASSPHRASE=build \
40         MAILER_DSN=null://null MAIL_FROM_ADDRESS=build@example.invalid MAIL_FROM_NAME=build \
41         APP_BASE_URL=https://ci.example.invalid SUPPORT_FROM_EMAIL=ci@example.invalid SUPPORT_RECIPIENT_EMAIL=build@example.invalid \
42         OVH_S3_ENDPOINT=http://localhost OVH_S3_REGION=build OVH_S3_BUCKET=build OVH_S3_ACCESS_KEY=build \
43         OVH_S3_SECRET_KEY=build OVH_S3_PUBLIC_URL=http://localhost OVH_S3_PRESIGNED_EXPIRATION=3600 \
44         LOCK_DSN=flock MICROSOFT_TENANT_ID=build MICROSOFT_CLIENT_ID=build MICROSOFT_CLIENT_SECRET=build \
45         php bin/console cache:warmup --env=prod --no-debug \
46      && rm -rf var/log/* \
47      && mkdir -p var/log
```

| Line | Code | What it means |
| --- | --- | --- |
| 24–25 | `FROM base AS build` | stage 3 starts from stage 2: the system and PHP are ready |
| 26 | `COPY --from=composer-bin /usr/bin/composer /usr/local/bin/composer` | take one file from stage 1: the `composer` program. Composer is needed to build, not to run: it stays in this stage |
| 27 | `ENV COMPOSER_ALLOW_SUPERUSER=1 APP_ENV=prod …` | settings for this stage only: Composer may run as root (it warns otherwise), Symfony in production mode, and `disable_dotenv`: Symfony must not look for a `.env` file |
| 30 | `COPY composer.json composer.lock symfony.lock ./` | the **dependency lists alone**, before the code |
| 31 | `RUN composer install --no-dev … --no-scripts --prefer-dist` | download the libraries into `vendor/`: `--no-dev` without the test tools, `--no-scripts` because the scripts need the code, not there yet. Lines 30–31 are the cache trick of Step 4: a change of code does not run this 25 s step again; only a change of `composer.lock` does |
| 33 | `COPY . .` | now the code: everything the `.dockerignore` lets through (Step 8) |
| 36 | `composer dump-autoload --no-dev --optimize --classmap-authoritative` | build the map "class → file" once, so PHP never searches the disk for a class |
| 37–44 | `APP_SECRET=build-only-not-a-secret DATABASE_URL=… … php bin/console …` | the comment says it: **dummy values**, for this command only. `NAME=value command` on one line sets a variable for that command alone: it is not an `ENV`, so it is in no layer and no container. Symfony refuses to warm up if a setting it expects is missing; it does not need to reach anything |
| 45 | `php bin/console cache:warmup --env=prod --no-debug` | compile Symfony's container, routes and templates now, at build time, instead of on the first request |
| 46–47 | `rm -rf var/log/* && mkdir -p var/log` | leave no log of the build in the image |

You can check the dummy values stayed behind. In the finished image (Step 11):

```powershell
docker run --rm tut/back:tut-1 sh -c "env | grep -E '^(APP_|TZ|JWT)' | sort"
```

```text
APP_DEBUG=0
APP_ENV=prod
APP_RUNTIME_OPTIONS={"disable_dotenv":true}
APP_VERSION=tut-1
JWT_PUBLIC_KEY=/run/secrets/jwt/public.pem
JWT_SECRET_KEY=/run/secrets/jwt/private.pem
TZ=UTC
```

No `APP_SECRET`, no `DATABASE_URL`: those come from the runtime `ENV` (Step 11), and the build-only values are gone.

![Where a setting ends up](../diagrams/df-08-settings.svg)

> **Cheatsheet — step 10**
> - 📋 copy the **lock files** alone, install, **then** `COPY . .` → code changes skip the install
> - 🧪 `NAME=value command` in a `RUN` = for that command only, never in the image · `ENV` = in every container
> - 🔥 warm the cache at build time: the first request is not slow

---

## Step 11 — `back/Dockerfile` (3): the `runtime` stage

```dockerfile
49  # ─── Runtime ─────────────────────────────────────────────────────────────────────────────────────────────────
50  FROM base AS runtime
51
52  ARG APP_VERSION=dev
53  # Aucun fichier .env dans l'image : `disable_dotenv` interdit à Symfony d'en chercher un, seule la
54  # configuration par variables d'environnement s'applique. Les chemins des clés JWT sont les points de montage.
55  ENV APP_ENV=prod \
56      APP_DEBUG=0 \
57      APP_VERSION=${APP_VERSION} \
58      APP_RUNTIME_OPTIONS='{"disable_dotenv":true}' \
59      JWT_SECRET_KEY=/run/secrets/jwt/private.pem \
60      JWT_PUBLIC_KEY=/run/secrets/jwt/public.pem \
61      XDG_CONFIG_HOME=/config \
62      XDG_DATA_HOME=/data \
63      TZ=UTC
64
65  ARG SUPERCRONIC_VERSION=v0.2.51
66  ARG SUPERCRONIC_SHA256=cc232108374e8e2b537045f2d5eaa1229f619db314c3ba6a14d38b35dc0aa123
67  RUN curl -fsSL -o /usr/local/bin/supercronic \
68          "https://github.com/aptible/supercronic/releases/download/${SUPERCRONIC_VERSION}/supercronic-linux-amd64" \
69      && echo "${SUPERCRONIC_SHA256}  /usr/local/bin/supercronic" | sha256sum -c - \
70      && chmod 0755 /usr/local/bin/supercronic
71
72  # Utilisateur non root ; FrankenPHP lie le port 80 grâce à la capacité (pas de root).
73  RUN useradd --system --uid 10001 --user-group --home-dir /app --shell /usr/sbin/nologin app \
74      && setcap CAP_NET_BIND_SERVICE=+eip /usr/local/bin/frankenphp \
75      && mkdir -p /config/caddy /data/caddy /run/secrets/jwt \
76      && chown -R app:app /config /data
77
78  COPY docker/prod/php.ini "$PHP_INI_DIR/conf.d/99-app.ini"
79  COPY docker/prod/Caddyfile /etc/caddy/Caddyfile
80  COPY docker/crontab /etc/supercronic/crontab
81
82  WORKDIR /app
83  COPY --from=build --chown=app:app /app /app
84
85  USER app
86  EXPOSE 80
87
88  HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
89      CMD curl -fsS http://127.0.0.1/api/v1/health || exit 1
90
91  # Web par défaut. Cron (heures de Paris : supercronic suit TZ) :
92  #   command: ["env", "TZ=Europe/Paris", "supercronic", "/etc/supercronic/crontab"]   (HEALTHCHECK à désactiver)
93  CMD ["frankenphp", "run", "--config", "/etc/caddy/Caddyfile"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 50 | `FROM base AS runtime` | stage 4, the image, starts again from `base`: **not** from `build`. So Composer and the `ENV` of line 27 are not here |
| 52 | `ARG APP_VERSION=dev` | the version, given by the pipeline (`--build-arg APP_VERSION="$APP_VERSION"` in `back/.gitlab-ci.yml`) |
| 53–54 | comment | "No `.env` file in the image: only environment variables count. The JWT key paths are mount points." |
| 55–63 | `ENV …` | one `ENV`, nine variables, joined by `\`. The JWT keys are **files mounted at start** in `/run/secrets/jwt/`, never copied into the image; `XDG_*` tell FrankenPHP where it may write; `TZ=UTC` |
| 65–66 | `ARG SUPERCRONIC_VERSION` · `ARG SUPERCRONIC_SHA256` | the version of **supercronic** (a cron made for containers), and the fingerprint of its file |
| 67–68 | `curl -fsSL -o … https://github.com/…` | download it. `-f`: fail on an HTTP error instead of saving the error page |
| 69 | `echo "<sha256>  <file>" \| sha256sum -c -` | check the download against the expected fingerprint: a different file stops the build. **Always** check what you download from the internet in a Dockerfile |
| 73 | `useradd --system --uid 10001 --user-group … --shell /usr/sbin/nologin app` | a user `app`, with a fixed uid (the mounted JWT keys must be readable by uid 10001), that cannot log in |
| 74 | `setcap CAP_NET_BIND_SERVICE=+eip /usr/local/bin/frankenphp` | ports below 1024 are for root; this gives FrankenPHP alone the right to listen on 80, so it needs no root |
| 75–76 | `mkdir -p …` · `chown -R app:app /config /data` | the only folders the server writes to |
| 78–80 | `COPY docker/prod/php.ini …` · `Caddyfile` · `crontab` | three settings files from the repo: PHP's limits (512 MB, uploads up to 512 MB, `opcache.validate_timestamps = 0`: the code never changes in an image), the web server (port 80, HTTP only: TLS is done by Traefik in front), the cron table |
| 83 | `COPY --from=build --chown=app:app /app /app` | take the finished application from stage 3, owned by `app` |
| 85 | `USER app` | from here on, and in every container: uid 10001 |
| 88–89 | `HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3` | `--start-period`: failures in the first 20 s do not count, time to start |
| 91–92 | comment | the **cron container** uses the same image with another command, and no health check |
| 93 | `CMD ["frankenphp", "run", "--config", "/etc/caddy/Caddyfile"]` | the default command: the web server |

**One image, two jobs.** `CMD` is only a default. The platform starts the same image twice: once as is (web), once
with `env TZ=Europe/Paris supercronic /etc/supercronic/crontab` (cron). Two containers, one image, one version.

**Build it.** From `D:\Sandbox\EUROACADEMY-V4\back`:

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/back:tut-1 .
docker image ls tut/back
```

```text
tut/back   tut-1   ...   1.81GB
```

**Run it without settings.** The image holds no settings: a container without them cannot work.

```powershell
docker run -d --name tut-bp -p 127.0.0.1:18081:80 tut/back:tut-1
curl.exe -s -o NUL -w "%{http_code}`n" http://127.0.0.1:18081/api/v1/health
docker rm -f tut-bp
```

```text
500
```

**Run it with learning-only settings.** Write `learn.env` in any folder, with fake values (the same names as lines
37–44, and nothing real):

```text
APP_SECRET=learn-only-not-a-secret
DATABASE_URL=mysql://learn:learn@127.0.0.1:3306/learn?serverVersion=8.0.45&charset=utf8mb4
JWT_PASSPHRASE=learn
MAILER_DSN=null://null
MAIL_FROM_ADDRESS=learn@example.invalid
MAIL_FROM_NAME=learn
APP_BASE_URL=https://learn.example.invalid
SUPPORT_FROM_EMAIL=learn@example.invalid
SUPPORT_RECIPIENT_EMAIL=learn@example.invalid
OVH_S3_ENDPOINT=http://localhost
OVH_S3_REGION=learn
OVH_S3_BUCKET=learn
OVH_S3_ACCESS_KEY=learn
OVH_S3_SECRET_KEY=learn
OVH_S3_PUBLIC_URL=http://localhost
LOCK_DSN=flock
MICROSOFT_TENANT_ID=learn
MICROSOFT_CLIENT_ID=learn
MICROSOFT_CLIENT_SECRET=learn
```

```powershell
docker run -d --name tut-bp -p 127.0.0.1:18081:80 --env-file learn.env tut/back:tut-1
curl.exe -i http://127.0.0.1:18081/api/v1/health
curl.exe -i "http://127.0.0.1:18081/api/v1/health?db=1"
docker exec tut-bp id
docker rm -f tut-bp
```

```text
HTTP/1.1 200 OK
{"status":"ok","version":"tut-1"}

HTTP/1.1 503 Service Unavailable
{"status":"error","version":"tut-1","database":"unavailable"}

uid=10001(app) gid=999(app) groups=999(app)
```

`--env-file` reads the variables from a file: the way to give many at once. The plain health answers; with `?db=1` it
also tries the database, and honestly says there is none. And the server runs as `app`, not root.

**Where the 1.81 GB goes.** `docker history` lists the layers of the image, newest first (the lines of 0 B left out):

```powershell
docker history tut/back:tut-1 --format "{{.Size}}`t{{.CreatedBy}}"
```

```text
187MB   COPY --chown=app:app /app /app # buildkit
16.4kB  COPY docker/crontab /etc/supercronic/crontab…
16.4kB  COPY docker/prod/Caddyfile /etc/caddy/Caddyf…
28.7kB  COPY docker/prod/php.ini /usr/local/etc/php/…
59.8MB  RUN |3 APP_VERSION=tut-1 SUPERCRONIC_VERSION…
15.5MB  RUN |3 APP_VERSION=tut-1 SUPERCRONIC_VERSION…
7MB     RUN /bin/sh -c install-php-extensions pdo_my…
481MB   RUN /bin/sh -c apt-get update     && apt-get…
...
59.8MB  COPY /usr/local/bin/frankenphp /usr/local/bi…
```

The application with its `vendor/` is 187 MB; supercronic 15.5 MB; the packages of lines 16–18 481 MB. And one
surprise: the `RUN` of lines 73–76 weighs **59.8 MB**, exactly the size of FrankenPHP lower down. `setcap` changes the
file `frankenphp`, and a layer cannot change a file of the layer below: it holds a **whole new copy**. The same
happens to any `chmod` or `chown` of a big file in a later `RUN`. (`RUN |3 …` is how Docker writes a `RUN` that sees
three build arguments.) The rest is the FrankenPHP image itself.

**Test the cron command** without starting any cron: supercronic's `-test` reads the table and stops.

```powershell
docker run --rm --no-healthcheck tut/back:tut-1 env TZ=Europe/Paris supercronic -test /etc/supercronic/crontab
```

```text
level=info msg="read crontab: /etc/supercronic/crontab"
level=info msg="crontab is valid"
```

The words after the image name replaced the `CMD`: that is the "second job" of the image.

> **Cheatsheet — step 11**
> - 🔁 last stage `FROM base`, not `FROM build` → build tools stay behind · `COPY --from=build --chown=…`
> - 🔐 secrets: mounted files or `-e` / `--env-file` at start, **never** in the image · download + `sha256sum -c`
> - 👤 `useradd --uid 10001` + `setcap` = port 80 without root · same image, other `CMD` = the cron

---

## Step 12 — `back/docker/php/Dockerfile`: the old development image

This file is left from an older way of working on the back: PHP-FPM behind nginx, with MySQL, all in containers.
`back/docs/MAINTENANCE.md` calls `docker/php/` "a development environment"; no compose file of the repo uses it any
more. It is still worth reading: it shows the **classic** way of writing a PHP image, and three faults a beginner meets.

```dockerfile
 1  FROM php:8.2-fpm-alpine
 2
 3  # Install system dependencies
 4  RUN apk add --no-cache \
 5      bash \
 6      curl \
 7      git \
 8      unzip \
 9      icu-dev \
10      libzip-dev \
11      oniguruma-dev \
12      freetype-dev \
13      libjpeg-turbo-dev \
14      libpng-dev \
15      libxml2-dev \
16      linux-headers
17
18  # Install PHP extensions
19  RUN docker-php-ext-configure gd --with-freetype --with-jpeg \
20      && docker-php-ext-install -j$(nproc) \
21          pdo_mysql \
22          zip \
23          intl \
24          opcache \
25          mbstring \
26          gd \
27          xml \
28          bcmath \
29          sockets
30
31  # Install APCu
32  RUN pecl install apcu redis \
33      && docker-php-ext-enable apcu redis
34
35  # Composer
36  COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
37
38  # PHP config
39  COPY docker/php/php.ini /usr/local/etc/php/conf.d/app.ini
40
41  WORKDIR /var/www/html
42
43  # Non-root user
44  RUN addgroup -g 1000 symfony && adduser -u 1000 -G symfony -s /bin/bash -D symfony \
45      && chown -R symfony:symfony /var/www/html
46
47  COPY docker/php/entrypoint.sh /usr/local/bin/entrypoint.sh
48  RUN chmod +x /usr/local/bin/entrypoint.sh
49
50  USER symfony
51
52  ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `FROM php:8.2-fpm-alpine` | PHP **8.2**, **FPM** variant (it answers nginx, not browsers), on Alpine. The production image uses 8.3: the two have drifted apart |
| 4–16 | `RUN apk add --no-cache …` | `apk` is Alpine's `apt-get`; `--no-cache` keeps no package list, so no cleanup is needed. The `-dev` packages are the libraries the extensions are compiled against |
| 19 | `docker-php-ext-configure gd --with-freetype --with-jpeg` | set the options of one extension before compiling it: `gd` with fonts and JPEG |
| 20–29 | `docker-php-ext-install -j$(nproc) …` | compile nine extensions, on all processors (`$(nproc)`). It took **303 s** here |
| 32–33 | `pecl install apcu redis` · `docker-php-ext-enable` | two extensions that are not part of PHP, from PECL, PHP's extension store |
| 36 | `COPY --from=composer:2 /usr/bin/composer …` | `--from` may name **any image**, not only a stage: here Composer 2, whatever 2.x is newest |
| 39 | `COPY docker/php/php.ini …/conf.d/app.ini` | development settings: errors logged, `opcache.validate_timestamps = 1` (code changes are seen) |
| 44–45 | `addgroup -g 1000 symfony && adduser -u 1000 …` | an ordinary user, uid 1000, usually yours on Linux: files it creates in a mounted folder stay yours |
| 47–48 | `COPY docker/php/entrypoint.sh …` · `chmod +x` | the start script |
| 50 | `USER symfony` | no root |
| 52 | `ENTRYPOINT […/entrypoint.sh]` | each start: `composer install`, JWT keys if missing, cache, wait for MySQL, migrations, then `exec php-fpm` |

The script does at **every start** what the production image does **once at build**: install, warm the cache. And it
runs the migrations itself. For development that is convenient; in production it would be slow and risky, which is
why `back/Dockerfile` does neither.

**Fault 1: it does not build from the back's folder.**

```powershell
cd D:\Sandbox\EUROACADEMY-V4\back
docker build -f docker/php/Dockerfile -t tut/back-dev .
```

```text
ERROR: failed to build: failed to solve: failed to compute cache key: failed to calculate checksum of ref ...: "/docker/php/entrypoint.sh": not found
```

The file is there on disk. But `back/.dockerignore` line 65 leaves out `docker/php` (Step 8): written for the
production image, it hides this image's own files. A `.dockerignore` serves **every** Dockerfile built from that
context. The clean fix is a second ignore file just for this Dockerfile: Docker reads
`docker/php/Dockerfile.dockerignore`, if it exists, instead of `.dockerignore`.

**Fault 2: `pecl` cannot compile.** With the files given (a copy of `docker/php/` in an empty folder), the build goes
further and stops at line 32:

```text
#11 5.713 Cannot find autoconf. Please check your autoconf installation and the
#11 5.721 ERROR: `phpize' failed
ERROR: failed to build: failed to solve: process "/bin/sh -c pecl install apcu redis ..." did not complete successfully: exit code: 1
```

The Alpine PHP images do not ship the compilers PECL needs. They name them in a variable, `$PHPIZE_DEPS`. Installed
for the line and removed after, in the same `RUN`:

```dockerfile
RUN apk add --no-cache --virtual .build-deps $PHPIZE_DEPS \
    && pecl install apcu redis \
    && docker-php-ext-enable apcu redis \
    && apk del .build-deps
```

`--virtual .build-deps` groups the packages under one name, so `apk del .build-deps` removes them all. With that
change the image builds (212 MB), with `apcu`, `redis`, `pdo_mysql`, `intl` and `gd`, and runs as `symfony` (uid
1000) with PHP 8.2.36 and Composer 2.10.3.

**Fault 3, on Windows: line endings.** On this PC `docker/php/entrypoint.sh` is checked out with Windows line
endings (CRLF), because the back repo has no `.gitattributes`. Linux then reads the first line as `#!/bin/sh\r`, a
program that does not exist, and the container cannot start. The lab has the cure in its own `.gitattributes`:
`* text=auto eol=lf`. Its `vm-template/entrypoint.sh` is LF on Windows too.

The front's e2e image has the same third fault (Step 15). None of the three was fixed in the back repo by this tutorial: the image is not used, and fixing it is the back
team's call. They are here because you will meet each of them in your own Dockerfiles.

> **Cheatsheet — step 12**
> - 🗂️ one `.dockerignore` serves every Dockerfile of the context · per-Dockerfile: `<name>.dockerignore`
> - 🧰 `pecl` on Alpine: `apk add --virtual .build-deps $PHPIZE_DEPS` … `apk del .build-deps`
> - ↩️ shell scripts for Linux need **LF**: `* text=auto eol=lf` in `.gitattributes`

---

## Step 13 — `front/Dockerfile`: build, then keep only the result

![One front folder, three Dockerfiles, three images](../diagrams/df-04-front-images.svg)

The real front is a **Nuxt** application: Vue pages, built by Vite into JavaScript, served by a small Node server
(Nitro). Building needs pnpm, every package and gigabytes of memory; running needs only the built folder `.output`.
Two stages, therefore.

```dockerfile
 1  # Stage 1: Build
 2  FROM node:20.20.2-alpine AS builder
 3
 4  # Install pnpm
 5  RUN corepack enable && corepack prepare pnpm@8.14.0 --activate
 6
 7  WORKDIR /app
 8
 9  # Copy workspace config files
10  COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
11  COPY patches/ ./patches/
12
13  # Copy all layer and app sources needed for install
14  COPY layers/ ./layers/
15  COPY .app/ ./.app/
16  COPY .demo/ ./.demo/
17  COPY assets/ ./assets/
18  COPY components/ ./components/
19  COPY types/ ./types/
20
21  # Install dependencies (includes @azure/msal-browser, now declared in .app/package.json
22  # + pnpm-lock.yaml). Previously msal was added here via a build-time `pnpm add`, which
23  # hit the npm registry on every build and caused flaky CI failures — removed.
24  RUN pnpm install --frozen-lockfile
25
26  # Build the app.
27  # NOTE: API_BASE / MEDIA_BASE are intentionally NOT baked here. Both are read from
28  # process.env at *runtime* (API_BASE by the Nitro proxy routes; MEDIA_BASE / NUXT_PUBLIC_MEDIA_BASE
29  # by server/plugins/runtime-env.ts when the Node server boots). Baking them would freeze one
30  # environment's URLs into the image and break "build once, run anywhere". They are supplied at
31  # container start via `environment:` (compose, fed from GitLab CI/CD variables). In production
32  # the server refuses to start without API_BASE, a media base and S3_BUCKET (docs/configuration.md).
33  # Bump Node's heap limit for the build: the Nuxt/Vite build peaks above the
34  # ~2 GB V8 default and OOM-crashes (SIGABRT "heap out of memory"). 4 GB is
35  # comfortable on the CI/build host and only affects this build step, not the
36  # runtime stage.
37  # Preset Nitro choisi AU BUILD : `node-server` (défaut, 1 process) ou `node-cluster`.
38  ARG NITRO_PRESET=node-server
39  ENV NITRO_PRESET=$NITRO_PRESET
40  # Tas du build : 4096 par défaut (deploy:test inchangé) ; le job `image:build` passe 6144 et le borne
41  # ainsi explicitement (le build tourne dans le démon de l'hôte, hors limite mémoire du job CI).
42  ARG BUILD_HEAP_MB=4096
43  RUN NODE_OPTIONS="--max-old-space-size=${BUILD_HEAP_MB}" pnpm build
```

| Line | Code | What it means |
| --- | --- | --- |
| 2 | `FROM node:20.20.2-alpine AS builder` | stage 1, `builder`: Node **pinned** to 20.20.2. Every build, on every machine, gets the same Node |
| 5 | `corepack enable && corepack prepare pnpm@8.14.0 --activate` | Corepack, shipped with Node, installs **pnpm** at an exact version: the one that wrote `pnpm-lock.yaml` |
| 10–11 | `COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./` · `patches/` | the dependency lists, and the patches pnpm applies to some packages |
| 14–19 | `COPY layers/` … `COPY types/` | the sources. The repo is a **workspace** (several packages: `.app`, `layers/*`, `.demo`): pnpm needs each package's `package.json` to install, so the folders come before the install. The cache trick of Step 4 is weaker here: a change of code in `.app/` runs the install again |
| 21–23 | comment | an old `RUN pnpm add` reached the internet at each build and failed at random: removed. A Dockerfile must not add packages that the lock file does not name |
| 24 | `RUN pnpm install --frozen-lockfile` | install exactly what `pnpm-lock.yaml` says; if `package.json` and the lock disagree, fail instead of "fixing" it |
| 26–32 | comment | **build once, run anywhere**: the API and media addresses are **not** put into the build, they are read when the server starts. In production the server refuses to start without them (you will see it) |
| 33–36 | comment | the Vite build needs more than Node's default ~2 GB of memory |
| 37–39 | `ARG NITRO_PRESET=node-server` · `ENV NITRO_PRESET=$NITRO_PRESET` | the server kind, chosen at build: one process (default) or a cluster. An `ARG` copied into an `ENV` so `pnpm build` sees it |
| 40–43 | `ARG BUILD_HEAP_MB=4096` · `RUN NODE_OPTIONS="--max-old-space-size=…" pnpm build` | the memory of the build: 4096 MB by default, 6144 in the pipeline (`--build-arg BUILD_HEAP_MB`). Set on the command line, for that command only (Step 10) |

```dockerfile
45  # Stage 2: Production
46  FROM node:20.20.2-alpine AS runner
47
48  WORKDIR /app
49
50  # Copy built output from builder
51  COPY --from=builder --chown=node:node /app/.app/.output ./
52
53  # Version de l'image (inoffensive : simple variable d'environnement, lisible par `docker inspect`
54  # ou `env`). Valeur injectée par la CI : `--build-arg APP_VERSION=<tag ou sha>`.
55  ARG APP_VERSION=dev
56  ENV APP_VERSION=$APP_VERSION
57  LABEL org.opencontainers.image.version=$APP_VERSION
58
59  ENV HOST=0.0.0.0
60  ENV PORT=3000
61  ENV NODE_ENV=production
62  # Tas V8 par process (RSS observé < 710 Mo avec le défaut ; ne pas descendre sous 512).
63  ENV NODE_OPTIONS=--max-old-space-size=768
64  # Utilisé seulement par un build `--build-arg NITRO_PRESET=node-cluster` (défaut 2 workers).
65  ENV NITRO_CLUSTER_WORKERS=2
66
67  # Non-root : le port 3000 n'est pas privilégié et le serveur n'écrit que dans /tmp.
68  USER node
69
70  EXPOSE 3000
71
72  # Tell Docker/compose when the app is actually serving (not just "process started").
73  # wget ships with node:20.20.2-alpine (busybox). --start-period gives Nitro time to boot.
74  HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
75    CMD wget -q -O- http://127.0.0.1:3000/ >/dev/null 2>&1 || exit 1
76
77  CMD ["node", "server/index.mjs"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 46 | `FROM node:20.20.2-alpine AS runner` | stage 2 starts from a **clean** Node: no pnpm, no `node_modules`, no sources |
| 51 | `COPY --from=builder --chown=node:node /app/.app/.output ./` | the only thing kept: the built server, which carries the few packages it needs inside it |
| 53–57 | `ARG APP_VERSION` · `ENV` · `LABEL org.opencontainers.image.version=…` | the version, as an `ENV` (seen by the program) and as a **label** (seen by `docker inspect`, without starting anything) |
| 59–61 | `HOST=0.0.0.0` · `PORT=3000` · `NODE_ENV=production` | listen on every address of the container (the default, `localhost`, would be unreachable from outside it) |
| 62–63 | `NODE_OPTIONS=--max-old-space-size=768` | memory per Node process at run time: "observed under 710 MB; never below 512" |
| 64–65 | `NITRO_CLUSTER_WORKERS=2` | read only by a cluster build |
| 67–68 | `USER node` | "not root: port 3000 is not privileged and the server writes only to `/tmp`" |
| 74–75 | `HEALTHCHECK … wget … http://127.0.0.1:3000/` | the home page must answer, not just the process exist |
| 77 | `CMD ["node", "server/index.mjs"]` | start the built server |

The pipeline (`front/.gitlab-ci.yml`) builds it twice: `docker build --target builder` stops after the first stage,
and that image, with Node 20 and every package, runs the checks of the `verify` jobs; then a full build makes the
image that is pushed.

**Build it.** From `D:\Sandbox\EUROACADEMY-V4\front`:

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/front:tut-1 .
```

It took 589 s here; the two long steps, from the log:

```text
builder 12/13   141.5 s   RUN pnpm install --frozen-lockfile
builder 13/13   424.4 s   RUN NODE_OPTIONS="--max-old-space-size=4096" pnpm build
runner   3/3      2.3 s   COPY --from=builder --chown=node:node /app/.app/.output ./
```

Steps 2 to 7 said `CACHED`, though this image was never built before: `Dockerfile.dev` (Step 14) had just run the very
same first instructions on the same files, and the cache belongs to Docker, not to one Dockerfile. Step 8,
`COPY .demo/`, is where the two files part, so from there on everything ran.

The result: **260 MB**, against 1.26 GB for the development image of the same code. The builder stage, with its
packages and sources, is not in it:

```powershell
docker run --rm tut/front:tut-1 sh -c "ls /app; du -sh /app"
```

```text
nitro.json
public
server
51.3M   /app
```

**Run it without settings,** as the comment of lines 27–32 promised:

```powershell
docker run --rm tut/front:tut-1
```

```text
[runtime-env] variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET — voir docs/configuration.md
Error: [runtime-env] variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET — voir docs/configuration.md
Node.js v20.20.2
```

"Required variables missing in production." A container that stops at once, with the names of what is missing, is
far better than one that starts and serves pages pointing nowhere. With three fake values:

```powershell
docker run -d --name tut-fp -p 127.0.0.1:13001:3000 -e API_BASE=http://127.0.0.1:9/api/v1/ -e NUXT_PUBLIC_MEDIA_BASE=https://media.example.invalid -e S3_BUCKET=learn tut/front:tut-1
curl.exe -s -i http://127.0.0.1:13001/
docker ps --filter name=tut-fp --format "{{.Status}}"
docker inspect tut/front:tut-1 --format "{{index .Config.Labels \"org.opencontainers.image.version\"}}"
docker rm -f tut-fp
```

```text
HTTP/1.1 302 Found
location: /auth/login?redirect=/

Up 31 seconds (healthy)

tut-1
```

The home page sends a visitor to the login page: the site works, even without a back to talk to. And the version is
read from the label, without starting anything.

> **Cheatsheet — step 13**
> - 🏗️ stage `builder`: pnpm, every package, the build · 🚢 stage `runner`: only `.output`
> - 🔒 pin the tool versions: `node:20.20.2`, `pnpm@8.14.0`, `--frozen-lockfile`
> - 🌍 addresses at start, never at build · `--target builder` = build only the first stage

---

## Step 14 — `front/Dockerfile.dev`: an image for coding

```dockerfile
 1  FROM node:20.20.2-alpine
 2
 3  RUN corepack enable && corepack prepare pnpm@8.14.0 --activate
 4
 5  WORKDIR /app
 6
 7  # Copy workspace manifests first (dependency layer cache)
 8  COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
 9  COPY patches/ ./patches/
10
11  # Copy all workspace sources
12  COPY layers/ ./layers/
13  COPY .app/ ./.app/
14  COPY assets/ ./assets/
15  COPY components/ ./components/
16  COPY types/ ./types/
17
18  # Install all dependencies strictly from the lockfile (msal-browser and
19  # modern-screenshot are declared in .app/package.json + pnpm-lock.yaml)
20  RUN pnpm install --frozen-lockfile
21
22  ENV HOST=0.0.0.0
23  ENV PORT=3000
24  ENV NODE_ENV=development
25  ENV NUXT_TELEMETRY_DISABLED=1
26
27  EXPOSE 3000
28
29  # Run nuxt dev directly to avoid the --open flag from package.json scripts
30  CMD ["pnpm", "--filter=app", "exec", "nuxt", "dev", "--host=0.0.0.0", "--port=3000"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1–20 | the first half of `builder` | the same Node, pnpm and install as Step 13, without `.demo/` |
| 24 | `NODE_ENV=development` | development mode |
| 25 | `NUXT_TELEMETRY_DISABLED=1` | Nuxt sends no usage statistics |
| 30 | `CMD ["pnpm", "--filter=app", "exec", "nuxt", "dev", …]` | no build: run `nuxt dev` in the package `app` (the `.app` folder), which serves the pages and rebuilds them as you save |

No second stage, no `USER`, no `HEALTHCHECK`: this image never leaves your PC. Its real partner is
`front/docker-compose.dev.yml`, which adds what a Dockerfile cannot:

| Compose line | What it adds |
| --- | --- |
| `build: { context: ., dockerfile: Dockerfile.dev }` | which Dockerfile to build |
| `network_mode: host` | the container shares your machine's network: `localhost:3000` on your PC is the dev server |
| `- ./.app:/app/.app` | **your** `.app/` folder is mounted over the copy made at build: a saved file is seen at once (hot reload) |
| `- /app/node_modules` · `- /app/.app/node_modules` | two anonymous volumes keep the `node_modules` installed in the image, instead of hiding them under your folder |
| `NODE_OPTIONS=--max-old-space-size=4096` · `API_BASE=…` | memory, and the address of the back |
| `healthcheck:` | added here, not in the Dockerfile |

So the `COPY .app/` of line 13 is mostly there for the install; once compose starts it, the files you edit are your own.
The build took 211 s here (`pnpm install`: 52 s) and gives a 1.26 GB image: every package, for development.

> **Cheatsheet — step 14**
> - 🧑‍💻 dev image = tools + `nuxt dev`, no build, no stage, stays on your PC
> - 📂 compose mounts your sources over the image (`./.app:/app/.app`) → hot reload
> - 🗃️ anonymous volume `/app/node_modules` = keep the image's packages under a mount

---

## Step 15 — `front/Dockerfile.e2e`: an image of tests

**End-to-end tests** drive a real browser through a real site: log in, click, check. This image holds the Playwright
tests of the front, **not** the front: it is pointed at any deployed site.

```dockerfile
 1  # ─────────────────────────────────────────────────────────────────────────────
 2  # Image front-e2e : la suite Playwright EuroAcademy, prête à être lancée contre
 3  # n'importe quel déploiement (staging, test…). Elle ne contient PAS le build de l'app.
 4  #
 5  #   docker run --rm -e E2E_BASE_URL=https://… -e E2E_USERNAME=… -e E2E_PASSWORD=… \
 6  #     <registry>/euroacademy-v4/front/e2e:<tag> [args playwright, ex. e2e/smoke --grep …]
 7  #
 8  # Sans argument : projet `smoke-chromium` (fumée). Rapports JUnit + HTML écrits dans
 9  # /results SEULEMENT si ce dossier est monté (`-v "$PWD/out:/results"`) ; sinon rien
10  # n'est écrit hors du conteneur (sortie `list` sur stdout).
11  #
12  # ⚠ La version de l'image Playwright DOIT être celle de @playwright/test dans pnpm-lock.yaml
13  #   (build-arg PLAYWRIGHT_VERSION, vérifié par la CI) : navigateurs et bibliothèque vont ensemble.
14  # ─────────────────────────────────────────────────────────────────────────────
15  ARG PLAYWRIGHT_VERSION=1.54.1
16  FROM mcr.microsoft.com/playwright:v${PLAYWRIGHT_VERSION}-noble
17
18  ARG PLAYWRIGHT_VERSION=1.54.1
19  ARG APP_VERSION=dev
20  ENV APP_VERSION=$APP_VERSION \
21      npm_config_update_notifier=false
22
23  WORKDIR /e2e
24
25  # Dépendance unique des specs et des helpers (tout le reste est `node:*` ou relatif).
26  RUN printf '{"name":"front-e2e","private":true,"type":"module","devDependencies":{"@playwright/test":"%s"}}\n' "$PLAYWRIGHT_VERSION" > package.json \
27   && npm install --no-audit --no-fund --no-package-lock --ignore-scripts \
28   && npm cache clean --force
29
30  # Mêmes règles de résolution que dans le dépôt : `.app` est un paquet ESM et les alias `~` / `@` / `@@`
31  # (utils/types importés par les specs via `~/…`) sont déclarés dans un tsconfig que Playwright lit.
32  RUN printf '{"name":"app","private":true,"type":"module"}\n' > .app-package.json \
33   && mkdir -p .app \
34   && mv .app-package.json .app/package.json \
35   && printf '{"compilerOptions":{"baseUrl":".","paths":{"~/*":["./*"],"@/*":["./*"],"@@/*":["../*"]}}}\n' > .app/tsconfig.json
36
37  # Config + tests, et les modules de l'app que certains specs importent en relatif
38  # (types, utils, server/utils, locales, scripts d'icônes). Pas de build Nuxt.
39  COPY playwright.config.ts ./
40  COPY .app/tests/ ./.app/tests/
41  COPY .app/types/ ./.app/types/
42  COPY .app/utils/ ./.app/utils/
43  COPY .app/server/ ./.app/server/
44  COPY .app/i18n/ ./.app/i18n/
45  COPY .app/scripts/ ./.app/scripts/
46  COPY scripts/e2e-entrypoint.sh /usr/local/bin/e2e-entrypoint
47
48  # Le fichier de session de global-setup vit sous .app/tests/.auth : dossier inscriptible, à l'intérieur du conteneur.
49  RUN chmod +x /usr/local/bin/e2e-entrypoint \
50   && mkdir -p .app/tests/.auth /results \
51   && chown -R pwuser:pwuser /e2e /results
52  USER pwuser
53
54  ENTRYPOINT ["/usr/local/bin/e2e-entrypoint"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1–14 | comments | "The Playwright suite, ready to run against any deployment. It does NOT contain the app. Without arguments: the smoke tests. Reports in `/results` only if that folder is mounted. The Playwright image version MUST match `@playwright/test` in `pnpm-lock.yaml`: browsers and library go together." |
| 15–16 | `ARG PLAYWRIGHT_VERSION=1.54.1` · `FROM mcr.microsoft.com/playwright:v${…}-noble` | Microsoft's Playwright image: Node, and Chromium, Firefox and WebKit with every library they need, on Ubuntu 24.04 ("noble") |
| 18 | `ARG PLAYWRIGHT_VERSION=1.54.1` **again** | an `ARG` before `FROM` is forgotten after the `FROM` (Step 9). To use it inside the stage, declare it again. Forget this line and line 26 writes an empty version |
| 19–21 | `ARG APP_VERSION` · `ENV … npm_config_update_notifier=false` | the version; and npm stops offering to update itself |
| 26 | `printf '{…"@playwright/test":"%s"…}' "$PLAYWRIGHT_VERSION" > package.json` | write a `package.json` on the fly, with a single package, at **the same version** as the image |
| 27–28 | `npm install --no-audit --no-fund --no-package-lock --ignore-scripts` · `npm cache clean --force` | install it quietly, run no package script, and drop npm's cache in the same layer |
| 32–35 | `printf … > .app/package.json` · `.app/tsconfig.json` | rebuild the two small files the tests expect from the repo: `.app` is an ES module package, and the import shortcuts `~/`, `@/`, `@@/` |
| 39–45 | `COPY playwright.config.ts` · `COPY .app/tests/` … | the tests and the few app modules they import. No Nuxt build, no `node_modules` of the front |
| 46 | `COPY scripts/e2e-entrypoint.sh /usr/local/bin/e2e-entrypoint` | the start script |
| 49–51 | `chmod +x` · `mkdir -p .app/tests/.auth /results` · `chown -R pwuser:pwuser` | the folders the tests write to, owned by `pwuser`, the ordinary user of the Playwright image |
| 52 | `USER pwuser` | no root |
| 54 | `ENTRYPOINT [".../e2e-entrypoint"]` | every start goes through the script; the words after the image name are passed to it |

The script, `front/scripts/e2e-entrypoint.sh`:

| Line | Code | What it means |
| --- | --- | --- |
| 7–9 | `: "${E2E_BASE_URL:?…}"` · `E2E_USERNAME` · `E2E_PASSWORD` | the site and an account are required, at start; never in the image |
| 13–18 | `if mountpoint -q /results; then reporters="list,junit,html" …` | reports are written only if you mounted a folder on `/results` |
| 20–22 | `if [ "$#" -eq 0 ]; then set -- --project=smoke-chromium; fi` | no arguments: the smoke tests in Chromium |
| 24 | `exec npx playwright test --reporter="$reporters" "$@"` | run Playwright with your arguments, as process 1 |

**Build it.** From `D:\Sandbox\EUROACADEMY-V4\front`, with the version the lock file names (`@playwright/test@1.54.1`
in `pnpm-lock.yaml`):

```powershell
docker build -f Dockerfile.e2e --build-arg PLAYWRIGHT_VERSION=1.54.1 --build-arg APP_VERSION=tut-1 -t tut/front-e2e:tut-1 .
```

146 s, of which 125 s to download the Playwright image: **3.68 GB**, three browsers and their libraries. Big, but
downloaded once per machine.

**Run it.** On this PC it does not start:

```powershell
docker run --rm tut/front-e2e:tut-1
```

```text
exec /usr/local/bin/e2e-entrypoint: no such file or directory
```

The file is there. It is the third fault of Step 12: the front repo has no `.gitattributes` either, so on Windows
`scripts/e2e-entrypoint.sh` was checked out with CRLF, and the image got it as is:

```powershell
docker run --rm --entrypoint sh tut/front-e2e:tut-1 -c "head -1 /usr/local/bin/e2e-entrypoint | od -c | head -1"
```

```text
0000000   #   !   /   b   i   n   /   s   h  \r  \n

```

`\r` is the extra character: the system looks for a program named `/bin/sh\r`. The pipeline builds on Linux, where
the file has LF, so its image works. `--entrypoint` replaces the `ENTRYPOINT` for one run; here it lets you strip the
`\r` and run the script anyway, to see what it does:

```powershell
docker run --rm --entrypoint sh tut/front-e2e:tut-1 -c "tr -d '\r' < /usr/local/bin/e2e-entrypoint > /tmp/e && sh /tmp/e"
```

```text
/tmp/e: 7: E2E_BASE_URL: E2E_BASE_URL est requis (ex. https://staging.exemple)
```

"E2E_BASE_URL is required": line 7 of the script. With the three variables, and `--list` (show the tests, run none):

```powershell
docker run --rm -e E2E_BASE_URL=http://127.0.0.1:9 -e E2E_USERNAME=learn -e E2E_PASSWORD=learn --entrypoint sh tut/front-e2e:tut-1 -c "tr -d '\r' < /usr/local/bin/e2e-entrypoint > /tmp/e && sh /tmp/e --project=smoke-chromium --list"
```

```text
  [smoke-chromium] › smoke/cross-browser-smoke.spec.ts:35:5 › Fumée multi-navigateurs › connecté › la recherche de l’en-tête s’ouvre
Total: 4 tests in 1 file
```

Four smoke tests. With `--list` alone the image lists the whole suite: 2033 tests in 186 files.

> **Cheatsheet — step 15**
> - 🧪 test image = tools + tests, **no app** · target and account at start (`-e E2E_BASE_URL=…`)
> - 🔁 an `ARG` used before **and** after `FROM` is declared twice
> - 📁 reports only if `-v …:/results` · words after the image = arguments of the `ENTRYPOINT`

---

## Step 16 — The eight side by side

| | vm-template | demo back | demo front | back | back dev | front | front dev | front e2e |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Base pinned | major (`24.04`) | minor (`8.3`) | major (`20`) | exact | minor | exact | exact | exact |
| Stages | 1 | 1 | 1 | 4 | 1 | 2 | 1 | 1 |
| Runs as | root (sshd) | **root** | `node` | `app` 10001 | `symfony` 1000 | `node` | root | `pwuser` |
| `HEALTHCHECK` | – | ✓ | ✓ | ✓ | – | ✓ | in compose | – |
| Settings | key at start | env at start | env at start | env + mounted keys | `.env` files | env at start | compose | env at start |
| Version (`APP_VERSION`) | – | ✓ | ✓ | ✓ | – | ✓ + `LABEL` | – | ✓ |
| Download checked | – | – | – | `sha256sum -c` | – | – | – | – |
| Size here | 205 MB | 149 MB | 244 MB | 1.81 GB | 212 MB* | 260 MB | 1.26 GB | 3.68 GB |
| Built | 86 s | seconds | seconds | 567 s | fails as is | 589 s | 211 s | 146 s |
| Starts on this PC | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | CRLF script |

\* after the two fixes of Step 12. The `vm-template` runs `sshd` as root by necessity: like a real server, it starts
as root and gives each login its own user.

What they teach together:

1. **One image, every environment.** No address, password or key inside; they come at `docker run`.
2. **Pin what you build from.** An exact tag (`node:20.20.2-alpine`, `frankenphp:1.13.5`) builds the same image next
   month; a loose one (`node:20-alpine`, `composer:2`) may not.
3. **Order for the cache.** Packages, dependency lists, install, code.
4. **Stages for tools.** What builds does not need to run: the two real production images leave it behind.
5. **Not root.** `USER`, and `setcap` when a low port is needed.
6. **Say when you are healthy.** A `HEALTHCHECK` that asks the program, not just "is the process there".

> **Cheatsheet — step 16**
> - 🌍 no settings inside · 📌 exact tags · 🧱 cache order · 🪜 stages · 👤 not root · ❤️ health check

---

## Step 17 — Mistakes every beginner makes

| Mistake | What happens | Instead |
| --- | --- | --- |
| `RUN apt-get update` and `RUN apt-get install` on two lines | the cached `update` is months old; the install fails or gets old packages | one `RUN`: `update && install && rm -rf /var/lib/apt/lists/*` |
| cleaning up in a later `RUN` | the files still weigh in the earlier layer | clean up in the same `RUN` |
| `chmod`, `chown` or `setcap` of a big file in a later `RUN` | the file is copied whole into the new layer (59.8 MB in Step 11) | `COPY --chown=…` / `COPY --chmod=…`, or change it in the `RUN` that made it |
| `COPY . .` before installing | every code change reinstalls every package | copy the lock files, install, then `COPY . .` |
| no `.dockerignore` | `.env`, keys, `.git`, `node_modules` go into the image | write it first (Step 8) |
| a password in `ENV` or `ARG` | it is in the image for anyone who pulls it (`docker history`, `docker inspect`) | `-e`, `--env-file` or a mounted file at start |
| `FROM node:latest` | another Node next month, without warning | an exact tag |
| no `USER` | the program runs as root | `USER node` / `useradd` + `USER` |
| `CMD node server.js` (shell form) | a shell is process 1; Docker's stop signal may not reach the program | `CMD ["node", "server.js"]` |
| a script that ends without `exec` | the script stays process 1, the program is its child | `exec program` at the end |
| a shell script saved with CRLF | `no such file or directory` at start, though the file is there | `.gitattributes`: `* text=auto eol=lf` |
| an `ARG` before `FROM`, used after it | empty value | declare the `ARG` again after `FROM` |
| `EXPOSE 3000` and nothing else | the port is not reachable from your PC | `docker run -p 127.0.0.1:3000:3000` |
| a downloaded binary not checked | a changed or broken file goes into production | `sha256sum -c` (Step 11) |

**Clean up.** Every image of this page is named `tut/…`:

```powershell
docker image ls "tut/*"
docker image rm tut/vm-template:24.04 tut/lab-back:tut-1 tut/lab-front:tut-1 tut/back:tut-1 tut/back-dev tut/front:tut-1 tut/front-dev tut/front-e2e:tut-1
docker builder prune -f
```

The last line empties the build cache: the next build starts from zero.

---

## Words

| Word | Meaning |
| --- | --- |
| **image** | a read-only box: files, settings and a start command |
| **container** | an image that runs |
| **Dockerfile** | the recipe of an image |
| **build context** | the folder given to `docker build`; `COPY` takes files from it |
| **layer** | the files changed by one `RUN` or `COPY`, stacked on the others |
| **cache** | the steps Docker keeps and reuses when nothing changed (`CACHED`) |
| **stage** | a part of a Dockerfile that starts with `FROM … AS name` |
| **multi-stage build** | several stages; only the last becomes the image |
| **tag** | the part after `:` in `name:tag`, usually a version |
| **registry** | a server that stores images: Docker Hub, GitLab's registry |
| **base image** | the image named by `FROM` |
| **Alpine** | a very small Linux, used to make small images; its package tool is `apk` |
| **exec form** | `CMD ["prog", "arg"]`: the program starts without a shell |
| **entrypoint** | the program that always runs when a container starts |
| **health check** | a command that says whether the container really works |
| **`.dockerignore`** | what the build context leaves out |
| **CRLF / LF** | the line endings of Windows / of Linux |

---

Next: the lab's own images in their repos, [The back repo](BACK.md) and [The front repo](FRONT.md), and how
[the pipelines](GITLAB-CI.md) build them.
