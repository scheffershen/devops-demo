# `deploy-cloud` 和 `platform` 速查表

[English](PLATFORM-CHEATSHEET.md) · **中文** · 指南：[从实验环境的仓库到真实的仓库](PLATFORM.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

[指南](PLATFORM.zh.md)里的全部内容，放在一页可以打印的纸上。每一节都指向讲解它的那一步。本页描述的是写作时两个仓库已提交的样子（`deploy-cloud` 在 `9143569`，`platform` 在 `43550cb`）：本页和 `platform` 不一致时，以 `platform` 为准。

![两个仓库同一副骨架，以及各自独有的东西](../diagrams/platform-01-skeleton.zh.svg)

## 1. 两个仓库

| | `deploy-cloud`（实验环境） | `platform`（真实的） |
| --- | --- | --- |
| 用途 | 学习，用一个演示应用 | 部署公司的应用 |
| 实验室 | 一个，`demo` | 两个真实的实验室 |
| 语言 | 英文 | 法文 |
| 文件 · 行数 · 脚本 | 53 · 大约 2,800 · 11 | 159 · 大约 15,000 · 64 |
| 文档 | 本文件夹的指南 | 仓库里的 `docs/`：预发布环境、生产环境、运维、迁移 |
| 构建镜像吗？ | 不 | 不 |

## 2. 同样的文件夹（[第 1 步](PLATFORM.zh.md#第-1-步--两个仓库一个形状)）

| 文件夹或文件 | 它的工作，两个仓库都一样 |
| --- | --- |
| `staging.yml` | 正在预发布环境上测试的那一对版本 |
| `releases/` | 每一对通过测试的版本一个文件；写下之后永不改变 |
| `clients/<lab>/instance.yml` | 每个实验室一个文件夹：它的名字、它的发布版本、它的 VM |
| `terraform/` | 创建 VM |
| `ansible/` | 准备一台 VM（`socle.yml`），然后把站点放上去 |
| `compose/` | `staging/`、`prod/`，以及监控用的 `ops/` |
| `scripts/` | 作业调用的 shell 脚本 |
| `.gitlab-ci.yml`、`ci/labo.yml` | 流水线，以及一个实验室的作业 |

**两个仓库共同的三条规则：** 永远不用 `latest` 标签 · 仓库里没有任何密钥 · 对 `main` 的每次修改都要通过一个合并请求，并且流水线是绿色的。

## 3. 流水线，逐列来看（[第 2 步](PLATFORM.zh.md#第-2-步--同样的流水线)）

| 列 | `deploy-cloud` | `platform` |
| --- | --- | --- |
| `validate` | 不需要服务器的检查 | 相同 |
| `prepare` | 等待两个镜像 | 相同 |
| `infra` | `infra:staging` 创建 VM `staging` | 没有这一列：VM 已经存在 |
| `deploy` | `deploy:staging` | 相同 |
| `e2e` | `e2e:staging`：一个脚本做 21 项检查 | `e2e:staging`：一个测试镜像；`e2e:staging:full` 每晚运行 |
| `release` | `release:record` 写入 `releases/x.y.z.yml` | 占位：由人来写这个文件 |
| `prod` | 按钮 `demo:lancer` | 每个实验室一个按钮 `<lab>:lancer` |
| `prod:<lab>` | `infra` → `socle` → `deployer` | 同样的链，另加手动启动的 `migrer`、`labo-vide`、`qualifier` |
| `ops` | `ops:apply`：监控 | 相同 |

![同样的列，以及两个仓库不同的地方](../diagrams/platform-02-pipeline.zh.svg)

## 4. 按钮和变量（[第 2 步](PLATFORM.zh.md#第-2-步--同样的流水线)、[第 3 步](PLATFORM.zh.md#第-3-步--实验环境省略了什么)）

| 点击或变量 | 会发生什么 | 在哪个仓库 |
| --- | --- | --- |
| ▶ `<lab>:lancer` | `infra`、`socle` 和 `deployer` 自动依次运行 | 两个都有 |
| `PLAN_SEULEMENT=1` | 显示将要改变什么，不应用任何东西 | 两个都有 |
| `PROD_REPLACE_VM=1` | 接受一个会替换 VM 的计划 | 两个都有 |
| ▶ `<lab>:migrer` | 把旧的数据库和文件迁移到这个实验室 | `platform` |
| ▶ `<lab>:labo-vide` | 填充一个空数据库：表、参考数据、一个管理员 | `platform` |
| ▶ `<lab>:qualifier` | 打印安装证明；什么都不改变 | `platform` |
| `CONFIRMER=<lab>` | 没有它，数据作业什么都不做 | `platform` |

![一个实验室的那一列：一条链，以及 platform 中三个手动的作业](../diagrams/platform-03-column.zh.svg)

## 5. 只在 `platform` 中（[第 3 步](PLATFORM.zh.md#第-3-步--实验环境省略了什么)）

| 什么 | 在哪里 |
| --- | --- |
| 一个 `cron` 容器，和 `back`、`front` 在一起 | `compose/prod/compose.yml` |
| 品牌外观：每个实验室的颜色和两个 logo | `clients/<lab>/`、`compose/staging/compose.branding.yml` |
| 预发布环境上的邮件捕获器 | `compose/staging/compose.yml` 中的 `mailpit` |
| 迁移旧数据 | `<lab>:migrer`、`scripts/v3/`、`docs/migration-v3.md` |
| 让一个实验室从空白开始 | `<lab>:labo-vide` |
| 安装证明 | `<lab>:qualifier`、`scripts/qualification.sh` |
| 数据的保护 | `scripts/confirmer.sh`、`scripts/garde-labo-ouvert.sh` |
| 由 Terraform 管理的网络、DNS 和存储桶 | `clients/networks.yml`、`terraform/instances/` |
| 更多预发布环境的作业 | `staging:importer`、`staging:comptes-test`、`staging:bucket:*` |
| 由 Ansible 安装的 `ops` VM | `ansible/ops/` |
| 更多监控：容器的告警、两个仪表盘、规则的测试 | `compose/ops/` |
| 脚本的测试 | `scripts/test-*.sh` |
| 两个 runner，其中一个受保护，只用于生产环境 | `tags:` 这些行 |

## 6. 只在实验环境中，或者做法不同（[第 4 步](PLATFORM.zh.md#第-4-步--实验环境改变或增加了什么)）

| 在 `deploy-cloud` 中 | 在 `platform` 中 |
| --- | --- |
| `site.env`：一个文件存放所有地址 | `.gitlab-ci.yml`、`clients/networks.yml`、`ansible/group_vars/` |
| `replicas: 2`、`max_replicas: 4` | 每个实验室一个 front 和一个 back |
| 镜像仓库是变量 `REGISTRY` | 地址写在 Compose 文件里 |
| `infra:staging` 创建预发布环境的 VM | 这台 VM 早已存在 |
| `release:record` 写入发布版本 | 现在只是一个占位 |
| `compose/mysql/`：一个独立的 Compose 项目 | `compose.localdb.yml`：一个额外的 Compose 文件 |
| 一个模板 `env.j2` | 三个：`back.env.j2`、`front.env.j2`、`compose.env.j2` |
| `applab` 上的一个 runner，带两个标签 | 两个 runner：预发布环境的 VM 和 `ops` VM |

## 7. 我的文件在哪里？（[第 5 步](PLATFORM.zh.md#第-5-步--同一个文件换了名字)）

| 你认识的，在 `deploy-cloud` 中 | 在 `platform` 中打开 |
| --- | --- |
| `site.env` | `.gitlab-ci.yml` 的 `variables:`、`clients/networks.yml`、`ansible/group_vars/all.yml` |
| `clients/demo/instance.yml` | `clients/<lab>/instance.yml`、`clients/README.md` |
| `validate.sh`、`lib.sh`、`prod-chaine.sh`、`lancer-mode.sh` | 同样的名字 |
| `staging-deploy.sh`、`staging-e2e.sh`、`staging-wait-images.sh`、`db-backup.sh` | 同样的名字 |
| `staging-infra.sh`、`release-record.sh`、`ops-apply.sh` | 没有：只存在于实验环境中 |
| `ansible/socle.yml`、`ansible/ops.yml` | 同样的名字 |
| `ansible/deployer.yml` | `ansible/deploy.yml` |
| `ansible/tasks/agent.yml` | `ansible/tasks/alloy.yml` |
| `ansible/templates/env.j2` | `back.env.j2`、`front.env.j2`、`compose.env.j2` |
| `compose/mysql/compose.yml` | `compose/prod/compose.localdb.yml`、`compose/staging/compose.localdb.yml` |
| `terraform/vm/`、`terraform/modules/instance/` | `terraform/instances/`、`terraform/modules/` |
| 本文件夹的指南 | `docs/staging.md`、`docs/prod.md`、`docs/ops.md`、`docs/migration-v3.md` |

**名字相同表示工作相同，不表示内容相同：** `platform` 的脚本更长，而且它们的消息是法文的。

## 8. 法文词汇（[第 6 步](PLATFORM.zh.md#第-6-步--第一次阅读-platform)）

| 法文 | 含义 | 法文 | 含义 |
| --- | --- | --- | --- |
| labo | 实验室：一个客户 | migrer | 迁移：搬运旧数据 |
| lancer | 启动 | labo vide | 空的实验室 |
| socle | 底座：Docker、数据库 | qualifier | 鉴定：证明安装是正确的 |
| déployer | 部署 | confirmer | 确认 |
| chaîne | 链：自动依次运行的作业 | plan seulement | 只做计划 |
| valider | 校验 | couple | 一对：一个 front 版本和一个 back 版本 |

## 9. 第一次阅读，大约一小时（[第 6 步](PLATFORM.zh.md#第-6-步--第一次阅读-platform)）

1. `README.md`：整条链的示意图。
2. `staging.yml`，然后是 `releases/` 中的一个文件。
3. `clients/README.md`，然后是一个 `instance.yml`。
4. `.gitlab-ci.yml`：`stages:` 这一行和各个作业的名字。
5. `ci/labo.yml`：顶部的注释。
6. `scripts/prod-chaine.sh`：`infra`、`socle`、`deployer`。
7. `docs/prod.md`：需要某个细节时在里面搜索。

![第一次阅读 platform，分七站](../diagrams/platform-04-reading.zh.svg)

## 10. 不要找这些（[错误](PLATFORM.zh.md#每个初学者都会犯的错误)）

| 你在 `platform` 中找 | 为什么找不到 | 应该这样做 |
| --- | --- | --- |
| `site.env` | 只存在于实验环境中 | 第 7 节，第一行 |
| `replicas` | 每个实验室一个 front 和一个 back | 没有什么可改的 |
| 由 `release:record` 写入的发布版本 | 它是一个占位 | 在一个合并请求中写 `releases/x.y.z.yml`（`releases/README.md`） |
| 预发布环境的 `infra` 列 | 预发布环境的 VM 已经存在 | 没有什么要创建的 |

## 11. 五条规则

1. 📖 **在 `platform` 中阅读，在实验环境中练习**：在 `platform` 里点一下就会影响到真实的客户。
2. 🛑 **永远不要为了试一试而加上 `CONFIRMER=<lab>`**：`migrer` 和 `labo-vide` 会写入一个实验室的数据。
3. 👀 **先用 `PLAN_SEULEMENT=1`**：在一条链改变任何东西之前先看一看。
4. ✂️ **不要在两个仓库之间复制脚本**：名字相同，内容不同。
5. 🧭 **仓库才是事实**：`platform` 经常变化；相信它和它的 `docs/`，而不是本页。
