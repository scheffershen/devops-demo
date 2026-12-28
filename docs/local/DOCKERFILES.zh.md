# 写给初学者的 Dockerfile：EUROACADEMY-V4 的八个镜像，逐行讲解

[English](DOCKERFILES.md) · **中文** · 速查表：[DOCKERFILES-CHEATSHEET.zh.md](DOCKERFILES-CHEATSHEET.zh.md) · 实验环境的演示镜像在各自仓库中的位置：[back 仓库](BACK.zh.md#第-8-步--镜像dockerfile) · [front 仓库](FRONT.zh.md) · 返回[教程](TUTORIAL.zh.md)

**Dockerfile** 是一份配方：一个很短的文本文件，说明怎样构建一个**镜像（image）**。镜像是一个冻结的盒子，装着一个
程序和它需要的一切。文件夹 `D:\Sandbox\EUROACADEMY-V4` 里有八个 Dockerfile：真实的后端（`back/`）里有两个，
真实的前端（`front/`）里有三个，实验环境（`devops-lab/`）里有三个。本页把这八个文件从最小到最大逐行读一遍，
写给从没写过 Dockerfile 的人。每个镜像你都在自己的电脑上构建、运行，看每一行做了什么。

你需要 **Docker Desktop**，以及在 `D:\Sandbox\EUROACADEMY-V4` 下并排放着的四个文件夹 `back`、`front`、`platform` 和
`devops-lab`，就像这台电脑上那样。别的都不需要：没有 GitLab，没有虚拟机，没有账号。

| 步骤 | 你学到 | 你做 |
| --- | --- | --- |
| 1 | 镜像、容器、构建上下文、镜像仓库 | 阅读 |
| 2 | 八个 Dockerfile：在哪里，做什么，谁来构建 | 阅读 |
| 3 | 十二条指令，一次讲完 | 阅读 |
| 4 | 层和缓存 | 阅读 |
| 5 | `devops-lab/images/vm-template/Dockerfile`：一个假的 VM | 构建它，分别带和不带密钥运行它 |
| 6 | `devops-lab/repos/back/Dockerfile`：演示 API | 构建它，调用它的健康检查 |
| 7 | `devops-lab/repos/front/Dockerfile`：演示页面 | 构建它，调用它的健康检查 |
| 8 | `.dockerignore`：Docker 能看到什么 | 阅读 back 和 front 的这个文件 |
| 9 | `back/Dockerfile`（1）：参数和阶段 | 阅读 |
| 10 | `back/Dockerfile`（2）：`build` 阶段 | 阅读 |
| 11 | `back/Dockerfile`（3）：`runtime` 阶段 | 构建它，运行它，测试它的 cron |
| 12 | `back/docker/php/Dockerfile`：旧的开发镜像 | 看它失败，以及为什么 |
| 13 | `front/Dockerfile`：先构建，再只保留结果 | 构建它，运行它 |
| 14 | `front/Dockerfile.dev`：用来写代码的镜像 | 和它的 compose 文件一起阅读 |
| 15 | `front/Dockerfile.e2e`：装着测试的镜像 | 构建它，运行它 |
| 16 | 八个文件并排对比 | 阅读 |
| 17 | 每个初学者都会犯的错误 | 留着以后查 |

**怎么读这一页。** 图是会动的：圆点沿着箭头移动，一遍遍重演整个过程。每张图的底部说明它的颜色代表什么。每个
Dockerfile 都完整列出，带行号；名为**行号**的表格指向这些行号。真实的 back 和 front 的注释是法语的：表格会说明它们的意思。
每一步都以一个**速查**框结束；[速查表页面](DOCKERFILES-CHEATSHEET.zh.md)把它们汇总在一起。

**测试了什么。** 2026 年 12 月 4 日，在一台装了 Docker Desktop 29.10 的 Windows 电脑上，每个 Dockerfile 都按文件夹现在的样子
构建过，每个镜像都运行过，本页的每段输出都来自这些运行。镜像命名为 `tut/…`，以免和实验环境自己的镜像混在一起。你的时间、大小和 ID 会不一样。

---

## 第 1 步 — Dockerfile 是什么

![从一个 Dockerfile 到一个运行中的容器](../diagrams/df-01-build-run.zh.svg)

整页只靠四个词：

| 词 | 意思 | 好比 |
| --- | --- | --- |
| **image（镜像）** | 一个只读的盒子：一个小 Linux、一个程序、它的库、它的设置，以及启动它的命令 | 一个虚拟机模板，一块冻结的磁盘 |
| **container（容器）** | 一个正在运行的镜像：你机器上的一个进程，它只看到镜像里的文件，加上你给它的东西 | 从模板启动的一台虚拟机 |
| **Dockerfile** | 镜像的配方：每行一条指令，从上往下读 | 一份菜谱 |
| **build context（构建上下文）** | 你交给 `docker build` 的文件夹；配方只能从这里复制文件 | 摆在桌上的食材 |

用 **`docker build`** 把 Dockerfile 变成镜像，用 **`docker run`** 把镜像变成容器：

```powershell
docker build -t my-image:1.0 .        # . = the build context: this folder, and its Dockerfile
docker run --rm my-image:1.0          # start a container; --rm: delete it when it stops
```

`-t` 给镜像一个**名字**和一个**标签（tag）**（`name:tag`）；标签通常是一个版本，比如 `4.1.0` 或
`sha-1a2b3c4d`。要到达另一台机器，镜像会被**推送（push）**到一个**镜像仓库（registry）**（Docker Hub，实验环境里是
`localhost:5050` 上的 GitLab 镜像仓库），再从那里**拉取（pull）**。镜像本身从不改变：从一个环境到另一个环境，变化的东西
都在 `docker run` 时从外面给进来：**环境变量**（`-e`）、**端口**（`-p`）和**卷**（`-v`）。预发布环境和生产环境就是这样运行
**同一个镜像**的：八个 Dockerfile 里你都会看到这个思路。

> **速查 — 第 1 步**
> - 📦 **镜像** = 构建好的配方 · **容器** = 运行中的镜像 · **上下文** = Docker 可以从中复制的文件夹
> - 🔨 `docker build -t name:tag .` · ▶️ `docker run --rm name:tag`
> - 🌍 一个镜像走遍所有环境；设置在 `docker run` 时给出：`-e` `-p` `-v`

---

## 第 2 步 — EUROACADEMY-V4 的八个 Dockerfile

| # | 文件 | 生成 | 起点 | 阶段 | 由谁构建 | 行数 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `devops-lab/images/vm-template/Dockerfile` | 一台假的“VM”：Ubuntu、SSH、一个用户 `deploy` | `ubuntu:24.04` | 1 | 实验环境里的 Terraform | 19 |
| 2 | `devops-lab/repos/back/Dockerfile` | 实验环境的演示 API（PHP，无框架） | `php:8.3.38-cli-alpine` | 1 | 实验环境的 GitLab 流水线 | 26 |
| 3 | `devops-lab/repos/front/Dockerfile` | 实验环境的演示页面（Node，无软件包） | `node:24.24.0-alpine` | 1 | 实验环境的 GitLab 流水线 | 15 |
| 4 | `back/Dockerfile` | 真实的 API：运行在 FrankenPHP 上的 Symfony | `dunglas/frankenphp` | 4 | back 的流水线（`.gitlab-ci.yml` 里的 `docker build`） | 93 |
| 5 | `back/docker/php/Dockerfile` | 一个旧的开发镜像：PHP-FPM | `php:8.2-fpm-alpine` | 1 | 已经没人用了 | 52 |
| 6 | `front/Dockerfile` | 真实的网站：Nuxt，由 Node 提供服务 | `node:20.20.2-alpine` | 2 | front 的流水线 | 77 |
| 7 | `front/Dockerfile.dev` | 开发模式下的网站，在你的电脑上 | `node:20.20.2-alpine` | 1 | `docker-compose.dev.yml` | 30 |
| 8 | `front/Dockerfile.e2e` | 端到端测试（Playwright），不含网站 | `mcr.microsoft.com/playwright` | 1 | front 的流水线 | 54 |

还有两个文件也很重要：**`back/.dockerignore`** 和 **`front/.dockerignore`**，列出 Docker 不该看到的东西
（第 8 步）。实验环境的 Dockerfile 故意写得很短：先读它们，再读真实的那些，它们用同样的
指令，外加几个技巧。

> **速查 — 第 2 步**
> - 🧪 实验环境：`vm-template` · 演示 `back` · 演示 `front`（15 到 26 行）
> - 🏭 真实的：`back/Dockerfile`（4 个阶段）· `front/Dockerfile`（2 个阶段）· `.dev` · `.e2e` · 旧的 `docker/php`
> - 📄 不叫 `Dockerfile` 的 Dockerfile 用 `-f` 构建：`docker build -f Dockerfile.e2e .`

---

## 第 3 步 — 十二条指令，一次讲完

![构建时还是运行时：每条指令在什么时候起作用](../diagrams/df-05-build-or-run.zh.svg)

Dockerfile 是一串**指令**，每行一条，习惯上用大写。以 `\` 结尾的行接着
下一行。以 `#` 开头的行是注释。这十二条覆盖了全部八个文件：

| 指令 | 做什么 | 本页中的例子 |
| --- | --- | --- |
| `FROM` | 作为起点的镜像；第二个 `FROM` 开始一个新的**阶段（stage）** | `FROM ubuntu:24.04` |
| `ARG` | 在**构建**时用 `--build-arg` 给出的值，带默认值；运行中的容器里没有它 | `ARG APP_VERSION=dev` |
| `ENV` | 一个**保存在镜像里**的环境变量：每个容器都有它 | `ENV NODE_ENV=production` |
| `WORKDIR` | 后面指令的当前文件夹，不存在就创建 | `WORKDIR /app` |
| `COPY` | 把文件从构建上下文（或用 `--from` 从另一个阶段）复制进镜像 | `COPY src src` |
| `RUN` | **在构建期间**运行一条命令；它的结果成为镜像的一部分 | `RUN apt-get install …` |
| `USER` | 后面指令和容器使用的用户 | `USER node` |
| `EXPOSE` | 说明程序监听哪个端口；只是文档，它不打开任何东西 | `EXPOSE 3000` |
| `HEALTHCHECK` | Docker 每隔一段时间运行的命令，用来判定 `healthy` 或 `unhealthy` | `CMD wget … /health` |
| `LABEL` | 贴在镜像上的一张便签（`docker inspect` 能看到） | `LABEL org.opencontainers.image.version=…` |
| `CMD` | 容器**默认**运行的命令；`docker run image other-command` 会替换它 | `CMD ["node", "server.js"]` |
| `ENTRYPOINT` | 总是运行的程序；`CMD` 或 `docker run image` 后面的词成为它的参数 | `ENTRYPOINT ["/entrypoint.sh"]` |

**`RUN` 只在构建时发生一次；`CMD` 在每次容器启动时都发生。** 这是首先要知道的事。

**写命令的两种方式。** `CMD ["node", "server.js"]`（**exec 形式**，一个 JSON 列表）直接启动 `node`：
它是 1 号进程，能收到 Docker 的停止信号。`CMD node server.js`（**shell 形式**）启动的是 `/bin/sh -c
"node server.js"`：中间隔了一个 shell。八个文件的 `CMD` 和 `ENTRYPOINT` 都用 exec 形式，`RUN` 都用 shell
形式，因为那里正需要 shell 的功能（`&&`、`|`、`>`）。

> **速查 — 第 3 步**
> - 🏗️ 构建时：`FROM` `ARG` `COPY` `RUN` · ▶️ 运行时：`ENV` `USER` `CMD` `ENTRYPOINT` `HEALTHCHECK`
> - ⏱️ `RUN` = 一次，在构建时 · `CMD` = 每次启动，可以替换
> - 📝 要运行的东西用 `CMD ["prog", "arg"]`（exec 形式）；`RUN` 用 shell 形式

---

## 第 4 步 — 层和缓存

![每一步都存在缓存里；一处改动会重建这一步和它之后的每一步](../diagrams/df-02-layers.zh.svg)

每个 `RUN`、`COPY` 和 `ADD` 都会加上一个**层（layer）**：它改动过的文件，叠在之前的层上面。Docker **把每一步都保存在
缓存里**。下次构建时，指令和输入文件都没变的步骤不会再运行：日志里写着 `CACHED`。第一个变了的步骤会重新运行，
**它之后的每一步也会重新运行**，因为它们叠在它上面。

由此得出塑造本页每个 Dockerfile 的那条规则：**很少变的放前面，经常变的
放最后。** 先是系统软件包，然后是依赖清单（`composer.json`、`package.json`），然后是安装，最后是
你的代码。你会看到 `back/Dockerfile` 和 `front/Dockerfile` 把依赖清单**单独**先复制进去，再复制其余部分，
就是为了这个。

关于层还有两件事：

- 在后面的层里删除的文件，在前面的层里仍然占空间。所以一个先下载再清理的 `RUN`
  （`apt-get … && rm -rf /var/lib/apt/lists/*`）要把两件事写在**同一行**里。
- `docker history <image>` 列出各个层和它们的大小。第 5 步会用到它。

> **速查 — 第 4 步**
> - 🧱 每个 `RUN` / `COPY` = 一个层 · 没变的步骤 = `CACHED`
> - 🔁 一处改动会重建**这一步和它之后的所有步骤** → 稳定的东西放前面，你的代码放最后
> - 🧹 下载和清理写在**同一个 `RUN`** 里

---

## 第 5 步 — `devops-lab/images/vm-template/Dockerfile`：一个假的 VM

在实验环境里，Terraform 创建的“VM”其实是这个镜像的容器
（`repos/deploy/terraform/instances/labo/main.tf`，`resource "docker_container" "vm"`）。然后 Ansible 以 `deploy` 身份通过 SSH 登录，
像配置真实服务器一样配置它们。所以这个镜像必须看起来像一台全新的服务器：SSH、Python、一个
能用 `sudo` 的用户。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1–3 | 注释 | 这个镜像是什么，以及怎样构建它：一个好习惯，本页的每个文件都照着做 |
| 4 | `FROM ubuntu:24.04` | 从官方的 Ubuntu 24.04 开始：和实验环境在 vSphere 上的真实 VM 是同一个系统 |
| 6 | `apt-get update` | 下载软件包列表：全新的镜像里没有 |
| 7 | `apt-get install -y --no-install-recommends …` | `-y`：回答“是”，因为没人在那里输入；`--no-install-recommends`：只装需要的，镜像更小。`openssh-server` 用于 SSH，`python3` 和 `python3-apt` 是因为 Ansible 在服务器上运行 Python，`sudo`，`ca-certificates` 用于 HTTPS |
| 8 | `rm -rf /var/lib/apt/lists/*` | 在**同一个 `RUN`** 里删除软件包列表：否则这 50 MB 会留在层里（第 4 步） |
| 9 | `mkdir -p /run/sshd` | 没有这个文件夹，SSH 服务器拒绝启动 |
| 10 | `useradd --create-home --shell /bin/bash deploy` | Ansible 用来登录的用户 |
| 11–12 | `echo 'deploy ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/deploy` · `chmod 440` | `deploy` 不用密码就能以 root 身份运行任何命令，就像云 VM 的默认用户；`sudo` 会忽略别人能写的规则文件，所以是 440 |
| 13 | `printf '…' > /etc/ssh/sshd_config.d/lab.conf` | SSH 只能用密钥，而且永远不能以 `root` 登录 |
| 6–13 | 一个 `RUN`，用 `&&` 连接 | 一个层，而且构建在第一条失败的命令处停下 |
| 15–16 | `COPY entrypoint.sh /entrypoint.sh` · `RUN chmod 755` | 启动脚本，来自构建上下文（这个文件夹），并设为可执行 |
| 18 | `EXPOSE 22` | SSH 监听 22 端口；实验环境的网关把一个端口转发到它 |
| 19 | `ENTRYPOINT ["/entrypoint.sh"]` | 这个镜像的每个容器都用这个脚本启动 |

脚本 `devops-lab/images/vm-template/entrypoint.sh`：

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 3 | `set -eu` | 遇到第一个错误（`-e`）或未知变量（`-u`）就停下 |
| 5 | `${AUTHORIZED_KEY:?…}` | 没有变量 `AUTHORIZED_KEY`：打印这条消息并停下。密钥**不**在镜像里：Terraform 在启动时给出它（`env = ["AUTHORIZED_KEY=…"]`） |
| 6–9 | `install -d -m 700 …` · `chmod 600` | 密钥文件，带上 SSH 要求的权限，否则 SSH 会忽略它 |
| 11 | `exec /usr/sbin/sshd -D -e` | `exec`：sshd **替换**掉 shell，成为 1 号进程；`-D` 留在前台（1 号进程结束，容器就停止），`-e` 把日志输出到屏幕，这样 `docker logs` 能看到 |

![docker run：启动脚本先检查，再把位置交给程序](../diagrams/df-06-entrypoint.zh.svg)

**构建它。** 在 `D:\Sandbox\EUROACADEMY-V4\devops-lab` 下，用 PowerShell：

```powershell
docker build --no-cache -t tut/vm-template:24.04 images/vm-template
```

这里用 `--no-cache` 只是为了看到每一步真的运行了。日志的结尾：

```text
#6 [2/4] RUN apt-get update  && apt-get install -y --no-install-recommends openssh-server python3 ...
#6 DONE 86.3s
#7 [3/4] COPY entrypoint.sh /entrypoint.sh
#7 DONE 0.8s
#8 [4/4] RUN chmod 755 /entrypoint.sh
#8 DONE 1.7s
#9 naming to docker.io/tut/vm-template:24.04 0.1s done
```

`[2/4]` 是 4 步中的第 2 步：`FROM` 是第 1 步，注释、`EXPOSE` 和 `ENTRYPOINT` 都不算步骤。不带 `--no-cache` 再运行一次
同样的命令：每一步都显示 `CACHED`，构建只要一秒钟。

**看看这些层。**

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

从下往上读：Ubuntu 自己的 87.6 MB，然后是我们的软件包（59.8 MB），然后是脚本。`EXPOSE` 和
`ENTRYPOINT` 不占空间：它们是设置，不是文件。（这些数字来自第一次、使用了缓存的构建；上面那次
`--no-cache` 构建总共是 205 MB，软件包更新一些。）

**先不带密钥运行它，再带一个密钥运行。**

```powershell
docker run --rm tut/vm-template:24.04
```

```text
/entrypoint.sh: 5: AUTHORIZED_KEY: AUTHORIZED_KEY missing: the public key allowed to log in as deploy
```

脚本的第 5 行尽了它的职责：没有密钥，就不启动。带上一个密钥（这里是假的，足够看到文件出现）：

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

`docker exec` 在一个运行中的容器**里面**运行一条命令：这是检查 Dockerfile 做了什么的办法。

> **速查 — 第 5 步**
> - 🖥️ `vm-template` = Ubuntu + SSH + Python + 能用 `sudo` 的 `deploy` · 密钥在启动时给出，绝不放进镜像
> - 🧹 `apt-get update && install --no-install-recommends … && rm -rf /var/lib/apt/lists/*` 写在**一个** `RUN` 里
> - 🔍 `docker history` = 各个层 · `docker exec` = 看看里面 · 脚本里的 `exec` = 1 号进程

---

## 第 6 步 — `devops-lab/repos/back/Dockerfile`：演示 API

实验环境的 back 是一个没有框架的小 PHP API（[back 仓库](BACK.zh.md)）。它的镜像只有一个阶段，26 行。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1–5 | 注释 | 镜像的承诺：**一个镜像用于所有环境**，设置在启动时给出 |
| 6 | `FROM php:8.3.38-cli-alpine` | 官方的 PHP 8.3 镜像，命令行版本，基于 **Alpine**，一个只有几 MB 的 Linux：整个镜像 149 MB |
| 9 | `RUN docker-php-ext-install pdo_mysql` | 官方 PHP 镜像自带的一个辅助工具：编译并启用一个 PHP 扩展，这里是 MySQL 驱动 |
| 11 | `ARG APP_VERSION=dev` | 一个构建参数：流水线给出 `--build-arg APP_VERSION=sha-…`；不给就是 `dev` |
| 12 | `ENV APP_VERSION=${APP_VERSION}` | 把它复制到一个 `ENV` 里，让**运行中的**容器知道自己的版本（`/api/v1/health` 会显示它）。只有 `ARG` 的话，它就没了 |
| 14 | `WORKDIR /app` | 代码所在的文件夹；下面的 `COPY` 都写进这里 |
| 15–18 | `COPY public public` … | 只有四个文件夹。`tests/`、`scripts/` 和 `docker/` 留在外面：没复制进去的东西不会泄露，也不占空间 |
| 22 | `ENV PHP_CLI_SERVER_WORKERS=4` | PHP 内置服务器同时处理四个请求 |
| 24 | `EXPOSE 80` | API 在容器里监听 80 端口 |
| 25 | `HEALTHCHECK …` | 每 10 秒调用一次 API 自己的健康页面；连续失败 5 次 = `unhealthy`。`wget` 是 Alpine 自带的 |
| 26 | `CMD ["php", "-d", …, "-S", "0.0.0.0:80", "public/index.php"]` | 在所有地址的 80 端口上启动 PHP 内置的 Web 服务器，每个请求都交给 `public/index.php`；`-d` 在命令行上设置一个 PHP 设置 |

第 11 行和第 12 行故意放在第 9 行**之后**：新版本会改变 `ARG`，它之后的一切都会重新运行
（第 4 步）。如果放在第 9 行之前，每个版本都要重新编译一次 MySQL 驱动。

**构建并运行它。** 在 `D:\Sandbox\EUROACADEMY-V4\devops-lab` 下：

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

`-p 127.0.0.1:18080:80` = 你电脑的 18080 端口（只在 `127.0.0.1` 上）通到容器的 80 端口。版本号
`tut-1` 由 `--build-arg` 进来，经过 `ARG`，进入 `ENV`，再从健康页面出去。`(healthy)` 是
`HEALTHCHECK` 在起作用。没有给 `DATABASE_URL`，但普通的健康检查照样回答：它只说明“进程在回应”。

**还缺一样东西。** 问问是谁在运行服务器：

```powershell
docker exec tut-back id
docker rm -f tut-back
```

```text
uid=0(root) gid=0(root) groups=0(root),...
```

这个 Dockerfile 没有 `USER`：API 在容器里以 **root** 身份运行。在演示里这可以接受；真实的
back（第 11 步）和本页的每个 Node 镜像都以普通用户身份运行。

> **速查 — 第 6 步**
> - 🏷️ `ARG APP_VERSION` → `ENV APP_VERSION` = 版本号到达运行中的容器
> - 📂 只 `COPY` 要运行的东西 · `HEALTHCHECK` → `docker ps` 里的 `(healthy)`
> - ⚠️ 没有 `USER` = root · `-p 127.0.0.1:host:container` = 只有你的电脑能访问

---

## 第 7 步 — `devops-lab/repos/front/Dockerfile`：演示页面

实验环境的 front 是一个不用任何软件包的 Node 程序（[front 仓库](FRONT.zh.md)）。15 行：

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 3 | `FROM node:24.24.0-alpine` | Alpine 上的 Node 24，**固定**版本：每次构建都取 24.24.0。像 `24-alpine` 这样的短标签是**会变的**：每次构建都取最新的 Node 24（真实的 front 也固定了版本，`20.20.2`，第 13 步） |
| 5–6 | `ARG` · `ENV APP_VERSION=… NODE_ENV=production` | 版本号，和第 6 步一样；一个 `ENV` 可以设置多个变量。`NODE_ENV=production` 是常见的信号：“不要开发辅助工具” |
| 9 | `COPY package.json server.js ./` | 两个文件复制到 `/app`（`./` = `WORKDIR`）；复制多个文件的 `COPY` 以一个文件夹和一个 `/` 结尾 |
| 10 | `COPY lib lib` | 其余的代码。没有 `npm install`：这个 front 不用任何软件包 |
| 12 | `USER node` | 官方 Node 镜像自带一个用户 `node`（uid 1000）；从这里开始，不再有东西以 root 运行 |
| 13–15 | `EXPOSE` · `HEALTHCHECK` · `CMD` | 3000 端口（高于 1024：普通用户可以监听），健康页面，以及启动命令 |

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

`-e APP_ENV=tutorial` 是启动时给出的设置，预发布环境和生产环境也是这样拿到自己的设置的；`API_BASE` 没有
给出，所以程序用了它自己的默认值。

> **速查 — 第 7 步**
> - 👤 `USER node` = 不用 root；高于 1024 的端口不需要特权
> - 🎯 `24-alpine` 会变 · `24.24.0-alpine` 是固定的
> - ⚙️ `docker run` 时的 `-e NAME=value` = 一个环境的设置

---

## 第 8 步 — `.dockerignore`：Docker 能看到什么

![构建能看到什么：你的文件夹减去 .dockerignore](../diagrams/df-07-dockerignore.zh.svg)

执行 `docker build` 时，整个构建上下文会在读第一行**之前**发送给 Docker。放在上下文根目录的 `.dockerignore`
列出被排除在外的东西，用的模式和 `.gitignore` 一样。三个理由：

1. **密钥。** `COPY . .` 会复制它看到的一切，包括带密码的 `.env` 或一把私钥。
2. **速度。** `node_modules` 或 `vendor` 可能有几百 MB，白白发送过去。
3. **缓存。** 上下文里一个一直在变的文件（日志、缓存文件夹）会让 `COPY . .` 重新运行。

**`back/.dockerignore`**（67 行，主要的几行）：

| 行号 | 模式 | 为什么 |
| --- | --- | --- |
| 2–14 | `.git`、`.claude`、`.vscode`、`.php-cs-fixer*` … | 历史记录和开发者的工具 |
| 17–18 | `.env` · `.env.*` | 镜像里**绝不**放设置文件：一切都来自环境变量 |
| 21–23 | `vendor` · `var` · `node_modules` | 在镜像里由 `composer install` 重新构建；本地的副本可能是给另一个 PHP 版本的 |
| 26–40 | `tests`、`docs`、`tools`、`scripts`、`phpunit.xml*` … | 开发时有用，运行时没用 |
| 42 | `!resources/migration/*.csv` | `!` = 一个**例外**：第 39 行排除了所有 `*.csv`，这些又被放回来 |
| 45–52 | `*.sql`、`*.dump`、`*.pem`、`*.key`、`config/jwt` | 数据库转储、密钥：绝不放进镜像 |
| 55–58 | `public/uploads` … | 用户的文件 |
| 61–67 | `Dockerfile`、`.dockerignore`、`docker/php`、`docker/mysql`、`docker/nginx` … | 旧开发环境的文件（第 12 步） |

第 61 行把 `Dockerfile` 本身排除了：没关系，`docker build` 是在上下文之外单独读取 Dockerfile 的。但第 65 行
`docker/php` 有一个后果，你会在第 12 步遇到。

**`front/.dockerignore`**（12 行）：每一层的 `node_modules`（`.app/node_modules`、`layers/*/node_modules`…），
构建输出 `.nuxt`、`.output`，日志，`.git` 和 `test-results`。没有它，front 的上下文会把你电脑上
为 Windows 装的 `node_modules` 带进一个 Linux 镜像。

实验环境的三个文件夹没有 `.dockerignore`：它们的 Dockerfile 只复制指名的文件夹，从不复制 `.`。

> **速查 — 第 8 步**
> - 🚫 `.dockerignore` = 构建永远看不到的东西 · 模式和 `.gitignore` 一样 · `!` = 例外
> - 🔐 永远排除：`.env*`、密钥、转储、`.git` · 🐘 排除：`vendor`、`node_modules`
> - 📌 用了 `COPY . .`，`.dockerignore` 就是**必需的**

---

## 第 9 步 — `back/Dockerfile`（1）：参数和阶段

![真实的后端：四个阶段，只有最后一个是镜像](../diagrams/df-03-back-stages.zh.svg)

真实的 API 是一个由 **FrankenPHP**（内置 PHP 的 Web 服务器）提供服务的 Symfony 应用。它的 Dockerfile 有
93 行和**四个阶段**。每个 `FROM … AS name` 开始一个**阶段（stage）**；后面的阶段可以用 `COPY --from=name` 从
前面的阶段复制文件。只有**最后一个**阶段成为镜像：其他阶段都是脚手架，连同它们安装的一切
被丢掉。这叫**多阶段构建（multi-stage build）**。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1 | `# syntax=docker/dockerfile:1` | 不是普通注释：这是一条**解析器指令**，放在最第一行。Docker 在读其余部分之前先下载最新的 Dockerfile 1.x 语法（日志里显示 `docker/dockerfile:pull token`） |
| 2–4 | 注释 | “API 的生产镜像。一个镜像，两条命令：web（默认）和 cron。构建：…” |
| 6–7 | `ARG FRANKENPHP_VERSION=1.13.5` · `ARG COMPOSER_VERSION=2.11.1` | 放在**任何 `FROM` 之前**的参数：它们**只能**用在 `FROM` 行里。改版本只需改一个地方 |
| 9 | `FROM composer:${COMPOSER_VERSION} AS composer-bin` | 阶段 1，名为 `composer-bin`：官方的 Composer 镜像。这里什么都不做：它的作用是把自己的 `composer` 程序借给后面的阶段（第 26 行） |
| 12 | `FROM dunglas/frankenphp:…-php8.3-bookworm AS base` | 阶段 2，`base`：FrankenPHP 1.13.5，带 PHP 8.3，基于 Debian 12（“bookworm”）。后面两个阶段都需要的东西都放在这里 |
| 14–15 | 注释 | 每个软件包的用途：`ffmpeg` 让 MP4 视频快速开始播放，`ghostscript` 用于导入 PDF，`tzdata` 用于 cron 的巴黎时间，`curl` 用于 `HEALTHCHECK` |
| 16–18 | `RUN apt-get update && apt-get install … && rm -rf …` | 和第 5 步同样的写法。`ffmpeg` 和 `ghostscript` 会带进很多库：这一层有 481 MB，是镜像 1.81 GB 中最大的一层 |
| 20–21 | 注释 | 每个 PHP 扩展的用途；`mbstring`、`iconv`、`xml`… 已经在基础镜像里了 |
| 22 | `RUN install-php-extensions pdo_mysql intl zip gd bcmath exif opcache` | FrankenPHP 镜像自带的一个辅助工具：安装扩展需要的系统库，编译并启用扩展，再删掉编译器。这是这里最慢的一步：233 秒 |

在这台电脑上，第一次完整构建用了 **567 秒**，将近十分钟；日志里每个阶段的时间：

```text
composer-bin 1/1   20.5 s   FROM composer:2.11.1
base 1/3           50.6 s   FROM dunglas/frankenphp:1.13.5-php8.3-bookworm  (download)
base 2/3          137.7 s   RUN apt-get update && apt-get install ...
base 3/3          233.1 s   RUN install-php-extensions ...
build 4/6          25.1 s   RUN composer install ...
build 6/6          11.3 s   RUN composer dump-autoload ... cache:warmup
runtime 7/7         5.8 s   COPY --from=build /app /app
```

互不依赖的阶段，Docker 会**并行**构建：日志里，`runtime 1/7`（下载
supercronic）是在 `build` 安装 PHP 软件包的同时运行的。第二次构建如果只改了代码，就会从缓存中复用整个
`base`，只要一分钟。

> **速查 — 第 9 步**
> - 🪜 `FROM … AS name` = 一个阶段 · `COPY --from=name` = 从它取文件 · 最后一个阶段 = 镜像
> - 📌 第一个 `FROM` 之前的 `ARG` = 只能用在 `FROM` 行里
> - 🧩 `install-php-extensions`（FrankenPHP 镜像）· `docker-php-ext-install`（官方 PHP 镜像）

---

## 第 10 步 — `back/Dockerfile`（2）：`build` 阶段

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 24–25 | `FROM base AS build` | 阶段 3 从阶段 2 开始：系统和 PHP 已经准备好了 |
| 26 | `COPY --from=composer-bin /usr/bin/composer /usr/local/bin/composer` | 从阶段 1 取一个文件：`composer` 程序。构建需要 Composer，运行不需要：它留在这个阶段 |
| 27 | `ENV COMPOSER_ALLOW_SUPERUSER=1 APP_ENV=prod …` | 只给这个阶段的设置：允许 Composer 以 root 运行（否则它会警告），Symfony 用生产模式，还有 `disable_dotenv`：Symfony 不能去找 `.env` 文件 |
| 30 | `COPY composer.json composer.lock symfony.lock ./` | **只有依赖清单**，在代码之前 |
| 31 | `RUN composer install --no-dev … --no-scripts --prefer-dist` | 把库下载到 `vendor/`：`--no-dev` 不要测试工具，`--no-scripts` 因为脚本需要代码，而代码还没进来。第 30–31 行就是第 4 步的缓存技巧：改代码不会让这个 25 秒的步骤重新运行；只有改 `composer.lock` 才会 |
| 33 | `COPY . .` | 现在才是代码：`.dockerignore` 放行的一切（第 8 步） |
| 36 | `composer dump-autoload --no-dev --optimize --classmap-authoritative` | 一次性生成“类 → 文件”的映射，这样 PHP 永远不用在磁盘上找类 |
| 37–44 | `APP_SECRET=build-only-not-a-secret DATABASE_URL=… … php bin/console …` | 注释说得很清楚：**假值**，只给这条命令用。在同一行写 `NAME=value command`，只为那条命令设置变量：它不是 `ENV`，所以不在任何层里，也不在任何容器里。缺少预期的设置时 Symfony 拒绝预热；它并不需要连接任何东西 |
| 45 | `php bin/console cache:warmup --env=prod --no-debug` | 现在、在构建时就编译好 Symfony 的容器、路由和模板，而不是等第一个请求来时再做 |
| 46–47 | `rm -rf var/log/* && mkdir -p var/log` | 不在镜像里留下构建的日志 |

你可以检查这些假值确实被留在了后面。在完成的镜像里（第 11 步）：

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

没有 `APP_SECRET`，没有 `DATABASE_URL`：显示的这些来自运行时的 `ENV`（第 11 步），只用于构建的值都不见了。

![一项设置最后在哪里](../diagrams/df-08-settings.zh.svg)

> **速查 — 第 10 步**
> - 📋 先单独复制 **lock 文件**，安装，**然后**再 `COPY . .` → 改代码就跳过安装
> - 🧪 `RUN` 里的 `NAME=value command` = 只给那条命令，绝不进镜像 · `ENV` = 在每个容器里
> - 🔥 在构建时预热缓存：第一个请求不会慢

---

## 第 11 步 — `back/Dockerfile`（3）：`runtime` 阶段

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 50 | `FROM base AS runtime` | 阶段 4，也就是镜像，重新从 `base` 开始：**不是**从 `build`。所以 Composer 和第 27 行的 `ENV` 都不在这里 |
| 52 | `ARG APP_VERSION=dev` | 版本号，由流水线给出（`back/.gitlab-ci.yml` 里的 `--build-arg APP_VERSION="$APP_VERSION"`） |
| 53–54 | 注释 | “镜像里没有 `.env` 文件：只有环境变量算数。JWT 密钥的路径是挂载点。” |
| 55–63 | `ENV …` | 一个 `ENV`，九个变量，用 `\` 连接。JWT 密钥是**启动时挂载**到 `/run/secrets/jwt/` 的文件，从不复制进镜像；`XDG_*` 告诉 FrankenPHP 它可以写到哪里；`TZ=UTC` |
| 65–66 | `ARG SUPERCRONIC_VERSION` · `ARG SUPERCRONIC_SHA256` | **supercronic**（为容器设计的 cron）的版本，以及它的文件的指纹 |
| 67–68 | `curl -fsSL -o … https://github.com/…` | 下载它。`-f`：遇到 HTTP 错误就失败，而不是把错误页面存下来 |
| 69 | `echo "<sha256>  <file>" \| sha256sum -c -` | 用预期的指纹检查下载的文件：文件不一样，构建就停下。在 Dockerfile 里从互联网下载的东西**一定要**检查 |
| 73 | `useradd --system --uid 10001 --user-group … --shell /usr/sbin/nologin app` | 一个用户 `app`，uid 固定（挂载的 JWT 密钥必须能被 uid 10001 读取），不能登录 |
| 74 | `setcap CAP_NET_BIND_SERVICE=+eip /usr/local/bin/frankenphp` | 1024 以下的端口属于 root；这只给 FrankenPHP 监听 80 端口的权限，所以它不需要 root |
| 75–76 | `mkdir -p …` · `chown -R app:app /config /data` | 服务器唯一会写的文件夹 |
| 78–80 | `COPY docker/prod/php.ini …` · `Caddyfile` · `crontab` | 仓库里的三个设置文件：PHP 的限制（512 MB，上传最多 512 MB，`opcache.validate_timestamps = 0`：镜像里的代码永远不变），Web 服务器（80 端口，只有 HTTP：TLS 由前面的 Traefik 处理），cron 表 |
| 83 | `COPY --from=build --chown=app:app /app /app` | 从阶段 3 取出完成的应用，所有者是 `app` |
| 85 | `USER app` | 从这里开始，在每个容器里：uid 10001 |
| 88–89 | `HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3` | `--start-period`：前 20 秒的失败不算，留时间启动 |
| 91–92 | 注释 | **cron 容器**用同一个镜像，换一条命令，并且不要健康检查 |
| 93 | `CMD ["frankenphp", "run", "--config", "/etc/caddy/Caddyfile"]` | 默认命令：Web 服务器 |

**一个镜像，两份工作。** `CMD` 只是一个默认值。平台把同一个镜像启动两次：一次原样启动（web），一次
用 `env TZ=Europe/Paris supercronic /etc/supercronic/crontab` 启动（cron）。两个容器，一个镜像，一个版本。

**构建它。** 在 `D:\Sandbox\EUROACADEMY-V4\back` 下：

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/back:tut-1 .
docker image ls tut/back
```

```text
tut/back   tut-1   ...   1.81GB
```

**不带设置运行它。** 镜像里没有任何设置：没有设置的容器无法工作。

```powershell
docker run -d --name tut-bp -p 127.0.0.1:18081:80 tut/back:tut-1
curl.exe -s -o NUL -w "%{http_code}`n" http://127.0.0.1:18081/api/v1/health
docker rm -f tut-bp
```

```text
500
```

**带上仅供学习的设置运行它。** 在任意文件夹里写一个 `learn.env`，填上假值（名字和第
37–44 行相同，没有任何真实的东西）：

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

`--env-file` 从一个文件读取变量：一次给出很多变量的办法。普通的健康检查回答了；带上 `?db=1` 时它
还会尝试连接数据库，并老实地说没有数据库。而且服务器以 `app` 身份运行，不是 root。

**1.81 GB 都去了哪里。** `docker history` 列出镜像的各个层，最新的在前（省略了 0 B 的行）：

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

应用连同它的 `vendor/` 是 187 MB；supercronic 15.5 MB；第 16–18 行的软件包 481 MB。还有一个
意外：第 73–76 行的 `RUN` 有 **59.8 MB**，正好是下面 FrankenPHP 的大小。`setcap` 修改了
文件 `frankenphp`，而一个层不能修改下面那层的文件：它保存的是一份**完整的新副本**。在后面的 `RUN` 里对大文件
做任何 `chmod` 或 `chown`，都会这样。（`RUN |3 …` 是 Docker 对一个能看到三个构建参数的 `RUN` 的写法。）
其余部分是 FrankenPHP 镜像本身。

**测试 cron 命令**，不启动任何 cron：supercronic 的 `-test` 读取 cron 表后就停下。

```powershell
docker run --rm --no-healthcheck tut/back:tut-1 env TZ=Europe/Paris supercronic -test /etc/supercronic/crontab
```

```text
level=info msg="read crontab: /etc/supercronic/crontab"
level=info msg="crontab is valid"
```

镜像名后面的词替换了 `CMD`：这就是镜像的“第二份工作”。

> **速查 — 第 11 步**
> - 🔁 最后一个阶段 `FROM base`，不是 `FROM build` → 构建工具留在后面 · `COPY --from=build --chown=…`
> - 🔐 密钥：启动时用挂载的文件或 `-e` / `--env-file`，**绝不**放进镜像 · 下载 + `sha256sum -c`
> - 👤 `useradd --uid 10001` + `setcap` = 不用 root 也能用 80 端口 · 同一个镜像，换一个 `CMD` = cron

---

## 第 12 步 — `back/docker/php/Dockerfile`：旧的开发镜像

这个文件是 back 以前的一种工作方式留下来的：PHP-FPM 在 nginx 后面，加上 MySQL，全都在容器里。
`back/docs/MAINTENANCE.md` 把 `docker/php/` 称为“一个开发环境”；仓库里已经没有 compose 文件
用它了。它仍然值得一读：它展示了写 PHP 镜像的**经典**方式，以及初学者会遇到的三个问题。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1 | `FROM php:8.2-fpm-alpine` | PHP **8.2**，**FPM** 版本（它回应 nginx，不回应浏览器），基于 Alpine。生产镜像用的是 8.3：两者已经分道扬镳 |
| 4–16 | `RUN apk add --no-cache …` | `apk` 是 Alpine 的 `apt-get`；`--no-cache` 不保留软件包列表，所以不需要清理。`-dev` 软件包是编译扩展时要链接的库 |
| 19 | `docker-php-ext-configure gd --with-freetype --with-jpeg` | 在编译一个扩展之前设置它的选项：`gd` 带字体和 JPEG 支持 |
| 20–29 | `docker-php-ext-install -j$(nproc) …` | 用所有处理器（`$(nproc)`）编译九个扩展。这里用了 **303 秒** |
| 32–33 | `pecl install apcu redis` · `docker-php-ext-enable` | 两个不属于 PHP 本身的扩展，来自 PECL，PHP 的扩展商店 |
| 36 | `COPY --from=composer:2 /usr/bin/composer …` | `--from` 可以指定**任何镜像**，不只是阶段：这里是 Composer 2，取当时最新的 2.x |
| 39 | `COPY docker/php/php.ini …/conf.d/app.ini` | 开发用的设置：错误写进日志，`opcache.validate_timestamps = 1`（代码改动能被看到） |
| 44–45 | `addgroup -g 1000 symfony && adduser -u 1000 …` | 一个普通用户，uid 1000，在 Linux 上通常就是你：它在挂载的文件夹里创建的文件仍然属于你 |
| 47–48 | `COPY docker/php/entrypoint.sh …` · `chmod +x` | 启动脚本 |
| 50 | `USER symfony` | 不用 root |
| 52 | `ENTRYPOINT […/entrypoint.sh]` | 每次启动：`composer install`，缺少 JWT 密钥就生成，缓存，等待 MySQL，迁移，然后 `exec php-fpm` |

这个脚本在**每次启动**时做的，正是生产镜像在**构建时一次性**做的事：安装，预热缓存。而且它
自己运行迁移。对开发来说这很方便；在生产环境里它会又慢又有风险，这就是
`back/Dockerfile` 两样都不做的原因。

**问题 1：它不能在 back 的文件夹里构建。**

```powershell
cd D:\Sandbox\EUROACADEMY-V4\back
docker build -f docker/php/Dockerfile -t tut/back-dev .
```

```text
ERROR: failed to build: failed to solve: failed to compute cache key: failed to calculate checksum of ref ...: "/docker/php/entrypoint.sh": not found
```

文件明明在磁盘上。但 `back/.dockerignore` 第 65 行排除了 `docker/php`（第 8 步）：这是为
生产镜像写的，却把这个镜像自己的文件藏起来了。一个 `.dockerignore` 服务于从那个上下文构建的**每一个**
Dockerfile。干净的修法是专门给这个 Dockerfile 写第二个忽略文件：如果存在
`docker/php/Dockerfile.dockerignore`，Docker 会读它而不是 `.dockerignore`。

**问题 2：`pecl` 无法编译。** 把文件给全了（把 `docker/php/` 复制到一个空文件夹里），构建走得
更远一些，停在第 32 行：

```text
#11 5.713 Cannot find autoconf. Please check your autoconf installation and the
#11 5.721 ERROR: `phpize' failed
ERROR: failed to build: failed to solve: process "/bin/sh -c pecl install apcu redis ..." did not complete successfully: exit code: 1
```

Alpine 的 PHP 镜像不带 PECL 需要的编译器。它们把编译器的名字放在一个变量 `$PHPIZE_DEPS` 里。在
这一行里安装，用完删除，写在同一个 `RUN` 里：

```dockerfile
RUN apk add --no-cache --virtual .build-deps $PHPIZE_DEPS \
    && pecl install apcu redis \
    && docker-php-ext-enable apcu redis \
    && apk del .build-deps
```

`--virtual .build-deps` 把这些软件包归到一个名字下，所以 `apk del .build-deps` 能把它们全部删除。做了这个
改动后镜像能构建了（212 MB），带有 `apcu`、`redis`、`pdo_mysql`、`intl` 和 `gd`，以 `symfony`（uid
1000）身份运行，PHP 8.2.36，Composer 2.10.3。

**问题 3，在 Windows 上：行尾符。** 在这台电脑上，`docker/php/entrypoint.sh` 检出时带的是 Windows 的行尾符
（CRLF），因为 back 仓库没有 `.gitattributes`。于是 Linux 把第一行读成 `#!/bin/sh\r`，一个
不存在的程序，容器就无法启动。实验环境在自己的 `.gitattributes` 里有解药：
`* text=auto eol=lf`。它的 `vm-template/entrypoint.sh` 在 Windows 上也是 LF。

front 的 e2e 镜像也有同样的第三个问题（第 15 步）。本教程没有在 back 仓库里修复这三个问题中的任何一个：这个镜像没人用，修不修由 back
团队决定。它们出现在这里，是因为你在自己的 Dockerfile 里会一个个遇到它们。

> **速查 — 第 12 步**
> - 🗂️ 一个 `.dockerignore` 服务于上下文里的每个 Dockerfile · 每个 Dockerfile 单独一个：`<name>.dockerignore`
> - 🧰 Alpine 上的 `pecl`：`apk add --virtual .build-deps $PHPIZE_DEPS` … `apk del .build-deps`
> - ↩️ 给 Linux 用的 shell 脚本需要 **LF**：`.gitattributes` 里写 `* text=auto eol=lf`

---

## 第 13 步 — `front/Dockerfile`：先构建，再只保留结果

![一个前端文件夹，三个 Dockerfile，三个镜像](../diagrams/df-04-front-images.zh.svg)

真实的 front 是一个 **Nuxt** 应用：Vue 页面，由 Vite 构建成 JavaScript，由一个小小的 Node 服务器
（Nitro）提供服务。构建需要 pnpm、所有软件包和好几 GB 内存；运行只需要构建出来的文件夹 `.output`。
所以是两个阶段。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 2 | `FROM node:20.20.2-alpine AS builder` | 阶段 1，`builder`：Node **固定**在 20.20.2。每次构建、在每台机器上，拿到的都是同一个 Node |
| 5 | `corepack enable && corepack prepare pnpm@8.14.0 --activate` | Node 自带的 Corepack 安装精确版本的 **pnpm**：就是写出 `pnpm-lock.yaml` 的那个版本 |
| 10–11 | `COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./` · `patches/` | 依赖清单，以及 pnpm 给某些软件包打的补丁 |
| 14–19 | `COPY layers/` … `COPY types/` | 源代码。这个仓库是一个**工作区（workspace）**（几个包：`.app`、`layers/*`、`.demo`）：pnpm 安装时需要每个包的 `package.json`，所以这些文件夹要在安装之前复制。第 4 步的缓存技巧在这里效果差一些：改了 `.app/` 里的代码，安装会重新运行 |
| 21–23 | 注释 | 以前有一个 `RUN pnpm add`，每次构建都访问互联网，随机失败：已删除。Dockerfile 不应该添加 lock 文件里没有的软件包 |
| 24 | `RUN pnpm install --frozen-lockfile` | 严格按 `pnpm-lock.yaml` 安装；如果 `package.json` 和 lock 文件不一致，就失败，而不是去“修正”它 |
| 26–32 | 注释 | **构建一次，到处运行**：API 和媒体地址**不**放进构建，而是在服务器启动时读取。在生产环境中，缺了它们服务器拒绝启动（你会看到） |
| 33–36 | 注释 | Vite 构建需要的内存超过 Node 默认的约 2 GB |
| 37–39 | `ARG NITRO_PRESET=node-server` · `ENV NITRO_PRESET=$NITRO_PRESET` | 服务器类型，在构建时选择：一个进程（默认）或一个集群。`ARG` 复制到 `ENV` 里，让 `pnpm build` 能看到它 |
| 40–43 | `ARG BUILD_HEAP_MB=4096` · `RUN NODE_OPTIONS="--max-old-space-size=…" pnpm build` | 构建的内存：默认 4096 MB，在流水线里是 6144（`--build-arg BUILD_HEAP_MB`）。在命令行上设置，只给那条命令用（第 10 步） |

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 46 | `FROM node:20.20.2-alpine AS runner` | 阶段 2 从一个**干净的** Node 开始：没有 pnpm，没有 `node_modules`，没有源代码 |
| 51 | `COPY --from=builder --chown=node:node /app/.app/.output ./` | 唯一保留的东西：构建好的服务器，它自己带着需要的少数几个软件包 |
| 53–57 | `ARG APP_VERSION` · `ENV` · `LABEL org.opencontainers.image.version=…` | 版本号，作为 `ENV`（程序能看到）和作为**标签（label）**（`docker inspect` 能看到，不用启动任何东西） |
| 59–61 | `HOST=0.0.0.0` · `PORT=3000` · `NODE_ENV=production` | 监听容器的所有地址（默认的 `localhost` 从容器外面无法访问） |
| 62–63 | `NODE_OPTIONS=--max-old-space-size=768` | 运行时每个 Node 进程的内存：“观察到低于 710 MB；绝不低于 512” |
| 64–65 | `NITRO_CLUSTER_WORKERS=2` | 只有集群构建才会读取 |
| 67–68 | `USER node` | “不用 root：3000 端口不是特权端口，服务器只写 `/tmp`” |
| 74–75 | `HEALTHCHECK … wget … http://127.0.0.1:3000/` | 首页必须回应，而不只是进程存在 |
| 77 | `CMD ["node", "server/index.mjs"]` | 启动构建好的服务器 |

流水线（`front/.gitlab-ci.yml`）构建它两次：`docker build --target builder` 在第一个阶段后停下，
这个带着 Node 20 和所有软件包的镜像运行 `verify` 作业的检查；然后一次完整构建生成
要推送的镜像。

**构建它。** 在 `D:\Sandbox\EUROACADEMY-V4\front` 下：

```powershell
docker build --build-arg APP_VERSION=tut-1 -t tut/front:tut-1 .
```

这里用了 589 秒；日志里两个很长的步骤：

```text
builder 12/13   141.5 s   RUN pnpm install --frozen-lockfile
builder 13/13   424.4 s   RUN NODE_OPTIONS="--max-old-space-size=4096" pnpm build
runner   3/3      2.3 s   COPY --from=builder --chown=node:node /app/.app/.output ./
```

第 2 到第 7 步显示 `CACHED`，虽然这个镜像从没构建过：`Dockerfile.dev`（第 14 步）刚刚在同样的文件上运行过一模一样的
前几条指令，而缓存属于 Docker，不属于某一个 Dockerfile。第 8 步
`COPY .demo/` 是两个文件分道的地方，所以从那里开始一切都运行了。

结果：**260 MB**，而同一份代码的开发镜像是 1.26 GB。builder 阶段，连同它的
软件包和源代码，都不在里面：

```powershell
docker run --rm tut/front:tut-1 sh -c "ls /app; du -sh /app"
```

```text
nitro.json
public
server
51.3M   /app
```

**不带设置运行它**，就像第 27–32 行的注释承诺的那样：

```powershell
docker run --rm tut/front:tut-1
```

```text
[runtime-env] variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET — voir docs/configuration.md
Error: [runtime-env] variables obligatoires manquantes en production : API_BASE, NUXT_PUBLIC_MEDIA_BASE, S3_BUCKET — voir docs/configuration.md
Node.js v20.20.2
```

“生产环境中缺少必需的变量。”一个立刻停下、并说出缺了什么的容器，
远比一个启动起来却提供指向虚空的页面的容器要好。带上三个假值：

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

首页把访客送到登录页：网站能工作，即使没有 back 可以对话。而版本号是
从标签里读出来的，不用启动任何东西。

> **速查 — 第 13 步**
> - 🏗️ `builder` 阶段：pnpm、所有软件包、构建 · 🚢 `runner` 阶段：只有 `.output`
> - 🔒 固定工具版本：`node:20.20.2`、`pnpm@8.14.0`、`--frozen-lockfile`
> - 🌍 地址在启动时给出，绝不在构建时 · `--target builder` = 只构建第一个阶段

---

## 第 14 步 — `front/Dockerfile.dev`：用来写代码的镜像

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1–20 | `builder` 的前半部分 | 和第 13 步一样的 Node、pnpm 和安装，只是没有 `.demo/` |
| 24 | `NODE_ENV=development` | 开发模式 |
| 25 | `NUXT_TELEMETRY_DISABLED=1` | Nuxt 不发送使用统计 |
| 30 | `CMD ["pnpm", "--filter=app", "exec", "nuxt", "dev", …]` | 不构建：在包 `app`（`.app` 文件夹）里运行 `nuxt dev`，它提供页面，并在你保存时重新构建它们 |

没有第二个阶段，没有 `USER`，没有 `HEALTHCHECK`：这个镜像从不离开你的电脑。它真正的搭档是
`front/docker-compose.dev.yml`，它补上了 Dockerfile 做不到的事：

| Compose 行 | 它补上了什么 |
| --- | --- |
| `build: { context: ., dockerfile: Dockerfile.dev }` | 构建哪个 Dockerfile |
| `network_mode: host` | 容器共享你机器的网络：你电脑上的 `localhost:3000` 就是开发服务器 |
| `- ./.app:/app/.app` | **你的** `.app/` 文件夹挂载在构建时复制的副本上面：保存的文件立刻被看到（热重载） |
| `- /app/node_modules` · `- /app/.app/node_modules` | 两个匿名卷保住镜像里装好的 `node_modules`，而不是让它们被你的文件夹盖住 |
| `NODE_OPTIONS=--max-old-space-size=4096` · `API_BASE=…` | 内存，以及 back 的地址 |
| `healthcheck:` | 加在这里，而不是 Dockerfile 里 |

所以第 13 行的 `COPY .app/` 主要是为了安装；一旦 compose 启动它，你编辑的文件就是你自己的。
这里构建用了 211 秒（`pnpm install`：52 秒），得到一个 1.26 GB 的镜像：所有软件包，用于开发。

> **速查 — 第 14 步**
> - 🧑‍💻 开发镜像 = 工具 + `nuxt dev`，不构建，没有阶段，留在你的电脑上
> - 📂 compose 把你的源代码挂载到镜像上面（`./.app:/app/.app`）→ 热重载
> - 🗃️ 匿名卷 `/app/node_modules` = 在挂载下保住镜像的软件包

---

## 第 15 步 — `front/Dockerfile.e2e`：装着测试的镜像

**端到端测试**通过一个真实的网站驱动一个真实的浏览器：登录，点击，检查。这个镜像装着 front 的 Playwright
测试，**不是** front 本身：它可以指向任何已部署的网站。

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

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 1–14 | 注释 | “Playwright 测试套件，随时可以对任何部署运行。它**不**包含应用。不带参数：冒烟测试。只有挂载了 `/results` 文件夹，报告才会写进去。Playwright 镜像的版本**必须**和 `pnpm-lock.yaml` 里的 `@playwright/test` 一致：浏览器和库是配套的。” |
| 15–16 | `ARG PLAYWRIGHT_VERSION=1.54.1` · `FROM mcr.microsoft.com/playwright:v${…}-noble` | 微软的 Playwright 镜像：Node，以及 Chromium、Firefox 和 WebKit 和它们需要的所有库，基于 Ubuntu 24.04（“noble”） |
| 18 | **再一次** `ARG PLAYWRIGHT_VERSION=1.54.1` | `FROM` 之前的 `ARG` 在 `FROM` 之后就被忘掉了（第 9 步）。要在阶段里用它，就再声明一次。漏了这一行，第 26 行就会写出一个空的版本号 |
| 19–21 | `ARG APP_VERSION` · `ENV … npm_config_update_notifier=false` | 版本号；并且让 npm 不再提示更新自己 |
| 26 | `printf '{…"@playwright/test":"%s"…}' "$PLAYWRIGHT_VERSION" > package.json` | 现场写一个 `package.json`，只有一个软件包，版本和镜像**相同** |
| 27–28 | `npm install --no-audit --no-fund --no-package-lock --ignore-scripts` · `npm cache clean --force` | 安静地安装它，不运行任何软件包脚本，并在同一层里丢掉 npm 的缓存 |
| 32–35 | `printf … > .app/package.json` · `.app/tsconfig.json` | 重建测试期望从仓库里得到的两个小文件：`.app` 是一个 ES 模块包，以及导入快捷方式 `~/`、`@/`、`@@/` |
| 39–45 | `COPY playwright.config.ts` · `COPY .app/tests/` … | 测试，以及它们导入的少数几个应用模块。没有 Nuxt 构建，没有 front 的 `node_modules` |
| 46 | `COPY scripts/e2e-entrypoint.sh /usr/local/bin/e2e-entrypoint` | 启动脚本 |
| 49–51 | `chmod +x` · `mkdir -p .app/tests/.auth /results` · `chown -R pwuser:pwuser` | 测试要写的文件夹，所有者是 `pwuser`，Playwright 镜像里的普通用户 |
| 52 | `USER pwuser` | 不用 root |
| 54 | `ENTRYPOINT [".../e2e-entrypoint"]` | 每次启动都经过这个脚本；镜像名后面的词会传给它 |

脚本 `front/scripts/e2e-entrypoint.sh`：

| 行号 | 代码 | 含义 |
| --- | --- | --- |
| 7–9 | `: "${E2E_BASE_URL:?…}"` · `E2E_USERNAME` · `E2E_PASSWORD` | 网站和一个账号是必需的，在启动时给出；绝不放进镜像 |
| 13–18 | `if mountpoint -q /results; then reporters="list,junit,html" …` | 只有你在 `/results` 上挂载了文件夹，才会写报告 |
| 20–22 | `if [ "$#" -eq 0 ]; then set -- --project=smoke-chromium; fi` | 没有参数：在 Chromium 里跑冒烟测试 |
| 24 | `exec npx playwright test --reporter="$reporters" "$@"` | 用你的参数运行 Playwright，作为 1 号进程 |

**构建它。** 在 `D:\Sandbox\EUROACADEMY-V4\front` 下，用 lock 文件里写的版本（`pnpm-lock.yaml` 里的
`@playwright/test@1.54.1`）：

```powershell
docker build -f Dockerfile.e2e --build-arg PLAYWRIGHT_VERSION=1.54.1 --build-arg APP_VERSION=tut-1 -t tut/front-e2e:tut-1 .
```

146 秒，其中 125 秒用来下载 Playwright 镜像：**3.68 GB**，三个浏览器和它们的库。很大，但
每台机器只下载一次。

**运行它。** 在这台电脑上它启动不了：

```powershell
docker run --rm tut/front-e2e:tut-1
```

```text
exec /usr/local/bin/e2e-entrypoint: no such file or directory
```

文件明明在。这是第 12 步的第三个问题：front 仓库也没有 `.gitattributes`，所以在 Windows 上
`scripts/e2e-entrypoint.sh` 检出时带着 CRLF，镜像原样拿到了它：

```powershell
docker run --rm --entrypoint sh tut/front-e2e:tut-1 -c "head -1 /usr/local/bin/e2e-entrypoint | od -c | head -1"
```

```text
0000000   #   !   /   b   i   n   /   s   h  \r  \n

```

`\r` 就是那个多出来的字符：系统去找一个叫 `/bin/sh\r` 的程序。流水线在 Linux 上构建，那里
文件是 LF，所以它的镜像能工作。`--entrypoint` 在一次运行中替换 `ENTRYPOINT`；这里它让你去掉
`\r`，照样运行脚本，看看它做什么：

```powershell
docker run --rm --entrypoint sh tut/front-e2e:tut-1 -c "tr -d '\r' < /usr/local/bin/e2e-entrypoint > /tmp/e && sh /tmp/e"
```

```text
/tmp/e: 7: E2E_BASE_URL: E2E_BASE_URL est requis (ex. https://staging.exemple)
```

“E2E_BASE_URL 是必需的”：脚本的第 7 行。带上三个变量，再加 `--list`（列出测试，一个也不运行）：

```powershell
docker run --rm -e E2E_BASE_URL=http://127.0.0.1:9 -e E2E_USERNAME=learn -e E2E_PASSWORD=learn --entrypoint sh tut/front-e2e:tut-1 -c "tr -d '\r' < /usr/local/bin/e2e-entrypoint > /tmp/e && sh /tmp/e --project=smoke-chromium --list"
```

```text
  [smoke-chromium] › smoke/cross-browser-smoke.spec.ts:35:5 › Fumée multi-navigateurs › connecté › la recherche de l’en-tête s’ouvre
Total: 4 tests in 1 file
```

四个冒烟测试。只用 `--list` 时，镜像列出整个套件：186 个文件里的 2033 个测试。

> **速查 — 第 15 步**
> - 🧪 测试镜像 = 工具 + 测试，**没有应用** · 目标和账号在启动时给出（`-e E2E_BASE_URL=…`）
> - 🔁 在 `FROM` 之前**和**之后都要用的 `ARG`，要声明两次
> - 📁 只有 `-v …:/results` 才有报告 · 镜像后面的词 = `ENTRYPOINT` 的参数

---

## 第 16 步 — 八个文件并排对比

| | vm-template | 演示 back | 演示 front | back | back dev | front | front dev | front e2e |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 基础镜像固定到 | 主版本（`24.04`） | 次版本（`8.3`） | 主版本（`20`） | 精确版本 | 次版本 | 精确版本 | 精确版本 | 精确版本 |
| 阶段 | 1 | 1 | 1 | 4 | 1 | 2 | 1 | 1 |
| 运行身份 | root（sshd） | **root** | `node` | `app` 10001 | `symfony` 1000 | `node` | root | `pwuser` |
| `HEALTHCHECK` | – | ✓ | ✓ | ✓ | – | ✓ | 在 compose 里 | – |
| 设置 | 启动时给密钥 | 启动时给环境变量 | 启动时给环境变量 | 环境变量 + 挂载的密钥 | `.env` 文件 | 启动时给环境变量 | compose | 启动时给环境变量 |
| 版本（`APP_VERSION`） | – | ✓ | ✓ | ✓ | – | ✓ + `LABEL` | – | ✓ |
| 检查下载 | – | – | – | `sha256sum -c` | – | – | – | – |
| 这里的大小 | 205 MB | 149 MB | 244 MB | 1.81 GB | 212 MB* | 260 MB | 1.26 GB | 3.68 GB |
| 构建 | 86 秒 | 几秒 | 几秒 | 567 秒 | 原样会失败 | 589 秒 | 211 秒 | 146 秒 |
| 在这台电脑上启动 | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | CRLF 脚本 |

\* 做了第 12 步的两处修复之后。`vm-template` 以 root 运行 `sshd` 是不得已的：和真实服务器一样，它以
root 启动，再给每次登录分配各自的用户。

它们合在一起教给你的：

1. **一个镜像，所有环境。** 里面没有地址、密码或密钥；它们在 `docker run` 时进来。
2. **固定你构建的起点。** 一个精确的标签（`node:20.20.2-alpine`、`frankenphp:1.13.5`）下个月构建出的还是同一个镜像；
   一个宽松的标签（`node:20-alpine`、`composer:2`）就不一定了。
3. **为缓存排好顺序。** 软件包，依赖清单，安装，代码。
4. **工具放进阶段。** 构建用的东西运行时不需要：两个真实的生产镜像都把它们留在了后面。
5. **不用 root。** `USER`，需要低端口时加上 `setcap`。
6. **说出你是否健康。** 一个询问程序本身的 `HEALTHCHECK`，而不只是“进程在不在”。

> **速查 — 第 16 步**
> - 🌍 里面不放设置 · 📌 精确标签 · 🧱 缓存顺序 · 🪜 阶段 · 👤 不用 root · ❤️ 健康检查

---

## 第 17 步 — 每个初学者都会犯的错误

| 错误 | 会发生什么 | 应该怎么做 |
| --- | --- | --- |
| `RUN apt-get update` 和 `RUN apt-get install` 分两行写 | 缓存里的 `update` 已经是几个月前的；安装失败，或者装上旧软件包 | 一个 `RUN`：`update && install && rm -rf /var/lib/apt/lists/*` |
| 在后面的 `RUN` 里清理 | 文件仍然占着前面那一层的空间 | 在同一个 `RUN` 里清理 |
| 在后面的 `RUN` 里对大文件做 `chmod`、`chown` 或 `setcap` | 文件被完整复制进新的层（第 11 步里是 59.8 MB） | `COPY --chown=…` / `COPY --chmod=…`，或者在生成它的那个 `RUN` 里改 |
| 在安装之前 `COPY . .` | 每次改代码都重新安装所有软件包 | 先复制 lock 文件，安装，然后 `COPY . .` |
| 没有 `.dockerignore` | `.env`、密钥、`.git`、`node_modules` 进了镜像 | 先写它（第 8 步） |
| 把密码放在 `ENV` 或 `ARG` 里 | 任何拉取镜像的人都能看到（`docker history`、`docker inspect`） | 启动时用 `-e`、`--env-file` 或挂载的文件 |
| `FROM node:latest` | 下个月换成另一个 Node，毫无预警 | 一个精确的标签 |
| 没有 `USER` | 程序以 root 运行 | `USER node` / `useradd` + `USER` |
| `CMD node server.js`（shell 形式） | shell 是 1 号进程；Docker 的停止信号可能到不了程序 | `CMD ["node", "server.js"]` |
| 脚本结尾没有 `exec` | 脚本仍是 1 号进程，程序是它的子进程 | 结尾写 `exec program` |
| 用 CRLF 保存的 shell 脚本 | 启动时报 `no such file or directory`，虽然文件明明在 | `.gitattributes`：`* text=auto eol=lf` |
| 在 `FROM` 之前声明的 `ARG`，在它之后使用 | 值为空 | 在 `FROM` 之后再声明一次 `ARG` |
| 只写 `EXPOSE 3000`，别的什么都没有 | 从你的电脑访问不到这个端口 | `docker run -p 127.0.0.1:3000:3000` |
| 下载的二进制文件没有检查 | 一个被改过或损坏的文件进了生产环境 | `sha256sum -c`（第 11 步） |

**清理。** 本页的每个镜像都叫 `tut/…`：

```powershell
docker image ls "tut/*"
docker image rm tut/vm-template:24.04 tut/lab-back:tut-1 tut/lab-front:tut-1 tut/back:tut-1 tut/back-dev tut/front:tut-1 tut/front-dev tut/front-e2e:tut-1
docker builder prune -f
```

最后一行清空构建缓存：下一次构建从零开始。

---

## 术语

| 术语 | 意思 |
| --- | --- |
| **image（镜像）** | 一个只读的盒子：文件、设置和一条启动命令 |
| **container（容器）** | 一个正在运行的镜像 |
| **Dockerfile** | 镜像的配方 |
| **build context（构建上下文）** | 交给 `docker build` 的文件夹；`COPY` 从这里取文件 |
| **layer（层）** | 一个 `RUN` 或 `COPY` 改动的文件，叠在其他层上面 |
| **cache（缓存）** | Docker 保存起来、在没有变化时复用的步骤（`CACHED`） |
| **stage（阶段）** | Dockerfile 中以 `FROM … AS name` 开始的一部分 |
| **multi-stage build（多阶段构建）** | 多个阶段；只有最后一个成为镜像 |
| **tag（标签）** | `name:tag` 中 `:` 后面的部分，通常是一个版本 |
| **registry（镜像仓库）** | 存放镜像的服务器：Docker Hub，GitLab 的镜像仓库 |
| **base image（基础镜像）** | `FROM` 指定的镜像 |
| **Alpine** | 一个非常小的 Linux，用来做小镜像；它的软件包工具是 `apk` |
| **exec form（exec 形式）** | `CMD ["prog", "arg"]`：程序不经过 shell 直接启动 |
| **entrypoint（入口点）** | 容器启动时总是运行的程序 |
| **health check（健康检查）** | 一条说明容器是否真的在工作的命令 |
| **`.dockerignore`** | 构建上下文排除在外的东西 |
| **CRLF / LF** | Windows 的行尾符 / Linux 的行尾符 |

---

下一步：实验环境自己的镜像在它们的仓库里，[back 仓库](BACK.zh.md)和 [front 仓库](FRONT.zh.md)，以及
[流水线](GITLAB-CI.zh.md)怎样构建它们。
