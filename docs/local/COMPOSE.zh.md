# 实验环境的引擎：一步一步看 `compose.yml`

[English](COMPOSE.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

整个实验环境由一个文件启动：`devops-lab/compose.yml`。它不到 100 行，启动四个程序：GitLab、一个 runner、MinIO 和 MySQL。本指南先解释 Docker Compose 是什么，然后一块一块地阅读这个文件，最后给出可以动手试的命令，以及初学者常犯的错误。你不需要任何 Docker 基础。

| 文件中的块 | 行 | 一句话说明它做什么 |
| --- | --- | --- |
| `name: applab` | 3 | 给项目命名：每个卷和默认网络都以 `applab_` 开头 |
| `gitlab` | 6–29 | git 服务器、CI/CD 和镜像仓库，地址 http://localhost:8929 |
| `runner` | 31–38 | 运行每一个流水线作业的程序，使用你电脑上的 Docker |
| `minio` | 40–58 | 代替云存储桶的 S3 存储，API 在 `127.0.0.1:9000`，没有网页控制台 |
| `mysql` | 60–84 | 所有环境共用的一台 MySQL 服务器，每个环境一个数据库和一个用户，地址 `127.0.0.1:3307` |
| `networks` | 86–90 | 私有网络 `app-s3` 和 `app-db`，与预发布环境、各个实验室和开发环境的 back 共用 |
| `volumes` | 92–98 | 六个命名的存储位置，数据放在这里，所以重启后仍然存在 |

![compose.yml 在这台电脑上创建了什么](../diagrams/compose-01-what-it-creates.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，灰色：GitLab、runner 和 Docker，绿色：被保存或正在运行的东西，红色：危险）。当指南让你去 GitLab 的某个页面时，会附上一张截图：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 11 步和第 12 步汇总全部内容，实验环境的其他命令在[速查表](CHEATSHEET.zh.md)中。

---

## 第 1 步 — 用五个词理解 Docker Compose

[流水线指南](GITLAB-CI.zh.md)讲过，`.gitlab-ci.yml` 是一份由 GitLab 照着执行的菜谱。`compose.yml` 是同样的思路，只是往下一层：它是一份由你电脑上的 **Docker** 照着执行的菜谱。它说的是“运行这些程序，用这些设置，把它们的数据保存在这里”。你用一条命令运行它，而且随时可以再运行一次：Docker 只会修改与文件不一致的部分。

五个词就够了：

| 词 | 含义 | 在本实验环境中 |
| --- | --- | --- |
| **镜像（image）** | 打包好的程序，只读，下载一次 | `gitlab/gitlab-ce:19.6.2-ce.0` |
| **容器（container）** | 镜像的一个运行中的副本。可以删除，再重新创建 | `applab-gitlab` |
| **服务（service）** | 文件中 `services:` 下的一项：“这样运行这个镜像” | `gitlab`、`runner`、`minio`、`mysql` |
| **卷（volume）** | Docker 在容器之外保存的一个文件夹。删除容器，卷仍然保留 | `applab_gitlab_data` |
| **网络（network）** | 容器之间的私有网络。在网络上，一个容器通过名字访问另一个容器 | `app-s3`、`app-db` |

还有一条规则，能解释这个文件的大部分内容：**容器是可以丢弃的，卷不是。** GitLab 可以被删除，再用它的镜像在一分钟内重新创建；你的仓库、流水线和镜像都在它的卷里，会随它一起回来。

![镜像、容器、卷、网络：它们怎样配合](../diagrams/compose-03-five-words.zh.svg)

> **速查 — 第 1 步**
> - 📄 **文件：**`devops-lab/compose.yml`；Docker 从你所在的文件夹读取它
> - 🧱 **五个词**：镜像（程序）、容器（运行中的副本）、服务（文件中的一项）、卷（数据）、网络（谁能和谁通信）
> - ✅ **记住**：容器可以丢弃，数据在卷里

---

## 第 2 步 — 每天都会用到的四条命令

在 `devops-lab`（放着 `compose.yml` 的文件夹）中打开 PowerShell：

```powershell
docker compose up -d      # 创建缺少的部分并启动全部；-d = 把命令提示符还给我
docker compose ps         # 正在运行什么、它的状态、它的端口
docker compose logs -f gitlab   # 持续查看 GitLab 的日志（Ctrl+C 停止查看，不会停止 GitLab）
docker compose stop       # 停止这四个容器；什么都不会被删除
```

`docker compose ps` 的输出类似这样：

```
NAME            STATUS                    PORTS
applab-gitlab   Up 22 hours (healthy)     127.0.0.1:5050->5050/tcp, 127.0.0.1:8929->8929/tcp
applab-minio    Up 19 hours               127.0.0.1:9000->9000/tcp
applab-mysql    Up 36 minutes (healthy)   127.0.0.1:3307->3306/tcp
applab-runner   Up 22 hours
```

- `(healthy)`：GitLab 镜像每隔几秒检查一次自己。刚执行 `up` 之后，三到五分钟内会显示 `(health: starting)`。在这段时间里，http://localhost:8929 会回应 “502”：GitLab 没有坏，它正在启动。MySQL 也有健康检查，写在文件里（第 7 步）；它在一分钟内就会变成健康。
- `127.0.0.1:8929->8929/tcp`：你电脑的 8929 端口通向容器的 8929 端口（第 4 步）。
- runner 没有端口：没有谁需要访问它。是它主动去 GitLab 那里领作业。

等 `ps` 显示 `(healthy)` 之后，http://localhost:8929 就能打开了。以 `root` 登录，然后打开群组 **App Lab**：

📍 **App Lab**

![GitLab 已经启动：群组 App Lab 和它的三个仓库](../img/01-group.png)

> **速查 — 第 2 步**
> - ▶️ **启动：**`docker compose up -d` · ⏸️ **停止：**`docker compose stop`（不会丢失任何东西）
> - 👀 **查看：**`docker compose ps` · `docker compose logs -f gitlab`
> - ⏳ **GitLab 回应 502？** 它正在启动：等到 `ps` 显示 `(healthy)`

---

## 第 3 步 — 文件开头：注释和项目名

```yaml
# Local DevOps lab: GitLab (git + CI + registry), one runner, MinIO (fake S3) and one shared MySQL.
# Everything listens on 127.0.0.1 only. Start: docker compose up -d   Stop: docker compose stop
name: applab

services:
```

- 以 `#` 开头的行是注释。前两行说明这个文件是什么、怎么用。
- `name: applab` 是**项目名**。Compose 会把它放在所有由它自己命名的东西前面：卷变成 `applab_gitlab_data`……，默认网络变成 `applab_default`。如果没有这一行，项目会以文件夹的名字命名（`devops-lab`）。
- `services:` 开始程序列表。它下面的每一项就是一个服务。

> **速查 — 第 3 步**
> - 🏷️ **项目名：**`applab` → 卷 `applab_*`，网络 `applab_default`
> - ✅ **记住：**`#` 开始一段注释；缩进（两个空格）表示“属于上面那一行”

---

## 第 4 步 — `gitlab` 服务

```yaml
  gitlab:
    image: gitlab/gitlab-ce:19.6.2-ce.0
    container_name: applab-gitlab
    shm_size: 256m
```

- `image`：GitLab 社区版，**精确版本** `19.6.2`。这里绝不用 `latest`：GitLab 升级会改动它的数据库，所以由你通过修改这一行来决定升级的时间。
- `container_name`：容器的名字，固定不变。没有它，Compose 会取名为 `applab-gitlab-1`。固定的名字更容易输入：`docker exec -it applab-gitlab bash`。
- `shm_size: 256m`：比 Docker 默认值（64 MB）更多的共享内存。GitLab 自己的文档要求这样设置；内存不够时，它的某些部分会以奇怪的方式出错。

### 端口：你的浏览器如何访问它

```yaml
    ports:
      - "127.0.0.1:8929:8929"   # web + API + git over HTTP
      - "127.0.0.1:5050:5050"   # container registry
```

从左往右读 `"127.0.0.1:8929:8929"`：**你电脑的地址 : 你电脑的端口 : 容器里的端口。**

- `127.0.0.1` 表示“只有这台电脑”。你网络中的其他电脑访问不到实验环境。如果不写它（`"8929:8929"`），这个端口会向整个网络开放。
- `8929`：网页、API，以及通过 HTTP 的 `git push`。`5050`：镜像仓库，`image:build` 把镜像推送到这里。
- 加引号是 YAML 的习惯：由数字和冒号组成的值，不加引号可能会被误读。

![怎样读端口行和卷行](../diagrams/compose-04-ports-volumes.zh.svg)

5050 端口提供的内容：`image:build` 推送的镜像，每个提交一个标签。

📍 **App Lab › back › Deploy › Container registry › back**

![5050 端口上的镜像仓库：每次构建过的提交一个标签](../img/06-registry.png)

### 环境变量：设置，以及来自 `.env` 的密码

```yaml
    environment:
      GITLAB_ROOT_PASSWORD: ${GITLAB_ROOT_PASSWORD}
      GITLAB_OMNIBUS_CONFIG: |
        external_url 'http://localhost:8929'
        registry_external_url 'http://localhost:5050'
        ...
```

- `environment` 把变量交给容器里的程序。
- `${GITLAB_ROOT_PASSWORD}`：Compose 用 `compose.yml` 旁边的 **`.env`** 文件中的值替换它。密码就是这样留在文件之外、也留在 git 之外的（`.env` 写在 `.gitignore` 里）。
- ⚠️ GitLab **只在第一次**启动时读取 `GITLAB_ROOT_PASSWORD`，用来创建用户 `root`。之后在 `.env` 中修改它不会有任何效果：要在 GitLab 里修改密码。
- `GITLAB_OMNIBUS_CONFIG` 存放 GitLab 自己的设置（Ruby 语法）。`|` 让这些行保持原样：

| 行 | 含义 |
| --- | --- |
| `external_url 'http://localhost:8929'` | GitLab 在链接和克隆地址中使用的地址。其中的端口还让 GitLab 在容器里监听 8929，所以端口那一行写的是 `8929:8929` |
| `registry_external_url 'http://localhost:5050'` | 开启镜像仓库，端口 5050。可以使用普通 HTTP，因为 Docker 信任 `localhost` 上的镜像仓库 |
| `puma['worker_processes'] = 0` | 只用一个 web 进程而不是多个：节省几百 MB 内存 |
| `sidekiq['concurrency'] = 5` | 更少的后台任务线程：对一个用户来说足够了 |
| `prometheus_monitoring['enable'] = false` | 不启用内置监控：节省内存和磁盘 |
| `gitlab_kas['enable'] = false` | 不启用 Kubernetes 代理：实验环境没有 Kubernetes |
| `gitlab_rails['usage_ping_enabled'] = false` | GitLab 不发送使用统计 |
| 两行 `MALLOC_CONF` | 让内存分配器更快地把不用的内存还给系统 |

即使有这些设置，GitLab 仍然占用大约 2.5 到 3 GB 内存：不用实验环境时请把它停掉。

![root 密码：从 .env 到 GitLab，只用一次](../diagrams/compose-05-env-password.zh.svg)

### 卷：GitLab 把所有东西保存在哪里

```yaml
    volumes:
      - gitlab_config:/etc/gitlab
      - gitlab_logs:/var/log/gitlab
      - gitlab_data:/var/opt/gitlab
```

把 `gitlab_data:/var/opt/gitlab` 读作 **卷 : 容器里的文件夹**。GitLab 写入 `/var/opt/gitlab` 的一切（仓库、数据库、镜像仓库里的镜像、流水线日志）实际上都进入了卷 `applab_gitlab_data`。`/etc/gitlab` 存放它的配置和密钥，`/var/log/gitlab` 存放它的日志。

> **速查 — 第 4 步**
> - 🔢 **固定版本：**`gitlab/gitlab-ce:19.6.2-ce.0`；通过修改这一行来升级
> - 🔌 **端口：**`"127.0.0.1:8929:8929"` = 电脑地址 : 电脑端口 : 容器端口；`127.0.0.1` = 只有这台电脑
> - 🔑 **密码：**`${GITLAB_ROOT_PASSWORD}` 来自 `.env`，只在第一次启动时读取
> - 💾 **数据**：三个卷；`gitlab_data` 存放仓库、数据库和镜像仓库
> - ✅ **记住**：删掉容器、保留卷，GitLab 回来时一切照旧

---

## 第 5 步 — `runner` 服务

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

runner 是**运行流水线作业**的程序。它很小，却是实验环境中最忙的部分。

- `image`：GitLab Runner，版本 `19.5.3`，精简的 Alpine 版。runner 的版本应该和 GitLab 保持接近。
- `network_mode: host`：runner 没有自己的私有网络；它共用 Docker 主机的网络。所以对 runner 来说，`localhost:8929` 和对你的浏览器一样，指的都是 GitLab。服务上方的注释说的正是这一点。
- `runner_config:/etc/gitlab-runner`：runner 的设置文件 `config.toml`，保存在一个卷里。它是在用 `secrets/runner_token` 中的令牌注册 runner 时写入的（见[搭建 GitLab](BOOTSTRAP.zh.md)）。其中包括：
  - `executor = "docker"`：每个作业都在一个**新容器**中运行，使用作业的 `image:`（作业没有指定时用 `alpine:3.20`）。
  - `network_mode = "host"`：作业容器也共用同一个网络，所以作业通过 `127.0.0.1` 访问 GitLab 和镜像仓库。
  - `volumes = ["/var/run/docker.sock:/var/run/docker.sock", …]`：作业容器也拿到了 Docker 套接字（见下一点）。
- `/var/run/docker.sock:/var/run/docker.sock`：这不是一个卷，而是把**你的 Docker 的一个文件**交给了容器。这个套接字是 `docker` 命令通向 Docker 的门。有了它，runner 可以启动作业容器，作业也可以运行 `docker build`、`docker push`，或启动预发布环境的整组容器。deploy 流水线正是这样创建 `app-staging`、`app-prod-demo`、`app-demo-vm` 和 `app-gateway` 的：**它们都不在 `compose.yml` 里。**

⚠️ 谁拿到 Docker 套接字，谁就控制了这台机器上的整个 Docker。在只有你一个用户的实验环境中，这没有问题。在真实项目中，runner 是独立的机器，生产作业运行在受保护的 runner 上。

![runner 和 Docker socket：作业怎样用到 Docker](../diagrams/compose-06-runner-socket.zh.svg)

GitLab 把这个 runner 看作一台带四个标签的机器。它显示为在线时，说明这个服务正在运行：

📍 **Admin › CI/CD › Runners**

![实验环境的 runner：在线，带四个标签](../img/20-runner.png)

> **速查 — 第 5 步**
> - 🏃 **runner**：向 GitLab 领取作业，每个作业都在一个全新的容器中运行（`executor = "docker"`）
> - 🌐 **network_mode: host**：对 runner 和它的作业来说，`localhost:8929` 就是 GitLab
> - 🔧 **docker.sock**：让作业使用你电脑上的 Docker；流水线就是这样创建预发布环境和实验室的
> - ✅ **记住**：预发布环境、实验室、它的虚拟机和网关都由流水线创建，不由 `compose.yml` 创建

---

## 第 6 步 — `minio` 服务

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

MinIO 和云对象存储说同一种语言（“S3 API”）。实验环境用它保存在文档页面中上传的文件，每个环境一个存储桶（`app-dev-media`、`app-staging-media`、`app-demo-media`）。

- `image: …:latest`：“绝不用 `latest`”的唯一例外。官方镜像已经不再发布，而这个归档版本也不会再变了。在真实项目中你应该固定一个版本。
- `restart: unless-stopped`：Docker Desktop 启动时，MinIO 也随之启动，除非是你自己把它停掉的。网站随 Docker 重启，而且需要它们的文件，所以它们的存储也跟着回来（MySQL 也一样，第 7 步）。GitLab 和 runner 没有这一行：它们等你执行 `docker compose up -d`。
- 一个端口：`9000`，供程序调用的 S3 API。这个 MinIO 版本**没有网页控制台**，所以不为它发布第二个端口。在容器里用它的命令行工具 `mc` 查看文件：`docker exec applab-minio mc ls --recursive local/app-staging-media`。
- `minio_data:/bitnami/minio/data`：存储桶和其中的文件保存在卷 `applab_minio_data` 中。
- `networks`：MinIO 加入了**两个**网络：
  - `default`：Compose 为这个项目创建的网络（`applab_default`）。除非另有说明，每个服务都在上面（runner 写的是 `host`）。
  - `s3`，别名 `s3`：在这个网络上，其他容器用名字 `s3` 访问 MinIO。所以预发布环境和各个实验室的 back 使用 `S3_ENDPOINT=http://s3:9000`：这个地址看起来像一个存储服务，而不像实验环境里的某个容器。

> **速查 — 第 6 步**
> - 🪣 **MinIO**：模拟的 S3；API `127.0.0.1:9000`，没有网页控制台：`docker exec applab-minio mc ls --recursive local/<存储桶>`
> - 💾 **数据**：卷 `applab_minio_data`
> - 🔁 **restart: unless-stopped**：MinIO 随 Docker 一起回来，因为网站需要它们的文件
> - 🔗 **两个网络：**`default`（实验环境）和 `s3`，在后者上它的名字是 `s3` → back 使用 `http://s3:9000`
> - ✅ **记住**：这里能用 `latest`，只是因为这个镜像已经冻结

---

## 第 7 步 — `mysql` 服务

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

MySQL 保存演示应用的表：文档、访问记录、已应用迁移的列表。实验环境为所有环境只运行**一台** MySQL 服务器，就像云上的托管数据库服务一样，并在其中给每个环境一个自己的数据库和一个自己的用户。

| 行 | 含义 |
| --- | --- |
| `image: mysql:8.4.13` | 精确版本，和 GitLab 一样：新的 MySQL 版本可能会改变数据文件，所以由你来决定升级的时间 |
| `container_name: applab-mysql` | 固定的名字，容易输入：`docker exec -it applab-mysql mysql -uroot -p` |
| `restart: unless-stopped` | Docker Desktop 启动时，MySQL 也随之启动，除非是你自己把它停掉的。即使 GitLab 关着，网站也需要它（MinIO 也有同样的一行，第 6 步） |
| `command: [...]` | MySQL 自己的设置：128 MB 的内存缓存，关闭性能统计（节省内存），最多同时 300 个连接（每个环境的每个 back 都会打开自己的连接） |
| `"127.0.0.1:3307:3306"` | MySQL 在容器里监听 3306；这台电脑把它发布为 **3307**，因为 Windows 上安装的 MySQL 经常占着 3306。流水线中的 Terraform 用它来创建数据库和用户，你也可以用 SQL 客户端连接它。back 从不使用它：它们在网络 `app-db` 上 |
| `MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}` | `root`（MySQL 的管理员）的密码，来自 `.env`（由 `bootstrap.py` 写入）。和 GitLab 的一样，它只在**第一次**启动、卷还是空的时候被读取 |
| `mysql_data:/var/lib/mysql` | 所有数据库都保存在卷 `applab_mysql_data` 中 |
| `healthcheck` | 每 5 秒运行一次 `mysqladmin ping`：`(healthy)` 表示 MySQL 接受连接。`start_period: 20s` 给它启动的时间，在此之前检查失败不算数 |
| `$$MYSQL_ROOT_PASSWORD` | `$$` 对 Compose 来说就是一个普通的 `$`：变量在容器**内部**读取，而不是从 `.env` 填进来 |
| `networks`，别名 `mysql` | 和 MinIO 一样：在网络 `app-db` 上，back 用名字 `mysql` 访问它，所以它们的地址是 `mysql:3306` |

### 一台服务器，每个环境一个数据库和一个用户

| 环境 | 数据库 | 用户 | 密码 | 由谁创建 |
| --- | --- | --- | --- | --- |
| 开发环境 | `app_dev` | `app_dev` | `dev-password`（假的值） | `bootstrap.py`（`python bootstrap.py dev`），用 MySQL 自己的 root 登录（[开发环境](DEV.zh.md)） |
| 预发布环境 | `app_staging` | `app_staging` | CI/CD 变量 `STAGING_DB_PASSWORD` | Terraform（`terraform/staging`），作业 `storage:staging` |
| demo 实验室 | `app_demo` | `app_demo` | CI/CD 变量 `PROD_DEMO_DB_PASSWORD` | Terraform（`terraform/instances/labo`），作业 `demo:infra` |

一个用户**只能打开自己的数据库**（对这个数据库 `GRANT ALL`，别的什么都没有）：预发布环境的 back 读不到实验室的数据，即使出错也不会。作业 `storage:staging` 每次运行都会证明这一点（`app_staging -> database app_demo : refused`）。名为 `<lab>` 的新实验室会得到数据库和用户 `app_<lab>`（短横线变成下划线）。每个 back 拿到的是 `DATABASE_URL=mysql://<用户>:<密码>@mysql:3306/<数据库>`。

![一台 MySQL 服务器，每个环境一个数据库和一个用户](../diagrams/compose-08-one-mysql.zh.svg)

以开发环境的用户（密码 `dev-password`）打开一个 SQL 提示符，看看它只有自己的数据库：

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

输入 `exit` 退出。

`docker exec -it applab-mysql mysql -uroot -p` 以 `root` 身份打开它，密码是 `.env` 中的 `MYSQL_ROOT_PASSWORD`：能看到所有数据库，所以在那里要小心。

> **速查 — 第 7 步**
> - 🐬 **MySQL**：所有环境共用一台服务器；从这台电脑是 `127.0.0.1:3307`，在 `app-db` 上是 `mysql:3306`
> - 🗄️ **每个环境**：数据库和用户 `app_dev`、`app_staging`、`app_demo`；每个用户只能打开自己的数据库
> - 💾 **数据**：卷 `applab_mysql_data`；root 密码是 `.env` 中的 `MYSQL_ROOT_PASSWORD`，只在第一次启动时读取
> - ✅ **记住**：`restart: unless-stopped`：MySQL 随 Docker 一起回来，因为网站需要它

---

## 第 8 步 — `networks` 和 `volumes` 两块

文件末尾声明了服务用到的网络和卷。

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

**`networks`。** 服务里写的是 `s3` 和 `db`；这一块说明它们的真实名字是 `app-s3` 和 `app-db`。有了 `name:`，网络**不会**加上 `applab_` 前缀，所以其他 Compose 文件可以用固定的名字找到它们。deploy 仓库中预发布环境和实验室的那几组容器（`repos/deploy/compose/staging/compose.yml`、`…/prod/compose.yml`）以及开发环境（`repos/docker-compose.yml`）这样加入它们：

```yaml
networks:
  s3:
    name: app-s3
    external: true      # “它已经存在，是别人创建的：不要创建它，也不要删除它”
  db:
    name: app-db
    external: true
```

这两个网络上各自只有这个文件中的一个服务和 back（以及几个短暂运行的辅助容器，比如运行迁移的那个），别的什么都没有：front 和网关访问不到数据库，也访问不到存储。`default` 网络不需要声明：Compose 总会创建它。

![网络：谁能访问谁，用什么名字](../diagrams/compose-07-networks.zh.svg)

**`volumes`。** 这里列出的每个名字都会变成一个**命名卷** `applab_<名字>`。值为空（冒号后面什么都没有）表示“使用 Docker 的默认设置”。这些文件保存在 Docker 自己的磁盘中；你不能用 Windows 资源管理器打开它们。要查看它们：

```powershell
docker volume ls                                  # 所有的卷，其中包括 applab_*
docker volume inspect applab_gitlab_data          # 详细信息，以及 Docker 把它存放在哪里
docker system df -v                               # 每个卷的大小
```

> **速查 — 第 8 步**
> - 🔗 **name: app-s3、name: app-db**：固定名字，没有 `applab_` 前缀，所以其他组容器可以用 `external: true` 加入它们
> - 💾 **六个卷：**`applab_gitlab_config`、`_logs`、`_data`、`applab_runner_config`、`applab_minio_data`、`applab_mysql_data`
> - ✅ **记住：**`docker volume ls` 和 `docker system df -v` 能告诉你会失去什么

---

## 第 9 步 — `compose.yml` 不启动的东西

再看一下本指南开头那张图的右侧一列。运行 `docker ps`，你会看到比这个文件中的四个更多的容器：

| 容器 | 由谁创建 | 如何再次启动 |
| --- | --- | --- |
| `applab-gitlab`、`applab-runner` | `compose.yml` | `docker compose up -d` |
| `applab-minio`、`applab-mysql` | `compose.yml` | 随 Docker 自动启动（`restart: unless-stopped`） |
| `app-staging-front-1`、`-back-1` | 作业 `deploy:staging`（deploy 仓库） | 随 Docker 自动启动 |
| `app-prod-demo-front-1`、`-front-2`、`-back-1`、`-back-2`（[自动扩缩容程序](SCALING.zh.md)添加副本时还会更多） | 作业 `demo:deployer`（Ansible），在 `demo:infra` 创建的虚拟机 `app-demo-vm` 里启动 | 随 Docker 自动启动 |
| `app-demo-vm` | 作业 `demo:infra`（Terraform） | 随 Docker 自动启动 |
| `app-gateway` | 作业 `gateway:apply` | 随 Docker 自动启动 |
| `app-dev-front-1`、`-back-1` | 你，在 `repos/` 中（[开发环境](DEV.zh.md)） | 在 `repos/` 中运行 `docker compose up -d` |

没有哪个网站有自己的数据库容器：它们的数据在 `applab-mysql`（第 7 步）和 `applab-minio` 中。

这正是整个实验环境的要点：`compose.yml` 搭建的是**工具**（GitLab、一个 runner、一个存储、一个数据库）。其他一切都由**流水线**根据 deploy 仓库中的文件搭建，就像在真实项目中一样。所以 `docker compose stop` 停止的是工具，而不是网站：https://staging.localhost 仍然可以访问。但网站用到了其中两个工具：MinIO 和 MySQL 停止期间，网站上读取文件或数据的页面会出错。README 的 **启动与停止** 一节给出了把网站也停掉的命令。

> **速查 — 第 9 步**
> - 🧰 **compose.yml**：工具（GitLab、runner、MinIO、MySQL）
> - 🚀 **流水线**：预发布环境、实验室、它的虚拟机、网关
> - ✅ **记住：**`docker compose stop` 不会停止网站，但会停止它们的数据库和存储

---

## 第 10 步 — 启动、停止、删除：每条命令会保留什么

![启动、停止、删除：每条命令会保留什么](../diagrams/compose-02-lifecycle.zh.svg)

| 命令 | 容器 | 卷（你的数据） | 什么时候用 |
| --- | --- | --- | --- |
| `docker compose up -d` | 缺少就创建，然后启动 | 保留 | 每天早上；修改 `compose.yml` 之后 |
| `docker compose stop` | 停止 | 保留 | 每天晚上：释放 3 GB 内存 |
| `docker compose start` | 同样的容器重新启动 | 保留 | 在 `stop` 之后（`up -d` 也可以） |
| `docker compose restart gitlab` | 停止后再启动 | 保留 | 某个服务不正常时 |
| `docker compose down` | **删除**，连同 `applab_default` | 保留 | 很少用：`up -d` 会用镜像重新创建它们 |
| `docker compose down -v` | **删除** | **删除** | 只在从零重建实验环境时使用 |

⚠️ `down -v` 会删除那六个卷：实验环境中的每个仓库、流水线、镜像、存储桶和数据库，包括预发布环境、demo 实验室和开发环境的。无法撤销。README 的 **从零开始重建** 一节列出了之后要做的事。

两个细节：

- 修改 `compose.yml` 之后，`docker compose up -d` **只会**重新创建设置有变化的服务。它们的卷会保留，所以重新创建的 GitLab 仍然有你的仓库。
- `down` 还会尝试删除网络 `app-s3` 和 `app-db`。只要预发布环境、实验室或开发环境的 back 还连在上面，Docker 就会拒绝，并打印 `Resource is still in use`：这是预期的行为，不会影响其他任何东西。

> **速查 — 第 10 步**
> - ⏸️ **日常**：晚上 `stop`，早上 `up -d`
> - ♻️ **重新创建**：先 `down` 再 `up -d`，数据仍然保留
> - 🧨 **down -v**：删除全部数据，无法撤销
> - ✅ **记住**：修改后执行 `up -d`，只会改动修改涉及的部分

---

## 第 11 步 — 自己动手试试

每个练习只需几分钟，什么都不会弄坏。在 `devops-lab` 中的 PowerShell 里运行。

1. **查看状态。** 运行 `docker compose ps`。哪些服务有健康检查？哪个服务没有端口，为什么？
2. **跟踪日志。** 运行 `docker compose logs -f --tail 20 runner`，然后在 `repos/front` 中推送任意一个提交。观察 runner 领取作业（`Checking for jobs... received`），同时作业在 GitLab 中开始运行（📍 App Lab › front › Build › Pipelines）。按 Ctrl+C 停止查看。
3. **看看 Docker 眼中的文件。** 运行：
   ```powershell
   docker compose config --services
   docker compose config --no-interpolate
   ```
   第一条列出所有服务。第二条打印整个文件，`${…}` 保持原样。
   ⚠️ 不带参数的 `docker compose config` 打印的文件**已经填入了 `.env` 中的值**，包括密码：不要把它的输出粘贴到任何地方。
4. **运行两次。** 在实验环境运行时执行 `docker compose up -d`。Compose 对每个服务都打印 `Running`，什么都不改变：文件和现状已经一致。
5. **切断存储，看 back 发现问题。** 停止 MinIO，询问预发布环境的 back，再启动 MinIO：
   ```powershell
   docker compose stop minio
   docker exec app-staging-back-1 wget -qO- "http://127.0.0.1/api/v1/health?storage=1"
   docker compose start minio
   docker exec app-staging-back-1 wget -qO- "http://127.0.0.1/api/v1/health?storage=1"
   ```
   第一次请求以 503 错误失败：back 仍在运行，但它访问不到自己的存储桶。第二次回应 `{"status":"ok", … "storage":{"status":"ok"}}`。
6. **衡量你会失去什么。** 运行 `docker system df -v`，找到六个 `applab_*` 卷。最大的是 `applab_gitlab_data`。
7. **看看谁在数据库的网络上。** 运行：
   ```powershell
   docker network inspect app-db --format "{{range .Containers}}{{.Name}} {{end}}"
   ```
   它列出 `applab-mysql` 和各个 back（`app-staging-back-1`、`app-prod-demo-back-1`、`-back-2` 以及自动扩缩容程序添加的副本，开发环境运行时还有 `app-dev-back-1`）：没有 front，也没有网关。

---

## 第 12 步 — 关键字速查表

| 关键字 | 含义 | 实验环境中的例子 |
| --- | --- | --- |
| `name`（顶层） | 项目名，卷和默认网络的前缀 | `applab` |
| `services` | 要运行的程序列表 | `gitlab`、`runner`、`minio`、`mysql` |
| `image` | 哪个镜像、哪个版本 | `gitlab/gitlab-ce:19.6.2-ce.0` |
| `container_name` | 容器的固定名字 | `applab-gitlab` |
| `ports` | `"电脑地址:电脑端口:容器端口"` | `"127.0.0.1:8929:8929"` |
| `environment` | 交给容器中程序的变量 | `MINIO_ROOT_USER` |
| `${NAME}` | 被 `.env` 中的值替换 | `${GITLAB_ROOT_PASSWORD}` |
| `\|` | 让下面的行保持原样 | `GITLAB_OMNIBUS_CONFIG: \|` |
| `volumes`（服务中） | `卷:容器中的文件夹`，或 `电脑上的文件:容器中的文件` | `gitlab_data:/var/opt/gitlab`、`/var/run/docker.sock:…` |
| `volumes`（顶层） | 声明命名卷 | `gitlab_data:` |
| `networks`（服务中） | 容器加入哪些网络 | `default`、`s3`、`db` |
| `aliases` | 容器在该网络上的另一个名字 | `s3`、`mysql` |
| `networks`（顶层）+ `name` | 声明一个网络，使用固定名字 | `app-s3`、`app-db` |
| `external: true` | “已经存在：使用它，不要创建也不要删除” | deploy 仓库中预发布环境和实验室的那几组容器，开发环境 |
| `network_mode: host` | 没有私有网络：共用主机的网络 | `runner` |
| `shm_size` | 容器的共享内存 | `256m` |
| `restart` | Docker 是否自动再次启动这个容器 | `unless-stopped`（`minio`、`mysql`） |
| `command` | 替换镜像默认的命令，或给它加上选项 | `--max-connections=300` |
| `healthcheck` | Docker 运行的一条命令，用来知道服务是否就绪：`(healthy)` | `mysqladmin ping` |
| `$$` | 一个留给容器的普通 `$`，Compose 不读取它 | `$$MYSQL_ROOT_PASSWORD` |

---

## 第 13 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `no configuration file provided: not found` | 命令是在别的文件夹中运行的 | 先 `cd devops-lab`，`compose.yml` 在那里 |
| `The "GITLAB_ROOT_PASSWORD" variable is not set` | `.env` 不存在或名字拼错了 | 在 `compose.yml` 旁边创建 `.env`：[搭建 GitLab](BOOTSTRAP.zh.md) 第 2 步说明了怎么做 |
| `The "MYSQL_ROOT_PASSWORD" variable is not set`，而且 `applab-mysql` 不停重启 | 在新电脑上，MySQL 在 `bootstrap.py` 把它的 root 密码写入 `.env` 之前就启动了 | `docker compose stop mysql`，运行 `python bootstrap.py`，然后 `docker compose up -d mysql`（[搭建 GitLab](BOOTSTRAP.zh.md) 第 2 步） |
| http://localhost:8929 回应 502 | GitLab 还在启动 | 等到 `docker compose ps` 显示 `(healthy)`：三到五分钟 |
| `Bind for 127.0.0.1:8929 failed: port is already allocated` | 另一个程序占用了这个端口 | 停掉那个程序，或修改端口那一行**左边**的数字（以及 `external_url`） |
| `Bind for 127.0.0.1:3307 failed: port is already allocated` | 本地的 MySQL，或者一个仍然在 3307 上带着自己 MySQL 的旧开发环境 | 用 `docker ps` 找出谁占着它；停掉它（旧开发环境：在 `repos/` 中运行 `docker compose down`），然后 `docker compose up -d mysql` |
| 预发布环境能访问，但有数据的页面出错 | `applab-mysql` 停止了（`docker compose stop`） | `docker compose up -d mysql`；用 `docker compose ps` 确认它是 `(healthy)` |
| `.env` 中新的 root 密码不起作用 | GitLab 只在第一次启动时读取它 | 在 GitLab 中修改：📍 User settings › Password（右上角你的头像） |
| `docker` 命令失败：`cannot connect to the Docker daemon` | Docker Desktop 没有运行 | 启动 Docker Desktop，等它准备好，再试一次 |
| 流水线一直是 `pending` | runner 停止了 | `docker compose up -d`（或 `start runner`）；用 `docker compose ps` 检查，并查看 📍 Admin › CI/CD › Runners |
| 电脑很慢 | GitLab 占用大约 3 GB 内存 | 不用实验环境时执行 `docker compose stop` |
| 执行 `down` 之后一切都没了 | 其实执行的是 `down -v` | 只有 `-v` 会删除卷；按照 README 重建 |

---

## 在真实项目中

GitLab、它的 runner、存储和数据库并不是由笔记本电脑上的一个文件启动的。GitLab 运行在自己的服务器上（例如 `https://gitlab.example.com`），并且有备份。每个 runner 都是一台独立的机器，有自己的 `config.toml`，生产作业交给受保护的 runner。存储是云上的 S3 服务，每个环境一个存储桶、一把密钥；数据库是托管的 MySQL 服务，和这里一样，每个环境一个数据库、一个用户。这个文件中的思路在那里依然适用：固定版本，数据放在卷里而不是容器里，密钥放在一个永远不提交的文件中，端口只在必须开放的地方开放。Docker Compose 本身常用于小型服务器，以及每个开发者在本地运行的应用副本。
