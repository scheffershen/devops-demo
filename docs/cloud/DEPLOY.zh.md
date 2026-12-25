# deploy-cloud 仓库：逐个文件的导览

[English](DEPLOY.md) · **中文** · 返回[把实验环境的站点装到 OVHcloud](CLOUD.zh.md)

`repos/deploy-cloud` 是把实验环境的站点装到 OVHcloud 的那个仓库。它有 53 个文件，大约 2,800 行，而且它什么都不构建：它说明**哪些版本在哪里运行**，并存放把它们送到那里的工具。它是照着一个真实的生产仓库的样子做的：Terraform 创建服务器，每台服务器保存自己的数据库并且每晚备份，一个作业记录发布版本，一套监控栈看着全部。这份导览会打开每个文件夹和每个脚本，说明每一行或每一段做什么。读它不需要安装任何东西。想跟着看的话，在编辑器里打开文件夹 `repos\deploy-cloud`，把它放在本页旁边。

[把实验环境的站点装到 OVHcloud](CLOUD.zh.md) 一步一步告诉你要**做**什么。本页告诉你，**你做完之后**这个仓库做了什么。本地实验环境的仓库也有一份同样的导览：[deploy 仓库：导览](../local/DEPLOY.zh.md)。

| 步骤 | 你打开 | 你学到 |
| --- | --- | --- |
| 1 | 整个文件夹 | 每个文件夹是做什么用的 |
| 2 | `site.env`、`staging.yml`、`releases/`、`clients/` | 存放事实的四个文件 |
| 3 | `.gitlab-ci.yml` | 哪个作业在什么时候运行 |
| 4 | `scripts/lib.sh` | 所有脚本共用的工具 |
| 5 | `scripts/validate.sh` | 不需要任何服务器的检查 |
| 6 | `scripts/staging-wait-images.sh` | 一个作业怎样等待镜像 |
| 7 | `terraform/` | 一台虚拟机怎样被克隆出来，又怎样自己完成设置 |
| 8 | `scripts/staging-infra.sh`、`ansible/socle.yml` | 一台新虚拟机怎样为站点做好准备 |
| 9 | `compose/mysql`、`scripts/db-backup.sh` | 虚拟机自己的数据库，以及它的备份 |
| 10 | `compose/staging`、`scripts/staging-deploy.sh` | 预发布环境怎样通过 SSH 部署 |
| 11 | `scripts/staging-e2e.sh` | 流水线以访客身份做的 21 项检查 |
| 12 | `scripts/release-record.sh` | 一对测试过的版本怎样得到名称 |
| 13 | `ci/labo.yml`、`scripts/prod-chaine.sh`、`ansible/deployer.yml` | 一个实验室的按钮，和它的三个作业 |
| 14 | `compose/agent`、`compose/ops`、`ansible/ops.yml` | 监控 |
| 15 | 本页 | 所有内容汇总在一页上 |

![deploy-cloud 的文件夹，以及谁读取它们](../diagrams/dcloud-01-map.zh.svg)

**怎么读这一页。** 图是会动的：圆点沿着箭头移动，把过程重放一遍。每张图的底部都说明了它的颜色代表什么。名为**行**的表格指的是编辑器显示的行号。文件里以 `#` 开头的行是注释：它是写给读者看的说明，计算机会跳过它。每一步都以一个**速查**框结束；第 15 步把它们汇总起来。

**开始之前，先认识三个词。**

| 词 | 含义 |
| --- | --- |
| 作业 | 流水线的一项工作。GitLab 把它交给 runner，runner 在虚拟机 `applab` 上的一个全新容器里运行它 |
| 脚本 | 一个写着命令的文本文件，从上到下执行。这里的脚本都是 `sh` 脚本 |
| 变量 | 一个保存着值的名字：`$STAGING_HOST` 的意思是“`STAGING_HOST` 的值” |

---

## 第 1 步 — 地图：十个条目，三种文件

```
deploy-cloud/
├── site.env                  the addresses of this installation
├── staging.yml               the pair of versions staging runs
├── releases/1.1.0.yml        a pair, frozen under a name
├── clients/demo/instance.yml one lab
├── .gitlab-ci.yml            the pipeline
├── ci/labo.yml               the jobs of one lab
├── scripts/                  one script per job, lib.sh, db-backup.sh
├── compose/                  staging, prod (a site) · mysql · agent · ops
├── terraform/                the VMs
└── ansible/                  what is installed on a VM
```

每个文件都属于三种之一：

| 种类 | 文件 | 谁修改它 |
| --- | --- | --- |
| **事实**：什么必须为真 | `site.env`、`staging.yml`、`releases/`、`clients/` | 你，back 和 front 的 `staging:bump` 作业，以及作业 `release:record` |
| **编排**：哪个作业，什么时候 | `.gitlab-ci.yml`、`ci/labo.yml` | 几乎没有人 |
| **工具**：一个作业怎样完成工作 | `scripts/`、`compose/`、`terraform/`、`ansible/` | 几乎没有人 |

一次部署，就是对一个**事实**文件的一次修改，并提交到 git。工具发现这个修改，让服务器与它一致。没有人在服务器上敲命令。

**这个仓库里没有什么。** 没有密码，也没有秘密密钥：它们是 GitLab 的 CI/CD 变量。也没有任何东西去创建网关、虚拟机 `applab`、模板或存储桶：这些是在另一份指南里手工创建的，只创建一次。

> **速查 — 第 1 步**
> - 🧾 **事实**：`site.env`（在哪里）、`staging.yml` 和 `releases/`（哪些版本）、`clients/`（哪些实验室）
> - 🎼 **编排**：`.gitlab-ci.yml` 和 `ci/labo.yml`
> - 🧰 **工具**：`scripts/`、`compose/`、`terraform/`、`ansible/`
> - ✅ **记住**：部署就是修改一个事实文件，然后推送

---

## 第 2 步 — 四种事实文件

### `site.env`：东西在哪里

这是第一次推送之前你唯一必须填写的文件。它有 52 行，其中 26 行是值，分成六组。

| 行 | 名称 | 它保存什么 |
| --- | --- | --- |
| 1–3 | 注释 | 这个文件的规则：地址写在这里，机密绝不写在这里 |
| 6 | `REGISTRY` | 公司 GitLab 的镜像仓库，带端口 |
| 10–12 | `NET_PREFIX`、`NET_GATEWAY`、`NET_DNS` | 私有网络：Terraform 创建的每台虚拟机都得到这三项 |
| 14–15 | `DNS_ZONE`、`PUBLIC_IP` | 只用于受管客户的可选 DNS 记录 |
| 18 | `OPS_IP` | 虚拟机 `applab`：runner 和监控 |
| 23–28 | `VSPHERE_SERVER` … `VSPHERE_NETWORK` | vSphere 把新虚拟机放在哪里：vCenter、数据中心、集群、资源池、数据存储、端口组 |
| 30 | `VSPHERE_TEMPLATE` | 每台虚拟机都从它克隆出来的模板 |
| 32 | `VSPHERE_FOLDER` | Terraform 创建的虚拟机所在的文件夹（`devops/apps`）；留空：数据中心的根目录 |
| 35 | `STAGING_HOST` | 预发布环境的公网名称：网关的一条路由 |
| 36–39 | `STAGING_VM_IP`、`_CPU`、`_MEMORY_MB`、`_DISK_GB` | staging 虚拟机的地址和规格 |
| 43–44 | `S3_ENDPOINT`、`S3_REGION` | Object Storage 的地址 |
| 46–47 | `STAGING_S3_BUCKET`、`STAGING_S3_ACCESS_KEY` | 预发布环境的存储桶，以及它的 S3 密钥的**名称** |
| 48 | `PROD_DEMO_S3_ACCESS_KEY` | 实验室 demo 的 S3 密钥的名称 |
| 52 | `GRAFANA_HOST` | 监控页面的公网名称 |

一个 S3 密钥有两半。**访问密钥**是一个名称，像登录名：它放在这里。**秘密密钥**是密码：它是一个 CI/CD 变量。这个文件只有简单的 `NAME=value` 行，因为 `scripts/lib.sh` 用一条命令就把它读进来（第 4 步）。

### `staging.yml`：预发布环境运行什么

```yaml
front: sha-ce78123c
back: sha-d07c2d11
```

重要的只有两行，第 4 行和第 5 行。每一行用**标签**指明一个镜像：`sha-` 加上构建它的那次提交的前 8 个字符。你永远不用编辑这个文件。back 和 front 的作业 `staging:bump` 在每次推送到 `dev` 之后写入自己的那一行，这次提交会启动本仓库的流水线。

### `releases/1.1.0.yml`：一对版本，冻结起来

同样的两行，放在一个版本号下面。一个发布版本，就是**一起**通过了预发布环境检查的一对版本。文件写好之后就不再改变：`1.1.0` 永远指同样的两个镜像。这个文件也不用你来写：作业 `release:record` 会提议它（第 12 步）。

### `clients/demo/instance.yml`：一个实验室

| 行 | 键 | 它说明什么 |
| --- | --- | --- |
| 3 | `name: Demo Lab` | 站点显示的名称 |
| 4 | `release: 1.1.0` | 这个实验室运行 `releases/` 里的哪个文件 |
| 7 | `vm_ip` | 实验室的虚拟机在私有网络上的地址 |
| 8–10 | `vm_cpu`、`vm_memory_mb`、`vm_disk_gb` | 这台虚拟机的规格 |
| 12 | `host` | 实验室站点的公网名称 |
| 14 | `bucket` | 实验室在 Object Storage 里的存储桶 |
| 17 | `replicas: 2` | 一次部署启动的 front 和 back 的副本数 |
| 18 | `max_replicas: 4` | 最多允许的副本数：网关认识四个端口 |

要把一个实验室换到另一个发布版本，你修改第 4 行，然后推送。“发布到生产环境”的全部动作就是这样。第 7 到 10 行就足够让 Terraform 创建这台服务器：没有别的文件描述它。

![staging 的 back 的每一项设置从哪里来](../diagrams/dcloud-03-values.zh.svg)

> **速查 — 第 2 步**
> - 📍 **`site.env`**：地址、vSphere 名称和密钥的**名称**；只填写一次
> - 🔖 **`staging.yml`**：两个标签，由 `staging:bump` 写入，绝不由你来写
> - 🧊 **`releases/X.Y.Z.yml`**：一对永不改变的版本，由 `release:record` 提议
> - 🏷️ **`clients/<lab>/instance.yml`**：实验室的虚拟机，以及 `release:`，要发布时你修改的那一行
> - ✅ **记住**：访问密钥是一个名称；秘密密钥是一个 CI/CD 变量

---

## 第 3 步 — 流水线：`.gitlab-ci.yml`

这个文件告诉 GitLab 有哪些作业，以及它们什么时候运行。它有 137 行。

| 行 | 它做什么 |
| --- | --- |
| 5–10 | `workflow`：什么时候才会有一条流水线。合并请求一条，推送到分支一条，同一次提交绝不会两条都有 |
| 13 | `stages`：流水线的各列，从左到右。`prod` 放一个实验室的按钮，`prod:demo` 放它的三个作业，`ops` 放监控 |
| 15–18 | `include`：读取 `ci/labo.yml` 一次，带上 `lab: demo`。这样就创建了实验室的四个作业（第 13 步） |
| 20–21 | `default: image`：除非作业另有说明，它在一个带有 Docker 客户端的容器里运行 |
| 23–25 | `.on-main`：一条有名字的规则。使用它的作业只在 `main` 上运行，绝不在合并请求里运行 |
| 28–33 | `.machines`：第二个共用的块：Terraform 镜像，再加上 Ansible、SSH、`curl` 和 `jq`。创建或准备机器的作业使用它（`extends`） |
| 35–39 | `validate`：每条流水线都运行。工作只有一行：`sh scripts/validate.sh` |
| 41–53 | `prepare`：等待镜像，然后把 `tags.env` 发布为一份 **dotenv 报告**：GitLab 把它的各行变成后续作业的变量 |
| 58–65 | `infra:staging`：让 staging 虚拟机存在并且准备就绪（第 7 到 9 步） |
| 67–83 | `deploy:staging`：等待 `prepare` 和 `infra:staging`（`needs`），加上一个 SSH 客户端，然后是一个脚本 |
| 85–103 | `e2e:staging`：一个脚本；它的结果保留 7 天，显示在流水线的 **Tests** 标签页里 |
| 107–120 | `release:record`：一个手动作业，在一个带有 `curl` 和 `jq` 的小型 Alpine 镜像里运行 |
| 124–137 | `ops:apply`：一个手动作业，独占一列；`needs: []` 让它不用等待任何其他作业就能开始 |

有四个词在每个作业里都会出现：

| 词 | 含义 |
| --- | --- |
| `tags: [staging-runner]` | 哪个 runner 可以接这个作业。另一份指南的第 8 步把这些标签给了 `applab` 的 runner |
| `rules: !reference [.on-main, rules]` | “使用名为 `.on-main` 的规则”：只改一处，所有作业都跟着变 |
| `resource_group: staging` | 两条流水线绝不会同时运行这个作业：第二条会等待 |
| `after_script: rm -rf …/.docker-config` | 删除作业写下的镜像仓库登录信息，即使作业失败了也删除 |

有两个作业可以用退出码 3 结束，这时 GitLab 显示的是警告，不是失败：一个是 `e2e:staging`，在一条更新的流水线替换了它那一对版本时（第 11 步）；另一个是 `release:record`，在点击它却没有给出版本时（第 12 步）。`release:record` 是可选的（它的规则里写着 `allow_failure: true`）：它的任何失败也都是橙色的，所以要看它的日志。

![deploy-cloud 的流水线：预发布环境六个作业，实验室四个，监控一个](../diagrams/dcloud-02-pipeline.zh.svg)

> **速查 — 第 3 步**
> - 🧱 **阶段**：`validate` → `prepare` → `infra` → `deploy` → `e2e` → `release` → `prod` → `prod:demo` → `ops`
> - 🔀 **在合并请求上**：只有 `validate` · **在 `main` 上**：全部
> - 🔗 **`needs`**：它列出的作业一变绿，这个作业就开始
> - 🖐️ **三个手动作业**：`release:record`、`demo:lancer`、`ops:apply`
> - ✅ **记住**：每个作业只有一行，`sh scripts/<something>.sh`：工作都在脚本里

---

## 第 4 步 — 工具箱：`scripts/lib.sh`

每个脚本都以 `. scripts/lib.sh` 开头。这个点的意思是“读取这个文件，就像它的各行写在这里一样”：脚本就得到了下面所有的名称和工具。这个文件有 132 行。

| 行 | 名称 | 它提供什么 |
| --- | --- | --- |
| 5 | `. ./site.env` | `site.env` 里的每个地址都变成一个变量。所以那个文件只用简单的 `NAME=value` |
| 6 | `REGISTRY_GROUP` | `app-lab`，存放镜像的那个组 |
| 9–11 | `yaml_get FILE KEY` | 一行 `key: value` 的值。`yaml_get staging.yml front` 打印 `sha-ce78123c` |
| 14–16 | `title TEXT` | 在作业日志里打印 `===== TEXT =====`，让你看出是哪一步出了问题 |
| 19–26 | `registry_login` | 用只读的**部署令牌**（deploy token）让 Docker 登录镜像仓库，登录信息保存在作业自己的文件夹里 |
| 30 | `GATEWAY_SLOTS=4` | 网关为每个实验室列出四个端口：一个 front 的副本数绝不能超过它 |
| 35–43 | `deploy_ssh_setup` | 在作业里安装用户 `deploy` 的 SSH 密钥 |
| 46–50 | `ansible_setup NAME IP` | 同样的事，然后写入一份**清单（inventory）**：一个只有一行的文件，告诉 Ansible 机器在哪里 |
| 53–58 | `labs` | 打印各个实验室的名称：也就是 `clients/` 里的文件夹 |
| 61–64 | `STAGING_DB_NAME`、`db_name LAB` | 数据库的名称：`app_staging`，以及实验室 `demo` 的 `app_demo` |
| 68–70 | `site_get HOST PATH` | 像访客一样获取 `https://HOST/PATH`；遇到错误页面就失败 |
| 73–75 | `site_code HOST PATH` | 同样的请求，但只打印状态码（200、404……） |
| 79–81 | `s3_status KEY SECRET BUCKET` | 用那个密钥向存储请求“列出这个存储桶”：200 表示允许，403 表示拒绝 |
| 84–86 | `s3_keys KEY SECRET BUCKET` | 列出一个存储桶里 `documents/` 下面的文件 |
| 94–132 | `vm_terraform …` | 用 Terraform 创建或更新一台虚拟机（第 7 步） |

**`yaml_get`，逐词解释**（第 10 行）。`sed -n "s/^front:[[:space:]]*//p"` 只保留以 `front:` 开头的那一行，并去掉这个开头。`head -n 1` 保留第一个匹配。第二个 `sed` 去掉行尾的注释和引号。所以事实文件只使用扁平的 `key: value` 行：三条小命令就能读取它们，任何作业都不需要 YAML 工具。

**`deploy_ssh_setup`，逐行解释。**

| 行 | 它做什么 |
| --- | --- |
| 36 | 变量 `PROD_DEPLOY_SSH_KEY` 缺失时，用一条清楚的消息停止作业 |
| 37 | 在作业的容器里创建文件夹 `~/.ssh` |
| 39 | 把密钥复制到那里，去掉空行，并以一个换行符结尾：没有它，SSH 会拒绝这个密钥 |
| 40 | `chmod 600`：只有所有者可读。别人能读的密钥，SSH 会拒绝 |
| 41 | 写入一份 SSH 配置：以 `deploy` 身份连接，使用这个密钥，并信任第一次遇到的主机 |

**`: "${NAME:?message}"`** 在很多脚本里出现。它的意思是：“如果 `NAME` 为空，就在这里停止，并打印这条消息”。这样，作业会在第一行就失败，并给出一句话，而不是晚些时候留下一个谜。

> **速查 — 第 4 步**
> - 📎 **`. scripts/lib.sh`**：每个脚本的第一行工作；它读取 `site.env`
> - 🔍 **`yaml_get FILE KEY`**：读取事实文件里的一个值
> - 🔑 **`deploy_ssh_setup`、`ansible_setup`**：作业从此能以 `deploy` 身份连到一台虚拟机
> - 🧪 **`s3_status`**：“这个密钥能打开那个存储桶吗？”：答案是 200 或 403
> - ✅ **记住**：`: "${NAME:?…}"` 在变量缺失时让作业尽早停止

---

## 第 5 步 — `scripts/validate.sh`：不需要任何服务器的检查

作业 `validate` 在每次推送和每个合并请求上运行这个脚本。它不需要任何机密，也不连接任何服务器，所以在任何分支上运行都是安全的。`validate` 变红会阻止合并。129 行。

| 行 | 它做什么 |
| --- | --- |
| 5 | `set -eu`：在第一条失败的命令处停止（`e`），在第一个不存在的变量处停止（`u`） |
| 8–9 | 一个计数器，以及 `fail`：打印 `ERROR: …` 并加一。脚本继续运行，好一次显示**所有**错误 |
| 11–13 | `result`：只有当 `NAME` 没有增加错误时，才打印 `NAME ok` |
| 14 | `tag_ok`：标签必须是 `sha-` 加 8 个字符的样子，或者是 `vX.Y.Z` |
| 17–22 | **`site.env`**：如果 `example.com`、`xxxxxxxx` 或 `replace-with` 还留在 `site.env` 或某个实验室文件的某个值里，就失败 |
| 24–30 | **`staging.yml`**：两行都存在，并且都是有效的标签。`latest` 会被拒绝 |
| 32–40 | **`releases/`**：每个发布版本文件都有两个有效的标签 |
| 43–44 | 两个小测试：`ip_ok`（四个数字和三个点）和 `number_ok`（一个数字，并且不小于某个值） |
| 46–48 | 记下已经被占用的名称、地址和存储桶，用来拒绝重复使用其中之一的实验室 |
| 52–66 | **网络和 staging 虚拟机**：四个地址、前缀、虚拟机的规格，并且没有空着的 `VSPHERE_…` 行 |
| 68–104 | **`clients/`**：每个实验室检查一遍，细节见下文 |
| 106–107 | `compose/` 里的任何镜像都不能使用标签 `latest` |
| 109–122 | 对五个 Compose 文件运行 `docker compose config -q`，使用假的值：文件里的拼写错误在这里就被抓住 |
| 124–129 | 有一个或多个错误：打印错误数，并以 `exit 1` 结束，作业因此变红 |

**对一个实验室的检查**（第 69–104 行）：

| 行 | 它拒绝 |
| --- | --- |
| 74–76 | 缺少 `name`、`release`、`vm_ip`、`vm_cpu`、`vm_memory_mb`、`vm_disk_gb`、`host` 或 `bucket` 的实验室文件 |
| 77–78 | 在 `releases/` 里没有对应文件的 `release:` |
| 81–83 | 不是主机名、或者已经被另一个站点使用的 `host` |
| 84–86 | 不是地址、或者已经被网关、`applab`、staging 或另一个实验室占用的 `vm_ip` |
| 87–89 | 没有 CPU、内存少于 2048 MB 或磁盘少于 20 GB 的虚拟机 |
| 90–93 | 名称被 S3 拒绝的 `bucket`，或者另一个环境已经在用的存储桶 |
| 96–101 | 不满足 1 ≤ `replicas` ≤ `max_replicas` ≤ 4 的 `replicas` 和 `max_replicas` |
| 102 | 在 `.gitlab-ci.yml` 里没有 `include` 的实验室：它会没有按钮 |

在你的 PC 上，在 `repos\deploy-cloud` 里运行它，和流水线的做法完全一样：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh scripts/validate.sh
```

在一份全新的副本上，它以 `1 error(s).` 结束：原因是 `site.env` 里的示例值。这正说明检查在起作用。

> **速查 — 第 5 步**
> - 🛡️ **在哪里运行**：每次推送和每个合并请求；不需要机密，不需要服务器
> - 🧮 **统计错误**：它把错误全部显示出来，然后只失败一次
> - 🚫 **拒绝**：示例值、`latest`、不存在的发布版本、两台虚拟机共用一个地址、两个站点共用一个名称或存储桶
> - ✅ **记住**：事实文件里的错误在这里就被拦住，到不了任何服务器

---

## 第 6 步 — `scripts/staging-wait-images.sh`：作业 `prepare`

`staging:bump` 只要有**一个**镜像推送完成，就会在这里提交。另一个镜像可能还在构建。这个脚本等待两个镜像都就绪。33 行。

| 行 | 它做什么 |
| --- | --- |
| 9–10 | 用 `yaml_get` 读取 `staging.yml` 的两个标签 |
| 11 | 缺少其中一个时停止 |
| 14 | `registry_login`：作业现在可以向镜像仓库查询了 |
| 16 | 最长等待时间：600 秒，除非变量 `WAIT_MAX_SECONDS` 另有规定 |
| 18–19 | 为两个镜像分别拼出完整名称：镜像仓库、组、名称、标签 |
| 20 | `docker manifest inspect`：问镜像仓库“你有这个镜像吗？”，但不下载它 |
| 21–24 | 等得太久：说明缺的是哪个镜像，然后失败 |
| 25–27 | 否则说明自己正在等待，休眠 15 秒，再问一次 |
| 32 | 把 `FRONT_TAG`、`BACK_TAG` 和 `STAGING_HOST` 写入 `tags.env` |

`tags.env` 就是 `.gitlab-ci.yml` 里的 **dotenv 报告**：`deploy:staging`、`e2e:staging` 和 `release:record` 以变量的形式收到这三个名称。这一对版本只在这里读取**一次**，流水线后面的每个作业都使用同一对版本。

> **速查 — 第 6 步**
> - ⏳ **等待** `staging.yml` 的两个镜像，最多 10 分钟
> - 📨 **交出** `FRONT_TAG`、`BACK_TAG`、`STAGING_HOST`，通过 `tags.env`
> - 🔴 **变红并显示 `still missing`**：back 或 front 的某个 `image:build` 作业还没变绿；等它变绿后重试 `prepare`
> - ✅ **记住**：一条流水线，一对版本，只读取一次

---

## 第 7 步 — 从模板得到一台虚拟机：`terraform/`

**Terraform** 是这样一个工具：它读取一份“应该存在什么”的描述，与实际存在的东西比较，然后补上差异。这份描述在 `terraform/` 里；在这里它只描述虚拟机，别的什么都不描述。

### `terraform/modules/instance/main.tf`：一台虚拟机的配方

**模块**是一份可以多次使用的配方。这一份创建**一台**虚拟机。153 行，分成三个部分。

**第 1 部分，第 8–68 行：虚拟机第一次启动时读取的文本。** 模板是 Ubuntu 的**云镜像**。它里面有一个程序 **cloud-init**，只在第一次启动时运行一次，按一段文本说的去做。这段文本由 Terraform 来写。

| 行 | 这段文本说什么 |
| --- | --- |
| 10–25 | 网络：不用 DHCP，使用这个固定地址、这个网关、这个 DNS 服务器，用在名称以 `en` 开头的网卡上 |
| 30 | 虚拟机的主机名 |
| 33–40 | 一个用户 `deploy`：属于 `sudo` 组并且提权时不用输入密码，自己没有密码（`lock_passwd`），只允许一个 SSH 密钥 |
| 41–42 | 不能用密码登录，不能以 `root` 身份登录 |
| 44–61 | 要写入的三个文件：SSH 加固、“不要再动网络”，以及第 10–25 行的网络设置 |
| 62–65 | 两条命令：删除默认的网络文件，应用我们自己的 |

这段文本里只有密钥的**公开**那一半。`yamlencode`（第 10 行和第 29 行）把 Terraform 的值转成 YAML，所以不会有引号放错位置。

**第 2 部分，第 71–98 行：六次查找。** 每个 `data` 块按名称向 vSphere 查询一样东西：数据中心、集群、资源池、数据存储、网络、模板。`site.env` 里写错的名称会在这里失败，消息里带着这个名称。

**第 3 部分，第 101–153 行：虚拟机。**

| 行 | 它做什么 |
| --- | --- |
| 102–110 | 它的名称、一条写着“由 Terraform 创建”的备注、它放在哪里、它的 CPU 和内存，以及从模板复制过来的三项设置 |
| 115 | 不花很长时间等待虚拟机的地址：下一个作业自己会等待 SSH |
| 117–120 | 一块网卡，接在私有端口组上 |
| 124–126 | 保留虚拟光驱：第 1 部分的文本就是通过它到达虚拟机的 |
| 128–132 | 磁盘：按要求的大小，绝不小于模板的磁盘，并且是精简置备（只占用它实际用到的空间） |
| 134–137 | `clone`：复制模板 |
| 140–146 | `vapp properties`：把虚拟机的名称和那段文本交给它，文本用 base64 编码 |
| 148–152 | `ignore_changes`：虚拟机一旦存在，文本或模板的改动就不起任何作用。cloud-init 只运行过一次；要重新配置，用 Ansible |

`variables.tf` 列出这份配方需要什么；`versions.tf` 指明与 vSphere 通信的插件（`vmware/vsphere`）。

### `terraform/vm/`：这份配方，用于预发布环境和每个实验室

`main.tf` 有 43 行。

| 行 | 它做什么 |
| --- | --- |
| 6–18 | Terraform 自身的设置。`backend "http" {}` 的意思是：把**状态**保存在一台 Web 服务器上，这台服务器就是 GitLab |
| 21–26 | 到 vCenter 的连接：它的地址、一个用户和一个密码 |
| 28–35 | 调用模块一次 |
| 37–43 | 返回虚拟机的名称和地址 |

**状态**是 Terraform 对自己创建过什么的记忆。没有它，第二次运行会试图再创建一次虚拟机。同一个文件夹既用于预发布环境，也用于每个实验室：各自在 GitLab 里有**自己的状态**（`staging`、`demo`），所以它们绝不会混在一起。

### `vm_terraform`，在 `scripts/lib.sh` 里：一个函数运行全部

| 行 | 它做什么 |
| --- | --- |
| 95–96 | vSphere 用户、它的密码或部署密钥缺失时停止 |
| 98–101 | 告诉 Terraform 它的状态在哪里：在这个 GitLab 项目里，用交给它的那个名称，有作业使用时会被锁住 |
| 103–107 | `TF_VAR_…`：向 Terraform 传值的方式。虚拟机的地址和规格，以及七个 vSphere 名称，作为两小段 JSON 文本传递 |
| 110–112 | `ssh-keygen -y`：从私钥算出公钥。私钥绝不离开作业 |
| 116 | `terraform init`：下载 vSphere 插件，并连接到状态 |
| 117 | `terraform plan`：计算会有什么变化，并保存到文件 `tfplan`。此时还没有改动任何东西 |
| 118–121 | 把计划转成 JSON，用 `jq` 数出变更数和销毁数；用一句简单的话说出来 |
| 124 | 模式 `plan`：停在这里，绿色 |
| 125 | 没有变化：没有什么可应用的 |
| 126–129 | 计划要销毁或替换虚拟机：作业**拒绝**，除非启动时带了 `PROD_REPLACE_VM=1`。数据库就在这台虚拟机上 |
| 130 | 否则运行 `terraform apply tfplan`：完全按计划所说的去做 |

> **速查 — 第 7 步**
> - 🧬 **模块 `instance`**：克隆模板，交给它一段文本；其余的由 cloud-init 在第一次启动时完成
> - 👤 **一台新虚拟机有**：一个用户 `deploy`、一个密钥、一个固定地址，不能用密码登录
> - 🧠 **状态**：保存在 GitLab 里（📍 **deploy › Operate › Terraform states**），每个环境一份
> - 🧯 **会销毁虚拟机的计划**会被拒绝：作业停止并告诉你
> - ✅ **记住**：`plan` 展示，`apply` 执行；作业总是先展示

---

## 第 8 步 — 一台为站点准备好的虚拟机：`staging-infra.sh` 和 `ansible/socle.yml`

### `scripts/staging-infra.sh`：作业 `infra:staging`

37 行，三个部分。

| 行 | 它做什么 |
| --- | --- |
| 12–13 | 某个密码或预发布环境的 S3 秘密密钥缺失时停止 |
| 16 | **1. 虚拟机**：`vm_terraform app-staging staging …`，使用 `site.env` 里的地址和规格，模式是 `appliquer` |
| 19–20 | **2. Ansible**：为 `app-staging` 准备 SSH 和清单（inventory） |
| 22 | 导出两个数据库密码：Ansible 从环境里读取它们 |
| 23 | 运行 playbook `ansible/socle.yml`，带上数据库的名称和 `applab` 的地址 |
| 28–31 | **3. 隔离**：预发布环境的 S3 密钥能列出预发布环境的存储桶（状态码 200） |
| 32–37 | 对每个实验室：同一个密钥访问实验室的存储桶得到 403。否则作业失败 |

第 28–37 行检验一个承诺。策略说“这个密钥只能打开这个存储桶”；作业在每条流水线上用密钥本身去试。数据库不需要这样的检验：每个数据库都是它自己那台虚拟机上的一个容器，没有向其他虚拟机开放任何端口。

### `ansible/socle.yml`：每台虚拟机都需要的东西

**Ansible** 通过 SSH 连接到一台机器，按顺序运行一串**任务**。一个写着任务的文件就是一个 **playbook**。每个任务说明什么必须为真；已经为真的任务什么都不改，所以 playbook 可以在每条流水线上再运行一次。“Socle”是法语，意思是“底座”。93 行；`become: true`（第 7 行）的意思是“以 root 身份运行，使用 `sudo`”。

| 行 | 任务 |
| --- | --- |
| 12–14 | 最多等待 5 分钟，直到虚拟机接受 SSH：Terraform 刚刚创建了它 |
| 16–19 | 等到 cloud-init 完成它的第一次启动 |
| 21–23 | 读取关于虚拟机的几项信息（它的 Ubuntu 版本） |
| 27–37 | 让软件包源使用 HTTPS，有改动时刷新软件包列表 |
| 39–46 | 软件包服务器 30 秒没有应答时，放弃等待它 |
| 48–57 | 安装 `docker.io`、`docker-compose-v2`、`curl` 和 `ca-certificates` |
| 60–64 | 把 `deploy` 加入组 `docker`：`deploy:staging` 以这个用户的身份发送它的 Docker 命令 |
| 66–72 | 创建 `/opt/app`，所有者是 `deploy` |
| 74–78 | 写入一条登录消息，说明这台服务器是什么 |
| 80–83 | 运行 `docker compose version`：证明 Docker 已经就绪 |
| 85–86 | 包含 `tasks/localdb.yml`：数据库（第 9 步） |
| 88–89 | 包含 `tasks/agent.yml`：监控代理（第 14 步） |
| 91–93 | 一句话：虚拟机准备好了 |

`ansible/ansible.cfg`（9 行）定下四个习惯：遇到新的主机密钥不提问，安静地选择 Python，输出易读，以及 `pipelining`，它让每个任务更快。

![infra:staging：从模板到一台准备就绪的虚拟机](../diagrams/dcloud-06-vm-birth.zh.svg)

> **速查 — 第 8 步**
> - 🪜 **`infra:staging`**：Terraform（虚拟机）→ Ansible（底座）→ S3 隔离的证明
> - 🧱 **`socle.yml`**：等待虚拟机，然后是 Docker、`/opt/app`、数据库、代理
> - 🔁 **每条流水线**都再运行它一次：一台已经就绪的虚拟机大约花一分钟
> - ✅ **记住**：没有人登录上去准备服务器

---

## 第 9 步 — 虚拟机自己的数据库：`compose/mysql` 和 `db-backup.sh`

### `compose/mysql/compose.yml`

**Compose** 根据一个文件启动容器。这个文件只启动一个容器。33 行。

| 行 | 它做什么 |
| --- | --- |
| 5 | `name: app-mysql`：一个独立的项目，与站点的项目分开。重新部署站点绝不会重启数据库 |
| 9–10 | MySQL 镜像，版本固定；崩溃或重启之后，Docker 会重新启动它 |
| 12 | MySQL 管理员 `root` 的密码 |
| 15–17 | 在**最初那一次**启动时，MySQL 创建这个数据库和这个用户；这个用户在这个数据库上什么都能做，在别处什么都不能做 |
| 18 | MySQL 为它的数据保留多少内存：256 MB，除非另有指定 |
| 20 | 数据放在**虚拟机的**文件夹 `/srv/app-mysql/data` 里：容器没了，数据还在 |
| 22–24 | 不发布任何端口。只有网络 `app-db` 里的容器能连到它，用的名称是 `mysql` |
| 25–29 | 健康检查：每 10 秒问一次“你有应答吗？” |
| 31–33 | 网络有一个固定的名称 `app-db`，这样站点的 Compose 文件就能加入它 |

### `ansible/tasks/localdb.yml`：安装它

85 行，七个任务。

| 行 | 任务 |
| --- | --- |
| 3–16 | 创建五个文件夹。`/srv/app-mysql/data` 属于用户 999，也就是镜像里的 `mysql` |
| 18–24 | 把 Compose 文件复制到 `/opt/app-mysql` |
| 26–33 | 根据 `templates/mysql.env.j2` 写入 `/opt/app-mysql/.env`：两个密码，从作业的环境里读取；`no_log` 让它们不出现在日志里 |
| 35–40 | `docker compose up -d --wait`：启动数据库，并等到它健康 |
| 42–48 | 把 `scripts/db-backup.sh` 复制到 `/usr/local/lib/app-lab/` |
| 50–78 | 向 **systemd** 描述两样东西（systemd 是在 Linux 机器上启动一切的程序）：一个服务（“运行备份脚本”）和一个定时器（“每晚 02:30”） |
| 80–85 | 打开定时器 |

### `scripts/db-backup.sh`：备份

这个脚本不在作业里运行：Ansible 把它安装**在虚拟机上**，由定时器在那里启动它。57 行。

| 行 | 它做什么 |
| --- | --- |
| 12–13 | `set -eu`，以及 `umask 077`：它创建的文件只有 root 可读 |
| 15–16 | 备份的种类：`daily` 或 `pre-migrate`；其他的一律拒绝 |
| 18–24 | 从 `/opt/app-mysql/.env` 读取数据库的名称和要保留的备份数。这个文件只被读取，绝不被执行 |
| 26–27 | 文件放在哪里：`/srv/app-mysql/backups/<kind>/<database>-<date>-<time>.sql.gz` |
| 32–37 | `metric`：为监控写下两个数字：“上一次运行是什么时候结束的”和“它成功了吗” |
| 38 | `fail`：一条错误消息，删除没写完的文件，写下“它失败了”这个数字 |
| 40 | 数据库的容器不存在时停止 |
| 44–46 | `mysqldump` 在容器**内部**运行，使用容器已经持有的密码。`--single-transaction` 复制时不阻塞站点。结果被压缩到一个名为 `.tmp` 的文件里 |
| 47–48 | 两项检查：文件是一个有效的压缩文件，并且它的最后一行写着 `Dump completed` |
| 49 | 这之后文件才得到最终的名称：带有最终名称的文件一定是一份完整的备份 |
| 52–54 | 轮换：每日备份超过 7 份（`pre-migrate` 这一种超过 5 份）时，删除最旧的 |
| 56–57 | 写下“它成功了”，并说明文件在哪里 |

备份和数据库在同一台虚拟机上。它们能防住一次坏的迁移或一行被删掉的数据；防不住整台虚拟机的丢失。

> **速查 — 第 9 步**
> - 🗄️ **每台虚拟机一个 MySQL**：项目 `app-mysql`，数据在 `/srv/app-mysql/data`，在网络 `app-db` 上以 `mysql` 这个名称访问
> - 🌙 **每晚 02:30**：`/srv/app-mysql/backups/daily/`，保留最近 7 份
> - 🧷 **每次迁移之前**：`/srv/app-mysql/backups/pre-migrate/`，保留最近 5 份
> - 📈 **两个数字**在每次运行后送到监控
> - ✅ **记住**：放在同一台虚拟机上的备份只算半个备份：把它复制到别处

---

## 第 10 步 — 部署预发布环境：`compose/staging` 和 `staging-deploy.sh`

### `compose/staging/compose.yml`：两个容器

46 行，两个服务。

| 行 | 它做什么 |
| --- | --- |
| 6 | `name: app-staging`：这个组的名称。容器是 `app-staging-back-1` 和 `app-staging-front-1` |
| 10 | back 的镜像：镜像仓库、`app-lab/back` 和标签。标签缺失时，`${BACK_TAG:?BACK_TAG required}` 让 Compose 停止 |
| 11 | `init: true`：一个很小的首进程，负责转发停止信号，让容器立刻停止 |
| 12 | `restart: unless-stopped`：崩溃或虚拟机重启之后，Docker 会重新启动它 |
| 14–15 | `APP_ENV`、`BRAND_NAME`：站点怎样称呼自己 |
| 17 | `DATABASE_URL`：一行，包含用户、密码、主机 `mysql`、端口和数据库 |
| 19–23 | 五个 `S3_…` 设置：地址、区域、存储桶和密钥的两半 |
| 24 | back 加入两个网络 `internal` 和 `db`，并且**不**发布任何端口：虚拟机外面的任何东西都连不到它 |
| 30 | front 的镜像 |
| 33 | `API_BASE: http://back/api/v1/`：front 用服务名调用 back；Docker 把 `back` 变成一个地址 |
| 36 | `depends_on: [back]`：先启动 back |
| 37–38 | `ports: "3000:3000"`：虚拟机唯一的门。网关把预发布环境的访客送到这里 |
| 39 | front 只加入 `internal`：它连不到数据库 |
| 41–46 | 两个网络。`db` 是 `external` 的：它已经存在，由数据库的项目创建（第 9 步） |

每个 `${NAME}` 都由下面的脚本填入，值来自第 2 步那张图里的三个来源。

### `scripts/staging-deploy.sh`：作业 `deploy:staging`

| 行 | 它做什么 |
| --- | --- |
| 10–11 | 缺少某个标签或数据库密码时停止 |
| 12 | `export`：让 Compose 能看到标签和镜像仓库 |
| 14 | 数据库设置：名称是 `app_staging`，密码来自 CI/CD 变量 |
| 16–17 | 存储设置，来自 `site.env` 和 CI/CD 变量 |
| 18 | 一个简写：`$COMPOSE` 就是 `docker compose -p app-staging -f compose/staging/compose.yml` |
| 21 | `deploy_ssh_setup`：作业现在能以 `deploy` 身份连接了 |
| 22 | **`DOCKER_HOST="ssh://deploy@$STAGING_VM_IP"`**：从这一行起，每条 `docker` 命令都通过 SSH 传送，由 staging 虚拟机的 Docker 执行 |
| 23–24 | `docker version`：第一次调用，用来在 SSH 或 Docker 没有应答时，用一句清楚的话失败 |
| 26–28 | **1/4 拉取**：登录镜像仓库，在 staging 虚拟机上下载两个镜像 |
| 32–34 | **2/4 迁移**：启动**新** back 的一个一次性容器，在里面运行 `php bin/migrate.php` |
| 37–39 | **3/4 启动**：`up -d` 只重建镜像或设置有变化的容器；`ps` 列出它们 |
| 42–55 | **4/4 检查**：请求 `https://<STAGING_HOST>/versions`，最多 30 次，每次间隔 2 秒，直到两个标签都是新的 |
| 48–52 | 60 秒后仍不成功：打印最后一次应答、一条关于网关的提示、最后 30 行日志，然后失败 |
| 59–60 | 在 back 的容器内部请求 `/api/v1/health?db=1&storage=1`：只有它能连到自己的数据库和存储桶时才是 200 |
| 62 | 绿色作业的最后一行：预发布环境提供的是什么版本，在哪里 |

**为什么是这个顺序。** 在第 1/4 步和第 2/4 步期间，旧容器仍在为站点提供服务。下载失败，或者迁移失败，都会在任何东西重启之前停止作业：预发布环境保持原来的版本。只有第 3/4 步才改变访客看到的内容。

**为什么检查要经过网关。** `site_get` 通过 HTTPS 请求公网名称。所以一个绿色的作业证明了整条路径：DNS 记录、pfSense、它的证书、它的路由、虚拟机的 3000 端口、front、back。

![deploy:staging 的四个步骤：旧版本一直服务到第 3 步](../diagrams/dcloud-04-staging-deploy.zh.svg)

> **速查 — 第 10 步**
> - 🚪 **一个端口**：front 的 3000；back 只能从 front 访问，数据库只能从 back 访问
> - 🛰️ **`DOCKER_HOST=ssh://deploy@…`**：作业在 `applab` 上，容器在 `staging` 上启动
> - 🔢 **四个步骤**：拉取 → 迁移 → 启动 → 检查
> - 🧷 **安全的顺序**：迁移通过之前，什么都不会重启
> - ✅ **记住**：检查请求的是公网名称：它连网关也一起测试了

---

## 第 11 步 — `scripts/staging-e2e.sh`：以访客身份做 21 项检查

“e2e”的意思是端到端（end to end）：脚本像真人一样使用站点，经过网关。`e2e:staging` 变红**不会**撤销部署；它告诉你预发布环境坏了。150 行。

| 行 | 它做什么 |
| --- | --- |
| 8 | 只有 `set -u`，没有 `-e`：一项检查失败不能让脚本停止，后面的检查照样运行 |
| 13–18 | 站点的名称、一个结果文件夹、三个计数器 |
| 20–31 | `run NAME COMMAND`：运行一项检查，打印 `ok` 或 `FAIL`，并在报告里加一行 |
| 35–51 | `replaced_by_newer_pair`：读取 `main` 上**此刻**的 `staging.yml`，说明它要求的是不是另一对版本 |
| 56–63 | 测试网关本身的两个函数 |
| 66–75 | 运行这两项检查，然后是首页的六项检查 |
| 78–80 | 数据库的一项检查：两次浏览之间，访问计数器正好加一 |
| 83–120 | 文档检查用到的工具：一个临时文件夹、三个小文件，以及每项检查一个小函数 |
| 123–134 | 文档的十二项检查 |
| 139–145 | 有失败，但这一对版本已被替换：写一份说明“已跳过”的报告，并以退出码 3 结束 |
| 147–150 | 写入 JUnit 报告，只有在没有任何检查失败时才以绿色结束 |

**21 项检查**：

| 行 | 检查数 | 它们证明什么 |
| --- | --- | --- |
| 66–67 | 2 | 普通 HTTP 被重定向到 HTTPS；网关不认识的名称得不到任何站点 |
| 69–75 | 6 | 首页有应答，证书受信任，显示 `staging`，显示两个标签，能连到 back 和数据库 |
| 80 | 1 | 一次访问被写入数据库，并被读回来 |
| 123–128 | 6 | 文档页面能打开；一个文件被上传、被列出、出现在预发布环境的存储桶里、下载回来完全相同，并且以下载的方式提供 |
| 129–130 | 2 | 标题可以修改；新文件替换存储桶里的旧文件 |
| 131–132 | 2 | `.php` 文件被拒绝；空标题被拒绝 |
| 133–134 | 2 | 文档可以删除；它的文件从存储桶里消失 |

**退出码 3。** 两次相隔很近的推送会产生两条流水线。第二条可能在第一条的部署和它的检查之间完成部署。这样第一条流水线测试的就是一个已经不再运行它那一对版本的站点，并且毫无理由地失败。第 139–145 行发现这种情况，不做任何判断，以 3 结束。`.gitlab-ci.yml` 把这个退出码显示为警告。要看的是较新那条流水线的检查。

**在哪里看结果。** 📍 **deploy › Build › Pipelines › the pipeline › Tests**：每项检查一行，来自文件 `e2e-results/junit.xml`。

> **速查 — 第 11 步**
> - 🧍 **以访客身份**：每个请求都经过网关，走 HTTPS
> - 🧾 **21 项检查**：网关 2 · 首页 6 · 数据库 1 · 文档 12
> - 🟠 **橙色（退出码 3）**：一条更新的流水线替换了这一对版本；去看那一条
> - 🔴 **红色**：预发布环境已部署，但坏了；报告会说明是哪项检查
> - ✅ **记住**：e2e 只报告，不回滚

---

## 第 12 步 — `scripts/release-record.sh`：一对测试过的版本得到名称

发布版本文件里放的，必须是**一起**测试过的一对版本。最可靠的办法，是让测试过它的那条流水线来写这个文件。这个手动作业做的就是这件事，它排在 `e2e:staging` 之后。49 行。

| 行 | 它做什么 |
| --- | --- |
| 11 | 标签缺失时停止：它们来自 `prepare`，就是这条流水线部署并测试过的那一对版本 |
| 12–16 | 启动时没有变量 `RELEASE`：说明该怎么做，并以退出码 3 结束。误点一下什么都不会改变 |
| 17 | `RELEASE` 必须是 `1.2.0` 这样的形式 |
| 18 | 拒绝文件已经存在的版本：发布版本永不改变 |
| 19 | 需要流水线机器人的令牌 `DEPLOY_REPO_TOKEN` |
| 26–29 | `api`：向 GitLab 发送一个请求，并返回状态码 |
| 31–33 | 写出这个两行的文件，带一条指明本流水线的注释，并在日志里显示它 |
| 36–41 | 请 GitLab 做**新分支上的一次提交**：分支是 `release-1.2.0`，从 `main` 切出，这次提交加入这个文件 |
| 43–47 | 开一个从这个分支到 `main` 的**合并请求** |
| 48–49 | 打印链接 |

这个作业自己不往 `main` 上写。`validate` 在合并请求上运行，再由一个人点击 **Merge**：和任何修改走的是同一条路。

> **速查 — 第 12 步**
> - ▶️ **`release:record`** 带上 `RELEASE=1.2.0`（📍 **Run job with variables**）
> - 📄 **结果**：一个加入 `releases/1.2.0.yml` 的合并请求
> - 🟠 **橙色**：点击时没有 `RELEASE`：什么都没有做
> - ✅ **记住**：文件里的这一对版本，正是这条流水线测试过的那一对

---

## 第 13 步 — 实验室的按钮：`ci/labo.yml`、`prod-chaine.sh`、`deployer.yml`

预发布环境自动跟随 `main`。实验室只有在有人点击时才会变化。只有一个例外，而且除非 `instance.yml` 写了 `autoscale: on`，否则是关闭的：一条定时流水线可以改变它的虚拟机数量，由第五个作业 `demo:autoscale` 代替按钮（[在 vSphere 上自动扩缩容](AUTOSCALE-VMS.zh.md)）。

### `ci/labo.yml`：一个模板生成四个作业

这个文件为每个实验室包含一次。凡是写着 `$[[ inputs.lab ]]` 的地方，GitLab 都写入实验室的名称：使用 `lab: demo` 时，作业就是 `demo:lancer`、`demo:infra`、`demo:socle` 和 `demo:deployer`。70 行。

| 行 | 它做什么 |
| --- | --- |
| 7–11 | `spec: inputs`：这个文件接受一个值 `lab`，由小写字母、数字和短横线组成 |
| 13–26 | `.labo-demo`：四个作业共有的部分。Terraform 镜像、标签 `deploy-runner`，以及在每个脚本之前加上的 Ansible、SSH 和 `jq` |
| 19 | `resource_group: prod-demo`：一个实验室绝不会同时运行两次；两个实验室可以并排运行 |
| 28–43 | **`demo:lancer`**：`when: manual`（第 33 行）让它成为一个按钮 |
| 36–39 | 在碰任何东西之前，按钮再运行一次 `validate.sh`、`terraform fmt -check` 和 Ansible 的语法检查 |
| 40 | 然后是 `lancer-mode.sh`，它写入文件 `lancer.env` |
| 41–43 | 把 `lancer.env` 保留为**产物（artifact）**：后面的三个作业会收到它 |
| 51–55 | **`demo:infra`**：等待按钮（`needs`），然后运行 `prod-chaine.sh demo infra` |
| 57–61 | **`demo:socle`**：等待 `infra`，然后运行 `prod-chaine.sh demo socle` |
| 63–70 | **`demo:deployer`**：等待 `socle`，然后运行 `prod-chaine.sh demo deployer`；`action: start` 在环境 `prod-demo` 里记录一次部署 |

### `scripts/lancer-mode.sh`：这次启动的模式

19 行。它把你在按钮上输入的内容变成一个文件。

| 行 | 它做什么 |
| --- | --- |
| 9 | 模式是 `appliquer`（法语，意思是“应用”），除非你另有指定 |
| 10 | 带上变量 `PLAN_SEULEMENT=1` 时，模式是 `plan`：只展示，什么都不应用 |
| 12–16 | 写入 `APP_LAB`、`APP_MODE`，以及在你设置了 `PROD_REPLACE_VM=1` 时写入 `APP_REMPLACER_VM=1` |
| 18–19 | 在日志里打印这个文件 |

用的是**文件**，不是变量：在作业之间传递的变量，会输给同名的项目变量。文件不会被意外覆盖。

### `scripts/prod-chaine.sh`：一个脚本，三个步骤

`prod-chaine.sh <lab> infra|socle|deployer`。83 行。

| 行 | 它做什么 |
| --- | --- |
| 10–13 | 读取实验室和步骤；实验室没有 `instance.yml` 时停止 |
| 16–22 | **模式**。没有 `lancer.env`，文件是为另一个实验室写的，或者模式既不是 `plan` 也不是 `appliquer`：脚本停止，什么都不应用 |
| 25–34 | 读取实验室的文件和它的发布版本：两个标签、虚拟机的名称（`app-demo`）和地址、公网名称、存储桶、副本数 |
| 37 | `demo` 变成 `DEMO`：实验室各个变量的名称由它拼成 |
| 38–40 | 实验室的 S3 密钥：名称来自 `site.env`（`PROD_DEMO_S3_ACCESS_KEY`），秘密部分来自 CI/CD 变量 `PROD_DEMO_S3_SECRET` |
| 42–43 | 实验室的数据库是 `app_demo`；它的密码是 CI/CD 变量 `PROD_DEMO_DB_PASSWORD` |
| 44 | 日志里的一行，说明一切：实验室、模式、虚拟机、发布版本、标签、副本数 |
| 47–51 | **`infra`**：`vm_terraform`（第 7 步），使用实验室自己的状态、它的模式，以及接受替换的那个标志 |
| 53–62 | **`socle`**：在模式 `plan` 下什么都不做；否则运行和预发布环境相同的 playbook（第 8 步），使用这个实验室的数据库 |
| 64–78 | **`deployer`**：检查机密，导出必须隐藏的两个，然后带着 13 个值（`-e name=value`）运行 `ansible/deployer.yml` |

第 70 行导出 `DB_PASSWORD` 和 `S3_SECRET_KEY`。它们**不**在 `-e` 值的列表里：命令行上的值会显示在日志里。Ansible 从环境里读取这两个值。

### `ansible/deployer.yml`：部署一个发布版本

119 行，十三个任务。在第 82 行的任务之前，上一个版本一直在为站点提供服务。

| 行 | 任务 |
| --- | --- |
| 13–15 | 两个名称：文件夹 `/opt/app`，以及组 `app-prod-demo` |
| 18–24 | 把 `compose/prod/compose.yml` 复制到虚拟机 |
| 26–33 | 根据 `templates/env.j2` 写入 `/opt/app/.env`；`no_log: true` 让其中的机密不出现在日志里 |
| 35–40 | 让 Docker 登录镜像仓库；令牌通过标准输入传入，不出现在命令行上 |
| 42–46 | `docker compose pull`：下载这个发布版本的镜像 |
| 49–56 | 在一个一次性容器里问**新**的 back：有多少迁移待执行 |
| 58–61 | 记下这个数字 |
| 66–69 | **只在有迁移待执行时**：运行虚拟机上的备份脚本，种类是 `pre-migrate`（第 9 步） |
| 71–76 | 应用迁移，条件相同 |
| 78–80 | 打印备份的那一行和迁移了什么，或者说明没有迁移 |
| 82–87 | `docker compose up -d`：启动或更新容器。访客就是在这里得到新版本的 |
| 90–102 | 从作业这边（`delegate_to: localhost`）请求 `https://<host>/versions`，最多 30 次，直到两个标签都是这个发布版本的 |
| 106–112 | 在 back 的容器里问它：能不能连到自己的数据库和存储桶 |
| 114–119 | 一句话：哪个实验室在哪里提供哪个发布版本 |

`ansible/templates/env.j2` 是一个**模板**：Ansible 把每个 `{{ name }}` 替换成一个值，并把结果写成 `/opt/app/.env`。它有 15 行：一行注释和 14 项设置。第 13 行和第 15 行用 `lookup('env', …)` 从环境里读取两个机密。

`compose/prod/compose.yml` 就是预发布环境的那个文件，有三处不同：

| 行 | 不同之处 | 为什么 |
| --- | --- | --- |
| 14–15, 32–33 | `deploy: replicas: ${BACK_REPLICAS:-1}` | back 和 front 各有多个副本并排运行 |
| 17, 36 | `APP_ENV: production` | 站点知道自己在哪里 |
| 42–43 | `ports: "3000-3003:3000"` | front 的每个副本占用 3000 到 3003 之间的一个空闲端口 |

容器内部不保存任何东西，所以任何一个副本都能应答任何一位访客。网关监视这四个端口，把访客送到有应答的那些端口。

![实验室的作业链：点一下，然后三个作业依次等待](../diagrams/dcloud-05-lab-chain.zh.svg)

> **速查 — 第 13 步**
> - ▶️ **`demo:lancer`**：作业链里唯一的手动作业；它把一切重新检查一遍，然后写入 `lancer.env`
> - 👀 **`PLAN_SEULEMENT=1`**：查看 Terraform 的计划，什么都不应用
> - 🧨 **`PROD_REPLACE_VM=1`**：接受一个会销毁或替换虚拟机的计划，连同它上面的数据库
> - 🧵 **`prod-chaine.sh`**：`infra`（虚拟机）→ `socle`（Docker、MySQL、代理）→ `deployer`（发布版本）
> - ✅ **记住**：在 `docker compose up -d` 之前，上一个版本一直在为站点提供服务

---

## 第 14 步 — 监控：`compose/agent`、`compose/ops`、`ansible/ops.yml`

它分成两半：每台虚拟机上有一个**代理**，负责发送；虚拟机 `applab` 上有一套**监控栈**，负责接收、保存和展示。

### `compose/agent/`：代理

`compose.yml`（27 行）启动一个容器：Grafana Alloy。

| 行 | 它做什么 |
| --- | --- |
| 12–14 | 三项设置：虚拟机的名称，以及它推送到的 `applab` 上的两个地址 |
| 16–17 | `network_mode: host`、`pid: host`：代理看到的是虚拟机自己的网络和程序，所以这些数字就是虚拟机的数字 |
| 19–24 | 它可以读取的东西，全部只读：它的配置、虚拟机的文件、Docker 套接字，以及 `/var/lib/app-metrics` |

`config.alloy`（60 行）说明要做什么，分成四块工作。

| 行 | 块 | 它做什么 |
| --- | --- | --- |
| 5–14 | `prometheus.exporter.unix` | 测量虚拟机：CPU、内存、磁盘、网络。还读取 `/var/lib/app-metrics` 里的小文件：备份的那两个数字 |
| 16–21 | `prometheus.scrape` | 每 30 秒取一次这些数字，并把它们传下去 |
| 24–37 | `discovery.docker`、`discovery.relabel` | 找出虚拟机上的容器，并把各自的名称作为标签（label）贴给它 |
| 40–45 | `loki.source.docker` | 读取这些容器的日志 |
| 48–60 | `prometheus.remote_write`、`loki.write` | 把所有东西发送到 `applab`，带上标签（label）`host` |

代理是**推送**的。`applab` 从来不需要伸手进入某台虚拟机，所以虚拟机上不用为它开放任何端口。`ansible/tasks/agent.yml`（42 行，四个任务）安装它：两个文件夹、那两个文件、一个三行的 `.env`、`docker compose up -d`。

### `compose/ops/`：监控栈

`compose.yml`（103 行）启动五个容器。

| 行 | 容器 | 它的工作 | 从哪里访问 |
| --- | --- | --- | --- |
| 19–36 | `prometheus` | 把数字保存 30 天（或 5 GB）；`--web.enable-remote-write-receiver`（第 29 行）让代理可以推送 | 端口 9090，从私有网络 |
| 38–45 | `blackbox` | 在 Prometheus 要求时，问一个站点“你通过 HTTPS 有应答吗？” | 只在监控栈内部 |
| 47–60 | `alertmanager` | 接收告警，并把它们分组 | 只有 `127.0.0.1:9093` |
| 62–72 | `loki` | 把日志保存 14 天 | 端口 3100，从私有网络 |
| 74–95 | `grafana` | 展示数字和日志；它的密码是 `GRAFANA_ADMIN_PASSWORD` | 端口 3000，经过网关 |

在它旁边，每个工具有一个小文件：

| 文件 | 它保存什么 |
| --- | --- |
| `prometheus/prometheus.yml` | 每 60 秒，通过 `blackbox` 探测 `targets/sites.json` 里的每个站点 |
| `prometheus/rules/sites.yml` | 两条告警：一个站点宕机 2 分钟；一张证书剩下不到 14 天 |
| `prometheus/rules/hosts.yml` | 三条告警：一台虚拟机什么都不发送；磁盘占用超过 85 %；内存使用超过 90 % |
| `prometheus/rules/backups.yml` | 两条告警：最近一次夜间备份失败；36 小时没有备份 |
| `blackbox/blackbox.yml` | “有应答”是什么意思：HTTPS、有效的证书、2xx 状态码 |
| `alertmanager/alertmanager.yml` | 告警发往哪里：发给一个名为 `nobody` 的接收者，它目前什么都不发送 |
| `loki/loki.yml` | 日志保存在哪里，保存多久 |
| `grafana/provisioning/`、`grafana/dashboards/app-lab.json` | 三个数据源和一个仪表盘，在启动时创建 |

一条告警规则，就是对这些数字反复提出的一个问题。`probe_success{job="sites"} == 0` 加上 `for: 2m` 读作：“某个站点的探测已经失败了 2 分钟”。

### `scripts/ops-apply.sh` 和 `ansible/ops.yml`：作业 `ops:apply`

| `ops-apply.sh` 的行 | 它做什么 |
| --- | --- |
| 10 | 变量 `GRAFANA_ADMIN_PASSWORD` 缺失时停止 |
| 14–20 | 写入 `targets/sites.json`：先是预发布环境的地址，然后 `clients/` 里的每个实验室一个地址。没有人手工维护这份列表 |
| 24–26 | 导出密码，准备好到 `applab` 自身的 SSH，运行 playbook |

`ansible/ops.yml`（79 行）有九个任务：检查 Docker（13），创建 `/opt/ops`（18），复制整个文件夹 `compose/ops`（27），写入它的 `.env`（36），`docker compose up -d`（48），在某个文件有改动时让 Prometheus 重新读取它的文件（56），安装 `applab` 自己的代理（63），等到 Prometheus 和 Grafana 有应答（66），报告（77）。它既不安装 Docker 和 runner，也不重启它们：运行这个 playbook 的作业就是同一台虚拟机上的一个容器。

![监控：每台虚拟机推送，applab 保存并展示](../diagrams/dcloud-07-monitoring.zh.svg)

> **速查 — 第 14 步**
> - 📡 **代理（Alloy），在每台虚拟机上**：把数字推送到 `applab` 的 9090 端口，把日志推送到 3100 端口
> - 🗃️ **监控栈，在 `applab` 上**：Prometheus、blackbox、Alertmanager、Loki、Grafana
> - 🚨 **七条告警规则**，在 `compose/ops/prometheus/rules/` 里
> - 🧾 **`targets/sites.json`**：由作业根据 `site.env` 和 `clients/` 写入
> - ✅ **记住**：告警显示在 Grafana 里；在你添加接收者之前，它们不发给任何人

---

## 第 15 步 — 所有内容汇总在一页上

> **速查 — deploy-cloud 仓库**
> - 🧾 **事实**：`site.env`（在哪里）· `staging.yml`、`releases/`（哪些版本）· `clients/<lab>/instance.yml`（哪些实验室，在哪台虚拟机上）
> - 🎼 **流水线**：`validate` → `prepare` → `infra:staging` → `deploy:staging` → `e2e:staging` → ▸ `release:record`；▸ `<lab>:lancer` → `infra` → `socle` → `deployer`；▸ `ops:apply`
> - 🧰 **每个作业一个脚本**：`validate.sh` · `staging-wait-images.sh` · `staging-infra.sh` · `staging-deploy.sh` · `staging-e2e.sh` · `release-record.sh` · `lancer-mode.sh` · `prod-chaine.sh` · `ops-apply.sh`
> - 📎 **`lib.sh`**：`yaml_get`、`registry_login`、`deploy_ssh_setup`、`ansible_setup`、`site_get`、`s3_status`、`vm_terraform`
> - 🧬 **Terraform**：每个环境一台虚拟机，从云镜像克隆；状态保存在 GitLab 里；会销毁东西的计划会被拒绝
> - 🤖 **Ansible**：`socle.yml` 准备一台虚拟机，`deployer.yml` 部署一个发布版本，`ops.yml` 安装监控
> - 🚢 **Compose**：`staging` 和 `prod`（一个站点）· `mysql`（它的数据库）· `agent`（它的监控代理）· `ops`（监控栈）
> - 💾 **备份**：`db-backup.sh`，在每台虚拟机上：每晚一次，以及每次迁移之前
> - 🔐 **机密**：绝不放进 git；它们是 CI/CD 变量，通过环境传递，绝不出现在命令行上
> - ✅ **记住**：部署就是修改一个事实文件，然后推送；要发布到一个实验室，就修改 `release:`，然后点击

**“我想……”**

| 我想…… | 文件 | 行 |
| --- | --- | --- |
| 让仓库指向我自己的安装 | `site.env` | 每一个值 |
| 看预发布环境运行什么 | `staging.yml` | 4 和 5 |
| 把一个发布版本发布到实验室 demo | `clients/demo/instance.yml` | 4，然后点击 `demo:lancer` |
| 给一个实验室的虚拟机更多内存 | `clients/demo/instance.yml` | 9，然后点击 `demo:lancer`（想先看计划：带上 `PLAN_SEULEMENT=1`，然后开一条新的流水线来应用） |
| 让一个实验室运行更多副本 | `clients/demo/instance.yml` | 17 和 18 |
| 等镜像等得更久一些 | `scripts/staging-wait-images.sh` | 16，或者变量 `WAIT_MAX_SECONDS` |
| 在部署之后增加一项检查 | `scripts/staging-e2e.sh` | 一个函数，以及在 134 之后加一行 `run "…"` |
| 在每台虚拟机上增加一个软件包 | `ansible/socle.yml` | 51–54 |
| 保留更多份夜间备份 | `ansible/templates/mysql.env.j2` | `KEEP_DAILY`，第 6 行 |
| 增加一条告警 | `compose/ops/prometheus/rules/` | 一条新规则，然后 ▸ `ops:apply` |
| 收到告警的通知 | `compose/ops/alertmanager/alertmanager.yml` | 一个接收者，然后 ▸ `ops:apply` |
| 给 back 增加一项设置 | `compose/*/compose.yml`、`ansible/templates/env.j2` | `environment:` 块；模板里的一行 |

**本页用到的词**

| 词 | 含义 |
| --- | --- |
| 事实文件 | 说明什么必须为真的文件：一个版本、一个地址、一个实验室 |
| 标签 | 镜像的版本标记：`sha-` 加 8 个字符 |
| dotenv 报告 | 一个由 `NAME=value` 行组成的文件，作业把它作为变量交给后续作业 |
| 产物（artifact） | 作业保留下来的文件，给后续作业用，或者供你下载 |
| 模块 | Terraform 的一份配方，用不同的值多次使用 |
| 状态 | Terraform 对自己创建过什么的记忆 |
| 计划、应用 | 展示会有什么变化；执行这个变化 |
| 模板、克隆 | 一台留作样板的虚拟机；它的一份副本，会成为一台真正的虚拟机 |
| cloud-init | 云镜像里的程序，在虚拟机第一次启动时，按照交给它的一段文本把虚拟机设置好 |
| Playbook、任务 | Ansible 要在一台机器上变为真的一串事项；其中的一项 |
| 清单（inventory） | 告诉 Ansible 机器在哪里的文件 |
| 迁移 | 新版本的 back 需要的、对数据库表的一次修改 |
| 一次性容器 | 为一条命令启动、命令结束后就删除的容器（`--rm`） |
| systemd 定时器 | Linux 上在指定时刻运行一条命令的方式 |
| 代理 | 每台虚拟机上的一个程序，把这台虚拟机的数字和日志发送给监控 |
| 探测 | 监控向一个站点发送的一个请求，用来看它是否有应答 |
| 告警规则 | 对数字反复提出的一个问题；答案为“是”时，就发出一条告警 |

**每个初学者都会犯的错误**

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| `validate` 在 `site.env` 上变红 | 还留着一个示例值 | 填好 `site.env` 的每一行，以及实验室文件里的 `host:` |
| 作业在第一行就失败，显示 `variable … missing` | 这个项目里没有某个 CI/CD 变量 | 📍 **deploy › Settings › CI/CD › Variables**；另一份指南的第 8 步会创建它们 |
| `prepare` 变红，显示 `still missing` | back 或 front 的某个 `image:build` 还没完成，或者失败了 | 等它变绿，然后在 `prepare` 上点 **Retry** |
| `infra:staging` 在 Terraform 里失败，显示某个名称 `not found` | `site.env` 的某一行 `VSPHERE_…` 与 vSphere 不一致 | 另一份指南的第 6 步 |
| Ansible 等待 SSH 5 分钟，然后失败 | cloud-init 没有在新虚拟机上运行：模板曾经被启动过一次 | 另一份指南的第 4 步：重新部署云镜像 |
| 作业显示 `This plan destroys or replaces the VM` | 改动了一个在运行中的虚拟机上不能改的值 | 把它改回去；或者先保存数据库，再在 `main` 上开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 `demo:lancer` |
| `deploy:staging` 等待 60 秒，然后以状态码 503 失败 | 容器在运行，但网关的路由没有通到虚拟机的 3000 端口 | pfSense，📍 **Services › HAProxy › Backend** |
| `release:record` 是橙色的 | 点击它时没有变量 `RELEASE` | **Run job with variables** |
| `demo:infra` 显示 `MODE INCONNU` | 它运行时没有一份新的 `lancer.env` | 在 `main` 上开一条新的流水线（📍 **Build › Pipelines › New pipeline**），在那里点击 `demo:lancer`；在旧流水线里再点它，并不会重新启动失败的 `demo:infra` |
| 你在虚拟机上编辑了 `/opt/app/.env`，改动却不见了 | Ansible 在每次部署时都会重写这个文件 | 修改模板或事实文件，然后部署 |
| 新实验室的站点不在 Grafana 里 | 站点列表是由 `ops:apply` 写入的 | 实验室部署之后，点击 ▸ `ops:apply` |
