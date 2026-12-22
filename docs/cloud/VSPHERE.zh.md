# VMware vSphere 入门：从一台服务器到实验环境的虚拟机

[English](VSPHERE.md) · **中文** · 速查表：[VSPHERE-CHEATSHEET.zh.md](VSPHERE-CHEATSHEET.zh.md) · 下一篇：[在 VMware vSphere 上搭建公司的 GitLab](GITLAB-VSPHERE.zh.md) · [把实验环境的站点装到 vSphere](CLOUD.zh.md)

本文件夹的指南在 **VMware vSphere** 上创建虚拟机：先是[公司的 GitLab](GITLAB-VSPHERE.zh.md) 用的两台，再是[实验环境的站点](CLOUD.zh.md)
用的 `pfsense`、`applab`、`app-staging` 和 `app-demo`。它们使用*数据存储*、*端口组*、*模板*、*vCenter* 这样的词，好像你早就认识它们。
本页从零讲解这些词。你会学到虚拟机是什么，VMware、vSphere、ESXi 和 vCenter 分别是什么，vSphere Client 是怎样组织的，以及一台虚拟机
怎样度过它的一生：创建、启动、快照、克隆、删除。最后你会看到这些词在实验环境里出现在哪里。

你不需要任何 VMware 基础：只需要一个浏览器；做第 11 步和第 12 步时，还需要一个可以创建虚拟机的 vSphere 用户。第 1 步到第 10 步完全
不需要 vSphere 就能读。

| 步骤 | 你学到 | 你要做的 |
| --- | --- | --- |
| 1 | 虚拟机是什么，hypervisor 做什么 | 阅读 |
| 2 | VMware、vSphere、ESXi、vCenter：谁是谁 | 阅读 |
| 3 | 清单：数据中心、集群、主机、资源池、文件夹 | 阅读 |
| 4 | 存储：数据存储和虚拟机的文件 | 阅读 |
| 5 | 网络：虚拟交换机、端口组、VLAN | 阅读 |
| 6 | 浏览一遍 vSphere Client | 四处看看，什么都不改 |
| 7 | 虚拟机的一生：创建、电源、VMware Tools、删除 | 阅读 |
| 8 | 快照、克隆、模板和 OVA 文件 | 阅读 |
| 9 | 集群为你做什么：vMotion、HA、DRS | 阅读 |
| 10 | 用户、角色和权限 | 阅读 |
| 11 | 你的第一台虚拟机，安全地创建再删除 | 动手练习 |
| 12 | 命令行：`govc` | 可选 |
| 13 | 实验环境怎样用到这一切 | 阅读，同时打开其他指南 |
| 14 | 每个初学者都会犯的错误，以及术语 | 留着以后查 |
| 15 | 一页看完全部内容 | [速查表](VSPHERE-CHEATSHEET.zh.md) |

**怎么读这一页。** 图是会动的：圆点沿着箭头移动，一遍遍重演整个过程，配色和教程一致（黄色：你，灰色：服务器和 vCenter，蓝色：vSphere 对象，
绿色：运行中或被保存的东西，紫色：Terraform，红色：危险）。实验环境无法展示你的 vSphere，所以本页没有截图：一条 **📍 路径** 写出每个视图和菜单，和屏幕上显示的一致
（以 vSphere 8 为准；旧版本有几个菜单位置不同）。菜单名保留英文，和界面一致。每一步都以一个**速查**框结束；第 15 步和[速查表页面](VSPHERE-CHEATSHEET.zh.md)把它们汇总在一起。

---

## 第 1 步 — 虚拟机是什么

一台**物理服务器**是一个机箱：处理器、内存、磁盘、网卡。在上面装一个操作系统，整个机箱就归这个系统所有，哪怕它只用了十分之一。

**虚拟机**（VM）是用软件做成的计算机。一个叫 **hypervisor**（虚拟化管理程序）的程序运行在物理服务器上，把它切成几台虚拟机。每台虚拟机
都以为自己有自己的处理器、内存、磁盘和网卡；每台运行自己的操作系统（Ubuntu、Windows、pfSense），单独启动、单独关机。hypervisor 在它们
之间分配真实的硬件，并把它们隔开：一台虚拟机读不到另一台虚拟机的内存或磁盘。

![一台物理服务器，被 hypervisor 切成几台虚拟机](../diagrams/vb-01-vm-host.zh.svg)

**两种 hypervisor。** *第 2 类* hypervisor 是你电脑上的一个程序，和其他程序并排运行：VirtualBox、VMware Workstation、Windows 上的
Hyper-V。*第 1 类* hypervisor 本身*就是*服务器的操作系统：它只运行虚拟机，不运行别的。服务器用第 1 类，因为虚拟机和硬件之间没有别的东西。
vSphere 的 hypervisor **ESXi** 就是第 1 类。

**虚拟机不是容器。** 你电脑上的实验环境用 Docker **容器**运行 GitLab 和各个站点（[实验环境的引擎](../local/COMPOSE.md)）。容器和它的
主机共用内核：它一秒钟就能启动，但永远是 Linux 上跑 Linux。虚拟机有自己的内核和自己的虚拟硬件：它像真的计算机一样启动，要一分钟左右，
可以运行任何系统。两者配合使用：在实验环境的站点里，vSphere 上的虚拟机运行 Docker，Docker 再运行容器。

| | 容器（你电脑上的实验环境） | 虚拟机（vSphere 上的实验环境） |
| --- | --- | --- |
| 和主机共用 | 内核 | 只有硬件，通过 hypervisor |
| 启动需要 | 大约一秒 | 大约一分钟：它要引导 |
| 能运行 | Linux 程序 | 任何操作系统 |
| 从什么做出来 | 一个镜像（`gitlab/gitlab-ce`） | 一个用来安装的 ISO，或一个用来克隆的模板 |
| 大小 | 几十 MB | 几 GB |

> **速查 — 第 1 步**
> - 🖥️ **虚拟机：** 用软件做成的计算机，有自己的系统，运行在共享的物理服务器上
> - 🧱 **Hypervisor：** 把服务器切成虚拟机的程序；ESXi 是*第 1 类*（它就是服务器的系统）
> - 🐳 **容器 ≠ 虚拟机：** 容器共用内核；虚拟机引导自己的内核
> - ✅ **记住：** 在实验环境里，虚拟机运行 Docker，Docker 运行容器

---

## 第 2 步 — VMware、vSphere、ESXi、vCenter：谁是谁

每一页都会出现这四个名字。它们不是四个让你挑选的产品，而是拼在一起用的。

| 名字 | 是什么 | 在哪里见到 |
| --- | --- | --- |
| **VMware** | 公司（2023 年起属于 Broadcom） | 标志、许可证 |
| **vSphere** | 整个虚拟机平台：ESXi + vCenter | “VMware vSphere”，各篇指南的名字 |
| **ESXi** | hypervisor，装在每台物理服务器上；这样的服务器叫**主机**（host） | 树里的主机，`esx01.example.com` |
| **vCenter Server** | 把多台主机放在一起管理的服务器：一个地方、一次登录，集群、模板、权限都在这里 | `https://vcenter.example.com` |
| **vSphere Client** | vCenter 的网页，你在上面点击 | `https://vcenter.example.com/ui` |

![你、Terraform 和 govc 都只和 vCenter 对话，从不直接找主机](../diagrams/vb-02-who-is-who.zh.svg)

一切都经过 **vCenter**：你的点击、Terraform 的请求（provider `vmware/vsphere`，见 [Terraform 入门](TERRAFORM.zh.md)）以及 `govc` 的
命令（第 12 步）。你从不直接登录主机。所以各篇指南要的是“vCenter 的地址”和“一个 vSphere 用户”：一个地址、一个账户，不管后面有多少台服务器。

**谁在运行它。** 有人在主机上装了 ESXi，又在上面装了 vCenter。这个人要么是**托管服务商**（你在他们的服务器上租“一套自己的 vSphere”），
要么是**你的 IT 团队**（服务器归公司所有）。两种情况下你拿到的东西都一样：一个地址、一个用户，以及一份资源。本文件夹的指南在两种情况下用法相同。

> **速查 — 第 2 步**
> - 🏢 **VMware** = 公司 · **vSphere** = 平台 · **ESXi** = 每台主机上的 hypervisor · **vCenter** = 所有主机的管理者
> - 🌐 **vSphere Client** = vCenter 的网页，`https://vcenter.example.com/ui`
> - 🔌 **一切都经过 vCenter：** 你的点击、Terraform、`govc`
> - ✅ **记住：** 你登录的是 vCenter，从不登录主机

---

## 第 3 步 — 清单：虚拟机住在哪里

vCenter 把它管理的一切显示成一棵树，叫**清单**（inventory）。每台虚拟机在树里都有自己的位置，而这棵树里的名字正是 Terraform 要的那些
（[实验环境的站点，第 6 步](CLOUD.zh.md#第-6-步--terraform-需要什么一个-vsphere-用户和七个名称)）。

```
vcenter.example.com                      vCenter 本身
└── Datacenter1                          一个数据中心：装下面所有东西的容器
    └── Cluster1                         一个集群：共享能力的一组主机
        ├── esx01.example.com            一台主机（ESXi）
        ├── esx02.example.com
        ├── Resources                    集群的资源池（根资源池）
        │   └── lab                      你自己的资源池（可选）
        │       └── apps                 它里面的一个资源池，给 Terraform 创建的虚拟机
        ├── pfsense                      一台虚拟机
        ├── applab
        └── app-staging
```

| 对象 | 用大白话说 | 在实验环境里 |
| --- | --- | --- |
| **数据中心**（Datacenter） | 一切的顶层文件夹：主机、虚拟机、存储、网络。不是一栋楼 | `VSPHERE_DATACENTER` |
| **集群**（Cluster） | 当作一台大计算机来管理的一组主机（第 9 步） | `VSPHERE_CLUSTER`，通常是 `Cluster1` |
| **主机**（Host） | 一台装了 ESXi 的物理服务器 | 你很少自己选：集群替你选 |
| **资源池**（Resource pool） | 集群 CPU 和内存的一份，可以加上限；每个集群都有一个隐藏的根资源池 `Resources` | `VSPHERE_RESOURCE_POOL`，`Cluster1/Resources/lab/apps` |
| **文件夹**（Folder） | 用来整理虚拟机和模板的文件夹；对它们怎么运行没有任何影响，但给在它上面的权限会覆盖里面的一切 | `VSPHERE_FOLDER`，`devops/apps` |
| **虚拟机**（VM） | 一台虚拟机 | `applab`、`app-staging` |
| **模板**（Template） | 冻结成模型的虚拟机，不能启动，只能克隆（第 8 步） | `ubuntu-24.04-cloud` |

同样的对象出现在 vSphere Client 的四个**视图**里，每个视图从不同的角度展示这棵树（第 6 步）。一台虚拟机在 **Hosts and Clusters**
里（它在哪里运行），在 **VMs and Templates** 里（它被放在哪个文件夹），它的磁盘在 **Storage** 里，它的网卡在 **Networking** 里。

![虚拟机在清单中的位置，以及 Terraform 要的名字](../diagrams/vb-03-inventory.zh.svg)

> **速查 — 第 3 步**
> - 🌳 **清单：** vCenter › 数据中心 › 集群 › 主机、资源池、虚拟机
> - 📦 **资源池：** 集群的一份；根资源池是 `<集群>/Resources`
> - 📁 **文件夹：** 只用来整理
> - ✅ **记住：** 每个名字都要原样复制，大小写和空格都不能错：Terraform 逐个字母地查找它们

---

## 第 4 步 — 存储：数据存储和虚拟机的文件

虚拟机的磁盘是一个**文件**。这个文件放在一个**数据存储**（datastore）上：一块各台主机共享的存储空间。vSphere 不关心它后面是什么：
主机里的磁盘（vSAN）、通过网络访问的存储阵列（iSCSI 或光纤通道上的 VMFS），或者一个 NFS 共享。对你来说，数据存储就是一个名字、一个
容量和一个剩余空间，显示在 📍 **Storage** 里。

一台虚拟机 `app-staging` 就是数据存储上一个同名的文件夹：

| 文件 | 里面是什么 |
| --- | --- |
| `app-staging.vmx` | 虚拟机的设置：CPU、内存、设备。一个文本文件 |
| `app-staging.vmdk` + `app-staging-flat.vmdk` | 虚拟磁盘：一个小的描述文件，加上数据 |
| `app-staging-000001.vmdk` | 一个**增量磁盘**，由快照创建（第 8 步） |
| `app-staging.nvram` | 虚拟机固件（BIOS 或 EFI）的设置 |
| `vmware.log` | 最近几次启动的日志：虚拟机拒绝启动时读它 |

你可以在 📍 **Storage › 你的数据存储 › Files** 里看到这些文件，也可以往那里上传文件（Ubuntu ISO，见
[GitLab 指南，第 4 步](GITLAB-VSPHERE.zh.md#第-4-步--把-ubuntu-iso-放到数据存储上)）。绝不要在那里移动或删除虚拟机的文件：用虚拟机自己的菜单。

**精简还是厚置备。** 创建一个 40 GB 的磁盘时，vSphere 可以一次预留全部 40 GB（**厚置备**，thick），也可以只占用真正写入的空间，以后再增长
（**精简置备**，thin）。各篇指南都选精简置备：一个新装的 Ubuntu 只写大约 3 GB，而不是 40 GB。精简置备的风险是：所有磁盘同时增长时，数据存储会被
写满：要留意它的剩余空间。

| 置备方式 | 在数据存储上占用 | 什么时候用 |
| --- | --- | --- |
| **Thin**（精简） | 只占写入的部分 | 实验环境，以及大多数虚拟机 |
| **Thick lazy zeroed**（厚置备延迟置零） | 一次占满 | 空间必须有保证时 |
| **Thick eager zeroed**（厚置备置零） | 一次占满，并先全部写零 | 有些数据库和集群要求这样 |

> **速查 — 第 4 步**
> - 💾 **数据存储：** 共享的存储，虚拟机文件和 ISO 文件都放在这里
> - 📄 **一台虚拟机 = 一个文件夹：** `.vmx` 设置，`.vmdk` 磁盘，`vmware.log`
> - 🪶 **Thin Provision：** 只占写入的部分；留意数据存储的剩余空间
> - ✅ **记住：** 绝不手动删除虚拟机的文件；删除的是虚拟机

---

## 第 5 步 — 网络：虚拟交换机、端口组、VLAN

每台虚拟机有一块或几块**虚拟网卡**（vNIC）。每块网卡插在一个**端口组**（port group）上，这个选择决定了虚拟机能访问到什么。网络方面你要选的就只有这个。

| 对象 | 用大白话说 |
| --- | --- |
| **vNIC** | 虚拟机的网卡。Linux 选 **VMXNET3**：最快，而且 Ubuntu 认识它 |
| **虚拟交换机** | vSphere 里用软件做成的交换机。**分布式交换机**（distributed switch）横跨集群的所有主机，所以虚拟机在任何一台主机上都能找到它的网络 |
| **端口组** | 虚拟交换机上一组有名字、设置相同的端口，通常对应一个 VLAN。你给虚拟机选的就是这个名字：`VMNetwork`、`VLAN10` |
| **VLAN** | 一个编号（1 到 4094），让几个网络在同一组线缆上互相隔开。两个端口组在两个 VLAN 上，没有路由器就不能互相通信 |
| **上行链路**（Uplink） | 主机的一块真实网卡，把虚拟交换机连到物理网络 |

![实验环境的两个端口组：pfSense 是通往私有 VLAN 的唯一入口](../diagrams/vb-04-network.zh.svg)

这就是实验环境的设计（[实验环境的站点，第 2 步](CLOUD.zh.md#第-2-步--计划机器地址名称)）：只有 `pfsense` 在 `VMNetwork` 上有一块网卡，
这个端口组承载公网地址；其他所有虚拟机都只在私有端口组 `VLAN10` 上，所以 pfSense 是它们唯一的门。你的端口组可能叫别的名字：运行你的
vSphere 的人会告诉你哪个是公网的，哪些是私有的。

vSphere 不分配 IP 地址：端口组是一根网线，不是 DHCP 服务器。地址是在虚拟机内部设置的：由 Ubuntu 安装程序、由 cloud-init，或者由这个网络上的
DHCP 服务器（在实验环境里就是 pfSense，如果你打开了它）。

> **速查 — 第 5 步**
> - 🔌 **vNIC → 端口组：** 虚拟机唯一的网络选择；Linux 用 VMXNET3
> - 🏷️ **端口组 = 一个有名字的网络**，通常对应一个 VLAN：`VMNetwork`（公网）、`VLAN10`（私有）
> - 🧱 **两个 VLAN** 只能通过路由器通信：在实验环境里是 pfSense
> - ✅ **记住：** vSphere 不给地址：虚拟机自己、cloud-init 或 DHCP 服务器给

---

## 第 6 步 — 浏览一遍 vSphere Client

打开 `https://vcenter.example.com/ui` 并登录（[GitLab 指南，第 3 步](GITLAB-VSPHERE.zh.md#第-3-步--进入-vsphere)）。先什么都别改：只是看。

**四个视图**，即左侧树上方的四个图标：

| 视图 | 显示 | 你去那里做什么 |
| --- | --- | --- |
| 📍 **Hosts and Clusters** | 数据中心 › 集群 › 主机、资源池、虚拟机 | 创建虚拟机、部署 OVA、查看虚拟机在哪里运行 |
| 📍 **VMs and Templates** | 文件夹、虚拟机、模板 | 找一台虚拟机或一个模板，整理它们 |
| 📍 **Storage** | 数据存储 | 查看剩余空间、上传 ISO |
| 📍 **Networking** | 交换机和端口组 | 读端口组的名字，看哪些虚拟机在上面 |

**虚拟机的页面。** 点击一台虚拟机。它的 **Summary** 标签页显示你最常查看的内容：

| 位置 | 告诉你什么 |
| --- | --- |
| 最上面一行 | 电源状态（▶ 开，■ 关），以及按钮 **Launch Web Console**、电源、**Actions** |
| **Guest OS** | 系统、DNS 名称和 **IP 地址**，由 VMware Tools 报告（第 7 步） |
| **VM Hardware** | CPU、内存、磁盘、网卡以及网卡所在的端口组 |
| **Notes** | 一段自由文本；Terraform 在这里写上“Created by Terraform… Do not edit by hand” |
| **Snapshots** | 虚拟机有没有快照（第 8 步） |

其他标签页：**Monitor**（CPU、内存、磁盘、网络的图表；虚拟机的事件）、**Configure**、**Permissions**（谁能对它做什么，第 10 步）。

**网页控制台。** 📍 **Launch Web Console** 在新标签页中打开虚拟机的屏幕，就像给它插上了一台显示器。网络还不通的时候你需要它：安装 Ubuntu、
修正错误的地址、读取启动错误。点击里面才能打字；顶部菜单可以发送 **Ctrl+Alt+Delete**。

页面底部的 **Recent Tasks** 列出你、Terraform 和其他人让 vCenter 做的事，以及结果。Terraform 作业失败时，先看这里：名为“Clone virtual
machine”的任务和它的错误信息。

> **速查 — 第 6 步**
> - 🧭 **四个视图：** Hosts and Clusters · VMs and Templates · Storage · Networking
> - 📋 **虚拟机 › Summary：** 电源、IP 地址、硬件、备注、快照
> - 🖥️ **Launch Web Console：** 网络还没通时看虚拟机的屏幕
> - ✅ **记住：** Recent Tasks 显示每个操作及其错误，包括 Terraform 的

---

## 第 7 步 — 虚拟机的一生

**创建。** 两种方式。**New Virtual Machine** 给你一台空的计算机：你选硬件，把 ISO 挂到它的虚拟光驱上，启动它，像在真的电脑上一样安装系统
（[GitLab 指南，第 5 步和第 6 步](GITLAB-VSPHERE.zh.md#第-5-步--创建-gitlab-vm)）。**克隆**（Clone）复制一台现有的虚拟机或模板：系统已经装好了
（第 8 步）。实验环境只手动安装一次 `applab`，其他所有虚拟机都由 Terraform 克隆模板得到。

**VMware Tools。** 虚拟机里的一个小程序，负责和 vSphere 对话：它把虚拟机的 IP 地址报告给 **Summary** 标签页，让 vSphere 能正常关闭系统，并改进
驱动程序。在 Linux 上它就是软件包 **`open-vm-tools`**，Ubuntu Server 和 cloud image 里都已经装好。没有它，Summary 不显示地址，Terraform 的
`wait_for_guest_net_timeout` 也是白等。

![虚拟机的一生：创建、运行、修改、关机、删除](../diagrams/vb-05-vm-life.zh.svg)

**电源。** 虚拟机的菜单里有两对看起来相似、其实不同的操作：

| 操作 | 发生什么 | 相当于电脑上的 |
| --- | --- | --- |
| **Shut Down Guest OS** | 请系统正常关机（需要 VMware Tools） | 菜单里的“关机” |
| **Power Off** | 立即断电 | 拔掉电源线 |
| **Restart Guest OS** | 请系统正常重启 | 菜单里的“重启” |
| **Reset** | 强制重启 | 按复位键 |

每对都用第一个。**Power Off** 和 **Reset** 留给已经没有响应的虚拟机：就像拔电源线一样，它们可能丢失还没写到磁盘上的内容。

**修改硬件。** 📍 **Actions › Edit Settings**：CPU、内存、新磁盘、新网卡、光驱里的 ISO。虚拟机运行时可以添加磁盘或扩大磁盘；添加 CPU 或内存通常
要先关闭虚拟机。磁盘只能扩大，不能缩小。磁盘扩大后，里面的系统还要用上新空间（Ubuntu 上用 `growpart` 和 `resize2fs`；第一次启动时 cloud-init
会自己做）。

**删除。** 📍 **Actions** 里有两项，只有一项会释放空间：

| 操作 | 发生什么 |
| --- | --- |
| **Delete from Disk** | 虚拟机和它的文件都被删除。永久消失 |
| **Remove from Inventory** | vCenter 忘掉这台虚拟机，但它的文件留在数据存储上，继续占用空间，在树里却看不到 |

Terraform 创建的虚拟机（`app-staging`、`app-demo`）要由 Terraform 删除（`terraform destroy`），而不是手动删除：否则它的状态还以为它们存在
（[Terraform 入门，第 7 步](TERRAFORM.zh.md#第-7-步--状态terraform-的记忆)）。

> **速查 — 第 7 步**
> - ➕ **创建：** New Virtual Machine + 一个 ISO，或者克隆一个模板
> - 🧰 **VMware Tools** = `open-vm-tools`：Summary 里的 IP 地址，正常关机
> - ⏻ 用 **Shut Down Guest OS**，不用 Power Off · 用 **Restart Guest OS**，不用 Reset
> - 🗑️ **Delete from Disk** 释放空间；Remove from Inventory 留下文件
> - ✅ **记住：** Terraform 创建的，由 Terraform 删除

---

## 第 8 步 — 快照、克隆、模板和 OVA 文件

**快照**（snapshot）把虚拟机冻结在某一刻：它的磁盘、它的设置，如果你愿意，还有它的内存。从那以后，每次写入都进入一个**增量磁盘**
（`-000001.vmdk`），原来的磁盘不再变化。**Revert**（还原）丢掉增量，把虚拟机带回那一刻。**Delete**（删除）快照则把增量合并进磁盘，保留现在的状态。
📍 **虚拟机 › Actions › Snapshots › Take Snapshot / Manage Snapshots**。

![快照：一个增量磁盘，然后还原或删除](../diagrams/vb-06-snapshot.zh.svg)

在有风险的修改之前拍一个快照：升级 GitLab（[GitLab 指南，第 15 步](GITLAB-VSPHERE.zh.md#第-15-步--备份和升级)）、换新内核、改防火墙。
修改被证明没问题之后，几天之内就删掉它。

**快照不是备份。** 它和虚拟机放在同一个数据存储上：数据存储丢了，快照也跟着丢了。而且一个放了几个星期的快照，增量磁盘会越长越大，拖慢虚拟机，
合并时也要很久。备份是保存在别处的副本（GitLab 指南里送到别处的 `gitlab-backup`；实验环境里每晚导出到 S3 的数据）。

| | 快照 | 备份 |
| --- | --- | --- |
| 放在哪里 | 虚拟机的数据存储上 | 别的地方：另一个站点、一个 S3 存储 |
| 保留多久 | 几小时或几天 | 几周或几个月 |
| 防的是 | 一次失败的修改 | 虚拟机、数据存储、整个站点的丢失 |

**克隆**是一台虚拟机的完整副本，成为一台有自己名字的新虚拟机。它从一开始就独立于原来那台。

**模板**是一台被转换成不能再启动、只能克隆的虚拟机（📍 **右键单击 › Template › Convert to Template**）。它是制作新虚拟机的模型，每次做出来都一样。
实验环境的模板 `ubuntu-24.04-cloud` 就是 Ubuntu 的 **cloud image**：一个已经装好 Ubuntu 的磁盘，第一次启动时根据别人给它的一段文本自行配置，
读这段文本的程序叫 **cloud-init**（[实验环境的站点，第 4 步](CLOUD.zh.md#第-4-步--vm-applab以及给其他-vm-用的模板)）。绝不要启动这样的模板：
它会留下那次启动的痕迹（machine ID、日志），每个克隆也都会带着它们。

**OVF 和 OVA。** **OVF** 是用标准格式打包的虚拟机（一份描述加上它的磁盘）；**OVA** 是同样的东西放在一个文件里。软件厂商就是这样发布现成的虚拟机的，
Ubuntu 也是。📍 **Deploy OVF Template** 把它变成一台虚拟机，之后你可以把它转换成模板；**Export OVF Template** 做相反的事。

> **速查 — 第 8 步**
> - 📸 **快照：** 在有风险的修改之前拍；失败就还原，成功就在几天内删除
> - 🚫 **不是备份：** 同一个数据存储，存活时间短
> - 🧬 **模板：** 只能克隆的虚拟机；实验环境的是 `ubuntu-24.04-cloud`，从不启动
> - 📦 **OVA：** 一个文件里的虚拟机；Deploy OVF Template
> - ✅ **记住：** 旧快照会拖慢虚拟机：不要留超过一周的

---

## 第 9 步 — 集群为你做什么：vMotion、HA、DRS

集群是被当作一个整体来管理的几台主机。有三项功能让它物有所值。运行你的 vSphere 的人会打开它们；你只需要知道它们做什么，因为它们能解释你会看到的一些现象。

![集群：HA 重启宕机主机上的虚拟机，vMotion 移动运行中的虚拟机](../diagrams/vb-07-cluster.zh.svg)

| 功能 | 做什么 | 你看到什么 |
| --- | --- | --- |
| **vMotion** | 把一台**正在运行**的虚拟机从一台主机移到另一台，不停机 | Summary 里虚拟机所在的主机变了；别的都没变 |
| **Storage vMotion** | 把正在运行的虚拟机的磁盘移到另一个数据存储 | 它的数据存储变了 |
| **HA**（高可用） | 一台主机宕机时，在其他主机上重启它的虚拟机 | 一台虚拟机自己重启了，事件里写着“vSphere HA restarted this virtual machine” |
| **DRS**（分布式资源调度） | 为每台新虚拟机选择主机，并用 vMotion 平衡负载 | 你选的是集群，从来不选主机 |
| **维护模式**（Maintenance mode） | 在主机更新前用 vMotion 把它清空 | 一切顺利的话，什么都看不到 |

这就是为什么各篇指南和 Terraform 都写集群和资源池，从不写主机：由 DRS 安置虚拟机。HA 是重启虚拟机，不是让它一直运行：里面的服务必须在开机时
自己启动（`systemctl enable`，Docker 里的 `restart: unless-stopped`），实验环境的虚拟机正是这样做的。

> **速查 — 第 9 步**
> - 🚚 **vMotion：** 运行中的虚拟机换主机，不停机
> - 🚑 **HA：** 一台主机宕机，它的虚拟机在别处重启
> - ⚖️ **DRS：** vSphere 选择主机
> - ✅ **记住：** HA 重启虚拟机：你的服务必须在开机时自己启动

---

## 第 10 步 — 用户、角色和权限

vCenter 用三样东西决定谁能做什么：

| 东西 | 用大白话说 | 例子 |
| --- | --- | --- |
| **用户**（或组） | 谁登录，来自 vCenter 自己的目录（`vsphere.local`）或公司的目录（Active Directory） | `alice@vsphere.local`、`terraform@vsphere.local` |
| **角色**（Role） | 一份有名字的权利清单：开机、克隆、修改设置、使用某个数据存储…… | **Read-only**、**Administrator**，或者专门为你做的一个 |
| **权限**（Permission） | 一个用户 + 一个角色，授予在树的**某一个对象**上，通常会传递给它下面的所有东西 | `terraform` 在数据中心上有一个可以克隆的角色 |

📍 **Administration › Single Sign On › Users and Groups** 创建用户；📍 **Administration › Access Control › Roles** 创建角色；对象的
**Permissions** 标签页在它上面授予权限。在托管的 vSphere 上，用户通常改在服务商的控制台中创建。

各篇指南遵守三条规则：

- **每人一个用户**，绝不共用：这样 Recent Tasks 和事件里就能看出谁做了什么。
- **每个程序一个用户**：Terraform 有它自己的（`terraform@vsphere.local`），密码是一个被遮盖的 CI/CD 变量（`VSPHERE_PASSWORD`），没有人手动用它登录。
- **只给需要的权利，只在需要的地方给**：当你的 vSphere 和别人共用时，把权限授予在实验环境的文件夹或资源池上，而不是整个 vCenter 上。

> **速查 — 第 10 步**
> - 👤 **用户 + 角色 + 对象 = 权限**，向下传递
> - 🙋 **每人一个用户**，🤖 **每个程序一个**（`terraform`）
> - ✅ **记住：** 最小的角色，授予在树的最小部分上

---

## 第 11 步 — 你的第一台虚拟机，安全地创建再删除

在一台对谁都不重要的虚拟机上把本页的每一步都练一遍。你需要一个可以创建虚拟机的 vSphere 用户；如果 vSphere 是和别人共用的，先问它的管理员，
并使用他们给你的文件夹或资源池。

1. 📍 **Hosts and Clusters › 右键单击你的集群（或资源池）› New Virtual Machine**。命名为 `test-<你的名字>`。硬件：1 个 CPU、1 GB、一块 10 GB
   的磁盘、**Thin Provision**；网络：一个私有端口组；CD/DVD：数据存储上的 Ubuntu ISO，勾选 **Connect At Power On**。
2. **Power On**，然后 **Launch Web Console**：Ubuntu 安装程序启动了。你不需要安装它。看看屏幕，然后关闭这个标签页。
3. 在 **Summary** 标签页上：电源状态、它运行在哪台主机上、数据存储。没有 IP 地址：还没有系统，也没有 VMware Tools。
4. 📍 **Actions › Snapshots › Take Snapshot**，命名为 `before`。看一下数据存储：虚拟机的文件夹里出现了一个新的 `-000001.vmdk`。
5. **Power Off**（这是测试：没什么可丢的），然后 📍 **Edit Settings**：内存改为 2 GB。**Revert** 到 `before`（📍 **Manage Snapshots**）：内存又变回 1 GB。
6. 删除快照，然后 📍 **Actions › Delete from Disk**。在 📍 **Storage › Files** 里确认文件夹 `test-<你的名字>` 已经不见了。

你已经创建、启动、查看、快照、修改、还原并删除了一台虚拟机：各篇指南要你手动做的事全都在这里了。

> **速查 — 第 11 步**
> - 🧪 **一台测试虚拟机：** `test-<你>`，1 CPU、1 GB、10 GB 精简置备，挂上 ISO
> - 🔁 **快照 → 修改 → 还原 → 删除快照**，然后 Delete from Disk
> - ✅ **记住：** 在共用的 vSphere 上，先问，并且待在你自己的文件夹里

---

## 第 12 步 — 命令行：`govc`

vSphere Client 的每一次点击都是对 vCenter API 的一次调用。**`govc`** 是 VMware 的一个免费程序
（[github.com/vmware/govmomi](https://github.com/vmware/govmomi/tree/main/govc)），从终端发出这些调用：用来快速四处查看，或者写进脚本里，都很方便。
它和 `terraform` 一样是一个可执行文件：从项目的发布页面下载，放进你的 `PATH`。实验环境里没有任何东西需要它。

它从环境变量里读取地址和用户。在 PowerShell 中：

```powershell
$env:GOVC_URL      = "vcenter.example.com"
$env:GOVC_USERNAME = "alice@vsphere.local"
$env:GOVC_PASSWORD = Read-Host "vSphere password"     # 手动输入，不会留在历史记录里
$env:GOVC_INSECURE = "1"                              # 只有当 vCenter 的证书不是由证书机构签发时才需要
```

| 命令 | 显示或做什么 |
| --- | --- |
| `govc about` | vCenter 的版本：证明地址和用户都对 |
| `govc ls /` | 数据中心；然后 `govc ls /Datacenter1/vm`、`/host`、`/datastore`、`/network` |
| `govc find / -type m` | 所有虚拟机（`-type m`），包括模板 |
| `govc vm.info -r app-staging` | 一台虚拟机的 CPU、内存、电源状态、IP 地址，以及它的资源（`-r`） |
| `govc datastore.info` | 数据存储，它们的容量和剩余空间 |
| `govc vm.power -s app-staging` | Shut Down Guest OS（`-s`）；`-on` 开机 |
| `govc snapshot.create -vm app-staging before-upgrade` | 拍一个快照 |
| `govc snapshot.tree -vm app-staging` | 列出它的快照 |

实验环境的 `site.env` 要的名字，正是 `govc ls` 打印出来的路径：这是一个不打错字就能复制它们的快捷办法。

> **速查 — 第 12 步**
> - ⌨️ **govc：** 在终端里调用 vCenter 的 API；`GOVC_URL`、`GOVC_USERNAME`、`GOVC_PASSWORD`
> - 🔎 **查看：** `govc about`、`govc ls`、`govc find / -type m`、`govc vm.info -r <虚拟机>`
> - ✅ **记住：** 可选；绝不要把密码写进脚本

---

## 第 13 步 — 实验环境怎样用到这一切

现在其他指南里的词都有意思了。下面是每个词出现的地方：

| vSphere 的词 | 在实验环境里 | 指南 |
| --- | --- | --- |
| vSphere Client、vCenter、每人一个用户 | `https://vcenter.example.com/ui`，你的登录 | [GitLab，第 3 步](GITLAB-VSPHERE.zh.md#第-3-步--进入-vsphere) |
| 数据存储、上传 ISO | `iso/ubuntu-24.04…-live-server-amd64.iso` | [GitLab，第 4 步](GITLAB-VSPHERE.zh.md#第-4-步--把-ubuntu-iso-放到数据存储上) |
| New Virtual Machine、精简磁盘、端口组、网页控制台 | 手动安装的虚拟机 `gitlab`、`runner`、`pfsense`、`applab` | [GitLab，第 5 步和第 6 步](GITLAB-VSPHERE.zh.md#第-5-步--创建-gitlab-vm)，[站点，第 3 步和第 4 步](CLOUD.zh.md#第-3-步--pfsense防火墙也是唯一的入口) |
| 端口组和 VLAN | `VMNetwork`（公网）、`VLAN10`（私有） | [站点，第 2 步](CLOUD.zh.md#第-2-步--计划机器地址名称) |
| OVA、模板、cloud-init | `ubuntu-24.04-cloud`，从 Ubuntu 的 URL 部署，从不启动 | [站点，第 4 步](CLOUD.zh.md#第-4-步--vm-applab以及给其他-vm-用的模板) |
| 给程序的用户、角色、权限 | `terraform@vsphere.local`、`VSPHERE_USER`、`VSPHERE_PASSWORD` | [站点，第 6 步](CLOUD.zh.md#第-6-步--terraform-需要什么一个-vsphere-用户和七个名称) |
| 清单里的名字 | `site.env` 里的七个 `VSPHERE_…` 名称，以及 `VSPHERE_FOLDER` | [站点，第 6 步](CLOUD.zh.md#第-6-步--terraform-需要什么一个-vsphere-用户和七个名称) |
| 通过 API 克隆模板 | `app-staging`、`app-demo`，由 Terraform 创建 | [站点，第 9 步](CLOUD.zh.md#第-9-步--一台-vm-是怎么诞生的terraformcloud-initansible)，[Terraform，第 11 步](TERRAFORM.zh.md#第-11-步--实验环境的模块terraformmodulesinstance逐行讲解) |
| 修改前拍快照 | 升级 GitLab 之前 | [GitLab，第 15 步](GITLAB-VSPHERE.zh.md#第-15-步--备份和升级) |

**一次点击，以及 Terraform 里的同一件事。** deploy 仓库的模块 `terraform/modules/instance` 用代码做了第 11 步手动做的事。`main.tf` 的每一行都对应向导的一页：

![向导里的每一次点击，以及做同一件事的那行 Terraform](../diagrams/vb-08-click-terraform.zh.svg)

| 你点击 | Terraform 写 |
| --- | --- |
| 选数据中心、集群、资源池 | `data "vsphere_datacenter"`、`data "vsphere_compute_cluster"`、`data "vsphere_resource_pool"` |
| 选数据存储、端口组 | `data "vsphere_datastore"`、`data "vsphere_network"` |
| 右键单击模板 › New VM from This Template | `clone { template_uuid = … }` |
| 名字、CPU、内存 | `name`、`num_cpus`、`memory` |
| 磁盘大小、Thin Provision | `disk { size = …, thin_provisioned = true }` |
| 网卡接到一个端口组上 | `network_interface { network_id = … }` |
| cloud-init 在第一次启动时读取的文本 | `vapp { properties = { "user-data" = … } }` |
| Notes | `annotation = "… Created by Terraform … Do not edit by hand."` |
| Delete from Disk | `terraform destroy` |

区别在于：点击做一次就被忘了；文件在 git 里，经过审阅，每次都给出同样的虚拟机。

> **速查 — 第 13 步**
> - ✋ **手动：** `gitlab`、`runner`、`pfsense`、`applab`、模板
> - 🤖 **由 Terraform：** `app-staging`、`app-demo`，都是 `ubuntu-24.04-cloud` 的克隆
> - ✅ **记住：** 绝不手动修改 Terraform 创建的虚拟机：修改文件

---

## 第 14 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决 |
| --- | --- | --- |
| vSphere 页面打不开 | 你的 IP 不在 vCenter 的允许列表里 | 让人把它加进去（服务商的控制台，或前面的防火墙） |
| 虚拟机没有网络 | 端口组选错了，或者没勾 **Connected** | Edit Settings › Network adapter：正确的端口组，Connected |
| 同一个 VLAN 上的两台虚拟机不能通信 | 其中一台在另一个端口组上 | 在它们的 Summary 里比较端口组 |
| Summary 里没有 IP 地址 | 虚拟机里没有 VMware Tools | `sudo apt install open-vm-tools` |
| 虚拟机变慢，数据存储被写满 | 一个被遗忘了几个星期的快照 | Manage Snapshots › Delete All，挑一个空闲的时段 |
| 数据存储满了，虚拟机卡住 | 精简磁盘全都长大了 | 删除旧快照和测试虚拟机；申请更多空间 |
| 删除虚拟机后空间没有回来 | 用的是 Remove from Inventory | 在 Storage › Files 里找到它的文件夹，重新注册后 Delete from Disk，或者问管理员 |
| Edit Settings 里 CPU 和内存是灰的 | 虚拟机正在运行 | Shut Down Guest OS，修改，Power On |
| 用模板创建的虚拟机没有用户也没有地址 | 模板被启动过一次，或者 cloud-init 没收到文本 | 重新部署 OVA，从不启动它，转换成模板 |
| Terraform：`… not found` | `site.env` 里的某个名字差了一个字母 | 从客户端或 `govc ls` 重新复制 |
| Terraform：`permission denied` | `terraform` 用户的角色少了某个权利，或者授予的对象不对 | 在数据中心上（或实验环境的文件夹和资源池上）授予这个角色 |
| 一台虚拟机半夜自己重启了 | 一台主机故障后 HA 重启了它 | 检查它的服务都回来了；看它的事件 |

---

## 术语

| 词 | 意思 |
| --- | --- |
| Hypervisor | 在物理服务器上运行虚拟机的程序；ESXi 是第 1 类（它就是服务器的系统） |
| 主机（Host） | 一台运行 ESXi 的物理服务器 |
| vCenter Server / vSphere Client | 所有主机的管理者 / 它的网页，`/ui` |
| 数据中心、集群、资源池、文件夹 | 清单的各层：一切 / 当作一个整体管理的主机 / CPU 和内存的一份 / 用来整理的文件夹 |
| 数据存储（Datastore） | 各台主机共享的存储，虚拟机文件放在这里 |
| VMDK、VMX | 虚拟机的磁盘文件 / 它的设置文件 |
| 精简、厚置备 | 只占写入部分的磁盘 / 预留全部空间的磁盘 |
| vNIC、VMXNET3 | 虚拟机的网卡 / Linux 用的快速型号 |
| 端口组、VLAN | 虚拟交换机上一个有名字的网络 / 让网络互相隔开的编号 |
| VMware Tools、open-vm-tools | 虚拟机里和 vSphere 对话的程序 / 它的 Linux 软件包 |
| 快照 | 冻结在某一刻、可以还原回去的虚拟机；不是备份 |
| 克隆、模板 | 虚拟机的完整副本 / 只能克隆的虚拟机 |
| OVF、OVA | 标准格式的虚拟机 / 放在一个文件里的同样东西 |
| vMotion、HA、DRS | 移动运行中的虚拟机 / 重启宕机主机上的虚拟机 / 自动选择主机 |
| 角色、权限 | 一份权利清单 / 授予在树的某个对象上的用户和角色 |
| govc | vCenter API 的命令行客户端 |

---

## 第 15 步 — 一页看完全部内容

> - 🖥️ **虚拟机：** 用软件做成的计算机；**ESXi** 在每台**主机**上运行虚拟机；**vCenter** 管理各台主机；**vSphere Client** 是它的网页
> - 🌳 **清单：** 数据中心 › 集群 › 资源池 › 虚拟机；文件夹只用来整理
> - 💾 **数据存储：** 虚拟机文件（`.vmx`、`.vmdk`）；**精简**磁盘，留意剩余空间
> - 🔌 **网络：** vNIC（VMXNET3）→ **端口组**（一个 VLAN）；vSphere 不给地址
> - 🧭 **客户端：** Hosts and Clusters · VMs and Templates · Storage · Networking；**Launch Web Console**；**Recent Tasks**
> - ⏻ **电源：** 用 Shut Down Guest OS，不用 Power Off；**VMware Tools** = `open-vm-tools`
> - 🗑️ 用 **Delete from Disk**，不用 Remove from Inventory；Terraform 创建的，由 Terraform 删除
> - 📸 **快照**在有风险的修改之前拍，几天内删除；**不是备份**
> - 🧬 **模板：** 只能克隆；实验环境的 `ubuntu-24.04-cloud` 从不启动
> - 🚑 **集群：** vMotion 移动，HA 重启，DRS 安置：写集群，从不写主机
> - 👤 **权限：** 每人一个用户，每个程序一个，最小的角色授予在树的最小部分上
> - ⌨️ **govc：** `govc about`、`govc ls`、`govc vm.info -r <虚拟机>`
>
> 下一篇：[在 VMware vSphere 上搭建公司的 GitLab](GITLAB-VSPHERE.zh.md)，然后是[把实验环境的站点装到 vSphere](CLOUD.zh.md)。

本页的所有菜单、名字、命令和错误，放在一页可以打印的纸上：**[vSphere 速查表](VSPHERE-CHEATSHEET.zh.md)**（[English](VSPHERE-CHEATSHEET.md)）。
