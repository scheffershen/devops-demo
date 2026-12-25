# Terraform 入门：从零到实验环境的虚拟机

[English](TERRAFORM.md) · **中文** · 速查表：[TERRAFORM-CHEATSHEET.zh.md](TERRAFORM-CHEATSHEET.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

在[把实验环境的站点装到 vSphere](CLOUD.zh.md)里，你从来不会为 `staging` 或 `prod` 点击“新建虚拟机”：一个作业运行
**Terraform**，虚拟机就出现在 vSphere 里。本页从零讲解这个工具。你会学到 Terraform 是什么、它用来做什么、怎样自己写一个
Terraform 文件，以及每一行的意思。然后你会逐行阅读 `repos/deploy-cloud/terraform/` 里真实的文件，正是它们创建了实验环境的虚拟机。

跟着做第 1 步到第 9 步，你不需要任何 Terraform 知识，也不需要 vSphere：你在自己的电脑上练习，用的文件只会创建一个文本文件，
别的什么都不做。第 10 步到第 12 步阅读实验环境的文件；在编辑器里打开文件夹 `repos\deploy-cloud\terraform`，把它放在本页旁边。

| 步骤 | 你学到 | 你要做的 |
| --- | --- | --- |
| 1 | Terraform 是什么，用来做什么 | 阅读 |
| 2 | Terraform 的十个词 | 阅读 |
| 3 | 怎样在电脑上装好 Terraform | 安装它，或者用 Docker |
| 4 | `.tf` 文件怎么写，逐行讲解 | 写你的第一个文件 |
| 5 | 工作流程：`init`、`plan`、`apply`、`destroy` | 运行它 |
| 6 | 怎样读懂 plan | 改一个值，看到一次替换 |
| 7 | 状态（state）：Terraform 的记忆 | 看看它里面有什么 |
| 8 | 变量：输入、类型、检查、值从哪里来 | 加一个 `variables.tf` |
| 9 | 八种块，以及表达式 | 阅读 |
| 10 | 实验环境的根目录 `terraform/vm`，逐行讲解 | 阅读 |
| 11 | 实验环境的模块 `terraform/modules/instance`，逐行讲解 | 阅读 |
| 12 | 流水线作业怎样安全地运行 Terraform | 阅读 |
| 13 | 每个初学者都会犯的错误 | 留着以后查 |
| 14 | 一页看完全部内容 | [速查表](TERRAFORM-CHEATSHEET.zh.md) |

**怎样阅读本页。** 图是会动的：小圆点沿着箭头移动，一遍遍重演整个过程。每张图的底部都说明了颜色的含义。名为**行**的表格
指向编辑器里显示的行号。每个命令块都说明在哪里运行。每一步结尾都有一个**速查**框；第 14 步和[速查表页面](TERRAFORM-CHEATSHEET.zh.md)
把它们汇总在一起。

---

## 第 1 步 — Terraform 是什么，用来做什么

**没有 Terraform 时**，一台新服务器就是一串点击：打开 vSphere Client，克隆模板，输入名称，选 2 个 CPU 和 4 GB 内存，选网络，
启动。下个月有人要做第二台*一模一样*的，却只记得一半的点击。没人能审查一次点击，也没人说得清上次之后改了什么。

**有了 Terraform**，你在一个文本文件里写下**应该存在什么**：“一台名为 `app-staging` 的虚拟机，2 个 CPU，4 GB 内存，在网络
`VLAN10` 上，从 `ubuntu-24.04-cloud` 克隆”。Terraform 读取文件，查看已经存在的东西，然后**只做缺少的部分**。这叫做
**基础设施即代码**（infrastructure as code）：服务器写在文件里，文件放在 git 里，对服务器的一次修改就是一次提交，在它发生之前
就有人能读到。

![一张图看懂 Terraform：你描述应该存在什么，它让现实变成那样](../diagrams/tf-01-idea.zh.svg)

三个想法构成了 Terraform：

| 想法 | 用大白话说 | 它带给你什么 |
| --- | --- | --- |
| **声明式** | 你说*要什么*，不说*怎么做*（“2 个 CPU”，而不是“点这里，再点那里”） | 同一个文件既用于第一次创建，也用于之后的每一次修改 |
| **幂等** | 用同一个文件再运行一次，什么都不改变 | 流水线可以在每次推送时安全地运行它：第二次运行会说 `No changes.` |
| **先 plan 再 apply** | 它总是先显示*将要*做什么，再去做 | 在任何真实的东西改变之前，你会先读到 `+ create`、`~ change` 或 `- destroy` |

**Terraform 用来做什么，不用来做什么。** Terraform 创建和修改**可以通过 API 创建的东西**：虚拟机、网络、DNS 名称、存储桶、
数据库、云平台的用户。它不负责在虚拟机*里面*安装软件：那是 **Ansible** 这类工具的工作。在实验环境里，工作是这样分工的，
一个工具接着一个工具（[把实验环境的站点装到 vSphere](CLOUD.zh.md)）：

| 工具 | 它的问题 | 在实验环境里 |
| --- | --- | --- |
| **Terraform** | “什么必须存在？” | 在 vSphere 里克隆模板：虚拟机、它的大小、它的地址 |
| **cloud-init** | “我是谁？”，只在第一次启动时问一次 | 创建用户 `deploy`，设置固定地址 |
| **Ansible** | “必须安装什么？” | Docker、MySQL、每晚的备份、监控代理 |

**Terraform 怎样和 vSphere（或任何东西）对话。** Terraform 本身不认识任何云平台。它会下载一个 **provider**，一个为某个 API
写的插件：vSphere 用 `vmware/vsphere`，AWS 用 `hashicorp/aws`，Azure 用 `hashicorp/azurerm`，本机磁盘上的文件用 `hashicorp/local`。
[Terraform Registry](https://registry.terraform.io) 上有成千上万个。语言始终一样，只有 provider 和它的资源名称会变。

**Terraform 是一个程序，不是服务器。** 它是一个可执行文件 `terraform`（Windows 上是 `terraform.exe`），在命令行里使用，就像
`git` 或 `docker` 一样。它没有窗口，也没有网页，而且不会一直运行：你输入一条命令，它完成工作，打印结果，然后退出。两次运行之间
它什么都不记得。它的记忆是**状态**，一个它在开始时读取、在结束时写入的文件（第 7 步）。

| | Terraform | vCenter、GitLab |
| --- | --- | --- |
| 它是什么 | 一个你运行的程序 | 一台一直开着的服务器 |
| 什么时候运行 | 只在一条命令（`plan`、`apply`……）运行期间，然后就停止 | 一直在运行，等待请求 |
| 在哪里运行 | 你在哪里启动它就在哪里：你的电脑，或者作业的容器 | 在它自己的机器上 |

**在 vSphere 上，Terraform 在哪里运行：在 `applab` 上，而且只在作业期间。** 它**没有**安装在任何一台虚拟机上。需要它的作业
（`infra:staging`、`<lab>:infra`）使用 Docker 镜像 `hashicorp/terraform:1.9`，镜像里已经带着这个程序。`applab` 上的实验环境
runner 用这个镜像启动一个容器，在里面运行 `terraform init`、`plan` 和 `apply`，作业结束时删除容器。镜像会留在 `applab` 的
Docker 里，所以下一个作业启动得更快。

| vSphere 上的虚拟机 | 有 Terraform 吗？ | 它在一次 Terraform 运行中的角色 |
| --- | --- | --- |
| `applab`（`10.10.0.10`） | **有，只在作业期间**，在一个之后会被删除的容器里 | 运行它；它发往 vCenter 的请求经过 pfSense 出去 |
| 公司的 GitLab | 没有 | 保存**状态**（📍 **deploy › Operate › Terraform states**），作业期间给它加锁 |
| vCenter（由你的服务商或 IT 团队运行） | 没有 | 接收请求，克隆模板 |
| `app-staging`、`app-demo` | 没有 | 它们是 Terraform **创建**出来的东西；上面不运行任何 Terraform |
| `pfsense` | 没有 | 让 `applab` 的请求出去，到达 vCenter |

要自己运行 Terraform（在你的电脑上，或在 `applab` 上），就安装它（第 3 步）。实验环境本身不需要这样做：作业会自带它。

> **速查 — 第 1 步**
> - 📜 **Terraform：** 你在 `.tf` 文件里描述什么必须存在；它让现实世界与之一致
> - 🔁 **幂等：** 同一个文件运行两次 = `No changes.`
> - 👀 **先 plan 再 apply：** 一定先读它将要做什么
> - 🧩 **分工：** Terraform 创建虚拟机；cloud-init 给它命名；Ansible 往里面装东西
> - 🖥️ **是程序，不是服务器：** 在 vSphere 上，它在 `applab` 上、作业的容器 `hashicorp/terraform:1.9` 里运行，只在作业期间

---

## 第 2 步 — Terraform 的十个词

在 Terraform 的每一页、每一条错误信息里，你都会遇到这些词：

| 词 | 意思 | 实验环境里的例子 |
| --- | --- | --- |
| **HCL** | `.tf` 文件的语言（HashiCorp Configuration Language）：块、`name = value`、`{ }` | `terraform/` 里的每个文件 |
| **configuration（配置）** | **一个文件夹**里所有的 `.tf` 文件，作为一个整体一起读取 | `terraform/vm/` |
| **provider** | 和某一个 API 对话的插件 | `vmware/vsphere` |
| **resource（资源）** | Terraform 创建、修改和删除的一样东西 | `vsphere_virtual_machine.vm` |
| **data source（数据源）** | Terraform 只**读取**的一样东西，为了找到它的 id | `data.vsphere_network.net` |
| **variable（变量）** | 配置的一个输入 | `var.name` = `app-staging` |
| **output（输出）** | 最后打印出来、或交给调用者的结果 | `output "ip"` |
| **module（模块）** | 被另一个文件夹使用的一个 `.tf` 文件夹，像一个函数 | `terraform/modules/instance` |
| **state（状态）** | Terraform 的记忆：哪个真实对象属于哪个资源 | 保存在 GitLab 里，每个环境一份 |
| **plan / apply** | plan = “会改变什么”；apply = “去做” | 作业 `infra:staging`、`<lab>:infra` |

后面还会遇到两个词：**backend（后端）**是状态保存的*地方*（一个本地文件，或 GitLab）；**root module（根模块）**是你运行
`terraform` 的那个文件夹（`terraform/vm`），与它所调用的模块相对。

> **速查 — 第 2 步**
> - 🧱 **resource** = 创建 · **data** = 读取 · **variable** = 输入 · **output** = 结果
> - 📁 **一个文件夹 = 一份配置**：其中所有 `.tf` 文件一起读取，顺序无关
> - 🧠 **state** = 记忆；**backend** = 记忆存放的地方
> - 📦 **module** = 被另一个文件夹复用的文件夹，有输入也有输出

---

## 第 3 步 — 在电脑上装好 Terraform

两种方式**选一种**。实验环境的流水线使用镜像 `hashicorp/terraform:1.9`，所以你需要 1.9 或更新的版本。

**方式 A — 安装它。** 在**你的 Windows 电脑**上，打开 PowerShell：

```powershell
winget install --id Hashicorp.Terraform -e
```

关闭再重新打开 PowerShell，然后：

```powershell
terraform version
```

它会打印 `Terraform v1.x.y` 以及你的平台。在**一台 Linux 虚拟机**上（Ubuntu，比如 `applab`），使用 HashiCorp 自己的软件包仓库：

```bash
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
terraform version
```

**方式 B — 不安装，用 Docker Desktop。** 实验环境的电脑上已经有 Docker。在**你的 Windows 电脑**上，在 PowerShell 里定义一个
简短的命令 `tf`，它在当前文件夹里运行和流水线相同的镜像：

```powershell
function tf { docker run --rm -it -v "${PWD}:/work" -w /work hashicorp/terraform:1.9 @args }
```

```powershell
tf version
```

这个函数在你关闭 PowerShell 之前一直有效。下文中，如果你选了方式 B，凡是页面写 `terraform` 的地方都输入 `tf`。

**你的编辑器。** 在 VS Code 里安装扩展 **HashiCorp Terraform**：它给 `.tf` 文件着色，补全资源和参数的名称，并在你输入时显示错误。

> **速查 — 第 3 步**
> - 🪟 **Windows：** `winget install --id Hashicorp.Terraform -e`
> - 🐧 **Ubuntu：** HashiCorp 的 apt 仓库，然后 `sudo apt install terraform`
> - 🐳 **不安装：** `docker run --rm -it -v "${PWD}:/work" -w /work hashicorp/terraform:1.9 …`
> - ✅ **检查：** `terraform version` 显示 1.9 或更新

---

## 第 4 步 — 你的第一个 Terraform 文件，逐行讲解

你要写一份配置，它在磁盘上创建**一个文本文件**。它没有任何危害，不需要任何账号，却展示了实验环境虚拟机所需的每一个概念：
一个 provider、一个变量、一个资源、一个输出。

在**你的电脑**上，建一个文件夹并进入它：

```powershell
mkdir $HOME\tf-hello; cd $HOME\tf-hello
```

在里面创建一个名为 `main.tf` 的文件，内容一字不差地写成这样：

```hcl
# My first configuration: one text file, made by Terraform.
terraform {
  required_version = ">= 1.9"

  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
  }
}

variable "name" {
  description = "Who the file says hello to"
  type        = string
  default     = "lab"
}

resource "local_file" "hello" {
  filename = "${path.module}/hello.txt"
  content  = "Hello, ${var.name}!\n"
}

output "file" {
  value = local_file.hello.filename
}
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `# My first …` | **注释**：给人看的说明。Terraform 会跳过一行中 `#`（或 `//`）之后的所有内容 |
| 2 | `terraform {` | 打开 **`terraform` 块**：Terraform 自身的设置，而不是要创建的东西 |
| 3 | `required_version = ">= 1.9"` | 拒绝用比 1.9 更旧的 Terraform 运行。`name = value` 这样的一行叫做**参数**（argument） |
| 5 | `required_providers {` | 一个**嵌套块**：这个文件夹需要的 provider 列表。嵌套块没有 `=` |
| 6 | `local = {` | provider 的**本地名称**：`local`。它的资源都叫 `local_…` |
| 7 | `source = "hashicorp/local"` | 从哪里下载它：Terraform Registry 上，发布者 `hashicorp` 的 provider `local` |
| 8 | `version = "~> 2.5"` | 接受哪些版本。`~> 2.5` 表示“2.5 或更新，但低于 3.0”：接受修复，不接受破坏性变更 |
| 9–11 | `}` | 每个 `{` 都由一个 `}` 关闭。缩进（2 个空格）是给人看的；`terraform fmt` 会替你调整 |
| 13 | `variable "name" {` | 一个名为 `name` 的**输入**。其他行用 `var.name` 读取它 |
| 14 | `description = …` | 给人看的一句话；Terraform 询问缺少的值时会显示它 |
| 15 | `type = string` | 值必须是文本。其他类型：`number`、`bool`、`list(…)`、`map(…)`、`object({…})` |
| 16 | `default = "lab"` | 没人给值时使用的值。**没有 default 的变量是必填的** |
| 19 | `resource "local_file" "hello" {` | 一个**资源**：Terraform 创建并管理的东西。`local_file` 是它的**类型**（provider `local` + 种类 `file`）；`hello` 是它的**本地名称**，只在代码内部使用 |
| 20 | `filename = "${path.module}/hello.txt"` | 文件写到哪里。`"…${…}…"` 是一个**模板**：`${ }` 里的表达式会被替换成它的值。`path.module` 是这个文件夹 |
| 21 | `content = "Hello, ${var.name}!\n"` | 往里面写什么。`var.name` 读取第 13 行的变量；`\n` 是换行 |
| 24 | `output "file" {` | 一个**结果**，在 `apply` 之后打印 |
| 25 | `value = local_file.hello.filename` | 读取第 19 行资源的一个属性：`<类型>.<名称>.<属性>` |

![逐个部分读懂一个 Terraform 块](../diagrams/tf-03-anatomy.zh.svg)

**你刚才用到的三条 HCL 规则。** 文本写在双引号 `"…"` 里；数字和 `true`/`false` 不用。每个块的形状都是
`类型 "标签" "标签" { … }`，根据类型有零个、一个或两个标签。还有，**块的顺序无关紧要**：Terraform 读取文件夹里的每个 `.tf`
文件，然后根据引用自己算出顺序（`local_file.hello` 被输出用到，所以先创建它）。

> **速查 — 第 4 步**
> - 🧱 **块：** `类型 "标签" "标签" { … }` · **参数：** `name = value` · **注释：** `#`
> - 🔗 **读取一个值：** `var.<名称>` · `<类型>.<名称>.<属性>` · `"文本 ${表达式}"`
> - 📌 **固定 provider：** `source = "hashicorp/local"`、`version = "~> 2.5"`
> - ✅ **记住：** 块的顺序无关紧要；引用决定工作的顺序

---

## 第 5 步 — 工作流程：init、plan、apply、destroy

![Terraform 的工作流程：编写、init、plan、apply](../diagrams/tf-02-workflow.zh.svg)

下面所有命令都在**你的电脑**上、文件夹 `tf-hello` 里运行。输出取自 Terraform 1.9.8 和 provider `hashicorp/local` 2.9.1，并做了删减（`…`）；你看到的会是你自己的版本号和 id。

**1. `terraform init`：做好准备。** 它读取 `terraform` 块，把 provider 下载到隐藏文件夹 `.terraform/`，并写入
`.terraform.lock.hcl`，记录所选的确切版本和它的校验值。每个文件夹运行一次；添加了 provider 或模块之后再运行一次。

```powershell
terraform init
```

```text
Initializing the backend...
Initializing provider plugins...
- Finding hashicorp/local versions matching "~> 2.5"...
- Installing hashicorp/local v2.…
…
Terraform has been successfully initialized!
```

**2. `terraform fmt` 和 `terraform validate`：整理和检查。** `fmt` 用标准格式重写文件（对齐 `=`，两个空格缩进）。`validate`
检查语法和名称，不碰任何真实的东西。

```powershell
terraform fmt
terraform validate
```

```text
Success! The configuration is valid.
```

**3. `terraform plan`：三思而后行。** Terraform 比较三样东西：**代码**、**状态**（目前是空的）和**现实世界**。它打印出它会做
什么，但什么都不做。

```powershell
terraform plan
```

```text
Terraform will perform the following actions:

  # local_file.hello will be created
  + resource "local_file" "hello" {
      + content              = <<-EOT
            Hello, lab!
        EOT
      + filename             = "./hello.txt"
      + id                   = (known after apply)
      …
    }

Plan: 1 to add, 0 to change, 0 to destroy.

Changes to Outputs:
  + file = "./hello.txt"
```

`+` 表示*创建*。`(known after apply)` 是一个现在还没人知道的值（这里是根据内容计算出的 id）：这很正常，不是错误。

**4. `terraform apply`：去做。** 它重新生成一份 plan，显示出来，然后询问。只有输入 `yes` 才会继续。

```powershell
terraform apply
```

```text
…
Do you want to perform these actions?
  Enter a value: yes

local_file.hello: Creating...
local_file.hello: Creation complete after 0s [id=…]

Apply complete! Resources: 1 added, 0 changed, 0 destroyed.

Outputs:

file = "./hello.txt"
```

打开 `hello.txt`：里面写着 `Hello, lab!`。它旁边多了一个新文件 `terraform.tfstate`：这就是**状态**（第 7 步）。

**5. 再运行一次。** 同样的文件，同样的世界：

```powershell
terraform apply
```

```text
local_file.hello: Refreshing state... [id=…]

No changes. Your infrastructure matches the configuration.
…
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

这就是**幂等**。实验环境的作业正是因此在每次流水线中都运行 Terraform：第二次运行只花几秒钟，什么都不改变。

**6. `terraform destroy`：删除这个文件夹创建的一切。** 它显示一份全是 `-` 的 plan，并要求输入 `yes`。

```powershell
terraform destroy
```

```text
Plan: 0 to add, 0 to change, 1 to destroy.
…
Destroy complete! Resources: 1 destroyed.
```

`hello.txt` 不见了。再运行一次 `terraform apply` 把它找回来：第 6 步要用到它。

> **速查 — 第 5 步**
> - 📦 **`init`：** 每个文件夹一次；下载 provider；写入 `.terraform/` 和 `.terraform.lock.hcl`
> - 🧹 **`fmt` · `validate`：** 格式 · 语法；不碰任何真实的东西
> - 👀 **`plan`：** 比较代码、状态和现实世界；什么都不改
> - ✍️ **`apply`：** 显示 plan，等你输入 `yes`，然后执行 · **`destroy`：** 删除它创建的一切

---

## 第 6 步 — 读懂 plan

plan 会在它要碰的每样东西前面放一个符号。学会这五个符号；它们就是“安静的流水线”和“丢失的数据库”之间的全部区别。

![读懂 plan：每样东西前面的符号](../diagrams/tf-06-plan.zh.svg)

**亲眼看一次替换。** 在命令行上给变量另一个值：

```powershell
terraform plan -var="name=Lab"
```

```text
  # local_file.hello must be replaced
-/+ resource "local_file" "hello" {
      ~ content              = <<-EOT # forces replacement
          - Hello, lab!
          + Hello, Lab!
        EOT
      ~ id                   = "…" -> (known after apply)
      …
    }

Plan: 1 to add, 0 to change, 1 to destroy.
```

`-/+` 和 `# forces replacement`：这个 provider 不能原地修改文件内容，所以它删除文件，再写一个新的。对一个文本文件来说，这没问题。
**对一台虚拟机来说，替换意味着一块全新的空磁盘**：实验环境的数据库就在那块磁盘上。所以实验环境的作业在 apply 之前会先读 plan，
一看到删除就停下（第 12 步）。

**看一次漂移。** 在资源管理器里手动删掉 `hello.txt`，然后：

```powershell
terraform plan
```

Terraform 发现文件不见了（在 Terraform 之外做的修改，叫做**漂移**，drift），于是计划 `+ create` 把它找回来。在 vSphere 里有人
手动改了一台虚拟机时，也是一样：下一次 plan 会显示怎样把它改回文件描述的样子。

**读 plan 的三种方式。**

| 怎么读 | 命令 | 什么时候用 |
| --- | --- | --- |
| 在屏幕上 | `terraform plan` | 学习和编写的时候 |
| 先保存，再**原样**应用 | `terraform plan -out=tfplan`，然后 `terraform apply tfplan` | 在流水线里：应用的正是显示过的那份，不会是更新的 |
| 以 JSON 形式，给脚本读 | `terraform show -json tfplan` | 自动数出删除的数量（实验环境用 `jq` 做这件事） |

> **速查 — 第 6 步**
> - ➕ **`+`** 创建 · 🔧 **`~`** 原地修改 · ♻️ **`-/+`** 替换 · ❌ **`-`** 销毁
> - 🧮 **最后一行：** `Plan: A to add, C to change, D to destroy.` — 先看 D
> - ⚠️ **`# forces replacement`** 指出导致替换的那个参数
> - 🌊 **漂移：** 手动做的修改；下一次 plan 会把它改回来

---

## 第 7 步 — 状态：Terraform 的记忆

在编辑器里打开 `terraform.tfstate`。它是 JSON。删减后：

```json
{
  "version": 4,
  "terraform_version": "1.9.…",
  "serial": 3,
  "resources": [
    {
      "mode": "managed",
      "type": "local_file",
      "name": "hello",
      "instances": [ { "attributes": { "filename": "./hello.txt", "content": "Hello, lab!\n", "id": "…" } } ]
    }
  ]
}
```

**状态用来做什么。** 它把代码里的每个资源（`local_file.hello`）和一个真实对象（这个文件；在实验环境里，是 vSphere id 为 `42…`
的那台虚拟机）连接起来。没有它，Terraform 就不知道 vSphere 里的虚拟机 `app-staging` 是*它自己的*：它会尝试再创建一台。

**关于状态的四条规则。**

| 规则 | 为什么 |
| --- | --- |
| **绝不手动编辑** | 用 `terraform state …` 命令；状态坏了，Terraform 就会忘记已经存在的东西 |
| **绝不提交到 git** | 它以明文保存每个属性，包括密码（`sensitive` 只是在屏幕上隐藏它们） |
| **绝不删除** | Terraform 会以为什么都不存在，然后在旧的旁边把一切重新创建一遍 |
| **每个环境一份状态** | `staging` 和 `demo` 绝不能共用一份：给其中一个做的 plan 会删掉另一个 |

**读取状态的命令。** 在 `tf-hello` 里试试：

```powershell
terraform state list
terraform state show local_file.hello
terraform output
```

`state list` 打印 `local_file.hello`；`state show` 打印它的属性；`output` 再次打印输出。

**实验环境把状态放在哪里：GitLab。** 笔记本上的状态会随笔记本一起丢失，而且两个人可能同时执行 apply。所以
`terraform/vm/main.tf` 写的是 `backend "http" {}`，由作业提供一个**保存在 GitLab 里的状态**的地址，每个环境一份
（📍 **deploy › Operate › Terraform states**：`staging`、`demo`）。作业使用一份状态时，GitLab 会**锁住**它：第二个作业会等待，
或以 `Error acquiring the state lock` 失败，绝不会同时写入。

> **速查 — 第 7 步**
> - 🧠 **状态** = 哪个真实对象对应哪个资源；JSON 格式，明文保存机密
> - 🚫 **绝不：** 编辑、提交、删除它，或在环境之间共用
> - 🔍 **读取它：** `terraform state list` · `terraform state show <地址>` · `terraform output`
> - 🦊 **实验环境：** `backend "http" {}`，GitLab 里每个环境一份状态，作业运行期间加锁

---

## 第 8 步 — 变量：输入、类型、检查

实验环境用同一个文件夹 `terraform/vm` 创建**每一台**虚拟机；只有输入不同。在 `tf-hello` 里练习一下。像实验环境那样把变量放到
单独的文件里：把 `variable "name"` 块从 `main.tf` 里剪切出来，连同一个检查，放进新文件 `variables.tf`：

```hcl
variable "name" {
  description = "Who the file says hello to: lower case letters only"
  type        = string
  default     = "lab"

  validation {
    condition     = can(regex("^[a-z]+$", var.name))
    error_message = "name: lower case letters only, like lab or staging."
  }
}

variable "greeting" {
  description = "The first word of the file"
  type        = string
  sensitive   = false
}
```

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 6 | `validation {` | 在任何 plan 之前运行的**检查**。值不对时，Terraform 带着你自己写的信息停下 |
| 7 | `condition = can(regex("^[a-z]+$", var.name))` | 文本不匹配时 `regex` 会失败；`can(…)` 把“失败”变成 `false`，把“成功”变成 `true` |
| 8 | `error_message = …` | 条件为 `false` 时打印的句子 |
| 12 | `variable "greeting" {` | 第二个输入，**没有 default**：它是**必填的** |
| 15 | `sensitive = false` | 对密码设为 `true`：Terraform 就会打印 `(sensitive value)` 代替它 |

在 `main.tf` 里使用新变量：`content = "${var.greeting}, ${var.name}!\n"`。现在 `terraform plan` 会询问 `greeting`（它没有 default）。
用 Ctrl+C 停下：给值有更好的方法。

**给值的五种方式，从弱到强**（强的覆盖弱的）：

| # | 在哪里 | 例子 |
| --- | --- | --- |
| 1 | `variable` 块里的 `default` | `default = "lab"` |
| 2 | 环境变量 **`TF_VAR_<名称>`** | `$env:TF_VAR_greeting = "Hello"`（PowerShell），`export TF_VAR_greeting=Hello`（bash） |
| 3 | 文件夹里的 **`terraform.tfvars`** 文件，自动读取 | `greeting = "Hello"` |
| 4 | **`*.auto.tfvars`** 文件，自动读取，按字母顺序 | `dev.auto.tfvars` |
| 5 | 命令行上的 `-var` 或 `-var-file` | `terraform plan -var="greeting=Hi" -var-file=prod.tfvars` |

试试方式 2 和方式 5：

```powershell
$env:TF_VAR_greeting = "Hello"
terraform plan
terraform plan -var="name=Lab1"
```

第一个 plan 不再询问就能运行，并显示 `No changes.`：文件内容仍然是 `Hello, lab!`。第二个被你的检查拦下：
`Error: Invalid value for variable … name: lower case letters only, like lab or staging.`（不允许数字 `1` 和大写字母）。

**实验环境只用方式 2。** 作业从不写 `.tfvars` 文件：`scripts/lib.sh` 把 `site.env`、`clients/<lab>/instance.yml` 和 CI/CD 变量
变成 `TF_VAR_name`、`TF_VAR_vm`、`TF_VAR_vsphere`……类型为 `object` 的变量接收一段 JSON 文本：
`TF_VAR_vm='{"ip":"10.10.0.20","cpu":2,…}'`。

> **速查 — 第 8 步**
> - 🔤 **类型：** `string` `number` `bool` `list(string)` `map(string)` `object({ … })` `optional(类型, 默认值)`
> - ❗ **没有 `default`** = 必填 · **`validation {}`** = 你自己的检查 · **`sensitive = true`** = 屏幕上隐藏
> - 🏆 **谁说了算：** `-var` > `*.auto.tfvars` > `terraform.tfvars` > `TF_VAR_…` > `default`
> - 🦊 **实验环境：** 只用 `TF_VAR_…`，由 `scripts/lib.sh` 导出；object 用 JSON

---

## 第 9 步 — 八种块，以及表达式

每个 `.tf` 文件都由这八种块组成。你已经用过五种；实验环境八种都用到了。

![八种块，以及每一种回答的问题](../diagrams/tf-04-blocks.zh.svg)

| 块 | 标签 | 别处怎么读取 | 例子 |
| --- | --- | --- | --- |
| `terraform` | 无 | — | `terraform { required_version = ">= 1.9" }` |
| `provider` | provider 的名称 | — | `provider "vsphere" { … }` |
| `variable` | 它的名称 | `var.<名称>` | `variable "vm" { type = object({ … }) }` |
| `locals` | 无 | `local.<名称>` | `locals { netplan = yamlencode({ … }) }` |
| `data` | 类型、名称 | `data.<类型>.<名称>.<属性>` | `data "vsphere_network" "net" { name = "VLAN10" }` |
| `resource` | 类型、名称 | `<类型>.<名称>.<属性>` | `resource "vsphere_virtual_machine" "vm" { … }` |
| `module` | 它的名称 | `module.<名称>.<输出>` | `module "instance" { source = "../modules/instance" }` |
| `output` | 它的名称 | （由调用者）`module.<m>.<名称>` | `output "ip" { value = var.vm.ip }` |

**`resource` 还是 `data`？** `resource` 是**拥有的**：Terraform 创建它、修改它，也可能删除它。`data` 是**借来的**：它已经存在
（数据中心、网络、模板），Terraform 只是查出它的 id，从不碰它。删掉一个 `data` 块不会删除任何真实的东西。

**表达式：`=` 右边可以写什么。**

| 种类 | 例子 | 得到 |
| --- | --- | --- |
| 文本、数字、布尔 | `"VLAN10"`、`2`、`true` | 它自己 |
| 列表、map/object | `["10.10.0.1"]`、`{ ip = "10.10.0.20", cpu = 2 }` | 它自己 |
| 引用 | `var.vm.cpu`、`data.vsphere_datacenter.dc.id` | 来自别处的值 |
| 模板 | `"${var.vm.ip}/${var.vm.prefix_len}"` | `"10.10.0.20/24"` |
| 条件 | `var.vsphere.folder == "" ? null : var.vsphere.folder` | “如果为空，就不放文件夹；否则放那个文件夹” |
| 函数调用 | `max(40, 10)`、`base64encode("…")` | `40`、base64 编码后的文本 |

**`null`** 表示“就当这个参数没写”。实验环境用到的函数（任何一个都可以在 `terraform console` 里试，用 `exit` 退出）：

| 函数 | 做什么 | 例子 |
| --- | --- | --- |
| `yamlencode(x)` | 把一个值写成 YAML 文本 | netplan 文件和 cloud-init 文本 |
| `join(sep, list)` | 用分隔符把文本粘在一起 | `join("\n", ["#cloud-config", "…"])` |
| `trimspace(s)` | 去掉两端的空格和换行 | 从文件里读出的 SSH 密钥 |
| `base64encode(s)` | 把文本编码成 base64 | 交给 vSphere 的 `user-data` |
| `sha256(s)` | 一段文本的指纹 | 文本一变，指纹就变 |
| `substr(s, start, len)` | 文本的一段 | 指纹的前 8 个字符 |
| `max(a, b)` | 较大的数 | 磁盘：绝不比模板的小 |
| `regex(re, s)` / `can(x)` | 匹配一个模式 / “这样行得通吗？” | `variables.tf` 里的检查 |

**一个元参数：`lifecycle`。** 任何资源都可以包含一个 `lifecycle { … }` 块，改变 Terraform 对待它的方式。
`ignore_changes = [a, b]`：忽略这些参数上的差异。`prevent_destroy = true`：任何删除它的 plan 都会失败。
`create_before_destroy = true`：替换时先创建新的。实验环境用的是第一个（第 11 步）。

> **速查 — 第 9 步**
> - 🧱 **8 种块：** terraform · provider · variable · locals · data · resource · module · output
> - 🔗 **读取：** `var.x` · `local.x` · `data.T.N.attr` · `T.N.attr` · `module.M.out`
> - 🏷️ **resource** = 拥有，可能被删除 · **data** = 借来，从不碰
> - 🧪 **试表达式：** `terraform console`

---

## 第 10 步 — 实验环境的根目录：`terraform/vm`，逐行讲解

现在看真东西。`repos/deploy-cloud/terraform/` 里有两个文件夹：

```text
terraform/
├── vm/                    根目录：作业在这里运行 terraform
│   ├── main.tf            terraform 块、provider、一次模块调用、两个输出
│   └── variables.tf       输入，由 scripts/lib.sh 以 TF_VAR_… 的形式给出
└── modules/
    └── instance/          模块：怎样创建「一台」虚拟机（staging 和每个实验室都用它）
        ├── versions.tf
        ├── variables.tf
        ├── main.tf
        └── outputs.tf
```

为什么分成两个文件夹？`vm/` 知道东西从**哪里**来（GitLab 里的状态、vCenter 账号）；`instance/` 知道虚拟机**怎么**创建。
同一个 `vm/` 文件夹创建 `app-staging` 和 `app-demo`：变的只有输入和状态的名称。下面是一个值（CPU 数量）从 git 到 vSphere 的
传递过程：

![一个值怎样传递：虚拟机的 CPU 数量，从 git 到 vSphere](../diagrams/tf-05-values.zh.svg)

### `terraform/vm/main.tf`

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–5 | `# The VM of ONE environment…` | 注释：所有环境共用一个根目录；环境由变量 `name` 决定；每个环境有自己的状态；Terraform 只管虚拟机（存储桶手动创建，MySQL 由 Ansible 安装） |
| 6 | `terraform {` | Terraform 自身的设置 |
| 7 | `required_version = ">= 1.9"` | 作业的镜像是 `hashicorp/terraform:1.9`；更旧的版本会被拒绝 |
| 10 | `backend "http" {}` | 状态放在一个 HTTP 地址后面。这个块**故意是空的**：地址、登录和锁都来自环境变量（`TF_HTTP_…`，第 12 步），所以 git 里不写任何 URL 和令牌 |
| 12–17 | `required_providers { vsphere = { source = "vmware/vsphere", version = "~> 2.10" } }` | 一个 provider，VMware 官方的，2.10 起的任何 2.x 版本 |
| 21 | `provider "vsphere" {` | 怎样连上 vCenter |
| 22 | `vsphere_server = var.vsphere_server` | 它的地址，来自 `site.env` 的 `VSPHERE_SERVER` |
| 23–24 | `user = …`、`password = …` | 为 Terraform 创建的 vSphere 账号 `terraform`，来自 CI/CD 变量 `VSPHERE_USER` 和 `VSPHERE_PASSWORD`：绝不写进 git |
| 25 | `allow_unverified_ssl = …` | 只有当 vCenter 显示的证书没有任何机构签发时才设为 `true` |
| 28 | `module "instance" {` | 调用模块：“用这些输入创建一台虚拟机” |
| 29 | `source = "../modules/instance"` | 模块就是一个文件夹；这个路径相对于 `vm/` |
| 31–34 | `name = var.name`、`vm = var.vm`、… | 把根目录的输入原样交给模块的输入 |
| 37–39 | `output "name" { value = module.instance.name }` | 最后打印虚拟机的名称，读自模块的输出 |
| 41–43 | `output "ip" { value = module.instance.ip }` | 打印它的地址 |

### `terraform/vm/variables.tf`

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–8 | `variable "name"` + `validation` | 文本；必须匹配 `^app-[a-z0-9][a-z0-9-]*$`：`app-staging` 能通过，`App_Staging` 会在调用 vCenter 之前就让作业停下 |
| 10–21 | `variable "vm"`，`type = object({ ip, prefix_len, gateway, dns, cpu, memory_mb, disk_gb })` | 一个值里装着地址和大小。`object` 列出每个字段和它的类型：缺字段、或在要数字的地方给了文本，plan 都会停下 |
| 23–34 | `variable "vsphere"`，`object({ datacenter, cluster, … folder = optional(string, "") })` | vSphere 把虚拟机放在哪里：`site.env` 里的七个名称，以及文件夹（`VSPHERE_FOLDER`）。`optional(string, "")`：这个字段可以不写，不写时就是 `""` |
| 36–39 | `variable "deploy_ssh_public_key"` | 部署密钥的**公钥**一半；作业根据私钥计算出它 |
| 41–49 | `vsphere_server`、`vsphere_user` | 文本，没有 default：必填 |
| 51–55 | `variable "vsphere_password"` … `sensitive = true` | 在 plan 和日志里，Terraform 打印 `(sensitive value)` 代替密码 |
| 57–61 | `vsphere_allow_unverified_ssl`，`type = bool`，`default = false` | 除非你另有说明，否则用安全的值 |

> **速查 — 第 10 步**
> - 📁 **根目录 `terraform/vm`：** backend、provider、一个 `module "instance"`、两个输出
> - 🕳️ **`backend "http" {}` 故意是空的：** 地址和令牌来自 `TF_HTTP_…`
> - 🔐 **机密：** 用户和密码来自 CI/CD 变量；密码上有 `sensitive = true`
> - 🧪 **`validation`：** 名称不对时，在调用 vCenter 之前作业就停下

---

## 第 11 步 — 实验环境的模块：`terraform/modules/instance`，逐行讲解

### `versions.tf`、`variables.tf`、`outputs.tf`

| 文件 · 行 | 代码 | 意思 |
| --- | --- | --- |
| `versions.tf` 1–9 | `terraform { required_version …, required_providers { vsphere … } }` | 模块和根目录一样，要说明它需要哪些 provider。它**没有** `backend`，也**没有** `provider` 块：它们属于根目录 |
| `variables.tf` 1–30 | `name`、`vm`、`vsphere` | 和根目录相同的三个输入；第 26–27 行的注释说明了 `network` 和 `template` 是什么 |
| `variables.tf` 32–36 | `variable "deploy_user"`，`default = "deploy"` | 虚拟机唯一的用户。根目录不传它，所以使用默认值 |
| `variables.tf` 38–41 | `deploy_ssh_public_key` | 描述里写着“绝不是私钥” |
| `outputs.tf` 1–3 | `output "name" { value = vsphere_virtual_machine.vm.name }` | 名称，读自资源：资源存在后才知道 |
| `outputs.tf` 5–7 | `output "ip" { value = var.vm.ip }` | 地址是我们固定的，所以直接读输入 |

### `main.tf`，第 1 部分：`locals`（第 1–68 行）

第 1–6 行是注释：虚拟机从 Ubuntu 24.04 cloud 模板克隆，并在第一次启动时由 **cloud-init** 配置，cloud-init 读取一段叫
**user-data** 的文本。第 8–68 行把这段文本作为本地值计算出来，只计算一次。

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 8 | `locals {` | 根据输入计算出的值，用 `local.<名称>` 读取 |
| 10 | `netplan = yamlencode({` | 把一个 netplan 文件（Ubuntu 的网络设置）构造成一个值，再写成 YAML |
| 14–21 | `lan = { match = { name = "en*" }, dhcp4 = false, … }` | 名称以 `en` 开头的网卡使用固定地址：不用 DHCP |
| 18 | `addresses = ["${var.vm.ip}/${var.vm.prefix_len}"]` | 一个模板：`"10.10.0.20/24"` |
| 19 | `routes = [{ to = "default", via = var.vm.gateway }]` | 其他所有流量都经过网关（pfSense） |
| 20 | `nameservers = { addresses = var.vm.dns }` | DNS 服务器：一个 `list(string)` |
| 27 | `userdata = join("\n", [` | user-data 是用换行粘起来的两段…… |
| 28 | `"#cloud-config",` | ……第一行是 cloud-init 要求的…… |
| 29 | `yamlencode({` | ……然后是设置，由 Terraform 写成 YAML：没有引号问题，连 SSH 密钥也没问题 |
| 30–31 | `hostname = var.name`、`manage_etc_hosts = true` | 虚拟机自己的名称 |
| 33–40 | `users = [{ name = var.deploy_user, … ssh_authorized_keys = [trimspace(…)] }]` | 一个用户 `deploy`，属于 `sudo` 组，没有密码（`lock_passwd = true`），一把 SSH 密钥。列表里没有 `"default"`，所以没有 `ubuntu` 账号 |
| 41–43 | `ssh_pwauth = false`、`disable_root = true`、`package_update = false` | 不允许密码登录，不允许 `root` 登录；更新软件包是 Ansible 的工作 |
| 44–61 | `write_files = [ … ]` | 第一次启动时写入的三个文件：一个 SSH 加固文件，一个阻止 cloud-init 重写网络的文件，以及第 10 行的 netplan（`content = local.netplan`） |
| 62–65 | `runcmd = [ ["rm", "-f", …], ["netplan", "apply"] ]` | 第一次启动时的两条命令：删除 cloud-init 自己的网络文件，应用我们的 |

### `main.tf`，第 2 部分：`data` 数据源（第 70–98 行）

六次查询。每一次都把你在 `site.env` 里写的**名称**变成 vSphere 需要的 **id**。Terraform 一个都不创建，也从不修改它们。

| 行 | 块 | 找到什么 | 用来做什么 |
| --- | --- | --- | --- |
| 71–73 | `data "vsphere_datacenter" "dc"` | 数据中心，按名称 | 其余五个的 `datacenter_id` |
| 75–78 | `data "vsphere_compute_cluster" "cluster"` | 集群 | （查一下，让错误的名称尽早失败） |
| 80–83 | `data "vsphere_resource_pool" "pool"` | 资源池 | 虚拟机的 `resource_pool_id` |
| 85–88 | `data "vsphere_datastore" "ds"` | 数据存储 | 磁盘放在哪里 |
| 90–93 | `data "vsphere_network" "net"` | 端口组 `VLAN10` | 虚拟机的网卡 |
| 95–98 | `data "vsphere_virtual_machine" "template"` | 模板 `ubuntu-24.04-cloud` | 克隆的来源、客户机类型、固件、磁盘大小 |

第 77 行 `datacenter_id = data.vsphere_datacenter.dc.id` 是一个引用：Terraform 先读取数据中心，因为其他几个需要它的 id。
名称错了一个字母，就会在这里失败，错误信息里带着这个名称。

### `main.tf`，第 3 部分：`resource`（第 100–153 行）

这份配置唯一**拥有**的东西：一台虚拟机。

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 101 | `resource "vsphere_virtual_machine" "vm" {` | 一台虚拟机；在代码里它叫 `vsphere_virtual_machine.vm` |
| 102 | `name = var.name` | 它在 vSphere 里的名称：`app-staging` |
| 103 | `annotation = "App Lab: ${var.name}. Created by Terraform…"` | vSphere Client 里显示的备注：“不要手动修改” |
| 104–105 | `resource_pool_id = data…pool.id`、`datastore_id = data…ds.id` | 来自查询的 id |
| 106 | `folder = var.vsphere.folder == "" ? null : var.vsphere.folder` | 一个**条件**：没给文件夹 → `null` → “就当没写”：虚拟机去数据中心的根目录 |
| 107–108 | `num_cpus = var.vm.cpu`、`memory = var.vm.memory_mb` | 大小，来自 `site.env` 或 `instance.yml` |
| 109–111 | `guest_id`、`firmware`、`scsi_type` = 模板的 | 复制模板自己的设置，让克隆像模板一样启动 |
| 115 | `wait_for_guest_net_timeout = 5` | 最多等 5 分钟，让 VMware Tools 报告地址；之后由 Ansible 等待 SSH |
| 117–120 | `network_interface { network_id = …, adapter_type = …[0] }` | 一块网卡，在 `VLAN10` 上，类型与模板相同。`[0]` 取列表的第一项 |
| 124–126 | `cdrom { client_device = true }` | 保留一个光驱：vSphere 通过它把 user-data 交给虚拟机 |
| 128–132 | `disk { label = "disk0", size = max(var.vm.disk_gb, …template.disks[0].size), thin_provisioned = true }` | 一块磁盘，绝不比模板的小；精简置备：写满多少才占多少空间 |
| 134–137 | `clone { template_uuid = data…template.id }` | **这就是 vSphere Client 里的“克隆模板”**。没有 `customize {}`：这部分工作由 cloud-init 来做 |
| 140–146 | `vapp { properties = { "instance-id" = …, "hostname" = …, "user-data" = base64encode(local.userdata) } }` | Ubuntu cloud 镜像在第一次启动时读取的三个值。`instance-id` 里带有 user-data 的指纹（`substr(sha256(…), 0, 8)`） |
| 148–152 | `lifecycle { ignore_changes = [clone, vapp] }` | 第一次启动之后，这两项就用完了：以后再改它们对虚拟机没有作用，所以 Terraform **不能**因为它们而计划替换。要重新配置虚拟机，用 Ansible |

**为什么 `ignore_changes` 和你有关。** 没有第 151 行，`PROD_DEPLOY_SSH_KEY` 换了新的 SSH 密钥就会改变 user-data，也就改变了
`vapp` 块，于是每次 plan 都会显示一个修改，可它对一台已经启动过的虚拟机毫无作用。更糟的是，`site.env` 里换了新模板会改变
`clone` 块，而新的克隆意味着 `-/+ must be replaced`：一台新虚拟机，一块空磁盘，数据库丢失。有了第 151 行，两种情况都得到
`No changes.`；Ansible 在运行中的虚拟机上更换密钥，新模板只用于之后创建的虚拟机。

> **速查 — 第 11 步**
> - 🧮 **`locals`：** netplan + cloud-init user-data，用 `yamlencode`、`join`、`trimspace` 构造
> - 🔎 **6 个 `data`：** 数据中心、集群、资源池、数据存储、网络、模板：名称 → id，从不修改
> - 🖥️ **1 个 `resource`：** 虚拟机：大小、网络、磁盘、`clone`、`vapp`
> - 🛡️ **`lifecycle.ignore_changes = [clone, vapp]`：** 首次启动的设置永远不会导致新建虚拟机

---

## 第 12 步 — 流水线作业怎样安全地运行 Terraform

没有人在实验环境的虚拟机上手动运行 `terraform apply`。作业 `infra:staging`（每次推送到 `main` 时）和作业 `<lab>:infra`
（点击 `<lab>:lancer` 之后）都在镜像 `hashicorp/terraform:1.9` 里调用 `scripts/lib.sh` 的同一个函数 `vm_terraform`。

![vm_terraform 在一个作业里做的八个步骤](../diagrams/tf-07-pipeline.zh.svg)

| `lib.sh` 的行 | 代码 | 意思 |
| --- | --- | --- |
| 95–96 | `: "${VSPHERE_USER:?…}" …` | 缺少某个机密时，立刻带着清楚的信息停下 |
| 98 | `export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$2"` | GitLab 里状态的地址；`$2` 是它的名称：`staging` 或实验室的名称 |
| 99–100 | `TF_HTTP_LOCK_ADDRESS`、`…_METHOD=POST`、`…UNLOCK_METHOD=DELETE` | 怎样加锁和解锁：一次只有一个作业 |
| 101 | `TF_HTTP_USERNAME=gitlab-ci-token TF_HTTP_PASSWORD="$CI_JOB_TOKEN"` | 用作业自己的令牌登录，只在作业运行期间有效 |
| 102 | `export TF_IN_AUTOMATION=1` | 信息更简短，不再给出“现在运行 terraform apply”这类写给人看的提示 |
| 103–107 | `export TF_VAR_name=…`、`TF_VAR_vm='{…}'`、`TF_VAR_vsphere='{…}'`、… | `variables.tf` 的每个输入，来自 `site.env`、`instance.yml` 和 CI/CD 变量 |
| 110–112 | `TF_VAR_deploy_ssh_public_key="$(ssh-keygen -y -f …)"` | 根据私钥计算出公钥 |
| 114 | `cd terraform/vm` | 根目录 |
| 116 | `terraform init -input=false -no-color` | 下载 provider，连接 GitLab 里的状态。`-input=false`：绝不等人输入；`-no-color`：作业日志是纯文本 |
| 117 | `terraform plan … -out=tfplan` | 生成 plan 并**保存**下来 |
| 118–121 | `terraform show -json tfplan > plan.json`，然后 `jq …` | 数出修改和删除的数量，用一句大白话说出来 |
| 124 | `if [ "$7" = plan ]; then … exit 0` | 模式 `plan`（在 `<lab>:lancer` 上设 `PLAN_SEULEMENT=1`）在这里停下：显示了，但什么都没应用 |
| 125 | `if [ "$changes" -eq 0 ]` | 没什么可做：说明一下就停下 |
| 126–128 | `if [ "$deletes" -gt 0 ] && [ "${8:-}" != 1 ]; then … exit 1` | **保险**：会销毁或替换虚拟机的 plan 会让作业停下，除非给了 `PROD_REPLACE_VM=1` |
| 130 | `terraform apply -input=false -no-color tfplan` | 应用**保存的那份 plan**：正好是上面日志里显示的，之后的任何变化都不包括 |

**在 GitLab 里哪里能看到它。** 📍 **deploy › Build › Jobs › `infra:staging`**：标题 `Terraform: plan of the VM app-staging` 和
`Terraform: apply`、plan 本身，以及那句大白话 `In plain words: N resource(s) to create or change, of which D to destroy or replace.`
📍 **deploy › Operate › Terraform states**：每个环境一行，显示上次修改的时间、是否被锁，还有一个菜单可以下载或解锁它。

**只看不改。** 在 `<lab>:lancer` 上，📍 **Run job with variables**，键 `PLAN_SEULEMENT`，值 `1`：作业 `<lab>:infra` 只打印 plan，
什么都不应用。修改 `terraform/` 或某个实验室的大小之前，先这样看一遍。

**然后，应用或接受销毁，都要在一条新的流水线里：** 📍 **deploy › Build › Pipelines › New pipeline**，分支 `main`，在那里点击 `<lab>:lancer`。
在同一条流水线里再点一次，按钮会运行，但 GitLab 不会重新启动它后面已经通过或失败的作业。

> **速查 — 第 12 步**
> - 🦊 **状态：** `TF_HTTP_ADDRESS` → GitLab，名称为 `staging` 或 `<lab>`，用 `CI_JOB_TOKEN` 登录，加锁
> - 🧾 **保存 plan：** `-out=tfplan`，用 `terraform show -json` + `jq` 读取，原样应用
> - 🛑 **保险：** plan 里有删除就让作业停下；`PROD_REPLACE_VM=1` 表示接受。只有[自动扩缩容程序](AUTOSCALE-VMS.zh.md)可以不带它移除一台虚拟机：最新的那台，一台
> - 👀 **只看：** 在 `<lab>:lancer` 上设 `PLAN_SEULEMENT=1`；然后开一条新的流水线来应用

---

## 第 13 步 — 每个初学者都会犯的错误

| 你看到的 | 原因 | 怎么办 |
| --- | --- | --- |
| `Error: Inconsistent dependency lock file` 或 `provider … not installed` | 这个文件夹没运行过 `init`，或者 provider 变了 | `terraform init`（加 `-upgrade` 可以取一个更新的、允许范围内的版本） |
| `No value for required variable "x"` | 一个没有 default 的变量没拿到值；在作业里（`-input=false`）Terraform 不能询问 | 给它值：`TF_VAR_x`、`-var`，或 `.tfvars` 文件；在实验环境里，检查 `site.env` 和 CI/CD 变量 |
| `Invalid value for variable`，带着你自己写的信息 | 某个 `validation` 拒绝了这个值 | 读信息：它说明了期望的格式 |
| `Error acquiring the state lock` | 另一个作业正在使用同一份状态，或者某个作业持有锁时被强行终止了 | 等另一个作业结束；如果没有作业在运行，📍 **Operate › Terraform states › ⋮ › Unlock** |
| `data` 块（数据中心、网络、模板）上出现 `… not found` | `site.env` 里的名称和 vSphere 里的差了一个字母、一个空格或一个大小写 | 从 vSphere Client 里重新复制名称 |
| `x509: certificate signed by unknown authority` | 作业不信任 vCenter 的证书 | 最好用一个可信的证书；否则在 `site.env` 里设 `VSPHERE_ALLOW_UNVERIFIED_SSL=true` |
| plan 要修改一台 git 里没人动过的虚拟机 | 有人在 vSphere 里手动改了它：**漂移** | 让 Terraform 把它改回去，或者把新值写进 git |
| plan 显示 `-/+ … must be replaced`，作业停下 | 一个会导致替换的参数变了 | 读标有 `# forces replacement` 的那一行；撤销修改，或者接受丢失磁盘：开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 `<lab>:lancer` |
| 创建虚拟机时出现 `already exists` | 状态丢了或用错了，Terraform 不知道这台虚拟机是它自己的 | 绝不删除状态；用 `terraform import` 把虚拟机重新纳入 Terraform 管理，或从 GitLab 恢复状态 |
| `<lab>:lancer` 里 `terraform fmt -check` 失败 | 某个 `.tf` 文件不是标准格式 | 在 `terraform/` 里运行 `terraform fmt -recursive`，然后提交 |
| 某次提交里出现了密码 | 提交了 `terraform.tfstate`、`tfplan` 或 `plan.json` | 它们都在 `.gitignore` 里；绝不强行添加。更换那个密码 |

> **速查 — 第 13 步**
> - 🔁 **锁文件或 provider 错误：** `terraform init`
> - 🔤 **找不到名称：** 从 vSphere 里逐字母重新复制
> - 🔒 **锁卡住了：** Operate › Terraform states › Unlock，只在没有作业运行时
> - ♻️ **plan 里有替换：** 先读 `# forces replacement`，再做别的

---

## 第 14 步 — 一页看完全部内容

![Terraform 的工作流程：编写、init、plan、apply](../diagrams/tf-02-workflow.zh.svg)

| 阶段 | 命令 | 记住 |
| --- | --- | --- |
| 做好准备 | `terraform init` | 每个文件夹一次，加了新 provider 或模块之后再来一次 |
| 整理 · 检查 | `terraform fmt -recursive` · `terraform validate` | 不碰任何真实的东西 |
| 查看 | `terraform plan` · `plan -out=tfplan` | 读最后一行：add、change、**destroy** |
| 执行 | `terraform apply` · `apply tfplan` | 读完 plan 才输入 `yes` |
| 读取记忆 | `terraform state list` · `state show <地址>` · `output` | 绝不手动编辑状态 |
| 删除 | `terraform destroy` | 删除这个文件夹创建的一切 |
| 在实验环境里 | `infra:staging`、`<lab>:infra` | 状态在 GitLab 里；有删除就停下；`PLAN_SEULEMENT=1` 只看 |

本页的每个命令、块、符号和函数，都汇总在两页可打印的**[Terraform 速查表](TERRAFORM-CHEATSHEET.zh.md)**里
（[English](TERRAFORM-CHEATSHEET.md)）。

**清理练习。** 在 `tf-hello` 里：`terraform destroy`，然后删除这个文件夹。

**接下来去哪里。** Terraform 交给实验环境的是一台空虚拟机；[Ansible 入门](ANSIBLE.zh.md)讲解下一步：往里面装东西
（[速查表](ANSIBLE-CHEATSHEET.zh.md)）。[deploy-cloud 仓库：逐个文件的导览](DEPLOY.zh.md)展示了仓库里这些文件周围的其他部分；
[把实验环境的站点装到 vSphere](CLOUD.zh.md)会真正运行它们。官方教程在
[developer.hashicorp.com/terraform/tutorials](https://developer.hashicorp.com/terraform/tutorials)，vSphere provider 的每个参数都在
[Terraform Registry](https://registry.terraform.io/providers/vmware/vsphere/latest/docs) 上它的页面里。
