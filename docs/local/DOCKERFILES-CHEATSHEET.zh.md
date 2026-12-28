# Dockerfile 速查表

[English](DOCKERFILES-CHEATSHEET.md) · **中文** · 教程：[Dockerfile 入门](DOCKERFILES.zh.md) · 另见：[实验环境速查表](CHEATSHEET.zh.md) · 下一篇：[back 仓库](BACK.zh.md) · [front 仓库](FRONT.zh.md)

把[教程](DOCKERFILES.zh.md)的全部内容放在一页上，可以打印出来。每一节都指向讲解它的那一步。图是会动的：圆点沿着箭头移动，
一遍遍重演整个过程。2026 年 12 月 4 日用 Docker Desktop 29.10 测试过，针对的是 `D:\Sandbox\EUROACADEMY-V4` 里原样的八个
Dockerfile。

![从一个 Dockerfile 到一个运行中的容器](../diagrams/df-01-build-run.zh.svg)

## 1. 四个词，两条命令（[第 1 步](DOCKERFILES.zh.md#第-1-步--dockerfile-是什么)）

| 词 | 是什么 | 好比 |
| --- | --- | --- |
| **Dockerfile** | 配方：每行一条指令，从上往下读 | 一份菜谱 |
| **构建上下文** | 交给 `docker build` 的文件夹；`COPY` 只能从这里取文件 | 摆在桌上的食材 |
| **镜像** | 构建好的配方：只读的文件、设置、一条启动命令 | 一个虚拟机模板 |
| **容器** | 一个正在运行的镜像 | 从模板启动的一台虚拟机 |

```powershell
docker build -t name:tag .            # . = the build context, with its Dockerfile
docker build -f Dockerfile.e2e -t name:tag .   # another file name
docker run --rm name:tag              # run it; --rm deletes the container when it stops
```

**一个镜像走遍所有环境。** 镜像从不改变；预发布和生产之间的不同，都在 `docker run` 时给进来：`-e`（环境变量）、`-p`
（端口）、`-v`（卷）。镜像通过**镜像仓库**传递（`docker push`、`docker pull`）。

## 2. 八个 Dockerfile（[第 2 步](DOCKERFILES.zh.md#第-2-步--euroacademy-v4-的八个-dockerfile)）

| 文件 | 做出 | 基于 | 阶段 | 这里的大小 |
| --- | --- | --- | --- | --- |
| `devops-lab/images/vm-template/Dockerfile` | 一个假的 VM：Ubuntu、SSH、`deploy` | `ubuntu:24.04` | 1 | 205 MB |
| `devops-lab/repos/back/Dockerfile` | 演示 API | `php:8.3.38-cli-alpine` | 1 | 149 MB |
| `devops-lab/repos/front/Dockerfile` | 演示页面 | `node:24.24.0-alpine` | 1 | 244 MB |
| `back/Dockerfile` | 真实的 API，跑在 FrankenPHP 上的 Symfony | `dunglas/frankenphp:1.13.5` | 4 | 1.81 GB |
| `back/docker/php/Dockerfile` | 旧的开发镜像，已不再使用 | `php:8.2-fpm-alpine` | 1 | 原样无法构建 |
| `front/Dockerfile` | 真实的站点，Nuxt | `node:20.20.2-alpine` | 2 | 260 MB |
| `front/Dockerfile.dev` | 开发模式下的站点，在你的电脑上 | `node:20.20.2-alpine` | 1 | 1.26 GB |
| `front/Dockerfile.e2e` | Playwright 测试，没有站点 | `mcr.microsoft.com/playwright` | 1 | 3.68 GB |

先读实验环境的三个（15 到 26 行），再读真实的那些。

## 3. 十二条指令（[第 3 步](DOCKERFILES.zh.md#第-3-步--十二条指令一次讲完)）

![构建时还是运行时：每条指令在什么时候起作用](../diagrams/df-05-build-or-run.zh.svg)

| 指令 | 何时 | 作用 |
| --- | --- | --- |
| `FROM image AS name` | 构建 | 从一个镜像开始；每个 `FROM` 开始一个**阶段** |
| `ARG NAME=default` | 构建 | 来自 `--build-arg` 的值；容器里没有它 |
| `ENV NAME=value` | 构建**和**运行 | 保存在镜像里：每个容器都有 |
| `WORKDIR /app` | 构建和运行 | 当前文件夹，不存在就创建 |
| `COPY src dest` | 构建 | 来自上下文的文件，或 `--from=阶段` / `--from=镜像` |
| `RUN command` | 构建 | 在构建时运行**一次**；结果成为一层 |
| `USER name` | 构建和运行 | 后面的指令和容器由谁来运行 |
| `EXPOSE 3000` | – | 只是说明：什么也不打开 |
| `HEALTHCHECK … CMD …` | 运行 | Docker 定时询问：`healthy` / `unhealthy` |
| `LABEL key=value` | – | 贴在镜像上的一张便条，`docker inspect` 读取它 |
| `CMD ["prog", "arg"]` | 运行 | 默认命令，**每次启动**都运行；`docker run image` 后面的词会替换它 |
| `ENTRYPOINT ["prog"]` | 运行 | 总是运行；`CMD` 或镜像名后面的词成为它的参数 |

| 写法 | 写成 | 启动的是 | 用于 |
| --- | --- | --- | --- |
| **exec 形式** | `CMD ["node", "server.js"]` | 程序本身，作为 1 号进程：它能收到 Docker 的停止信号 | `CMD`、`ENTRYPOINT` |
| **shell 形式** | `RUN apt-get update && …` | `/bin/sh -c "…"` | `RUN`，那里 `&&` `\|` `>` 都有用 |

以 `\` 结尾的行在下一行继续；`#` 开始一条注释；第 1 行的 `# syntax=docker/dockerfile:1` 是解析器指令，不是注释。

## 4. 层和缓存（[第 4 步](DOCKERFILES.zh.md#第-4-步--层和缓存)）

![每一步都存在缓存里；一处改动会重建这一步和它之后的每一步](../diagrams/df-02-layers.zh.svg)

- 每个 `RUN`、`COPY`、`ADD` = 一**层**。没有变化的步骤显示 `CACHED`。
- 一处改动会重建**这一步和它之后的每一步** → 最少变化的放前面，你的代码放最后。
- 在后面一层删掉的文件，仍然占着前面那一层的空间 → 下载和清理放在**同一个 `RUN`** 里。
- 在后面的 `RUN` 里对一个大文件做 `chmod`、`chown`、`setcap`，会把整个文件再复制一遍（`back/Dockerfile` 里是 59.8 MB）。

这里每个真实的 Dockerfile 都遵循的顺序：

```dockerfile
FROM node:20.20.2-alpine                       # 1. an exact base
RUN corepack enable && corepack prepare pnpm@8.14.0 --activate   # 2. tools
WORKDIR /app
COPY package.json pnpm-lock.yaml ./            # 3. the dependency lists alone
RUN pnpm install --frozen-lockfile             # 4. the install: skipped while the lock file is unchanged
COPY . .                                       # 5. the code, last
```

## 5. 实验环境的三个镜像（[第 5 步](DOCKERFILES.zh.md#第-5-步--devops-labimagesvm-templatedockerfile一个假的-vm)、[第 6 步](DOCKERFILES.zh.md#第-6-步--devops-labreposbackdockerfile演示-api)和[第 7 步](DOCKERFILES.zh.md#第-7-步--devops-labreposfrontdockerfile演示页面)）

![docker run：启动脚本先检查，再把位置交给程序](../diagrams/df-06-entrypoint.zh.svg)

| 模式 | 出自 | 写法 |
| --- | --- | --- |
| 系统软件包，一层 | vm-template | `RUN apt-get update && apt-get install -y --no-install-recommends … && rm -rf /var/lib/apt/lists/*` |
| 一个启动脚本，然后程序作为 1 号进程 | vm-template | `ENTRYPOINT ["/entrypoint.sh"]`，脚本以 `exec /usr/sbin/sshd -D -e` 结尾 |
| 必需的设置，在启动时给 | vm-template | 脚本里的 `: "${AUTHORIZED_KEY:?AUTHORIZED_KEY missing…}"` |
| 版本号进入容器 | 演示 back、front | `ARG APP_VERSION=dev`，然后 `ENV APP_VERSION=${APP_VERSION}` |
| 只复制要运行的东西 | 演示 back | `COPY public public` · `COPY src src` · `COPY bin bin` |
| 真正的健康检查 | 演示 back、front | `HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health \|\| exit 1` |
| 不用 root | 演示 front | `USER node`（3000 端口不需要特权） |

演示 back 没有 `USER`：它以 root 运行。`node:24-alpine` 会随着每个 Node 24 版本变化；`node:24.24.0-alpine` 不会。

## 6. `.dockerignore`（[第 8 步](DOCKERFILES.zh.md#第-8-步--dockerignoredocker-能看到什么)）

![构建能看到什么：你的文件夹减去 .dockerignore](../diagrams/df-07-dockerignore.zh.svg)

在读第 1 行之前，整个上下文就先发给了 Docker；放在上下文根目录的 `.dockerignore` 把一些东西排除在外。写法和
`.gitignore` 相同；`!pattern` 把某样东西加回来。

| 一律排除 | 原因 |
| --- | --- |
| `.env`、`.env.*`、`*.pem`、`*.key`、`config/jwt`、`*.sql`、`*.dump` | 密钥和数据：`COPY . .` 会把它们放进镜像 |
| `.git`、`.vscode`、`.claude` | 历史和工具 |
| `vendor`、`node_modules`、`.nuxt`、`.output` | 在镜像里为 Linux 重新生成；你的可能是给 Windows 的 |
| `tests`、`docs`、日志 | 运行时不需要；一个不断变化的文件会让缓存失效 |

用了 `COPY . .`，就**必须**有 `.dockerignore`。它对从这个上下文构建的**每一个** Dockerfile 都生效；一个 Dockerfile
可以有自己的：`<路径/名字>.dockerignore`（`docker/php/Dockerfile.dockerignore`）。

## 7. 阶段（[第 9 步](DOCKERFILES.zh.md#第-9-步--backdockerfile1参数和阶段)、[第 11 步](DOCKERFILES.zh.md#第-11-步--backdockerfile3runtime-阶段)和[第 13 步](DOCKERFILES.zh.md#第-13-步--frontdockerfile先构建再只保留结果)）

![真实的后端：四个阶段，只有最后一个是镜像](../diagrams/df-03-back-stages.zh.svg)

```dockerfile
ARG FRANKENPHP_VERSION=1.13.5                 # before FROM: usable in FROM lines only
FROM composer:2.11.1 AS composer-bin          # lends one program
FROM dunglas/frankenphp:${FRANKENPHP_VERSION}-php8.3-bookworm AS base   # what both later stages need
FROM base AS build                            # tools + install + build
COPY --from=composer-bin /usr/bin/composer /usr/local/bin/composer
FROM base AS runtime                          # the image: from base, NOT from build
COPY --from=build --chown=app:app /app /app   # only the result
```

| 规则 | |
| --- | --- |
| 一个阶段 | 从每个 `FROM … AS name` 开始 |
| 镜像 | 是**最后**一个阶段；其他阶段连同它们装的东西一起丢掉 |
| `COPY --from=name` | 从一个阶段取文件，也可以从任何镜像取（`--from=composer:2`） |
| `--target builder` | 只构建到这个阶段为止（前端的流水线用它来运行检查） |
| 互不依赖的阶段 | 并行构建 |
| `FROM` 之前的 `ARG` | 在 `FROM` 之后是空的：在阶段里再声明一次（`front/Dockerfile.e2e` 第 15 行和第 18 行） |

| 真实镜像 | 构建阶段留下的 | 镜像里保留的 | 结果 |
| --- | --- | --- | --- |
| `back/Dockerfile` | Composer、假设置、构建缓存 | 带 `vendor/` 的 `/app`、supercronic | 1.81 GB，567 秒 |
| `front/Dockerfile` | pnpm、所有软件包、源代码 | 只有 `.output`（51.3 MB） | 260 MB，589 秒 |

## 8. 设置和密钥（[第 10 步](DOCKERFILES.zh.md#第-10-步--backdockerfile2build-阶段)和[第 11 步](DOCKERFILES.zh.md#第-11-步--backdockerfile3runtime-阶段)）

![一项设置最后在哪里](../diagrams/df-08-settings.zh.svg)

| 方式 | 最后在哪里 | 用于 |
| --- | --- | --- |
| `ARG` / `--build-arg` | 在镜像的 `docker history` 里 | 版本号、构建选项（`APP_VERSION`、`BUILD_HEAP_MB`） |
| `ENV` | 在镜像和每个容器里 | 固定的、无害的设置（`APP_ENV=prod`、`PORT=3000`） |
| `RUN NAME=value command` | 哪里都没有：只对这一条命令 | 某个构建步骤需要的假值（`cache:warmup`） |
| `docker run -e NAME=value` | 只在这个容器里 | 地址，某一个环境的设置 |
| `docker run --env-file file` | 只在这个容器里 | 一次给很多变量 |
| 挂载的文件（`-v`、secrets） | 只在这个容器里 | 密钥和密码（`/run/secrets/jwt/private.pem`） |

密码绝不放进 `ARG` 或 `ENV`。好的镜像在缺少设置时**拒绝启动**，并说出缺的是哪些：前端会停下并显示
`variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET`（“生产环境缺少必需的变量”）。
Dockerfile 里的下载要校验：`echo "<sha256>  <file>" | sha256sum -c -`。

## 9. 不用 root（[第 11 步](DOCKERFILES.zh.md#第-11-步--backdockerfile3runtime-阶段)和[第 16 步](DOCKERFILES.zh.md#第-16-步--八个文件并排对比)）

| 镜像 | 用户 | 怎样做到 |
| --- | --- | --- |
| `front`、演示 front | `node` | Node 镜像自带：`USER node` |
| `back` | `app`，uid 10001 | `useradd --system --uid 10001 … app` + `USER app` |
| 监听 80 端口的 back | `app` | `setcap CAP_NET_BIND_SERVICE=+eip /usr/local/bin/frankenphp`：不用 root 也能用 1024 以下的端口 |
| `front-e2e` | `pwuser` | Playwright 镜像自带 |
| 旧的 back 开发镜像 | `symfony`，uid 1000 | uid 1000 通常就是你：挂载文件夹里的文件仍归你所有 |
| 演示 back、front 开发镜像 | root | 没有 `USER` |

用 `docker exec <container> id` 检查。

## 10. 用来写代码和测试的镜像（[第 14 步](DOCKERFILES.zh.md#第-14-步--frontdockerfiledev用来写代码的镜像)和[第 15 步](DOCKERFILES.zh.md#第-15-步--frontdockerfilee2e装着测试的镜像)）

![一个前端文件夹，三个 Dockerfile，三个镜像](../diagrams/df-04-front-images.zh.svg)

| | `Dockerfile.dev` | `Dockerfile.e2e` |
| --- | --- | --- |
| 装着 | Node、pnpm、所有软件包；运行 `nuxt dev` | Playwright、三个浏览器、测试；**没有应用** |
| 谁启动它 | `docker-compose.dev.yml` | `docker run`，由流水线执行 |
| 你的代码 | 挂载在镜像之上：`./.app:/app/.app` → 热重载 | 构建时复制进去 |
| 保留镜像里的软件包 | 匿名卷 `/app/node_modules`、`/app/.app/node_modules` | – |
| 设置 | compose 的 `environment:` | `-e E2E_BASE_URL=… -e E2E_USERNAME=… -e E2E_PASSWORD=…` |
| 输出 | `localhost:3000`（`network_mode: host`） | 只有在 `-v "$PWD/out:/results"` 时才有报告 |

```powershell
docker run --rm -e E2E_BASE_URL=https://… -e E2E_USERNAME=… -e E2E_PASSWORD=… image e2e/smoke --grep …
#                                                                              └─ arguments of the ENTRYPOINT
docker run --rm --entrypoint sh image -c "…"   # replace the ENTRYPOINT for one run
```

## 11. 命令

| 命令 | 作用 |
| --- | --- |
| `docker build -t name:tag .` | 用 `.` 里的 Dockerfile 构建 |
| `docker build -f other.Dockerfile .` | 换一个文件；上下文仍是 `.` |
| `docker build --build-arg APP_VERSION=tut-1 …` | 给一个 `ARG` |
| `docker build --target builder …` | 在某个阶段之后停下 |
| `docker build --no-cache …` | 不用缓存 |
| `docker run --rm name:tag` | 运行，结束后删除 |
| `docker run -d --name x -p 127.0.0.1:18080:80 name:tag` | 在后台运行；容器的 80 端口映射到**只有你的电脑**能访问的 18080 |
| `docker run … -e A=1 --env-file learn.env …` | 启动时给设置 |
| `docker run … image other command` | 替换 `CMD`（back 的 cron：`env TZ=Europe/Paris supercronic /etc/supercronic/crontab`） |
| `docker run --no-healthcheck …` | 这个容器不做健康检查 |
| `docker ps --format "{{.Names}}  {{.Status}}"` | 正在运行的容器，带 `(healthy)` |
| `docker logs x` | 1 号进程打印的内容 |
| `docker exec x id` · `docker exec x ls -la /app` | 查看运行中的容器内部 |
| ``docker history name:tag --format "{{.Size}}`t{{.CreatedBy}}"`` | 各层和它们的大小 |
| `docker inspect name:tag --format "{{index .Config.Labels \"org.opencontainers.image.version\"}}"` | 读取一个标签，什么也不启动 |
| `docker image ls "tut/*"` | 按名字列出镜像 |
| `docker rm -f x` · `docker image rm name:tag` · `docker builder prune -f` | 删除一个容器、一个镜像、构建缓存 |

在 PowerShell 里：用 `curl.exe`，不用 `curl`；`` `t `` 和 `` `n `` 是制表符和换行。

## 12. 出问题时（[第 11 步](DOCKERFILES.zh.md#第-11-步--backdockerfile3runtime-阶段)、[第 12 步](DOCKERFILES.zh.md#第-12-步--backdockerphpdockerfile旧的开发镜像)、[第 13 步](DOCKERFILES.zh.md#第-13-步--frontdockerfile先构建再只保留结果)和[第 15 步](DOCKERFILES.zh.md#第-15-步--frontdockerfilee2e装着测试的镜像)）

| 你看到 | 原因 | 怎么办 |
| --- | --- | --- |
| `failed to compute cache key: "/docker/php/entrypoint.sh": not found`，而文件就在磁盘上 | `.dockerignore` 把它藏起来了 | 给那个 Dockerfile 写一个 `<Dockerfile>.dockerignore` |
| `Cannot find autoconf` · `` `phpize' failed `` | Alpine 的 PHP 镜像没有 `pecl` 需要的编译器 | `apk add --no-cache --virtual .build-deps $PHPIZE_DEPS && pecl install … && apk del .build-deps` |
| `exec /usr/local/bin/e2e-entrypoint: no such file or directory`，而文件就在那里 | 脚本是 CRLF：Linux 去找 `/bin/sh\r` | `.gitattributes`：`* text=auto eol=lf`；用 `head -1 file \| od -c` 查看 |
| 健康检查返回 `500` | 没给设置 | `--env-file` / `-e` |
| 容器立刻停下，并列出变量名 | 缺少必需的设置，这是有意的 | 在 `docker run` 时给出 |
| `E2E_BASE_URL est requis` | 缺少测试目标（“E2E_BASE_URL 是必需的”） | `-e E2E_BASE_URL=…` |
| 一个 `ARG` 是空的 | 只在 `FROM` 之前声明过 | 在 `FROM` 之后再声明一次 |
| `localhost:3000` 没有响应 | `EXPOSE` 什么也不打开 | `-p 127.0.0.1:3000:3000`，并在容器里设 `HOST=0.0.0.0` |
| 构建 Nuxt 时 `heap out of memory` | Node 默认约 2 GB | 在那个 `RUN` 上加 `NODE_OPTIONS="--max-old-space-size=4096"` |
| 每次改代码都重装所有东西 | `COPY . .` 放在安装之前 | 锁文件、安装，然后 `COPY . .` |
| 镜像比预想的大得多 | 在后面的 `RUN` 里清理，或对大文件做 `chmod`/`setcap` | `docker history`；在同一个 `RUN` 里清理 |

## 13. 六条规则（[第 16 步](DOCKERFILES.zh.md#第-16-步--八个文件并排对比)和[第 17 步](DOCKERFILES.zh.md#第-17-步--每个初学者都会犯的错误)）

1. 🌍 **镜像里没有设置。** 地址、密码和密钥都在 `docker run` 时给出。
2. 📌 **精确的标签。** `node:20.20.2-alpine`、`frankenphp:1.13.5`、`pnpm@8.14.0`、`--frozen-lockfile`；绝不用 `latest`。
3. 🧱 **为缓存排好顺序。** 软件包、依赖清单、安装、代码。
4. 🪜 **工具放在阶段里。** 构建用的东西不随镜像发布。
5. 👤 **不用 root。** `USER`，低端口用 `setcap`。
6. ❤️ **真正的健康检查。** 去问程序本身，而不只是看“进程还在不在”。

**清理**教程留下的镜像：

```powershell
docker image ls "tut/*"
docker image rm tut/vm-template:24.04 tut/lab-back:tut-1 tut/lab-front:tut-1 tut/back:tut-1 tut/back-dev tut/front:tut-1 tut/front-dev tut/front-e2e:tut-1
docker builder prune -f
```
