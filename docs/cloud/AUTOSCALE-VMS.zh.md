# 在 vSphere 上自动扩缩容：随负载来去的 VM

[English](AUTOSCALE-VMS.md) · **中文** · 返回[在 vSphere 上扩容](SCALE-VMS.zh.md)

[在 vSphere 上扩容](SCALE-VMS.zh.md)给了站点 `demo` 三台 VM，以及文件里一个只有人才会改的数字。本指南把这个数字交给一个程序。每十分钟，一条定时流水线询问 Prometheus：这些 VM 有多忙？然后决定：保持、多一台、少一台。接着它启动的，正是你点击 ▸ `demo:lancer` 之后的那三个作业。它是实验环境里 [`autoscale.py`](../local/AUTOSCALE.zh.md) 的大姐姐，只是增减的是 VM，而不是副本。

> **⚠️ 尚未在真实的 vSphere 上运行过。** 本指南和它的代码是先写出来的（2026 年 12 月 25 日），只在一台 PC 上检查过：离线测试，以及一个 vSphere 模拟器（清单见[测试过什么，没测试什么](#测试过什么没测试什么)）。没有运行过任何定时流水线，没有排空或移除过任何 VM，**下文的任何时间都没有测量过**。文中的日志是代码会打印的内容，数字只是例子；Terraform、pfSense 和 GitLab 自己的文字来自它们的文档。

| | 本指南之前 | 本指南之后 |
| --- | --- | --- |
| 谁来改变 VM 的数量 | 你：`instance.yml` 里的 `vms`，然后 ▸ `demo:lancer` | 作业 `demo:autoscale`，每十分钟一次，在 `min_vms` 和 `max_vms` 之间 |
| `vms` 的含义 | 运行几台 VM | 数量的起点；之后的数量以 Terraform 状态里的为准 |
| 移除一台 VM | 被计划守卫拦下 | 只能是最新的那台，一次一台，先让访问者离开 |
| 谁来发布版本 | 你 | 仍然是你，永远是你 |

**已经决定的：**

| 选择 | 在哪里 |
| --- | --- |
| 测量的是 VM 的 CPU，取 10 分钟的平均值；一台 VM 应当承担 60 % | 第 1、2 步 |
| 需要更多 VM：立刻加；减少：平静 30 分钟之后减一台 | 第 1 步 |
| VM 的数量从 Terraform 的状态里读；Prometheus 只说明它们有多忙、哪些在提供服务 | 第 2、5 步 |
| 一个决定的有效期是十分钟，过后就被拒绝 | 第 7 步 |
| 自动扩缩容程序只改变数量，从不改变发布版本；它会修复一条中途停下的链路 | 第 8 步 |
| pfSense 不变：要离开的 VM 自己关上门 | 第 7 步 |

**你需要什么。** [在 vSphere 上扩容](SCALE-VMS.zh.md)已经做完：三台 VM，后面是六个位置。[实验环境的站点](CLOUD.zh.md)第 13 步的监控：每台 VM 都把数字发给 `applab`。在项目 `app-lab/deploy` 里拥有 Maintainer 角色：只有 Maintainer 才能锁定 Terraform 的状态。

**每一页都用到的名称。** 与[实验环境的站点](CLOUD.zh.md)相同：`gitlab.example.com`、`demo.example.com`、`10.10.0.0/24`，pfSense 在 `10.10.0.1`，`applab` 在 `10.10.0.10`。请换成你自己的。

---

## 第 1 步 — 用手算一遍规则

三行就决定了一切：

1. **需要的 VM = 在线的 VM × 忙碌程度 ÷ 60**，向上取整，永远不低于 `min_vms`，不高于 `max_vms`。
2. **需要更多？** 立刻加：访问者现在就在等。
3. **需要更少？** 只减一台，而且要满足两个条件：负载已经低了 30 分钟，**并且**这 30 分钟里一直是同样的几台 VM。

| 在线的 VM | 忙碌程度 | 算式 | 决定 |
| --- | --- | --- | --- |
| 3 | 45 % | 3 × 45 ÷ 60 = 2.25 → 3 | 保持 3 |
| 3 | 26 % | 3 × 26 ÷ 60 = 1.3 → 2 | 平静 30 分钟之后减一台 |
| 2 | 80 % | 2 × 80 ÷ 60 = 2.67 → 3 | 现在就加一台 |
| 3 | 86 % | 3 × 86 ÷ 60 = 4.3 → 5 | 保持 3：到上限了 |
| 2 | 5 % | 1 | 保持 2：到下限了 |

**为什么是 60 而不是 90？** 一台新 VM 要几分钟才能就绪。空着的 40 % 用来接待这段时间里到来的访问者。**为什么等 30 分钟？** 负载短暂停顿不等于高峰结束。如果不等，同一台 VM 会整天走了又来：这叫**抖动**（flapping）。

四个数字写在 `scripts/autoscale-vms.py` 里：`TARGET = 60`、`WINDOW = 10`、`COOLDOWN = 30`、`STEP = 60`。作业在 `ci/labo.yml` 里又给出第一个和第三个：`--target 60 --cooldown 30`。要改就在那里改。

> **速查 — 第 1 步**
> - 🧮 **需要的数量** = 在线数 × 忙碌程度 ÷ 60，向上取整，在 `min_vms` 和 `max_vms` 之间
> - ⬆️ **增加**：立刻 · ⬇️ **减少**：一台，平静 30 分钟之后
> - ✅ **记住**：加晚了，失去的是访问者；减晚了，只多花一点电

---

## 第 2 步 — 亲眼看看这些数字

这一步什么都不改变：你向 Prometheus 提的，正是程序会提的问题。**在 PC 上**，打开一条隧道，并保持窗口开着：

```powershell
ssh -L 9090:127.0.0.1:9090 applab
```

打开 `http://localhost:9090`，**Query** 页面，粘贴，**Execute**。

**每台 VM 有多忙？**

```text
100 * (1 - avg by (host) (rate(node_cpu_seconds_total{job="node", mode="idle", host=~"app-demo(-[0-9]+)?"}[10m])))
```

**你应该看到：** 每台生产 VM 一行，数字在 0 到 100 之间。

| 部分 | 含义 |
| --- | --- |
| `node_cpu_seconds_total{mode="idle"}` | 从 VM 启动算起，每个处理器空闲了多少秒 |
| `rate(…[10m])` | 最近 10 分钟里这个数字增长得多快：1 = 一直空闲 |
| `avg by (host)` | 每台 VM 一个数字，而不是每个处理器一个 |
| `100 * (1 - …)` | 从"空闲"变成"忙碌"，以 % 表示 |
| `host=~"app-demo(-[0-9]+)?"` | `app-demo`、`app-demo-2`、`app-demo-3`；不包括 `app-staging`。程序会写出确切的名字 |

**哪些 VM 在提供服务？**

```text
sum by (host) (app_replica_ready{job="node", project="app-prod-demo", service="front"})
```

**你应该看到：** 每台 VM 都是 `2`：它的两个 front 都准备好了。只要至少有一个准备好，程序就认为这台 VM"在线"。

**VM 的数量从哪里来？** 不是从这里。如果某台 VM 的代理停了，它就会从 Prometheus 里消失，而 VM 其实还在工作。如果程序在这里数，它会以为只有两台，而实际上有三台。所以它读取 GitLab 里 **Terraform 的状态**（📍 **deploy › Operate › Terraform states**，`demo`）：真正创建过的 VM 的清单。

**如果失败：** 一行都没有：代理连不上 `applab`；见 [`applab`，第 6 步](APPLAB.zh.md#第-6-步--alloy每台虚拟机的代理)。这种情况下，自动扩缩容程序什么都不会决定，并且会说出来。

> **速查 — 第 2 步**
> - 🚇 **隧道**：`ssh -L 9090:127.0.0.1:9090 applab` → `http://localhost:9090` › Query
> - 🌡️ **忙碌程度**：Prometheus · 🔢 **有几台 VM**：Terraform 的状态
> - ✅ **记住**：没有数字不等于数字很低：数据有缺口，就什么都不决定

---

## 第 3 步 — 打开它：一行配置，两个按钮

**在 PC 上**，在 `repos\deploy-cloud` 里：

```powershell
git checkout main
git pull
git checkout -b demo-autoscale
```

在 `clients/demo/instance.yml` 里，`vm_ips` 下面加上这一行（文件末尾以注释的形式带着它）：

```yaml
autoscale: on
```

```powershell
git commit -am "demo: autoscale on"
git push -u origin demo-autoscale
```

打开合并请求。`validate` 现在会说 `demo ok (release 1.2.0, 3 VMs (2 to 3), autoscale on)`。合并它。

**现在还什么都不会扩缩容**：还没有定时任务。在 `main` 上启动的流水线里，点击两个按钮，各一次：

| 按钮 | 为什么 |
| --- | --- |
| ▸ `ops:apply` | 让告警 `HostSilent` 学会放过一台有意移除的 VM。没有它，每次移除都会报"app-demo-3: no number received" |
| ▸ `demo:lancer` | 你的这次启动会在 `app-demo` 上留下两张便条：哪些 VM 应该存在，以及你启动了什么（一个指纹）。只有仓库仍然和这个指纹一致，自动扩缩容程序才会启动链路 |

**你应该看到：** `demo:infra` 说 `No changes for app-demo.`；`demo:socle` 和 `demo:deployer` 变绿。一分钟后，在 Query 页面上，`app_lab_launched` 给出一行，`app_vm_expected` 给出三行，值都是 `1`。

**没有这一行** `autoscale: on`，实验室和以前完全一样：数量就是 `vms`，定时运行什么都不决定。只有一台 VM 的实验室不能用它：`validate` 会回答 `autoscale: on needs vms, min_vms, max_vms and vm_ips`。

> **速查 — 第 3 步**
> - ✏️ `instance.yml` 里的 **`autoscale: on`**，通过合并请求
> - 🔘 **各点一次**：▸ `ops:apply`，然后 ▸ `demo:lancer`
> - ✅ **记住**：从现在起，`vms` 只是数量的起点

---

## 第 4 步 — 定时任务，先彩排

📍 **deploy › Build › Pipeline schedules › New schedule**：

| 字段 | 值 |
| --- | --- |
| Description | `autoscale demo` |
| Interval pattern | **Custom**，`*/10 * * * *`：每十分钟 |
| Cron timezone | `UTC` |
| Target branch | `main` |
| Variables | `AUTOSCALE` = `demo`；彩排时再加 `PLAN_SEULEMENT` = `1` |
| Activated | 勾选 |

保存。**你就是所有者**：它的流水线以你的权限运行。如果你的账号被封锁，或者失去了这个角色，它们就不再工作。GitLab 在每个整十分之后几分钟才查看定时任务，所以大约会在 :03、:13、:23……启动，而不是 :00。

**你应该看到：** 一条带有 **Scheduled** 标签的流水线，只有四个作业：`demo:autoscale`、`demo:infra`、`demo:socle`、`demo:deployer`。没有预发布环境，没有别的实验室。在 `demo:autoscale` 里：

```text
lab demo: between 2 and 3 VMs, 60 % busy per VM, measure over 10 min, remove a VM after 30 min of low load
  Terraform's state: 3 VMs: app-demo, app-demo-2, app-demo-3
  Prometheus 10.10.0.10:9090: 3 VMs up, 45.0 % busy over 10 min
14:03:41    45.0 % busy  3 VMs up  -> keep 3
  lancer.env: APP_LAB=demo · APP_MODE=plan · APP_VMS=3 · APP_DATE=1767362621
```

**带 `PLAN_SEULEMENT=1` 时**，模式永远是 `plan`：作业做出决定并说出来，`demo:infra` 展示计划，什么都不应用。让它这样运行一两天。读一读那些决定：换作你，会做同样的决定吗？

**然后来真的：** 点 `autoscale demo` 的铅笔，删掉变量 `PLAN_SEULEMENT`，保存。

> **速查 — 第 4 步**
> - ⏰ **定时任务**：`*/10 * * * *`，`main`，`AUTOSCALE=demo`
> - 👀 **彩排**：`PLAN_SEULEMENT=1`：只决定，不应用
> - ✅ **记住**：这些流水线以定时任务所有者的权限运行

---

## 第 5 步 — 逐行看一次运行

| 作业 | 在定时运行中做什么 |
| --- | --- |
| `demo:autoscale` | 测量、决定，把决定写进文件 `lancer.env` |
| `demo:infra` | 读取这个文件；Terraform 创建或移除一台 VM，或者只展示计划 |
| `demo:socle` | 重新读取 Terraform 的状态，准备现有的 VM；`plan` 模式下什么都不做 |
| `demo:deployer` | 把**同一个**发布版本放到它们上面，并检查每个 front；`plan` 模式下什么都不做 |

这个文件就是 `demo:lancer` 写的那个，只是多了几行：

| 行 | 含义 |
| --- | --- |
| `APP_MODE=plan` 或 `appliquer` | 只看，或者动手（"appliquer"是法语的"应用"） |
| `APP_VMS=2` | 应该有几台 VM |
| `APP_RETIRER_VM=1` | 可以移除一台 VM（"retirer"是"拿走"） |
| `APP_DATE=…` | 决定的时刻，以秒为单位：超过十分钟，这个决定就被拒绝 |

**决定保持的运行**到此为止：模式是 `plan`，什么都不动。大多数运行都是这样。

**有疑问，就什么都不决定。** Prometheus 不出声、某台 VM 没有数字、GitLab 不给状态、站点不回答：作业会打印 `NOTHING IS DECIDED: …` 和原因，变红，并且不留下文件。另外三个作业不会启动。十分钟后，下一次运行再试。

> **速查 — 第 5 步**
> - 📄 **`lancer.env`**：决定，从一个作业传到下一个
> - 🔴 **`demo:autoscale` 变红**：什么都没有改变；读它的最后一行
> - ✅ **记住**：没有回答，永远不会被当成"没有负载"

---

## 第 6 步 — 多一台 VM

两台 VM，负载上升：

```text
  Prometheus 10.10.0.10:9090: 2 VMs up, 80.0 % busy over 10 min
15:23:40    80.0 % busy  2 VMs up  -> scale up to 3
  lancer.env: APP_LAB=demo · APP_MODE=appliquer · APP_VMS=3 · APP_DATE=1767367420
```

之后的链路就是[另一篇指南第 6 步](SCALE-VMS.zh.md#第-6-步---demolancervm-诞生然后被填充)的那条：VM 被克隆、准备、填充；pfSense 看到它的两个位置有应答，就把访问者送过去。没有人碰 pfSense。

**算一算时间。** 测量最多 10 分钟，等下一次运行最多 10 分钟，再加上一台 VM 需要的几分钟：突然的高峰，它是赶不上的。如果是你事先知道的高峰（促销、考试），不要等负载上来：前一天就把 `min_vms` 调到 `3` 并合并：下一次运行会带来第三台 VM。之后再改回去。

**上限。** 已有三台 VM 而还需要更多时，日志会说 `keep 3 (5 wanted: the ceiling)`。除此之外没有别的提醒。如果经常看到它，就说明需要更多空间（[另一篇指南第 8 步](SCALE-VMS.zh.md#第-8-步--以后改变数量)）。

**新的 VM 有新的身份。** 你下次在 `applab` 上输入 `ssh prod-3` 时，SSH 会说 `REMOTE HOST IDENTIFICATION HAS CHANGED`。它说得对：地址相同，机器却是另一台。只有当你知道这台 VM 是自动扩缩容程序重新创建的，才执行 `ssh-keygen -R 10.10.0.33`，然后重新连接。

> **速查 — 第 6 步**
> - ⬆️ **`scale up to 3`** → infra → socle → deployer → 位置 UP
> - 🧱 **`… wanted: the ceiling`**：去申请更多空间
> - ✅ **记住**：已知的高峰由人来准备：前一天 `min_vms: 3`

---

## 第 7 步 — 少一台 VM：放行、排空、移除

```text
  Prometheus 10.10.0.10:9090: 3 VMs up, 26.0 % busy over 10 min
  last 30 min: low load for 30 min · 3 VMs, unchanged for 30 min
21:43:40    26.0 % busy  3 VMs up  -> scale down to 2
  lancer.env: APP_LAB=demo · APP_MODE=appliquer · APP_VMS=2 · APP_RETIRER_VM=1 · APP_DATE=1767390220
```

30 分钟没到之前，那一行会说明走到哪里了：`low load for 20 min of 30 min: keep 3`。

**1. 计划守卫放行一次删除。** `scripts/tf-plan-guard.py` 读取计划。对自动扩缩容程序的启动，它只接受一件事：对最新那台 VM 的一次单纯删除，也就是要留下两台时的 `module.instance[2]`。其他一切都需要人来决定：`app-demo`（0 号，有数据库）、一次两台 VM、销毁后重新创建的 VM、大小的改变。

```text
module.instance[2].vsphere_virtual_machine.vm: delete, the newest VM: allowed (APP_RETIRER_VM)
```

对**你**的启动，守卫和以前一样严格：任何删除都会让作业停下。

**2. 排空这台 VM**：让访问者离开。`ansible/drain.yml` 只在 `app-demo-3` 上运行：

| 时刻 | 发生什么 |
| --- | --- |
| 立刻 | 它的防火墙拒绝所有通往 front 的**新**连接。已经打开的请求继续 |
| 几秒钟后 | pfSense 敲了三次门都没有应答：两个位置 DOWN，不再有新的访问者 |
| 10 到 60 秒 | 作业等到没有任何访问者的连接为止，最多 60 秒 |

```text
===== Ansible: drain app-demo-3 =====
app-demo-3 drained: pfSense sends it no visitor; 0 open connections after 14 s
```

**它的局限，直说。** 门对 pfSense 的健康检查和对访问者是同时关上的。在 pfSense 放弃这台 VM 之前的几秒钟里，它仍然会把一部分**新**访问者送过来。这些人敲的是一扇关着的门：他们要等，有的也许要等很多秒，少数人最后可能看到错误。时间很短，又是在平静的时段，但并不是零。要排空而没有这个空隙，就得让 front 在继续服务的同时说"我要走了"，或者先告诉 pfSense；本实验环境两者都不改。

**3. Terraform 移除这台 VM**：先关机，再删除。`app-demo-3` 什么都没有保存，所以什么都不会丢。

**如果中途出错**，VM 会留下来继续服务。排空失败：`app-demo-3 is not drained: nothing is removed.` 应用失败：门会重新打开。作业中途被取消：VM 上的一个定时器会在 15 分钟后把门打开。

**过期的决定会被拒绝。** 有人早上对昨晚的 `demo:infra` 点了 **Retry**：

```text
MODE INCONNU : RIEN N'EST APPLIQUÉ (the autoscaler's decision is 612 minutes old, 10 at most: the next run decides again)
```

（法语，意思是"模式未知：什么都没有应用"。）没有这条规则，昨晚的平静就会在早高峰里移除一台 VM。

**不会误报。** `HostSilent` 在某台 VM 不再发送数字时报警。有意移除不是沉默：`app-demo` 会说明 `app-demo-3` 不应该存在（`app_vm_expected` 为 `0`），告警就放过它。如果是 `app-demo-2` 沉默了，它照样报警。为什么不在 Alertmanager 里设一个"静默"？因为 VM 回来时得有人去结束它；忘了的话，它会掩盖真正的故障。

> **速查 — 第 7 步**
> - ✂️ **移除的**：最新的那台，一台，永远不是 `app-demo`
> - 🚪 **排空**：没有新访问者，已打开的请求做完，最多 60 秒
> - ⌛ **超过十分钟**：拒绝
> - ✅ **记住**：先是访问者离开，然后才是 VM

---

## 第 8 步 — 它会修复什么，什么要等你

**它会修复一条中途停下的链路。** VM 创建好了，socle 却失败了：Terraform 有三台 VM，提供服务的只有两台。下一次运行会发现，并以同样的数量重新启动链路：

```text
15:33:41  2 of 3 VMs up  -> keep 3, again: app-demo-3 not ready
```

如果原因还在，它会每十分钟再失败一次。这就是让你去看一看的信号。

**它从不发布版本。** 你合并了 `release: 1.3.0`，但还没有点 ▸ `demo:lancer`。链路一启动就会部署 1.3.0，在夜里，没有人看着。所以程序会先比较：站点正在提供的版本（它的 `/versions` 页面），以及你上一次启动的指纹。

```text
15:43:41    80.0 % busy  2 VMs up  -> keep 2: a release waits for a person: 1.3.0 (not done: scale up to 3)
```

其他任何已合并但没有启动的改动（`replicas`、某个 playbook、某个 compose 文件）也一样：`a change of the lab's settings waits for a person`。**所以合并之后尽快启动**：在那之前什么都不会扩缩容。有一个缺口：`site.env` 的改动不在指纹里。

**你自己的启动会保持数量。** ▸ `demo:lancer` 部署到那一刻存在的 VM 上。如果自动扩缩容程序已经减到两台，你发布版本时不会把第三台带回来。

**什么会让它停下，直到有人处理**（`demo:autoscale` 每十分钟变红一次）：

| 最后一行说 | 怎么做 |
| --- | --- |
| `Terraform will destroy app-demo-3 and make it again: …` | 某次创建中途停下，Terraform 给这台 VM 做了标记。先取消定时任务的 **Activated**。在一条新的流水线里，带 `PLAN_SEULEMENT=1` 的 ▸ `demo:lancer`：读计划。如果它只涉及那台 VM，**绝不涉及 `app-demo`**，就再开一条新的流水线，▸ `demo:lancer` 带 `PROD_REPLACE_VM=1`。然后重新勾选 **Activated** |
| `4 VMs exist, more than max_vms (3): a person looks` | 有人调低了 `max_vms`：改回去，让自动扩缩容程序先减下来，再调低 |
| `Prometheus knows no VM that serves: …` | 监控或者整个站点停了 |

> **速查 — 第 8 步**
> - 🔧 **会修复**：存在但不提供服务的 VM，再走一遍链路
> - ✋ **等你处理**：发布版本、设置、需要重新创建的 VM
> - ✅ **记住**：合并之后尽快启动：在两者之间，什么都不会扩缩容

---

## 第 9 步 — 停止它，调整它

| 你想要 | 怎么做 |
| --- | --- |
| 现在就停 | 📍 **Build › Pipeline schedules**，铅笔图标，取消 **Activated**，保存。已经在运行的流水线会继续：必要时在 📍 **Build › Pipelines** 里 **Cancel** |
| 永久停用 | 删除定时任务；把 `vms` 设成现在运行的 VM 数量，删掉 `autoscale: on` 这一行，合并，然后 ▸ `demo:lancer` |
| 永远不少于三台 | `min_vms: 3`，合并。下一次运行就会照做，不需要启动 |
| 换一个目标或平静时间 | `ci/labo.yml` 里的 `--target`、`--cooldown`，合并。不需要启动 |
| 不等高峰就看它动作 | 把 `--target` 调到略低于现在的负载，合并，等一次运行。看完改回去 |
| 更高的上限 | [另一篇指南第 8 步](SCALE-VMS.zh.md#第-8-步--以后改变数量)，然后 ▸ `demo:lancer` |

⚠️ **先设好 `vms`，再删除 `autoscale: on`。** 没有这一行，`vms` 又成了想要的数量。如果写着 `vms: 3` 而只有两台 VM，你的下一次启动会创建一台。如果写着 `vms: 2` 而有三台 VM，守卫会让启动停下。

> **速查 — 第 9 步**
> - ⏸️ **停止**：取消 **Activated**
> - 🎚️ **调整**：`ci/labo.yml` 里的 `--target`、`--cooldown`
> - ✅ **记住**：回到手动之前，先把真实的数量写进 `vms`

---

## 第 10 步 — 一页看完全部

**顺序**

1. [在 vSphere 上扩容](SCALE-VMS.zh.md)已经做完：三台 VM，六个位置。
2. Query 页面上的两个问题，每台 VM 都有回答（第 2 步）。
3. `autoscale: on`，合并；▸ `ops:apply` 一次，▸ `demo:lancer` 一次（第 3 步）。
4. 定时任务 `*/10 * * * *`、`AUTOSCALE=demo`、`PLAN_SEULEMENT=1`；读一天它的决定（第 4 步）。
5. 删掉 `PLAN_SEULEMENT`（第 4 步）。

**最后几行是什么意思**

| `demo:autoscale` 说 | 意思 |
| --- | --- |
| `keep 3` | 没什么要做的 |
| `keep 3 (5 wanted: the ceiling)` | 再多几台会有帮助，但没有空间 |
| `low load for 20 min of 30 min: keep 3` | 很快会少一台 VM |
| `3 VMs for 20 min of 30 min: keep 3` | 负载低，但 VM 在 20 分钟前变过 |
| `scale up to 3`、`scale down to 2` | 链路现在动手 |
| `keep 3, again: app-demo-3 not ready` | 链路在修复 |
| `keep 2: … waits for a person …` | 点击 ▸ `demo:lancer` |
| `NOTHING IS DECIDED: …` | 有疑问；什么都没有改变 |

> **速查 — 来去自如的 VM 的三条规则**
> - 📏 **先测量，再决定**：加得快，减得慢，在下限和上限之间
> - 🛑 **有疑问，就什么都不决定**
> - 👤 **数量归程序，发布版本归人**

---

## 术语

| 术语 | 含义 |
| --- | --- |
| 自动扩缩容程序（autoscaler） | 根据测量值改变机器数量的程序 |
| 定时任务（schedule，cron） | GitLab 在固定时间启动一条流水线。`*/10 * * * *`：分钟数能被 10 整除时 |
| 目标（target） | 一台 VM 应该有多忙：60 % |
| 平静、冷却（cooldown） | 一台 VM 离开之前，30 分钟的低负载 |
| 抖动（flapping） | 一台 VM 反复离开又回来 |
| 排空（drain） | 停下一台机器之前，先让访问者离开 |
| 计划守卫 | `scripts/tf-plan-guard.py`：读取 Terraform 的计划，拦下必须由人决定的事 |
| 指纹（fingerprint） | 从文件算出的一个短代码：改一个字母，代码就不同 |
| 已标记（tainted） | Terraform 做的标记：这个对象将被销毁并重新创建 |

---

## 每个初学者都会犯的错误

| 现象 | 原因 | 修法 |
| --- | --- | --- |
| 过了很久也没有定时流水线，或者它没有作业 | 变量缺失或拼写错误 | `AUTOSCALE` = `demo`，即 `clients/` 里文件夹的名字 |
| ``no line `autoscale: on` …: nothing to decide`` | 这一行没有合并到 `main` | 第 3 步 |
| `keep 2: no launch is known yet: a person clicks demo:lancer once` | 打开 `autoscale: on` 之后还没有人启动过 | ▸ `demo:lancer`，一次 |
| `keep 2: a release waits for a person` 持续几小时 | 合并了，但从未启动 | ▸ `demo:lancer`，或者把旧版本改回去 |
| `demo:autoscale` 正常，`demo:infra` 在状态锁上失败 | 定时任务的所有者不是 Maintainer | 由一位 Maintainer 编辑定时任务并接管所有权 |
| 移除之后 `app-demo-3` 报 `HostSilent` | 合并之后没有点 ▸ `ops:apply`；或者在移除后不到一天就删掉了 `autoscale: on` | 点一次；或者等待：移除 24 小时后它会自己结束 |
| Terraform：没有删除 VM 的权限 | 角色缺少 **Remove** | [实验环境的站点](CLOUD.zh.md)第 6 步：角色 `terraform-lab` |
| 每十分钟一封邮件 | 每次变红都会通知定时任务的所有者 | 第 8 步的表；修复期间取消 **Activated** |
| 链路超过十分钟 | 下一次运行在排队，它的测量是在变化过程中做的 | 不用做什么：数量相同的决定什么都不改变，过期的会被拒绝 |
| 对旧的 `demo:deployer` 点 **Retry** 被拒绝 | GitLab 不让较旧的部署替换较新的 | 一条新的流水线，▸ `demo:lancer` |
| `ssh prod-3`：`HOST IDENTIFICATION HAS CHANGED` | 这台 VM 是重新创建的 | 第 6 步 |
| 日志里的时钟和你的不同 | 作业的容器使用 UTC | 预期如此 |

---

## 测试过什么，没测试什么

2026 年 12 月 25 日，在 PC 上：离线测试，以及在**一个 vSphere 模拟器**（`vcsim`）上运行 Terraform。没有真实的 vSphere、没有 pfSense、没有 GitLab、没有 Prometheus，也没有在 VM 上运行任何 playbook。

- `scripts/test-autoscale-vms.py`（54 个测试）：规则和它的边界；GitLab、Prometheus 和站点的回答（正确的、不完整的、过期的、错误的），由 PC 自己上面的一个小服务器给出；文件 `lancer.env` 以及其中会被拒绝的内容；决定的时效；计划守卫的两个方向；先排空再应用的顺序，以及其中一个失败时会怎样；从流水线文件中读出的定时流水线包含哪些作业；排空用的防火墙和等待，使用一份虚构的连接清单。
- 实验环境原有的测试仍然通过。渲染出来的防火墙规则，包括要离开的 VM 的规则，通过了 `nft --check`。
- 在模拟器上，计划守卫读了 Terraform 的十一份计划，每次的回答都和本指南一致：两台 VM，然后三台；少一台 VM，由人启动时被拒绝，由自动扩缩容启动时在排空之后允许；一次少两台被拒绝；损坏的 VM 留给人处理。移除之前、移除之后，以及有一台损坏的 VM 时，`autoscale-vms.py demo --count` 都从 Terraform 的状态里读到了正确的数量。在临时副本里，改动了模拟器不认识的三项设置；关于 VM 的启动和任何时间，它什么也说明不了。
- Ansible 对四个 playbook 的 `--syntax-check`，包括 `drain.yml`。
- 告警规则 `tests/autoscale-vms/rules.test.yml`，用 Prometheus 自带的工具 `promtool`：有意移除的 VM 不触发告警，突然沉默的 VM 触发它自己的告警。换成本指南之前的规则，同一个测试就会失败。作业 `replicas:validate` 会运行它。

没有测试、留给真正运行的：真实的定时任务和它的所有者的权限；作业的令牌读取状态；Prometheus 的真实数字；真正排空一台 VM，有多少访问者要等、等多久；真正删除 VM；所有时间。

---

## 在真实项目中

| 在本指南中 | 在真实项目中 | 为什么 |
| --- | --- | --- |
| 每十分钟一条流水线 | 一个一直在观察的服务（云上的自动扩缩容组、Kubernetes） | 它一分钟就能反应，而不是二十分钟 |
| 一个测量值，CPU | 好几个：每秒请求数、等待时间、队列 | CPU 空闲时，站点也可能很慢 |
| VM 用几分钟自己安装 | 一个可以立即提供服务的镜像 | 少一分钟，就多留住一个访问者 |
| 离开的 VM 关上门，由 pfSense 发现 | 先告诉负载均衡器，再停下机器 | 没有访问者需要等 |
| `app-demo` 上的数据库也算进平均值 | 数据库在自己的机器上 | 这样平均值只反映副本 |
| 由人来准备已知的高峰 | 一样，用一条计划好的规则（"星期一 8 点三台 VM"） | 负载不会预先通知 |

规则不变：有下限和上限，加得快、减得慢，有疑问就什么都不决定，发布版本由人来启动。
