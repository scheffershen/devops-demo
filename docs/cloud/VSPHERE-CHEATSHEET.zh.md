# VMware vSphere 速查表

[English](VSPHERE-CHEATSHEET.md) · **中文** · 教程：[VMware vSphere 入门](VSPHERE.zh.md) · 另见：[Terraform 速查表](TERRAFORM-CHEATSHEET.zh.md) · 下一篇：[在 VMware vSphere 上搭建公司的 GitLab](GITLAB-VSPHERE.zh.md)

[教程](VSPHERE.zh.md)的全部内容，放在一页上，可以打印。每一节都指向讲解它的那一步。菜单名保留英文，和屏幕上一致（vSphere 8）。

![你、Terraform 和 govc 都只和 vCenter 对话，从不直接找主机](../diagrams/vb-02-who-is-who.zh.svg)

## 1. 谁是谁（[第 2 步](VSPHERE.zh.md#第-2-步--vmwarevsphereesxivcenter谁是谁)）

| 名字 | 是什么 |
| --- | --- |
| **VMware** | 公司（2023 年起属于 Broadcom） |
| **vSphere** | 平台：ESXi + vCenter |
| **ESXi** | 每台物理服务器上的 hypervisor（第 1 类），这样的服务器叫**主机** |
| **vCenter Server** | 管理所有主机：一次登录、集群、模板、权限、API |
| **vSphere Client** | vCenter 的网页：`https://vcenter.example.com/ui` |
| **VMware Tools** | 虚拟机里和 vSphere 对话的程序；Linux 上是 `open-vm-tools` |

你、Terraform 和 `govc` 都只和 **vCenter** 对话，从不直接找主机。

## 2. 清单，以及 Terraform 要的名字（[第 3 步](VSPHERE.zh.md#第-3-步--清单虚拟机住在哪里)）

```
vcenter.example.com
└── Datacenter1                 VSPHERE_DATACENTER
    └── Cluster1                VSPHERE_CLUSTER
        ├── esx01, esx02 …      主机：由 DRS 选择，你从不指定
        └── Resources           VSPHERE_RESOURCE_POOL = Cluster1/Resources/<资源池>，实验环境里是 …/lab/apps
            └── 虚拟机
```

| `site.env` 的行 | 在哪里读 |
| --- | --- |
| `VSPHERE_SERVER` | 客户端的地址，去掉 `https://` 和 `/ui` |
| `VSPHERE_DATACENTER` | 📍 Hosts and Clusters：树的第二行 |
| `VSPHERE_CLUSTER` | 数据中心下面 |
| `VSPHERE_RESOURCE_POOL` | `<集群>/Resources`，如果有自己的资源池，再加 `/<资源池>` |
| `VSPHERE_DATASTORE` | 📍 Storage |
| `VSPHERE_NETWORK` | 📍 Networking：私有端口组（`VLAN10`） |
| `VSPHERE_TEMPLATE` | 📍 VMs and Templates：`ubuntu-24.04-cloud` |
| `VSPHERE_FOLDER` | 📍 VMs and Templates：Terraform 的虚拟机所在的文件夹，`devops/apps`；留空 = 数据中心的根目录 |

每个名字都要**原样**复制，大小写和空格都不能错，或者从 `govc ls` 复制。

## 3. 在哪里点（[第 6 步](VSPHERE.zh.md#第-6-步--浏览一遍-vsphere-client)）

| 要做的事 | 📍 路径 |
| --- | --- |
| 创建虚拟机 | Hosts and Clusters › 右键单击集群 › **New Virtual Machine** |
| 部署 OVA（Ubuntu cloud image） | Hosts and Clusters › 右键单击集群 › **Deploy OVF Template** |
| 把虚拟机变成模板 | 右键单击虚拟机 › **Template › Convert to Template** |
| 用模板创建虚拟机 | 右键单击模板 › **New VM from This Template** |
| 看虚拟机的 IP、硬件、备注 | 虚拟机 › **Summary** |
| 它的屏幕 | 虚拟机 › **Launch Web Console** |
| 修改 CPU、内存、磁盘、网络、ISO | 虚拟机 › **Actions › Edit Settings** |
| 快照 | 虚拟机 › **Actions › Snapshots › Take Snapshot / Manage Snapshots** |
| 图表和事件 | 虚拟机 › **Monitor** |
| 上传 ISO、看虚拟机的文件 | Storage › 数据存储 › **Files** › Upload Files |
| 一个端口组上的虚拟机 | Networking › 端口组 › **VMs** |
| 发生了什么，为什么失败 | 每个页面底部的 **Recent Tasks** |
| 用户 · 角色 · 权限 | Administration › Single Sign On › **Users and Groups** · Access Control › **Roles** · 某个对象 › **Permissions** |

## 4. 电源和删除（[第 7 步](VSPHERE.zh.md#第-7-步--虚拟机的一生)）

| 用 | 不用 | 因为 |
| --- | --- | --- |
| **Shut Down Guest OS** | Power Off | Power Off 等于拔电源线 |
| **Restart Guest OS** | Reset | Reset 等于按复位键 |
| **Delete from Disk** | Remove from Inventory | Remove 只是把虚拟机藏起来，文件还在 |
| `terraform destroy` | Delete from Disk | 对 Terraform 创建的虚拟机：它的状态必须知道 |

**Edit Settings：** 虚拟机运行时可以添加或扩大磁盘，但不能缩小；CPU 和内存通常要先关机。磁盘扩大后，Ubuntu 需要
`growpart` + `resize2fs`（第一次启动时 cloud-init 会自己做）。

## 5. 存储（[第 4 步](VSPHERE.zh.md#第-4-步--存储数据存储和虚拟机的文件)）

| 虚拟机文件夹里的文件 | 里面是什么 |
| --- | --- |
| `<vm>.vmx` | 设置 |
| `<vm>.vmdk` + `<vm>-flat.vmdk` | 磁盘 |
| `<vm>-000001.vmdk` | 快照的增量磁盘 |
| `vmware.log` | 最近几次启动：虚拟机起不来时读它 |

| 磁盘 | 占用 | 用在 |
| --- | --- | --- |
| **Thin**（精简） | 只占写入的部分 | 实验环境、大多数虚拟机；留意数据存储的剩余空间 |
| Thick lazy zeroed | 一次占满 | 空间必须有保证时 |
| Thick eager zeroed | 一次占满，先写零 | 某个产品要求时 |

## 6. 网络（[第 5 步](VSPHERE.zh.md#第-5-步--网络虚拟交换机端口组vlan)）

| 部件 | 记住 |
| --- | --- |
| vNIC | 虚拟机的网卡：Linux 用 **VMXNET3**，勾选 **Connected** 和 **Connect At Power On** |
| 端口组 | 虚拟机唯一的网络选择；通常对应一个 VLAN |
| VLAN | 两个 VLAN 只能通过路由器通信 |
| 地址 | vSphere 不给：安装程序、cloud-init 或 DHCP 服务器给 |
| 实验环境 | `VMNetwork` = 公网，只有 `pfsense` 的 WAN · `VLAN10` = 私有，`10.10.0.0/24`，其他所有虚拟机 |

![实验环境的两个端口组：pfSense 是通往私有 VLAN 的唯一入口](../diagrams/vb-04-network.zh.svg)

## 7. 快照、克隆、模板（[第 8 步](VSPHERE.zh.md#第-8-步--快照克隆模板和-ova-文件)）

| 东西 | 规则 |
| --- | --- |
| **快照** | 就在有风险的修改之前拍；失败就 **Revert**，成功就 **Delete**（合并）；不要留超过一周的 |
| 快照**不是备份** | 和虚拟机在同一个数据存储上；备份要放到别处（S3、另一个站点） |
| **克隆** | 一份完整、独立、有新名字的副本 |
| **模板** | 只能克隆；实验环境的 `ubuntu-24.04-cloud` **从不启动**（否则每个克隆都会带着那次启动的痕迹） |
| **OVA / OVF** | 一个文件里的虚拟机 / 一个文件夹里的；Deploy OVF Template · Export OVF Template |

## 8. 集群（[第 9 步](VSPHERE.zh.md#第-9-步--集群为你做什么vmotionhadrs)）

| 功能 | 做什么 | 所以 |
| --- | --- | --- |
| **vMotion** | 把运行中的虚拟机移到另一台主机 | 它的主机变了；什么都没停 |
| **Storage vMotion** | 移动运行中虚拟机的磁盘 | 它的数据存储变了 |
| **HA** | 在别处重启宕机主机上的虚拟机 | 服务必须在开机时自己启动 |
| **DRS** | 选择主机 | 写集群和资源池，从不写主机 |
| **维护模式** | 主机更新前把它清空 | 一切顺利的话，什么都看不到 |

## 9. 权限（[第 10 步](VSPHERE.zh.md#第-10-步--用户角色和权限)）

**用户**（或组）+ **角色**（一份权利清单）+ 树上的**对象** = 一条**权限**，向下传递。

- 🙋 每人一个用户，绝不共用；
- 🤖 每个程序一个用户：`terraform@vsphere.local`，密码放在被遮盖的 CI/CD 变量 `VSPHERE_PASSWORD` 里；
- 🔒 最小的角色，授予在树的最小部分上（实验环境的文件夹或资源池，而不是整个 vCenter）。

## 10. `govc`（[第 12 步](VSPHERE.zh.md#第-12-步--命令行govc)）

```powershell
$env:GOVC_URL      = "vcenter.example.com"
$env:GOVC_USERNAME = "alice@vsphere.local"
$env:GOVC_PASSWORD = Read-Host "vSphere password"
$env:GOVC_INSECURE = "1"          # 只有当 vCenter 的证书不是由证书机构签发时才需要
```

| 命令 | 做什么 |
| --- | --- |
| `govc about` | vCenter 的版本：登录没问题 |
| `govc ls /` · `govc ls /Datacenter1/vm` | 树：`/vm`、`/host`、`/datastore`、`/network` |
| `govc find / -type m` | 所有虚拟机和模板 |
| `govc vm.info -r <vm>` | CPU、内存、电源、IP、资源 |
| `govc datastore.info` | 容量和剩余空间 |
| `govc vm.power -s <vm>` · `-on <vm>` | Shut Down Guest OS · Power On |
| `govc snapshot.create -vm <vm> <名字>` · `snapshot.tree -vm <vm>` | 拍快照 · 列出快照 |

## 11. 在实验环境里（[第 13 步](VSPHERE.zh.md#第-13-步--实验环境怎样用到这一切)）

| 虚拟机 | 怎么来的 | 端口组 | 地址 |
| --- | --- | --- | --- |
| `gitlab`、`runner` | 手动（[GitLab 指南](GITLAB-VSPHERE.zh.md)） | `VMNetwork` | `203.0.113.2`、`.3` |
| `pfsense` | 手动（[站点，第 3 步](CLOUD.zh.md#第-3-步--pfsense防火墙也是唯一的入口)） | `VMNetwork` + `VLAN10` | `203.0.113.4` · `10.10.0.1` |
| `applab` | 手动（[站点，第 4 步](CLOUD.zh.md#第-4-步--vm-applab以及给其他-vm-用的模板)） | `VLAN10` | `10.10.0.10` |
| 模板 `ubuntu-24.04-cloud` | Deploy OVF Template，从不启动 | `VLAN10` | 无 |
| `app-staging` | 由 Terraform（`infra:staging`） | `VLAN10` | `10.10.0.20` |
| `app-demo` | 由 Terraform（`<lab>:infra`） | `VLAN10` | `10.10.0.30` |

![向导里的每一次点击，以及做同一件事的那行 Terraform](../diagrams/vb-08-click-terraform.zh.svg)

## 12. 出问题时（[第 14 步](VSPHERE.zh.md#第-14-步--每个初学者都会犯的错误)）

| 现象 | 先做什么 |
| --- | --- |
| vSphere 页面打不开 | 让人把你的 IP 加进 vCenter 的允许列表 |
| 虚拟机没有网络 | Edit Settings › Network adapter：正确的端口组，**Connected** |
| Summary 里没有 IP 地址 | `sudo apt install open-vm-tools` |
| 虚拟机变慢，数据存储被写满 | Manage Snapshots：删除旧快照 |
| 删除虚拟机后空间没回来 | 用的是 Remove from Inventory：在 Storage › Files 里找到它的文件夹 |
| CPU 和内存是灰的 | 先 Shut Down Guest OS |
| 用模板克隆出来的虚拟机没有用户、没有地址 | 模板被启动过：重新部署 OVA |
| Terraform：`… not found` | `site.env` 里的某个名字差了一个字母 |
| Terraform：`permission denied` | `terraform` 的角色少了某个权利，或者授予的对象不对 |
| 一台虚拟机自己重启了 | 主机故障后 HA 重启了它：检查它的服务和事件 |
| Terraform 失败，信息含糊 | Recent Tasks：任务“Clone virtual machine”和它的错误 |

## 13. 五条规则

1. 🔑 **每人一个用户，每个程序一个**，最小的角色授予在树的最小部分上。
2. ⏻ **Shut Down Guest OS，Delete from Disk**：绝不拔电源线，绝不用 Remove from Inventory 来释放空间。
3. 📸 **有风险的修改之前拍快照，几天内删除**，绝不拿它代替备份。
4. 🧬 **绝不启动模板**；让 Terraform 去克隆它。
5. 🤖 **绝不手动修改 Terraform 创建的虚拟机**：修改文件，并让 `terraform destroy` 删除它。
