# Terraform 速查表

[English](TERRAFORM-CHEATSHEET.md) · **中文** · 教程：[Terraform 入门](TERRAFORM.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

[教程](TERRAFORM.zh.md)里的全部内容，放在一页可以打印的纸上。每一节都指向讲解它的那一步。

![Terraform 的工作流程：编写、init、plan、apply](../diagrams/tf-02-workflow.zh.svg)

## 1. 命令（[第 5 步](TERRAFORM.zh.md#第-5-步--工作流程initplanapplydestroy)）

| 命令 | 做什么 | 会改变现实世界吗？ |
| --- | --- | --- |
| `terraform version` | 打印版本 | 否 |
| `terraform init` | 下载 provider 和模块，连接 backend，写入 `.terraform.lock.hcl` | 否 |
| `terraform init -upgrade` | 同上，并取约束允许的最新版本 | 否 |
| `terraform fmt` · `fmt -recursive` · `fmt -check` | 重写格式 · 包括所有子文件夹 · 只报告 | 否 |
| `terraform validate` | 检查语法、名称和类型 | 否 |
| `terraform plan` | 显示会改变什么 | 否（只读取） |
| `terraform plan -out=tfplan` | 把 plan 保存到文件 | 否 |
| `terraform show tfplan` · `show -json tfplan` | 打印保存的 plan · 以 JSON 形式 | 否 |
| `terraform apply` | 重新 plan，询问 `yes`，然后执行 | **是** |
| `terraform apply tfplan` | 原样执行保存的 plan，不询问 | **是** |
| `terraform apply -auto-approve` | 不询问就执行：只用在先读过 plan 的脚本里 | **是** |
| `terraform destroy` | 输入 `yes` 后，删除这个文件夹创建的一切 | **是** |
| `terraform plan -destroy` | 显示 `destroy` 会删除什么 | 否 |
| `terraform output` · `output -raw ip` | 打印输出 · 只打印一个，不带引号 | 否 |
| `terraform console` | 试验表达式和函数；用 `exit` 退出 | 否 |
| `terraform providers` | 列出这个文件夹需要的 provider | 否 |
| `terraform -chdir=<文件夹> …` | 在另一个文件夹里运行 | — |

**脚本和流水线用的选项：** `-input=false`（绝不询问）、`-no-color`（纯文本日志）、`-var="k=v"`、`-var-file=x.tfvars`、
`-target=<地址>`（只处理一样东西：紧急情况才用）、`-replace=<地址>`（强制替换一样东西），以及环境变量 `TF_IN_AUTOMATION=1`。

## 2. 状态命令（[第 7 步](TERRAFORM.zh.md#第-7-步--状态terraform-的记忆)）

| 命令 | 做什么 |
| --- | --- |
| `terraform state list` | 状态里的每个地址 |
| `terraform state show <地址>` | 一样东西的全部属性 |
| `terraform state mv <旧> <新>` | 在状态里给一个地址改名（在给块改名之后），不碰真实的东西 |
| `terraform state rm <地址>` | 忘掉一样东西：它仍留在现实世界里，只是 Terraform 不再管理它 |
| `terraform import <地址> <id>` | 接管一样已经存在的东西 |
| `terraform force-unlock <锁 id>` | 删除一把卡住的锁；只在没有作业运行时 |

**绝不**编辑、删除、提交状态，也不要在环境之间共用。它以明文保存机密。

## 3. 一个块，逐个部分（[第 4 步](TERRAFORM.zh.md#第-4-步--你的第一个-terraform-文件逐行讲解)）

```hcl
# 一条注释                     // 也是注释             /* 多行注释 */
resource "vsphere_virtual_machine" "vm" {   # 块类型 · 资源类型 · 本地名称
  name     = var.name                       # 参数：名称 = 表达式
  num_cpus = var.vm.cpu
  disk {                                    # 嵌套块：没有 "="
    size = max(var.vm.disk_gb, 10)
  }
}
```

![逐个部分读懂一个 Terraform 块](../diagrams/tf-03-anatomy.zh.svg)

## 4. 八种块（[第 9 步](TERRAFORM.zh.md#第-9-步--八种块以及表达式)）

| 块 | 读取方式 | 用途 |
| --- | --- | --- |
| `terraform { }` | — | `required_version`、`required_providers`、`backend` |
| `provider "x" { }` | — | 怎样连上一个 API，用哪个账号 |
| `variable "x" { }` | `var.x` | 一个输入 |
| `locals { x = … }` | `local.x` | 只计算一次的值 |
| `data "T" "N" { }` | `data.T.N.attr` | 查询已经存在的东西；从不修改 |
| `resource "T" "N" { }` | `T.N.attr` | 创建并管理的东西 |
| `module "M" { source = "…" }` | `module.M.output` | 复用一个 `.tf` 文件夹 |
| `output "x" { value = … }` | （由调用者）`module.<m>.x` | 一个结果 |

**任何资源都可以用的元参数：** `count = 2`（多个副本，`count.index`）、`for_each = {…}`（每个键一个，`each.key`、`each.value`）、
`depends_on = [...]`（引用看不出来的先后顺序）、`provider = vsphere.other`，以及
`lifecycle { ignore_changes = [...], prevent_destroy = true, create_before_destroy = true }`。

## 5. 变量（[第 8 步](TERRAFORM.zh.md#第-8-步--变量输入类型检查)）

```hcl
variable "vm" {
  description = "Address and size of the VM"
  type = object({
    ip     = string
    cpu    = number
    dns    = list(string)
    folder = optional(string, "")   # 可以不写
  })
  sensitive = false                 # true = 屏幕上隐藏（状态里仍然有！）
  validation {
    condition     = var.vm.cpu >= 1
    error_message = "vm.cpu: at least 1."
  }
}
```

**类型：** `string` · `number` · `bool` · `list(T)` · `set(T)` · `map(T)` · `object({ k = T })` · `tuple([T, T])` · `any`。
**没有 `default` = 必填。**

**谁说了算，从强到弱：**
1. 命令行上的 `-var` 和 `-var-file`（最后给出的那个生效）
2. `*.auto.tfvars`（按字母顺序）
3. `terraform.tfvars.json`，然后是 `terraform.tfvars`
4. 环境变量 `TF_VAR_<名称>`（object 用 JSON：`TF_VAR_vm='{"ip":"10.10.0.20","cpu":2}'`）
5. `default`

## 6. 表达式和函数（[第 9 步](TERRAFORM.zh.md#第-9-步--八种块以及表达式)）

| 写法 | 得到 |
| --- | --- |
| `"${var.ip}/${var.prefix}"` | 一个模板：`"10.10.0.20/24"` |
| `cond ? a : b` | `cond` 为真时是 `a`，否则是 `b` |
| `null` | “就当没写” |
| `list[0]` · `map["key"]` · `obj.field` | 一个元素 · 一个值 · 一个字段 |
| `[for s in var.list : upper(s)]` | 一个新列表 |
| `{ for k, v in var.map : k => v }` | 一个新 map |
| `<<-EOT … EOT` | 多行文本 |

| 函数 | 例子 → 结果 |
| --- | --- |
| `max` · `min` | `max(40, 10)` → `40` |
| `join` · `split` | `join(",", ["a","b"])` → `"a,b"` |
| `trimspace` · `lower` · `upper` · `replace` | `trimspace(" k \n")` → `"k"` |
| `substr` · `length` | `substr("abcdef", 0, 3)` → `"abc"` |
| `format` | `format("app-%s", "demo")` → `"app-demo"` |
| `yamlencode` · `jsonencode` · `yamldecode` · `jsondecode` | 值 ↔ YAML / JSON 文本 |
| `base64encode` · `base64decode` | 文本 ↔ base64 |
| `sha256` · `md5` | 一段文本的指纹 |
| `file("x")` · `templatefile("x.tftpl", {…})` | 文件内容 · 填好 `${}` 的文件 |
| `regex` · `can` · `try` | 匹配 · “行得通吗？” · 第一个行得通的值 |
| `lookup(map, key, default)` · `merge(m1, m2)` · `concat(l1, l2)` | map 和列表 |

## 7. 读懂 plan（[第 6 步](TERRAFORM.zh.md#第-6-步--读懂-plan)）

| 符号 | 意思 | 危险程度 |
| --- | --- | --- |
| `+` | 创建 | 无 |
| `~` | 原地修改 | 低：同一个东西，新设置 |
| `-/+` | 替换：先销毁，再创建（`# forces replacement` 说明原因） | **高：虚拟机会得到一块空磁盘** |
| `+/-` | 替换，先创建新的（`create_before_destroy`） | 中 |
| `-` | 销毁 | **高** |
| `<=` | 在 apply 期间读取数据源 | 无 |
| `(known after apply)` | 只有 apply 才知道的值 | 无：不是错误 |
| `No changes.` | 代码 = 状态 = 现实 | 无 |

**先读最后一行：** `Plan: A to add, C to change, D to destroy.` 如果 D 不是 0，逐条读每个 `-` 和 `-/+`。

![读懂 plan：每样东西前面的符号](../diagrams/tf-06-plan.zh.svg)

## 8. Terraform 文件夹里的文件

| 文件 | 要提交吗？ | 它是什么 |
| --- | --- | --- |
| `*.tf` | **要** | 配置 |
| `*.tfvars` | 不含机密就可以 | 变量的值 |
| `.terraform.lock.hcl` | HashiCorp 建议提交（实验环境忽略它：每个作业取允许范围内最新的 2.x） | provider 的确切版本和校验值 |
| `.terraform/` | **不要** | 下载的 provider 和模块 |
| `terraform.tfstate`、`*.tfstate.backup` | **绝不** | 状态：明文保存机密 |
| `tfplan`、`plan.json` | **绝不** | 保存的 plan：明文保存机密 |

## 9. 在实验环境里（[第 10–12 步](TERRAFORM.zh.md#第-10-步--实验环境的根目录terraformvm逐行讲解)）

| 什么 | 在哪里 |
| --- | --- |
| 根目录 | `repos/deploy-cloud/terraform/vm`（`main.tf`、`variables.tf`） |
| 模块 | `repos/deploy-cloud/terraform/modules/instance`（一台虚拟机：`locals`、6 个 `data`、1 个 `resource`） |
| provider | `vmware/vsphere ~> 2.10`，Terraform `>= 1.9`，镜像 `hashicorp/terraform:1.9` |
| 输入 | `site.env`、`clients/<lab>/instance.yml`、CI/CD 变量 → `scripts/lib.sh`（`vm_terraform`）里的 `TF_VAR_…` |
| 状态 | GitLab，📍 **deploy › Operate › Terraform states**，每个环境一份（`staging`、`demo`），作业期间加锁 |
| 作业 | `infra:staging`（推送到 `main`）· `<lab>:infra`（点击 ▶ `<lab>:lancer` 之后） |
| 只看 | ▶ `<lab>:lancer`，带 `PLAN_SEULEMENT=1`；然后开一条新的流水线来应用 |
| 接受销毁 | 开一条新的流水线，▶ `<lab>:lancer`，带 `PROD_REPLACE_VM=1`：虚拟机的磁盘和数据库会丢失 |
| 格式检查 | `terraform -chdir=terraform fmt -check -recursive`（在 `<lab>:lancer` 里） |

![vm_terraform 在一个作业里做的八个步骤](../diagrams/tf-07-pipeline.zh.svg)

## 10. 出错时（[第 13 步](TERRAFORM.zh.md#第-13-步--每个初学者都会犯的错误)）

| 信息 | 先做什么 |
| --- | --- |
| `Inconsistent dependency lock file` · `not installed` | `terraform init` |
| `No value for required variable` | 给它值：`TF_VAR_…`、`-var`、`.tfvars` |
| `Invalid value for variable` | 读你自己写的 `error_message` |
| `Error acquiring the state lock` | 等一等；如果没有作业在运行：Operate › Terraform states › Unlock |
| `… not found`（数据中心、网络、模板） | 从 vSphere 里重新复制名称 |
| `x509: certificate signed by unknown authority` | 可信的证书，或 `VSPHERE_ALLOW_UNVERIFIED_SSL=true` |
| `already exists` | 状态丢了或用错了：`terraform import`，绝不再建第二台虚拟机 |
| `-/+ … must be replaced` | 读 `# forces replacement`；撤销修改，或用 `PROD_REPLACE_VM=1` 接受 |

## 11. 五条规则

1. 👀 **先 plan 再 apply**，先看销毁的数量。
2. 🧠 **状态神圣不可侵犯**：远程保存、加锁、每个环境一份、绝不进 git。
3. 🔐 **`.tf` 文件里不放机密**：`TF_VAR_…` 来自 CI/CD 变量，加 `sensitive = true`。
4. ✋ **不在 vSphere 里手动修改** Terraform 管理的虚拟机：把修改写进 git。
5. 📦 **固定版本**：`required_version`、`version = "~> x.y"`。
