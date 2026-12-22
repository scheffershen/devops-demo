# VMware vSphere 上的公司 GitLab

[English](GITLAB-VSPHERE.md) · **中文** · 返回[教程](../local/TUTORIAL.zh.md)

实验环境在你的 PC 上用两个容器运行 GitLab 和它的 runner（[实验环境的引擎](../local/COMPOSE.zh.md)）。公司则把它们运行在自己的服务器上，整个团队都能访问，每晚备份。本指南在 **VMware vSphere** 上一步一步搭建这样一套环境：它可以由服务商托管，也可以由你们自己的 IT 团队运行，你在上面创建虚拟机（VM），就像这些服务器是你自己的一样。最后，你会有两台 VM（一台给 GitLab，一台给它的 runner）、一条能运行的流水线、每晚的备份，以及一份在让团队进来之前要检查的清单。你不需要任何 vSphere 基础，只需要实验环境里用过的那点 Linux：终端、`ssh`、一个文本编辑器。如果*数据存储*、*端口组*这样的词对你来说还很陌生，先读 [VMware vSphere 入门](VSPHERE.zh.md)。

| 你搭建的 | 它是什么 | 在哪里 |
| --- | --- | --- |
| VM `gitlab` | GitLab 本身：git、网页、CI/CD、镜像仓库、它的数据库 | Ubuntu Server 24.04，GitLab Linux 软件包 |
| VM `runner` | 运行流水线作业的机器，每个作业都在一个全新的容器里 | Ubuntu Server 24.04、Docker、GitLab Runner |
| 一个 DNS 名称 | `gitlab.example.com`，每个人输入的地址 | 你们公司的 DNS |
| 一张证书 | 网页、`git` 和镜像仓库的 HTTPS | Let's Encrypt，或你们公司的证书 |
| 备份 | 每晚一份所有东西的副本，存放在 VM 之外 | `gitlab-backup`，加上两个密钥文件 |

![你要搭建的：vSphere 上的两台 VM，以及谁访问它们](../diagrams/vs-01-what-you-build.zh.svg)

**怎么读这份指南。** 沿着箭头看移动的圆点。在 HTTPS 图中，上下两行分别展示两种可选的证书获取方式。流程图使用教程的配色（黄色：你和团队，灰色：GitLab 和 runner，蓝色：vSphere 和网络，绿色：被保存的东西，红色：危险）。实验环境无法展示你的 vSphere，所以本指南没有截图：一条 **📍 路径** 写出每个页面和菜单，和屏幕上显示的一致。除非步骤另有说明，命令都在 VM 上、以一个有 `sudo` 权限的用户运行。每一步都以一个**速查**框结束；第 17 步把它们汇总在一页上。

**每一页都会用到的词。** 从一开始就把它们换成你自己的：

| 本指南中 | 你的 | 示例 |
| --- | --- | --- |
| `gitlab.example.com` | GitLab 的地址 | `gitlab.mycompany.com` |
| `203.0.113.0/28` | 分配给你的公网 IP 块 | 来自你的服务商或网络团队 |
| `203.0.113.2`、`203.0.113.3` | 两台 VM 的地址，从这个块中选取 | |
| `203.0.113.14` | 这个块的网关 | 从块本身读取（第 7 步） |
| `admin` | 你在 VM 上的 Linux 用户 | |

---

## 第 1 步 — 从实验环境到公司 GitLab

思路和实验环境是一样的。变的是**谁**在用它，所以一切“在我的 PC 上没问题”的东西，都必须变得可靠、私有、可恢复。

| | 实验环境 | 公司 GitLab |
| --- | --- | --- |
| GitLab 在哪里运行 | 一个容器，`gitlab/gitlab-ce`，在 `compose.yml` 中 | 一台自己的 VM，使用 **Linux 软件包**（即“Omnibus”） |
| 它的地址 | http://localhost:8929 ，只有这台 PC | https://gitlab.example.com ，给整个团队 |
| HTTPS | 没有：`localhost` 是受信任的 | 一张真正的证书，必须有 |
| runner | 一个使用你 PC 上 Docker 的容器 | 一台自己的 VM：作业会运行代码，绝不放在 GitLab 旁边 |
| 账户 | `root`，没有别人 | 每人一个账户，双因素登录，不开放公开注册 |
| 备份 | 没有：`docker compose down -v` 一下就没了 | 每晚一次，复制到 VM 之外，恢复经过测试 |
| 升级 | 改一行，`up -d` | 有计划地进行，先做快照，沿着 GitLab 的升级路径 |

为什么用 Linux 软件包，而不是实验环境的容器？两者都能用。对于单台服务器，GitLab 首先给出文档的就是软件包，它用 `apt` 升级，新手也不必在一台绝不能丢失 Docker 卷的服务器上学习 Docker 卷。runner 则相反，它是围绕 Docker 构建的：每个作业都得到一个全新的容器。

> **速查 — 第 1 步**
> - 🏢 **两台 VM**：`gitlab`（Linux 软件包）和 `runner`（Docker + GitLab Runner）
> - 🔒 **新的职责**：HTTPS、真实账户、备份、有计划的升级
> - ✅ **记住**：绝不在 GitLab 的 VM 上运行作业：作业会运行被推送上来的任何代码

---

## 第 2 步 — 计划：规格、名称、地址

在点击任何东西之前，先把计划写下来。一个小团队（最多约 50 人）这样开始就很好：

| VM | vCPU | 内存 | 磁盘 | 网络 |
| --- | --- | --- | --- | --- |
| `gitlab` | 4 | 8 GB（16 GB 更宽裕） | 50 GB 给系统，**另加** 200 GB 给数据（`/var/opt/gitlab`） | 一个公网地址，`203.0.113.2` |
| `runner` | 4 | 8 GB | 100 GB（作业的镜像和缓存） | 一个公网地址，`203.0.113.3` |

这些是起点，不是规则：GitLab 发布了自己的[硬件要求](https://docs.gitlab.com/install/requirements/)，vSphere 也允许你以后再加 CPU、内存或磁盘。**单独的数据盘**是唯一一个事后很难改的选择：有了它，数据可以增长、被备份、被迁移，而不用碰系统。

| 名称 | 指向 | 谁使用 |
| --- | --- | --- |
| `gitlab.example.com` | `203.0.113.2` | 团队的浏览器、`git clone`、`docker login gitlab.example.com:5050`、runner |

现在就向你的 DNS 管理员申请这条记录：它需要时间传播，而第 10 步需要它。

![搭建顺序：从计划到第一条流水线](../diagrams/vs-02-install-order.zh.svg)

> **速查 — 第 2 步**
> - 📏 **gitlab**：4 vCPU，8–16 GB，一块 50 GB 系统盘 + 一块 200 GB 数据盘
> - 📏 **runner**：4 vCPU，8 GB，100 GB
> - 🌐 **DNS**：`gitlab.example.com` → GitLab VM 的地址，今天就申请
> - ✅ **记住**：数据盘是要最先做对的选择

---

## 第 3 步 — 进入 vSphere

vSphere 在浏览器中访问。运行它的人（托管服务商，或者你们的 IT 团队）会给你它的地址和一个用户。

1. 拿到 **vSphere 地址**（形如 `https://vcenter.example.com/ui`）和一个**你自己的用户**：每人一个，绝不共用，只给所需的权限。托管的 vSphere 在服务商的控制台中创建用户；自己的 vSphere 在 📍 **Administration › Single Sign On › Users and Groups** 中创建。
2. 访问常常**按 IP 地址限制**。让人授权你办公室（或你的 VPN）的公网地址：在服务商的控制台中，或在 vCenter 前面的防火墙中。没有这一步，vSphere 页面根本打不开。
3. 打开 vSphere 地址，用你的用户登录。

你看到的是 **vSphere Client**。左边有四个视图：**Hosts and Clusters**、**VMs and Templates**、**Storage**、**Networking**。每个视图里都有你的数据中心，以及它的集群、主机、数据存储（datastore，即磁盘）和网络。

> **速查 — 第 3 步**
> - 🔑 **地址和用户**：来自你的服务商或 IT 团队；每人一个用户
> - 🛡️ **允许的地址**：授权你办公室或 VPN 的 IP，否则页面打不开
> - ✅ **记住**：每人一个 vSphere 用户，只给所需的权限

---

## 第 4 步 — 把 Ubuntu ISO 放到数据存储上

新 VM 从一个 ISO 镜像安装，vSphere 从数据存储中读取它。

1. 从 [ubuntu.com/download/server](https://ubuntu.com/download/server) 下载 **Ubuntu Server 24.04 LTS**（`live-server-amd64.iso` 文件），并用页面给出的 SHA-256 校验它。
2. 在 vSphere 中：📍 **Storage › 你的数据存储 › Files**。创建一个文件夹 `iso`，打开它，点击 **Upload Files** 并选择 ISO。需要几分钟。

> **速查 — 第 4 步**
> - 💿 **ISO**：Ubuntu Server 24.04 LTS，校验和已核对
> - 📁 **上传**：Storage › 数据存储 › Files › `iso/` › Upload Files
> - ✅ **记住**：选 LTS 版本：五年的安全更新

---

## 第 5 步 — 创建 GitLab VM

📍 **Hosts and Clusters › 右键单击你的集群 › New Virtual Machine**。向导共有八页：

| 页 | 选择 |
| --- | --- |
| 1 Select a creation type | **Create a new virtual machine** |
| 2 Select a name and folder | `gitlab`；一个你自己的文件夹，例如 `devops` |
| 3 Select a compute resource | 你的集群 |
| 4 Select storage | 你的数据存储 |
| 5 Select compatibility | 提供的最新版本 |
| 6 Select a guest OS | Linux，**Ubuntu Linux (64-bit)** |
| 7 Customize hardware | 见下文 |
| 8 Ready to complete | 检查，然后点 **Finish** |

在第 7 页：

| 设置 | 值 |
| --- | --- |
| CPU | 4 |
| Memory | 8 GB（或 16） |
| New Hard disk | 50 GB，**Thin Provision** |
| Add New Device › Hard Disk | 200 GB，Thin Provision：数据盘 |
| New Network | **VMNetwork**，勾选 **Connect At Power On** |
| New CD/DVD Drive | **Datastore ISO File** › `iso/ubuntu-24.04…-live-server-amd64.iso`，勾选 **Connect At Power On** |

**VMNetwork** 在本指南中指承载你的公网 IP 块的端口组：VM 只有在它上面才能得到公网地址。你那里的名称可能不同，问分配给你地址块的人。*Thin provision*（精简置备）表示磁盘在数据存储上只占用真正写入的空间。

> **速查 — 第 5 步**
> - 🖥️ **新 VM**：4 vCPU，8 GB，50 GB + 200 GB 精简置备，客户机系统 Ubuntu Linux (64-bit)
> - 🌐 **网络**：VMNetwork，开机时连接
> - 💿 **CD/DVD**：数据存储上的 ISO，开机时连接
> - ✅ **记住**：没有 VMNetwork，就没有公网地址

---

## 第 6 步 — 安装 Ubuntu Server

选中 VM，点 **Power On**，然后点 **Launch Web Console**。安装程序在控制台中运行；用方向键和 Tab 移动，用 Enter 确认。

| 屏幕 | 选择 |
| --- | --- |
| 语言、键盘 | 你自己的 |
| 安装类型 | **Ubuntu Server**（不是 minimized） |
| 网络 | 网卡（`ens192`）› **Edit IPv4** › **Manual**：见下文 |
| 代理、镜像源 | 保持默认 |
| 存储 | **Use an entire disk**：选 **50 GB** 那块，使用 LVM。不要动 200 GB 那块 |
| 个人资料 | 你的名字，服务器名 `gitlab`，用户 `admin`，一个强密码 |
| Ubuntu Pro | 暂时跳过 |
| SSH | 勾选 **Install OpenSSH server**；如果你的公钥在 GitHub 或 Launchpad 上，就导入它 |
| 推荐的 snap 包 | 一个都不选 |

手动 IPv4 设置，取自你的 IP 块（第 7 步说明每个值从哪里来）：

| 字段 | 值 |
| --- | --- |
| Subnet | `203.0.113.0/28` |
| Address | `203.0.113.2` |
| Gateway | `203.0.113.14` |
| Name servers | 你们公司的 DNS，或你的服务商的 DNS |

最后点 **Reboot Now**。当控制台提示时，移除 ISO：📍 **VM › Edit Settings › CD/DVD drive 1 › Client Device**，然后按 Enter。先在控制台里登录一次，然后从你的 PC：

```bash
ssh admin@203.0.113.2
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

`open-vm-tools` 让 vSphere 能看到 VM 的地址并干净地关闭它，它随 Ubuntu Server 一起安装：重启之后，vSphere 会在 VM 的 **Summary** 中显示地址。

> **速查 — 第 6 步**
> - 🧭 **安装程序**：Ubuntu Server，手动 IPv4，只用 50 GB 那块盘，OpenSSH server
> - 🔁 **之后**：移除 ISO，`ssh admin@…`，`apt full-upgrade`，重启
> - ✅ **记住**：200 GB 那块盘在第 8 步准备，不由安装程序处理

---

## 第 7 步 — 公网地址：用哪一个，以及网络如何得知

公网 IP 块并不是每个地址你都能用：**其中一些地址是保留的**，留给路由器、网关和广播地址。具体是哪些取决于这个块，所以不要猜：分配给你地址块的人（你的服务商，常在它的控制台或它自己的 vSphere 插件里；或者你们的网络团队）会列出空闲的地址和网关。给 VM 选空闲的地址，网关也从那里读取。

然后在 VM 上让路由器得知这个地址已被使用：

```bash
ip -brief address                     # the adapter (ens192) and its address
sudo apt install -y iputils-arping
sudo arping -c 4 -I ens192 203.0.113.14   # the gateway answers: the address is announced
ping -c 3 1.1.1.1                     # the internet answers
```

如果没有任何响应：在 📍 **VM › Edit Settings** 中，网卡必须在 **VMNetwork** 上，并且是 **Connected**。在其他端口组（一个 VLAN、`LocalPortGroup`）上的 VM 没有公网路由。

当 `getent hosts gitlab.example.com`（在 VM 或你的 PC 上）显示 `203.0.113.2` 时，DNS 记录就生效了。

> **速查 — 第 7 步**
> - 🔎 **空闲地址和网关**：来自分配给你地址块的人
> - 📣 **宣告它**：`sudo arping -c 4 -I ens192 <gateway>`
> - ✅ **记住**：没有响应？网卡不在 VMNetwork 上，或者没有连接

---

## 第 8 步 — 数据盘和防火墙

GitLab 把所有东西（仓库、数据库、镜像仓库、上传的文件、备份）都放在 **`/var/opt/gitlab`** 中。在安装 GitLab **之前**，把 200 GB 的磁盘挂载到那里：

```bash
lsblk                                  # the empty 200 GB disk, usually sdb
sudo mkfs.ext4 -L gitlab-data /dev/sdb
sudo mkdir -p /var/opt/gitlab
echo 'LABEL=gitlab-data /var/opt/gitlab ext4 defaults 0 2' | sudo tee -a /etc/fstab
sudo mount -a
df -h /var/opt/gitlab                  # 196G, mounted
```

然后只放行三个端口：SSH、HTTP（用于证书和到 HTTPS 的重定向）和 HTTPS，再加上镜像仓库的端口：

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 5050/tcp
sudo ufw enable
sudo ufw status
```

只给公司用的 GitLab 不应该响应整个互联网。**以后**，等 GitLab 和它的 runner 都能工作了（第 13 步），把 443 和 5050 端口收窄到三类地址：办公室的、VPN 的，**还有 runner 的**（`203.0.113.3`）。runner 也要调用 GitLab：少了它的地址，所有作业都会停下来。先添加新规则，再删除宽松的规则：

```bash
for ip in <office IP> <VPN IP> 203.0.113.3; do
  sudo ufw allow from $ip to any port 443 proto tcp
  sudo ufw allow from $ip to any port 5050 proto tcp
done
sudo ufw delete allow 80/tcp
sudo ufw delete allow 443/tcp
sudo ufw delete allow 5050/tcp
```

⚠️ **先换证书。** Let's Encrypt 续期时要从互联网上做一次检查，而这些规则会把它挡在外面：几周之后证书就会过期。收窄之前，先装好你们公司的证书（第 10 步，私有 VM 的做法）。如果继续使用 Let's Encrypt，就让 80 和 443 端口对所有人开放。

这时 runner 也必须信任你们公司的证书颁发机构。把颁发机构的证书文件复制到 runner 的 VM 上，然后在那里运行：

```bash
sudo cp company-ca.crt /usr/local/share/ca-certificates/
sudo update-ca-certificates
sudo systemctl restart docker gitlab-runner
```

`OpenSSH` 规则保留：SSH 由密钥保护（第 16 步）。或者把 VM 放到公司的 VPN 或防火墙后面，完全不用公网地址（见“在真实项目中”）。

> **速查 — 第 8 步**
> - 💾 **数据盘**：`mkfs.ext4 -L gitlab-data`、`/etc/fstab`，在安装 GitLab 之前挂载到 `/var/opt/gitlab`
> - 🧱 **防火墙**：`ufw` 放行 22、80、443、5050，其他一概不放行
> - ✅ **记住**：以后把 443 和 5050 收窄到办公室、VPN **和 runner** 的地址，并使用公司证书

---

## 第 9 步 — 安装 GitLab

GitLab 发布了自己的 `apt` 软件源。添加它，然后在安装的同时一次性设置好地址：

```bash
sudo apt install -y curl ca-certificates tzdata perl
curl -fsSL https://packages.gitlab.com/install/repositories/gitlab/gitlab-ee/script.deb.sh | sudo bash
sudo EXTERNAL_URL="https://gitlab.example.com" apt install -y gitlab-ee
sudo apt-mark hold gitlab-ee
```

- **`gitlab-ee`**，即企业版（Enterprise Edition），没有许可证也能运行，功能和 `gitlab-ce` 的免费功能完全相同，以后可以直接变成付费版本，无需重装。GitLab 推荐它；如果你们公司更喜欢 `gitlab-ce`，它的用法也完全一样。
- **`EXTERNAL_URL`** 是 GitLab 在它的链接中给出的地址。以 `https://` 开头时，它还会让 GitLab 为这个名称申请一张 Let's Encrypt 证书（第 10 步）。
- **`apt-mark hold`** 阻止 `apt upgrade` 自行把 GitLab 升级到新版本：GitLab 必须沿着它的升级路径、在你选定的日子升级（第 15 步）。

安装需要几分钟，以 `gitlab Reconfigured!` 结束。检查一切都在运行：

```bash
sudo gitlab-ctl status                 # every service: run
```

> **速查 — 第 9 步**
> - 📦 **软件源**：`packages.gitlab.com` 的脚本，然后 `EXTERNAL_URL="https://…" apt install gitlab-ee`
> - 📌 **锁定**：`apt-mark hold gitlab-ee`：只在有意时才升级
> - 🔎 **检查**：`sudo gitlab-ctl status`
> - ✅ **记住**：设置在 `/etc/gitlab/gitlab.rb` 中；每次修改之后运行 `sudo gitlab-ctl reconfigure`

---

## 第 10 步 — HTTPS

有两种方式，取决于谁能访问到 VM。

**VM 可以从互联网通过 80 端口访问**（第 8 步）：什么都不用做。使用 `https://` 地址时，安装过程已经向 Let's Encrypt 申请了证书，GitLab 会自己续期。如果安装时 DNS 还没准备好，先修好它，然后再运行一次 `sudo gitlab-ctl reconfigure`。

**VM 是私有的**（只有你的 VPN 能访问到它）：Let's Encrypt 无法验证它。请使用你们公司为名称 `gitlab.example.com` 签发的证书：

```bash
sudo mkdir -p /etc/gitlab/ssl && sudo chmod 755 /etc/gitlab/ssl
sudo cp gitlab.example.com.crt gitlab.example.com.key /etc/gitlab/ssl/
```

然后在 `/etc/gitlab/gitlab.rb` 中（`sudo nano /etc/gitlab/gitlab.rb`）：

```ruby
external_url 'https://gitlab.example.com'
letsencrypt['enable'] = false
```

镜像仓库使用同一个名称和 5050 端口，也使用同一张证书。无论哪种情况，一行就能开启它：

```ruby
registry_external_url 'https://gitlab.example.com:5050'
```

```bash
sudo gitlab-ctl reconfigure
```

打开 https://gitlab.example.com ：锁形图标是闭合的，并显示登录页面。

![HTTPS：获取证书的两种方式](../diagrams/vs-03-https.zh.svg)

> **速查 — 第 10 步**
> - 🌍 **公网 VM**：`EXTERNAL_URL` 中的 `https://` = Let's Encrypt，只要 80 和 443 端口保持开放，就由 GitLab 续期
> - 🏢 **私有 VM**：公司证书放在 `/etc/gitlab/ssl/`，`letsencrypt['enable'] = false`
> - 📦 **镜像仓库**：`registry_external_url 'https://gitlab.example.com:5050'`
> - ✅ **记住**：每次修改 `gitlab.rb` 都需要 `sudo gitlab-ctl reconfigure`

---

## 第 11 步 — 第一次登录，以及公司的设置

安装过程为 `root` 生成了一个随机密码：

```bash
sudo cat /etc/gitlab/initial_root_password
```

这个文件**在 24 小时后被删除**。以 `root` 登录，然后立即：

1. **修改 root 的密码**：📍 你的头像 › **Edit profile** › **Password**。把它保存在公司的密码管理器中。
2. **关闭公开注册**：📍 **Admin › Settings › General › New user account restrictions**，取消勾选 **Allow new user accounts**，然后点 **Save changes**。马上就做：这个站点是公开的。（旧版本中叫 **Sign-up restrictions** 和 **Sign-up enabled**。）在你这样做之前，GitLab 会一直显示一条警告横幅。
3. **要求双因素登录**：📍 **Admin › Settings › General › Sign-in restrictions**，勾选 **Enforce two-factor authentication**。
4. **创建你自己的账户**（📍 **Admin › Users › New user**），把它设为管理员，从此以后用它代替 `root`。每位同事都有自己的账户。
5. **创建你们公司的群组**及其项目，就像实验环境中 `bootstrap.py` 所做的那样（[搭建 GitLab](../local/BOOTSTRAP.zh.md)）。

为了让 GitLab 能发送邮件（注册确认、密码重置、失败的流水线），在 `gitlab.rb` 中给它配置你们公司的 SMTP 服务器（`gitlab_rails['smtp_enable'] = true` 以及 GitLab 文档中的 `smtp_*` 各行），然后执行 reconfigure。

> **速查 — 第 11 步**
> - 🔑 **初始密码**：`/etc/gitlab/initial_root_password`，24 小时后消失
> - 🚫 **关闭注册**，🔐 **强制 2FA**，👤 **每人一个账户**
> - ✉️ **邮件**：在 `gitlab.rb` 中配置你的 SMTP 服务器
> - ✅ **记住**：`root` 只在紧急情况下使用

---

## 第 12 步 — runner 的 VM

按第 5 到 7 步创建第二台 VM，使用 runner 的规格（4 vCPU，8 GB，一块 100 GB 磁盘）、名称 `runner` 和地址 `203.0.113.3`。更快的办法：在安装 GitLab 之前，📍 **右键单击 `gitlab` › Clone › Clone to Template**，然后 **New VM from This Template**。克隆出来的 VM 需要自己的名称和地址：`sudo hostnamectl set-hostname runner`，并在 `/etc/netplan/50-cloud-init.yaml` 中修改地址，然后 `sudo netplan apply`。

在 runner 的 VM 上，从 Docker 自己的软件源安装 **Docker**：

```bash
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin
sudo docker run --rm hello-world
```

然后从 GitLab 的软件源安装 **GitLab Runner**：

```bash
curl -fsSL https://packages.gitlab.com/install/repositories/runner/gitlab-runner/script.deb.sh | sudo bash
sudo apt install -y gitlab-runner
gitlab-runner --version
```

让 runner 的版本贴近 GitLab 的版本，和实验环境中一样（[实验环境的引擎](../local/COMPOSE.zh.md)，第 5 步）。runner 不需要任何入站端口：是它调用 GitLab，而不是反过来，所以它的防火墙只放行 SSH（`sudo ufw allow OpenSSH && sudo ufw enable`）。

> **速查 — 第 12 步**
> - 🖥️ **runner VM**：4 vCPU，8 GB，100 GB，VMNetwork，自己的地址
> - 🐳 **Docker**：来自 `download.docker.com`，用 `hello-world` 检查
> - 🏃 **GitLab Runner**：来自 `packages.gitlab.com`，版本贴近 GitLab 的版本
> - ✅ **记住**：runner 调用 GitLab；它不需要开放任何端口

---

## 第 13 步 — 注册 runner

runner 由两半组成，和实验环境中一样（[搭建 GitLab](../local/BOOTSTRAP.zh.md)，第 10 步）：GitLab 中的一个条目，以及用这个条目的令牌注册的 runner 程序。

1. 在 GitLab 中：📍 **Admin › CI/CD › Runners › Create instance runner**。给它加上标签（例如 `docker`），决定它是否可以 **Run untagged jobs**（运行没有标签的作业），然后点 **Create runner**。GitLab 会显示一个以 `glrt-` 开头的令牌，只显示一次。
2. 在 runner 的 VM 上：

```bash
sudo gitlab-runner register --url https://gitlab.example.com --token glrt-…
```

它会问四个问题：URL（按 Enter 保留它）、一个名称（`runner`）、**executor**：`docker`，以及默认镜像：`alpine:3.20`。回到 GitLab，runner 显示一个绿点：**online**（在线）。

设置在 `/etc/gitlab-runner/config.toml` 中。有两行值得修改：

```toml
concurrent = 4          # how many jobs at once; about one per vCPU
[[runners]]
  [runners.docker]
    privileged = false  # keep false unless a job really needs Docker-in-Docker
```

修改之后运行 `sudo gitlab-runner restart`。为了在作业中构建镜像，实验环境把 Docker 套接字交给作业；在共享的 runner 上，最好使用既不需要套接字、也不需要 `privileged` 的构建工具（例如 rootless 模式的 BuildKit 或 Kaniko），因为谁掌握了套接字，谁就控制了整台 VM。

![runner 的两半：GitLab 中的条目和 VM 上的程序](../diagrams/vs-04-runner.zh.svg)

> **速查 — 第 13 步**
> - 🧩 **条目**：Admin › CI/CD › Runners › Create instance runner → 令牌 `glrt-…`，只显示一次
> - 🔗 **注册**：`sudo gitlab-runner register --url https://gitlab.example.com --token glrt-…`，executor `docker`
> - ⚙️ **config.toml**：`concurrent`、`privileged = false`
> - ✅ **记住**：在全公司共享的 runner 上，绝不把 Docker 套接字交给作业

---

## 第 14 步 — 证明它能用：第一条流水线

创建一个项目 `hello`，在其中创建文件 `.gitlab-ci.yml`：

```yaml
hello:
  tags: [docker]
  script:
    - echo "Hello from $CI_RUNNER_DESCRIPTION"
    - cat /etc/os-release | head -2
```

在网页编辑器中提交它。📍 **hello › Build › Pipelines**：流水线在一分钟内变绿，作业日志显示 runner 的名称和 Alpine 镜像。然后从你的 PC：

```bash
git clone https://gitlab.example.com/<group>/hello.git
docker login gitlab.example.com:5050
```

两者都会要求你的 GitLab 登录信息（开启双因素登录后，用个人访问令牌作为密码）。当克隆、流水线和镜像仓库登录都能正常工作时，这台服务器就可以承载真正的项目了。

> **速查 — 第 14 步**
> - 🧪 **测试作业**：`tags: [docker]`，两个 `echo`，一分钟内变绿
> - 🔁 **从你的 PC**：`git clone https://…`，`docker login gitlab.example.com:5050`
> - ✅ **记住**：开启 2FA 后，git 和 docker 要用个人访问令牌，而不是你的密码

---

## 第 15 步 — 备份和升级

**备份**是实验环境从来没有的东西。GitLab 用一条命令就能做出备份：

```bash
sudo gitlab-backup create
ls /var/opt/gitlab/backups              # <timestamp>_gitlab_backup.tar
```

它包含仓库、数据库、上传的文件和镜像仓库。它**不**包含恢复时需要的两个文件：**`/etc/gitlab/gitlab-secrets.json`**（没有它，所有 CI/CD 变量和双因素设置都无法读取）和 **`/etc/gitlab/gitlab.rb`**。把它们单独复制出来，并且和备份分开保存。

用 `sudo crontab -e` 设置为每晚执行：

```cron
0 2 * * * /opt/gitlab/bin/gitlab-backup create CRON=1
```

然后把备份复制**到 VM 之外**：和 VM 一起消失的备份不算备份。GitLab 可以自己把它们上传到一个 S3 存储桶（`gitlab.rb` 中的 `gitlab_rails['backup_upload_connection']`），例如一个兼容 S3 的对象存储的存储桶；保留一周的备份（`gitlab_rails['backup_keep_time'] = 604800`）。整台 VM 的备份（Veeam，或你的服务商提供的备份）是很好的第二层保护，但不能替代 `gitlab-backup`。

在需要它之前，先在一台临时 VM 上**测试一次恢复**：安装**相同**的 GitLab 版本，放回 `gitlab-secrets.json` 和 `gitlab.rb`，然后运行 `sudo gitlab-backup restore BACKUP=<timestamp>`。

**升级**要遵循 GitLab 的**升级路径**：从某些版本出发，你必须在一个中间版本停一下。[升级路径工具](https://gitlab-com.gitlab.io/support/toolbox/upgrade-path/)列出了这些停靠点。对每一个停靠点：

1. 做一个 **vSphere 快照**：📍 **右键单击 `gitlab` › Snapshots › Take Snapshot**。
2. `sudo gitlab-backup create`。
3. `sudo apt-mark unhold gitlab-ee && sudo apt install -y gitlab-ee=<version> && sudo apt-mark hold gitlab-ee`。
4. 检查 `sudo gitlab-ctl status`、一次登录、一条流水线。然后**删除快照**：留下的快照会不断增长、拖慢 VM，而且它不是备份。

在 GitLab 之后，用同样的方式升级 runner（`apt install gitlab-runner=<version>`）。

![备份：保留什么，放在哪里](../diagrams/vs-05-backups.zh.svg)

> **速查 — 第 15 步**
> - 💾 **每晚**：`gitlab-backup create CRON=1`，复制到 VM 之外，保留一周
> - 🗝️ **分开保存**：`gitlab-secrets.json` 和 `gitlab.rb`，绝不放在备份里
> - ⬆️ **升级**：升级路径、快照、备份、`apt install gitlab-ee=<version>`、删除快照
> - ✅ **记住**：从未测试过的恢复只是一种希望，不是备份

---

## 第 16 步 — 让团队进来之前

| 检查项 | 怎么做 |
| --- | --- |
| 公开注册已关闭 | Admin › Settings › General › New user account restrictions：没有勾选 **Allow new user accounts** |
| 已强制双因素登录 | Admin › Settings › General › Sign-in restrictions |
| 没有人日常使用 `root` | 每个人都有账户；`root` 的密码在密码管理器中 |
| 只有公司能访问 GitLab | `ufw` 限制为办公室、VPN **和 runner** 的地址，并使用公司证书（第 8 步），或者完全没有公网地址 |
| SSH 登录 VM 只接受密钥 | 文件 `00-keys-only.conf`，两台 VM 上都要有（见下文） |
| 操作系统自动更新 | Ubuntu 默认开启 `unattended-upgrades`；GitLab 保持锁定（第 9 步） |
| 昨晚运行过一次备份，并且在 VM 之外 | 存储桶里有今天的文件 |
| 恢复已测试 | 第 15 步，在一台临时 VM 上 |
| vSphere 访问按人分配 | 每人一个 vSphere 用户，只有办公室/VPN 的 IP 能访问 vCenter |

**两台 VM 都只允许用密钥登录 SSH。** 先确认你的密钥不用密码就能登录 VM。然后，在 VM 上：

```bash
echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/00-keys-only.conf
sudo systemctl restart ssh
sudo sshd -T | grep -i '^passwordauthentication'    # passwordauthentication no
```

不要为此修改 `/etc/ssh/sshd_config`：Ubuntu 的安装程序可能在 `sshd_config.d/` 中留下一个写着 `yes` 的文件。那里的文件最先被读取，按文件名的顺序，并且以第一个值为准：所以文件名以 `00` 开头。在第二个 `ssh` 登录成功之前，不要关闭这个窗口。

> **速查 — 第 16 步**
> - ✅ **九项检查**：注册、2FA、不用 root、谁能访问、SSH 密钥、系统更新、备份、恢复、vSphere 用户
> - ✅ **记住**：在第一位同事登录之前完成它们，而不是之后

---

## 第 17 步 — 一页看完整个搭建过程

**顺序**

1. 计划：规格、从 IP 块中选两个地址、申请 DNS 记录（第 2 步）。
2. vSphere：授权你的 IP，把 Ubuntu ISO 放到数据存储上（第 3、4 步）。
3. VM `gitlab`：VMNetwork，50 + 200 GB，Ubuntu，手动 IPv4，`arping`（第 5 到 7 步）。
4. 数据盘挂载到 `/var/opt/gitlab`，`ufw`（第 8 步）。
5. `EXTERNAL_URL="https://gitlab.example.com" apt install gitlab-ee`，`apt-mark hold`（第 9 步）。
6. HTTPS 和镜像仓库（第 10 步）。
7. root 密码、关闭注册、2FA、账户、SMTP（第 11 步）。
8. VM `runner`：Docker、GitLab Runner，用 `glrt-…` 注册（第 12、13 步）。
9. 一条绿色的流水线、一次克隆、一次镜像仓库登录（第 14 步）。
10. 每晚备份到 VM 之外，恢复已测试（第 15 步），以及第 16 步的各项检查。

**你会反复用到的命令**

| 我想…… | 在哪台 | 命令 |
| --- | --- | --- |
| 查看 GitLab 的服务 | gitlab | `sudo gitlab-ctl status` |
| 应用 `gitlab.rb` 的修改 | gitlab | `sudo gitlab-ctl reconfigure` |
| 阅读 GitLab 的日志 | gitlab | `sudo gitlab-ctl tail`（单个服务：`sudo gitlab-ctl tail nginx`） |
| 检查整个安装 | gitlab | `sudo gitlab-rake gitlab:check SANITIZE=true` |
| 立即备份 | gitlab | `sudo gitlab-backup create` |
| 查看 runner | runner | `sudo gitlab-runner status` · `sudo gitlab-runner list` |
| 阅读 runner 的日志 | runner | `sudo journalctl -u gitlab-runner -f` |
| 清理旧的作业镜像 | runner | `sudo docker system prune -af --filter "until=168h"` |

> **速查 — 公司 GitLab 的三条规则**
> - 🔒 **默认私有**：只有公司能访问，每个人都有账户，所有人开启 2FA
> - 💾 **可恢复**：每晚备份到 VM 之外，两个密钥文件分开保存，恢复经过测试
> - ✅ **记住**：作业在 runner 的 VM 上运行，绝不在 GitLab 的 VM 上；升级遵循升级路径

---

## 术语

| 术语 | 含义 |
| --- | --- |
| 托管的 vSphere | 一套你自己的 vSphere，运行在服务商替你运营的服务器上 |
| vSphere / vSphere Client | VMware 的虚拟机平台 / 它的网页，你在那里创建和管理 VM |
| 数据存储（datastore） | vSphere 中存放 VM 磁盘和 ISO 文件的存储空间 |
| VMNetwork | 本指南中把你的公网 IP 块送到 VM 的端口组 |
| IP 块 | 从服务商租用或公司自有的一段公网地址（例如一个 /28，16 个地址）；其中一些是保留的 |
| 精简置备（thin provision） | 只占用真正写入空间的虚拟磁盘 |
| 快照（snapshot） | VM 的一个冻结状态，在修改失败后可以回到它；不是备份 |
| Linux 软件包（Omnibus） | 把所有组件（Web 服务器、数据库、Redis……）打包在一个 `apt` 软件包中的 GitLab |
| `gitlab.rb` / `reconfigure` | GitLab 的设置文件 / 应用它的命令 |
| Runner、executor | 运行作业的程序 / 它运行作业的方式（`docker`：每个作业一个全新的容器） |
| 升级路径（upgrade path） | 要升级到更新的版本，GitLab 必须按顺序经过的那些版本 |

---

## 每个初学者都会犯的错误

| 你看到的现象 | 原因 | 怎么办 |
| --- | --- | --- |
| vSphere 页面打不开 | 你的 IP 没有被授权 | 让人把它加入 vCenter 允许的地址（服务商的控制台，或前面的防火墙） |
| VM 没有网络 | 网卡不在 VMNetwork 上，或者没有连接 | VM › Edit Settings › Network adapter：VMNetwork，Connected |
| VM 的地址没有任何响应 | 用了块中的保留地址，或者网关错了 | 从地址块的清单中选一个空闲地址和网关；`arping` 网关 |
| 安装程序抹掉了数据盘 | Use an entire disk 选中了 200 GB 那块盘 | 在安装程序中选 50 GB 那块；另一块在第 8 步准备 |
| `reconfigure` 在 Let's Encrypt 这一步失败 | DNS 还没生效，或者 80 端口关闭 | `getent hosts gitlab.example.com`、`ufw allow 80/tcp`，然后再次 `reconfigure` |
| `initial_root_password` 不见了 | 24 小时已经过去 | `sudo gitlab-rake "gitlab:password:reset[root]"` |
| `git clone` 拒绝你的密码 | 开启了双因素登录 | 用个人访问令牌作为密码 |
| runner 一直离线 | URL 或令牌错误，或者 runner 的 VM 无法通过 443 访问 GitLab | `sudo gitlab-runner verify`；在 runner 上执行 `curl -I https://gitlab.example.com` |
| 作业一直处于 `pending` | 没有 runner 拥有作业的标签 | 给 runner 加上这个标签，或者允许没有标签的作业 |
| GitLab 很慢，VM 在使用交换空间 | 内存不够 | vSphere：关机，Edit Settings › Memory：16 GB，开机 |
| 升级因迁移错误而失败 | 跳过了升级路径中的某个停靠点 | 恢复快照，按升级路径工具操作 |
| 恢复时提示缺少密钥 | 没有保存 `gitlab-secrets.json` | 从第一天起，就把它和备份分开保存 |

---

## 在真实项目中

本指南把两台 VM 都放在公网地址上，因为这是通往一个能用的 GitLab 的最短路径。公司通常会再进一步：VM 位于一个**私有网络**上（vSphere 的一个 VLAN，通过专线或 VPN 与办公室相连），面向互联网的只有防火墙或反向代理，如果确实有东西需要面向互联网的话。随着团队壮大，会增加更多 runner，通常每类作业一台（构建、在受保护的 runner 上部署到生产环境），正是实验环境在一台机器上分配的那四个标签。大型团队会按照 GitLab 的参考架构，把 GitLab 本身拆分到几台 VM 上（数据库、存放仓库的 Gitaly、Web 部分）。本指南的步骤仍然是基础：固定的版本、单独磁盘上的数据、HTTPS、带双因素登录的账户、存放在别处的每晚备份，以及沿着升级路径进行的升级。
