# 从实验环境的仓库到真实的仓库：`deploy-cloud` 和 `platform`

[English](PLATFORM.md) · **中文** · 速查表：[PLATFORM-CHEATSHEET.zh.md](PLATFORM-CHEATSHEET.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

实验环境的 deploy 仓库 `repos/deploy-cloud` 是照着一个真实的生产仓库的样子做的。在公司里，那个仓库叫 **`platform`**：它把真实的应用部署给真实的客户。本指南把两者并排放在一起，这样你打开 `platform` 的那一天就已经认得路了。你不需要安装任何东西：只需要阅读。先读过 [deploy-cloud 仓库：逐个文件的导览](DEPLOY.zh.md)会有帮助。

| | `deploy-cloud`（实验环境） | `platform`（真实的） |
| --- | --- | --- |
| 它的用途 | 学习，用一个演示应用 | 部署公司的应用 |
| 它服务谁 | 一个实验室 `demo`，使用示例地址 | 两个实验室：一个从空白开始，一个是真正的生产环境，数据从应用的旧版本迁移而来 |
| 注释和文档的语言 | 英文，另有一份中文 README | 法文 |
| 规模 | 53 个文件，大约 2,800 行，11 个脚本 | 159 个文件，大约 15,000 行，64 个脚本 |
| 它自己的文档 | 仓库里没有：就是本文件夹的这些指南 | `docs/`：四个很长的页面（预发布环境、生产环境、运维、迁移） |
| 它构建什么 | 什么都不构建 | 什么都不构建 |

![两个仓库同一副骨架，以及各自独有的东西](../diagrams/platform-01-skeleton.zh.svg)

中间一行是两个仓库都走的路，从一对版本到一个实验室的 VM。上面一行是只有实验环境有的东西（第 4 步）；下面一行是只有 `platform` 有的东西（第 3 步）。

**怎么读这份指南。** 每一步比较一件事，用一张表，每个仓库一列。写成 `code` 的名称是你可以打开的文件、文件夹或作业。每一步都以一个**速查**框结束；第 7 步把它们汇总。本指南描述的是写作时两个仓库已提交的样子（`deploy-cloud` 在 `9143569`，`platform` 在 `43550cb`）：`platform` 经常变化，所以以仓库为准，而不是以本页为准。真实的地址、客户名称和密钥都被有意省略了。

---

## 第 1 步 — 两个仓库，一个形状

两个仓库回答的是同一个问题：**哪些版本在哪里运行？** 它们都不构建镜像。`front` 和 `back` 这两个仓库构建镜像并推送到镜像仓库；deploy 仓库只写明版本，并把它们放到服务器上。所以两个文件夹的顶层看起来几乎一样：

| 文件夹或文件 | 它的工作，在两个仓库中都一样 |
| --- | --- |
| `staging.yml` | 正在预发布环境上测试的那一对版本（front 和 back） |
| `releases/` | 每一对通过测试的版本一个文件：一个发布版本，写下之后永不改变 |
| `clients/<lab>/instance.yml` | 每个实验室一个文件夹：它的名称、它的发布版本、它的 VM |
| `terraform/` | 创建 VM |
| `ansible/` | 准备一台 VM（`socle.yml`），然后把站点放上去 |
| `compose/` | Compose 文件：`staging/`、`prod/`，以及监控用的 `ops/` |
| `scripts/` | 作业调用的 shell 脚本 |
| `.gitlab-ci.yml`、`ci/labo.yml` | 流水线，以及**一个**实验室的作业，每个实验室引入一次 |

三条规则在两个仓库中同样成立：永远不用 `latest` 标签，仓库里没有任何密钥，对 `main` 的每次修改都要通过一个合并请求，并且流水线是绿色的。

> **速查 — 第 1 步**
> - 🧭 **同一个问题**：哪些版本在哪里运行
> - 📁 **同样的文件夹**：`staging.yml`、`releases/`、`clients/`、`terraform/`、`ansible/`、`compose/`、`scripts/`
> - ✅ **记住**：在一个仓库里认得路，在另一个里也就认得

---

## 第 2 步 — 同样的流水线

读每个 `.gitlab-ci.yml` 顶部的 `stages:` 这一行：它从左到右列出流水线的各列。

| 列 | `deploy-cloud` | `platform` |
| --- | --- | --- |
| `validate` | `validate`：不需要服务器的检查 | 相同 |
| `prepare` | `prepare`：等待两个镜像 | 相同 |
| `infra` | `infra:staging`：Terraform 创建 VM `staging` | **没有这一列**：预发布环境的 VM 已经存在 |
| `deploy` | `deploy:staging` | 相同 |
| `e2e` | `e2e:staging`：由一个脚本做 21 项检查 | `e2e:staging`：从一个名为 `e2e` 的镜像运行一小组测试；另有 `e2e:staging:full`，每晚运行整套测试 |
| `release` | `release:record` 写入 `releases/x.y.z.yml` | `release:record` 存在，但现在还什么都不做：由人在一个合并请求中写发布版本文件 |
| `prod` | 按钮 `demo:lancer` | 每个实验室一个按钮 `<lab>:lancer` |
| `prod:<lab>` | `demo:infra` → `demo:socle` → `demo:deployer` | 同样的链，另加三个由你手动启动的作业（第 3 步） |
| `ops` | `ops:apply`：监控 | 相同 |

![同样的列，以及两个仓库不同的地方](../diagrams/platform-02-pipeline.zh.svg)

生产环境的这条链是两者的核心，而且是一样的：点击 `<lab>:lancer`，然后 `infra`（Terraform）、`socle`（Ansible 准备 VM）和 `deployer`（Ansible 把发布版本放上去）自动依次运行。按钮的两个选项也一样：`PLAN_SEULEMENT=1` 显示将要改变什么而不应用任何东西，`PROD_REPLACE_VM=1` 接受一个会替换 VM 的计划。

> **速查 — 第 2 步**
> - ▶️ **同样的链**：`<lab>:lancer` → `infra` → `socle` → `deployer`
> - 🧪 **预发布环境**：实验环境创建它的 VM（`infra:staging`）；`platform` 使用一台已有的 VM
> - 🏷️ **发布版本**：实验环境由作业写文件；在 `platform` 中由人来写
> - ✅ **记住**：在任何流水线中，先读 `stages:`

---

## 第 3 步 — 实验环境省略了什么

`platform` 大了五倍。几乎所有的差别都在这里：一个真实的应用需要、而学习者无法在 PC 上重现的东西。

| 只在 `platform` 中 | 它的用途 | 在哪里 |
| --- | --- | --- |
| 一个 `cron` 容器 | 应用的定时任务，和 `back`、`front` 在一起 | `compose/prod/compose.yml` |
| 品牌外观 | 每个实验室有自己的颜色和两个 logo | `clients/<lab>/`、`compose/staging/compose.branding.yml` |
| 邮件捕获器 | 在预发布环境上，每封邮件都被截住并显示出来，没有一封真的发出去 | `compose/staging/compose.yml` 中的 `mailpit` |
| 迁移旧数据 | 这些实验室来自应用的旧版本：一个作业迁移数据库和文件 | `<lab>:migrer`、`scripts/v3/`（12 个脚本）、`docs/migration-v3.md` |
| 让一个实验室从空白开始 | 一个作业填充新实验室的空数据库：表、参考数据和一个管理员 | `<lab>:labo-vide` |
| 安装证明 | 一个只读的作业为每项测试打印一段：日期、命令、结果 | `<lab>:qualifier`、`scripts/qualification.sh` |
| 数据的保护 | 没有 `CONFIRMER=<lab>`，数据作业什么都不做；它还拒绝一个正在使用的实验室 | `scripts/confirmer.sh`、`scripts/garde-labo-ouvert.sh` |
| 网络和 DNS | 一个文件描述每个网络，实验室只需写明它在哪个网络上；Terraform 还创建 DNS 记录和存储桶 | `clients/networks.yml`、`terraform/instances/` |
| 更丰富的实验室文件 | 颜色、网络、DNS、是否开启邮件、VM 的 vSphere 设置 | `clients/<lab>/instance.yml` |
| 更多预发布环境的作业 | 载入一份真实数据的副本、创建测试账号、创建存储桶 | `staging:importer`、`staging:comptes-test`、`staging:bucket:*` |
| 由 Ansible 安装的 `ops` VM | 它的磁盘、Docker、防火墙以及 runner 本身都由一个 playbook 安装 | `ansible/ops/` |
| 更多的监控 | 第四个告警规则文件（容器）、两个仪表盘、规则的测试 | `compose/ops/` |
| 脚本的测试 | 这些脚本有自己的测试 | `scripts/test-*.sh` |
| 两个 runner | 一个在预发布环境的 VM 上；一个**受保护**，只用于生产环境 | `tags:` 这些行 |

![一个实验室的那一列：一条链，以及 platform 中三个手动的作业](../diagrams/platform-03-column.zh.svg)

这张图展示 `platform` 中一个实验室的那一列：你在实验环境里认识的那条链，以及它下面三个手动启动的作业，还有挡在实验室数据前面的那道保护。

`platform` 自动完成的事，在实验环境中你要手动做一次：你在存储服务的控制台中创建存储桶，在你的服务商那里创建 DNS 记录，并自己安装 VM `applab`（[把实验环境的站点装到 vSphere](CLOUD.zh.md)，第 4 到 8 步）。

> **速查 — 第 3 步**
> - ⏰ **`cron`**、🎨 **品牌外观**、✉️ **邮件捕获器**：一个真实的应用在 `front` 和 `back` 周围加上的东西
> - 🚚 **数据作业**：`<lab>:migrer`、`<lab>:labo-vide`，由 `CONFIRMER=<lab>` 保护
> - 🧾 **`<lab>:qualifier`**：安装证明，不改变任何东西
> - ✅ **记住**：实验环境保留了骨架，省略了需要真实客户和真实数据的部分

---

## 第 4 步 — 实验环境改变或增加了什么

有几样东西方向相反：实验环境有，而 `platform` 没有，或者做法不同。

| 在 `deploy-cloud` 中 | 在 `platform` 中 | 实验环境为什么不同 |
| --- | --- | --- |
| `site.env`：**一个文件**存放这套安装的所有地址 | 地址分散在 `.gitlab-ci.yml`、`clients/networks.yml` 和 `ansible/group_vars/` 中 | 你只填一个文件，就把实验环境变成你自己的 |
| `replicas: 2`、`max_replicas: 4`：front 和 back 各有多个副本 | 每个实验室一个 front 和一个 back；front 发布在它的 VM 的 80 端口上 | 为了讲解扩缩容（[扩缩容](CLOUD.zh.md#扩缩容副本数由谁决定)） |
| 镜像仓库是一个变量 `REGISTRY` | 镜像仓库的地址写在 Compose 文件里 | 你的 GitLab 有另一个地址 |
| `infra:staging` 创建预发布环境的 VM | 预发布环境是一台早已存在的 VM | 为了先在一台无害的 VM 上展示 Terraform |
| `release:record` 真的写入发布版本 | 现在只是一个占位 | 为了展示从一次推送到一个发布版本的整条路 |
| `compose/mysql/`：数据库是一个独立的 Compose 项目 | `compose.localdb.yml`：加在站点的 Compose 文件之上的一个额外文件 | 单独读起来更简单 |
| 设置只有一个模板 `env.j2` | 三个：`back.env.j2`、`front.env.j2`、`compose.env.j2` | 演示应用的设置很少 |
| `applab` 上的一个 runner 同时带有两个标签 | 两台机器上的两个 runner：预发布环境的 VM 和 `ops` VM | 少搭建一台机器 |

> **速查 — 第 4 步**
> - 📄 **`site.env`**：只在实验环境中；`platform` 把地址放在好几个文件里
> - 🔢 **`replicas`**：只在实验环境中
> - 🏷️ **`release:record`**：在实验环境中能用，在 `platform` 中是占位
> - ✅ **记住**：实验环境里的东西并不都存在于 `platform` 中：先确认再去找

---

## 第 5 步 — 同一个文件，换了名字

当你认识实验环境的一个文件时，这张表告诉你在 `platform` 中该打开什么。

| 你认识的，在 `deploy-cloud` 中 | 在 `platform` 中打开 |
| --- | --- |
| `site.env` | `.gitlab-ci.yml` 的 `variables:` 块、`clients/networks.yml`、`ansible/group_vars/all.yml` |
| `clients/demo/instance.yml` | `clients/<lab>/instance.yml`，以及解释每个键的 `clients/README.md` |
| `scripts/validate.sh`、`lib.sh`、`prod-chaine.sh`、`lancer-mode.sh` | 同样的名字 |
| `scripts/staging-deploy.sh`、`staging-e2e.sh`、`staging-wait-images.sh`、`db-backup.sh` | 同样的名字 |
| `scripts/staging-infra.sh`、`release-record.sh`、`ops-apply.sh` | 没有：这三个只存在于实验环境中 |
| `ansible/socle.yml`、`ansible/ops.yml` | 同样的名字 |
| `ansible/deployer.yml` | `ansible/deploy.yml` |
| `ansible/tasks/agent.yml` | `ansible/tasks/alloy.yml` |
| `ansible/templates/env.j2` | `back.env.j2`、`front.env.j2`、`compose.env.j2` |
| `compose/mysql/compose.yml` | `compose/prod/compose.localdb.yml`、`compose/staging/compose.localdb.yml` |
| `terraform/vm/`、`terraform/modules/instance/` | `terraform/instances/`（每种机器一个文件夹）、`terraform/modules/` |
| `compose/ops/grafana/dashboards/app-lab.json` | 同一个文件夹里的两个仪表盘 |
| 本文件夹的指南 | `docs/staging.md`、`docs/prod.md`、`docs/ops.md`、`docs/migration-v3.md` |

有八个脚本在两个仓库中同名。它们做同样的工作，但不是副本：`platform` 的更长，而且它们的消息是法文的。

> **速查 — 第 5 步**
> - 🔁 **同样的名字**：`validate.sh`、`lib.sh`、`prod-chaine.sh`、`socle.yml`、`ops.yml`、`ci/labo.yml`
> - ✏️ **改了名字**：`deployer.yml` → `deploy.yml` · `agent.yml` → `alloy.yml` · `env.j2` → 三个模板
> - ✅ **记住**：名字相同意味着工作相同，而不是每一行都相同

---

## 第 6 步 — 第一次阅读 `platform`

`platform` 是用法文写的，实验环境保留了它的法文作业名。下面这些词到处都会出现：

| 法文词 | 含义 | 你在哪里看到它 |
| --- | --- | --- |
| labo | 实验室：一个客户，有自己的 VM、数据库和存储桶 | `clients/<labo>/`、`ci/labo.yml` |
| lancer | 启动 | 按钮 `<lab>:lancer` |
| socle | 底座：一台 VM 在放站点之前需要的东西（Docker、数据库） | `<lab>:socle`、`ansible/socle.yml` |
| déployer | 部署 | `<lab>:deployer` |
| chaîne | 链：自动依次运行的那些作业 | `scripts/prod-chaine.sh` |
| valider | 校验 | `scripts/prod-valider.sh` |
| migrer | 迁移：搬运旧数据 | `<lab>:migrer` |
| labo vide | 空的实验室 | `<lab>:labo-vide` |
| qualifier | 鉴定：证明安装是正确的 | `<lab>:qualifier` |
| confirmer | 确认 | 变量 `CONFIRMER` |
| plan seulement | 只做计划 | 变量 `PLAN_SEULEMENT` |
| couple | 一对：一起测试过的一个 front 版本和一个 back 版本 | `staging.yml`、`releases/` |

第一次阅读的一个好顺序，大约一小时：

1. `README.md`：一页，带有整条链的示意图。
2. `staging.yml`，然后是 `releases/` 中的一个文件：各只有三行。你已经认识它们了。
3. `clients/README.md`，然后是一个 `instance.yml`：一个实验室由什么组成。
4. `.gitlab-ci.yml`：只看 `stages:` 这一行和各个作业的名字。
5. `ci/labo.yml`：顶部的注释讲完了一个实验室那一列的全部故事。
6. `scripts/prod-chaine.sh`：`infra`、`socle`、`deployer` 三个部分，和实验环境一样。
7. `docs/prod.md`，在你需要某个细节的时候：它很长，所以在里面搜索，而不要从头读到尾。

![第一次阅读 platform，分七站](../diagrams/platform-04-reading.zh.svg)

**不要在 `platform` 上练习。** 在那里点一下就会影响到真实的客户。阅读它，然后在实验环境里尝试：按钮的名字相同，而后面没有任何真实的东西。

> **速查 — 第 6 步**
> - 🇫🇷 **词汇**：labo = 实验室 · socle = 底座 · lancer = 启动 · chaîne = 链 · couple = 一对
> - 📖 **顺序**：`README.md` → `staging.yml` → `clients/` → `stages:` → `ci/labo.yml` → `prod-chaine.sh`
> - ✅ **记住**：在 `platform` 中阅读，在实验环境中练习

---

## 第 7 步 — 一页看完

| | `deploy-cloud` | `platform` |
| --- | --- | --- |
| 用途 | 学习 | 真正的生产环境 |
| 实验室 | `demo` | 两个真实的实验室 |
| 语言 | 英文 | 法文 |
| 文件、行数、脚本 | 53 · 大约 2,800 · 11 | 159 · 大约 15,000 · 64 |
| 地址 | 一个文件 `site.env` | 好几个文件 |
| 预发布环境的 VM | 由 `infra:staging` 创建 | 已经存在 |
| 预发布环境上的测试 | 一个脚本做 21 项检查 | 一个测试镜像；每晚运行整套测试 |
| `release:record` | 写入发布版本 | 占位 |
| 生产环境的链 | `lancer` → `infra` → `socle` → `deployer` | 相同 |
| 一个实验室的其他作业 | 没有 | `migrer`、`labo-vide`、`qualifier` |
| 一个实验室的容器 | 多个 front 和 back | `front`、`back`、`cron` |
| 副本 | 2 个，最多 4 个 | 1 个 |
| 存储桶和 DNS | 手动 | 由 Terraform |
| 监控用的 VM | 手动安装 | 由 Ansible 安装 |
| runner | 一个，带两个标签 | 两个，其中一个受保护 |
| 文档 | 本文件夹的指南 | 仓库里的 `docs/` |

> **速查 — 要记住的三件事**
> - 🧬 **同样的骨架**：文件夹、流水线和生产环境的链都相同
> - ➕ **`platform` 增加了**真实客户需要的东西：数据、邮件、品牌外观、DNS、证明、保护
> - ✅ **记住**：实验环境是你尝试的地方；`platform` 是算数的地方

本页的每张表，缩短之后，都放在一页可以打印的纸上：**[`deploy-cloud` 和 `platform` 速查表](PLATFORM-CHEATSHEET.zh.md)**（[English](PLATFORM-CHEATSHEET.md)）。

---

## 每个初学者都会犯的错误

| 错误 | 为什么是错的 | 应该这样做 |
| --- | --- | --- |
| 在 `platform` 中找 `site.env` | 它只存在于实验环境中 | 第 5 步，第一行 |
| 在 `platform` 中找 `replicas` | 每个实验室运行一个 front 和一个 back | 那里没有什么可改的 |
| 以为 `platform` 的 `release:record` 会写入发布版本 | 它是一个占位 | 在一个合并请求中写 `releases/x.y.z.yml`，用一对已经部署在预发布环境上的版本（`releases/README.md`） |
| 把一个脚本从一个仓库复制到另一个 | 名字相同，内容不同 | 改其中一个之前，两个都先读一遍 |
| 以为一个实验室的那一列可以像在实验环境中那样随便点 | `migrer` 和 `labo-vide` 会写入一个实验室的数据 | 没有 `CONFIRMER=<lab>` 它们什么都不做：永远不要为了试一试而加上它 |
| 读本页而不读仓库 | `platform` 经常变化 | 仓库和它的 `docs/` 才是事实 |

---

## 在真实项目中

你刚刚读的就是一个真实项目。一个教学仓库和一个生产仓库共用一副骨架，这是很常见的做法：小的那个让新人可以放心地把东西弄坏，大的那个保留同样的名字，让学到的东西仍然适用。代价是两者会渐渐走样：当 `platform` 多了一个作业或改了一个文件名，就得有人决定实验环境是否跟着改。当本页和 `platform` 说法不一致时，`platform` 是对的。
