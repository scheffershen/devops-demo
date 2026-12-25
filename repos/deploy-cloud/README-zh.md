# deploy-ovh（演示）

[English](README.md) · **中文**

DevOps 实验环境**在 OVHcloud 上**的部署仓库。它就是实验环境的 `deploy` 仓库，按照一个真实的生产仓库重新整理过：Terraform 在 vSphere 中创建虚拟机，每台虚拟机有自己的 MySQL 并且每晚备份，发布版本由一个作业记录，还有一套监控盯着站点和虚拟机。它什么都不构建：它说明**哪些版本在哪里运行**，并存放把它们送到那里的工具。每一次部署都是这里的一次提交；没有人在服务器上敲命令。

本地实验环境（一切都在一台 PC 的一个 Docker 里运行）保留它自己的仓库 `deploy`。在公司的 GitLab 上，这个仓库作为项目 `app-lab/deploy` 推送。

## 什么决定版本

| 文件 | 它说明什么 | 谁来修改 |
| --- | --- | --- |
| `site.env` | 这次安装的各个地址：镜像仓库、私有网络、vSphere、预发布环境的虚拟机、S3 存储、Grafana。不含任何机密 | 你，只做一次 |
| `staging.yml` | 预发布环境运行的那一对 front + back | back 和 front 的 `staging:bump` 作业，每次推送到 `dev` 之后 |
| `releases/<版本>.yml` | 一对在预发布环境验证过、被命名的镜像。一旦写好就永不修改 | 作业 `release:record`，通过一个合并请求 |
| `clients/<lab>/instance.yml` | 一个实验室：`name`、`release`、它的虚拟机（`vm_ip`、`vm_cpu`、`vm_memory_mb`、`vm_disk_gb`）、`host`、`bucket`，以及可选的 `replicas` / `max_replicas`。多台虚拟机时，用 `vms`、`min_vms`、`max_vms` 和 `vm_ips` 代替 `vm_ip`（指南 SCALE-VMS）；再加上 `autoscale: on`，数量就由定时流水线决定（指南 AUTOSCALE-VMS） | 你 |

后三种文件都只使用扁平的 `key: value` 行：脚本用 `sed` 读取它们（`scripts/lib.sh` 中的 `yaml_get`）。如果 `site.env` 或某个 `instance.yml` 里还留着示例值（`example.com`、`xxxxxxxx`、`replace-with`），`validate` 会拒绝。

## 它们如何到达那里

每个作业都在实验环境的 runner 上运行（在 ops 虚拟机上），靠地址访问其他机器。

- **预发布环境**（`https://<STAGING_HOST>`）自动跟随 `main` 上 `staging.yml` 的每次修改：`validate` → `prepare` → `infra:staging`（Terraform：虚拟机；Ansible：Docker、MySQL、备份、监控代理）→ `deploy:staging`（在预发布虚拟机上运行 Compose，通过 SSH 和 `DOCKER_HOST`）→ `e2e:staging`（经由网关）。然后 ▶ `release:record` 加上 `RELEASE=x.y.z`，提出 `releases/x.y.z.yml`。
- **实验室**（`https://<host>`）只有在有人点击 ▶ `<lab>:lancer` 时才会变化：`<lab>:infra`（Terraform：实验室的虚拟机）→ `<lab>:socle`（Ansible：Docker、MySQL、备份、代理）→ `<lab>:deployer`（Ansible：发布版本，任何迁移之前都会备份数据库）。带上 `PLAN_SEULEMENT=1` 运行 `<lab>:lancer`，可以只看 Terraform 计划，什么都不应用。
- **虚拟机的数量**，只在写了 `autoscale: on` 并且有一个带 `AUTOSCALE=<lab>` 的定时流水线时才会自动变化：`<lab>:autoscale` 测量并决定，然后运行同样的三个作业。它从不发布新版本。
- **监控**：▶ `ops:apply` 在 ops 虚拟机上安装 Prometheus、Loki、Grafana 和 Alertmanager。每台虚拟机的代理把自己的指标和容器日志推送到那里。

ops 虚拟机、runner、pfSense 路由和 Ubuntu 模板需单独配置。预发布和 demo 继续使用已有的存储桶和凭据。
第二个实验室 scratch 由 Terraform 创建独立媒体桶、仅限该桶的 S3 凭据和可选的 DNS A 记录。
部署检查第二次计划是否为空，并用两个客户各自的凭据验证双向隔离。配置和验证步骤见[部署指南](README.md#provision-the-disposable-scratch-client)。

## 文件夹

| 文件夹 | 存放什么 |
| --- | --- |
| `compose/` | `staging/` 和 `prod/`（站点）、`mysql/`（一台虚拟机自己的数据库）、`agent/`（一台虚拟机的监控代理）、`ops/`（监控栈） |
| `terraform/` | `modules/instance`（在 vSphere 中克隆的一台虚拟机，由 cloud-init 配置）和 `vm/`，预发布环境和每个实验室共用的根模块 |
| `ansible/` | `socle.yml`（准备一台虚拟机）、`deployer.yml`（部署一个发布版本）、`drain.yml`（排空一台要离开的虚拟机）、`ops.yml`（监控）、`tasks/`、`templates/` |
| `scripts/` | 每个作业一个脚本、`lib.sh`（共用的辅助函数；它读取 `site.env`）和 `db-backup.sh`（安装在每台虚拟机上） |
| `ci/labo.yml` | 一个实验室的生产作业，由 `.gitlab-ci.yml` 为每个实验室引入一次 |

## 日常任务

- **发布到实验室**：`e2e:staging` 变绿之后，▶ `release:record` 加上 `RELEASE=X.Y.Z`，合并它的合并请求；在 `clients/<lab>/instance.yml` 中设置 `release: X.Y.Z`，推送到 `main`，点击 ▶ `<lab>:lancer`。
- **回滚**：同样的步骤，使用上一个发布版本。数据库保持迁移后的状态；备份在实验室虚拟机的 `/srv/app-mysql/backups/pre-migrate/` 中。
- **新增实验室**：一个存储桶和一个 S3 用户、网关上的一条路由；然后是 `clients/<lab>/instance.yml`（私有网络中一个空闲的地址）、`site.env` 中的 `PROD_<LAB>_S3_ACCESS_KEY` 一行、`.gitlab-ci.yml` 中的阶段 `prod:<lab>` 和一个 `ci/labo.yml` 的 `include`，以及 CI/CD 变量 `PROD_<LAB>_DB_PASSWORD` 和 `PROD_<LAB>_S3_SECRET`。推送到 `main`，点击 ▶ `<lab>:lancer`：虚拟机被创建出来。然后 ▶ `ops:apply`，这样新站点也会被探测。
- **修改网关**：在 pfSense 自己的页面里改。这个仓库不生成它。

## 检查

站点虚拟机每 30 秒采集前后端副本的 Docker 状态。副本停止或健康检查持续失败两分钟后，
Prometheus 会触发 `AppReplicaUnavailable`，并标明具体容器。容器被删除后由 `AppReplicaMissing` 报警。
即使公网 HTTPS 探测成功，也可以在 Grafana 对比就绪副本数与配置数。使用 `ops:apply` 加载规则，
通过站点的常规部署链安装采集定时器。可重复的[故障转移演练](README.md#replica-monitoring-and-failover-drill)
会停止三个前端中的一个，持续经由 HAProxy 请求站点，并检查报警、剩余两个前端和恢复结果。

站点虚拟机仅允许 runner（`OPS_IP`）通过 SSH 访问，仅允许 pfSense（`NET_GATEWAY`）连接 TCP 3000–3003。
有多台虚拟机的实验室，第一台虚拟机还接受 TCP 3306（它的数据库），但只接受该实验室其他虚拟机的地址。
部署后会逐一检查当前各前端副本实际占用的端口，等待每个端口向 pfSense 返回新的 HTTP 2xx 响应。
详见[站点虚拟机访问规则](README.md#site-vm-network-access)。

夜间备份和迁移前备份都支持使用 age 加密后上传到独立的 S3 桶。为预发布配置 GitLab 文件变量
`STAGING_BACKUP_ENV`，或为演示实验室配置 `PROD_DEMO_BACKUP_ENV`。恢复私钥保存在恢复工作站。
恢复演练从 S3 下载指定备份，导入隔离的 MySQL 容器，再核对一条已知的文档记录。
配置项和演练命令见[备份与恢复指南](README.md#encrypted-backups-and-a-restore-drill)。

`safeguards` 作业离线验证 Terraform 计划。删除、替换或就地修改虚拟机的网络、数据存储或资源池都会阻止自动应用。
实验室可在审阅后开一条新的流水线，在启动作业上显式设置 `PROD_REPLACE_VM=1`。两个启动参数只接受 `0`、`1` 或留空。

`validate` 在每次推送和每个合并请求上运行，不碰任何服务器。要在你的电脑上像流水线那样运行它（PowerShell，在这个文件夹中）：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh scripts/validate.sh
```

在实验环境中，这次安装的分步指南在 `devops-lab/docs/ovh/OVHCLOUD.zh.md`，这个仓库逐个文件的导览在 `devops-lab/docs/ovh/DEPLOY-OVH.zh.md`。
