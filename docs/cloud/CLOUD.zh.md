# 把实验环境的站点装到 OVHcloud

[English](CLOUD.md) · **中文** · 返回[教程](../local/TUTORIAL.zh.md)

> **⚠️ 尚未在真实的 vSphere、pfSense 或公司 GitLab 上运行过**（2026 年 12 月 22 日）。本指南只有一部分在一台 PC 上检查过：下面的**测试过什么，没测试过什么**一段列出了它们。菜单和消息可能会有小的差别；在把真实的站点交给这些步骤之前，先在坏了也没关系的机器上试一遍。

在实验环境的 PC 上打开 Docker Desktop，你会看到五个组。其中一个是 `applab`，里面是 GitLab 和它的 runner，旁边还有 MinIO 和 MySQL；现在你们公司已经有了真正的 GitLab 和 runner，是按 [OVHcloud vSphere 上的公司 GitLab](GITLAB-VSPHERE.zh.md) 搭建的。本指南让**另外四个组**在 OVHcloud 上各有一个真实的位置：给 `app-gateway` 一台防火墙，给 `app-staging` 一台 VM，给生产环境一台 VM（`app-demo-vm`，里面是 `app-prod-demo`），这两台 VM 上各有一个 MySQL，再加上一个由 OVHcloud 替你运行的存储服务，用来代替 MinIO。网关、一台 VM 和一个模板由你手工搭建。之后由流水线创建其他 VM 并安装站点。这种布局照着一个真实的生产仓库来做：Terraform 创建服务器，每台服务器保留自己的数据库并且每晚备份一次，还有一套监控盯着这一切。你需要 vSphere 指南的两台 VM、那个 GitLab 上的一个管理员账户、OVHcloud 的一个 Public Cloud 项目，以及实验环境里用过的那点 Linux（终端、`ssh`、一个文本编辑器）。

| Docker 显示的 | 它在 OVHcloud 上的位置 | 谁创建它 | 步骤 |
| --- | --- | --- | --- |
| `app-gateway` | VM `pfsense`：一台带 HAProxy 的防火墙，唯一的公网入口 | 你，在 pfSense 自己的页面里 | 3、10 |
| `app-staging` | VM `staging`：一个 front 和一个 back | Terraform 创建这台 VM（`infra:staging`）；`deploy:staging` 安装站点 | 11 |
| `app-demo-vm` | VM `prod`：现在是一台真正的服务器，不再是容器 | Terraform 创建它（`demo:infra`）；`demo:socle` 负责准备它 | 12 |
| `app-prod-demo` | 两个 front 和两个 back，在 VM `prod` 上 | 作业 `demo:deployer`，使用 Ansible | 12 |
| `applab-mysql` | 两台 VM 上各有一个 MySQL 容器，每晚备份一次 | Ansible，在 `infra:staging` 和 `demo:socle` 中 | 11、12 |
| `applab-minio` | OVHcloud Object Storage（S3） | 你，在 Control Panel 中 | 7 |
| `applab-runner` | VM `applab`：实验环境自己的 runner，还有监控 | 你；监控由作业 `ops:apply` 安装 | 5、8、13 |

![四个组各有自己的位置，都在一个网关后面](../diagrams/cloud-01-what-you-build.zh.svg)

**整条链路，一张图。** 位置搭好之后，每次推送、每次发布时发生的就是这些；图上的圆点会把这个过程重放一遍。绿色是一次推送自动完成的事，一直到 staging；紫色是一次发布，点一下，一直到生产环境。

![从 git push 到生产环境](../diagrams/devops-flow.zh.svg)

**怎么读这份指南。** 图是会动的：圆点沿着箭头移动，把过程一遍遍重放。每张图的底部都说明了它的颜色代表什么。一条 **📍 路径** 指出 GitLab、vSphere、pfSense 或 OVHcloud Control Panel 的一个页面。每个命令块都说明它在哪里运行。每一步都以一个**速查**框结束；第 15 步把它们汇总在一页上。

**测试过什么，没测试过什么。** 实验环境的 deploy 仓库是为一个装下一切的 Docker 写的。本指南使用为这种布局准备的第二个仓库 `deploy-cloud`（第 11 步）。在实验环境的 PC 上：这个仓库通过了它自己的检查；Terraform 接受了对 VM 的描述，但一台也没有创建；三个 Ansible playbook 通过了语法检查，但没有在任何机器上运行过；数据库容器和它的备份脚本真正运行过（备份、轮换、一份装着数据的转储）；监控代理把它的数字和日志推送到了一个 Prometheus 和一个 Loki，七条告警规则也都加载了。**没有任何东西在 OVHcloud 上运行过**：vSphere 没有，cloud-init 没有，pfSense 没有，Object Storage 没有，VM 之间通过 SSH 使用 Docker 没有，公司 GitLab 上的流水线也没有。vSphere、pfSense 和 Control Panel 的菜单名称会随版本变化。如果某一步在你那里表现不同，先看**每个初学者都会犯的错误**那张表。

**每一页都会用到的词。** 把它们换成你自己的：

| 本指南中 | 你的 |
| --- | --- |
| `gitlab.example.com` | 你们公司 GitLab 的地址 |
| `staging.example.com`、`demo.example.com` | 两个站点的公网名称 |
| `grafana.example.com` | 监控页面的公网名称 |
| `203.0.113.4` | 你的 OVHcloud IP 块中一个空闲的公网地址，给 pfSense 用 |
| `203.0.113.14` | 这个块的网关（[vSphere 指南](GITLAB-VSPHERE.zh.md)，第 7 步） |
| `10.10.0.0/24` | 本指南的私有网络：任何一个你还没用到的私有地址段 |
| `<office IP>` | 你的 PC 上网时使用的公网地址（https://ifconfig.me 会显示它） |
| `admin` | 你在各台 VM 上的 Linux 用户 |

---

## 第 1 步 — 从一个 Docker 到每个部件各有自己的位置

在你的 PC 上，一个 Docker 装下了一切，各个部件靠 Docker 名字找到彼此。在 OVHcloud 上，每个部件都有自己的一台机器或一个服务，它们靠**地址**找到彼此。

| | 在你的 PC 上 | 在 OVHcloud 上 |
| --- | --- | --- |
| 入口 | 容器 `app-gateway`（HAProxy），在 `localhost` 上 | 一个公网地址上的 pfSense，有真实的名称和一张所有浏览器都信任的证书 |
| 预发布环境 | 两个容器，和其他容器挨在一起 | VM `staging` 上的两个容器 |
| 生产环境 | 一个表现得像服务器的容器，里面有四个容器 | VM `prod`，上面有四个容器 |
| 数据库 | 一个大家共用的容器 `applab-mysql`，用 `mysql` 这个名字访问 | 每台 VM 上一个 MySQL 容器，只有这台 VM 的 back 能用 `mysql` 这个名字访问它，每晚备份一次 |
| 文件 | 容器 `applab-minio`，用 `s3` 这个名字访问 | 一个 S3 服务，用它的地址访问，走 HTTPS |
| 作业 | 在你 PC 的 Docker 上，站点也在这个 Docker 里 | 在 VM `applab` 上，它上面没有任何站点：它只负责发命令 |

**谁和谁通信。** 这张图先后播放两个过程。绿色是一次访问：它从 pfSense 进来，到达一个站点；站点的 back 在同一台 VM 上读它的数据库，再从 pfSense 出去，到 S3 存储里读它的文件。紫色是一次部署：GitLab 把作业交给 `applab`，由它通过 SSH 在两台 VM 上安装。

![OVHcloud 上的站点：谁和谁通信](../diagrams/cloud-architecture.zh.svg)

**不变的东西**：三个仓库的流水线、发布版本文件、`staging:bump`、按钮 `demo:lancer`、用 Terraform 创建服务器、用 Ansible 准备它，以及每个环境一个数据库和一个存储桶，各有自己的用户。

**哪些由你手工做，为什么。** 四样东西：网关、运行作业的那台 VM（作业不能创建它自己所在的机器）、一个用来克隆的模板，以及存储桶。其他一切都由流水线创建：预发布环境的 VM、实验室的 VM、它们的数据库、它们的备份、监控。

**一个全新的 GitLab。** 公司的 GitLab 从没见过实验环境：没有项目，没有镜像，没有流水线历史。第 8 步创建项目，第 11 步推送代码，第 12 步说明空的镜像仓库对生产环境意味着什么。

> **速查 — 第 1 步**
> - 🧩 **每个部件一个位置**：pfSense、三台 VM（其中两台由 Terraform 创建）、一个 S3 存储
> - 🔗 **用地址，不用 Docker 名字**：各个部件不再共用一个 Docker
> - 🏗️ **手工做，只做一次**：网关、一台 VM、一个模板、存储桶 · **由流水线做**：其余的
> - ✅ **记住**：这里的一切都不会取代 vSphere 指南：它的 GitLab 和它的 runner 保持原样

---

## 第 2 步 — 计划：机器、地址、名称

在点击之前，先把计划写下来。后面每一步用到的值都从这里读取。

| VM | 谁创建 | vCPU | 内存 | 磁盘 | 地址 |
| --- | --- | --- | --- | --- | --- |
| `pfsense` | 你（第 3 步） | 2 | 2 GB | 20 GB | `203.0.113.4` 在 **VMNetwork** 上，`10.10.0.1` 在私有网络上 |
| `applab` | 你（第 4 步） | 4 | 8 GB | 80 GB | `10.10.0.10` |
| `app-staging` | Terraform（第 11 步） | 2 | 4 GB | 40 GB | `10.10.0.20` |
| `app-demo` | Terraform（第 12 步） | 2 | 4 GB | 40 GB | `10.10.0.30` |

本指南把后两台叫作“VM `staging`”和“VM `prod`”；`app-staging` 和 `app-demo` 是它们在 vSphere 中的名称。

| 名称 | 指向 | 用于 |
| --- | --- | --- |
| `staging.example.com` | `203.0.113.4` | 预发布环境的站点 |
| `demo.example.com` | `203.0.113.4` | demo 实验室，在生产环境中 |
| `grafana.example.com` | `203.0.113.4` | 监控的页面，只给你的办公室用 |

今天就向你的 DNS 管理员申请这三条记录：第 10 步需要它们，而它们需要时间传播。

| 服务 | 在哪里订购 | 起步规格 |
| --- | --- | --- |
| Object Storage（S3） | Control Panel，Public Cloud | 两个存储桶，几兆字节 |

**私有网络**是你的 Hosted Private Cloud 自带的 VLAN 端口组之一（例如 `VLAN10`，在 📍 **vSphere › Networking** 中）。接在它上面的 VM 没有公网地址：它通过 pfSense 访问互联网，而互联网只有在 pfSense 有规则的地方才能访问到它。

> **速查 — 第 2 步**
> - 🖥️ **四台 VM**：`pfsense` 和 `applab` 手工创建；`app-staging` 和 `app-demo` 由 Terraform 创建
> - 🌐 **三个名称**，一个公网地址：两个站点和 Grafana → `203.0.113.4`
> - ☁️ **一个服务**：一个 S3 存储；数据库在 VM 上
> - ✅ **记住**：只有 pfSense 有公网地址

---

## 第 3 步 — pfSense：防火墙，也是唯一的入口

pfSense 是一个免费的防火墙系统。在这里它做三件事：让私有网络里的 VM 能出去，让你能用 SSH 进来，以及（第 10 步）接待站点的访问者。

**创建 VM。** 从 Netgate 下载 pfSense CE 的安装程序（一个 ISO），把它上传到你的数据存储，做法和 [vSphere 指南](GITLAB-VSPHERE.zh.md)第 4 步一样。然后 📍 **Hosts and Clusters › 右键单击你的集群 › New Virtual Machine**，做法和它的第 5 步一样，只有这些不同：

| 设置 | 值 |
| --- | --- |
| Name | `pfsense` |
| Guest OS | Other，**FreeBSD 14 (64-bit)** |
| CPU、内存、磁盘 | 2、2 GB、20 GB Thin Provision |
| Network adapter 1 | **VMNetwork** |
| Add New Device › Network Adapter | 私有端口组（`VLAN10`） |
| CD/DVD | pfSense 的 ISO，**Connect At Power On** |

**安装它。** 开机，再点 **Launch Web Console**。安装程序的界面会随版本变化。现在的安装程序要在线下载 pfSense，所以它需要互联网，并且会先问网络设置：

1. 接受许可协议，选择 **Install**。
2. **WAN** 是第一块网卡（`vmx0` 或 `em0`）。这个网络上没有 DHCP：把 **Interface Mode** 设为 **STATIC**，地址填 `203.0.113.4/28`，网关填 `203.0.113.14`，再填一个 DNS 服务器，例如 `1.1.1.1`。
3. **LAN** 是第二块网卡（`vmx1` 或 `em1`）：静态地址 `10.10.0.1/24`，**关闭**它的 DHCP 服务器。
4. 选择 **Install CE**，磁盘保持默认值，重启，然后移除 ISO（**Edit Settings › CD/DVD**）。

pfSense 会保留这些设置，或者在第一次启动时再问哪块网卡是哪个。**检查顺序**：pfSense 不知道你的端口组叫什么，它只认 MAC 地址。在 vSphere 中打开 **Edit Settings › Network adapter 1**，查看它的 **MAC Address**：控制台里 WAN 显示的必须是同一个地址。网卡 2 和 LAN 也这样检查。

⚠️ **两个接口一定都要分配。** 如果只分配 WAN，pfSense 会在 WAN 上向整个互联网开放它的网页，而这时密码还是默认的。

然后，在控制台的菜单中，设置或检查地址：

| 菜单选项 | 要输入的内容 |
| --- | --- |
| **2) Set interface(s) IP address**，WAN | 不用 DHCP；`203.0.113.4`，28 位；网关 `203.0.113.14`；设为默认网关：`y`；不用 IPv6；不开 DHCP 服务器；恢复为 HTTP（revert to HTTP）：`n` |
| **2) Set interface(s) IP address**，LAN | `10.10.0.1`，24 位；不设网关；不用 IPv6；不开 DHCP 服务器；恢复为 HTTP（revert to HTTP）：`n` |
| **8) Shell** | `easyrule pass wan tcp <office IP> 203.0.113.4 443` |

每次问到 **revert to HTTP** 都回答 `n`：如果回答 `y`，网页就不再使用 443 端口，你的密码也会以明文传输。有些版本会跳过其中某个问题。

表格的最后一行只对你的办公室开放 pfSense 的网页。打开 `https://203.0.113.4`（浏览器会发出警告：这张证书是 pfSense 自己的），用 `admin` 和密码 `pfsense` 登录，跟着向导走（保留 WAN 和 LAN 的值：它们就是控制台里设置的），并在它提示时**修改密码**。

**把 80 和 443 端口腾给站点。** pfSense 自己的页面占着 443 端口，而站点必须在这个端口上。

1. 📍 **Firewall › Aliases › Add**：名称 `office`，类型 Host(s)，填你的 `<office IP>`。
2. 📍 **Firewall › Rules › WAN › Add**：Pass，协议 TCP，源 `office`，目标 **This firewall**，端口 `8443`。Save，**Apply Changes**。要在移动页面**之前**先开好这个入口，否则你会把自己锁在外面。
3. 📍 **System › Advanced › Admin Access**：**TCP port** 填 `8443`，勾选 **Disable webConfigurator redirect rule**，点 **Save**。页面现在在 `https://203.0.113.4:8443`。
4. 回到 **Firewall › Rules › WAN**，删除 `easyrule` 为 443 端口创建的那条规则，然后点 **Apply Changes**：在这之前，旧规则仍然有效。

**SSH 入口。** 这些 VM 没有公网地址，所以 pfSense 把一个端口转发给 `applab`。另外两台 VM 只接受一个用户和一把密钥，也就是流水线的：你从 `applab` 登录它们（第 9 步）。📍 **Firewall › NAT › Port Forward › Add**：

| Interface | Protocol | Source | Destination port | Redirect target IP | Redirect target port |
| --- | --- | --- | --- | --- | --- |
| WAN | TCP | `office` | `2210` | `10.10.0.10` | `22` |

（源在 **Display Advanced** 下面。**Filter rule association** 保持为 *Add associated filter rule*。）先点 **Save**，再点 **Apply Changes**：在这之前，入口仍然是关着的。

**出去**不需要做任何设置：pfSense 默认把私有网络里的 VM 藏在它的公网地址后面（出站 NAT），所以互联网看到的这三台都是 `203.0.113.4`。

![pfSense 的入口：什么进来，去哪里](../diagrams/cloud-03-doors.zh.svg)

> **速查 — 第 3 步**
> - 🧱 **VM `pfsense`**：客户机系统 FreeBSD，网卡 1 接 VMNetwork（WAN），网卡 2 接私有网络（LAN）；用 MAC 地址检查，两个接口一定都要分配
> - 🔑 **控制台**：WAN `203.0.113.4/28`，LAN `10.10.0.1/24`，绝不恢复为 HTTP，然后为你的办公室执行 `easyrule`
> - 🚪 **页面在 8443 端口**，只允许来自别名 `office` 的访问；2210 端口通向 `applab` 的 SSH；每次改完规则都要点 **Apply Changes**
> - ✅ **记住**：先把密码 `pfsense` 改掉，再做别的任何事

---

## 第 4 步 — VM `applab`，以及给其他 VM 用的模板

这里有两样东西要手工做：运行作业的那一台 VM，以及 Terraform 将要克隆的模型。

**VM `applab`。** 按 [vSphere 指南](GITLAB-VSPHERE.zh.md)第 5 步和第 6 步的做法创建它，规格用第 2 步的，另有两处不同：

| 设置 | 值 |
| --- | --- |
| Network（vSphere 向导） | 私有端口组（`VLAN10`），不是 VMNetwork |
| IPv4（Ubuntu 安装程序，**Manual**） | Subnet `10.10.0.0/24`；Address `10.10.0.10`；Gateway `10.10.0.1`；Name servers `10.10.0.1` |

勾选 **Install OpenSSH server**，用户 `admin`。最后点 **Reboot Now**，然后移除 ISO（**Edit Settings › CD/DVD drive 1 › Client Device**），做法和那份指南的第 6 步一样。**在 PC 上**，在 `C:\Users\<you>\.ssh\config` 中把它的入口描述一次：

```
Host applab
    HostName 203.0.113.4
    Port 2210
    User admin
```

把你的密钥交给它（还没有密钥？用 `ssh-keygen -t ed25519` 生成一个）。这条命令仍然会问 `admin` 的密码：

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh applab "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"
```

**关闭密码登录之前，先测试密钥**：现在 `ssh applab` 必须**不问密码**就能登录 VM。如果它还在问密码，就停在这里，重新交一次密钥。确认之后，才在 `applab` 上关闭密码登录，这是 vSphere 指南第 16 步的要求：

```bash
echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/00-keys-only.conf
sudo systemctl restart ssh
sudo sshd -T | grep -i '^passwordauthentication'    # passwordauthentication no
```

不要关闭这个窗口，在第二个窗口里试一次 `ssh applab`。如果失败，就在第一个窗口里删除文件 `00-keys-only.conf`，再重启 `ssh`。两边都进不去了？vSphere 里这台 VM 的 Web 控制台仍然接受密码。

然后更新它：

```bash
sudo apt update && sudo apt full-upgrade -y
ping -c 3 1.1.1.1
[ -f /var/run/reboot-required ] && sudo reboot      # a new kernel: log in again after a minute
```

`ping` 有回应：VM 通过 pfSense 出去了。

**给 Terraform 的 VM 一个专用的位置。** Terraform 会创建 VM，也会删除 VM。给它一个文件夹和一个资源池，里面不放别的东西，这样它的权限就能止步于此（第 6 步）。已经有的就跳过：

1. 📍 **VMs and Templates › 右键单击你的数据中心 › New Folder › New VM and Template Folder**：`devops`。然后右键单击 `devops` › **New Folder**：`apps`。
2. 📍 **Hosts and Clusters › 右键单击你的集群 › New Resource Pool**：`lab`，其他值保持不变。然后右键单击 `lab` › **New Resource Pool**：`apps`。

`gitlab`、`runner`、`pfsense` 和 `applab` 留在 `apps` **外面**：它们是你的，不是 Terraform 的。

**模板。** Ubuntu 发布一种**云镜像**：一块已经装好 Ubuntu 的磁盘，第一次启动时，它根据交给它的一段文本把自己配置好（读这段文本的程序叫 **cloud-init**）。Terraform 克隆这个镜像来创建每台 VM，并给每个克隆一段它自己的文本。

1. 在 📍 **vSphere › Hosts and Clusters › 右键单击资源池 `apps` › Deploy OVF Template** 中，选择 **URL** 并粘贴 `https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.ova`。如果 vSphere 访问不到这个地址，就在你的 PC 上下载这个文件，然后选择 **Local file**。
2. 把它命名为 `ubuntu-24.04-cloud`。文件夹：`devops/apps`。存储：你的数据存储，**Thin Provision**。网络：私有端口组。
3. 在 **Customize template** 页面上，每个字段都留空。
4. 任务完成后，**不要**给这台 VM 开机。📍 **右键单击它 › Template › Convert to Template**。

启动过一次的模板就不再是全新的了：它会留下那次启动的痕迹（它的 machine ID、它的日志），每个克隆都会带着它们。如果发生了这种情况，就删除这台 VM，重新部署这个镜像。

> **速查 — 第 4 步**
> - 🖥️ **`applab`**：手工安装 Ubuntu Server 24.04，`10.10.0.10`，网关和 DNS 都是 `10.10.0.1`；从 PC 上 `ssh applab`
> - 🔐 **在它上面**：你的密钥，**测试过**，然后才是 `PasswordAuthentication no`；`full-upgrade`，有新内核就重启
> - 🧬 **模板 `ubuntu-24.04-cloud`**：Ubuntu 云镜像，从它的 URL 部署，从未启动，已转换为模板
> - 📁 **只给 Terraform 用**：文件夹 `devops/apps` 和资源池 `lab/apps`，模板也在里面
> - ✅ **记住**：`applab` 是你唯一要安装的 VM；其他的由 Terraform 克隆模板得到

---

## 第 5 步 — 实验环境的 runner：VM `applab`

vSphere 指南的 runner 给每个作业一个全新的容器，这个容器看不到别的任何东西。实验环境的作业需要更多：它们要构建镜像、启动辅助容器，所以需要 runner 所在机器的 **Docker 套接字**。拿到这个套接字的作业可以控制整台机器，所以实验环境要有一台自己的 runner VM，上面没有站点，也没有数据。**在 `applab` 上**：

```bash
sudo apt install -y docker.io git
curl -fsSL https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh | sudo bash
sudo apt install -y gitlab-runner
sudo usermod -aG docker $USER
exit
```

重新登录（`ssh applab`），检查这台 VM 能访问 GitLab 和它的镜像仓库：

```bash
docker run --rm hello-world
curl -s -o /dev/null -w '%{http_code}\n' https://gitlab.example.com/users/sign_in     # 200
curl -s -o /dev/null -w '%{http_code}\n' https://gitlab.example.com:5050/v2/           # 401
```

`401` 是正确的回答：镜像仓库在那里，并且在问你是谁。如果两条命令都超时，说明 GitLab 的防火墙没有对这台 VM 开放。**在 VM `gitlab` 上**，放行 pfSense 的地址：

```bash
sudo ufw allow from 203.0.113.4 to any port 443 proto tcp
sudo ufw allow from 203.0.113.4 to any port 5050 proto tcp
```

**把实验环境的文件带过去。** 这台 VM 需要 `bootstrap.py` 和 `status.py`，没有任何需要保密的东西。**在 PC 上**，在 `devops-lab` 中（bundle 里只有提交：先提交）：

```powershell
git bundle create ..\devops-lab.bundle main
scp ..\devops-lab.bundle applab:
```

**在 `applab` 上**：

```bash
git clone -b main devops-lab.bundle devops-lab
cd devops-lab
mkdir -p secrets
sed -i 's#http://127.0.0.1:8929#https://gitlab.example.com#' bootstrap.py status.py
grep -n '^API' bootstrap.py status.py
```

这两个脚本是为同一台机器上的 GitLab 写的；`sed` 把真实的地址交给它们，`grep` 会把这个地址显示两次。runner 本身在第 8 步注册，那时 GitLab 已经认识实验环境了。

> **速查 — 第 5 步**
> - 🐳 **`applab`**：`docker.io`、`git`、`gitlab-runner`；你的用户在 `docker` 组中
> - 🧪 **检查**：GitLab 返回 `200`，`gitlab.example.com:5050/v2/` 返回 `401`
> - 📦 **实验环境的文件**：在 PC 上 `git bundle`，`scp`，`git clone`，然后用 `sed` 改 API 地址
> - ✅ **记住**：这台 VM 为作业拿着 Docker 套接字，上面没有任何值得偷的东西

---

## 第 6 步 — Terraform 需要什么：一个 vSphere 用户和七个名称

Terraform 会从 `applab` 上的一个作业里和 vCenter 通信，vCenter 就是 vSphere Client 背后的那台服务器。它需要一个账户、连接的权限，以及 VM 要去的那些位置的准确名称。

**一个账户。** 在 **OVHcloud Control Panel** 中：📍 **Hosted Private Cloud › 你的服务 › Users › Create a user**。把它命名为 `terraform`，给它一个长密码，保存在你的密码管理器中。它的完整名称以你的服务的名称结尾，以面板上显示的为准。问清楚密码什么时候过期：vCenter 自己的用户默认每 90 天要换一次密码，到那一天，`VSPHERE_PASSWORD` 也必须一起换（第 8 步）。

**它的权限：只给克隆所需要的。** 面板提供的是在整个数据中心上读写的权限：这比 Terraform 需要的多。如果你可以在 vCenter 中添加权限，就改用一个小角色：

1. 📍 **Administration › Access Control › Roles › New**：名称 `terraform-lab`，只勾选这些权限（vSphere 8 的名称，你的版本可能不同）：

   | 分组 | 权限 |
   | --- | --- |
   | Datastore | Allocate space、Browse datastore |
   | Network | Assign network |
   | Resource | Assign virtual machine to resource pool |
   | Virtual machine › Edit Inventory | Create from existing、Remove |
   | Virtual machine › Change Configuration | Add new disk、Change CPU count、Change Memory、Change Settings、Extend virtual disk、Set annotation、Change Swapfile placement |
   | Virtual machine › Provisioning | Deploy template |
   | Virtual machine › Interaction | Power on、Power off、Configure CD media |
   | vApp | vApp application configuration |
   | Profile-driven storage | View |

2. 在**四个对象**上给它这个角色，每次都是 📍 **对象 › Permissions › Add**：用户 `terraform`，角色 `terraform-lab`，勾选 **Propagate to children**。这四个对象是：资源池 `apps`（Hosts and Clusters）、文件夹 `apps`（VMs and Templates）、你的数据存储（Storage）、端口组 `VLAN10`（Networking）。
3. 在**数据中心**上，给同一个用户 **Read-only** 角色，**不要勾选 Propagate to children**：Terraform 必须能找到那些名称，仅此而已。如果它找不到集群，就在集群上也这样做。

作业因为权限错误而失败？只补上它缺少的那一个权限，不要给 **Administrator**。

现在 Terraform 只能在 `apps` 里创建和删除 VM，别处都不行：它碰不到 `gitlab`、`runner`、`pfsense` 和 `applab`。前提是它的 VM 确实创建在那里：在下面的 `site.env` 中，资源池**和**文件夹都要写。不写文件夹，VM 就会去数据中心的根目录，第一个作业就会被拒绝。

如果你的服务商只让你选“读写”，那就选它：这时密码只能放在第 8 步那个已屏蔽且受保护的变量里，别处都不能放。

**连接的权限。** vCenter 只回应一份名单上的地址。在 📍 **Security** 中添加 `203.0.113.4`：`applab` 的作业出去时用的是 pfSense 的地址。

**七个名称。** 打开 vSphere Client，把每个名称原样复制下来，大小写和空格都算。第 11 步你要把它们写进 `site.env`：

| `site.env` 中的行 | 在哪里读到它 |
| --- | --- |
| `VSPHERE_SERVER` | vSphere Client 的地址，不带 `https://`，也不带 `/ui` |
| `VSPHERE_DATACENTER` | 📍 **Hosts and Clusters**：树的第二行 |
| `VSPHERE_CLUSTER` | 在数据中心下面：通常是 `Cluster1` |
| `VSPHERE_RESOURCE_POOL` | 集群的名称，`/Resources`，然后是第 4 步的资源池：`Cluster1/Resources/lab/apps` |
| `VSPHERE_DATASTORE` | 📍 **Storage**：第 4 步的数据存储 |
| `VSPHERE_NETWORK` | 📍 **Networking**：私有端口组（`VLAN10`） |
| `VSPHERE_TEMPLATE` | 📍 **VMs and Templates**：`ubuntu-24.04-cloud`（`not found`？写它的路径：`devops/apps/ubuntu-24.04-cloud`） |

还有一行，VM 的位置：

| `site.env` 中的行 | 写什么 |
| --- | --- |
| `VSPHERE_FOLDER` | 第 4 步的文件夹，不带数据中心：`devops/apps`。留空的话，VM 会去数据中心的根目录 |

已经存在的 VM 会在下一次 `infra` 作业时移动到新的文件夹和资源池。更换资源池必须经过批准（`PROD_REPLACE_VM=1`）：先读计划，它必须写着 `will be updated in-place`，绝不能是 `must be replaced`。

从 **`applab`** 上检查 vCenter 会回应这台 VM：

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://pcc-xxxxxxxx.ovh.com/ui/     # 200, or 302
```

超时说明 pfSense 的地址还不在名单上。

> **速查 — 第 6 步**
> - 👤 **用户 `terraform`**：Hosted Private Cloud › Users；小角色 `terraform-lab`，只给在资源池 `apps`、文件夹 `apps`、数据存储和端口组上
> - 🛡️ **Security**：`203.0.113.4` 可以访问 vCenter
> - 📝 **七个名称**：服务器、数据中心、集群、资源池、数据存储、网络、模板；还有文件夹
> - ✅ **记住**：名称错一个字母，第一个作业就会失败，消息里会带着那个名称

---

## 第 7 步 — 文件：一个 S3 存储

和在实验环境中一样，每个环境都有自己的一个存储桶和一个 S3 用户。在 Control Panel 中，📍 **Public Cloud › 你的项目 › Object Storage**：

1. 在用户标签页（**S3 users**，旧版面板里叫 **S3 Policy Users**）中，创建两个用户：`app-staging` 和 `app-demo`。为每个用户复制**访问密钥**（access key）和**秘密密钥**（secret key）：秘密密钥只显示一次。
2. 用 **S3 API** 在同一个区域创建两个存储桶：`app-staging-media`，关联到用户 `app-staging`；`app-demo-media`，关联到 `app-demo`。存储桶的名称必须在整个区域内没有被占用：如果某个名称已被占用，就在前面加上你们公司的名字（`acme-app-staging-media`），并记住它，第 11 步要用。
3. 打开一个存储桶，复制它的 **endpoint**（端点，形如 `https://s3.gra.io.cloud.ovh.net`）和它的 **region**（区域，在这个例子中是 `gra`）。
4. 给每个用户一个只写着它自己那个存储桶的策略：在该用户那一行，点 **⋯ › Import JSON file**，使用下面这个文件（把存储桶的名称替换掉，共两处）：

```json
{
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation"], "Resource": ["arn:aws:s3:::app-staging-media"] },
    { "Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], "Resource": ["arn:aws:s3:::app-staging-media/*"] }
  ]
}
```

从 **`applab`** 上检查：预发布环境的密钥能打开预发布环境的存储桶，却打不开另一个：

```bash
read -rp "access key: " K; read -rsp "secret key: " S; echo
curl -s -o /dev/null -w '%{http_code}\n' --aws-sigv4 "aws:amz:gra:s3" --user "$K:$S" https://s3.gra.io.cloud.ovh.net/app-staging-media/   # 200
curl -s -o /dev/null -w '%{http_code}\n' --aws-sigv4 "aws:amz:gra:s3" --user "$K:$S" https://s3.gra.io.cloud.ovh.net/app-demo-media/      # 403
unset K S
```

流水线在每次部署时都会重复这个验证（作业 `infra:staging`）。

> **速查 — 第 7 步**
> - 👤 **两个 S3 用户**：`app-staging`、`app-demo`；保存好每个用户的访问密钥和秘密密钥
> - 🪣 **两个存储桶**，各自关联到自己的用户，每个用户有一个只针对自己存储桶的策略
> - 📍 **保存好**：端点和区域
> - ✅ **记住**：自己的存储桶返回 `200`，另一个返回 `403`：这就是隔离

---

## 第 8 步 — 填充 GitLab，并注册实验环境的 runner

`bootstrap.py` 在 GitLab 中创建群组、项目和 CI/CD 变量。它需要你的管理员账户的一个令牌，以及你在第 7 步收集的那些秘密密钥。

**令牌。** 在 GitLab 中：📍 **你的头像 › Edit profile › Personal access tokens › Add new token**。名称 `applab-setup`，过期日期设在一个月之后，权限范围 **`api`**。复制这个令牌（`glpat-…`）：它只显示一次。

**密钥。** **在 `applab` 上**，在 `~/devops-lab` 中。每个 `read` 要求输入一个值，但不把它显示出来：

```bash
read -rsp "GitLab token: " T; echo
read -rsp "secret key of app-staging: " S1; echo
read -rsp "secret key of app-demo: " S2; echo
cat > .env <<EOF
# Secrets of the lab's sites. Written once on this VM; never commit, never reuse elsewhere.
LAB_ROOT_TOKEN=$T
STAGING_S3_SECRET=$S1
PROD_DEMO_S3_SECRET=$S2
# Not used on OVHcloud; bootstrap.py still reads these two.
MINIO_ROOT_USER=unused
MINIO_ROOT_PASSWORD=not-used-on-ovhcloud
EOF
unset T S1 S2
chmod 600 .env
ssh-keygen -q -t ed25519 -N "" -C "applab-deploy" -f secrets/lab_ssh_key
python3 bootstrap.py
```

`ssh-keygen` 生成流水线登录每台 VM 时要用的密钥。脚本自己想出数据库的密码，把它们保存在 `.env` 中，然后每创建一样东西就打印一行，最后以 `Done.` 结束。其中三行需要解释一下：

| 输出中的行 | 在这里的含义 |
| --- | --- |
| `Instance settings` | ⚠️ 它为**整个** GitLab 设置两样东西：公开注册关闭，Auto DevOps 默认关闭。要告诉其他管理员 |
| `secrets/gateway_ca.key or .crt missing…` | 预料之中：不需要实验环境自己的证书颁发机构，pfSense 有一张真正的证书 |
| `skipped: the shared MySQL and MinIO are not running yet…` | 预料之中：开发环境留在你的 PC 上 |

它创建了什么：私有群组 **App Lab**，里面有项目 `back`、`front` 和 `deploy`；`deploy` 上的规则“只有流水线变绿才能合并”；`deploy` 上的 11 个 CI/CD 变量（📍 **deploy › Settings › CI/CD › Variables**）和群组上的 `DEPLOY_REPO_TOKEN`；以及一个带着实验环境四个标签的 runner 条目，它的令牌在 `secrets/runner_token` 中。[搭建 GitLab](../local/BOOTSTRAP.zh.md) 解释了脚本的每一行。

**再加三个变量。** 这种布局需要三个脚本不知道的机密。在 GitLab 中，📍 **App Lab › deploy › Settings › CI/CD › Variables › Add variable**，做三次，每次都勾选 **Masked** 和 **Protected**：

| 键 | 值 |
| --- | --- |
| `VSPHERE_USER` | 第 6 步的用户 `terraform` 的完整名称 |
| `VSPHERE_PASSWORD` | 它的密码 |
| `GRAFANA_ADMIN_PASSWORD` | 一个你自己想出来的长密码：监控页面的密码 |

**`applab` 上的流水线用户。** 监控由一个作业安装在这台 VM 上，这个作业登录它的方式和登录其他任何 VM 一样：以 `deploy` 身份，用你刚生成的密钥。

```bash
sudo adduser --disabled-password --gecos "" deploy
sudo usermod -aG docker deploy
echo 'deploy ALL=(ALL) NOPASSWD:ALL' | sudo tee /etc/sudoers.d/deploy && sudo chmod 440 /etc/sudoers.d/deploy
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
sudo install -m 600 -o deploy -g deploy secrets/lab_ssh_key.pub /home/deploy/.ssh/authorized_keys
```

**runner。** 仍然在 `applab` 上：

```bash
sudo gitlab-runner register --non-interactive --url https://gitlab.example.com --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present --limit 2
sudo gitlab-runner list
```

在 GitLab 中，📍 **Admin › CI/CD › Runners** 显示它在线，带着标签 `back-runner`、`front-runner`、`staging-runner` 和 `deploy-runner`。它的描述写着“local PC”，因为脚本是为 PC 写的：点击铅笔图标来修改它。

> **速查 — 第 8 步**
> - 🎫 **令牌**：管理员的个人访问令牌，权限范围 `api`
> - 🔐 **`applab` 上的 `.env`**：令牌和两个 S3 秘密密钥；然后 `ssh-keygen`
> - ▶️ **`python3 bootstrap.py`**：群组、4 个项目、12 个变量、1 个 runner 条目；然后手工加 3 个变量
> - 🏃 **`sudo gitlab-runner register`**，带上 `secrets/runner_token` 和 Docker 套接字

---

## 第 9 步 — 一台 VM 是怎么诞生的：Terraform、cloud-init、Ansible

`staging` 和 `prod` 都不由你创建。三个工具一个接一个地完成这件事，每次有作业要求时都是这样。这一步解释它们；除了最后那个命令块，你在这里什么都不用运行。

| 工具 | 它的问题 | 它为一台新 VM 做什么 |
| --- | --- | --- |
| **Terraform** | “必须存在什么？” | 在 vSphere 中克隆模板，规格和地址用 git 里写的 |
| **cloud-init** | “我是谁？”，只问一次，在第一次启动时 | 创建用户 `deploy` 并放上流水线的密钥，设置固定地址，关闭密码登录 |
| **Ansible** | “必须安装什么？” | Docker、这台 VM 自己的 MySQL、每晚一次的备份、监控代理 |

**Terraform** 把它创建过的东西记在 GitLab 里，这份记忆叫**状态**（📍 **deploy › Operate › Terraform states**）：`staging` 一份状态，每个实验室一份。每次运行时，它把描述和这份记忆对比，显示差异（**计划**），再把差异做出来（**apply**）。没有变化时，它什么都不做。会销毁 VM 的计划会被拒绝：数据库就在那台 VM 上。刚接触 Terraform？[Terraform 入门](TERRAFORM.zh.md)从零讲起，逐行阅读 `terraform/`（[速查表](TERRAFORM-CHEATSHEET.zh.md)）。

**cloud-init** 就是你不用安装 Ubuntu 的原因：克隆启动，读取 Terraform 交给它的文本，一两分钟内就可以用 SSH 登录了。这段文本里没有任何机密：只有密钥的**公开**那一半。

**Ansible** 随后以 `deploy` 身份登录，把这台 VM 准备到能放站点。每条流水线都可以再运行它一次：已经成立的任务不会改动任何东西。

这样创建的 VM 只接受一个用户和一把密钥，所以你要从 `applab` 登录它。**在 `applab` 上**，给这两台将来的 VM 各起一个名字：

```bash
cat >> ~/.ssh/config <<'EOF'
Host staging
    HostName 10.10.0.20
Host prod
    HostName 10.10.0.30
Host staging prod
    User deploy
    IdentityFile ~/devops-lab/secrets/lab_ssh_key
EOF
chmod 600 ~/.ssh/config
```

第 11 步之后，`ssh staging` 可以从 `applab` 上使用；第 12 步之后，`ssh prod` 也可以。

![顺序：先把位置建好，再让流水线把它们填满](../diagrams/cloud-02-order.zh.svg)

> **速查 — 第 9 步**
> - 🧬 **Terraform**：克隆模板；它的状态在 GitLab 中；会销毁 VM 的计划会被拒绝
> - 🌱 **cloud-init**：只在第一次启动时：用户 `deploy`、它的密钥、固定地址
> - 🤖 **Ansible**：Docker、MySQL、每晚的备份、代理；可以放心再运行
> - ✅ **记住**：从 PC 上，`ssh applab`；从 `applab` 上，`ssh staging` 和 `ssh prod`

---

## 第 10 步 — pfSense 成为网关：HAProxy 和一张证书

在你的 PC 上，作业 `gateway:apply` 写出 HAProxy 的配置。在这里，你在 pfSense 的页面里把同样的路由输入一次。用词和[网关指南](../local/GATEWAY.zh.md)中的一样：**前端**（frontend）负责接收，**后端**（backend）是请求要去的地方。

> 🧪 **尚未测试。** 截至 2026 年 12 月 22 日，这一步还没有在真实的 pfSense 上做过。页面和按钮的名称、条件 `not-acme` 以及续期，都来自 pfSense 的文档和这两个软件包的代码：你的版本显示的文字可能略有不同。如果页面不一样，以页面为准。

**安装两个软件包。** 📍 **System › Package Manager › Available Packages**：先对 `haproxy`，再对 `acme`，点 **Install**，然后点 **Confirm**，等安装结束。

**后端。** 📍 **Services › HAProxy › Backend › Add**，做四次：

| 名称 | 服务器（地址、端口） | 健康检查 |
| --- | --- | --- |
| `staging` | `front` `10.10.0.20` `3000` | HTTP，URI `/health` |
| `demo` | `front1` … `front4`，都是 `10.10.0.30`，端口 `3000`、`3001`、`3002`、`3003` | HTTP，URI `/health` |
| `grafana` | `ops` `10.10.0.10` `3000` | HTTP，URI `/api/health` |
| `acme` | `local` `127.0.0.1` `8189` | 无 |

生产环境运行它的 front 的两个副本，占四个端口中的两个，重新部署可能会让它们换端口。健康检查会找出有响应的那些；其他的显示为不可用，这是正常的。这就是[扩缩容指南](../local/SCALING.zh.md)里实验环境的“8 个位置”，只是这里是 4 个。

**证书。** Let's Encrypt 通过访问 `http://<name>/.well-known/acme-challenge/…` 来确认这个名称是你的。

1. 📍 **Services › Acme Certificates › Account keys › Add**：名称 `letsencrypt`，服务器 **Let's Encrypt Production**，点 **Generate New Account Key**，再点 **Register ACME Account Key**，Save。
2. 📍 **Services › Acme Certificates › Certificates › Add**：名称 `applab-sites`；域名列表中三个条目，`staging.example.com`、`demo.example.com` 和 `grafana.example.com`，方法 **Standalone HTTP server**，端口 `8189`；在动作列表中，添加 shell 命令 `/usr/local/etc/rc.d/haproxy.sh restart`。Save。先不要点 **Issue/Renew**。

**前端。** 一共两个，都在 📍 **Services › HAProxy › Frontend › Add** 中创建：

| 名称 | 监听 | 规则 |
| --- | --- | --- |
| `http` | WAN address，端口 `80`，类型 *http / https (offloading)* | 两行访问控制：`acme`，*Path starts with:* `/.well-known/acme-challenge/`；`not-acme`，内容相同，但勾选 **Not**。两个动作：`Use Backend` `acme`，条件 `acme`；`http-request redirect`，规则为 `scheme https code 301`，条件 `not-acme` |
| `https` | WAN address，端口 `443`，勾选 **SSL Offloading**，证书 `applab-sites` | 主机名匹配 `staging.example.com` → 后端 `staging`；主机名匹配 `demo.example.com` → 后端 `demo`；主机名匹配 `grafana.example.com` **并且**来源是别名 `office` → 后端 `grafana`；勾选 **Use "forwardfor" option** |

每条规则都是一行 **Access Control List**（一个名称和一个表达式），加上一行使用这个名称的 **Actions**。

⚠️ **重定向一定要带上条件 `not-acme`。** 不管页面上各行的顺序如何，HAProxy 都会先执行重定向，再选择后端。没有这个条件，Let's Encrypt 的访问也会被转到 HTTPS，永远到不了后端 `acme`：也就没有证书。

前端 `https` 需要证书，而证书还不存在：现在只创建 `http`，然后：

1. 📍 **Services › HAProxy › Settings**：勾选 **Enable HAProxy**，给 **Maximum connections** 设一个值（`1000`），给 **Internal stats port** 一个端口号（`2200`），Save，**Apply Changes**。
2. 📍 **Firewall › Rules › WAN › Add**：Pass，TCP，源 *any*，目标 **This firewall**，端口 `80`。为 `443` 端口再加一条同样的规则；如果站点只允许你们公司访问，就把第二条规则的源设为 `office`。
3. 📍 **Services › Acme Certificates › Certificates**：在 `applab-sites` 上点击 **Issue/Renew**。Let's Encrypt 访问 80 端口，HAProxy 把这次访问交给 8189 端口，证书随后出现在 📍 **System › Certificates** 中。
4. 创建前端 `https`，Save，**Apply Changes**。在 ACME 软件包的 **General settings** 中，勾选 **Cron Entry**，Save：pfSense 每天夜里检查证书，并自动续期，默认在有效期还剩三分之二时（90 天里还剩约 60 天）。

打开 `https://staging.example.com`：锁形图标是闭合的，页面显示 **503**。这是对的：入口已经准备好，只是后面还没有站点。📍 **Services › HAProxy › Stats** 显示 `staging`、`demo` 和 `grafana` 的服务器都是红色：两台 VM 还不存在，监控要到第 13 步才来。

**不用 Let's Encrypt？** 如果这些名称不是公开的，就在 📍 **System › Certificates** 中导入你们公司的证书，并在前端 `https` 中选用它；跳过后端 `acme` 和 ACME 的那些步骤。

> **速查 — 第 10 步**
> - 📦 **软件包**：`haproxy`、`acme`
> - 🎯 **后端**：`staging` → `10.10.0.20:3000` · `demo` → `10.10.0.30:3000` 到 `3003` · `grafana` → `10.10.0.10:3000`
> - 📜 **证书**：ACME，standalone 模式，端口 8189，通过前端 `http` 访问
> - 🚪 **前端**：`http`（80：ACME 的访问交给 `acme`，其余的重定向，`not-acme`）和 `https`（443：每个主机名一条规则）
> - ✅ **记住**：`503` 加上闭合的锁形图标，表示网关已经就绪，在等站点

---

## 第 11 步 — 填好 `deploy-cloud` 并推送：VM `staging` 诞生了

实验环境有两个 deploy 仓库。`repos/deploy` 在一个本地 Docker 上启动网关、存储和站点：它仍然是本地实验环境的仓库。`repos/deploy-cloud` 是为这种布局做的；在公司的 GitLab 上，它作为项目 `deploy` 推送。仓库 `back` 和 `front` 原样推送。

| 在仓库中 | 在 `deploy` 中 | 在 `deploy-cloud` 中 |
| --- | --- | --- |
| `site.env`（新增） | 地址写在好几个脚本里 | 一个文件，写着这次安装的每一个地址 |
| 服务器 | 一个表现得像服务器的容器 | 由 Terraform 在 vSphere 中克隆出来的 VM（`terraform/vm`） |
| 数据库 | 一个共用的 MySQL 容器 | 每台 VM 上一个 MySQL 容器（`compose/mysql`），每晚备份一次（`scripts/db-backup.sh`） |
| 网关 | 由作业 `gateway:apply` 搭建 | 已删除：pfSense 就是网关 |
| 预发布环境 | 在本地 Docker 上运行 `docker compose` | 同样的命令，通过 SSH 发给 VM `staging`（`DOCKER_HOST`） |
| 发布版本 | 一个由你写的文件 | 由作业 `release:record` 提出 |
| 监控 | 没有 | `compose/ops`，由作业 `ops:apply` 安装 |

**想先读一读这个仓库？** [deploy-cloud 仓库：逐个文件的导览](DEPLOY.zh.md)打开每一个文件夹和每一个脚本，说明每一行做什么。

**在 PC 上**，在 `devops-lab` 中。如果没有文件夹 `repos\deploy-cloud`，[补丁说明页](../../patches/README.md)会从 `deploy` 把它重新做出来。用你的编辑器打开 `repos\deploy-cloud` 中的两个文件：

| 文件 | 要写什么 |
| --- | --- |
| `site.env` | 每一行：你的镜像仓库（`gitlab.example.com:5050`）、第 6 步的七个 `VSPHERE_…` 名称和 `VSPHERE_FOLDER`、`staging.example.com`、`grafana.example.com`、端点、区域、预发布环境的存储桶，以及第 7 步的两个**访问密钥**。如果你用的是 `10.10.0.0/24`，网络那几行保持不变 |
| `clients/demo/instance.yml` | `host:` 填 demo 实验室的公网名称；`bucket:` 如果你给它的存储桶改过名，就填新名称 |

文件 `site.env` 里没有任何机密：访问密钥只是一个名字，就像登录名。机密从第 8 步起就在 GitLab 的变量里了。然后提交并推送，先推送 deploy 仓库。`deploy-cloud` 还没有远程仓库：公司的 GitLab 成为它的 `origin`。`back` 和 `front` 保留本地实验环境作为 `origin`，再多一个远程仓库 `ovh`：

```powershell
cd repos\deploy-cloud
git add -A
git commit -m "chore: the addresses of this installation"
git remote add origin https://gitlab.example.com/app-lab/deploy.git
git push -u origin --all
cd ..\back
git remote add ovh https://gitlab.example.com/app-lab/back.git
git push ovh --all
cd ..\front
git remote add ovh https://gitlab.example.com/app-lab/front.git
git push ovh --all
```

Git 会要求登录一次：你的 GitLab 用户名，并用第 8 步的**令牌**作为密码。

跟踪流水线（📍 **App Lab › *仓库* › Build › Pipelines**）：

| 流水线 | 它做什么 |
| --- | --- |
| `dev` 上的 `back`、`front` | `lint` → `test:unit` → `image:build` 把 `sha-<commit>` 推送到镜像仓库 → `image:scan` 查找已知的漏洞 → `staging:bump` 把这个标签写进 `staging.yml` |
| `main` 上的 `deploy` | `validate`（拒绝仍含有示例值的 `site.env`）→ `prepare` 等待两个镜像 → `infra:staging` → `deploy:staging` → `e2e:staging` |

头一批 `image:build` 作业的耗时可能超过 `prepare` 等待的十分钟。如果 `prepare` 变红并显示 `image … still missing`，就等两个 `image:build` 作业都变绿，然后在 `prepare` 上点击 **Retry**。

| 作业 | 它从 `applab` 上做什么 | 在哪里 |
| --- | --- | --- |
| `infra:staging` | Terraform 把模板克隆成 VM `app-staging`（`Plan: 1 to add`）；Ansible 等它就绪，然后安装 Docker、带数据库 `app_staging` 的 MySQL、每晚的备份和监控代理；然后验证预发布环境的 S3 密钥只能打开预发布环境的存储桶 | vSphere，然后 VM `staging`，然后 S3 存储 |
| `deploy:staging` | 拉取两个镜像，执行迁移，`docker compose up -d`，访问 `https://staging.example.com/versions` | VM `staging`，然后经过 pfSense |
| `e2e:staging` | 像用户一样访问站点：页面、一次上传、一次下载 | 经过 pfSense |

第一次 `infra:staging` 要花几分钟：一次克隆、一次首次启动、一批软件包。之后每次运行都发现一切就位，大约只要一分钟。

![作业如何从实验环境的 runner 到达每个位置](../diagrams/cloud-04-deploy-paths.zh.svg)

**在 `applab` 上**，`ssh staging` 现在有回应了。站点的两个容器已经在那里，旁边是这台 VM 的数据库和它的代理，`https://staging.example.com` 显示出站点：

```bash
ssh staging docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

```
NAMES                 STATUS                   PORTS
app-staging-front-1   Up 2 minutes (healthy)   0.0.0.0:3000->3000/tcp
app-staging-back-1    Up 2 minutes (healthy)   80/tcp
app-mysql-mysql-1     Up 6 minutes (healthy)   3306/tcp, 33060/tcp
app-agent-alloy-1     Up 6 minutes
```

> **速查 — 第 11 步**
> - ✏️ **两个文件**：`site.env`（每一行）和 `clients/demo/instance.yml`（`host:`）
> - ⬆️ **推送** `deploy-cloud`，然后 `back`，然后 `front`，推到 `https://gitlab.example.com/app-lab/…`
> - 🧬 **`infra:staging`**：Terraform 克隆 VM，Ansible 给它装上 Docker、MySQL、备份和代理
> - ✅ **记住**：你没有创建任何 VM，也没有启动任何容器：都是作业做的

---

## 第 12 步 — 生产环境：先有一个发布版本，再有 VM `app-demo` 和它的站点

**发布版本必须存在于新的镜像仓库中。** `releases/1.0.0.yml` 和 `1.1.0.yml` 写的是你 PC 上实验环境的 GitLab 构建的镜像；公司的镜像仓库里只有预发布环境现在运行的那一对。所以要给**这一对**起一个名字。在 `e2e:staging` 已经变绿的那条 `deploy` 流水线中（📍 **App Lab › deploy › Build › Pipelines › *#编号***，`release` 列），点击作业 **`release:record`**，然后 📍 **Run job with variables**：键 `RELEASE`，值 `1.2.0`。

这个作业会打开一个**合并请求**，添加文件 `releases/1.2.0.yml`，里面是那条流水线部署并测试过的两个标签。链接在日志里，在 `Merge request opened: …` 这一行，也就是倒数第二行。打开它，等 `validate` 变绿，然后点击 **Merge**。如果没带 `RELEASE` 就点击，这个作业会说明该怎么做，什么都不改，最后显示为橙色。

现在让实验室运行它。**在 PC 上**，在 `repos\deploy-cloud` 中：

```powershell
git checkout main
git pull
```

在 `clients/demo/instance.yml` 中设置 `release: 1.2.0`，然后通过一个合并请求提交它：

```powershell
git checkout -b demo-1.2.0
git commit -am "demo: release 1.2.0"
git push -u origin demo-1.2.0
```

打开 GitLab 打印出的链接，等 `validate` 变绿：**Merge** 按钮也在等它。合并。在 `main` 上启动的那条流水线中，点击 **`demo:lancer`** 上的 ▸（`prod` 列）。接下来三个作业会自动依次运行：

| 作业 | 它从 `applab` 上做什么 | 它的指南 |
| --- | --- | --- |
| `demo:infra` | Terraform 把模板克隆成 VM `app-demo`，地址是 `10.10.0.30`：第一次是 `Plan: 1 to add`；以后只要 VM 的设置不变，就是 `No changes` | [导览](DEPLOY.zh.md)，第 7 步 |
| `demo:socle` | Ansible 等这台 VM 就绪，然后安装 Docker、带数据库 `app_demo` 的 MySQL、每晚的备份和代理 | [导览](DEPLOY.zh.md)，第 8 步和第 9 步 |
| `demo:deployer` | Ansible 复制 Compose 文件，拉取发布版本，迁移数据库（先做一次备份），启动两个 front 和两个 back，然后访问 `https://demo.example.com/versions` | [导览](DEPLOY.zh.md)，第 13 步 |

在你的 PC 上，服务器是一个容器 `app-demo-vm`。在这里，它是一台真正的 VM，叫 `app-demo`，由 `demo:infra` 创建，就像在实验环境里由它创建那个容器一样。上面的站点名称不变，仍是 `app-prod-demo`。**在 `applab` 上**：

```bash
ssh prod sudo docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

```
NAMES                   STATUS                   PORTS
app-prod-demo-front-1   Up 1 minute (healthy)    0.0.0.0:3000->3000/tcp
app-prod-demo-front-2   Up 1 minute (healthy)    0.0.0.0:3001->3000/tcp
app-prod-demo-back-1    Up 1 minute (healthy)    80/tcp
app-prod-demo-back-2    Up 1 minute (healthy)    80/tcp
app-mysql-mysql-1       Up 4 minutes (healthy)   3306/tcp, 33060/tcp
app-agent-alloy-1       Up 4 minutes
```

打开 `https://demo.example.com`。在 pfSense 中，📍 **Services › HAProxy › Stats** 显示后端 `demo` 中有两台绿色的服务器和两台红色的：红色的是那两个空着的位置。

**先看再动。** 启动 `demo:lancer` 时带上变量 `PLAN_SEULEMENT=1`：`demo:infra` 会显示 Terraform 将要做什么，而什么都不会被应用。

⚠️ **然后要在一条新的流水线里应用**，不要在同一条流水线里再点 `demo:lancer`。GitLab 会重新运行这个按钮，但不会重新运行它后面的三个作业，因为它们已经通过了；而且 **Retry** 会保留变量 `PLAN_SEULEMENT=1`。所以：📍 **App Lab › deploy › Build › Pipelines › New pipeline**，分支 `main`，**New pipeline**，然后在那里点击 ▸ `demo:lancer`，不带变量。这条流水线会先用 `staging.yml` 里写的那一对重新运行预发布环境的作业：正常情况下，那里什么都不会变。

> **速查 — 第 12 步**
> - 🏷️ **新的镜像仓库，新的发布版本**：▸ `release:record`，带上 `RELEASE=1.2.0`，合并它的合并请求
> - ✏️ **然后**：在 `clients/demo/instance.yml` 中写 `release: 1.2.0`，一个合并请求，合并
> - ▶️ **然后**：▸ `demo:lancer` → `demo:infra`（VM）→ `demo:socle`（Docker、MySQL）→ `demo:deployer`
> - 👀 **先看一眼**：在 ▸ `demo:lancer` 上带 `PLAN_SEULEMENT=1`；然后用一条**新的流水线**来应用
> - ✅ **记住**：发布版本 1.0.0 和 1.1.0 写的是这个镜像仓库从未构建过的镜像：不要在这里部署它们

---

## 第 13 步 — 监控：`ops:apply` 和 Grafana

每台 VM 上已经运行着一个**代理**（是 Ansible 启动的）。它把两样东西推送给 `applab`：这台 VM 的数字（CPU、内存、磁盘）和它的容器的日志。现在还没有东西接收它们。在 `main` 上 `deploy` 的任意一条流水线中，在 `ops` 列，点击 ▸ **`ops:apply`**。

| 它在 `applab` 上安装 | 它的工作 |
| --- | --- |
| **Prometheus** | 保存代理推送来的数字，并且每分钟问一次每个站点是否有响应 |
| **Loki** | 保存代理推送来的日志 |
| **Alertmanager** | 接收 Prometheus 发出的告警 |
| **Grafana** | 把这一切显示出来：你唯一要打开的部分 |

这个作业还会根据 `site.env` 和 `clients/` 写出要监视的站点清单：新实验室在下一次 `ops:apply` 之后就会被监视，不用手工维护任何清单。

打开 `https://grafana.example.com`（从你的办公室：第 10 步已经把它对其他所有人关闭）。用户 `admin`，密码是第 8 步的变量 `GRAFANA_ADMIN_PASSWORD`。📍 **Dashboards › App Lab › App Lab: sites and VMs** 显示：

| 面板 | 怎么读 |
| --- | --- |
| Sites: do they answer over HTTPS? | 每个站点一个方块，绿色的 `UP` |
| Certificates: days left | 30 天以上是绿色。pfSense 在还剩约 60 天时就会续期：低于 30 天，说明续期没有成功（第 10 步） |
| CPU, memory, disk used, per VM | 每台 VM 一条线：`app-staging`、`app-demo`、`app-ops` |
| Last nightly backup of each database | `OK` 或 `FAILED`，每台 VM 一个；第一晚之前是空的 |
| Logs of the containers | 容器打印的每一行；用标签 `host` 过滤 |

**七个告警**（📍 **Alerting › Alert rules**）：

| 告警 | 什么时候发出 |
| --- | --- |
| `SiteDown` | 某个站点已经 2 分钟没有响应 |
| `CertificateExpiresSoon` | 某张证书剩下不到 14 天 |
| `HostSilent` | 某台 VM 已经 5 分钟什么都没发来（[自动扩缩容程序](AUTOSCALE-VMS.zh.md)移除的除外） |
| `DiskAlmostFull`、`MemoryAlmostFull` | 某块磁盘用了超过 85 %，或内存用了超过 90 %，持续 10 分钟 |
| `BackupFailed`、`BackupTooOld` | 最近一次每晚备份失败了，或者 36 小时内没有备份运行过 |

告警会显示在 Grafana 中，目前不会发到别的任何地方：没有人会被叫醒。要用电子邮件或聊天工具发送它，只需要 `compose/ops/alertmanager/alertmanager.yml` 中的一个配置块；它的密码或地址是机密，保存在 `applab` 上的一个文件里，不放进 git。

> **速查 — 第 13 步**
> - ▶️ **▸ `ops:apply`**：`applab` 上的 Prometheus、Loki、Alertmanager 和 Grafana
> - 📊 **`https://grafana.example.com`**：用户 `admin`；仪表盘 **App Lab: sites and VMs**
> - 🚨 **七个告警**：站点宕机、证书、沉默的 VM、磁盘、内存，备份有两个
> - ✅ **记住**：告警只是显示出来，不会发送：要得到通知，就加一个接收者

---

## 第 14 步 — 检查、日常使用，以及保证安全

**每个部件都在自己的位置上**：

| 实验环境的部件 | 在哪里看 | 你必须看到什么 |
| --- | --- | --- |
| `app-gateway` | pfSense，📍 **Services › HAProxy › Stats** | `staging`：1 台绿色的服务器 · `demo`：2 台绿色，2 台红色 · `grafana`：1 台绿色 |
| `app-staging` | 在 `applab` 上：`ssh staging docker ps` | `app-staging-front-1`、`app-staging-back-1`（healthy） |
| `app-demo-vm` | 📍 **vSphere › VMs and Templates** | VM `app-staging` 和 `app-demo`，已开机 |
| `app-prod-demo` | 在 `applab` 上：`ssh prod sudo docker ps` | 两个 front 和两个 back（healthy） |
| MySQL | 同样的两条命令 | 每台 VM 上的 `app-mysql-mysql-1`（healthy） |
| MinIO | Control Panel，Object Storage | 两个存储桶；上传之后有 `documents/…` |

**在 PC 上**：

| 地址 | 必须显示 |
| --- | --- |
| https://gitlab.example.com | 群组 App Lab、绿色的流水线 |
| https://staging.example.com | 预发布环境，版本与 `staging.yml` 一致 |
| https://demo.example.com | demo 实验室，版本与你的发布版本一致 |
| https://staging.example.com/documents | 上传能成功：对应的那一行在 MySQL 中，文件在存储桶中 |
| https://grafana.example.com | 仪表盘，每个站点都是 `UP` |

再从外面看一眼：**在 PC 上**，`Test-NetConnection 203.0.113.4 -Port 3000` 必须**失败**（`TcpTestSucceeded : False`）。公网地址上只有 pfSense 自己的端口有响应：80 和 443 对所有人开放，8443 和 2210 只对你的办公室开放。

**东西在哪里**，和实验环境的其他指南相比：

| 指南写的是 | 在这里 |
| --- | --- |
| http://localhost:8929 、`localhost:5050` | https://gitlab.example.com 、`gitlab.example.com:5050` |
| https://staging.localhost 、https://demo.localhost | https://staging.example.com 、https://demo.example.com |
| http://localhost:8404 ，网关的状态页 | pfSense，📍 **Services › HAProxy › Stats** |
| PC 上的 `docker …` | 在 `applab` 上：`ssh staging docker …`、`ssh prod sudo docker …` |
| `python status.py` | 在 `applab` 上，在 `~/devops-lab` 中：`python3 status.py` |
| `docker exec applab-mysql …` | 在 VM 上：`sudo docker exec -it app-mysql-mysql-1 sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot'` |
| `docker exec applab-minio mc …` | Control Panel，或任何一个 S3 客户端 |
| 一个新实验室（[deploy 仓库](../local/DEPLOY.zh.md)，第 8 步） | 还要：给它的 VM 一个地址、一个存储桶和一个 S3 用户、把它的访问密钥写进 `site.env`、在 pfSense 中加一条路由，然后 ▸ `ops:apply` |

**没有搬过来的。** `autoscale.py` 和 `loadtest.py` 要和实验环境自己的网关容器及其状态页通信：它们没有被改造。VM 的自动扩缩容是另一个程序，有[自己的指南](AUTOSCALE-VMS.zh.md)。开发环境的那组容器（[开发环境](../local/DEV.zh.md)）留在你的 PC 上，和一个本地的实验环境在一起。

**哪些有备份，哪些没有**：

| 部件 | 由谁保存 | 你要做的 |
| --- | --- | --- |
| 数据库 | 每台 VM：每晚 02:30 在 `/srv/app-mysql/backups/daily/` 中做一份转储（保留 7 份），每次迁移之前在 `…/pre-migrate/` 中再做一份（保留 5 份） | ⚠️ 它们和数据库**在同一台 VM 上**：把它们复制到别处，并试着恢复一次 |
| 文件 | Object Storage | 如果被删除的文件必须能找回来，就在存储桶上开启版本控制 |
| 密钥 | 只有一份，在 `applab` 上的 `~/devops-lab/.env` 和 `secrets/` 中 | 在你们公司的密码管理器中再存一份 |
| pfSense | 没有 | 📍 **Diagnostics › Backup & Restore**：每次修改后下载配置 |
| `applab` | 没有：runner 和监控可以重新安装 | 做有风险的修改之前做一个 vSphere 快照，之后删除 |
| `staging`、`prod` | Terraform 可以重新克隆它们，但是**空的** | 在最后一份备份放到别处之前，绝不接受会替换 VM 的计划（`PROD_REPLACE_VM=1`） |

**要恢复一个数据库**，就用一份转储，在它的 VM 上操作（以 `deploy` 身份，从 `applab` 登录：`ssh prod`）：

```bash
sudo ls -1t /srv/app-mysql/backups/daily/ | head -3
sudo sh -c 'gzip -dc /srv/app-mysql/backups/daily/<file>.sql.gz | docker exec -i app-mysql-mysql-1 sh -c "MYSQL_PWD=\$MYSQL_ROOT_PASSWORD mysql -uroot \$MYSQL_DATABASE"'
```

**会过期的东西。** 第 8 步的令牌：当 `python3 status.py` 返回 `HTTP 401`，或者 `git push` 又来问你时，创建一个新令牌。证书：由 pfSense 的 cron 续期，并由告警 `CertificateExpiresSoon` 盯着。

**一位同事**会得到群组 **App Lab** 中的一个 GitLab 账户（📍 **App Lab › Manage › Members**），这足够推送和跟踪流水线。至于 SSH，把他们办公室的地址加入别名 `office`，把他们的密钥加到 `applab` 上。

> **速查 — 第 14 步**
> - 📋 **检查**：pfSense 的状态页、从 `applab` 上执行 `ssh staging docker ps` 和 `ssh prod sudo docker ps`、Grafana
> - 💾 **替你备份的**：每个数据库，每晚，在它自己的 VM 上 · **由你备份的**：一份放在别处的副本、pfSense、密钥
> - ⏳ **会过期**：搭建用的令牌、证书
> - ✅ **记住**：VM 现在装着它的数据库：重建它就会把它清空

---

## 第 15 步 — 一页看完整个安装过程

**顺序**

1. vSphere 指南已经完成：GitLab 走 HTTPS 并带有镜像仓库。三个名称的 DNS 记录已经申请（第 2 步）。
2. VM `pfsense`：WAN `203.0.113.4`，LAN `10.10.0.1`，页面在 8443 端口，SSH 入口 2210（第 3 步）。
3. VM `applab` 在私有网络上，你的密钥，更新；模板 `ubuntu-24.04-cloud`（第 4 步）。
4. `applab`：Docker、GitLab Runner、实验环境的文件、API 地址（第 5 步）。
5. 一个给 Terraform 用的 vSphere 用户，vCenter 放行 pfSense 的地址，七个名称（第 6 步）。
6. 两个 S3 用户、两个存储桶、两个策略；端点和区域（第 7 步）。
7. `.env`、`ssh-keygen`、`python3 bootstrap.py`、手工加三个变量、`applab` 上的用户 `deploy`、`sudo gitlab-runner register`（第 8 步）。
8. 在 `applab` 上：`~/.ssh/config` 中的名称 `staging` 和 `prod`（第 9 步）。
9. pfSense：后端、证书、前端、80 和 443 端口的 WAN 规则（第 10 步）。
10. `deploy-cloud`：`site.env`、`git push`：流水线创建 VM `staging` 并部署 `app-staging`（第 11 步）。
11. ▸ `release:record`，带上 `RELEASE=1.2.0`，`release: 1.2.0`，▸ `demo:lancer`：VM `prod` 和 `app-prod-demo`（第 12 步）。
12. ▸ `ops:apply`：监控，在 `https://grafana.example.com`（第 13 步）。

**你会反复用到的命令**

| 我想…… | 在哪里 | 命令 |
| --- | --- | --- |
| 在一台 VM 上开一个 shell | PC，然后 `applab` | `ssh applab`，然后 `ssh staging` 或 `ssh prod` |
| 跟踪流水线 | `applab` | `cd ~/devops-lab && python3 status.py --wait` |
| 查看预发布环境的容器 | `applab` | `ssh staging docker ps` |
| 查看生产环境的容器 | `applab` | `ssh prod sudo docker ps` |
| 阅读某个站点的日志 | `applab`，或 Grafana | `ssh staging docker logs --tail 50 app-staging-back-1` |
| 查看哪些服务器有响应 | pfSense | 📍 **Services › HAProxy › Stats** |
| 查看某个数据库的备份 | `applab` | `ssh prod sudo ls -lh /srv/app-mysql/backups/daily/` |
| 现在就做一次备份 | `applab` | `ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily` |
| 查看 runner | `applab` | `sudo gitlab-runner list` |
| 清理旧镜像 | `applab` | `docker image prune -af --filter "until=168h"`；在另外两台上，在 `ssh staging` 或 `ssh prod sudo` 后面执行同样的命令 |

> **速查 — OVHcloud 上实验环境站点的三条规则**
> - 🚪 **一个入口**：pfSense；每台 VM 都在它后面，在一个私有网络上
> - 🧩 **每个部件一个位置**：每个环境一台 VM，带着自己的数据库；文件在一个存储里；作业和监控在它们自己的一台 VM 上
> - ✅ **记住**：你搭建网关和一台 VM；其余的由流水线创建，每次都是同一种做法

---

## 扩缩容：副本数由谁决定

由你决定：`clients/demo/instance.yml` 里的 `replicas` 说明 `demo:deployer` 启动多少个 front 副本和 back 副本，没有任何东西会自动改变它。
在唯一一台 VM `prod` 上增加副本，它们共享这台 VM 的 CPU 和内存；要更多处理能力，就要更多 VM。
[在 vSphere 上扩容：一个站点用更多 VM](SCALE-VMS.zh.md) 让生产环境在同一个 pfSense 后端后面拥有三台 VM，
使用 `vms`、`min_vms`、`max_vms` 和 `vm_ips` 这几个键。然后，[在 vSphere 上自动扩缩容](AUTOSCALE-VMS.zh.md) 让一条定时流水线
随负载改变 VM 的数量，只对写了 `autoscale: on` 的实验室生效。两者都已写好，尚未在真实的 vSphere 上运行过。

---

## 术语

| 术语 | 含义 |
| --- | --- |
| pfSense | 一个免费的防火墙系统：它过滤进来和出去的流量，在这里还运行 HAProxy |
| WAN / LAN | pfSense 的两侧：互联网（公网地址）和你的私有网络 |
| NAT、端口转发（port forward） | 在途中改写地址：VM 出去时 pfSense 把它们藏起来，并把一个公网端口引到一台 VM |
| 别名（alias） | pfSense 中一组地址的名字，这里是 `office`，在规则中使用 |
| 前端 / 后端（frontend / backend） | 在 HAProxy 中：接待访问者的部分 / 他们的请求被送去的地方 |
| 健康检查（health check） | HAProxy 每隔几秒向每台服务器发送的一个请求；没通过的服务器不会接到访问者 |
| ACME、Let's Encrypt | 一个协议和一个免费的证书颁发机构，用来签发和续期 HTTPS 证书 |
| vCenter | vSphere Client 背后的服务器：Terraform 向它下命令 |
| 模板、克隆（template、clone） | 一台留作模型、从不启动的 VM；它的一份副本，会成为一台真正的 VM |
| 云镜像、cloud-init | 一块已经装好系统的磁盘；它里面的那个程序，在第一次启动时把 VM 配置好 |
| 状态、计划、apply | Terraform 对它创建过的东西的记忆；它将要改动什么；把改动做出来 |
| S3 用户、访问密钥、秘密密钥 | 存储的一个身份：访问密钥是它的名字，秘密密钥是它的密码 |
| `site.env` | `deploy-cloud` 中的文件，写着这次安装的每一个地址 |
| `DOCKER_HOST` | 一个设置，让 `docker` 命令去和另一台机器的 Docker 通信，这里是通过 SSH |
| Docker 套接字 | 文件 `/var/run/docker.sock`：谁能写入它，谁就能向 Docker 下命令 |
| 代理（agent） | 每台 VM 上的一个小程序，把这台 VM 的数字和日志发给监控 |
| Prometheus、Loki、Grafana | 它们分别保存数字、保存日志、把两者显示出来 |
| 告警（alert） | 一条针对数字的规则变成了真：某个站点宕机、某块磁盘快满了 |

---

## 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| pfSense 的页面打不开 | 还没有针对你的地址的 WAN 规则，或者端口改过了 | 控制台，**8) Shell**：`easyrule pass wan tcp <office IP> 203.0.113.4 8443`（在第 3 步的修改之前是 443） |
| `applab` 上不了网 | VM 里的网关或 DNS 写错了，或者网卡不在私有端口组上 | 网关和 DNS 都是 `10.10.0.1`；vSphere › Edit Settings › Network adapter |
| `ssh applab`：`Connection timed out` | 你的地址不在别名 `office` 中，或者缺少端口转发 | 📍 Firewall › Aliases、Firewall › NAT › Port Forward（第 3 步） |
| `bootstrap.py`：`URLError … refused` | 脚本还在调用 `127.0.0.1:8929` | 第 5 步的 `sed` |
| `bootstrap.py`：`HTTP 401` 或 `403` | 令牌错误或已过期，或者它属于一个不是管理员的账户 | 创建一个权限范围为 `api` 的新令牌（第 8 步） |
| `bootstrap.py` 停在 `MINIO_ROOT_PASSWORD` 上 | GitLab 拒绝长度不足 8 个字符的 masked 变量 | 保留第 8 步的值：`not-used-on-ovhcloud` |
| 从 `applab` 用 `curl` 访问 GitLab 超时 | GitLab 的防火墙没有对 pfSense 的地址开放 | 第 5 步的两行 `ufw allow from 203.0.113.4` |
| `validate` 失败：`an example value is left` | `site.env` 或 `instance.yml` 中还留着 `example.com`、`xxxxxxxx` 或 `replace-with` | 填好第 11 步的两个文件 |
| `prepare` 失败：`image … still missing after 600s` | 第一次 `image:build` 很慢 | 等两个 `image:build` 作业都完成，然后对 `prepare` 点 **Retry** |
| 某个作业立刻失败：`variable VSPHERE_USER missing` | 第 8 步的三个变量没有添加，或者 `main` 是受保护的，而它们没有勾选 **Protected** | 📍 deploy › Settings › CI/CD › Variables |
| `infra:staging`：Terraform 在 `pcc-…` 上超时 | vCenter 不接受 pfSense 的地址 | 第 6 步，**Security** |
| `infra:staging`：`… not found`，消息里带着一个名称 | `site.env` 中某一行 `VSPHERE_…` 和 vSphere 里的不是一字不差 | 第 6 步的那张表 |
| `infra:staging`：`Cannot complete login` | `VSPHERE_USER`（要用完整名称）或 `VSPHERE_PASSWORD` 错了 | GitLab 中的那两个变量 |
| VM 已经存在，但 Ansible 等了 5 分钟后在 SSH 上失败 | cloud-init 没有运行：模板在转换之前被启动过一次，或者缺少它的 vApp 属性 | 删除这台 VM 和模板；重新部署云镜像（第 4 步）；然后在 `main` 上开一条新的流水线 |
| `infra:staging`：预发布环境的密钥在自己的存储桶上得到 `403` | `site.env` 中的访问密钥和 GitLab 中的秘密密钥属于两个不同的用户，或者策略写的是另一个存储桶 | 第 7 步；`STAGING_S3_ACCESS_KEY` 在 `site.env` 中，`STAGING_S3_SECRET` 在 GitLab 中 |
| `deploy:staging` 在 `4/4 check` 处失败，容器是 healthy | pfSense 没有这个名称的路由，缺少 DNS 记录，或者证书还没签发 | 第 10 步；从 `applab` 上执行 `curl -I https://staging.example.com` |
| 某个作业拒绝执行：`This plan destroys or replaces the VM` | 改了一个在运行中的 VM 上不能改的值（它的名称、它的模板） | 把这个值改回去；或者先把数据库保存到别处，再在 `main` 上开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 `demo:lancer` |
| `release:record` 以橙色结束，什么都没做 | 点击它时没有带变量 `RELEASE` | **Run job with variables**：`RELEASE` = `1.2.0` |
| `demo:deployer` 在拉取时失败：`manifest unknown` | 发布版本写的是公司镜像仓库从未构建过的镜像 | 用预发布环境的那一对创建一个发布版本（第 12 步） |
| `https://demo.example.com` 返回 `503` | 后端 `demo` 中没有一台服务器通过健康检查 | pfSense 的状态页；`ssh prod sudo docker ps`；后端中的端口 `3000` 到 `3003` |
| `ops:apply` 在 SSH 连接 `10.10.0.10` 时失败 | `applab` 上缺少用户 `deploy` | 第 8 步的最后一个命令块 |
| Grafana 能打开，但 VM 的面板是空的 | 代理访问不到 `applab` 的 9090 和 3100 端口（`applab` 上有防火墙） | 在 `applab` 上执行 `sudo ufw status`；允许 `10.10.0.0/24` 访问这两个端口 |
| 在 ACME 页面中 **Issue/Renew** 失败 | 缺少某条 DNS 记录，WAN 上的 80 端口没开，或者前端 `http` 没有把验证请求交给后端 `acme`：常见原因是重定向没有带条件 `not-acme` | `nslookup staging.example.com`；80 端口的 WAN 规则；前端 `http` 的两条规则（第 10 步） |

---

## 在真实项目中

这种布局照着一个真实的生产仓库来做：服务器由 Terraform 创建，每台服务器上有一个数据库和它的备份，发布版本有记录，还有监控。公司要加上的主要是**备用，以及实验环境可以不要的东西**。

| 本指南中 | 在 OVHcloud 上的真实项目中 | 为什么 |
| --- | --- | --- |
| 备份留在 VM 上 | 每份转储都加密并复制到一个存储桶，并且演练恢复 | 丢了一台 VM，不能连它的备份一起丢 |
| 存储桶和 S3 用户是在 Control Panel 中创建的 | Terraform 的 `ovh` provider 创建它们，连同 DNS 记录 | 一切都是同一条规则：在 git 中描述，由流水线创建 |
| 告警显示在 Grafana 中 | Alertmanager 用电子邮件或聊天工具把它们发出去，并有人值班 | 你比访问者先知道出了问题 |
| pfSense 是在它的页面里配置的 | 它的配置被保存并纳入版本管理；通常是两台 pfSense 组成一对，或者用 OVHcloud 的 Load Balancer | 只有一个网关时，它一停，所有站点都停 |
| `applab` 上的一个 runner 包办一切 | 预发布环境用预发布环境 VM 上的一个 runner，生产环境用一个受保护的 runner | 别的分支的作业永远到不了生产环境 |
| 预发布环境和生产环境共用一个网络 | 各有一个网络，各有自己的网关 | 预发布环境永远访问不到生产环境的机器 |
| 生产环境一台 VM，每个服务在上面有两个副本 | 每个站点多台 VM，放在网关的后端里 | 一台 VM 可以停机或更新，而站点不用关闭 |
| 实验环境的 runner 提供给整个 GitLab | 一个只属于 App Lab 的群组 runner | 别的项目的作业永远拿不到 Docker 套接字 |
| 新实验室一开始是空的 | 由一个作业载入它的数据：一套空数据，或者从旧系统迁移过来 | 真实的客户是带着自己的历史来的 |

你练习过的那些思路不会变：镜像只构建一次并用标签固定，发布版本文件永不改动，Terraform 管存在什么，Ansible 管上面运行什么，每个环境一个数据库和一个存储桶并各有自己的用户，以及在生产环境变更之前由一个人来点击。

![本指南省掉、真实项目会加上的部分](../diagrams/cloud-05-real-project.zh.svg)
