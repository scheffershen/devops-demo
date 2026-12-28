# Dockerfiles cheatsheet

**English** · [中文](DOCKERFILES-CHEATSHEET.zh.md) · The tutorial: [Dockerfiles for beginners](DOCKERFILES.md) · Also: [the lab's cheatsheet](CHEATSHEET.md) · Next: [The back repo](BACK.md) · [The front repo](FRONT.md)

Everything of [the tutorial](DOCKERFILES.md) on one page you can print. Each section points to the step that explains
it. The pictures move: dots travel along the arrows and replay the story. Tested on 4 December 2026 with Docker
Desktop 29.10, on the eight Dockerfiles of `D:\Sandbox\EUROACADEMY-V4` as they are.

![From a Dockerfile to a running container](../diagrams/df-01-build-run.svg)

## 1. Four words, two commands ([Step 1](DOCKERFILES.md#step-1--what-a-dockerfile-is))

| Word | Is | Like |
| --- | --- | --- |
| **Dockerfile** | the recipe: one instruction per line, read from the top | a cooking recipe |
| **build context** | the folder given to `docker build`; `COPY` can take files from it only | the ingredients on the table |
| **image** | the recipe built: read-only files, settings, a start command | a VM template |
| **container** | an image that runs | a VM started from the template |

```powershell
docker build -t name:tag .            # . = the build context, with its Dockerfile
docker build -f Dockerfile.e2e -t name:tag .   # another file name
docker run --rm name:tag              # run it; --rm deletes the container when it stops
```

**One image, every environment.** The image never changes; what differs from staging to production comes at
`docker run`: `-e` (environment variables), `-p` (ports), `-v` (volumes). An image travels through a **registry**
(`docker push`, `docker pull`).

## 2. The eight Dockerfiles ([Step 2](DOCKERFILES.md#step-2--the-eight-dockerfiles-of-euroacademy-v4))

| File | Makes | From | Stages | Size here |
| --- | --- | --- | --- | --- |
| `devops-lab/images/vm-template/Dockerfile` | a fake VM: Ubuntu, SSH, `deploy` | `ubuntu:24.04` | 1 | 205 MB |
| `devops-lab/repos/back/Dockerfile` | the demo API | `php:8.3.38-cli-alpine` | 1 | 149 MB |
| `devops-lab/repos/front/Dockerfile` | the demo pages | `node:24.24.0-alpine` | 1 | 244 MB |
| `back/Dockerfile` | the real API, Symfony on FrankenPHP | `dunglas/frankenphp:1.13.5` | 4 | 1.81 GB |
| `back/docker/php/Dockerfile` | an old dev image, no longer used | `php:8.2-fpm-alpine` | 1 | does not build as is |
| `front/Dockerfile` | the real site, Nuxt | `node:20.20.2-alpine` | 2 | 260 MB |
| `front/Dockerfile.dev` | the site in dev mode, on your PC | `node:20.20.2-alpine` | 1 | 1.26 GB |
| `front/Dockerfile.e2e` | the Playwright tests, no site | `mcr.microsoft.com/playwright` | 1 | 3.68 GB |

Read the lab's three first (15 to 26 lines), then the real ones.

## 3. The twelve instructions ([Step 3](DOCKERFILES.md#step-3--the-twelve-instructions-once))

![Build time or run time: when each instruction acts](../diagrams/df-05-build-or-run.svg)

| Instruction | When | Does |
| --- | --- | --- |
| `FROM image AS name` | build | start from an image; each `FROM` starts a **stage** |
| `ARG NAME=default` | build | a value from `--build-arg`; gone in the container |
| `ENV NAME=value` | build **and** run | kept in the image: every container has it |
| `WORKDIR /app` | build and run | the current folder, created if missing |
| `COPY src dest` | build | files from the context, or `--from=stage` / `--from=image` |
| `RUN command` | build | runs **once**, at build; its result becomes a layer |
| `USER name` | build and run | who runs what follows, and the container |
| `EXPOSE 3000` | – | documentation only: opens nothing |
| `HEALTHCHECK … CMD …` | run | Docker asks every so often: `healthy` / `unhealthy` |
| `LABEL key=value` | – | a note on the image, read by `docker inspect` |
| `CMD ["prog", "arg"]` | run | the default command, **each start**; words after `docker run image` replace it |
| `ENTRYPOINT ["prog"]` | run | always runs; `CMD` or the words after the image become its arguments |

| Form | Written | Starts | Use it for |
| --- | --- | --- | --- |
| **exec** | `CMD ["node", "server.js"]` | the program itself, as process 1: it gets Docker's stop signal | `CMD`, `ENTRYPOINT` |
| **shell** | `RUN apt-get update && …` | `/bin/sh -c "…"` | `RUN`, where `&&` `\|` `>` help |

A line ending in `\` goes on on the next line; `#` starts a comment; `# syntax=docker/dockerfile:1` on line 1 is a
parser directive, not a comment.

## 4. Layers and the cache ([Step 4](DOCKERFILES.md#step-4--layers-and-the-cache))

![Each step is kept in the cache; a change rebuilds that step and every step after it](../diagrams/df-02-layers.svg)

- Each `RUN`, `COPY`, `ADD` = one **layer**. An unchanged step says `CACHED`.
- One change rebuilds **that step and every step after it** → what changes rarely first, your code last.
- A file deleted in a later layer still weighs in the earlier one → download and clean up **in the same `RUN`**.
- `chmod`, `chown`, `setcap` of a big file in a later `RUN` copies the whole file again (59.8 MB in `back/Dockerfile`).

The order every real Dockerfile here follows:

```dockerfile
FROM node:20.20.2-alpine                       # 1. an exact base
RUN corepack enable && corepack prepare pnpm@8.14.0 --activate   # 2. tools
WORKDIR /app
COPY package.json pnpm-lock.yaml ./            # 3. the dependency lists alone
RUN pnpm install --frozen-lockfile             # 4. the install: skipped while the lock file is unchanged
COPY . .                                       # 5. the code, last
```

## 5. The lab's three images ([Steps 5](DOCKERFILES.md#step-5--devops-labimagesvm-templatedockerfile-a-fake-vm), [6](DOCKERFILES.md#step-6--devops-labreposbackdockerfile-the-demo-api) and [7](DOCKERFILES.md#step-7--devops-labreposfrontdockerfile-the-demo-pages))

![docker run: the start script checks, then hands over to the program](../diagrams/df-06-entrypoint.svg)

| Pattern | From | Line |
| --- | --- | --- |
| system packages, one layer | vm-template | `RUN apt-get update && apt-get install -y --no-install-recommends … && rm -rf /var/lib/apt/lists/*` |
| a start script, then the program as process 1 | vm-template | `ENTRYPOINT ["/entrypoint.sh"]`, the script ends with `exec /usr/sbin/sshd -D -e` |
| a required setting, at start | vm-template | `: "${AUTHORIZED_KEY:?AUTHORIZED_KEY missing…}"` in the script |
| the version reaches the container | demo back, front | `ARG APP_VERSION=dev` then `ENV APP_VERSION=${APP_VERSION}` |
| copy only what runs | demo back | `COPY public public` · `COPY src src` · `COPY bin bin` |
| a real health check | demo back, front | `HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health \|\| exit 1` |
| not root | demo front | `USER node` (port 3000 needs no privilege) |

The demo back has no `USER`: it runs as root. `node:24-alpine` moves with each Node 24 release;
`node:24.24.0-alpine` does not.

## 6. `.dockerignore` ([Step 8](DOCKERFILES.md#step-8--dockerignore-what-docker-gets-to-see))

![What the build sees: your folder minus .dockerignore](../diagrams/df-07-dockerignore.svg)

The whole context is sent to Docker before line 1 is read; `.dockerignore`, at its root, leaves things out. Same
patterns as `.gitignore`; `!pattern` brings something back.

| Always out | Why |
| --- | --- |
| `.env`, `.env.*`, `*.pem`, `*.key`, `config/jwt`, `*.sql`, `*.dump` | secrets and data: `COPY . .` would put them in the image |
| `.git`, `.vscode`, `.claude` | history and tools |
| `vendor`, `node_modules`, `.nuxt`, `.output` | rebuilt inside, for Linux; yours may be for Windows |
| `tests`, `docs`, logs | not needed to run; a changing file breaks the cache |

With `COPY . .`, a `.dockerignore` is **mandatory**. It serves **every** Dockerfile built from that context; a
Dockerfile can have its own: `<path/name>.dockerignore` (`docker/php/Dockerfile.dockerignore`).

## 7. Stages ([Steps 9](DOCKERFILES.md#step-9--backdockerfile-1-arguments-and-stages), [11](DOCKERFILES.md#step-11--backdockerfile-3-the-runtime-stage) and [13](DOCKERFILES.md#step-13--frontdockerfile-build-then-keep-only-the-result))

![The real back: four stages, only the last one is the image](../diagrams/df-03-back-stages.svg)

```dockerfile
ARG FRANKENPHP_VERSION=1.13.5                 # before FROM: usable in FROM lines only
FROM composer:2.11.1 AS composer-bin          # lends one program
FROM dunglas/frankenphp:${FRANKENPHP_VERSION}-php8.3-bookworm AS base   # what both later stages need
FROM base AS build                            # tools + install + build
COPY --from=composer-bin /usr/bin/composer /usr/local/bin/composer
FROM base AS runtime                          # the image: from base, NOT from build
COPY --from=build --chown=app:app /app /app   # only the result
```

| Rule | |
| --- | --- |
| a stage | starts at each `FROM … AS name` |
| the image | is the **last** stage; the others are thrown away with what they installed |
| `COPY --from=name` | takes files from a stage, or from any image (`--from=composer:2`) |
| `--target builder` | build only up to that stage (the front's pipeline does it to run its checks) |
| independent stages | are built in parallel |
| an `ARG` before `FROM` | is empty after it: declare it again inside the stage (`front/Dockerfile.e2e` lines 15 and 18) |

| Real image | Build stage keeps | Image keeps | Result |
| --- | --- | --- | --- |
| `back/Dockerfile` | Composer, dummy settings, build cache | `/app` with `vendor/`, supercronic | 1.81 GB, 567 s |
| `front/Dockerfile` | pnpm, every package, the sources | `.output` only (51.3 MB) | 260 MB, 589 s |

## 8. Settings and secrets ([Steps 10](DOCKERFILES.md#step-10--backdockerfile-2-the-build-stage) and [11](DOCKERFILES.md#step-11--backdockerfile-3-the-runtime-stage))

![Where a setting ends up](../diagrams/df-08-settings.svg)

| Way | Where it ends up | Use for |
| --- | --- | --- |
| `ARG` / `--build-arg` | in `docker history` of the image | versions, build options (`APP_VERSION`, `BUILD_HEAP_MB`) |
| `ENV` | in the image and every container | fixed, harmless settings (`APP_ENV=prod`, `PORT=3000`) |
| `RUN NAME=value command` | nowhere: that command only | dummy values a build step needs (`cache:warmup`) |
| `docker run -e NAME=value` | that container only | addresses, one environment's settings |
| `docker run --env-file file` | that container only | many variables at once |
| a mounted file (`-v`, secrets) | that container only | keys and passwords (`/run/secrets/jwt/private.pem`) |

Never a password in `ARG` or `ENV`. A good image **refuses to start** without its settings, and says which: the
front stops with `variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET`.
A download in a Dockerfile is checked: `echo "<sha256>  <file>" | sha256sum -c -`.

## 9. Not root ([Steps 11](DOCKERFILES.md#step-11--backdockerfile-3-the-runtime-stage) and [16](DOCKERFILES.md#step-16--the-eight-side-by-side))

| Image | User | How |
| --- | --- | --- |
| `front`, demo front | `node` | the Node image has it: `USER node` |
| `back` | `app`, uid 10001 | `useradd --system --uid 10001 … app` + `USER app` |
| back on port 80 | `app` | `setcap CAP_NET_BIND_SERVICE=+eip /usr/local/bin/frankenphp`: a port below 1024 without root |
| `front-e2e` | `pwuser` | the Playwright image has it |
| old back dev | `symfony`, uid 1000 | uid 1000 = usually yours: files in a mounted folder stay yours |
| demo back, front dev | root | no `USER` |

Check with `docker exec <container> id`.

## 10. Images for coding and for tests ([Steps 14](DOCKERFILES.md#step-14--frontdockerfiledev-an-image-for-coding) and [15](DOCKERFILES.md#step-15--frontdockerfilee2e-an-image-of-tests))

![One front folder, three Dockerfiles, three images](../diagrams/df-04-front-images.svg)

| | `Dockerfile.dev` | `Dockerfile.e2e` |
| --- | --- | --- |
| Holds | Node, pnpm, every package; runs `nuxt dev` | Playwright, three browsers, the tests; **no app** |
| Started by | `docker-compose.dev.yml` | `docker run`, by the pipeline |
| Your code | mounted over the image: `./.app:/app/.app` → hot reload | copied in at build |
| Keep the image's packages | anonymous volumes `/app/node_modules`, `/app/.app/node_modules` | – |
| Settings | compose `environment:` | `-e E2E_BASE_URL=… -e E2E_USERNAME=… -e E2E_PASSWORD=…` |
| Output | `localhost:3000` (`network_mode: host`) | reports only if `-v "$PWD/out:/results"` |

```powershell
docker run --rm -e E2E_BASE_URL=https://… -e E2E_USERNAME=… -e E2E_PASSWORD=… image e2e/smoke --grep …
#                                                                              └─ arguments of the ENTRYPOINT
docker run --rm --entrypoint sh image -c "…"   # replace the ENTRYPOINT for one run
```

## 11. Commands

| Command | Does |
| --- | --- |
| `docker build -t name:tag .` | build from the Dockerfile of `.` |
| `docker build -f other.Dockerfile .` | another file; the context stays `.` |
| `docker build --build-arg APP_VERSION=tut-1 …` | give an `ARG` |
| `docker build --target builder …` | stop after one stage |
| `docker build --no-cache …` | ignore the cache |
| `docker run --rm name:tag` | run, delete when done |
| `docker run -d --name x -p 127.0.0.1:18080:80 name:tag` | in the background; port 80 of the container on 18080 of **your PC only** |
| `docker run … -e A=1 --env-file learn.env …` | settings at start |
| `docker run … image other command` | replace the `CMD` (the back's cron: `env TZ=Europe/Paris supercronic /etc/supercronic/crontab`) |
| `docker run --no-healthcheck …` | no health check for this container |
| `docker ps --format "{{.Names}}  {{.Status}}"` | running containers, with `(healthy)` |
| `docker logs x` | what process 1 printed |
| `docker exec x id` · `docker exec x ls -la /app` | look inside a running container |
| ``docker history name:tag --format "{{.Size}}`t{{.CreatedBy}}"`` | the layers and their size |
| `docker inspect name:tag --format "{{index .Config.Labels \"org.opencontainers.image.version\"}}"` | read a label, start nothing |
| `docker image ls "tut/*"` | images by name |
| `docker rm -f x` · `docker image rm name:tag` · `docker builder prune -f` | remove a container, an image, the build cache |

In PowerShell: `curl.exe`, not `curl`; `` `t `` and `` `n `` are a tab and a new line.

## 12. When it breaks ([Steps 11](DOCKERFILES.md#step-11--backdockerfile-3-the-runtime-stage), [12](DOCKERFILES.md#step-12--backdockerphpdockerfile-the-old-development-image), [13](DOCKERFILES.md#step-13--frontdockerfile-build-then-keep-only-the-result) and [15](DOCKERFILES.md#step-15--frontdockerfilee2e-an-image-of-tests))

| You see | Because | Do |
| --- | --- | --- |
| `failed to compute cache key: "/docker/php/entrypoint.sh": not found`, the file is on disk | `.dockerignore` hides it | a `<Dockerfile>.dockerignore` for that Dockerfile |
| `Cannot find autoconf` · `` `phpize' failed `` | Alpine PHP has no compilers for `pecl` | `apk add --no-cache --virtual .build-deps $PHPIZE_DEPS && pecl install … && apk del .build-deps` |
| `exec /usr/local/bin/e2e-entrypoint: no such file or directory`, the file is there | the script has CRLF: Linux looks for `/bin/sh\r` | `.gitattributes`: `* text=auto eol=lf`; see it with `head -1 file \| od -c` |
| health answers `500` | no settings given | `--env-file` / `-e` |
| the container stops at once and names variables | required settings missing, on purpose | give them at `docker run` |
| `E2E_BASE_URL est requis` | the test target is missing | `-e E2E_BASE_URL=…` |
| an `ARG` is empty | declared before `FROM` only | declare it again after `FROM` |
| `localhost:3000` does not answer | `EXPOSE` opens nothing | `-p 127.0.0.1:3000:3000`, and `HOST=0.0.0.0` inside |
| `heap out of memory` while building Nuxt | Node's ~2 GB default | `NODE_OPTIONS="--max-old-space-size=4096"` on that `RUN` |
| every code change reinstalls everything | `COPY . .` before the install | lock files, install, then `COPY . .` |
| the image is far bigger than expected | a cleanup in a later `RUN`, or `chmod`/`setcap` of a big file | `docker history`; clean up in the same `RUN` |

## 13. Six rules ([Steps 16](DOCKERFILES.md#step-16--the-eight-side-by-side) and [17](DOCKERFILES.md#step-17--mistakes-every-beginner-makes))

1. 🌍 **No settings inside.** Addresses, passwords and keys come at `docker run`.
2. 📌 **Exact tags.** `node:20.20.2-alpine`, `frankenphp:1.13.5`, `pnpm@8.14.0`, `--frozen-lockfile`; never `latest`.
3. 🧱 **Order for the cache.** Packages, dependency lists, install, code.
4. 🪜 **Stages for tools.** What builds does not ship.
5. 👤 **Not root.** `USER`, and `setcap` for a low port.
6. ❤️ **A real health check.** Ask the program, not only "is the process there".

**Clean up** the tutorial's images:

```powershell
docker image ls "tut/*"
docker image rm tut/vm-template:24.04 tut/lab-back:tut-1 tut/lab-front:tut-1 tut/back:tut-1 tut/back-dev tut/front:tut-1 tut/front-dev tut/front-e2e:tut-1
docker builder prune -f
```
