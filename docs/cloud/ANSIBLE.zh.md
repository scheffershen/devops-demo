# Ansible 入门：从零到实验环境的虚拟机

[English](ANSIBLE.md) · **中文** · 速查表：[ANSIBLE-CHEATSHEET.zh.md](ANSIBLE-CHEATSHEET.zh.md) · 先读这篇：[Terraform 入门](TERRAFORM.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

Terraform 创建的实验环境虚拟机是空的：一个 Ubuntu，只有一个用户 `deploy`，别的什么都没有（[Terraform 入门](TERRAFORM.zh.md)）。
接着一个作业运行 **Ansible**。它通过 SSH 登录虚拟机，安装 Docker，启动虚拟机自己的 MySQL 并设置每晚备份，启动监控代理，之后再
部署站点的每一个发布版本。没有人在这些虚拟机上手动安装任何东西。本页从零讲解 Ansible。你会学到它是什么、用来做什么、怎样自己写
一个 playbook，以及每一行的意思。然后你会逐行阅读 `repos/deploy-cloud/ansible/` 里真实的 playbook，正是它们准备了实验环境的虚拟机，
并把站点部署到上面。

跟着做第 1 步到第 9 步，你不需要任何 Ansible 知识，也不需要虚拟机：你在自己的电脑上练习，用的 playbook 只在一个文件夹里写几个
文件，别的什么都不做。第 10 步到第 13 步阅读实验环境的文件；在编辑器里打开文件夹 `repos\deploy-cloud\ansible`，把它放在本页旁边。

| 步骤 | 你学到 | 你要做的 |
| --- | --- | --- |
| 1 | Ansible 是什么、用来做什么，以及它在 vSphere 上的哪里运行 | 阅读 |
| 2 | Ansible 的十二个词 | 阅读 |
| 3 | 怎样在电脑上装好 Ansible | Docker，或 WSL / Linux |
| 4 | playbook 怎么写，逐行讲解 | 写你的第一个 playbook |
| 5 | 怎样运行它：检查、运行、再运行一次 | 运行它 |
| 6 | 怎样读懂一次运行，以及它的错误 | 故意把它弄坏 |
| 7 | 幂等：为什么第二次运行什么都不改 | 找出一个说谎的任务 |
| 8 | 变量、facts、模板、循环、条件、机密 | 加六个任务 |
| 9 | 清单、SSH 和 `become`：连接真实的机器 | 阅读 |
| 10 | 实验环境的 `socle.yml`，逐行讲解 | 阅读 |
| 11 | 实验环境的 `tasks/` 和 `templates/`，逐行讲解 | 阅读 |
| 12 | 实验环境的 `deployer.yml` 和 `ops.yml`，逐行讲解 | 阅读 |
| 13 | 流水线作业怎样运行 Ansible | 阅读 |
| 14 | 每个初学者都会犯的错误 | 留着以后查 |
| 15 | 一页看完全部内容 | [速查表](ANSIBLE-CHEATSHEET.zh.md) |

**怎样阅读本页。** 图是会动的：小圆点沿着箭头移动，一遍遍重演整个过程。每张图的底部都说明了颜色的含义。名为**行**的表格
指向编辑器里显示的行号。每个命令块都说明在哪里运行。每一步结尾都有一个**速查**框；第 15 步和[速查表页面](ANSIBLE-CHEATSHEET.zh.md)
把它们汇总在一起。

**测试过什么。** 第 4 步到第 8 步都真实运行过，使用第 3 步的 Docker 镜像里的 ansible-core 2.17：本页的每一段输出都来自那些运行。
实验环境的三个 playbook 在同一个镜像里通过了 `ansible-playbook --syntax-check`。它们没有在 vSphere 上的虚拟机上运行过
（见[把实验环境的站点装到 vSphere](CLOUD.zh.md)）。

---

## 第 1 步 — Ansible 是什么，用来做什么

**没有 Ansible 时**，一台新服务器就是通过 SSH 敲进去的一串命令：`sudo apt install docker.io`，建一个文件夹，复制一个文件，把密码
写进一个设置文件，启动一个容器。下个月有人要准备第二台*一模一样*的服务器，却发现那串命令有一半已经过时了。没人能审查敲进去的
东西，也没人说得清一台服务器是否还和那串命令一致。

**有了 Ansible**，你在一个叫 **playbook** 的文本文件里写下**机器应该处于的状态**：“软件包 `docker.io` 已安装”、“文件夹
`/opt/app` 存在，属于 `deploy`，权限 `0750`”、“MySQL 容器已启动”。Ansible 通过 SSH 登录机器，逐行检查，**只改还不成立的部分**。
和 Terraform 一样，这就是**基础设施即代码**：playbook 放在 git 里，对服务器的一次修改就是一次提交，在它发生之前就有人能读到。

![一张图看懂 Ansible：你描述机器应有的状态，它通过 SSH 让机器达到](../diagrams/ans-01-idea.zh.svg)

四个想法构成了 Ansible：

| 想法 | 用大白话说 | 它带给你什么 |
| --- | --- | --- |
| **无代理** | 机器上除了 Python 什么都不用装，而 Ubuntu 本来就有 Python；Ansible 通过普通的 SSH 和它们对话 | Terraform 刚创建的虚拟机可以立刻被准备好 |
| **声明式任务** | 大多数任务描述一个状态（`state: present`），而不是一条命令 | 同一个 playbook 既适用于新虚拟机，也适用于旧虚拟机 |
| **幂等** | 对已经正确的机器再运行一次，什么都不改，并显示 `changed=0` | 流水线可以在每次推送时安全地运行它 |
| **按顺序，从上到下** | 任务按你写的顺序一个接一个运行 | 易读：playbook 读起来就像一张检查清单 |

**Terraform 还是 Ansible？** 它们回答两个不同的问题，实验环境两个都用，一个接着一个
（[把实验环境的站点装到 vSphere](CLOUD.zh.md)）：

| | Terraform | Ansible |
| --- | --- | --- |
| 它的问题 | “哪些机器必须存在？” | “每台机器里面必须有什么？” |
| 它和谁对话 | 一个 API：vCenter | 每台机器，通过 SSH |
| 它记住什么 | 一个**状态**文件，保存在 GitLab 里 | 什么都不记：每次运行都去看机器 |
| 它的文件 | `.tf`，HCL 语言 | `.yml` playbook，YAML 语言 |
| 在实验环境里 | 克隆虚拟机 `app-staging` 或 `app-demo` | `socle.yml` 安装 Docker、MySQL、备份、代理；`deployer.yml` 部署一个发布版本 |

**Ansible 是一个程序，不是服务器。** 和 Terraform 一样，它是一个命令行程序：`ansible-playbook` 启动、完成工作、打印总结，然后
退出。它不会在任何机器上一直运行。

**在 vSphere 上，Ansible 在哪里运行：在 `applab` 上，而且只在作业期间。** 它**没有**安装在任何一台虚拟机上。需要它的作业使用镜像
`hashicorp/terraform:1.9`，并在作业开始时把 Ansible 加进去（`apk add ansible-core`）。`applab` 上的实验环境 runner 启动这个容器；
容器里的 Ansible **通过 SSH** 登录它要准备的虚拟机。

| vSphere 上的虚拟机 | 有 Ansible 吗？ | 它在一次 Ansible 运行中的角色 |
| --- | --- | --- |
| `applab`（`10.10.0.10`） | **有，只在作业期间**，在一个之后会被删除的容器里 | 运行 `ansible-playbook`；以 `deploy` 身份通过 SSH 登录各台虚拟机 |
| `app-staging`、`app-demo` | 没有 | 接收 SSH；Ansible 把每个任务发到那里，用 `sudo` 运行 |
| `applab`，用于 `ops:apply` | （同一个容器） | 监控虚拟机就是 `applab` 自己：作业登录它自己所在的虚拟机 |
| 公司的 GitLab | 没有 | 保存 playbook（git）和机密（CI/CD 变量） |
| `pfsense` | 没有 | 不在 SSH 的路径上（`applab` 和虚拟机在同一个私有网络 `10.10.0.0/24`）；`deployer.yml` 的最后一项检查像访客一样经过它 |

> **速查 — 第 1 步**
> - 📜 **Ansible：** 你在 playbook 里描述机器的状态；它通过 SSH 让机器达到
> - 🔁 **幂等：** 对正确的机器再运行一次 = `changed=0`
> - 🧩 **分工：** Terraform 创建虚拟机；cloud-init 给它命名；Ansible 往里面装东西
> - 🖥️ **是程序，不是服务器：** 在 vSphere 上，它在 `applab` 上、作业的容器里运行，只在作业期间

---

## 第 2 步 — Ansible 的十二个词

| 词 | 意思 | 实验环境里的例子 |
| --- | --- | --- |
| **control node（控制节点）** | 运行 Ansible 的机器 | `applab` 上的作业容器 |
| **managed node（受管节点，host）** | Ansible 准备的机器 | `app-staging`、`app-demo` |
| **inventory（清单）** | 受管节点的列表：名称、地址、用户、密钥 | `inventory.ini`，一行，由作业写入 |
| **playbook** | 一个 YAML 文件：play 的列表 | `ansible/socle.yml` |
| **play** | playbook 里的一块：“在这些主机上，运行这些任务” | `- name: Socle of a VM` |
| **task（任务）** | play 的一步：对一个模块的一次调用 | `Install Docker CLI, Compose and tools` |
| **module（模块）** | 任务使用的工具：`apt`、`copy`、`file`、`template`、`command`…… | `ansible.builtin.apt` |
| **become** | 以 `root` 身份运行任务，通过 `sudo` | `become: true` |
| **facts** | Ansible 读到的关于一台机器的信息：系统、版本、地址 | `ansible_distribution` = `Ubuntu` |
| **variable（变量）** | 一个有名字的值，写成 `{{ name }}` 使用 | `db_name`、`ops_ip`，用 `-e` 给出 |
| **template（模板）** | 带 `{{ }}` 空位的文件，由 Ansible 填好（Jinja2） | `templates/env.j2` |
| **changed / ok** | “这个任务改了东西” / “它本来就是对的” | `PLAY RECAP … changed=0` |

在其他项目里还会遇到两个词，实验环境里没有用：**role（角色）**是由多个 playbook 复用的一个文件夹，里面有任务、模板和默认值；
**handler（处理器）**是只在另一个任务报告 `changed` 时才运行的任务（实验环境用 `register` 和 `when` 做同样的事，第 11 步）。

> **速查 — 第 2 步**
> - 🖥️ **控制节点**运行 Ansible · **受管节点**接收 SSH
> - 📋 **清单** = 哪些机器 · **playbook** = **play** 的列表 · **play** = 主机 + **任务**
> - 🧰 **任务** = 一次**模块**调用 · **become** = `sudo`
> - 🔤 **变量** `{{ x }}` · **facts** = 从机器读来的 · **模板** = 有空位的文件

---

## 第 3 步 — 在电脑上装好 Ansible

**Ansible 本身不能在 Windows 上运行。** 在 Windows 上，用 Docker（方式 A）或 WSL（方式 B）。在 Linux 电脑或虚拟机上，用方式 B。

**方式 A — 用 Docker Desktop，和流水线相同的 Alpine 和 Ansible。** 在**你的 Windows 电脑**上，在 PowerShell 里先构建一次一个小镜像，
里面有 Ansible 和 SSH 客户端：

```powershell
"FROM alpine:3.20`nRUN apk add --no-cache ansible-core openssh-client" | docker build -t ansible-lab -
```

然后定义一个简短的命令 `ans`，它在当前文件夹里运行这个镜像中的一条命令：

```powershell
function ans { docker run --rm -it -e ANSIBLE_CONFIG=/work/ansible.cfg -e LAB_SECRET -v "${PWD}:/work" -w /work ansible-lab @args }
```

```powershell
ans ansible --version
```

```text
ansible [core 2.17.0]
  config file = None
  …
  python version = 3.12.…
  jinja version = 3.1.…
```

这个函数在你关闭 PowerShell 之前一直有效。下文中，如果你选了方式 A，就在命令前面加上 `ans`（`ans ansible-playbook hello.yml`）。
`-e ANSIBLE_CONFIG=…` 在第 4 步解释，`-e LAB_SECRET` 在第 8 步解释。

**方式 B — 安装它，在 WSL 里或在 Linux 上。** 在 **WSL（Ubuntu）**里或在**一台 Ubuntu 机器**上：

```bash
sudo apt update && sudo apt install -y ansible-core
ansible --version
```

如果练习文件夹在 `/mnt/c/…` 下（从 WSL 看到的 Windows 磁盘），还要在练习文件夹里输入 `export ANSIBLE_CONFIG=$PWD/ansible.cfg`，
原因见第 4 步。

**你的编辑器。** 在 VS Code 里安装扩展 **Ansible**（Red Hat 出品）：它给 playbook 着色，补全模块名称和参数，并给错误画下划线。
在右下角把 `.yml` 文件的语言设为 **Ansible**。

> **速查 — 第 3 步**
> - 🪟 **Windows：** Windows 本身不能运行 Ansible：用 Docker 或 WSL
> - 🐳 **Docker：** 镜像 `alpine:3.20` + `apk add ansible-core openssh-client`，然后 `docker run … ansible-lab ansible-playbook …`
> - 🐧 **Ubuntu / WSL：** `sudo apt install ansible-core`
> - ✅ **检查：** `ansible --version` 显示 `core 2.1x`

---

## 第 4 步 — 你的第一个 playbook，逐行讲解

你要写一个 playbook，它准备**一台机器：运行 Ansible 的那台电脑**（方式 A 里，就是那个用完即删的容器）。它在练习文件夹里创建一个
文件夹 `out/`，在里面写一个文件，然后问系统它叫什么。它不碰 `out/` 之外的任何东西，不需要任何账号，却展示了实验环境虚拟机所需的
每一个概念。

在**你的电脑**上，建一个文件夹并进入它：

```powershell
mkdir $HOME\ansible-hello; cd $HOME\ansible-hello
```

你要在里面创建三个文件。

**1. `ansible.cfg`：这个文件夹的 Ansible 设置。**

```ini
[defaults]
inventory = inventory.ini
interpreter_python = auto_silent
callback_result_format = yaml
retry_files_enabled = False
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `[defaults]` | 文件的一个小节，INI 格式 |
| 2 | `inventory = inventory.ini` | 命令没有用 `-i` 给出清单时使用的清单 |
| 3 | `interpreter_python = auto_silent` | 自己在机器上找到 Python，并且不为此给出警告 |
| 4 | `callback_result_format = yaml` | 用 YAML 打印结果，比 JSON 好读 |
| 5 | `retry_files_enabled = False` | 失败后不写 `.retry` 文件 |

**为什么要 `ANSIBLE_CONFIG`？** 只有当前文件夹不是“所有人可写”时，Ansible 才会读取其中的 `ansible.cfg`。从 Windows 共享出来的文件夹
（Docker 的 `/work`、WSL 的 `/mnt/c`）恰恰是所有人可写的，于是 Ansible 会说
`[WARNING]: Ansible is being run in a world writable directory (/work), ignoring it as an ansible.cfg source`，上面那几行一行都不用。
变量 `ANSIBLE_CONFIG` 直接指定这个文件：这样它总会被读取。实验环境的作业也是这样做的（第 13 步）。

**2. `inventory.ini`：哪些机器。**

```ini
# The machines of this exercise: one, the computer Ansible runs on.
[lab]
localhost ansible_connection=local
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `# The machines …` | 注释 |
| 2 | `[lab]` | 一个名为 `lab` 的**组**。playbook 可以用组名指定目标 |
| 3 | `localhost ansible_connection=local` | 一台机器，名为 `localhost`。`ansible_connection=local`：不用 SSH，就在这里运行。真实的机器则写 `ansible_host=`（它的地址）（第 9 步） |

**3. `hello.yml`：playbook。** YAML 对空格非常严格：**每层两个空格，绝不用制表符**。

```yaml
# My first playbook: a folder, a file, a question. Nothing outside the folder out/ is touched.
- name: My first play
  hosts: lab
  gather_facts: true
  vars:
    out_dir: "{{ playbook_dir }}/out"
    greeting: Hello

  tasks:
    - name: Create the folder out
      ansible.builtin.file:
        path: "{{ out_dir }}"
        state: directory
        mode: "0755"

    - name: Write hello.txt
      ansible.builtin.copy:
        dest: "{{ out_dir }}/hello.txt"
        content: "{{ greeting }}, {{ inventory_hostname }}!\n"
        mode: "0644"

    - name: Ask the system its name
      ansible.builtin.command: uname -sr
      register: kernel
      changed_when: false

    - name: Say what we learned
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_distribution }} {{ ansible_distribution_version }}, kernel {{ kernel.stdout }}"
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `# My first playbook…` | **注释**：Ansible 跳过 `#` 之后的所有内容 |
| 2 | `- name: My first play` | `-` 开始**列表中的一项**：playbook 就是 **play** 的列表。`name` 是运行时打印出来的名字 |
| 3 | `hosts: lab` | 在哪些机器上：清单里的组 `lab`。`all` 表示所有机器 |
| 4 | `gather_facts: true` | 先读取每台机器的 **facts**（系统、版本、地址）。它们会变成变量：`ansible_distribution`…… |
| 5 | `vars:` | 这个 play 的变量 |
| 6 | `out_dir: "{{ playbook_dir }}/out"` | `{{ }}` 是 **Jinja2**：里面的表达式会被替换成它的值。`playbook_dir` 是 playbook 所在的文件夹。以 `{{` 开头的值必须加引号 |
| 7 | `greeting: Hello` | 一个普通的文本值；这里引号可有可无 |
| 9 | `tasks:` | 任务列表，按顺序从上到下运行 |
| 10 | `- name: Create the folder out` | 一个**任务**。它的名字会被打印出来：把它写成一句话 |
| 11 | `ansible.builtin.file:` | **模块**，用它的完整名称（FQCN：集合 `ansible.builtin`，模块 `file`）。`file` 管理文件夹、文件的属主和权限、链接 |
| 12–14 | `path: …`、`state: directory`、`mode: "0755"` | 模块的**参数**：“这个路径必须是一个文件夹，权限 `0755`”。是一个状态，不是一条命令。权限要加引号：不加引号的 `0755` 会被当成数字 |
| 16–20 | `ansible.builtin.copy:` … `dest`、`content`、`mode` | “这个文件必须存在，内容是这些”。`copy` 写入 `content`（或复制一个 `src` 文件），只有内容或权限不同时才报告 `changed` |
| 19 | `"{{ greeting }}, {{ inventory_hostname }}!\n"` | 一段文本里的两个变量；`inventory_hostname` 是机器在清单里的名字：`localhost` |
| 22–23 | `ansible.builtin.command: uname -sr` | 在机器上运行一条命令。简写形式：命令直接写在模块名后面 |
| 24 | `register: kernel` | 把这个任务的结果保存到变量 `kernel` 里：`kernel.stdout`、`kernel.rc`、`kernel.stdout_lines`…… |
| 25 | `changed_when: false` | 这条命令只读取：永远不要把它报告为 `changed`（第 7 步说明为什么这很重要） |
| 27–29 | `ansible.builtin.debug:` + `msg:` | 在运行中打印一条信息。这里用到了一个 fact 和第 24 行保存的结果 |

![逐个部分读懂一个 playbook](../diagrams/ans-03-anatomy.zh.svg)

**你刚才用到的三条 YAML 规则。** `-` 开始列表中的一项；`key: value` 是一对，`:` 后面有一个空格。缩进决定谁属于谁：`file` 的参数比
`file:` 多缩进两个空格。还有，含有 `{{`、`:` 或以零开头的值，必须加双引号。

> **速查 — 第 4 步**
> - 📁 **三个文件：** `ansible.cfg`（设置）、`inventory.ini`（机器）、`hello.yml`（playbook）
> - 🧱 **Play：** `- name`、`hosts`、`vars`、`tasks` · **任务：** `- name` + 一个模块 + 它的参数
> - 🔤 **Jinja2：** `"{{ 变量 }}"`，加引号 · `register:` 保存结果
> - ⚠️ **YAML：** 每层两个空格，绝不用制表符；权限加引号：`"0644"`

---

## 第 5 步 — 运行它：查看、检查、运行、再运行一次

![ansible-playbook 做了什么：从你的命令到 PLAY RECAP](../diagrams/ans-02-run.zh.svg)

下面所有命令都在**你的电脑**上、文件夹 `ansible-hello` 里运行（方式 A 要在前面加 `ans`）。输出来自第 3 步镜像里的 ansible-core
2.17.0；你的内核和版本会不一样。

**1. 配置文件被读取了吗？** 第二行必须写着你的文件：

```text
$ ansible --version
ansible [core 2.17.0]
  config file = /work/ansible.cfg
```

**2. 有哪些机器？**

```text
$ ansible-inventory --graph
@all:
  |--@ungrouped:
  |--@lab:
  |  |--localhost
```

`all` 包含所有机器；`ungrouped` 包含不属于任何组的机器。

**3. Ansible 连得上它们吗？** **临时命令**（ad hoc）不用 playbook，只运行一个模块。模块 `ping` 会登录并检查 Python 是否响应；它不是
网络上的 `ping`。

```text
$ ansible all -m ansible.builtin.ping
localhost | SUCCESS =>
    ansible_facts:
        discovered_interpreter_python: /usr/bin/python3.12
    changed: false
    ping: pong
```

**4. playbook 写得对吗？** 两个不碰任何机器的检查：

```text
$ ansible-playbook hello.yml --syntax-check

playbook: hello.yml
```

`ansible-playbook hello.yml --list-tasks` 按顺序打印任务的名字。

**5. 它会做什么？`--check --diff`。** **检查模式**会问每个模块“你会改什么？”，什么都不改。`--diff` 逐行显示差异。

```text
$ ansible-playbook hello.yml --check --diff

PLAY [My first play] ***********************************************************

TASK [Gathering Facts] *********************************************************
ok: [localhost]

TASK [Create the folder out] ***************************************************
--- before
+++ after
@@ -1,3 +1,3 @@
     path: /work/out
-    state: absent
+    state: directory

changed: [localhost]

TASK [Write hello.txt] *********************************************************
--- before
+++ after: /work/out/hello.txt
@@ -0,0 +1 @@
+Hello, localhost!

changed: [localhost]

TASK [Ask the system its name] *************************************************
skipping: [localhost]

TASK [Say what we learned] *****************************************************
ok: [localhost] =>
    msg: 'localhost runs Alpine 3.20.10, kernel '

PLAY RECAP *********************************************************************
localhost                  : ok=4    changed=2    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```

看第三个任务：`skipping`。`command` 说不出它*会*做什么，所以检查模式不运行它，最后一条信息里的 `kernel.stdout` 也是空的。检查模式
是很好的预览，但不是证明。

**6. 运行它。**

```text
$ ansible-playbook hello.yml
…
TASK [Create the folder out] ***************************************************
changed: [localhost]

TASK [Write hello.txt] *********************************************************
changed: [localhost]

TASK [Ask the system its name] *************************************************
ok: [localhost]

TASK [Say what we learned] *****************************************************
ok: [localhost] =>
    msg: localhost runs Alpine 3.20.10, kernel Linux 6.6.87.2-microsoft-standard-WSL2

PLAY RECAP *********************************************************************
localhost                  : ok=5    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

打开 `out\hello.txt`：里面写着 `Hello, localhost!`。方式 A 里，这台机器就是那个容器：Alpine Linux，运行在 Docker Desktop（WSL2）的
内核上。

**7. 再运行一次。** 同样的 playbook，同样的机器：

```text
$ ansible-playbook hello.yml
…
PLAY RECAP *********************************************************************
localhost                  : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`changed=0`：文件夹和文件本来就是对的，所以什么都没做。这就是**幂等**。实验环境的作业 `infra:staging` 正是因此在每次推送到 `main`
时都运行 `socle.yml`：第一次之后，它检查所有东西，什么都不改。

> **速查 — 第 5 步**
> - 🔍 **查看：** `ansible --version`（config file）· `ansible-inventory --graph` · `ansible all -m ansible.builtin.ping`
> - 🧪 **检查文本：** `--syntax-check` · `--list-tasks`
> - 👀 **预览：** `--check --diff`；`command` 在这里会被跳过
> - ▶️ **运行：** `ansible-playbook hello.yml`；再运行一次 → `changed=0`

---

## 第 6 步 — 读懂一次运行，以及它的错误

每个任务会为每台机器打印一个词。学会这五个词，然后是最后一块 `PLAY RECAP`。

![读懂一次运行：每个任务前面的词](../diagrams/ans-04-recap.zh.svg)

| `PLAY RECAP` 里的 | 统计这样的任务…… |
| --- | --- |
| `ok=` | 运行了的，**包括**改了东西的 |
| `changed=` | 改了东西的 |
| `unreachable=` | 连登录都做不到的（按主机统计：这台主机的 play 停下） |
| `failed=` | 失败的（这台主机的 play 停下） |
| `skipped=` | 没运行的：`when:` 为 false，或检查模式下的命令 |
| `rescued=`、`ignored=` | 失败了，但被 `rescue:` 块或 `ignore_errors: true` 接住（实验环境没有用到） |

当 `failed` 或 `unreachable` 大于 0 时，一次运行就**失败**（退出码不为 0，所以作业失败）。想看更多，加上 `-v`（每个任务的结果）、
`-vv` 或 `-vvv`（连 SSH 连接本身都显示）。

**故意把它弄坏。** 三个错误，每个都在 `hello.yml` 的一个副本里试；读一读 Ansible 说了什么。

*变量名拼错*（`{{ greting }}` 而不是 `{{ greeting }}`）：

```text
fatal: [localhost]: FAILED! =>
    msg: |-
        The task includes an option with an undefined variable. The error was: 'greting' is undefined

        The error appears to be in '/work/bad.yml': line 16, column 7, but may
…
localhost                  : ok=2    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

它之前的任务都运行了（`ok=2`）；这一个失败了；它之后的任务都没有运行。

*模块名拼错*（`ansible.builtin.copi`）：Ansible 在运行任何东西**之前**就停下。

```text
ERROR! couldn't resolve module/action 'ansible.builtin.copi'. This often indicates a misspelling, missing collection, or incorrect module path.

The error appears to be in '/work/bad.yml': line 16, column 7, but may
be elsewhere in the file depending on the exact syntax problem.
```

*少了两个空格*（`mode:` 和 `copy:` 对齐，而不是在它下面）：

```text
ERROR! conflicting action statements: ansible.builtin.copy, mode
```

Ansible 把 `mode` 当成了同一个任务里的第二个模块。行号指向这个任务：去看它那几行的缩进。

> **速查 — 第 6 步**
> - 📖 **词：** `ok` · `changed` · `skipping` · `failed` · `unreachable`
> - 🧮 **PLAY RECAP：** 先看 `failed=` 和 `unreachable=`
> - 🔎 **更多细节：** `-v`、`-vv`、`-vvv`
> - 🧭 **错误：** `is undefined` = 变量 · `couldn't resolve module` = 名字 · `conflicting action statements` = 缩进

---

## 第 7 步 — 幂等：为什么第二次运行什么都不改

`file`、`copy`、`apt`、`user` 这样的模块**先看，再做**：`state: present` 的 `apt` 只在软件包缺失时才安装。所以第 5 步的第二次运行
显示 `changed=0`。

`command` 和 `shell` 没法先看：你给它们什么，它们就运行什么，Ansible 无法知道这有没有改变什么。所以默认情况下，**一条命令总是报告
`changed`**。试一试：从任务 `Ask the system its name` 里删掉 `changed_when: false` 这一行，然后运行两次。

```text
$ ansible-playbook hello.yml
…
TASK [Ask the system its name] *************************************************
changed: [localhost]
…
$ ansible-playbook hello.yml
…
TASK [Ask the system its name] *************************************************
changed: [localhost]
…
localhost                  : ok=5    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

这个任务在**说谎**：`uname` 什么都没改，可每次运行都显示 `changed=1`，真正的修改会淹没在这种噪音里。把那一行加回去。有四个工具能
让一条命令说实话：

| 工具 | 它告诉 Ansible 什么 | 在实验环境里 |
| --- | --- | --- |
| `changed_when: false` | “这条命令只读取” | `docker compose version`、`docker compose pull` |
| `changed_when: "'Started' in up.stderr"` | “只有输出这么说时，它才改了东西” | `docker compose up -d` |
| `failed_when: false` | “无论退出码是什么，都不要失败” | `cloud-init status --wait` |
| `when: …` | “只在……时运行” | 备份和迁移，只在有待执行的迁移时 |
| `creates: /path`（`command` 的参数） | “这个文件存在就跳过” | （没有用到） |

**能用模块就别用命令。** 在写 `command: mkdir -p /opt/app` 之前，先找能做这件事的模块：`state: directory` 的 `ansible.builtin.file`。
完整列表在 [docs.ansible.com，ansible.builtin](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html)，
`ansible-doc ansible.builtin.file` 会在终端里打印一个模块的说明页。

> **速查 — 第 7 步**
> - ✅ **模块先看再做：** `file`、`copy`、`template`、`apt`、`user`、`systemd_service`
> - ⚠️ **`command`/`shell` 总是说 `changed`**，除非你加上 `changed_when`
> - 🧰 **让它们说实话：** `changed_when`、`failed_when`、`when`、`creates`
> - 📚 **找模块：** `ansible-doc -l`、`ansible-doc ansible.builtin.<名称>`

---

## 第 8 步 — 变量、facts、模板、循环、条件、机密

实验环境的 playbook 还用到六个工具。把它们加进练习里。先是一个**模板**：建一个文件夹 `templates`，在里面创建文件 `motd.j2`：

```jinja
# Written by Ansible for {{ inventory_hostname }}. Do not edit by hand: the next run overwrites it.
{{ greeting }}, {{ inventory_hostname }}!
Tools on this machine:
{% for tool in tools %}
  - {{ tool }}
{% endfor %}
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `# Written by Ansible…` | 普通文本，原样复制：给在机器上打开这个文件的人的提醒 |
| 2 | `{{ greeting }}, {{ inventory_hostname }}!` | 用变量填的空位 |
| 4 | `{% for tool in tools %}` | `{% %}` 是 Jinja2 的**语句**，不会被打印：对 `tools` 的每一项，重复后面的内容 |
| 5 | `  - {{ tool }}` | 被重复的那一行，带着当前项 |
| 6 | `{% endfor %}` | 重复部分的结尾。`{% if … %}` … `{% endif %}` 用法相同 |

然后在 `hello.yml` 里，在 `vars:` 下加一个变量，在 `Write hello.txt` 和 `Ask the system its name` 之间加五个任务。整个 playbook
现在是这样：

```yaml
# My first playbook: a folder, a file, a question. Nothing outside the folder out/ is touched.
- name: My first play
  hosts: lab
  gather_facts: true
  vars:
    out_dir: "{{ playbook_dir }}/out"
    greeting: Hello
    tools: [docker, mysql, agent]

  tasks:
    - name: Create the folder out
      ansible.builtin.file:
        path: "{{ out_dir }}"
        state: directory
        mode: "0755"

    - name: Write hello.txt
      ansible.builtin.copy:
        dest: "{{ out_dir }}/hello.txt"
        content: "{{ greeting }}, {{ inventory_hostname }}!\n"
        mode: "0644"

    - name: Write motd.txt from a template
      ansible.builtin.template:
        src: templates/motd.j2
        dest: "{{ out_dir }}/motd.txt"
        mode: "0644"

    - name: Create one folder per tool
      ansible.builtin.file:
        path: "{{ out_dir }}/{{ item }}"
        state: directory
        mode: "0755"
      loop: "{{ tools }}"

    - name: Write secret.txt, never shown in the log
      ansible.builtin.copy:
        dest: "{{ out_dir }}/secret.txt"
        content: "token={{ lookup('env', 'LAB_SECRET') }}\n"
        mode: "0600"
      no_log: true

    - name: Only on Ubuntu
      ansible.builtin.debug:
        msg: This machine runs Ubuntu, like the lab's VMs
      when: ansible_distribution == "Ubuntu"

    - name: Ask the system its name
      ansible.builtin.command: uname -sr
      register: kernel
      changed_when: false

    - name: Say what we learned
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_distribution }} {{ ansible_distribution_version }}, kernel {{ kernel.stdout }}"
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 8 | `tools: [docker, mysql, agent]` | 一个**列表**变量，写在一行里。写成多行时：每行一个 `- 项` |
| 23–27 | `ansible.builtin.template:` `src:` `dest:` | 用变量填好 `templates/motd.j2`，把结果写到机器上。`src` 在控制节点上读取，就在 playbook 旁边；`dest` 在机器上 |
| 29–34 | `loop: "{{ tools }}"` | 对每一项运行一次这个任务；当前项是 `{{ item }}` |
| 39 | `lookup('env', 'LAB_SECRET')` | 读取**控制节点**（不是机器）上的一个环境变量。实验环境就是这样把密码交给 Ansible 的 |
| 41 | `no_log: true` | 永远不打印这个任务的参数和结果，即使加了 `-v` |
| 43–46 | `when: ansible_distribution == "Ubuntu"` | 只在条件为真时运行。`when:` 里不写 `{{ }}`：它本身已经是一个表达式 |

运行它：

```text
$ ansible-playbook hello.yml
…
TASK [Write motd.txt from a template] ******************************************
changed: [localhost]

TASK [Create one folder per tool] **********************************************
changed: [localhost] => (item=docker)
changed: [localhost] => (item=mysql)
changed: [localhost] => (item=agent)

TASK [Write secret.txt, never shown in the log] ********************************
changed: [localhost]

TASK [Only on Ubuntu] **********************************************************
skipping: [localhost]
…
localhost                  : ok=8    changed=3    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```

`Only on Ubuntu` 在 Docker 镜像（Alpine）里被跳过；在 WSL 的 Ubuntu 里它会运行。`out\motd.txt` 里是填好的模板：

```text
# Written by Ansible for localhost. Do not edit by hand: the next run overwrites it.
Hello, localhost!
Tools on this machine:
  - docker
  - mysql
  - agent
```

**从外面给一个值：`-e`。** **额外变量**（extra variable）比其他所有值都优先。加上 `--diff`，看看它改了什么：

```text
$ ansible-playbook hello.yml -e greeting=Bonjour --diff
…
TASK [Write hello.txt] *********************************************************
--- before: /work/out/hello.txt
+++ after: /work/out/hello.txt
@@ -1 +1 @@
-Hello, localhost!
+Bonjour, localhost!

changed: [localhost]

TASK [Write motd.txt from a template] ******************************************
--- before: /work/out/motd.txt
+++ after: …/motd.j2
@@ -1,5 +1,5 @@
 # Written by Ansible for localhost. Do not edit by hand: the next run overwrites it.
-Hello, localhost!
+Bonjour, localhost!
…
```

**给一个机密：环境变量。** 在 PowerShell 里输入 `$env:LAB_SECRET = "s3cr3t"`（在 WSL 里是 `export LAB_SECRET=s3cr3t`），然后加上
`-v` 再运行一次，`-v` 会打印每个结果：

```text
$ ansible-playbook hello.yml -e greeting=Bonjour -v
…
TASK [Write secret.txt, never shown in the log] ********************************
ok: [localhost] =>
    censored: 'the output has been hidden due to the fact that ''no_log: true'' was specified
        for this result'
```

机密写进了文件（`out\secret.txt` 里是 `token=s3cr3t`），却从未出现在日志里。之后删掉这个变量：`Remove-Item Env:LAB_SECRET`。

**一个变量的值从哪里来。** Ansible 有二十多个地方可以给值；实验环境用到五个。从弱到强：

| # | 在哪里 | 例子 |
| --- | --- | --- |
| 1 | 清单 | `localhost ansible_connection=local`、`ansible_host=10.10.0.30` |
| 2 | 机器的 facts | `ansible_distribution`，由 `gather_facts` 或 `setup` 读取 |
| 3 | play 的 `vars:` | `greeting: Hello`、`app_dir: /opt/app` |
| 4 | 运行期间的 `register:` 和 `set_fact:` | `kernel.stdout`、`pending` |
| 5 | 命令行上的 `-e`：**永远优先** | `-e greeting=Bonjour`、`-e db_name=app_demo` |

`lookup('env', …)` 不在这个列表里：它在任务运行的那一刻读取环境变量。**绝不要用 `-e` 传密码**：命令行会出现在进程列表里，也会
出现在作业日志里。实验环境用 `-e` 传名称，用环境变量传密码。

![一个机密怎样传递：数据库密码，从 GitLab 到 MySQL](../diagrams/ans-05-values.zh.svg)

> **速查 — 第 8 步**
> - 🧩 **template：** `src: x.j2`（控制节点）→ `dest:`（机器）；`{{ }}` 是值，`{% for %}` / `{% if %}` 是语句
> - 🔁 **loop：** `loop: "{{ 列表 }}"` + `{{ item }}` · **when：** 一个表达式，不写 `{{ }}`
> - 🏆 **-e 优先**于其他所有值 · `ansible_distribution` 这样的 facts 来自机器
> - 🔐 **机密：** `lookup('env', 'X')` + `no_log: true`；绝不用 `-e password=…`

---

## 第 9 步 — 清单、SSH 和 `become`：连接真实的机器

到现在为止，机器都是 `localhost`。真实的机器通过 SSH 连接，由清单里的一行说明怎么连：

```ini
[sites]
app-staging ansible_host=10.10.0.20
app-demo    ansible_host=10.10.0.30

[sites:vars]
ansible_user=deploy
ansible_ssh_private_key_file=~/devops-lab/secrets/lab_ssh_key
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `[sites]` | 一个有两台机器的组 |
| 2 | `app-staging ansible_host=10.10.0.20` | 它的**名称**（`inventory_hostname`，用在信息和模板里）和它的**地址** |
| 5 | `[sites:vars]` | 给这个组里每台机器的变量 |
| 6 | `ansible_user=deploy` | SSH 用户：虚拟机唯一的用户，由 cloud-init 创建 |
| 7 | `ansible_ssh_private_key_file=…` | 私钥；它的公钥那一半在虚拟机上（Terraform 把它交给了 cloud-init） |

**`become: true`** 以 `root` 身份、通过 `sudo` 运行任务。在实验环境的虚拟机上，`deploy` 使用 `sudo` 不需要密码（cloud-init 写入了
`sudo: ALL=(ALL) NOPASSWD:ALL`），所以不会有任何询问。

**从 `applab` 只读地试一试。** 如果虚拟机已经存在（[把实验环境的站点装到 vSphere](CLOUD.zh.md)），临时命令可以读取它们而不改动
任何东西。**在 `applab` 上**，把上面的文件存为 `sites.ini`，并装好 Ansible（`sudo apt install ansible-core`）：

```bash
ansible sites -i sites.ini -m ansible.builtin.ping
ansible sites -i sites.ini -m ansible.builtin.command -a "docker ps --format '{{.Names}}'" -b
ansible app-demo -i sites.ini -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

`-m` 指定模块，`-a` 给出它的参数，`-b` 就是 `become`。不要手动运行实验环境的 playbook：作业会带着正确的变量和机密去运行它们
（第 13 步）。

**实验环境的 `ansible/ansible.cfg`，逐行讲解。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `[defaults]` | 一般设置 |
| 2–3 | `host_key_checking = False` | 不拒绝 SSH 主机密钥未知或已改变的机器。注释说明了原因：虚拟机随时会被重建，所以它的密钥会变。**在真实的服务器上，保持开启** |
| 4 | `interpreter_python = auto_silent` | 在虚拟机上找到 Python，不给警告 |
| 5 | `callback_result_format = yaml` | 作业日志里用 YAML 格式的结果 |
| 6 | `retry_files_enabled = False` | 作业文件夹里不出现 `.retry` 文件 |
| 8 | `[ssh_connection]` | SSH 的设置 |
| 9 | `pipelining = True` | 通过已打开的 SSH 连接发送每个模块，而不是先复制一个文件：来回更少，运行更快。它要求 `sudo` 不需要终端，虚拟机允许这样 |

> **速查 — 第 9 步**
> - 📋 **清单的一行：** `名称 ansible_host=IP ansible_user=deploy ansible_ssh_private_key_file=密钥`
> - 👥 **组：** `[组]`、`[组:vars]`；用 `hosts: 组` 或 `ansible 组 …` 指定目标
> - 🔑 **become：** 以 root 身份 `sudo`；临时命令用 `-b`
> - ⚡ **实验环境的 ansible.cfg：** 不检查主机密钥（仅限实验环境）、YAML 输出、`pipelining = True`

---

## 第 10 步 — 实验环境的 `socle.yml`，逐行讲解

现在看真东西。`repos/deploy-cloud/ansible/` 里有三个 playbook 和它们的组成部分：

```text
ansible/
├── ansible.cfg            设置（第 9 步）
├── socle.yml              准备一台虚拟机：Docker、它的 MySQL、它的备份、它的代理（infra:staging、<lab>:socle）
├── deployer.yml           在实验室的虚拟机上部署一个发布版本，然后检查它          （<lab>:deployer）
├── ops.yml                监控，装在 applab 自己身上                              （ops:apply）
├── tasks/
│   ├── localdb.yml        虚拟机的 MySQL 容器和它的每晚备份（由 socle.yml 导入）
│   └── agent.yml          虚拟机的监控代理（由 socle.yml 和 ops.yml 导入）
└── templates/
    ├── mysql.env.j2       虚拟机 MySQL 的设置
    └── env.j2             站点一个发布版本的设置
```

`socle.yml`（“socle”是法语，意思是“底座”）是一个站点的每台虚拟机在部署任何东西之前都需要的东西。

![socle.yml：部署站点之前，每台虚拟机都会得到的东西](../diagrams/ans-06-socle.zh.svg)

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–4 | `# Socle: …` | 注释：它做什么、哪些作业运行它、“可以再次运行”、它需要的变量（`-e`）和机密（环境变量） |
| 5 | `- name: Socle of a VM` | 一个 play |
| 6 | `hosts: all` | 清单里的所有机器。作业写的清单里只有**一台**虚拟机，所以“all”就是这台 |
| 7 | `become: true` | 每个任务都用 `sudo` |
| 8 | `gather_facts: false` | **不要**先读取 facts：Terraform 可能刚刚创建这台虚拟机，SSH 可能还没响应。等虚拟机响应后，在第 21 行再读取 |
| 12–14 | `wait_for_connection: timeout: 300` | 不断尝试登录直到成功，最多 5 分钟 |
| 16–19 | `command: cloud-init status --wait` · `changed_when: false` · `failed_when: false` | 等 cloud-init 完成首次启动（用户、网络）。只是等待：永远不是 `changed`，永远不 `failed` |
| 21–23 | `ansible.builtin.setup: gather_subset: [min]` | 现在读取 facts，最小集合：系统名称和版本，第 77 行会用到 |
| 27–32 | `replace: path: …/ubuntu.sources regexp: 'http://' replace: 'https://'` · `register: mirror` | 在 Ubuntu 镜像源文件里，把 `http://` 替换成 `https://`。`replace` 是一个模块：第二次运行找不到可替换的内容，就说 `ok` |
| 34–37 | `apt: update_cache: true` · `when: mirror.changed` | **只有**镜像源刚刚改过时，才刷新软件包列表。在其他项目里，这就是 **handler** 做的事 |
| 39–46 | `copy: dest: /etc/apt/apt.conf.d/80lab-timeouts content: \|` | 写一个三行的文件。`\|` 开始一个**文本块**，逐行保留，直到缩进退回去 |
| 48–57 | `apt: name: [docker.io, docker-compose-v2, curl, ca-certificates] state: present update_cache: true cache_valid_time: 3600` | 缺什么就装什么，装四个软件包；先刷新列表，除非它们不到一小时前刚刷新过 |
| 60–64 | `user: name: deploy groups: docker append: true` | 把 `deploy` 加入 `docker` 组，**保留**它的其他组（`append`）。作业 `deploy:staging` 以 `deploy` 身份通过 SSH 发送 Docker 命令 |
| 66–72 | `file: path: /opt/app state: directory owner: deploy group: deploy mode: "0750"` | 站点的文件夹 |
| 74–78 | `copy: dest: /etc/motd content: "VM {{ inventory_hostname }} ({{ ansible_distribution }} …)…"` | 登录时显示的信息：这台虚拟机是什么，以及“不要手动修改” |
| 80–83 | `command: docker compose version --short` · `register` · `changed_when: false` | 检查 Docker Compose 有响应，把版本留给报告用 |
| 85–86 | `import_tasks: tasks/localdb.yml` | 在这里插入那个文件的任务（第 11 步）。`import_tasks` 在读取 playbook 时就把它们复制进来：`--list-tasks` 一共显示 23 个任务 |
| 88–89 | `import_tasks: tasks/agent.yml` | 同上，用于代理 |
| 91–93 | `debug: msg: "{{ inventory_hostname }} is ready: Docker Compose …, database …, agent pushing to …"` | 作业日志的最后一行 |

> **速查 — 第 10 步**
> - ⏳ **先等待：** `gather_facts: false`，然后 `wait_for_connection`，然后 `cloud-init status --wait`，然后 `setup`
> - 📦 **安装：** `apt` 加 `state: present`、`cache_valid_time`；`user` 加 `append: true`
> - 🔀 **像 handler 一样：** `register: mirror` + `when: mirror.changed`
> - 🧩 **拆分文件：** `import_tasks: tasks/<文件>.yml`

---

## 第 11 步 — 实验环境的 `tasks/` 和 `templates/`，逐行讲解

### `tasks/localdb.yml`：虚拟机自己的 MySQL 和它的每晚备份

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–2 | 注释 | 它创建什么、谁包含它、它需要哪些变量和机密 |
| 3–16 | `file: path: "{{ item.path }}" … loop: - { path: /opt/app-mysql, owner: deploy, mode: "0750" } …` | 一个任务建五个文件夹：循环的每一项都是一个**字典**，用 `item.path`、`item.owner`、`item.mode` 读取 |
| 14 | `{ path: /srv/app-mysql/data, owner: "999", … }` | 数据文件夹属于编号为 `999` 的用户：MySQL 镜像*里面*的 `mysql` 用户 |
| 15 | `/srv/app-mysql/backups`，权限 `0700` | 备份：只有 `root` 能读 |
| 18–24 | `copy: src: ../compose/mysql/compose.yml dest: /opt/app-mysql/compose.yml` | 把仓库里的一个文件复制到虚拟机。`src` 相对于 playbook 所在的文件夹，所以 `../compose/…` 就是仓库的 `compose/` |
| 26–33 | `template: src: templates/mysql.env.j2 dest: /opt/app-mysql/.env owner: root group: deploy mode: "0640"` · `no_log: true` | MySQL 的设置，带着它的密码：`root` 和 `deploy` 组可读，绝不打印 |
| 35–40 | `command: docker compose up -d --wait` · `chdir: /opt/app-mysql` · `changed_when: "'Started' in mysql_up.stderr or …"` | 启动 MySQL，等它变得健康。Docker Compose 只有在真的做了什么时，才会（在 stderr 上）写出 `Started`、`Created` 或 `Recreated`：这就是诚实的 `changed` |
| 42–48 | `copy: src: ../scripts/db-backup.sh dest: /usr/local/lib/app-lab/db-backup.sh mode: "0750"` | 安装备份脚本 |
| 50–78 | `copy: dest: "/etc/systemd/system/{{ item.name }}" content: "{{ item.content }}" loop: …` · `register: backup_units` | 一个任务写两个 systemd 文件：一个运行 `db-backup.sh daily` 的 **service**，以及一个每晚 02:30 启动它的 **timer**（最多晚 15 分钟，`RandomizedDelaySec`；`Persistent=true` 会在下次开机时补上错过的那一晚） |
| 80–85 | `systemd_service: name: app-db-backup.timer enabled: true state: started daemon_reload: "{{ backup_units.changed }}"` | 开启这个 timer，现在就开，每次开机也开。只有第 50 行改了文件时，才让 systemd 重新读取它的文件 |

### `tasks/agent.yml`：监控代理

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 3–13 | `file:` + `loop:` | 两个文件夹：代理的文件夹，以及 `/var/lib/app-metrics`，`db-backup.sh` 会在那里给代理留一个小的数字文件 |
| 15–23 | `copy: src: "../compose/agent/{{ item }}" … loop: [compose.yml, config.alloy]` · `register: agent_files` | 复制代理的两个文件；用了循环时，只要**任何一项**改了，`agent_files.changed` 就为真 |
| 25–35 | `copy: dest: /opt/app-agent/.env content: \| … AGENT_HOST={{ inventory_hostname }} OPS_IP={{ ops_ip }}` · `register: agent_env` | 代理的设置：它的名字，以及推送到哪里（`applab`，`10.10.0.10`） |
| 37–42 | `cmd: "docker compose up -d {{ '--force-recreate' if agent_files.changed or agent_env.changed else '' }}"` | Jinja2 的**行内 if**：只有某个文件改了，才重启代理的容器，因为光是文件改了，什么都不会重启 |

### `templates/mysql.env.j2` 和 `templates/env.j2`

| 文件 · 行 | 代码 | 意思 |
| --- | --- | --- |
| `mysql.env.j2` 1–2 | `# Written by Ansible for {{ inventory_hostname }}…` | 给在虚拟机上打开 `/opt/app-mysql/.env` 的人的提醒 |
| `mysql.env.j2` 3、5 | `MYSQL_ROOT_PASSWORD={{ lookup('env', 'MYSQL_ROOT_PASSWORD') }}`、`DB_PASSWORD=…` | 两个密码，从作业的环境变量里读取 |
| `mysql.env.j2` 4、6 | `DB_NAME={{ db_name }}`、`KEEP_DAILY=7` | 数据库的名称（`-e db_name=…`），以及保留几份每晚备份 |
| `env.j2` 1 | `# Written by Ansible for lab {{ lab }}, release {{ release }}…` | 哪个实验室、哪个发布版本写了它 |
| `env.j2` 2–8 | `COMPOSE_PROJECT_NAME`、`REGISTRY`、`FRONT_TAG`、`BACK_TAG`、`FRONT_REPLICAS`、`BACK_REPLICAS`、`BRAND_NAME` | 哪些镜像、多少副本：全部来自 `-e` |
| `env.j2` 9–12 | `S3_ENDPOINT`、`S3_REGION`、`S3_BUCKET`、`S3_ACCESS_KEY` | 文件放到哪里：来自 `site.env` 和 `instance.yml`，经过 `-e` |
| `env.j2` 13、15 | `S3_SECRET_KEY=…lookup('env', 'S3_SECRET_KEY')`、`DB_PASSWORD=…` | 两个机密，来自环境变量 |

> **速查 — 第 11 步**
> - 🔁 **字典的循环：** `loop: - { path: …, mode: … }` → `item.path`、`item.mode`
> - 📂 **`src:` 相对于 playbook：** `../compose/…`、`../scripts/…`
> - 🟢 **Compose 的诚实 `changed`：** `'Started' in x.stderr or 'Created' in … or 'Recreated' in …`
> - ⏰ **systemd：** 一个 `.service` + 一个 `.timer`；只在文件变了时 `daemon_reload`

---

## 第 12 步 — 实验环境的 `deployer.yml` 和 `ops.yml`，逐行讲解

`deployer.yml` 把**一个发布版本**放到一个实验室的虚拟机上，然后从外面检查站点提供的正好是这个版本。它的顺序就是全部要点：在 stack
启动之前，旧版本一直在服务。

![deployer.yml：在 stack 启动之前，旧版本一直在服务](../diagrams/ans-07-deployer.zh.svg)

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–8 | 注释 | 顺序、“在 *Start* 之前失败不会改变任何东西”的承诺、变量和机密 |
| 9–12 | `- name: Deploy a release on a lab VM` · `hosts: all` · `become: true` · `gather_facts: false` | 一个 play；这里不需要 facts，省下几秒钟 |
| 13–15 | `vars: app_dir: /opt/app` · `project: "app-prod-{{ lab }}"` | play 的两个变量；一个变量可以用到另一个（`lab` 来自 `-e`） |
| 18–24 | `copy: src: ../compose/prod/compose.yml dest: "{{ app_dir }}/compose.yml"` | 实验室的 Compose 文件，来自仓库 |
| 26–33 | `template: src: templates/env.j2 dest: "{{ app_dir }}/.env" mode: "0600"` · `no_log: true` | 这个发布版本的设置，带着它的机密 |
| 35–40 | `command: cmd: "docker login -u … --password-stdin {{ registry }}" stdin: "{{ lookup('env', 'REGISTRY_PULL_TOKEN') }}"` · `no_log` · `changed_when: false` | 登录 GitLab 的镜像仓库。令牌经过 `stdin`，绝不出现在命令行上 |
| 42–46 | `command: docker compose pull` · `chdir` · `changed_when: false` | 下载这个发布版本的镜像。还什么都没重启 |
| 49–56 | `docker compose run --rm --no-deps back sh -c '… php bin/migrate.php --pending …'` · `register: pending_raw` | 在一个用完即删的容器里，问**新的** back 镜像有多少个待执行的数据库迁移。`>-` 把 `cmd` 的几行折叠成一行 |
| 58–61 | `set_fact: has_migrations: …` · `pending: "{{ 0 if … else pending_raw.stdout_lines[-1] \| int }}"` | 为后面的任务保存两个 fact。`stdout_lines[-1]` 是输出的最后一行；`\| int` 是一个**过滤器**，把文本变成数字 |
| 66–69 | `command: /usr/local/lib/app-lab/db-backup.sh pre-migrate` · `when: pending \| int > 0` | **只有**存在待执行的迁移时才备份数据库：这个文件就是退路 |
| 71–76 | `docker compose run --rm --no-deps back php bin/migrate.php` · `when: pending \| int > 0` | 执行迁移 |
| 78–80 | `debug: msg: "{{ (backup.stdout_lines + migrate.stdout_lines) if … else 'No pending migration…' }}"` | 说明备份和迁移了什么，或者什么都没做 |
| 82–87 | `docker compose up -d --remove-orphans` · `changed_when: "'Started' in up.stderr or …"` | **站点改变的那一刻**：Compose 只重建镜像或设置改变了的容器，并删除文件里已经没有的容器 |
| 90–102 | `uri: url: "https://{{ host }}/versions"` · `until: … versions.json.front == front_tag and …` · `retries: 30` · `delay: 2` · `delegate_to: localhost` · `become: false` | **像访客一样**访问站点，直到它回答这个发布版本，最多一分钟。`delegate_to: localhost` 让这个任务在作业的容器里运行，而不是在虚拟机上，所以请求会经过网关和公网名称 |
| 106–112 | `docker compose exec -T back wget -qO- 'http://127.0.0.1/api/v1/health?db=1&storage=1'` · `when: has_migrations \| bool` | 问 back 自己能不能连上它的数据库和存储桶 |
| 114–119 | `debug: msg: >- Lab {{ lab }} serves release {{ release }} …` | 报告。`>-` 把几行折叠成一句话 |

**`ops.yml`** 由手动作业 `ops:apply` 运行，把监控（Prometheus、Grafana、Alertmanager，在 `compose/ops` 里）装到 `applab` 自己身上。
它用的是同样的工具；有三处是新的：

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–6 | 注释 | 作业在 **`applab` 上**的一个容器里运行，又通过 SSH 登录 `applab`：它绝不能重启 Docker 或 runner，那样会切断作业本身 |
| 27–34 | `copy: src: ../compose/ops/ dest: /opt/ops/ mode: "u=rwX,g=rX,o=rX"` | 以 `/` 结尾的 `src` 复制的是文件夹的**内容**。`X` 只给文件夹“执行”权限 |
| 56–61 | `docker compose kill -s HUP prometheus` · `when: ops_files.changed` · `changed_when: true` | 配置更新后，让 Prometheus 重新读取它的文件，而不重启它 |
| 66–75 | `uri: url: "{{ item }}"` · `until: ops_check.status == 200` · `loop: [ …:9090/-/ready, …:3000/api/health ]` | 带重试的循环：等待两个服务中的每一个 |

> **速查 — 第 12 步**
> - 🧭 **顺序：** 文件 → pull → 备份和迁移（如有待执行的）→ `up -d` → 检查
> - 🧮 **过滤器：** `\| int`、`\| bool`；`stdout_lines[-1]` = 最后一行
> - 🌍 **`delegate_to: localhost`：** 让一个任务在控制节点（作业）上运行，而不是在虚拟机上
> - 🔁 **`until` + `retries` + `delay`：** 重试直到为真

---

## 第 13 步 — 流水线作业怎样运行 Ansible

没有人手动运行这些 playbook。四个作业会运行它们，都在 `applab` 上：

| 作业 | 什么时候 | playbook | 在哪台虚拟机上 |
| --- | --- | --- | --- |
| `infra:staging` | 每次推送到 `main`，在 Terraform 之后 | `socle.yml` | `app-staging`（`10.10.0.20`） |
| `<lab>:socle` | 在 ▶ `<lab>:lancer` 和 `<lab>:infra` 之后 | `socle.yml` | `app-<lab>`（`app-demo`：`10.10.0.30`） |
| `<lab>:deployer` | 在 `<lab>:socle` 之后 | `deployer.yml` | `app-<lab>` |
| `ops:apply` | ▶ 手动 | `ops.yml` | `applab` 自己（`10.10.0.10`） |

`<lab>:lancer` 只检查三个 playbook（`ansible-playbook --syntax-check`，`ci/labo.yml` 第 39 行），不碰任何虚拟机。`deploy:staging`
不使用 Ansible：它通过 SSH 把 Docker Compose 命令发到 staging 虚拟机上。

![Ansible 在哪里运行：在 applab 上的作业里，再通过 SSH 到虚拟机](../diagrams/ans-08-pipeline.zh.svg)

**镜像。** `.gitlab-ci.yml` 第 27–33 行（`.machines`）和 `ci/labo.yml` 第 15–26 行给这些作业指定镜像 `hashicorp/terraform:1.9`，
并在 `before_script` 里执行 `apk add --no-cache python3 ansible-core openssh-client openssh-keygen curl jq`：Terraform 和 Ansible
在同一个容器里。

**`scripts/lib.sh` 第 33–50 行：清单和密钥。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 36 | `: "${PROD_DEPLOY_SSH_KEY:?…}"` | 如果存放私钥的 File 变量缺失，立刻停下 |
| 39–40 | `… > "$HOME/.ssh/lab_key"` · `chmod 600` | 把密钥写进容器；别人能读的密钥 SSH 会拒绝使用 |
| 41 | `printf 'Host *\n  User deploy\n  IdentityFile …\n  StrictHostKeyChecking accept-new\n'` | 作业的每个 SSH 连接：用户 `deploy`、这把密钥，第一次见到的主机会被信任 |
| 46–48 | `ansible_setup NAME IP` · `printf '%s ansible_host=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' … > inventory.ini` | 为这个作业写一个只有**一行**的清单：`app-demo ansible_host=10.10.0.30 ansible_user=deploy …` |
| 49 | `export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"` | 不管文件夹权限如何，都读取实验环境的 `ansible.cfg`（第 4 步） |

**`scripts/prod-chaine.sh` 第 53–78 行：调用。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 55、66 | `if [ "$APP_MODE" = plan ]; then … exit 0` | 在 `<lab>:lancer` 上设了 `PLAN_SEULEMENT=1` 时，Ansible 根本不运行 |
| 56–57、67–69 | `: "${MYSQL_ROOT_PASSWORD:?…}"` … | 缺少机密时，带着清楚的信息停下 |
| 58–59、70 | `export MYSQL_ROOT_PASSWORD DB_PASSWORD` · `export DB_PASSWORD S3_SECRET_KEY` | 密码通过**环境变量**交给 Ansible，由 `lookup('env', …)` 读取 |
| 60–61 | `ansible_setup "$VM_NAME" "$VM_IP"` · `ansible-playbook -i inventory.ini ansible/socle.yml -e "db_name=$DB_NAME" -e "ops_ip=$OPS_IP"` | socle，用 `-e` 给出两个名称 |
| 72–76 | `ansible-playbook -i inventory.ini ansible/deployer.yml -e "lab=…" -e "release=…" -e "front_tag=…" …` | 发布版本：十三个 `-e`，全是名称和地址，没有机密 |

`scripts/staging-infra.sh` 第 19–23 行为 staging 做同样的事，紧跟在 Terraform 之后。如果 playbook 失败，作业就失败：它的日志以失败
的那个任务结尾，`PLAY RECAP` 显示 `failed=1`。

> **速查 — 第 13 步**
> - 🖥️ **在哪里：** 在 `applab` 上的作业容器里（`hashicorp/terraform:1.9` + `apk add ansible-core`）
> - 📋 **清单：** 一行，由 `scripts/lib.sh` 里的 `ansible_setup` 写入
> - 🔐 **机密：** `export` → `lookup('env', …)` → `no_log: true`；名称用 `-e`
> - 👀 **`PLAN_SEULEMENT=1`：** 完全不运行 Ansible

---

## 第 14 步 — 每个初学者都会犯的错误

| 你看到的 | 原因 | 怎么办 |
| --- | --- | --- |
| `[WARNING]: Ansible is being run in a world writable directory …, ignoring it as an ansible.cfg source` | 文件夹是从 Windows 共享出来的，所以 `ansible.cfg` 被跳过 | `ANSIBLE_CONFIG=<路径>/ansible.cfg`，见第 3 步 |
| `ERROR! … mapping values are not allowed here`，或 `conflicting action statements` | YAML 缩进：一个制表符，或某一行差了两个空格 | 每层两个空格，不用制表符；让 VS Code 扩展把它标出来 |
| `'x' is undefined` | 一个变量没给（缺了 `-e`）或拼错了 | 读信息里的名字；在实验环境里，检查脚本的 `-e` |
| `couldn't resolve module/action` | 模块名拼错，或用了一个没安装的集合里的模块 | 用 `ansible-doc -l` 核对名称；其他集合用 `ansible-galaxy collection install <名称>` |
| `UNREACHABLE! … Permission denied (publickey)` | 密钥或用户不对 | 在实验环境里：`PROD_DEPLOY_SSH_KEY` 必须是 **File** 类型的变量，而且它的公钥必须是 Terraform 交给虚拟机的那一个 |
| `UNREACHABLE! … Connection timed out` | 地址错了、虚拟机还没启动、没有路由 | 检查 `site.env` 或 `instance.yml` 里的 IP；`socle.yml` 已经会等 5 分钟 |
| `Missing sudo password` | 用了 `become: true`，但这个用户用 `sudo` 需要密码 | 实验环境的虚拟机允许 `deploy` 不用密码（cloud-init）；在别的机器上，`-K` 会询问密码 |
| `Could not get lock /var/lib/dpkg/lock-frontend` | 另一个 `apt` 正在运行：cloud-init 或自动更新 | 再运行一次；`socle.yml` 会先等 cloud-init |
| 某个任务每次运行都说 `changed` | 一个没有 `changed_when` 的 `command` 或 `shell` | 第 7 步 |
| 作业日志里出现了密码 | 某个任务没有 `no_log: true`，或机密用 `-e` 传了 | 加上 `no_log`；用环境变量传机密；更换那个密码 |
| `Wait until the site serves this release` 重试 30 次后失败 | 是网关、DNS 名称或证书的问题，不是 Ansible 的 | 自己打开 `https://<host>/versions`；见[把实验环境的站点装到 vSphere](CLOUD.zh.md)里的“每个初学者都会犯的错误” |

> **速查 — 第 14 步**
> - 📄 **配置被忽略：** `ANSIBLE_CONFIG`
> - 📐 **YAML 错误：** 用空格，绝不用制表符
> - 🔑 **UNREACHABLE：** 密钥、用户、地址，或虚拟机还没起来
> - 🤫 **日志里有机密：** `no_log: true`，绝不用 `-e`

---

## 第 15 步 — 一页看完全部内容

![ansible-playbook 做了什么：从你的命令到 PLAY RECAP](../diagrams/ans-02-run.zh.svg)

| 阶段 | 命令 | 记住 |
| --- | --- | --- |
| 有哪些机器 | `ansible-inventory --graph` | 来自 `-i`，或 `ansible.cfg` 里的 `inventory =` |
| 连得上吗 | `ansible all -m ansible.builtin.ping` | 登录并检查 Python |
| 写得对吗 | `ansible-playbook x.yml --syntax-check` · `--list-tasks` | 不碰任何机器 |
| 会改什么 | `ansible-playbook x.yml --check --diff` | 命令会被跳过 |
| 执行 | `ansible-playbook x.yml -e name=value` | `-e` 优先；机密用环境变量 |
| 读结果 | `PLAY RECAP`：先看 `failed=` 和 `unreachable=` | 想看更多加 `-v` |
| 再运行一次 | 同一条命令 | 正确的机器会说 `changed=0` |
| 在实验环境里 | `infra:staging`、`<lab>:socle`、`<lab>:deployer`、`ops:apply` | 在 `applab` 上，以 `deploy` 通过 SSH；`PLAN_SEULEMENT=1` 不运行 Ansible |

本页的每个命令、关键字、模块和错误，都汇总在两页可打印的**[Ansible 速查表](ANSIBLE-CHEATSHEET.zh.md)**里
（[English](ANSIBLE-CHEATSHEET.md)）。

**清理练习。** 删除文件夹 `ansible-hello`。方式 A 里，`docker image rm ansible-lab` 会删除那个镜像。

**接下来去哪里。** [Terraform 入门](TERRAFORM.zh.md)讲解 Ansible 之前的那一步：虚拟机是怎样创建的。
[虚拟机 applab 入门](APPLAB.zh.md)讲解这些作业在哪里运行，以及 `ops.yml` 安装的监控。
[deploy-cloud 仓库：逐个文件的导览](DEPLOY.zh.md)展示了仓库里这些文件周围的其他部分；[把实验环境的站点装到 vSphere](CLOUD.zh.md)
会真正运行它们。官方指南在 [docs.ansible.com，Getting started](https://docs.ansible.com/ansible/latest/getting_started/index.html)，
`ansible.builtin` 的每个模块都在[模块索引](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html)里有自己的页面。
