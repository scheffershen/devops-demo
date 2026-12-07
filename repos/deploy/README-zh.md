# deploy（演示）

[English](README.md) · **中文**

本地 DevOps 实验环境的部署仓库。它什么都不构建：它说明**哪些版本在哪里运行**，并存放把它们送到那里的工具。每一次部署都是这里的一次提交；没有人在服务器上敲命令。

## 什么决定版本

| 文件 | 它说明什么 | 谁来修改 |
| --- | --- | --- |
| `staging.yml` | 预发布环境运行的那一对 front + back | back 和 front 的 `staging:bump` 作业，每次推送到 `dev` 之后 |
| `releases/<版本>.yml` | 一对在预发布环境验证过、被命名的镜像。一旦写好就永不修改 | 你，在发布时 |
| `clients/<lab>/instance.yml` | 一个实验室：`release`、`host`、`ssh_port`、`bucket`、`vm_template`、`name`，以及可选的 `replicas` / `max_replicas`（front 和 back 的副本数，默认 1） | 你 |

这三种文件都只使用扁平的 `key: value` 行：脚本用 `sed` 读取它们（`scripts/lib.sh` 中的 `yaml_get`）。

## 它们如何到达那里

- **预发布环境**（https://staging.localhost）自动跟随 `main` 上 `staging.yml` 的每次修改：`validate` → `prepare` → `gateway:apply` → `storage:staging`（Terraform：预发布环境的存储桶和数据库）→ `deploy:staging`（Compose，`compose/staging/compose.yml`）→ `e2e:staging`。
- **实验室**（https://demo.localhost）只有在有人点击 ▶ `<lab>:lancer` 时才会变化：`<lab>:infra`（Terraform，`terraform/instances/labo`：虚拟机、存储桶和数据库）→ `<lab>:socle` 和 `<lab>:deployer`（通过 SSH 运行 Ansible，`ansible/`：发布版本，任何迁移之前都会备份数据库）。带上 `PLAN_SEULEMENT=1` 运行 `<lab>:lancer`，可以只看 Terraform 计划，什么都不应用。

## 文件夹

| 文件夹 | 存放什么 |
| --- | --- |
| `compose/` | 预发布环境的容器，以及一个实验室的容器（会被复制到它的虚拟机上） |
| `terraform/` | `modules/storage`（每个环境一个存储桶 + 一个用户 + 一条策略）、`modules/database`（每个环境一个数据库 + 一个用户 + 一条授权，在共享的 MySQL 上）、`staging/`、`instances/labo/` |
| `ansible/` | `socle.yml`（准备实验室虚拟机）、`deployer.yml`（部署一个发布版本）、`templates/env.j2` |
| `scripts/` | 每个作业一个脚本，以及 `lib.sh`（共用的辅助函数） |
| `ci/labo.yml` | 一个实验室的生产作业，由 `.gitlab-ci.yml` 为每个实验室引入一次 |

## 日常任务

- **发布到实验室：**用 `staging.yml` 中的那一对写出 `releases/X.Y.Z.yml`（在它的 `e2e:staging` 变绿之后），在 `clients/<lab>/instance.yml` 中设置 `release: X.Y.Z`，推送到 `main`，点击 ▶ `<lab>:lancer`。
- **回滚：**同样的步骤，使用上一个发布版本。数据库保持迁移后的状态；备份在实验室虚拟机的 `/opt/app/backups/` 中。
- **新增实验室：**`clients/<lab>/instance.yml`（新的主机名、端口和存储桶），在 `.gitlab-ci.yml` 中加上阶段 `prod:<lab>` 和一个 `ci/labo.yml` 的 `include`，以及 CI/CD 变量 `PROD_<LAB>_DB_PASSWORD` 和 `PROD_<LAB>_S3_SECRET`。推送到 `main`，然后点击 ▶ `<lab>:lancer`。
- **修改网关：**绝不手工修改。`scripts/gateway-render.sh` 在每条流水线上根据 `instance.yml` 生成它。

## 检查

`validate` 在每次推送和每个合并请求上运行，不碰任何服务器。要在你的电脑上像流水线那样运行它（PowerShell，在这个文件夹中）：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
```

在实验环境中，这个仓库的分步导览在 `devops-lab/docs/local/DEPLOY.zh.md`。
