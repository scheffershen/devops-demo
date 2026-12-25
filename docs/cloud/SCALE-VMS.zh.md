# 在 vSphere 上扩容：一个站点用更多 VM

[English](SCALE-VMS.md) · **中文** · 返回[实验环境的站点](CLOUD.zh.md)

[实验环境的站点](CLOUD.zh.md)给生产环境一台 VM：`app-demo`，上面有两个 front 副本和两个 back 副本。同一台 VM 上的副本共享它的 CPU 和内存：这台 VM 满了，所有副本也就都满了（[扩缩容，"在 vSphere 上"](../local/SCALING.zh.md#在-vsphere-上同样的副本没有自动扩缩容程序)）。真正的处理能力来自**更多 VM**。本指南让站点 `demo` 拥有三台 VM：由同一个 Terraform 模块以同一种方式创建，由同样的 playbook 以同一种方式填充，站在同一个 pfSense 入口后面。数据库留在原处，即 `app-demo` 上；其他 VM 通过私有网络访问它。你不需要任何新工具：代码已经在 `repos/deploy-cloud` 里了。

> **⚠️ 尚未在真实的 vSphere 上运行过。** 本指南和它的代码是先写出来的（2026 年 12 月 21 日），只在一台 PC 上检查过（清单见[测试过什么，没测试什么](#测试过什么没测试什么)）。没有创建过任何 VM，没有任何 playbook 在三台主机上运行过，pfSense 从未见过六个服务器，**下文的任何时间都没有测量过**。pfSense 页面上的文字、HAProxy 的最后检查代码和 Terraform 的输出行，都是代码和文档让我们预期会看到的样子。如果某一步的表现和这里不同，请先看[每个初学者都会犯的错误](#每个初学者都会犯的错误)这张表；真正运行之后会修正本页。

| | 本指南之前 | 本指南之后 |
| --- | --- | --- |
| 生产环境的 VM | `app-demo`（`10.10.0.30`） | `app-demo`、`app-demo-2`（`10.10.0.32`）、`app-demo-3`（`10.10.0.33`）：三台，即上限 |
| `clients/demo/instance.yml` | `vm_ip: 10.10.0.30` | `vms: 3`、`min_vms: 2`、`max_vms: 3`、`vm_ips: …`（三个地址） |
| pfSense 的后端 `demo` | 四个服务器：`10.10.0.30`，端口 `3000` 到 `3003` | 六个服务器：三个地址各两个端口，`3000` 和 `3001` |
| front 和 back 的副本 | 两个，在一台 VM 上 | **每台** VM 上两个：各六个 |
| 数据库 `app_demo` | 在 `app-demo` 上，以 `mysql` 这个名字访问 | 仍然只在 `app-demo` 上；其他 VM 的 back 访问 `10.10.0.30:3306`，也只有它们能打开这个端口 |
| 谁来改变数量 | 你，在 `instance.yml` 里改，然后 ▸ `demo:lancer` | 一样；以后如果你愿意，可以交给[一个程序](AUTOSCALE-VMS.zh.md) |

**已经决定的**（2026 年 12 月 21 日）：

| 选择 | 状态 | 在哪里 |
| --- | --- | --- |
| 数据库留在 `app-demo` 上；其他 VM 通过 `10.10.0.30:3306` 访问它；站点防火墙只放行其他生产 VM | 已决定 | 第 1、6、7 步 |
| Terraform 用 `count` 创建 VM，一个 `moved` 块让今天这台 VM 成为 0 号。移除时去掉编号最大的那台 | 已决定 | 第 5 步 |
| vSphere 还有空间放两台 2 vCPU、4 GB、40 GB 的 VM | 已决定 | 第 1 步 |
| 每台 VM 上两个 front 副本，因此每台 VM 在 pfSense 里有两个位置（`max_replicas: 2`） | 已决定 | 第 1、3、4 步 |
| 上限是三台 VM，即 vSphere 的空间：`min_vms: 2`、`vms: 3`、`max_vms: 3`，地址 `10.10.0.30`、`10.10.0.32` 和 `10.10.0.33` | 已决定 | 第 1、4 步 |

**你需要什么。** [实验环境的站点](CLOUD.zh.md)做到第 12 步：生产环境在 `app-demo` 上运行一个发布版本，位于 pfSense 的后端 `demo` 后面。能离开 VM 的备份（[deploy-cloud 仓库的 README](../../repos/deploy-cloud/README.md#encrypted-backups-and-a-restore-drill)，"Encrypted backups and a restore drill" 一节）：第 2 步会在任何改动之前先保存数据库。vSphere 上有放两台 2 vCPU、4 GB、40 GB 的 VM 的空间，私有网络上 `10.10.0.32` 和 `10.10.0.33` 这两个地址空闲。

**每一页都用到的名称。** 与[实验环境的站点](CLOUD.zh.md)相同：`gitlab.example.com`、`demo.example.com`、`10.10.0.0/24`，pfSense 在 `10.10.0.1`，`applab` 在 `10.10.0.10`。请换成你自己的。

---

## 第 1 步 — 计划：三台 VM、六个位置、一个数据库

先写好计划再点击。后面每一步都从这里读取取值。

| VM | 在 Terraform 中的编号 | 地址 | 大小 | 上面有什么 |
| --- | --- | --- | --- | --- |
| `app-demo` | `module.instance[0]` | `10.10.0.30` | 2 vCPU、4 GB、40 GB | 两个 front、两个 back、**数据库 `app_demo`** 及其备份 |
| `app-demo-2` | `module.instance[1]` | `10.10.0.32` | 相同 | 两个 front、两个 back |
| `app-demo-3` | `module.instance[2]` | `10.10.0.33` | 相同 | 两个 front、两个 back |

`.30` 旁边的地址并不都是空闲的：`10.10.0.31` 是 scratch 实验室的（`clients/scratch/instance.yml`），实验环境的演练使用 `10.10.0.50` 和 `10.10.0.60`。所以新 VM 使用 `.32` 和 `.33`。

这个计划带出四条规则：

1. **一个模块。** 每台 VM 都从同一个模板克隆，大小相同、cloud-init 相同；只有名字和地址不同。它们不会彼此走样。
2. **每台 VM 除了它的副本，里面什么都不保存**：任何一台 VM 都能回答任何访问者。唯一的例外是 `app-demo`，它保存着数据库。停掉 `app-demo`，所有 VM 的 back 就都失去了数据库（见[在真实项目中](#在真实项目中)）。
3. **pfSense 把每个位置列出一次**，按最大规模列：`max_vms` 个地址 × 2 个端口 = 6 个服务器。一个位置如果它的 VM 不存在，或者还没准备好，它的健康检查就会失败，不会分到访问者。数量变化时，pfSense 永远不需要改。
4. **在下限和上限之间**：`1 ≤ min_vms ≤ vms ≤ max_vms`。上限 `max_vms: 3` 是 vSphere 的空间（`app-demo` 旁边还能放两台 VM）、六个位置，以及一个数据库能承受的连接数。代码最多接受 4（`scripts/lib.sh` 里的 `MAX_VMS=4`，由 `validate` 检查）：那是代码的上界，不是本实验环境的选择。下限（`min_vms: 2`）保证总有一台 VM 可以停下来；`validate` 会检查它，[自动扩缩容程序](AUTOSCALE-VMS.zh.md)也永远不会低于它。

> **速查 — 第 1 步**
> - 🖥️ **三台 VM，即上限**：`app-demo` `.30`、`app-demo-2` `.32`、`app-demo-3` `.33`
> - 🗄️ **一个数据库**：在 `app-demo` 上，其他 VM 通过 `10.10.0.30:3306` 访问
> - 🚪 pfSense 里**六个位置**：三个地址 × 端口 `3000`、`3001`
> - ✅ **记住**：`1 ≤ min_vms ≤ vms ≤ max_vms`；这里是 2 ≤ 3 ≤ 3

---

## 第 2 步 — 先保存数据库

本指南不会动数据，但 socle 作业会让 `app-demo` 的 MySQL 重启一次，以便打开它的端口（第 6 步）。现在先做一次备份。**在 `applab` 上**：

```bash
ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily
```

**你应该看到：** `/srv/app-mysql/backups/daily/` 下一个新文件的路径；如果打开了 VM 之外的备份，还会看到它被复制到的 `s3://…sql.gz.age` 地址。

**如果失败：** `the container app-mysql-mysql-1 does not exist` 说明生产环境不是[实验环境的站点](CLOUD.zh.md)第 12 步留下的样子：先把那一步做完。

> **速查 — 第 2 步**
> - 💾 **现在备份**：`ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily`
> - ✅ **记住**：真正算数的是 VM 之外的那份副本

---

## 第 3 步 — pfSense：后端 `demo` 里的六个位置，只录入一次

今天后端 `demo` 列着 `front1` 到 `front4`，都在 `10.10.0.30`，端口 `3000` 到 `3003`（[实验环境的站点](CLOUD.zh.md)第 10 步）。它要变成三个地址各两个端口。

**先检查生产环境的两个 front 在哪里。** 新列表在 `10.10.0.30` 上只保留端口 `3000` 和 `3001`。**在 `applab` 上**：

```bash
ssh prod sudo docker ps --filter name=app-prod-demo-front --format "{{.Names}} {{.Ports}}"
```

**你应该看到：** 两行，分别在 `3000` 和 `3001`：

```text
app-prod-demo-front-1 0.0.0.0:3000->3000/tcp
app-prod-demo-front-2 0.0.0.0:3001->3000/tcp
```

**如果有一个在 `3002` 或 `3003`：** 在下面的列表里把那个端口的服务器作为第七行保留，直到第 6 步变绿（部署作业会把两个 front 都移到 `3000` 和 `3001`），然后删掉它，Save，**Apply Changes**。

**列表。** 📍 **Services › HAProxy › Backend**，点 `demo` 的铅笔图标。在 **Server list** 里，改第三行和第四行，再加两行，使它恰好是：

| Name | Address | Port |
| --- | --- | --- |
| `front1` | `10.10.0.30` | `3000` |
| `front2` | `10.10.0.30` | `3001` |
| `front3` | `10.10.0.32` | `3000` |
| `front4` | `10.10.0.32` | `3001` |
| `front5` | `10.10.0.33` | `3000` |
| `front6` | `10.10.0.33` | `3001` |

每一行：**Mode** `active`，**Forwardto** `Address+Port`，**Encrypt(SSL)** 不勾，和最前面几行一样。**Health checking** 保持第 10 步的设置：**Health check method** `HTTP`，URL `/health`，检查频率留空（每秒敲一次门）。Save，然后 **Apply Changes**。📍 **Services › HAProxy › Backend** 现在显示 `demo` 有 **6** 个服务器。

**你应该看到：** 📍 **Services › HAProxy › Stats**，`demo` 这一块：`front1` 和 `front2` 为 **UP**，最后检查 `L7OK/200`；`front3` 到 `front6` 为 **DOWN**：还没有 VM 持有它们的地址。这是正常的：等待 VM 的位置不是故障，它不会分到访问者。`https://demo.example.com` 照常回答。

**如果失败：** 站点回答 `503`：`demo` 没有任何服务器通过检查。要么 front 不在 `3000` 和 `3001`（上面的检查），要么某一行地址写错了。把原来的四行改回去，Apply，再看一遍。

> **速查 — 第 3 步**
> - 🔎 **之前**：`ssh prod sudo docker ps --filter name=app-prod-demo-front` → `3000` 和 `3001`
> - 🚪 **后端 `demo`**：`front1` … `front6` = `.30`、`.32`、`.33` × `3000`、`3001`；同样的 HTTP `/health` 检查
> - 🔴 **四个 DOWN**：在 VM 存在之前，这是预期的
> - ✅ **记住**：只录入一次；`vms` 变化时 pfSense 不用改

---

## 第 4 步 — 在 `instance.yml` 里要三台 VM

**在 PC 上**，在 `repos\deploy-cloud` 里，在最新的 `main` 上：

```powershell
git checkout main
git pull
git checkout -b demo-3-vms
```

打开 `clients/demo/instance.yml`。删掉 `vm_ip: 10.10.0.30` 这一行，在它的位置写上这四行（文件末尾以注释的形式带着它们：把它们移上来，去掉 `# `），并把 `max_replicas` 改成 `2`：

```yaml
vms: 3
min_vms: 2
max_vms: 3
vm_ips: 10.10.0.30 10.10.0.32 10.10.0.33
```

| 键 | 含义 |
| --- | --- |
| `vms` | 生产环境现在运行几台 VM |
| `min_vms`、`max_vms` | 第 1 步的下限和上限 |
| `vm_ips` | 每个位置一个地址，共 `max_vms` 个，写在一行上；**第一个是 `app-demo` 的**。永远不要调换顺序，永远不要改一台已存在的 VM 的地址 |
| `replicas`（不变，`2`） | **每台 VM 上**的 front 和 back 副本数 |
| `max_replicas: 2` | 每台 VM 在 pfSense 里有两个位置：一台 VM 上的副本永远不能比这更多 |

`validate` 在每次推送时检查这条规则：`1 ≤ min_vms ≤ vms ≤ max_vms ≤ 4`（4 是代码的上界）；`vm_ips` 恰好有 `max_vms` 个地址，没有一个被网关、`applab`、预发布环境、另一个实验室占用，也没有在本实验室里出现两次；`max_replicas ≤ 2`；`vm_ips` 旁边不能有 `vm_ip`。想先在 PC 上像流水线那样运行它（PowerShell，在这个文件夹里）：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/validate.sh
```

**你应该看到**，在 `clients` 这一块里：

```text
demo ok (release 1.2.0, 3 VMs (2 to 3))
```

然后通过一个合并请求提交：

```powershell
git commit -am "demo: three VMs"
git push -u origin demo-3-vms
```

**如果失败：** 每一条拒绝都会说出它的规则，例如 `demo: min_vms '2', vms '4' and max_vms '3' must be numbers with 1 <= min_vms <= vms <= max_vms <= 4`，或者 `demo: vm_ips holds 2 address(es): it must hold max_vms (3), one per VM pfSense lists`。[每个初学者都会犯的错误](#每个初学者都会犯的错误)这张表给出每一种的修法。

> **速查 — 第 4 步**
> - ✏️ **代替 `vm_ip`**：`vms: 3` · `min_vms: 2` · `max_vms: 3` · `vm_ips: .30 .32 .33` · 以及 `max_replicas: 2`
> - 🧪 **`validate`**：`demo ok (release …, 3 VMs (2 to 3))`
> - ✅ **记住**：第一个地址是 `app-demo` 的；顺序永远不变

---

## 第 5 步 — Terraform 拿它做什么：一个模块、`count`，和一个 `moved` 块

这里什么都不用输入：`terraform/vm/main.tf` 已经会读取这个数量。值得读一遍：

```hcl
module "instance" {
  source = "../modules/instance"
  count  = var.vms

  name                  = count.index == 0 ? var.name : "${var.name}-${count.index + 1}"
  vm                    = merge(var.vm, { ip = var.ips[count.index] })
  vsphere               = var.vsphere
  deploy_ssh_public_key = var.deploy_ssh_public_key
}

moved {
  from = module.instance
  to   = module.instance[0]
}
```

| 行 | 含义 |
| --- | --- |
| `count = var.vms` | 同一个模块，用 `vms` 次：`module.instance[0]`、`[1]`、`[2]`。预发布环境和没有 `vms` 的实验室得到 `1` |
| `name = …` | 0 号保留名字 `app-demo`；其他的是 `app-demo-2`、`app-demo-3` |
| `vm = merge(var.vm, { ip = … })` | 所有 VM 的大小和网络相同；只有地址按顺序取自 `vm_ips` |
| `moved { … }` | 在有 `count` 之前，那唯一的 VM 叫 `module.instance`。这个块说明它现在是 0 号，还是同一台 VM。没有它，计划会销毁 `app-demo` 再重新创建，计划守卫会让作业停下 |

`scripts/lib.sh` 把数量和地址交给 Terraform（`TF_VAR_vms`、`TF_VAR_ips`），Terraform 会再检查一遍：`vms` 在 1 到 4 之间（代码的上界），每台 VM 一个地址，第一个地址是这台 VM 自己的。以后调低 `vms`，会移除编号最大的 VM：先是 `app-demo-3`。

**在创建任何东西之前先看计划。** 等 `validate` 变绿后，合并第 4 步的合并请求。在 `main` 上启动的流水线里，`prod` 这一列，打开 **`demo:lancer`**，📍 **Run job with variables**：键 `PLAN_SEULEMENT`，值 `1`，**Run job**。`demo:infra` 会自动跟着运行。

**你应该看到**，在 `demo:infra` 的日志里（其他行省略）：

```text
lab demo · mode plan · VMs app-demo, app-demo-2, app-demo-3 (10.10.0.30, 10.10.0.32, 10.10.0.33) · release 1.2.0 (…) · 2 copies of each, on each VM

===== Terraform: plan of the VMs of demo (3) =====
  # module.instance[1].vsphere_virtual_machine.vm will be created
  # module.instance[2].vsphere_virtual_machine.vm will be created
Plan: 2 to add, 0 to change, 0 to destroy.
module.instance[1].vsphere_virtual_machine.vm: create
module.instance[2].vsphere_virtual_machine.vm: create
Plan only: nothing is applied.
```

计划后面那两行是计划守卫（`scripts/tf-plan-guard.py`）输出的：两次创建可以通过；如果有删除，就会在这里停下，由人启动的每一次都是这样。`app-demo` 不在其中：它保持原样。

**更早的 VM 会多出两行。** 你的 `app-demo` 是在 `main.tf` 有 `count` 之前由 Terraform 创建的吗？那么计划和守卫还会说一次它移动了。vSphere 里什么都不变：

```text
  # module.instance.vsphere_virtual_machine.vm has moved to module.instance[0].vsphere_virtual_machine.vm
module.instance[0].vsphere_virtual_machine.vm: moved from module.instance.vsphere_virtual_machine.vm
```

**如果失败：** 计划显示 `1 to destroy`，或者作业以 `Automatic apply blocked for app-demo` 结束：你的 `main.tf` 里缺少 `moved` 块，或者 `vm_ips` 不是以 `10.10.0.30` 开头。把它改对；这里永远不要用 `PROD_REPLACE_VM=1` 启动：它会把 `app-demo` 重建成空的。

**其他每个实验室，以及预发布环境。** 它们保持一台 VM。如果这台 VM 也早于 `count`，它们的下一次计划会出现同样的 `has moved` 一行，只出现一次，同时是 `0 to add, 0 to change, 0 to destroy`。作业会应用它（只改变 Terraform 的记忆，vSphere 里什么都不变），之后的计划又是空的。输出会多两行：`ips` 和 `names`，在 `ip` 和 `name` 旁边。

> **速查 — 第 5 步**
> - 🧬 **`count = var.vms`**：一个模块，`vms` 台 VM，名叫 `app-demo`、`app-demo-2`、`app-demo-3`
> - 🔀 **`moved`**：在有 `count` 之前创建的 VM 成为 0 号，不受影响；更新的 VM 本来就是 0 号
> - 👀 **预览**：带 `PLAN_SEULEMENT=1` 的 ▸ `demo:lancer` → `Plan: 2 to add, 0 to change, 0 to destroy.`
> - ✅ **记住**：计划里有删除，你的启动就会停下；这里永远不要用 `PROD_REPLACE_VM=1` 去回应它

---

## 第 6 步 — ▸ `demo:lancer`：VM 诞生，然后被填充

⚠️ **点击之前，先选一个访问少的时段。** `app-demo` 正在为真实的访问者工作，而它会被动两次。它的 MySQL 会重启一次，以便发布它的端口：站点可能有几秒钟显示数据库错误。然后它的两个 front 会重新启动一次，因为它们的端口范围缩小为 `3000`-`3001`：如果这时新 VM 还没准备好，站点在这几秒钟里可能回答 `503`。第 2 步的备份做了吗？

**先开一条新的流水线。** 在预览用的那条流水线里再点 `demo:lancer` 是不行的：GitLab 会重新运行这个按钮，但不会重新运行它后面的三个作业，因为它们已经通过了；而且 **Retry** 会保留变量 `PLAN_SEULEMENT=1`。所以：📍 **App Lab › deploy › Build › Pipelines › New pipeline**，分支 `main`，**New pipeline**。它会先用 `staging.yml` 里写的那一对重新运行预发布环境的作业：正常情况下，那里什么都不会变。

在这条新的流水线里，点击 ▸ **`demo:lancer`**，不带变量。三个作业会自动跟着运行，和[实验环境的站点](CLOUD.zh.md)第 12 步一样，只是现在每个都作用在三台 VM 上。把 pfSense 的 Stats 页面开在流水线旁边。

| 作业 | 现在做什么 | 要找的行 |
| --- | --- | --- |
| `demo:infra` | Terraform：并排克隆两次模板 | `Apply complete! Resources: 2 added, 0 changed, 0 destroyed.`；输出 `names` 和 `ips` 各有三项 |
| `demo:socle` | Ansible 同时作用于三台主机：每台装 Docker、站点防火墙和代理；数据库任务只在 `app-demo` 上执行，它现在发布 `10.10.0.30:3306`；另外两台上建一个空的网络 `app-db` | `===== Ansible: socle of the VMs of demo (3) =====`；`TASK [Start the database]` `changed: [app-demo]`（仅此第一次：Compose 重建容器以打开端口；之后的运行为 `ok`）、`skipping: [app-demo-2]`、`skipping: [app-demo-3]`；每台主机一行汇总 |
| `demo:deployer` | Ansible 作用于三台主机：每台 VM 上部署发布版本，两个 front 和两个 back；备份和迁移只在 `app-demo` 上执行；然后每台 VM 检查 pfSense 能访问到它的每一个 front | 六行 `pfSense received an HTTP 2xx reply from app-prod-demo front <id> on 10.10.0.3x:300x` |

**中间的那一刻。** `demo:infra` 变绿时，客户端里 `app-demo-2` 和 `app-demo-3` 已经开机，位于 `VSPHERE_FOLDER` 的文件夹里（`devops/apps`，在 `app-demo` 旁边），但 pfSense 仍然把 `front3` 到 `front6` 标为 **DOWN**：VM 有应答，但它们的端口上还没有任何东西在监听。开机的 VM 并不是准备好的 VM：Docker、防火墙和副本要等 socle 和部署作业，几分钟之后才到。在此期间，健康检查把这些位置挡在外面，所以每个访问者仍然落在 `app-demo` 上。预计 `front3` 到 `front6` 会在部署作业里出现它们那台 VM 的那一行之后几秒变成 **UP**。

**要多久。** 还没有测量。Terraform 同时创建两个克隆；socle 作业在两台全新的 VM 上安装 Docker；部署作业在那里拉取镜像。初版设计估计从点击到最后一个 UP 大约八分钟：计时，把你的数字写在这里。

**你应该看到**，在 `demo:socle` 的末尾，每台新 VM 一行：

```text
app-demo-2 is ready: Docker Compose …, database app_demo on 10.10.0.30, agent pushing to 10.10.0.10
```

而 `app-demo` 和以前一样：`app-demo is ready: Docker Compose …, database app_demo, agent pushing to 10.10.0.10`。部署作业变绿时，上面预告的两次短暂中断就结束了。

**如果失败：** 见[每个初学者都会犯的错误](#每个初学者都会犯的错误)。最可能的情况：部署作业等了 60 秒，以 `no fresh HTTP 2xx reply to pfSense on 10.10.0.32, ports [3000]` 结束（pfSense 里缺这个位置，或者第 3 步没有点 **Apply Changes**）；以及新 VM 上的 back 访问不到它的数据库（第 7 步说明怎么查看）。

> **速查 — 第 6 步**
> - 🌙 **先选访问少的时段**：`app-demo` 的数据库和 front 会重启一次
> - 🆕 **在 `main` 上开一条新的流水线**：预览用的那条不会把它的三个作业再运行一遍
> - ▶️ **▸ `demo:lancer`**：infra（2 added）→ socle（三台主机，数据库只在 `app-demo` 上）→ deployer（检查六个端口）
> - 🔴 **在 infra 和部署之间**：新的位置保持 DOWN；没有访问者会去那里
> - ⏱️ **计时**：从点击到最后一个 UP；尚未测量
> - ✅ **记住**：开机不等于准备好

---

## 第 7 步 — 检查：六个位置 UP，一个数据库

**在 `applab` 上给新 VM 起名字**，就像[实验环境的站点](CLOUD.zh.md)第 9 步给 `prod` 做的那样：

```bash
cat >> ~/.ssh/config <<'EOF'
Host prod-2
    HostName 10.10.0.32
Host prod-3
    HostName 10.10.0.33
Host prod-2 prod-3
    User deploy
    IdentityFile ~/devops-lab/secrets/lab_ssh_key
EOF
```

**第二台 VM 上的副本。** **在 `applab` 上**：

```bash
ssh prod-2 sudo docker ps --filter name=app-prod-demo --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

**你应该看到：** 两个 front，在 `3000` 和 `3001`，两个 back，没有 MySQL：

```text
NAMES                   STATUS                   PORTS
app-prod-demo-front-1   Up 2 minutes (healthy)   0.0.0.0:3000->3000/tcp
app-prod-demo-front-2   Up 2 minutes (healthy)   0.0.0.0:3001->3000/tcp
app-prod-demo-back-1    Up 2 minutes (healthy)   80/tcp
app-prod-demo-back-2    Up 2 minutes (healthy)   80/tcp
```

**数据库，只对其他 VM 开放。** **在 `applab` 上**，看三样：

```bash
ssh prod sudo docker ps --filter name=app-mysql --format "{{.Names}} {{.Ports}}"
ssh prod sudo nft list chain inet app_lab_site db_sources
ssh prod-2 "timeout 3 bash -c '</dev/tcp/10.10.0.30/3306' 2>/dev/null && echo open || echo closed"
timeout 3 bash -c '</dev/tcp/10.10.0.30/3306' 2>/dev/null && echo open || echo closed
```

**你应该看到：** MySQL 只发布在私有地址上；规则里列着另外两个位置；从 `app-demo-2` 看端口是 `open`，从 `applab` 自己看是 `closed`：

```text
app-mysql-mysql-1 10.10.0.30:3306->3306/tcp, 33060/tcp
table inet app_lab_site {
	chain db_sources {
		ip saddr { 10.10.0.32, 10.10.0.33 } return
		drop
	}
}
open
closed
```

**pfSense。** 📍 **Services › HAProxy › Stats**，`demo` 这一块：`front1` 到 `front6` 为 **UP**（`L7OK/200`）：每个位置都有了它的 VM，没有空着的。打开 `https://demo.example.com`，刷新几次：无论哪台 VM 回答，页面都一样。一小时后，`front1` 到 `front6` 的 **Total** 列显示的数字很接近：pfSense 让每个位置轮流接待（`front1` 和 `front2` 会多一点，因为一开始只有它们）。

**如果失败：** 从 `prod-2` 看是 `closed`：`app-demo` 上缺少 MySQL 的端口或那条规则（前两样能看出是哪一个）；在 `main` 上开一条**新的流水线**，在那里点击 ▸ `demo:lancer`：它的 socle 作业会把两者都写好。`ssh prod-2` 要密码或者超时：上面那段配置缺失或有拼写错误。

> **速查 — 第 7 步**
> - 🔑 **`~/.ssh/config`**：`prod-2` → `.32`，`prod-3` → `.33`
> - 🐳 **`ssh prod-2 sudo docker ps --filter name=app-prod-demo`**：两个 front，两个 back，没有 MySQL
> - 🗄️ **`10.10.0.30:3306`**：从 `prod-2` 是开的，从 `applab` 是关的
> - ✅ **记住**：六个位置 UP，已到上限；数据库只在 `app-demo` 上

---

## 第 8 步 — 以后改变数量

| 你想要 | 在 `instance.yml` 里 | pfSense | 计划会说什么 |
| --- | --- | --- | --- |
| 第四台 VM | `vms: 4` 会被 `validate` 拒绝：超过了 `max_vms: 3` | — | — |
| 更高的上限 | 先要 vSphere 上有空间和一个空闲地址；然后 `max_vms: 4`，`vm_ips` 里加第四个地址 | 多两行：`front7` 和 `front8`，Apply | 什么都没有，直到 `vms` 调高 |
| 第五台 VM | `max_vms: 5` 会被 `validate` 拒绝：4 是代码的上界 | — | — |
| 少一台 VM | `vms: 2` | 不用动 | `module.instance[2]… will be destroyed`：**作业会停下**（见下文） |
| 回到一台 VM | 不在本指南范围内：数据库的端口和 `vm_ips` 保持原样 | — | — |

**移除一台 VM。** 调低 `vms` 会销毁编号最大的 VM，先是 `app-demo-3`，永远不会是 `app-demo`。对由人启动的作业，计划守卫会拦下任何删除。`app-demo` 以外的 VM 什么都不保存，所以失去它不会丢数据，但它当时的访问者会遇到错误，直到健康检查把它排除。只有一种移除能通过守卫：自动扩缩容程序的移除，它只移除最新的那台，一次一台，并且先把它排空（[在 vSphere 上自动扩缩容](AUTOSCALE-VMS.zh.md)第 7 步）。手动的话，唯一的办法是审阅过的计划加上 `PROD_REPLACE_VM=1`，而且只用于 `app-demo` 以外的 VM。

**有了 `autoscale: on`**，`vms` 不再是 VM 的数量，只是它的起点：请先读那篇指南。

> **速查 — 第 8 步**
> - ➕ **更多**：把 `vms` 调高，最多到 `max_vms`；pfSense 不变
> - ➖ **更少**：计划会删除编号最大的那台；守卫会拦下，除非是自动扩缩容程序要求的
> - ✅ **记住**：永远不要把 `vms` 调到 `min_vms` 以下；`validate` 会拒绝

---

## 第 9 步 — 一页看完全部

**顺序**

1. 备份：`ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily`（第 2 步）。
2. pfSense：生产环境的 front 在 `3000`、`3001`；后端 `demo` 列出 `front1` … `front6`；Apply（第 3 步）。
3. `instance.yml`：`vms: 3`、`min_vms: 2`、`max_vms: 3`、`vm_ips: 10.10.0.30 10.10.0.32 10.10.0.33`、`max_replicas: 2`，没有 `vm_ip`；合并请求；合并（第 4 步）。
4. 带 `PLAN_SEULEMENT=1` 的 ▸ `demo:lancer`：两次创建，没有销毁（第 5 步）。
5. 在访问少的时段，在 `main` 上开一条**新的流水线**，然后 ▸ `demo:lancer`：infra、socle、deployer；计时（第 6 步）。
6. `~/.ssh/config`：`prod-2`、`prod-3`；`docker ps`、数据库的规则、Stats（第 7 步）。

**会再次用到的命令**

| 我想… | 在哪里 | 命令 |
| --- | --- | --- |
| 查看一台 VM 的副本 | `applab` | `ssh prod-2 sudo docker ps --filter name=app-prod-demo` |
| 查看哪些位置有应答 | pfSense | 📍 **Services › HAProxy › Stats** |
| 查看谁可以打开数据库 | `applab` | `ssh prod sudo nft list chain inet app_lab_site db_sources` |
| 只看计划不应用 | GitLab | 带 `PLAN_SEULEMENT=1` 的 ▸ `demo:lancer` |
| 推送前检查文件 | PC | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/validate.sh` |

> **速查 — 更多 VM 的三条规则**
> - 🧩 **更多副本 = 更多 VM**，每台什么都不保存；数据库单独放在 `app-demo` 上
> - 🚪 **一个模块让它们完全相同；一个入口敲每个位置的门**，每个位置只列一次
> - ⏱️ **一台 VM 要几分钟**：提前扩容，在 `min_vms` 和 `max_vms` 之间

---

## 术语

| 术语 | 含义 |
| --- | --- |
| 位置（place） | pfSense 后端里的一行服务器：一个地址加一个端口，那里可能有一个 front 副本 |
| `count` | Terraform 的一个设置，把一个模块或资源复制成几份，从 0 开始编号 |
| `moved` 块 | Terraform 的一个块，说明某个对象换了地址：不销毁，也不创建 |
| 下限、上限 | `min_vms` 和 `max_vms`：VM 永远不少于、不多于这个数 |
| 发布的端口 | VM 上通向某个容器的端口；这里是 `10.10.0.30:3306`，通向 MySQL |
| `L7OK`、`L4CON`、`L4TOUT` | HAProxy 的最后检查：页面有应答 / 连接被拒绝 / 规定时间内没有任何应答 |

---

## 每个初学者都会犯的错误

| 现象 | 原因 | 修法 |
| --- | --- | --- |
| `validate`：`vm_ip and vm_ips together` | 保留了 `vm_ip` | 删掉 `vm_ip`：`vm_ips` 的第一个地址代替它 |
| `validate`：`… must be numbers with 1 <= min_vms <= vms <= max_vms <= 4` | 某个数字顺序不对（`vms: 4` 超过了 `max_vms: 3`）、大于 4，或者是个单词 | 第 1 步的规则 |
| `validate`：`vm_ips holds 2 address(es): it must hold max_vms (3)` | 每个位置一个地址，共 `max_vms` 个 | 写三个地址，即使某台 VM 还不存在 |
| `validate`：`vm_ips: '10.10.0.31' is already used` | 这个地址属于网关、`applab`、预发布环境、另一个实验室，或者出现了两次 | 一个空闲地址（第 1 步） |
| `validate`：`… <= max_replicas <= 2` | 一台 VM 上的副本比它在 pfSense 里的两个位置还多 | `max_replicas: 2` |
| 第 3 步之后站点回答 `503` | `app-demo` 的 front 原来在 `3002` 或 `3003` 上 | 第 3 步的检查；把那个位置保留到第 6 步 |
| `demo:infra`：`1 to destroy`，然后 `Automatic apply blocked for app-demo` | 旧的 `main.tf` 没有 `moved`、`vm_ips` 不以 `10.10.0.30` 开头，或者调低了 `vms` | 改对；永远不要对 `app-demo` 用 `PROD_REPLACE_VM=1` |
| `demo:infra`：`ips: at least one address per VM, and the first one is vm.ip.` | `lib.sh` 和 `terraform/vm` 来自仓库的不同版本 | 两者都从同一个提交拉取 |
| `demo:socle` 在 `app-demo-2` 上等了五分钟，然后 SSH 失败 | 克隆没有拿到它的地址：已经有一台 VM 占着 `10.10.0.32`，或者 cloud-init 没有运行 | 启动前 `ping 10.10.0.32` 必须失败；模板（[实验环境的站点](CLOUD.zh.md)第 4 步） |
| `demo:deployer`：`no fresh HTTP 2xx reply to pfSense on 10.10.0.32, ports [3000]` | pfSense 没有 `10.10.0.32:3000` 这个位置，或者改动没有应用 | 第 3 步：那一行，然后 **Apply Changes** |
| `demo:deployer`：`app-demo-2` 的 back 一直不健康 | 它们访问不到 `10.10.0.30:3306` | 第 7 步的三样检查；然后在 `main` 上开一条新的流水线，在那里点击 ▸ `demo:lancer`：它的 socle 作业会写好 `app-demo` 的规则和 MySQL 的端口 |
| `app-demo-2` 上没有备份文件，也没有备份定时器 | 只有 `app-demo` 保存数据库 | 预期如此：备份都是 `app-demo` 的 |

---

## 测试过什么，没测试什么

2026 年 12 月 21 日，在 PC 上，没有任何 vSphere、pfSense 或 GitLab：

- `scripts/test-scale-vms.py`：`validate` 的规则（接受和拒绝的情况）；计划守卫面对一次移动加两次创建（删除仍然被拦下）；三台主机的清单和 Ansible 新增的变量；第一台 VM 和其他 VM 上的防火墙模板和设置模板。实验环境原有的 `test-safeguards.py` 和 `test-gateway-replicas.py` 没有改动，并且通过。
- Terraform 1.9：`fmt`、`validate`，以及用模拟 vSphere provider 的 `terraform/vm/tests/vms.tftest.hcl`：一台 VM，名字和地址与以前相同；三台 VM `app-demo`、`app-demo-2`、`app-demo-3`；五台被拒绝；地址太少被拒绝。
- Ansible：三个 playbook 的 `--syntax-check`。渲染出来的防火墙规则通过了 `nft --check`。
- `validate.sh` 在实验环境自己的 `clients/` 上给出和以前相同的结果。

从 GitLab 的文档和代码中读到、没有在这里试过的：在同一条流水线里第二次点击 `demo:lancer`，不会重新启动已经通过或失败的作业；所以第 6 步要开一条新的流水线。

没有测试、留给真正运行的：真实状态上的 `moved` 那一行；同时创建两个克隆；socle 在三台主机上运行；真实 VM 上 MySQL 发布的端口和防火墙规则；`app-demo-2` 的 back 访问 `10.10.0.30`；pfSense 带六个服务器，以及它对没有 VM 的位置、对还没准备好的 VM 显示什么最后检查；所有时间。

---

## 在真实项目中

| 在本指南中 | 在真实项目中 | 为什么 |
| --- | --- | --- |
| 数据库在 `app-demo` 上，和副本放在一起 | 数据库放在自己的服务器上，或使用托管数据库，并带一个副本 | 这样任何 VM 都可以停下，包括 `app-demo` |
| pfSense 手工列出六个位置 | 由流水线告诉负载均衡器有哪些 VM（通过 API，或服务发现） | 不需要维护一份要保持同步的列表 |
| 三台 VM 同时部署 | 一次一台 VM（滚动更新），先把它的位置排空 | 站点永远不会同时失去所有副本 |
| 你选定 `vms`，然后点击；或者每十分钟一条[定时流水线](AUTOSCALE-VMS.zh.md) | 负载均衡器后面的自动扩缩容组根据测量值增减 VM，在最小值和最大值之间 | 夜里没有人盯着负载 |
| 新 VM 现装 Docker、现拉镜像 | 一个已经包含它们的模板 | 几分钟变成几秒钟 |
| `count`：VM 编号 0、1、2 | `for_each`，每台 VM 一个名字 | 移除中间的一台不会让其他 VM 重新编号 |

无论用什么工具，规则不变：副本里面什么都不保存，状态放在一个地方，每个位置都有健康检查，有下限和上限，并且在高峰到来之前扩容，因为一台 VM 要几分钟。
