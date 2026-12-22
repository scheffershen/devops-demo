# deploy 仓库：导览

[English](DEPLOY.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

实验环境有三个仓库。`back` 和 `front` 存放应用代码并构建镜像。第三个仓库 `repos/deploy`（项目 `app-lab/deploy`）**完全没有应用代码**。它的 38 个文件说明**哪些版本在哪里运行**，以及它们**如何**到达那里。本指南是这个仓库的地图：每个文件夹、你要编辑的文件、你只需阅读的文件，以及日常任务，例如发布一个版本、回滚、新增一个实验室。你不需要 Terraform 或 Ansible 的基础。

| 文件夹或文件 | 存放什么 | 谁来修改 |
| --- | --- | --- |
| `staging.yml` | 预发布环境运行的那一对镜像（front + back） | 流水线机器人，每次推送到 `dev` 之后 |
| `releases/` | 每个发布版本一个文件：一对在预发布环境验证过、已冻结的镜像 | 你，在发布时 |
| `clients/<lab>/instance.yml` | 关于一个实验室的一切：它的发布版本、名字、端口、存储桶、副本数 | 你 |
| `compose/` | 预发布环境和实验室的容器如何运行 | 很少 |
| `terraform/` | 基础设施：实验室的“虚拟机”，以及每个环境的 S3 存储和数据库 | 很少 |
| `ansible/` | 在实验室虚拟机上做的事：准备它、部署一个发布版本 | 很少 |
| `scripts/` | 作业运行的 shell 脚本 | 很少 |
| `.gitlab-ci.yml`、`ci/labo.yml` | 流水线（[流水线指南](GITLAB-CI.zh.md)第 5 步和第 6 步） | 很少 |

![三种文件决定什么在哪里运行](../diagrams/deploy-01-what-runs-where.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（绿色：文件或正在运行的东西，紫色：deploy 作业，蓝色：back/front 流水线，黄色：你，红色：失败）。截图展示 GitLab 中的同样内容：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 10 步和第 11 步汇总全部内容。教程的第 4 到 7 课从 GitLab 的角度展示了同样的内容。

---

## 第 1 步 — 为什么要一个什么都不构建的仓库？

两个原因，都和信任有关。

1. **构建和部署是分开的。** `back` 和 `front` 证明一个镜像能用（[流水线指南](GITLAB-CI.zh.md)第 3 步和第 4 步）。这个仓库决定这个镜像在哪里运行。两者之间唯一的联系，是对 `staging.yml` 的一行提交。
2. **每一次部署都是一次提交。** 想知道某个实验室上周二运行的是什么，就读这里的 `git log`。想修改生产环境，就修改这里的一个文件，让人审阅，然后点击一个按钮。没有人在服务器上敲命令。

所以这个仓库主要是**描述期望状态的文件**（版本、名字、端口），加上让现实与它们一致的工具。

> **速查 — 第 1 步**
> - 🧱 **back / front**：构建并测试镜像 · 🚚 **deploy**：说明哪个镜像在哪里运行
> - 📜 **历史**：这个仓库的 `git log` = 每一次部署的历史
> - ✅ **记住**：修改生产环境靠修改文件，绝不在服务器上手动操作

---

## 第 2 步 — 地图

```
repos/deploy/
├── staging.yml                  预发布环境运行的那一对（由机器人写入）
├── releases/
│   ├── 1.0.0.yml                一对已冻结的镜像
│   └── 1.1.0.yml                一对已冻结的镜像
├── clients/
│   └── demo/instance.yml        实验室 "demo"：它的发布版本、主机名、SSH 端口、存储桶、副本数
├── compose/
│   ├── staging/compose.yml      预发布环境的容器
│   └── prod/compose.yml         一个实验室的容器（会被复制到它的虚拟机上）
├── terraform/
│   ├── modules/storage/         一个存储桶 + 一个用户 + 一条策略（共用）
│   ├── modules/database/        一个数据库 + 一个用户 + 一条授权（共用）
│   ├── staging/                 预发布环境的存储和数据库
│   └── instances/labo/          一个实验室的虚拟机、存储和数据库
├── ansible/
│   ├── ansible.cfg              Ansible 的设置
│   ├── socle.yml                准备一台实验室虚拟机
│   ├── deployer.yml             在实验室虚拟机上部署一个发布版本
│   └── templates/env.j2         实验室的 .env 文件，每次部署时填写
├── scripts/                     每个作业一个脚本，外加 lib.sh（共用的辅助函数）
├── ci/labo.yml                  一个实验室的生产作业
├── .gitlab-ci.yml               流水线
├── .gitignore                   作业创建的文件，永远不提交
├── .gitattributes               所有文件都使用 LF 换行符
└── README.md、README-zh.md      这个仓库的一页纸总结
```

底部的两个小文件比看起来更重要：

- `.gitignore` 列出了作业运行时**创建**的文件：`tags.env`、`lancer.env`、`inventory.ini`、`e2e-results/`、`.terraform/`、`tfplan`、`plan.json`、`.docker-config/`。它们绝不能出现在提交中。
- `.gitattributes` 写着 `* text=auto eol=lf`：每个文本文件都以 Linux 换行符保存。脚本运行在 Linux 容器中，Windows 换行符（`\r\n`）会让 shell 脚本出错。

> **速查 — 第 2 步**
> - ✏️ **你编辑：**`releases/`、`clients/`；机器人编辑 `staging.yml`
> - 🛠️ **机械部分：**`compose/`、`terraform/`、`ansible/`、`scripts/`、流水线
> - ✅ **记住：**`.gitattributes` 保持 LF 换行符：`\r\n` 会弄坏脚本

---

## 第 3 步 — 三种版本文件

### `staging.yml`：预发布环境运行什么

```yaml
# Pair of versions deployed on staging (https://staging.localhost, through the gateway).
# Written by the `staging:bump` jobs of back and front (commits by the pipeline bot). Never `latest`.
front: sha-206e9b28
back: sha-4627c4cb
```

- 两行，两个**镜像标签**。`sha-206e9b28` 是由提交 `206e9b28` 构建的 front 镜像。
- 你不需要编辑它：`back` 和 `front` 的作业 `staging:bump` 会通过 GitLab API 修改它。这些提交名为 `chore(staging): …`，由机器人 `pipeline-bot` 完成。
- 这个文件在 `main` 上的每次修改都会启动 deploy 流水线，把这一对镜像部署到预发布环境。
- 机器人只替换 `front:` 和 `back:` 这两行，所以它们上方的注释会保持原样。

机器人的一次提交在 GitLab 中的样子：整个改动只是 `staging.yml` 中的一行。

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![pipeline-bot 的一次提交：staging.yml 中的一行](../img/08-bump-commit.png)

### `releases/<版本>.yml`：一对冻结的镜像

```yaml
# Release 1.1.0: documents (a title and a file, stored in the database and in the lab's own S3 bucket).
# The pair validated together on staging by deploy pipeline 48. A release never changes once written.
front: sha-206e9b28
back: sha-4627c4cb
```

**发布版本**（release）就是一对在预发布环境通过了检查、并被命名的镜像。它一旦写好就**永不修改**：如果 `1.1.0` 下个月指的是别的东西，就没有人能相信“实验室运行的是 1.1.0”这句话了。要发布新东西，就写 `1.2.0`。

### `clients/<lab>/instance.yml`：一个实验室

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

| 键 | 含义 |
| --- | --- |
| `name` | 实验室网站上显示的名字（`BRAND_NAME`） |
| `release` | 实验室运行哪个 `releases/<release>.yml`。**发布时你要改的就是这一行** |
| `vm_template` | 实验室“虚拟机”所用的镜像（在 `devops-lab/images/vm-template` 中构建一次） |
| `ssh_port` | **网关**上通向这台虚拟机 SSH 服务的端口 |
| `host` | 实验室的公开名字：https://demo.localhost |
| `bucket` | 实验室的 S3 存储桶 |
| `replicas` | 可选。一次部署启动多少个 front 副本和 back 副本（没有时为 1） |
| `max_replicas` | 可选。负载高时 `devops-lab/autoscale.py` 最多可以运行多少个副本（没有时等于 `replicas`） |

实验室的数据库不需要键：它的名字总是 `app_<lab>`（`-` 变成 `_`），它的用户名也一样。[扩缩容指南](SCALING.zh.md)讲解副本和 `autoscale.py`。

这三种文件都**只使用扁平的 `key: value` 行**：没有嵌套，没有列表。脚本用 `sed`（`scripts/lib.sh` 中的 `yaml_get`）读取它们，而不是用 YAML 库，所以嵌套的值是找不到的。

`validate` 在每次推送时检查这些文件：标签必须是 `sha-` 加 8 个十六进制字符，或者 `vX.Y.Z`，绝不能是 `latest`；实验室的发布版本必须有对应的文件；两个实验室不能共用同一个主机名、端口或存储桶；并且 `1 <= replicas <= max_replicas <= 8`（网关为每个网站留了 8 个位置）。

> **速查 — 第 3 步**
> - 🔁 **staging.yml**：由机器人写入，每次修改都会部署
> - 🧊 **releases/X.yml**：一对验证过的镜像，永久冻结
> - 🏷️ **instance.yml**：发布到实验室时，你要改的是 `release:` 这一行
> - ✅ **记住**：只用扁平的 `key: value` 行：脚本用 `sed` 读取它们

---

## 第 4 步 — 两种部署方式

![预发布环境和实验室用两种不同的方式部署](../diagrams/deploy-02-two-ways.zh.svg)

预发布环境和实验室获得版本的方式不同：

| | 预发布环境 | 实验室 |
| --- | --- | --- |
| 什么时候 | `staging.yml` 在 `main` 上每次修改时，自动进行 | 当有人点击 ▶ `<lab>:lancer` 时 |
| 在哪里 | 你电脑上 Docker 中的容器，项目名 `app-staging` | 从实验室“虚拟机” `app-<lab>-vm` 启动的容器 |
| 工具 | `docker compose`，由作业直接运行 | Terraform 创建虚拟机，然后 Ansible 通过 SSH 在上面操作 |
| 用到的文件 | `compose/staging/compose.yml`、`scripts/staging-deploy.sh` | `terraform/instances/labo`、`ansible/*.yml`、`compose/prod/compose.yml` |

为什么要两种方式？预发布环境是试验台：它必须快速跟上每一次修改。实验室代表一台**真实的客户服务器**：它只创建一次，之后像任何服务器一样从外部访问，并且只在有意为之时才修改。实验室这条路就是你在真实项目中会用到的那条。

> **速查 — 第 4 步**
> - ⚡ **预发布环境**：自动进行，由作业直接运行 `docker compose`
> - 🖥️ **实验室**：点击后进行，先 Terraform（服务器），再通过 SSH 用 Ansible（上面运行什么）
> - ✅ **记住**：实验室这条路就是“真实服务器”的路

---

## 第 5 步 — 预发布环境这条路：`compose/staging` 和 `staging-deploy.sh`

### Compose 文件

`compose/staging/compose.yml` 描述了两个服务，就像 `devops-lab/compose.yml` 描述工具那样（[compose 指南](COMPOSE.zh.md)）：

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

和工具的 Compose 文件相比，新的地方有：

- `${BACK_TAG:?BACK_TAG required}`：值来自作业的环境变量；如果缺少，Compose 会带着这条信息**拒绝启动**。任何东西都不会带着空标签或空密码运行。
- **这个文件里没有数据库。** 预发布环境的数据放在它这组容器之外，就像在云服务商那里一样：它的数据库 `app_staging`（用户 `app_staging`）在共享的 MySQL `applab-mysql` 上，它的存储桶在 MinIO 中。作业 `storage:staging` 创建这两者（第 7 步）；`DB_NAME` 和 `DB_PASSWORD` 来自 `staging-deploy.sh`。
- 四个网络：`internal`（front 和 back 之间通信），`edge` = `app-edge`（网关用名字 `app-staging-front` 访问 front），`s3` = `app-s3`（back 通过 `s3:9000` 访问 MinIO），`db` = `app-db`（back 通过 `mysql:3306` 访问共享的 MySQL）。后三个是 `external` 的：它们属于网关、存储和数据库，不属于预发布环境。
- 完全没有 `ports:`。预发布环境的任何东西都没有发布到你的电脑上：唯一的入口是网关。

![预发布环境的网络：网关是唯一的入口](../diagrams/deploy-04-staging-networks.zh.svg)

### 脚本：`scripts/staging-deploy.sh`

作业 `deploy:staging` 先检查网络 `app-edge`、`app-s3` 和 `app-db` 是否存在，然后执行四个步骤，每一步在日志中都有一个标题（`===== 1/4 pull =====`……）：

1. **pull**：用只读钥匙登录镜像仓库，下载这一对镜像。
2. **迁移**：在**新 back 镜像的一个临时容器**中运行迁移，而旧容器仍在为网站服务。不需要启动数据库：共享的 MySQL 一直在运行。如果某个迁移失败，作业就停在这里，预发布环境保持当前版本。
3. **启动**：`docker compose up -d --remove-orphans`。只有镜像或设置变化了的容器才会被重新创建。
4. **检查**：像访客一样通过网关请求 `https://staging.localhost/versions`，直到它显示新的那一对（最多 60 秒）；然后问 back 是否能访问它的数据库和存储桶。

之后 `e2e:staging` 进行它的检查，预发布环境就完成了。

![deploy:staging 的四个带标题的步骤](../diagrams/deploy-05-staging-steps.zh.svg)

这四个标题在作业日志中的样子。

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![deploy:staging 的日志：每一步一个标题](../img/10-deploy-staging-log.png)

> **速查 — 第 5 步**
> - 🧩 **`${X:?message}`**：缺少值时 Compose 会停下来，而不是启动一组有问题的容器
> - 🔒 **没有 `ports:`**：预发布环境只能通过网关访问
> - 🪜 **4 步**：拉取 → 在临时容器中迁移 → 启动有变化的部分 → 像访客一样检查
> - ✅ **记住**：迁移失败时，预发布环境保持当前版本

---

## 第 6 步 — 实验室这条路：先 Terraform，再 Ansible

### `terraform/instances/labo`：服务器、它的存储和它的数据库

**Terraform** 读取描述基础设施的文件（`.tf` 文件），把它们和现实对比，给出差异的**计划（plan）**，然后应用它。对于一个实验室，`main.tf` 描述了三样东西：

- `docker_container "vm"`：实验室的“虚拟机”，名为 `app-<lab>-vm`，由 `vm_template` 创建。和真实服务器一样，`deploy` 用户的 SSH 公钥在第一次启动时注入，而且**不发布任何端口**：虚拟机只在网关的网络上。（实验环境的捷径：这台虚拟机通过套接字使用你电脑上的 Docker，而不是运行自己的 Docker。）
- `module "storage"`：实验室的存储桶、用户和策略，来自共用的模块（第 7 步）。
- `module "database"`：实验室在共享 MySQL 上的数据库 `app_<lab>`、它的用户 `app_<lab>`，以及只允许这个用户使用这个数据库的授权，来自另一个共用的模块（第 7 步）。
- `moved { … }`：存储桶以前是直接在这个文件里声明的。这一块告诉 Terraform，它就是同一个存储桶，只是现在放进了模块里；没有它，计划会删除这个存储桶再创建另一个。

**状态（state）**，也就是 Terraform 对它创建过的东西的记忆，保存在 GitLab 中，每个实验室一份：📍 **App Lab › deploy › Operate › Terraform states**。`scripts/prod-chaine.sh` 负责设置这一点，并且拒绝任何会**删除或替换**东西的计划，除非 `demo:lancer` 是带着 `PROD_REPLACE_VM=1` 启动的。带上 `PLAN_SEULEMENT=1` 时，它只显示计划然后停止（[发布一个实验室](PROD-CHAINE.zh.md)一步一步地讲解这个脚本）。

![Terraform：计划、检查、应用、记住](../diagrams/06-terraform.zh.svg)

📍 **App Lab › deploy › Operate › Terraform states**

![GitLab 中 Terraform 的状态：由 GitLab 保存的记忆](../img/18-terraform-states.png)

### `ansible/`：在服务器上做的事

**Ansible** 通过 SSH 连接一台服务器，执行写在**剧本**（playbook）中的一系列**任务（task）**。它连接 `127.0.0.1` 上实验室的 `ssh_port`（2222）：网关把它转发到虚拟机。

- `ansible.cfg`：设置。`host_key_checking = False`，因为实验室的虚拟机可以随时重建，它的主机密钥会变；注释提醒在真实服务器上要保持开启。
- `socle.yml`（“基础”）：每台实验室虚拟机在任何部署之前都需要的东西。它等待 SSH 可用，把软件包镜像源切换到 HTTPS，安装 Docker 和 Compose，创建 `/opt/app`。**运行两次，什么都不会改变**。
- `deployer.yml`：部署一个发布版本。读一读它的顺序；它是实验室这条路的核心：

| # | 任务 | 为什么 |
| --- | --- | --- |
| 1 | 把 `compose/prod/compose.yml` 复制到 `/opt/app/compose.yml` | 实验室运行的是仓库里的 Compose 文件，而不是一份手工修改过的副本 |
| 2 | 用 `templates/env.j2` 写入 `/opt/app/.env`（`no_log`） | 这个实验室和这个发布版本的标签、名字、副本数、存储桶、数据库和密码；`no_log` 让密码不出现在日志中 |
| 3 | 登录镜像仓库，拉取镜像 | 先下载：直到第 7 步，旧版本一直在为网站服务 |
| 4 | 问**新的** back 镜像有多少个待执行的迁移 | 决定是否需要备份 |
| 5 | 如果有待执行的迁移：把数据库备份到 `/opt/app/backups/pre-migrate-<release>-<time>.sql.gz` | 每次迁移都有退路 |
| 6 | 执行迁移 | |
| 7 | `docker compose up -d --remove-orphans` | 新版本启动，front 和 back 各 `replicas` 个副本 |
| 8 | 通过网关请求 `https://<host>/versions`，直到它显示这个发布版本的那一对 | 访客会做的检查 |
| 9 | 问 back 是否能访问它的数据库和存储桶 | |

这里没有“启动数据库”的任务：实验室的数据库在共享的 MySQL 上，它一直在运行。备份（第 5 个任务）在网络 `app-db` 上运行一个临时的 MySQL 客户端容器，用实验室自己的用户导出实验室的数据库；密码留在环境变量里（`MYSQL_PWD`），绝不出现在命令行上：

```
docker run --rm --network app-db -e MYSQL_PWD mysql:8.4.13 mysqldump --single-transaction --no-tablespaces \
  -h mysql -u app_<lab> app_<lab> | gzip > backups/pre-migrate-<release>-<time>.sql.gz
```

![deployer.yml：保证实验室安全的顺序](../diagrams/deploy-06-deployer-order.zh.svg)

`demo:deployer` 日志中的同样顺序：备份在迁移之前，启动在迁移之后。（这一次运行没有待执行的迁移，所以备份和迁移这两个任务显示 `skipping`。）

📍 **App Lab › deploy › Build › Jobs › demo:deployer**

![demo:deployer 的日志：备份、迁移、启动、检查](../img/17-deployer-log.png)

`templates/env.j2` 是一个**模板**：`{{ front_tag }}` 被交给 Ansible 的值替换，`{{ lookup('env', 'DB_PASSWORD') }}` 被作业环境中的值替换。密钥通过环境变量到达 Ansible，绝不出现在命令行上。它写出的文件里包括 `FRONT_REPLICAS` 和 `BACK_REPLICAS`（都等于实验室的 `replicas`）、`DB_NAME`（`app_<lab>`）和 `DB_PASSWORD`（变量 `PROD_<LAB>_DB_PASSWORD`）。

`compose/prod/compose.yml` 就是预发布环境的那个文件，有四处不同：没有 `name:`（项目名 `app-prod-<lab>` 来自 `.env`），`APP_ENV: production`，front 在 `app-edge` 上的别名是 `app-prod-<lab>-front`，以及 front 和 back 带有 `deploy: replicas: ${FRONT_REPLICAS:-1}` / `${BACK_REPLICAS:-1}`：多个副本可以并排运行，而且 front 的每个副本都带着这个别名，所以网关能找到所有副本（[扩缩容指南](SCALING.zh.md)）。

> **速查 — 第 6 步**
> - 🏗️ **Terraform**：计划 → 应用；状态保存在 GitLab 中，每个实验室一份；会删除东西的计划需要 `PROD_REPLACE_VM=1`
> - 🔧 **socle.yml**：准备虚拟机，可以放心地再次运行
> - 🚀 **deployer.yml**：复制、`.env`、拉取、**迁移前备份**、迁移、启动、检查
> - 🗄️ **数据库**：在共享的 MySQL 上，通过 `app-db` 用实验室自己的用户 `app_<lab>` 访问
> - ✅ **记住**：在“启动”之前，任何失败都不会改变实验室

---

## 第 7 步 — 存储、数据库和脚本

### `terraform/modules/storage`、`terraform/modules/database` 和 `terraform/staging`

**模块**（module）是在多个地方复用的一段 Terraform 代码。`modules/storage` 为一个环境创建一个**存储桶**、一个**用户**，以及一条**策略**，让这个用户能在这个存储桶中列出、读取、写入和删除，**除此之外什么都不能做**。在它旁边，`modules/database` 在共享的 MySQL `applab-mysql` 上创建一个**数据库**、一个**用户**和一条**授权**（grant），让这个用户对这个数据库拥有全部权限，**对其他任何数据库都没有权限**。预发布环境（`terraform/staging`，作业 `storage:staging`）和每个实验室（`terraform/instances/labo`，作业 `<lab>:infra`）都使用这两个模块，所以它们的搭建方式相同，谁也读不到别人的文件或数据。（Terraform 从流水线的作业中通过 `127.0.0.1:3307` 以 `root` 身份访问共享的 MySQL，使用变量 `MYSQL_ROOT_PASSWORD`。）

所以作业 `storage:staging` 搭建的是**预发布环境的数据存储**：它在 MinIO 中的存储桶、用户和策略，以及它在 MySQL 中的数据库、用户和授权。它甚至会证明隔离：预发布环境的密钥和用户在实验室的存储桶和数据库上必须被拒绝。

![存储模块和数据库模块，供预发布环境和每个实验室使用](../diagrams/deploy-07-storage-module.zh.svg)

作业日志末尾的证明（数据库这几行用的是网络 `app-db` 上的一个临时 MySQL 客户端容器）：

```
app-staging -> app-staging-media : 200 (allowed)
app_staging -> database app_staging : allowed
app-staging -> app-demo-media : 403 (refused)
app_staging -> database app_demo : refused
```

📍 **App Lab › deploy › Build › Jobs › storage:staging**

![storage:staging 的日志：隔离证明](../img/27-storage-log.png)

### `scripts/`

流水线的 YAML 说明*什么时候*；每个脚本说明*怎么做*。每个作业一个脚本：

| 脚本 | 作业 | 它做什么 |
| --- | --- | --- |
| `validate.sh` | `validate` | 不碰任何服务器，检查每个文件（第 3 步，以及网关配置；[它自己的指南](VALIDATE.zh.md)） |
| `staging-wait-images.sh` | `prepare` | 读取 `staging.yml`，等待两个镜像都存在，写入 `tags.env` |
| `gateway-render.sh` | （被其他脚本使用） | 根据 `STAGING_HOST` 和每个 `instance.yml` 打印网关的 HAProxy 配置（[它自己的指南](GATEWAY-RENDER.zh.md)） |
| `gateway-apply.sh` | `gateway:apply` | 网络、证书、配置、容器：让网关和仓库保持一致（[它自己的指南](GATEWAY-APPLY.zh.md)） |
| `storage-staging.sh` | `storage:staging` | 用 Terraform 处理预发布环境的存储桶和数据库，然后做隔离检查 |
| `staging-deploy.sh` | `deploy:staging` | 第 5 步 |
| `staging-e2e.sh` | `e2e:staging` | 从外部检查预发布环境，写出 JUnit 报告 |
| `lancer-mode.sh` | `<lab>:lancer` | 把这次启动的模式（`plan` 或 `appliquer`）写入 `lancer.env` |
| `prod-chaine.sh` | `<lab>:infra`、`:socle`、`:deployer` | 第 6 步：一个脚本，三个步骤（[它自己的指南](PROD-CHAINE.zh.md)） |
| `lib.sh` | （共用） | `yaml_get`、`title`、`registry_login`、`site_get`、`labs`、`db_name`、`db_status`，以及网关、存储和数据库的名字 |

> **速查 — 第 7 步**
> - 🪣 **modules/storage**：存储桶 + 用户 + 只限于这个存储桶的策略，供预发布环境和每个实验室使用
> - 🗄️ **modules/database**：数据库 + 用户 + 只限于这个数据库的授权，在共享的 MySQL 上
> - 📜 **scripts/**：每个作业一个；`lib.sh` 存放它们共用的部分
> - ✅ **记住：**`gateway-render.sh` 根据仓库生成网关配置：没有人手工编辑它

---

## 第 8 步 — 日常任务

### 把修改送到预发布环境

在这个仓库里什么都不用做。在 `back` 或 `front` 中推送到 `dev`：它们的流水线构建镜像，`staging:bump` 写入 `staging.yml`，deploy 流水线完成剩下的事。

### 发布到实验室：一个新的发布版本

只有当这一对镜像的 deploy 流水线全部变绿（包括 `e2e:staging`）之后：

1. 创建 `releases/1.2.0.yml`，内容是 `staging.yml` 中的那两行，再加一行注释说明它带来了什么。
2. 在 `clients/demo/instance.yml` 中，设置 `release: 1.2.0`。
3. 把两者一起提交到 `main`，推送，等待 `validate` … `e2e:staging` 全部变绿。
4. 在那条流水线上，点击 ▶ `demo:lancer`。如果你想在应用之前先看计划，就加上 `PLAN_SEULEMENT=1`；然后在 `main` 上开一条新的流水线（**Build ▸ Pipelines ▸ New pipeline**），在那里点击 ▶，不带这个变量。

![生产环境只通过发布和一次点击来改变](../diagrams/05-release.zh.svg)

📍 **App Lab › deploy › Build › Pipelines › #32**

![prod 列中 demo:lancer 的 ▶ 按钮](../img/13-pipeline-manual-button.png)

### 回滚实验室

把 `release:` 改回上一个发布版本（例如 `1.1.0`），提交，推送，点击 ▶ `demo:lancer`。镜像会回退；**数据库不会**：已经执行的迁移仍然保留。如果数据本身也必须回退，迁移前写下的那个文件在虚拟机的 `/opt/app/backups/` 中。

### 新增一个实验室

![新增一个实验室，五个步骤](../diagrams/deploy-03-add-a-lab.zh.svg)

1. 创建 `clients/<lab>/instance.yml`，写上六个键（如果实验室需要不止一个副本，再加上 `replicas` 和 `max_replicas`）。`host`、`ssh_port`（1024–65535）和 `bucket` 必须是新的。
2. 在 `.gitlab-ci.yml` 中，把阶段 `prod:<lab>` 加到 `stages:` 里，再加一个带 `lab: <lab>` 的 `ci/labo.yml` 的 `include`。`validate` 会拒绝没有 include 的实验室。
3. 在 📍 **App Lab › deploy › Settings › CI/CD › Variables** 中，添加 `PROD_<LAB>_DB_PASSWORD` 和 `PROD_<LAB>_S3_SECRET`（masked、protected；`<LAB>` 用大写，`-` 变成 `_`）。`bootstrap.py` 只为 `demo` 创建了它们；你也可以把你的实验室加到它的列表里。不需要 root 密码：实验室得到的是共享 MySQL 上的一个数据库，而不是它自己的 MySQL。
4. 推送到 `main`。`validate` 检查新文件，`gateway:apply` 加上这个实验室的两条路由：它的主机名和它的 SSH 端口。
5. 点击 ▶ `<lab>:lancer`：Terraform 创建虚拟机、存储桶和数据库，socle 准备虚拟机，然后部署发布版本。

### 让一个实验室运行更多副本

在实验室的 `instance.yml` 中设置 `replicas`（以及 `max_replicas`），推送到 `main`，点击 ▶ `<lab>:lancer`：部署会启动这么多个 front 副本和 back 副本，网关把访客分摊到它们上面。`devops-lab/autoscale.py` 可以在负载高时增加副本，最多到 `max_replicas`；下一次部署会把数量设回 `replicas`。[扩缩容指南](SCALING.zh.md)讲述完整的过程。

### 修改网关

不要手工修改。网关的配置由 `gateway-render.sh` 根据仓库生成，在 `main` 的每条流水线上都会执行。要修改一条路由，就修改 `instance.yml`（或者 `.gitlab-ci.yml` 中的 `STAGING_HOST`）。

> **速查 — 第 8 步**
> - ⚡ **预发布环境**：在 back 或 front 中推送到 `dev`；这里什么都不用做
> - 🚢 **发布：**`releases/X.yml` + `release: X` → 推送到 main → ▶ `demo:lancer`
> - ⏪ **回滚**：同样的步骤，用旧的发布版本；数据库保持迁移后的状态
> - ➕ **新实验室：**`instance.yml` + 阶段 + include + 2 个变量 → 推送 → ▶
> - 📈 **更多副本：**`instance.yml` 中的 `replicas` / `max_replicas` → 推送 → ▶
> - ✅ **记住**：只发布 `e2e:staging` 为绿色的那一对

---

## 第 9 步 — 自己动手试试

这些操作都不会改变任何已部署的东西。

1. **读历史。** 在 `repos/deploy` 中运行 `git log --oneline -10`。哪些提交来自机器人，哪些提交发布了一个版本？
2. **像流水线那样运行仓库的检查**，在一个 Linux 容器中（PowerShell，在 `repos/deploy` 中）：
   ```powershell
   docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
   ```
   它以 `Everything is valid.` 结束。（如果在 Windows 上直接用 Git Bash 运行，它的最后一项检查会失败：Windows 的 `openssl` 无法写入 `/tmp`。容器避免了这个问题。）
3. **故意违反一条规则。** 在 `staging.yml` 中把 front 的标签改成 `latest`，运行练习 2 的命令，读一读错误信息，然后用 `git checkout staging.yml` 撤销。
4. **看看仓库描述的网关。** 在 Git Bash 中：`sh scripts/gateway-render.sh`。找到 `use_backend lab-demo if … demo.localhost` 和 `server vm app-demo-vm:22` 这两行。
5. **看看实验室的服务器。** 在 `devops-lab` 中：
   ```powershell
   ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 "ls /opt/app /opt/app/backups"
   ```
   第一次连接时，回答 `yes` 信任服务器的密钥。你会看到 `compose.yml`，以及每个带迁移的发布版本各一个备份，例如 `pre-migrate-1.1.0-20261130T162943Z.sql.gz`。`.env` 也在那里，只是被隐藏了（`ls -a` 能看到它）；不要打印它，里面有实验室的密码。
6. **看看 Terraform 的记忆。** 在 GitLab 中打开 📍 **App Lab › deploy › Operate › Terraform states**：每个实验室一份状态，外加 `staging`。

---

## 第 10 步 — 术语

| 术语 | 含义 | 在这个仓库中 |
| --- | --- | --- |
| 一对（pair） | 一起测试过的一个 front 标签 + 一个 back 标签 | `staging.yml`、`releases/*.yml` |
| 发布版本（release） | 在预发布环境验证过、被命名、永不修改的一对 | `releases/1.1.0.yml` |
| 固定（pin） | 指明一个精确的版本，而不是 `latest` | 每个标签、每个镜像 |
| 实例（instance） | 一个客户实验室 | `clients/demo/instance.yml` |
| 计划 / 应用（plan / apply） | Terraform 先展示差异，再实施它们 | `<lab>:infra` |
| 状态（state） | Terraform 对它创建过的东西的记忆 | **Operate › Terraform states** |
| 模块（module） | 在多个地方复用的 Terraform 代码 | `terraform/modules/storage`、`terraform/modules/database` |
| 授权（grant） | 一个数据库用户可以做什么、在哪个数据库上做 | `modules/database`：对 `app_<lab>` 拥有全部权限，其他都没有 |
| 副本（replica） | 一个服务的一份拷贝；多个副本分担工作 | `instance.yml` 中的 `replicas`，`compose/prod` 中的 `deploy: replicas` |
| 剧本 / 任务（playbook / task） | Ansible 的步骤列表 / 其中一步 | `ansible/deployer.yml` |
| 清单（inventory） | Ansible 要连接的服务器列表 | `inventory.ini`，由 `prod-chaine.sh` 写入 |
| 模板（template） | 带空白的文件，在部署时填写 | `ansible/templates/env.j2` |
| 基础（socle） | 每台实验室虚拟机在任何发布之前都需要的基础 | `ansible/socle.yml` |

---

## 第 11 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `validate`：`'latest' is not sha-<8 hex> or vX.Y.Z (never latest)` | 标签没有固定版本 | 使用镜像的 `sha-…` 标签 |
| `validate`：`release '1.2.0' has no file releases/1.2.0.yml` | `instance.yml` 指明了一个不存在的发布版本 | 在同一次提交中创建这个发布文件 |
| `validate`：`ssh_port 2222 is already used on the gateway` | 两个实验室用了同一个端口（或主机名、或存储桶） | 选一个新的值 |
| `validate`：`no include of ci/labo.yml with 'lab: <lab>'` | 有实验室文件夹，却没有它的作业 | 加上阶段和 include（第 8 步） |
| 推送之后实验室没有变化 | 实验室只在点击后才变化 | 点击 ▶ `<lab>:lancer` |
| 发布之后预发布环境没有变化 | 发布版本改变的是实验室，而不是预发布环境 | 预发布环境只跟随 `staging.yml` |
| `validate`：`replicas '…' and max_replicas '…' must be numbers with 1 <= replicas <= max_replicas <= 8` | 副本少于 1 个、`max_replicas` 小于 `replicas`，或者超过网关的 8 个位置 | 修改 `instance.yml` 中的这两个键 |
| `This plan destroys or replaces 1 resource(s)` | 计划会删除虚拟机、存储桶或数据库 | 读一读计划；如果这正是你想要的，就开一条新的流水线，在那里带上 `PROD_REPLACE_VM=1` 运行 ▶ `<lab>:lancer` |
| `MODE INCONNU : RIEN N'EST APPLIQUÉ` | 缺少 `lancer.env`：在 `<lab>:lancer` 之后超过 7 天才重试链中的某个作业，它的制品已经过期 | 在 `main` 上开一条新的流水线，在那里运行 ▶ `<lab>:lancer` |
| `variable PROD_<LAB>_DB_PASSWORD missing` | 新实验室没有它的变量 | 第 8 步第 3 项 |
| `Docker network app-edge missing` | 网关从未被应用过 | 让 `gateway:apply` 运行（它在 `main` 的每条流水线上都会运行） |
| `Docker network app-db missing` | 共享的 MySQL 从未启动过 | 在 `devops-lab` 中运行 `docker compose up -d mysql`，然后重试作业 |
| `variable MYSQL_ROOT_PASSWORD missing` | 共享的 MySQL 加入之后还没有运行过 `bootstrap.py` | 在 `devops-lab` 中运行 `python bootstrap.py`（[bootstrap 指南](BOOTSTRAP.zh.md)） |
| `… does not serve front:… back:… after 60s` | 新容器没有启动，或者网关访问不到它们 | 读一读这条信息上方的日志：它打印了容器和网关的最后几行 |

---

## 在真实项目中

真实的 deploy 仓库有同样的三种文件：预发布环境的那一对、冻结的发布版本、每个客户一个文件夹。区别在于规模和安全性。每个客户实例都是托管服务商那里的一台真实服务器，地址类似 `https://<client>.example.com`，它的数据库在托管数据库服务上，而不是一个共享的 MySQL 容器。Terraform 调用的是那个服务商的 API，而不是 Docker，它的状态保存在一个受保护的后端中。对 `main` 的修改要经过带审阅的合并请求，生产作业运行在受保护的 runner 上。如果你能在这个仓库中跟踪一个发布版本，从 `releases/` 到 ▶，再到 `/versions` 检查，你就能在真实的仓库中跟踪它。
