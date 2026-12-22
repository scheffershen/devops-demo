# 发布一个实验室：一步一步看 `prod-chaine.sh`

[English](PROD-CHAINE.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

实验室是实验环境中的“生产环境”：它有自己的“VM”（`app-demo-vm`）、自己的存储桶、自己的数据库，以及一个只在有人做出决定时才会改变的发布版本。这个决定就是在 deploy 流水线中点击一次 ▶ `demo:lancer`。随后三个作业会自己接着运行，每一个都运行同一个脚本 `repos/deploy/scripts/prod-chaine.sh`，只是步骤不同：`infra`、`socle`、`deployer`。本指南打开这个脚本：它怎样知道要做什么，怎样拒绝做危险的事，以及怎样到达实验室的服务器。所有日志都是真实的。你不需要任何 shell 基础。Terraform 和 Ansible 为实验室做了什么，在 [deploy 仓库指南](DEPLOY.zh.md)第 6 步中讲解；这里我们看驱动它们的脚本。

| 作业 | 运行 | 它做什么 |
| --- | --- | --- |
| ▶ `demo:lancer` | `lancer-mode.sh`（在检查之后） | 唯一的手动作业：检查仓库，把这次发布的模式写进 `lancer.env` |
| `demo:infra` | `prod-chaine.sh demo infra` | Terraform：VM、存储桶、数据库 |
| `demo:socle` | `prod-chaine.sh demo socle` | Ansible：准备 VM（软件包、文件夹） |
| `demo:deployer` | `prod-chaine.sh demo deployer` | Ansible：把发布版本放到 VM 上，启动它，检查它 |

![一个按钮，然后是同一个脚本的三个步骤](../diagrams/pc-01-chain.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，紫色：作业，绿色：数据和运行中的站点，蓝色：Ansible 和应用，灰色：文件和网关，红色：拒绝）。每一步都以一个**速查**框结束；第 14 步汇总所有命令。法语词来自作业的名字：*lancer* = 发布（启动），*socle* = 底座，*déployer* = 部署，*appliquer* = 应用，*plan seulement* = 只看计划。

---

## 第 1 步 — 为什么实验室要等人点击

deploy 仓库有两种部署方式：

| | 预发布环境 | 实验室 |
| --- | --- | --- |
| 何时 | `main` 上 `staging.yml` 每次改变时，自动 | 有人点击 ▶ `<lab>:lancer` 时 |
| 部署什么 | 正在测试的那一对镜像 | 一个冻结的**发布版本**（`releases/1.1.0.yml`） |
| 谁来决定 | 流水线 | 一个人 |

实验室扮演的是客户生产环境的角色：没有人希望它因为有人推送了一个提交就改变。所以它的作业**出现在 `main` 的每一条流水线中**，但它们会等待。流水线把 ▶ `demo:lancer` 显示为手动作业；在有人点击之前，`demo:infra`、`demo:socle` 和 `demo:deployer` 都保持 `skipped`（跳过）。

> **速查 — 第 1 步**
> - 🕹️ **预发布环境：** 自动 · **实验室：** 点击一次 ▶ `<lab>:lancer`
> - 🧊 **实验室运行一个发布版本**，冻结在 `releases/` 中
> - ✅ **记住：** 点击之前，三个步骤都是 `skipped`

---

## 第 2 步 — 流水线中的这条链

这四个作业来自同一个模板 `repos/deploy/ci/labo.yml`，在 `.gitlab-ci.yml` 中为每个实验室包含一次（`inputs: lab: demo`）。它的重要几行：

```yaml
  # A lab never runs twice at the same time; two labs can run in parallel (one group per lab).
  resource_group: prod-$[[ inputs.lab ]]
```

```yaml
$[[ inputs.lab ]]:infra:
  extends: .chaine-$[[ inputs.lab ]]
  needs: ["$[[ inputs.lab ]]:lancer"]
  script:
    - sh scripts/prod-chaine.sh "$LAB" infra
```

- **`$[[ inputs.lab ]]`** 在包含这个文件时被替换成实验室的名字：`demo:infra`、`prod-demo`。
- **`needs:`** 把作业串起来：`lancer` 一结束 `infra` 就开始，`infra` 之后是 `socle`，`socle` 之后是 `deployer`。每个作业也都“需要” `lancer`，以便拿到它的文件 `lancer.env`。
- **`resource_group: prod-demo`**：同一个实验室的两次发布永远不会重叠；另一个实验室可以同时运行。
- **`environment: prod-demo`**：GitLab 在 **Operate ▸ Environments ▸ prod-demo** 中列出这个实验室的每一次部署。
- 这些作业在镜像 `hashicorp/terraform:1.9` 中运行，`before_script` 为它加上 Ansible、SSH、`jq` 和 `openssl`。

> **速查 — 第 2 步**
> - 🧩 **每个实验室一个模板：** `ci/labo.yml`，`inputs: lab: <lab>`
> - 🔗 **needs：** lancer → infra → socle → deployer
> - 🚦 **resource_group：** 一个实验室一次只发布一次
> - ✅ **记住：** Operate ▸ Environments ▸ prod-demo 列出每一次部署

---

## 第 3 步 — `lancer`：先检查，再写出模式

▶ `demo:lancer` 在任何东西碰到实验室之前，再检查一遍整个仓库，然后写出模式。摘自它的真实日志：

```
$ sh scripts/validate.sh
…
Everything is valid.
$ terraform -chdir=terraform fmt -check -recursive
$ ANSIBLE_CONFIG=ansible/ansible.cfg ansible-playbook --syntax-check -i localhost, ansible/socle.yml ansible/deployer.yml
playbook: ansible/socle.yml
playbook: ansible/deployer.yml
$ sh scripts/lancer-mode.sh "$LAB"
Mode of this launch:
APP_LAB=demo
APP_MODE=appliquer
```

1. `validate.sh`：仓库中的每个文件（[部署之前先检查](VALIDATE.zh.md)）。
2. `terraform fmt -check`：Terraform 文件按 Terraform 的标准格式书写。
3. `ansible-playbook --syntax-check`：两个 playbook 都能被 Ansible 读懂。
4. `lancer-mode.sh`：写出 `lancer.env`，作为作业的**产物**（artifact，GitLab 传给后面作业的文件）保留 7 天。

为什么用文件而不是变量？从一个作业传到下一个作业的变量，会输给同名的项目变量或群组变量。在 `needs:` 中列出的文件则原样到达。

> **速查 — 第 3 步**
> - ✅ **检查：** validate.sh · terraform fmt · ansible syntax-check
> - 📄 **lancer.env：** 这次发布的模式，一个保留 7 天的产物
> - ✅ **记住：** 检查失败会在碰到实验室之前就停止这次发布

---

## 第 4 步 — 模式，以及它的安全规则

![lancer.env 决定三个步骤可以做什么](../diagrams/pc-02-modes.zh.svg)

▶ `demo:lancer` 接受两个选项，在启动它时以变量的形式给出（在 GitLab 中：▶ 按钮的 **Run job with variables**；在终端中：`python status.py --play deploy demo:lancer PLAN_SEULEMENT=1`）：

| 选项 | 在 `lancer.env` 中 | 效果 |
| --- | --- | --- |
| （无） | `APP_MODE=appliquer` | 正常发布：infra 应用计划，socle 和 deployer 运行 |
| `PLAN_SEULEMENT=1` | `APP_MODE=plan` | infra 显示 Terraform 的计划，什么都不应用；socle 和 deployer 什么都不做 |
| `PROD_REPLACE_VM=1` | `APP_REMPLACER_VM=1` | 接受一个会销毁或替换某些东西的计划（第 8 步） |

`prod-chaine.sh` 的每一步都先读这个文件，并拒绝任何意料之外的东西：

```sh
unknown_mode() { echo "MODE INCONNU : RIEN N'EST APPLIQUÉ ($1)" >&2; exit 1; }
[ -f lancer.env ] || unknown_mode "lancer.env missing: relaunch $LAB:lancer"
env_get() { sed -n "s/^$1=//p" lancer.env | head -n 1; }
[ "$(env_get APP_LAB)" = "$LAB" ] || unknown_mode "lancer.env was written for another lab"
APP_MODE="$(env_get APP_MODE)"
case "$APP_MODE" in plan|appliquer) ;; *) unknown_mode "APP_MODE='$APP_MODE'" ;; esac
```

`MODE INCONNU : RIEN N'EST APPLIQUÉ` 的意思是“未知模式：什么都不应用”。有三种情况会走到这里：没有文件（比如一个作业在 7 天后才被重试，那时产物已经过期）、文件是为另一个实验室写的，或者模式既不是 `plan` 也不是 `appliquer`。有疑问时，脚本**什么都不做**：这是生产环境的安全默认值。

> **速查 — 第 4 步**
> - 🎛️ **选项：** `PLAN_SEULEMENT=1`（只看）· `PROD_REPLACE_VM=1`（接受替换）
> - 🛑 **MODE INCONNU：** 没有文件、别的实验室，或奇怪的模式 → 什么都不应用
> - ✅ **记住：** 有疑问时，什么都不做

---

## 第 5 步 — 实验室必须运行什么

接下来，脚本读取实验室的文件和它的发布版本：

```sh
RELEASE="$(yaml_get "$INSTANCE" release)"
FRONT_TAG="$(yaml_get "releases/$RELEASE.yml" front)"
BACK_TAG="$(yaml_get "releases/$RELEASE.yml" back)"
```

`clients/demo/instance.yml` 写着 `release: 1.1.0`；`releases/1.1.0.yml` 写出两个镜像。它用同样的方式读取 `ssh_port`、`host`、`bucket` 和 `replicas`（没有时为 1）。它打印的第一行把这一切总结出来（真实输出）：

```
lab demo · mode appliquer · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
```

（意思是：demo 实验室 · 模式 appliquer · 发布版本 1.1.0（两个镜像的标签）· 每种各 2 个副本。）每一步都先打印这一行，所以每个作业的日志都说明了它处理的是什么。

> **速查 — 第 5 步**
> - 📄 **instance.yml → release → releases/X.yml → 两个标签**
> - 🧾 **第一行：** 实验室 · 模式 · 发布版本 · 标签 · 副本数
> - ✅ **记住：** 要发布另一个版本，修改 `release:` 然后点击 ▶

---

## 第 6 步 — 每个实验室自己的秘密

一个实验室有自己的 S3 密钥和自己的数据库密码，保存在名字中包含实验室名的 CI/CD 变量里：

| 对于实验室 `demo` | 变量 |
| --- | --- |
| S3 密钥（用户 `app-demo`） | `PROD_DEMO_S3_SECRET` |
| 数据库密码（用户 `app_demo`） | `PROD_DEMO_DB_PASSWORD` |

脚本根据实验室的名字拼出这些变量名：

```sh
LAB_UPPER="$(printf '%s' "$LAB" | tr 'a-z-' 'A-Z_')"
S3_ACCESS_KEY="app-$LAB"
eval "S3_SECRET_KEY=\${PROD_${LAB_UPPER}_S3_SECRET:-}"
```

- `tr 'a-z-' 'A-Z_'` 把 `demo` 变成 `DEMO`（并把短横线变成 `_`）。
- `eval` 运行脚本自己拼出来的一行：这里是 `S3_SECRET_KEY=${PROD_DEMO_S3_SECRET:-}`。这是 shell 读取一个**名字**只有在运行时才知道的变量的方法。

然后每一步用 `: "${名字:?信息}"` 检查它需要的东西，缺少变量时带着清楚的信息停止，例如 `variable PROD_DEMO_S3_SECRET missing`（缺少变量 PROD_DEMO_S3_SECRET）。值永远不会被打印出来。

> **速查 — 第 6 步**
> - 🔑 **每个实验室：** `PROD_<LAB>_S3_SECRET`、`PROD_<LAB>_DB_PASSWORD`
> - 🔤 **`tr`** 拼出名字，**`eval`** 读取变量
> - ✅ **记住：** 缺少的秘密会让这一步停下，并说出它的名字，永远不会说出它的值

---

## 第 7 步 — `infra`：Terraform，用大白话数一数

**Terraform 把记忆放在哪里。** Terraform 用一个**状态**（state）记住它创建了什么。脚本让它把这个状态放在 GitLab 中，每个实验室一个，作业使用时会被锁住：

```sh
    export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$LAB"
```

你可以在 GitLab 中看到它：**Operate ▸ Terraform states**，一个名为 `demo` 的状态。

**Terraform 需要知道的东西**以 `TF_VAR_<名字>` 变量的形式传入：`TF_VAR_lab`、`TF_VAR_bucket`、`TF_VAR_vm_template`、S3 密钥、数据库的名字和密码。Terraform 把它们当作自己的输入。

**先做计划，再数一数。** Terraform 把它的计划写进一个文件，然后脚本用 `jq`（一个读取 JSON 的工具）数一数：

```sh
    terraform plan -input=false -no-color -out=tfplan
    terraform show -json tfplan > plan.json
    changes="$(jq '[.resource_changes[]? | select(.change.actions != ["no-op"])] | length' plan.json)"
    deletes="$(jq '[.resource_changes[]? | select(.change.actions | index("delete"))] | length' plan.json)"
    echo "In plain words: $changes resource(s) to create or change, of which $deletes to destroy or replace."
```

最近一次 `demo:infra` 的真实结尾：

```
No changes. Your infrastructure matches the configuration.
…
In plain words: 0 resource(s) to create or change, of which 0 to destroy or replace.
===== 2/2 Terraform: apply =====
No change: nothing to apply.
```

（意思是：用大白话说，0 个资源要创建或修改，其中 0 个要销毁或替换。没有改变：没有要应用的。）VM、存储桶和数据库都已经在那里了，和仓库描述的一样。

> **速查 — 第 7 步**
> - 🧠 **状态：** 在 GitLab 中，Operate ▸ Terraform states，每个实验室一个
> - 📥 **输入：** `TF_VAR_*`
> - 🧮 **大白话：** 由 `jq` 数出的 changes 和 deletes
> - ✅ **记住：** `No change: nothing to apply.` 是通常的结尾

---

## 第 8 步 — 安全刹车：没有什么会被意外销毁

![infra：做一个计划，数一数，然后决定](../diagrams/pc-03-infra.zh.svg)

数完之后，`infra` 按顺序问四个问题：

```sh
    if [ "$APP_MODE" = plan ]; then echo "Plan only (PLAN_SEULEMENT=1): nothing is applied."; exit 0; fi
    if [ "$changes" -eq 0 ]; then echo "No change: nothing to apply."; exit 0; fi
    if [ "$deletes" -gt 0 ] && [ "$APP_REMPLACER_VM" != 1 ]; then
```

第三个问题保护实验室。替换 VM 意味着一台全新的、空的服务器：旧服务器上的一切都没了。所以一个会销毁或替换任何东西的计划会被**拒绝**，除非这次发布写明了 `PROD_REPLACE_VM=1`。

一个真实的例子。为了测试另一个 VM 模板，`clients/demo/instance.yml` 被改成了 `vm_template: applab/vm-template:24.04-r2`。Terraform 的计划（有删节）：

```
  # docker_container.vm must be replaced
-/+ resource "docker_container" "vm" {
…
  # docker_image.template must be replaced
-/+ resource "docker_image" "template" {
      ~ name         = "applab/vm-template:24.04" -> "applab/vm-template:24.04-r2" # forces replacement
…
Plan: 2 to add, 0 to change, 2 to destroy.
In plain words: 2 resource(s) to create or change, of which 2 to destroy or replace.
===== 2/2 Terraform: apply =====
This plan destroys or replaces 2 resource(s). Read it above, then relaunch demo:lancer with PROD_REPLACE_VM=1 to accept it.
```

`-/+` 的意思是“先销毁，再创建一个替代品”，`# forces replacement`（强制替换）指出了导致替换的那个改变。最后一行的意思是：这个计划会销毁或替换 2 个资源；先读上面的计划，然后用 `PROD_REPLACE_VM=1` 重新发布 demo:lancer 来接受它。作业失败了，`socle` 和 `deployer` 被跳过，实验室保持原样继续运行。下一个提交撤销了这次测试。

> **速查 — 第 8 步**
> - ❓ **按顺序：** plan 模式？没有改变？未经许可就销毁？否则应用
> - `-/+` **= 替换** · `# forces replacement` **= 原因**
> - ✅ **记住：** 先读计划；只有确实需要时，才在一条新的流水线里用 `PROD_REPLACE_VM=1`（原因见第 9 步）

---

## 第 9 步 — 只看不碰：`PLAN_SEULEMENT=1`

要看一次发布**会**做什么，就带上 `PLAN_SEULEMENT=1` 启动 ▶ `demo:lancer`。一次真实的运行，在终端中对 `main` 的最后一条流水线启动：

```powershell
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
```

```
played demo:lancer (job #406) with 1 variable(s)
```

四个作业日志的真实结尾：

```
Mode of this launch:
APP_LAB=demo
APP_MODE=plan
```

```
In plain words: 0 resource(s) to create or change, of which 0 to destroy or replace.
===== 2/2 Terraform: apply =====
Plan only (PLAN_SEULEMENT=1): nothing is applied.
```

```
lab demo · mode plan · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
===== 1/1 Ansible: socle =====
Plan only: nothing to do.
```

```
lab demo · mode plan · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
===== 1/1 Ansible: deploy release 1.1.0 =====
Plan only: nothing to do.
```

四个都是绿色，而实验室没有被碰过：同样的四个容器继续运行，站点继续回应。在任何你没有把握的发布之前都先用它：在 `main` 上修改 `instance.yml` 或一个发布版本，启动一次只看计划的发布，读 `demo:infra`，然后才真正发布。

⚠️ **真正发布要在一条新的流水线里：** 📍 **deploy › Build › Pipelines › New pipeline**，分支 `main`，在那里点击 ▶ `demo:lancer`。在同一条流水线里再点一次，按钮会运行，但 GitLab 不会重新启动它后面已经通过或失败的作业；而且 **Retry** 会保留第一次启动的变量。用 `PROD_REPLACE_VM=1` 接受一个计划时也一样（第 8 步）。

有一个副作用要知道：GitLab 把绿色的 `demo:deployer` 算作一次部署，所以 **Operate ▸ Environments ▸ prod-demo** 也会列出这次运行，尽管什么都没有部署。作业的日志写着 `mode plan`。

> **速查 — 第 9 步**
> - 👀 **PLAN_SEULEMENT=1：** infra 显示计划，什么都不应用，socle 和 deployer 什么都不做
> - 🧪 **没有把握时先用它**；然后开一条新的流水线真正发布
> - ✅ **记住：** 环境页面会把它列为一次部署；日志写着 `mode plan`

---

## 第 10 步 — `socle` 和 `deployer`：到达 VM

![socle 和 deployer 通过网关到达 VM](../diagrams/pc-04-reach-vm.zh.svg)

Ansible 通过 SSH 连接服务器。实验室的 VM 不发布任何端口：它的 SSH 服务器要经过网关、在实验室的 `ssh_port` 上才能到达。脚本在每个 Ansible 步骤之前准备好这一点：

```sh
  printf 'app-%s ansible_host=127.0.0.1 ansible_port=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' \
    "$LAB" "$SSH_PORT" "$HOME/.ssh/lab_key" > inventory.ini
```

- 私钥，也就是文件变量 `PROD_DEPLOY_SSH_KEY`，被复制到 `~/.ssh/lab_key`，只有它的所有者能读。
- `inventory.ini`，也就是 Ansible 的服务器清单，只有一行：服务器 `app-demo` 在 `127.0.0.1`，端口 `2222`，用户 `deploy`。网关把连接转给 `app-demo-vm`（[网关指南](GATEWAY.zh.md)，第 8 步）。

**`socle`** 运行 `ansible/socle.yml`。最近一次运行的真实结尾：

```
TASK [Show the Compose version] ************************************************
ok: [app-demo] => 
    msg: Docker Compose 2.40.3+ds1-0ubuntu1~24.04.1 is ready on app-demo
PLAY RECAP *********************************************************************
app-demo                   : ok=9    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
```

**recap**（回顾）是 Ansible 的总结：`ok` 的任务发现一切都如它应该的样子，`changed` 的任务不得不改变了某些东西，`skipped` 的任务不适用。`changed=0`：VM 已经准备好了。

**`deployer`** 需要更多东西：只读的镜像仓库令牌、实验室的数据库密码和 S3 密钥（通过**环境变量**传给 Ansible，从不放在它的命令行上，因为命令行任何进程都能读到），以及作业的 `/etc/hosts` 中的一行，让它最后的检查能像访客一样访问 `https://demo.localhost`。然后：

```sh
    ansible-playbook -i inventory.ini ansible/deployer.yml \
```

第 5 步中的每个事实都以 `-e 名字=值` 的形式给出。最近一次运行的真实结尾：

```
TASK [Show what was migrated] **************************************************
ok: [app-demo] => 
    msg: 'No pending migration: no backup, nothing applied.'
TASK [Start or update the stack] ***********************************************
changed: [app-demo]
…
TASK [Report] ******************************************************************
ok: [app-demo] => 
    msg: 'Lab demo serves release 1.1.0 (front sha-206e9b28, back sha-4627c4cb) on https://demo.localhost.
        Database and storage: {"status":"ok","version":"sha-4627c4cb","database":{"status":"ok","migrations":2,"visits":7},"storage":{"status":"ok"}}'
PLAY RECAP *********************************************************************
app-demo                   : ok=12   changed=3    unreachable=0    failed=0    skipped=2    rescued=0    ignored=0   
```

有三个任务改变了东西（Compose 文件、带有新副本数的实验室设置、正在运行的栈）；备份和迁移被跳过，因为没有待执行的迁移。每个任务做什么在 [deploy 仓库指南](DEPLOY.zh.md)第 6 步中。

> **速查 — 第 10 步**
> - 🔑 **密钥：** `PROD_DEPLOY_SSH_KEY` → `~/.ssh/lab_key`
> - 📋 **inventory.ini：** `127.0.0.1`、实验室的 `ssh_port`、用户 `deploy`
> - 📊 **recap：** ok · changed · skipped · failed
> - ✅ **记住：** 秘密通过环境变量传递，从不经过命令行

---

## 第 11 步 — 阅读代码：一个脚本，三个步骤

脚本的骨架是一个针对第二个参数的 `case`：

```sh
LAB="${1:?usage: prod-chaine.sh <lab> <step>}"
STEP="${2:?usage: prod-chaine.sh <lab> <step>}"
```

```sh
case "$STEP" in
  infra)
```

`case` 之前的一切（模式、发布版本、秘密）由三个步骤共用；每个分支只做它自己的那部分。它不认识的步骤名会以 `unknown step '<step>'`（未知步骤）结束。三个作业用一个脚本，意味着只有一个地方要读，而且三个作业对发布版本和模式的理解总是一致的。

> **速查 — 第 11 步**
> - 🧩 **共用部分：** 模式、发布版本、秘密 · **case：** infra、socle、deployer
> - ✅ **记住：** `prod-chaine.sh <lab> <step>`

---

## 第 12 步 — 动手试试

1. **读最近一次发布。** 在 `devops-lab` 中：`python status.py --log deploy demo:infra 20`，然后对 `demo:socle` 和 `demo:deployer` 做同样的事。找到第 5 步的第一行和每个 recap。
2. **打开 Terraform 的记忆。** 在 GitLab 中，deploy 项目，**Operate ▸ Terraform states**：状态 `demo`。
3. **打开环境。** **Operate ▸ Environments ▸ prod-demo**：每一次走到 `deployer` 的发布。
4. **只看不碰。** 在 `main` 的最后一条流水线上：`python status.py --play deploy demo:lancer PLAN_SEULEMENT=1`，然后 `python status.py --wait`。读 `demo:infra`：它写着 `Plan only` 吗？
5. **读模式文件。** 在 GitLab 中打开那条流水线的作业 `demo:lancer`，然后 **Browse**（浏览）它的产物：`lancer.env`。

---

## 第 13 步 — 命令速查表

| 我想要…… | 怎么做 |
| --- | --- |
| 发布实验室 | 在 `main` 的最后一条流水线上点击 ▶ `demo:lancer`，或者 `python status.py --play deploy demo:lancer`；那里已经启动过？先点 **New pipeline** |
| 只看 Terraform 的计划 | 同上，加上 `PLAN_SEULEMENT=1` |
| 接受一个会替换 VM 的计划 | 同上，读过计划之后加上 `PROD_REPLACE_VM=1` |
| 读某一步的日志 | `python status.py --log deploy demo:infra`（或 `demo:socle`、`demo:deployer`） |
| 等这条链结束 | `python status.py --wait` |
| 查看 Terraform 的状态 | GitLab：Operate ▸ Terraform states |
| 查看实验室的部署 | GitLab：Operate ▸ Environments ▸ prod-demo |

---

## 第 14 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 手动作业（manual job） | 等待点击的作业 | ▶ `demo:lancer` |
| 产物（artifact） | 作业留给后面作业的文件 | `lancer.env` |
| 模式（mode） | 这次发布可以做什么 | `appliquer`、`plan` |
| 状态（state） | Terraform 对它创建过的东西的记忆 | GitLab，Operate ▸ Terraform states |
| 计划（plan） | 在改变之前，Terraform 会改变什么 | `tfplan`、`plan.json` |
| 替换（replacement） | 先销毁，再重新创建 | `-/+`，没有 `PROD_REPLACE_VM=1` 时被拒绝 |
| 清单（inventory） | Ansible 的服务器清单 | `inventory.ini` |
| 回顾（recap） | Ansible 对一次运行的总结 | `ok=12 changed=3 …` |
| `eval` | 运行脚本在运行时拼出的命令 | 读取 `PROD_<LAB>_…` |

---

## 第 15 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| 推送之后实验室没有变化 | 实验室只在点击时才改变 | 点击 ▶ `demo:lancer` |
| `MODE INCONNU : RIEN N'EST APPLIQUÉ (lancer.env missing: relaunch demo:lancer)` | 某一步在它的产物过期（7 天）之后才被重试 | 在 `main` 上开一条新的流水线，在那里点击 ▶ `demo:lancer` |
| `This plan destroys or replaces N resource(s). …` | 计划会替换 VM 或别的东西 | 读计划；只有确实需要时，才开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 ▶ `demo:lancer` |
| `variable PROD_DEMO_S3_SECRET missing`（或 `…_DB_PASSWORD`） | 实验室的秘密从未创建 | 运行 `python bootstrap.py`（[搭建 GitLab](BOOTSTRAP.zh.md)） |
| `File variable PROD_DEPLOY_SSH_KEY missing` | 缺少部署密钥 | 运行 `python bootstrap.py` |
| `unknown lab 'x' (no clients/x/instance.yml)` | 作业指定了一个没有文件夹的实验室 | 添加 `clients/x/instance.yml`，或修正 `.gitlab-ci.yml` 中的 include |
| Ansible：`UNREACHABLE` | `127.0.0.1:<ssh_port>` 上没有任何回应 | 网关在运行吗？有这个实验室的 SSH 路由吗？`docker ps`；[让网关保持最新](GATEWAY-APPLY.zh.md) |
| 一次发布在开始之前一直等待 | 同一个实验室的另一次发布正在运行（`resource_group`） | 等它结束 |

---

## 在真实项目中

大多数公司里的组成部分都是一样的。一次**手动批准**（一个受保护的环境、一个“部署到生产环境”的按钮，有时需要两个人）启动发布。**Terraform** 先运行 `plan`，由一个人阅读，然后才 `apply`，通常借助 Atlantis 或 Terraform Cloud 之类的工具，把计划贴到合并请求上。一个会销毁东西的计划需要明确的批准，就像这里的 `PROD_REPLACE_VM=1`。**Ansible**（或其他配置工具）准备服务器并部署发布版本，通过一台**跳板机**（bastion）到达服务器，就像实验环境通过网关到达它的 VM 一样，使用的密钥来自秘密管理器。而且每一次生产环境的改变都会留下痕迹：谁点击了，哪个发布版本，哪个计划，例如对于 `app.example.com`。本指南的规则不变：一次点击，安全的默认值，一个你能读懂的计划，以及没有什么会被意外销毁。
