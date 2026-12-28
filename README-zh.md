# 本地 DevOps 实验环境

这是一个 Web 应用（下文称“应用”）的小型交付流水线，完全在您的本地计算机上运行。通过实际操作，您可以学习 DevOps。
该环境的架构与真实环境一致（三个代码仓库、标记为 `sha-<commit>` 的镜像、`staging:bump`、一条部署流水线、Terraform、Ansible，以及每个实验室一个手动按钮），但它构建的是一个微型演示应用，因此整个流水线只需两到三分钟即可完成。

所有内容都在本机运行，并且只监听 `127.0.0.1`：实验环境不会触及任何真实服务器或真实项目。

**初次接触？请从[教程](docs/local/TUTORIAL.md)开始：** 教程包含十一个课程及配套截图，带您了解一次代码变更从本地输入到最终部署至生产环境的全过程。另提供中文版本：[中文教程](docs/local/TUTORIAL.zh.md)。

**GitLab 里的东西都在哪里？** [GitLab：逐页导览](docs/local/GITLAB.zh.md)逐个参观它的页面，每页一张带标记的截图：登录、仓库、提交、分支、合并请求、流水线、作业日志、镜像仓库、环境、变量和 runner，以及哪些按钮会改变东西（[English](docs/local/GITLAB.md)）。

**公司要用的 GitLab 呢？** [在 VMware vSphere 上搭建公司的 GitLab](docs/cloud/GITLAB-VSPHERE.zh.md)面向初学者，一步一步地在 VMware vSphere 的两台虚拟机上安装 GitLab 和它的 runner：虚拟机、网络、HTTPS、账户、runner、备份和升级（[English](docs/cloud/GITLAB-VSPHERE.md)）。第一次接触 VMware？[VMware vSphere 入门](docs/cloud/VSPHERE.zh.md)先从零讲起：虚拟机、ESXi 和 vCenter、数据存储、端口组、快照、模板和权限，还有一台让你亲手创建再删除的虚拟机，并附有一份[速查表](docs/cloud/VSPHERE-CHEATSHEET.zh.md)（[English](docs/cloud/VSPHERE.md)）。

**那些站点呢？** [把实验环境的站点装到 vSphere](docs/cloud/CLOUD.zh.md)用这个 GitLab，让 Docker 在这里显示的另外四个组各有自己的位置：一台 pfSense 防火墙对应 `app-gateway`，一台 VM 对应 `app-staging`，一台 VM 对应生产环境（`app-demo-vm` 和 `app-prod-demo`），再用托管的 MySQL 和 S3 存储代替那两个容器。它有自己的 deploy 仓库 `repos/deploy-cloud`；`repos/deploy` 仍然是本地实验环境的那一个（[English](docs/cloud/CLOUD.md)）。[deploy-cloud 仓库：逐个文件的导览](docs/cloud/DEPLOY.zh.md)逐个文件夹、逐个脚本地讲解这个仓库（[English](docs/cloud/DEPLOY.md)）。[从实验环境的仓库到真实的仓库](docs/cloud/PLATFORM.zh.md)把它和 `platform`（它所参照的生产仓库）做比较，并附有一份[速查表](docs/cloud/PLATFORM-CHEATSHEET.zh.md)（[English](docs/cloud/PLATFORM.md)）。第一次接触 Terraform？[Terraform 入门](docs/cloud/TERRAFORM.zh.md)从零开始，先让你自己写第一个文件，再逐行讲解实验环境的 Terraform 文件，并附有一份[速查表](docs/cloud/TERRAFORM-CHEATSHEET.zh.md)（[English](docs/cloud/TERRAFORM.md)）。[Ansible 入门](docs/cloud/ANSIBLE.zh.md)用同样的方式讲解往这些虚拟机里装东西的 playbook，也附有自己的[速查表](docs/cloud/ANSIBLE-CHEATSHEET.zh.md)（[English](docs/cloud/ANSIBLE.md)）。[虚拟机 applab 入门](docs/cloud/APPLAB.zh.md)讲解这些作业运行的那台机器：GitLab runner，以及你可以在自己电脑上启动的监控（Prometheus、Blackbox、Alertmanager、Loki、Grafana、Alloy），附有[速查表](docs/cloud/APPLAB-CHEATSHEET.zh.md)（[English](docs/cloud/APPLAB.md)）。第一次接触监控？[监控入门](docs/cloud/MONITORING.zh.md)先从零讲解这六个工具，并让你亲手搭一套小监控：一个被探测的站点、它的日志、一条被触发、被静默、被解决的告警，并附有一份[速查表](docs/cloud/MONITORING-CHEATSHEET.zh.md)（[English](docs/cloud/MONITORING.md)）。

**`.gitlab-ci.yml` 里写的是什么？** [读懂流水线](docs/local/GITLAB-CI.zh.md)面向初学者，逐行讲解每个仓库的流水线文件，并附有练习（[English](docs/local/GITLAB-CI.md)）。

**`compose.yml` 启动了什么？** [实验环境的引擎](docs/local/COMPOSE.zh.md)一块一块地讲解它：四个服务、它们的端口、卷和网络，以及每条 `docker compose` 命令会保留什么（[English](docs/local/COMPOSE.md)）。

**Dockerfile 里写了什么？** [Dockerfile 入门](docs/local/DOCKERFILES.zh.md)逐行讲解 `EUROACADEMY-V4` 里的八个 Dockerfile：实验环境的三个、真实后端的两个、真实前端的三个，每一个都真正构建并运行过，并附有一份[速查表](docs/local/DOCKERFILES-CHEATSHEET.zh.md)（[English](docs/local/DOCKERFILES.md)）。

**真实的项目呢？** 四篇面向初学者的 `EUROACADEMY-V4\prod` 指南，每一篇都在这台电脑上真正运行过：[地图](docs/project/PROJECT.zh.md)（它是什么、几个文件夹、从浏览器到 MySQL 的一次点击、一个实验室、从一次提交到一个实验室）、[后端](docs/project/SYMFONY.zh.md)（用真实的 MySQL 运行 Symfony API，再一层一层地阅读）、[前端](docs/project/NUXT.zh.md)（Nuxt 网站、它的登录 cookie 和代理）和[第一次修改](docs/project/FIRST-CHANGE.zh.md)（一个团队代码，从实体到屏幕，包括迁移、测试和检查）。每篇都有速查表（[1](docs/project/PROJECT-CHEATSHEET.zh.md)、[2](docs/project/SYMFONY-CHEATSHEET.zh.md)、[3](docs/project/NUXT-CHEATSHEET.zh.md)、[4](docs/project/FIRST-CHANGE-CHEATSHEET.zh.md)）（[English](docs/project/PROJECT.md)）。

**GitLab 是怎么被填充的？** [搭建 GitLab](docs/local/BOOTSTRAP.zh.md)讲解 `bootstrap.py`：群组、项目、令牌、CI/CD 变量和 runner，以及为什么可以放心地再次运行它（[English](docs/local/BOOTSTRAP.md)）。

**不打开浏览器，怎么跟踪流水线？** [在终端里查看流水线](docs/local/STATUS.zh.md)讲解 `status.py`：列表、`--wait`、`--log` 和 `--play`，附有真实输出，并逐行阅读代码（[English](docs/local/STATUS.md)）。

**deploy 仓库里有什么？** [deploy 仓库：导览](docs/local/DEPLOY.zh.md)按文件夹讲解 `repos/deploy`：版本文件、预发布环境这条路和实验室这条路，以及如何发布、回滚或新增一个实验室（[English](docs/local/DEPLOY.md)）。[部署之前先检查](docs/local/VALIDATE.zh.md)讲解它流水线的第一个作业 `validate.sh`，以及它可能显示的每一种错误（[English](docs/local/VALIDATE.md)）。[发布一个实验室](docs/local/PROD-CHAINE.zh.md)跟随实验室按钮背后的脚本 `prod-chaine.sh`（[English](docs/local/PROD-CHAINE.md)）。

**API 是怎么工作的？** [back 仓库：导览](docs/local/BACK.zh.md)跟随一个请求穿过 PHP 代码：路由、对上传文件的检查、数据库和迁移、S3 客户端、三个层次的测试以及镜像（[English](docs/local/BACK.md)）。

**页面是怎么生成的？** [front 仓库：导览](docs/local/FRONT.zh.md)跟随一个页面和一个表单穿过 Node 代码：启动时读取的设置、对 back 的调用、提交/重定向/获取、以流的方式传递的上传和下载、转义、对接假 back 的测试，以及 Claude Code 助手（[English](docs/local/FRONT.md)）。

**一扇门怎么为所有站点服务？** [网关：导览](docs/local/GATEWAY.zh.md)逐行阅读 HAProxy 配置：按名字路由、HTTPS 和实验环境的证书颁发机构、SSH 透传、`gateway:apply` 的五个步骤、状态页和日志（[English](docs/local/GATEWAY.md)）。[写出网关的配置](docs/local/GATEWAY-RENDER.zh.md)打开 `gateway-render.sh`，也就是根据实验室的文件写出这份配置的脚本（[English](docs/local/GATEWAY-RENDER.md)），[让网关保持最新](docs/local/GATEWAY-APPLY.zh.md)用真实日志跟随应用这份配置的作业（[English](docs/local/GATEWAY-APPLY.md)）。

**推送之前怎么试一个修改？** [开发环境：导览](docs/local/DEV.zh.md)阅读 `repos/docker-compose.yml`：front 和 back 直接从它们的文件夹运行，在实验环境共享的 MySQL 和 MinIO 中有自己的数据库和存储桶，修改在下一次刷新时就能看到，测试、迁移和数据都只需一条命令（[English](docs/local/DEV.md)）。

**负载上来时，实验环境怎么扩容？** [扩缩容](docs/local/SCALING.zh.md)在网关后面运行实验室 front 和 back 的多个副本，然后让 `autoscale.py` 增减副本，同时用 `loadtest.py` 施加负载（[English](docs/local/SCALING.md)）。[自动扩缩容程序](docs/local/AUTOSCALE.zh.md)一步一步地看 `autoscale.py` 的内部（[English](docs/local/AUTOSCALE.md)），[负载测试](docs/local/LOADTEST.zh.md)展示如何运行和读懂 `loadtest.py`（[English](docs/local/LOADTEST.md)）。

**你交付的镜像里有什么？** [知道你交付的是什么](docs/local/UPDATES.zh.md)写出确切的版本，在预发布之前扫描每个镜像里已知的漏洞，并让一个机器人提议更新的版本（[English](docs/local/UPDATES.md)）。

**想快速找到一条命令或一个页面？** [速查表](docs/local/CHEATSHEET.zh.md)汇总了地址、每个页面在 GitLab 中的位置、命令、所有作业，以及出问题时怎么办（[English](docs/local/CHEATSHEET.md)）。

> **快速开始**
> 1. ⌨️ 在本目录中运行 `docker compose up -d`，然后等待 3 到 5 分钟
> 2. 🌐 打开 http://localhost:8929 ，以 `root` 登录（密码：`.env` 中的 `GITLAB_ROOT_PASSWORD`）
> 3. 📍 打开群组 **App Lab**：三个仓库 `back`、`front`、`deploy` 都在里面
> 4. ✅ 在 `repos/front` 的 `dev` 分支上推送一个改动，然后跟着[教程第 1 课](docs/local/TUTORIAL.zh.md)观察它

## 运行内容

![Git 推送和 runner 请求发往 GitLab。网关将网站流量转发到预发布环境和 demo 站点，将 SSH 连接转发到 demo 虚拟机。](docs/diagrams/readme-01-what-runs.zh.svg)

| 组件 | 地址 | 说明 |
| --- | --- | --- |
| GitLab | http://localhost:8929 | Git 服务器、CI/CD 系统及容器镜像仓库（镜像仓库地址：`localhost:5050`） |
| Staging（预发布环境） | https://staging.localhost | 每次向 `dev` 分支推送代码后自动更新 |
| 生产环境（`demo` 实验环节） | https://demo.localhost | 仅在点击 `demo:lancer` 按钮时更新 |
| 实验虚拟机 (Lab VM) | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1` | 演示实验环境中的“服务器”，经由网关访问 |
| 网关（Gateway） | http://localhost:8404 （状态页） | 通往两个站点和虚拟机的唯一入口，见[网关](#网关)一节 |
| MinIO（S3） | 没有网页控制台：`docker exec applab-minio mc ls --recursive local/app-staging-media` | 模拟 S3 存储服务；每个环境一个存储桶 (bucket)：`app-staging-media`、`app-demo-media`，[开发环境](docs/local/DEV.zh.md)用 `app-dev-media` |
| 文档（Documents） | https://staging.localhost/documents 、https://demo.localhost/documents | 上传带标题的文件，见[文档](#文档文件在-s3记录在-mysql)一节 |
| MySQL（共享） | `127.0.0.1:3307`（容器 `applab-mysql`） | 所有环境共用的一个 MySQL 8.4：数据库 `app_dev`、`app_staging`、`app_demo`，各有一个用户 |

一个 MySQL 为所有环境服务，就像托管的数据库服务：每个环境一个数据库和一个用户，一个用户只能打开自己的数据库。预发布环境和每个实验室的数据库由 Terraform 创建（密码：deploy 项目的 CI/CD 变量 `STAGING_DB_PASSWORD` 和 `PROD_DEMO_DB_PASSWORD`）；开发环境的 `app_dev` 由 `bootstrap.py` 创建。back 通过私有网络 `app-db` 以 `mysql:3306` 访问它；本机的 `3307` 端口供 Terraform 和你使用。若要进入 SQL 命令行：`docker exec -it applab-mysql mysql -uroot -p`（root 密码：`.env` 中的 `MYSQL_ROOT_PASSWORD`），或者以预发布环境自己的用户登录：`docker exec -it applab-mysql mysql -u app_staging -p app_staging`。

请以 `root` 用户身份登录 GitLab；密码可在 `.env` 文件中的 `GITLAB_ROOT_PASSWORD` 找到。MinIO 的登录信息同样位于 `.env` 文件中。

## 网关

实验环境只有一个入口：容器 `app-gateway`（HAProxy）。Staging、实验室站点和实验虚拟机自己都不对外发布任何端口，
它们和网关一起位于私有 Docker 网络 `app-edge` 上。它的配置在[网关：导览](docs/local/GATEWAY.zh.md)中逐行讲解。

| 你访问 | 网关的处理 |
| --- | --- |
| `https://staging.localhost` | 在这里终结 HTTPS，把请求转给 staging 的 front |
| `https://demo.localhost` | 同样处理，把请求分给实验室 `demo` 的 front 的各个副本 |
| 用 `http://` 访问上述名称 | 重定向到 HTTPS |
| 其他任何名称 | 返回 404 |
| 端口 `2222` | 把 SSH 转发给实验虚拟机，网关无法读取其内容 |
| http://localhost:8404 | 显示它的状态页（只读） |

![网关：所有站点和服务器的唯一入口](docs/diagrams/10-gateway.zh.svg)

网关的配置没有人手工输入。`deploy` 仓库的 `scripts/gateway-render.sh` 根据 `STAGING_HOST` 和每个
`clients/<lab>/instance.yml`（`host` 与 `ssh_port`）生成配置，作业 `gateway:apply` 在 `main` 的每条流水线中应用它。
HAProxy 会先检查新文件，通过后才替换当前配置；没有新内容时，再运行一次不会改变任何东西。每个站点是一行 `server-template`：
网关向 Docker 查询该站点 front 的每个副本，把请求轮流交给它们。

以 `.localhost` 结尾的名称在浏览器中总是指向本机，所以不需要修改 hosts 文件。

📍 **http://localhost:8404**

![网关的状态页：每条路由一块，站点有响应时为绿色](docs/img/24-gateway-status.png)

**浏览器的警告。** HTTPS 证书由实验环境自己的证书颁发机构签发，该机构只为本实验环境创建（`secrets/gateway_ca.crt`）。
浏览器不认识它，所以会给出警告：选择 **高级 ▸ 继续前往**。想让 Chrome 和 Edge 不再警告，可以让你的 Windows 账户信任该机构：

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

撤销：`certutil -delstore -user Root "App Lab local CA"`。请把 `secrets/gateway_ca.key` 留在本机：一旦信任了该机构，
任何持有这把私钥的人都能签发你的浏览器会接受的证书。

> **速查 — 网关**
> - 🌐 **状态页：** http://localhost:8404 · **它看到了什么：** `docker logs --tail 20 app-gateway`
> - 🔐 **一次性信任 HTTPS：** `certutil -addstore -user Root secrets\gateway_ca.crt`
> - 🔑 **SSH 登录实验虚拟机：** `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1`
> - ✅ **记住：** 修改 `clients/<lab>/instance.yml`，绝不手工改网关。详见[第 10 课](docs/local/TUTORIAL.zh.md#第-10-课--网关所有站点的唯一入口)。

## 文档：文件在 S3，记录在 MySQL

演示应用有一个真正的功能：**文档（Documents）**（首页上有链接）。你上传一个带标题的文件，然后可以列出、下载、改名、替换和删除它。
每个环境都把这两部分放在自己的地方：

📍 **https://staging.localhost/documents**

![文档页面：上传表单和列表](docs/img/25-documents.png)

| 内容 | 存放位置 | 由谁创建 |
| --- | --- | --- |
| 记录：标题、文件名、类型、大小 | 该环境在共享 MySQL 上的数据库（`app_staging`、`app_<lab>`），表 `documents` | back 的迁移 `002_create_documents` |
| 数据库，以及能打开它、且只能打开它的用户 | 同名的 MySQL 数据库和用户：`app_staging` / `app_<lab>` | Terraform，模块 `terraform/modules/database` |
| 文件本身 | 该环境的存储桶：`app-staging-media` 或 `app-<lab>-media` | Terraform（`storage:staging`、`<lab>:infra`） |
| 能打开该存储桶、且只能打开它的密钥 | MinIO 用户 `app-staging` / `app-<lab>` 及其专属策略 | Terraform，模块 `terraform/modules/storage` |

每个密钥的 secret 是 deploy 项目的一个 CI/CD 变量（`STAGING_S3_SECRET`、`PROD_DEMO_S3_SECRET`）：Terraform 把它交给用户，
部署把它交给 back，所以两边总是一致。back 通过私有网络 `app-s3`（由本目录的 `compose.yml` 创建）以 `s3:9000` 访问 MinIO：
这个网络扮演的是服务器与其云存储之间的互联网。

接受的文件：PNG、JPEG、GIF、PDF 和文本文件，最大 5 MB。类型根据文件内容判断，而不是根据文件名；下载总是以附件形式进行，
所以上传的文件永远不会作为本站的页面运行。

![上传文档：文件进 S3，记录进 MySQL](docs/diagrams/11-upload.zh.svg)

> **速查 — 文档**
> - 🌐 **页面：** https://staging.localhost/documents · **文件：** `docker exec applab-minio mc ls --recursive local/app-staging-media`
> - 🔎 **记录：** `docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM documents"'`
> - ✅ **记住：** 文件先进存储桶，记录再进 MySQL。每个环境一把密钥，由 `storage:staging` 证明。详见[第 11 课](docs/local/TUTORIAL.zh.md#第-11-课--s3-中的文件每个环境一个存储桶)。

## 目录结构

```
devops-lab/
├── compose.yml          包含 GitLab、Runner、MinIO 和共享的 MySQL
├── .env                 存储实验环境的密码及管理员令牌（自动生成，仅限本地使用）
├── secrets/             存放实验虚拟机（VM）的 SSH 密钥、Runner 令牌及网关的证书颁发机构
├── bootstrap.py         GitLab 一次性初始化脚本：用于创建组、项目、令牌及配置 CI/CD 变量
├── status.py            用于在终端查看流水线（pipeline）及作业（job）日志
├── autoscale.py         根据网关看到的负载，增减实验室 front 和 back 的副本
├── loadtest.py          经由网关向实验室站点发送大量请求
├── images/vm-template/  “虚拟机模板”——Terraform 据此创建服务器
├── docs/local/          这个实验环境的指南，在你的 PC 上
├── docs/cloud/            vSphere 的指南：先是公司的 GitLab，再是实验环境的站点
├── patches/             vSphere 的不同之处，以补丁文件的形式保存
└── repos/
    ├── back/            演示用 API（PHP）      → app-lab/back
    ├── front/           演示用站点（Node）    → app-lab/front
    ├── deploy/          仅用于部署             → app-lab/deploy
    ├── updates/         更新机器人             → app-lab/updates
    ├── deploy-cloud/    同上，用于 vSphere     → 公司 GitLab 的 app-lab/deploy
    └── docker-compose.yml  开发环境：直接从这些文件夹运行 front 和 back（docs/local/DEV.zh.md）
```

## 启动与停止

GitLab 运行时约占用 2.5 至 3 GB 内存，因此在不使用时，请停止实验环境。每条命令会保留或删除什么，请看[实验环境的引擎](docs/local/COMPOSE.zh.md)。

```powershell
docker compose up -d      # 启动（GitLab 启动后需 3 到 5 分钟才能正常响应）
docker compose stop       # 停止 GitLab、Runner、MinIO 和 MySQL；数据不会丢失
```

`docker compose` 只认识 `compose.yml` 里的四个容器。网关、实验虚拟机、预发布环境和实验室站点是流水线创建的，所以任何 `docker compose` 命令都不会停止或启动它们（[哪个容器由谁创建](docs/local/COMPOSE.zh.md#第-9-步--composeyml-不启动的东西)）。Docker 启动时容器会怎样，由它的重启策略决定：

| 容器 | 重启策略 | Docker 启动时 |
| --- | --- | --- |
| `applab-mysql`、`applab-minio`、`app-gateway`、`app-demo-vm`、`app-staging-*`、`app-prod-demo-*` | `unless-stopped` | 自动回来，除非你用 `docker stop` 停止过它们 |
| `applab-gitlab`、`applab-runner` | `no` | 等你执行 `docker compose up -d` |

back 需要共享的 MySQL 和 MinIO：这两者停止期间，读取数据库或文件的页面会出错。

### 今晚全部停止，明天再启动

如果 `autoscale.py` 和 `loadtest.py` 正在运行，先停止它们（在各自的终端里按 Ctrl+C）。然后任选一种方式。

**简单的方式：退出 Docker。** 从时钟旁边的图标退出 Docker Desktop，或者直接关机：Docker 会干净地停止每个容器。明天启动 Docker Desktop，所有 `unless-stopped` 的容器都会自动回来。然后在本目录中启动 GitLab 和 Runner：

```powershell
docker compose up -d      # GitLab 在 3 到 5 分钟后才响应
```

**不退出 Docker。** 用 `docker stop` 停止的容器会一直停着，即使 Docker 重新启动也一样，所以停止之前先记下正在运行的容器。这份列表也包括自动扩缩容程序添加的每个副本：

```powershell
docker ps --format '{{.Names}}' | Set-Content $HOME\applab-running.txt   # 现在运行的容器名称
docker stop -t 60 (Get-Content $HOME\applab-running.txt)                 # 每个容器有 60 秒干净地停止
```

明天先启动 back 需要的两个容器，再启动列表中的其余容器：

```powershell
docker start applab-mysql applab-minio
docker start (Get-Content $HOME\applab-running.txt)
```

其余容器的顺序无关紧要：即使站点还没启动，网关也能启动（`init-addr none`），每个站点响应后，状态页上的那一行就会变绿。

**无论哪种方式，都检查一下。** 第一条命令列出没有回来的实验环境容器（名称都以 `app` 开头）：用 `docker start <名称>` 启动它们。第二条命令在 GitLab 恢复后才会响应。

```powershell
docker ps -a --filter 'name=^app' --filter status=exited --format '{{.Names}}'
python status.py
```

## 流程链及查看位置

![完整的交付链](docs/diagrams/00-whole-chain.zh.svg)

1. **向 `repos/back` 或 `repos/front` 的 `dev` 分支推送代码**。流水线（Pipeline）执行顺序为：`lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`。

   📍 App Lab › *仓库* › Build › Pipelines
2. **`image:build`** 阶段会构建根目录下的 `Dockerfile`，为镜像打上 `sha-<commit>` 标签，并将其推送到镜像仓库（Registry）
（可在项目中的“部署” > “容器镜像仓库”下查看）。

   📍 App Lab › *仓库* › Deploy › Container registry
3. **`image:scan`** 阶段在这个镜像里查找已知的漏洞。一个严重的、已有修复的漏洞会让作业变红，预发布环境就不会变化：[知道你交付的是什么](docs/local/UPDATES.zh.md)。
4. **`staging:bump`** 阶段通过 GitLab API 将该标签写入 `deploy` 仓库的 `staging.yml` 文件中。查看 `deploy` 仓库的提交记录，
你会发现它们是由 `pipeline-bot` 机器人账号提交的。

   📍 App Lab › deploy › Code › Commits
5. **该提交会触发 `deploy` 流水线**：`validate` → `prepare`（等待相关镜像就绪）→ `gateway:apply`（让网关与仓库保持一致）→ `storage:staging`（预发布环境的存储桶和数据库，各有自己的用户）→ `deploy:staging`
（执行 `docker compose pull` 和 `up`）→ `e2e:staging`（经由网关进行冒烟测试，可在流水线的“测试”选项卡中查看结果）。
如果在检查运行之前，较新的流水线已经替换了这一对版本，`e2e:staging` 会以橙色警告结束，而不是失败：请阅读较新那条流水线的检查结果。

   📍 App Lab › deploy › Build › Pipelines › *#编号*（以及它的 Tests 标签页）
6. **生产环境部署等待您的确认**。在同一流水线中，`prod` 列包含 `demo:lancer` 任务。点击“▶”图标，系统会自动执行三个作业：`demo:infra`（使用 Terraform）、`demo:socle`（使用 Ansible 准备虚拟机）以及 `demo:deployer`（使用 Ansible 部署版本并进行验证）。

   📍 App Lab › deploy › Build › Pipelines › *#编号*，`prod` 列

📍 **App Lab › deploy › Build › Pipelines › #49**

![deploy 流水线：左边是预发布，右边是生产](docs/img/09-deploy-pipeline.png)

> **速查 — 流程链**
> - ⌨️ **在终端中跟踪：** `python status.py --wait`
> - 🔎 **预发布环境运行什么：** `repos/deploy` 的 `staging.yml` · **实验室运行什么：** `clients/<lab>/instance.yml` 中的 `release:`，然后看 `releases/<x.y.z>.yml`
> - ✅ **记住：** 直到预发布环境的一切都是自动的；生产环境要等人点击 `demo:lancer` 的 ▸

### 流程链中的数据库

- **在后端（back）流水线中**，`image:build` 阶段会在新镜像旁启动一个临时 MySQL 实例，利用该镜像执行数据库迁移（migrations），记录相关信息，随后才会将镜像推送到仓库。单元测试（`test:unit`）阶段则无需依赖数据库。
- **在预发布（staging）环境**：`deploy:staging` 在一个临时容器中用新版后端镜像对预发布环境的数据库（共享 MySQL 上的 `app_staging`）执行迁移（migrations）——此时旧版本仍在继续提供服务；随后，系统会启动新版本，并通过 `health?db=1` 接口对其进行健康检查。
- **在生产（production）环境**：`demo:deployer` 对 `app_demo` 执行同样的流程；此外，若存在待执行的迁移任务，它会先进行备份：在一个临时的 MySQL 客户端容器中，以实验室自己的用户运行 `mysqldump`，将文件保存至实验环境虚拟机（lab VM）上的 `/opt/app/backups/pre-migrate-<release>-<date>.sql.gz`。
- **数据库模式（schema）变更**：即在 `repos/back/migrations/` 目录下新增一个 SQL 文件。`bin/migrate.php` 会按文件名顺序执行这些迁移，并将记录存入 `schema_migrations` 数据表中。一旦迁移被合并，便不可再进行修改。

![一个迁移文件，在每个环境中各执行一次](docs/diagrams/09-migration.zh.svg)

生产环境的运行版本并非由点击操作决定，而是由 Git 仓库中的配置定义：`clients/demo/instance.yml` 指定了当前发布的版本，而 `releases/<x.y.z>.yml` 则列出了该版本所对应的前端（front）和后端（back）镜像标签。

## 练习

请按顺序完成以下练习；每一项都旨在展示一个核心概念。

1. **变更 → 预发布环境（Staging）。** 修改 `repos/front/lib/render.js` 中的部分文本。在 `dev` 分支提交并推送（push），观察随之触发的两个流水线（先是 front，随后是 deploy）。刷新 https://staging.localhost ：你会发现前端版本已更新，而生产环境保持不变。
2. **测试失败（红灯）会阻断后续流程。** 在 `repos/back/tests/run.php` 中人为制造一个测试失败，并推送到 `dev` 分支。此时 `test:unit` 阶段会显示失败（红灯），系统不会构建任何镜像，预发布环境也将维持旧版本。修复该问题后再次推送。
3. **发布 → 生产环境（Production）。** 在 `repos/deploy` 中创建 `releases/1.2.0.yml`，填入 `staging.yml` 中所列的两个镜像标签；同时将 `clients/demo/instance.yml` 中的 `release` 字段设置为 `1.2.0`。在分支上提交更改，发起合并请求（Merge Request），并完成合并（合并请求的流水线及其作业 `validate` 变绿之后，**Merge** 按钮才可用）。随后，在 `main` 分支的流水线中点击 `demo:lancer`。此时访问 https://demo.localhost ，即可看到新版本。
4. **执行前先预览（Plan）。** 在 `demo:lancer` 任务中，选择“带变量运行（Run job with variables）”并设置 `PLAN_SEULEMENT=1`。此时 `demo:infra` 将仅输出 Terraform 的执行计划（Plan）而不进行实际应用；`socle` 和 `deployer` 阶段也不会执行任何操作。要真正应用，请在 `main` 上开一条新的流水线（**Build › Pipelines › New pipeline**），并在那里点击 `demo:lancer`：在同一条流水线里，已经通过或失败的作业不会再次运行。
5. **回滚（Roll back）。** 将 `instance.yml` 中的 `release` 重新设置为 `1.0.0`，合并更改，并点击 `demo:lancer`。由于旧镜像仍存在于镜像仓库中，系统无需重新构建任何内容。
6. **Terraform 对虚拟机（VM）的保护机制。** 用一个新名称构建虚拟机模板：`docker build -t applab/vm-template:24.04-r2 --label rev=2 images/vm-template`。把 `instance.yml` 中的 `vm_template` 改成这个名称，合并更改，并点击 `demo:lancer`。该计划旨在替换虚拟机（VM），因此 `demo:infra` 任务会显示为红色（失败）。要接受此替换操作，请开一条新的流水线，在那里带上 `PROD_REPLACE_VM=1` 运行 `demo:lancer`：新的虚拟机会接替旧的，仍位于网关的同一个端口之后。
7. **添加第二个实验环境（lab）。** 将 `clients/demo` 复制为 `clients/acme`（需配置不同的值，如 `ssh_port: 2224`、`host: acme.localhost`，以及不同的存储桶/bucket）；在 `.gitlab-ci.yml` 文件的 `stages` 中添加 `prod:acme`，并增加第二个包含 `lab: acme` 的 `include` 配置。如果配置有遗漏或重复，`validate` 任务会提示你；`gateway:apply` 会添加两条路由，并签发一张包含新名称的新证书。
8. **第二次执行时，Ansible 不会做出任何变更。** 运行两次 `demo:lancer`，并对比 `demo:socle` 任务的 `PLAY RECAP` 输出行：第二次运行时，`changed=0`。
9. **数据库模式（schema）变更：从本地开发环境到生产环境。** 在 `repos/back` 中添加 `migrations/003_add_visit_source.sql` 文件（内容为 `ALTER TABLE visits ADD COLUMN source VARCHAR(50) NULL;`），在 `dev` 分支提交并推送。观察 `image:build` 任务在临时数据库中应用全部三项迁移（migration），随后 `deploy:staging` 任务在预发布环境（staging）中应用新的迁移。接着发布一个新版本并点击 `demo:lancer`：`demo:deployer` 的日志会显示执行了备份操作，随后显示 `applied 003_add_visit_source`。
10. **迁移失败会终止部署流程。** 推送一个包含 SQL 错误的迁移脚本。`image:build` 任务会显示为红色，因此不会推送任何镜像，预发布环境（staging）也不会收到该变更：流水线（pipeline）在变更触及任何服务器之前就拦截了错误。
11. **恢复备份。** 在实验环境（lab）的虚拟机上，查看 `/opt/app/backups/` 目录下的文件列表，然后将其中一个备份导入数据库：
`sudo zcat <file> | sudo docker exec -i applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_demo'`
（请在 `/opt/app` 目录下执行此命令；虚拟机调用的是本机的 Docker，所以能访问共享的 MySQL）。
12. **移动网关的一扇门。** 把 `instance.yml` 中的 `ssh_port` 改成 `2223` 并合并。`gateway:apply` 会替换网关容器，因为容器发布的端口在创建时就固定了。虚拟机不受影响：`ssh -p 2223` 连到的还是同一台服务器。之后请改回 `2222`。
13. **观察网关的工作。** 保持 http://localhost:8404 打开，执行 `docker stop app-staging-front-1`：几秒内 `staging` 一行变红，https://staging.localhost 返回 503，而 https://demo.localhost 仍然正常。`docker start app-staging-front-1` 即可恢复。
14. **每个环境都有自己的存储桶。** 在 https://staging.localhost/documents 上传一个文件，然后列出存储桶：`docker exec applab-minio mc ls --recursive local/app-staging-media`（这个 MinIO 版本没有网页控制台，`mc` 是它在容器里的命令行工具）：文件位于 `documents/` 下，而 `local/app-demo-media` 中没有它。`docker exec applab-minio mc admin user list local` 显示每个环境都有自己的用户和策略。作业 `storage:staging` 最后会证明这一点：staging 的密钥可以列出自己的存储桶（200），访问实验室的存储桶则被拒绝（403）。
15. **消失的文件。** 用 `docker exec applab-minio mc rm local/app-staging-media/documents/<文件名>` 删除某个文档的对象（文件名来自 `mc ls`），然后在网站上点击 **Download**：网站会说明文件已不在存储中，而不是发送一个空文件。

**每个练习在哪里观察**，以及[教程](docs/local/TUTORIAL.zh.md)中讲解它的那一课：

| # | 📍 在这里观察 | 课 |
| --- | --- | --- |
| 1 | App Lab › front › Build › Pipelines，然后 App Lab › deploy › Build › Pipelines；https://staging.localhost | 1–4 |
| 2 | App Lab › back › Build › Pipelines：`test:unit` 变红，其余保持灰色 | 2 |
| 3 | App Lab › deploy › Code › Merge requests，然后点击 `demo:lancer` 的 ▸；https://demo.localhost | 5 |
| 4 | 点击 `demo:lancer` 的名称 › Variables，然后看 `demo:infra` 的日志 | 5、6 |
| 5 | `demo:lancer` 的 ▸；https://demo.localhost | 5 |
| 6 | `demo:infra` 的日志：`2 to add, 2 to destroy` | 6 |
| 7 | `validate` 和 `gateway:apply` 的日志 | 10 |
| 8 | `demo:socle` 的 `PLAY RECAP` 那一行 | 7 |
| 9 | `image:build`、`deploy:staging`、`demo:deployer` 的日志 | 9 |
| 10 | `image:build` 的日志（红色） | 9 |
| 11 | `ssh … -p 2222 deploy@127.0.0.1`，然后看 `/opt/app/backups/` | 7、9 |
| 12 | `gateway:apply` 的日志；`ssh -p 2223 …` | 10 |
| 13 | http://localhost:8404 | 10 |
| 14 | `docker exec applab-minio mc ls --recursive local/app-staging-media`；`storage:staging` 的日志 | 11 |
| 15 | https://staging.localhost/documents | 11 |

## 通过终端操作

每条命令及其真实输出，都在[在终端里查看流水线](docs/local/STATUS.zh.md)中有讲解。

```powershell
python status.py                               # 查看最新的流水线及其任务
python status.py --wait                        # 同上，但会持续运行直到所有任务结束
python status.py --log deploy demo:infra       # 查看任务日志的末尾部分
python status.py --play deploy demo:lancer     # 相当于点击 ▸ 按钮
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
python autoscale.py --once                     # 实验室的负载以及它想要的副本数；不做任何改动
python autoscale.py                            # 为 demo 实验室增减副本，直到按 Ctrl+C
python loadtest.py --workers 4 --seconds 60    # 向 https://demo.localhost/documents 施加负载（在另一个终端中）
```

`autoscale.py` 和 `loadtest.py` 在[扩缩容](docs/local/SCALING.zh.md)中讲解，而且各有自己的指南：[自动扩缩容程序](docs/local/AUTOSCALE.zh.md)和[负载测试](docs/local/LOADTEST.zh.md)。

从 `repos/*` 目录推送代码时，Git 首次会要求登录：用户名为 `root`，密码可在 `.env` 文件中找到。

## 与实际项目的区别

| 实际项目 | 本实验环境 |
| --- | --- |
| 四台机器上分别运行四个 Runner（`back-runner`、`front-runner`、`staging-runner`、`deploy-runner`） | 本机运行一个 Runner，该 Runner 具备上述四个标签 |
| Staging（预发布）环境运行在测试虚拟机（VM）上 | Staging 环境以容器形式运行在本机上 |
| Terraform 在虚拟化平台上创建虚拟机，并在云服务商处创建存储桶（Bucket） | Terraform 创建一个模拟服务器行为的容器，并在 MinIO 中创建存储桶 |
| 每个实验虚拟机都有独立的 Docker 引擎 | 实验虚拟机调用本机的 Docker 引擎（共享 Docker socket） |
| 使用迁移框架进行数据库迁移，包含定时任务，以及存储真实数据的数据库 | 使用自制的迁移工具（`bin/migrate.php`），仅包含一张表，无 cron 任务 |
| 托管的数据库服务，每个环境一个数据库和一个用户 | 本机上的一个 MySQL 容器（`applab-mysql`），每个环境一个由 Terraform 创建的数据库和用户，经由私有网络 `app-db` 访问 |
| 由编排系统（Kubernetes、云服务商）增减站点的副本 | `autoscale.py` 读取网关的计数，在实验虚拟机上运行 `docker compose --scale` |
| 每日加密备份会从虚拟机中导出 | 仅在迁移前进行备份，且备份文件保存在实验虚拟机内 |
| 服务器前有防火墙，使用公共 DNS 域名和公共机构签发的证书 | 用一个 HAProxy 容器充当网关，名称以 `.localhost` 结尾，证书颁发机构专为实验环境创建 |
| 文件存放在云端 S3 服务商，每个环境一个访问密钥 | 本机上的 MinIO，每个环境一个由 Terraform 创建的用户和策略，经由私有网络 `app-s3` 访问 |
| 监控、告警、日志收集 | 无上述功能 |
| 生产环境设有受保护的 Runner 和运行环境 | 变量虽受保护，但存在一个拥有所有权限的用户（`root`） |

关于这台电脑，有两点需要了解：

- 在 Windows 上调用 GitLab 的脚本必须使用 `127.0.0.1`，而不能使用 `localhost`：如果使用 `localhost`，系统会尝试通过 IPv6 连接，导致程序卡住约一分钟，随后才会回退到其他连接方式。浏览器和 Git 不受此问题影响。
- `minio/minio` 镜像已不再发布于 Docker Hub，因此本实验环境改用 Bitnami 提供的归档版本（`bitnamilegacy/minio`）。由于该镜像没有更新的标签，此处将其固定为 `latest` 版本。这种做法仅适用于实验环境，不建议在实际生产环境中使用。

## 从零开始重建

```powershell
docker compose down -v                         # 删除 GitLab、镜像仓库 (registry)、MinIO、共享的 MySQL 及其数据
docker rm -f app-staging-front-1 app-staging-back-1 app-demo-vm app-gateway
docker rm -f $(docker ps -aq --filter name=app-prod-demo-)   # 实验室 front 和 back 的每个副本
docker volume rm app-gateway-conf; docker network rm app-edge  # 网关的配置及其网络
```

随后执行：运行 `docker compose up -d gitlab minio mysql`（共享的 MySQL `applab-mysql` 属于 `compose.yml`，所以直接运行 `docker compose up -d` 也会启动它），等待 http://localhost:8929 可正常访问；使用 `gitlab-rails runner` 创建管理员令牌（即 `.env` 文件中的 `LAB_ROOT_TOKEN`）；删除 `secrets/runner_token` 文件；运行 `python bootstrap.py`；使用新生成的 `secrets/runner_token` 注册 Runner；构建 `images/vm-template`；最后重新推送这三个仓库。具体命令见[搭建 GitLab](docs/local/BOOTSTRAP.zh.md)第 2 步。
