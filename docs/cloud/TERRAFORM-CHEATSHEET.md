# Terraform cheatsheet

**English** · [中文](TERRAFORM-CHEATSHEET.zh.md) · The tutorial: [Terraform for beginners](TERRAFORM.md) · Back to [The lab's sites on vSphere](CLOUD.md)

Everything of [the tutorial](TERRAFORM.md), on one page you can print. Each section points to the step that explains it.

![The Terraform workflow: write, init, plan, apply](../diagrams/tf-02-workflow.svg)

## 1. Commands ([Step 5](TERRAFORM.md#step-5--the-workflow-init-plan-apply-destroy))

| Command | What it does | Touches the real world? |
| --- | --- | --- |
| `terraform version` | prints the version | no |
| `terraform init` | downloads providers and modules, connects the backend, writes `.terraform.lock.hcl` | no |
| `terraform init -upgrade` | same, and takes the newest version the constraints allow | no |
| `terraform fmt` · `fmt -recursive` · `fmt -check` | rewrites the layout · in all subfolders · only reports | no |
| `terraform validate` | checks grammar, names and types | no |
| `terraform plan` | shows what would change | no (reads only) |
| `terraform plan -out=tfplan` | saves the plan to a file | no |
| `terraform show tfplan` · `show -json tfplan` | prints a saved plan · as JSON | no |
| `terraform apply` | plans again, asks `yes`, does it | **yes** |
| `terraform apply tfplan` | does exactly the saved plan, without asking | **yes** |
| `terraform apply -auto-approve` | does it without asking: only in scripts that read the plan first | **yes** |
| `terraform destroy` | deletes everything this folder created, after `yes` | **yes** |
| `terraform plan -destroy` | shows what `destroy` would delete | no |
| `terraform output` · `output -raw ip` | prints the outputs · one, without quotes | no |
| `terraform console` | try expressions and functions; leave with `exit` | no |
| `terraform providers` | lists the providers the folder needs | no |
| `terraform -chdir=<folder> …` | runs in another folder | — |

**Options for scripts and pipelines:** `-input=false` (never ask), `-no-color` (plain logs),
`-var="k=v"`, `-var-file=x.tfvars`, `-target=<address>` (only one thing: for emergencies),
`-replace=<address>` (force a replacement of one thing), and the environment variable `TF_IN_AUTOMATION=1`.

## 2. State commands ([Step 7](TERRAFORM.md#step-7--the-state-terraforms-memory))

| Command | What it does |
| --- | --- |
| `terraform state list` | every address in the state |
| `terraform state show <address>` | all attributes of one thing |
| `terraform state mv <old> <new>` | rename an address in the state (after renaming a block), without touching the real thing |
| `terraform state rm <address>` | forget a thing: it stays in the real world, Terraform no longer owns it |
| `terraform import <address> <id>` | adopt a thing that exists already |
| `terraform force-unlock <lock-id>` | remove a stuck lock; only when no job runs |

**Never** edit, delete, commit, or share a state between environments. It holds secrets in clear text.

## 3. A block, piece by piece ([Step 4](TERRAFORM.md#step-4--your-first-terraform-file-line-by-line))

```hcl
# a comment                     // also a comment       /* several lines */
resource "vsphere_virtual_machine" "vm" {   # block type · resource type · local name
  name     = var.name                       # argument: name = expression
  num_cpus = var.vm.cpu
  disk {                                    # nested block: no "="
    size = max(var.vm.disk_gb, 10)
  }
}
```

![Reading one block of Terraform, piece by piece](../diagrams/tf-03-anatomy.svg)

## 4. The eight blocks ([Step 9](TERRAFORM.md#step-9--the-eight-kinds-of-block-and-the-expressions))

| Block | Read as | Purpose |
| --- | --- | --- |
| `terraform { }` | — | `required_version`, `required_providers`, `backend` |
| `provider "x" { }` | — | how to reach an API, with which account |
| `variable "x" { }` | `var.x` | an input |
| `locals { x = … }` | `local.x` | a value computed once |
| `data "T" "N" { }` | `data.T.N.attr` | look up something that exists; never touched |
| `resource "T" "N" { }` | `T.N.attr` | something created and owned |
| `module "M" { source = "…" }` | `module.M.output` | reuse a folder of `.tf` files |
| `output "x" { value = … }` | `module.<m>.x` (from the caller) | a result |

**Meta-arguments of any resource:** `count = 2` (copies, `count.index`), `for_each = {…}` (one per key, `each.key`,
`each.value`), `depends_on = [...]` (an order no reference shows), `provider = vsphere.other`, and
`lifecycle { ignore_changes = [...], prevent_destroy = true, create_before_destroy = true }`.

## 5. Variables ([Step 8](TERRAFORM.md#step-8--variables-inputs-types-checks))

```hcl
variable "vm" {
  description = "Address and size of the VM"
  type = object({
    ip     = string
    cpu    = number
    dns    = list(string)
    folder = optional(string, "")   # may be left out
  })
  sensitive = false                 # true = hidden on screen (still in the state!)
  validation {
    condition     = var.vm.cpu >= 1
    error_message = "vm.cpu: at least 1."
  }
}
```

**Types:** `string` · `number` · `bool` · `list(T)` · `set(T)` · `map(T)` · `object({ k = T })` · `tuple([T, T])` · `any`.
**No `default` = required.**

**Who wins, strongest first:**
1. `-var` and `-var-file` on the command line (the last one given wins)
2. `*.auto.tfvars` (alphabetical order)
3. `terraform.tfvars.json`, then `terraform.tfvars`
4. environment variables `TF_VAR_<name>` (objects as JSON: `TF_VAR_vm='{"ip":"10.10.0.20","cpu":2}'`)
5. `default`

## 6. Expressions and functions ([Step 9](TERRAFORM.md#step-9--the-eight-kinds-of-block-and-the-expressions))

| Write | Gives |
| --- | --- |
| `"${var.ip}/${var.prefix}"` | a template: `"10.10.0.20/24"` |
| `cond ? a : b` | `a` if `cond` is true, else `b` |
| `null` | "as if not written" |
| `list[0]` · `map["key"]` · `obj.field` | an item · a value · a field |
| `[for s in var.list : upper(s)]` | a new list |
| `{ for k, v in var.map : k => v }` | a new map |
| `<<-EOT … EOT` | a text of several lines |

| Function | Example → result |
| --- | --- |
| `max` · `min` | `max(40, 10)` → `40` |
| `join` · `split` | `join(",", ["a","b"])` → `"a,b"` |
| `trimspace` · `lower` · `upper` · `replace` | `trimspace(" k \n")` → `"k"` |
| `substr` · `length` | `substr("abcdef", 0, 3)` → `"abc"` |
| `format` | `format("app-%s", "demo")` → `"app-demo"` |
| `yamlencode` · `jsonencode` · `yamldecode` · `jsondecode` | a value ↔ YAML / JSON text |
| `base64encode` · `base64decode` | text ↔ base64 |
| `sha256` · `md5` | a fingerprint of a text |
| `file("x")` · `templatefile("x.tftpl", {…})` | a file's content · a file with `${}` filled in |
| `regex` · `can` · `try` | match · "does it work?" · first value that works |
| `lookup(map, key, default)` · `merge(m1, m2)` · `concat(l1, l2)` | maps and lists |

## 7. Reading a plan ([Step 6](TERRAFORM.md#step-6--reading-a-plan))

| Sign | Means | Danger |
| --- | --- | --- |
| `+` | create | none |
| `~` | update in place | low: same thing, new setting |
| `-/+` | replace: destroy, then create (`# forces replacement` names why) | **high: a VM gets an empty disk** |
| `+/-` | replace, new one first (`create_before_destroy`) | medium |
| `-` | destroy | **high** |
| `<=` | read a data source during apply | none |
| `(known after apply)` | a value only apply can know | none: not an error |
| `No changes.` | code = state = real world | none |

**Read the last line first:** `Plan: A to add, C to change, D to destroy.` If D is not 0, read every `-` and `-/+`.

![Reading a plan: the sign in front of each thing](../diagrams/tf-06-plan.svg)

## 8. Files of a Terraform folder

| File | Commit it? | What it is |
| --- | --- | --- |
| `*.tf` | **yes** | the configuration |
| `*.tfvars` | yes if it holds no secret | values of variables |
| `.terraform.lock.hcl` | HashiCorp advises yes (the lab ignores it: each job takes the newest allowed 2.x) | exact provider versions and checksums |
| `.terraform/` | **no** | downloaded providers and modules |
| `terraform.tfstate`, `*.tfstate.backup` | **never** | the state: secrets in clear text |
| `tfplan`, `plan.json` | **never** | a saved plan: secrets in clear text |

## 9. In the lab ([Steps 10–12](TERRAFORM.md#step-10--the-labs-root-folder-terraformvm-line-by-line))

| What | Where |
| --- | --- |
| The root folder | `repos/deploy-cloud/terraform/vm` (`main.tf`, `variables.tf`) |
| The module | `repos/deploy-cloud/terraform/modules/instance` (one VM: `locals`, 6 `data`, 1 `resource`) |
| The provider | `vmware/vsphere ~> 2.10`, Terraform `>= 1.9`, image `hashicorp/terraform:1.9` |
| The inputs | `site.env`, `clients/<lab>/instance.yml`, CI/CD variables → `TF_VAR_…` in `scripts/lib.sh` (`vm_terraform`) |
| The state | GitLab, 📍 **deploy › Operate › Terraform states**, one per environment (`staging`, `demo`), locked during a job |
| The jobs | `infra:staging` (push on `main`) · `<lab>:infra` (after ▶ `<lab>:lancer`) |
| Look only | ▶ `<lab>:lancer` with `PLAN_SEULEMENT=1`; then a new pipeline to apply |
| Accept a destroy | a new pipeline, ▶ `<lab>:lancer` with `PROD_REPLACE_VM=1`: the VM's disk and database are lost |
| Format check | `terraform -chdir=terraform fmt -check -recursive` (in `<lab>:lancer`) |

![What vm_terraform does in a job, in eight steps](../diagrams/tf-07-pipeline.svg)

## 10. When it goes wrong ([Step 13](TERRAFORM.md#step-13--mistakes-every-beginner-makes))

| Message | First thing to do |
| --- | --- |
| `Inconsistent dependency lock file` · `not installed` | `terraform init` |
| `No value for required variable` | give it: `TF_VAR_…`, `-var`, `.tfvars` |
| `Invalid value for variable` | read your own `error_message` |
| `Error acquiring the state lock` | wait; if no job runs: Operate › Terraform states › Unlock |
| `… not found` (datacenter, network, template) | copy the name again from vSphere |
| `x509: certificate signed by unknown authority` | trusted certificate, or `VSPHERE_ALLOW_UNVERIFIED_SSL=true` |
| `already exists` | the state is lost or wrong: `terraform import`, never a second VM |
| `-/+ … must be replaced` | read `# forces replacement`; undo, or accept with `PROD_REPLACE_VM=1` |

## 11. Five rules

1. 👀 **Plan before apply**, and read the destroy count first.
2. 🧠 **The state is sacred**: remote, locked, one per environment, never in git.
3. 🔐 **No secret in a `.tf` file**: `TF_VAR_…` from CI/CD variables, `sensitive = true`.
4. ✋ **No change by hand** in vSphere on a VM Terraform owns: write it in git.
5. 📦 **Pin versions**: `required_version`, `version = "~> x.y"`.
