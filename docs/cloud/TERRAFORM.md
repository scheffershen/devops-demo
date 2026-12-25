# Terraform for beginners: from zero to the lab's VM

**English** · [中文](TERRAFORM.zh.md) · Cheatsheet: [TERRAFORM-CHEATSHEET.md](TERRAFORM-CHEATSHEET.md) · Back to [The lab's sites on vSphere](CLOUD.md)

In [The lab's sites on vSphere](CLOUD.md) you never click "New virtual machine" for `staging` or `prod`: a job runs
**Terraform**, and the VM appears in vSphere. This page explains that tool from zero. You learn what Terraform is,
what it is for, how to write a Terraform file yourself, and what every line means. Then you read, line by line, the
real files of `repos/deploy-cloud/terraform/` that make the lab's VMs.

You need no Terraform knowledge, and no vSphere, to follow Steps 1 to 9: you practise on your own PC with a file that
creates a text file, nothing more. Steps 10 to 12 read the lab's files; open the folder `repos\deploy-cloud\terraform`
in your editor and keep it next to this page.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | what Terraform is, and what it is for | read |
| 2 | the ten words of Terraform | read |
| 3 | how to get Terraform on your PC | install it, or use Docker |
| 4 | how a `.tf` file is written, line by line | write your first file |
| 5 | the workflow: `init`, `plan`, `apply`, `destroy` | run it |
| 6 | how to read a plan | change a value, see a replacement |
| 7 | the state: Terraform's memory | look inside it |
| 8 | variables: inputs, types, checks, where values come from | add a `variables.tf` |
| 9 | the eight kinds of block, and the expressions | read |
| 10 | the lab's root folder `terraform/vm`, line by line | read |
| 11 | the lab's module `terraform/modules/instance`, line by line | read |
| 12 | how a pipeline job runs Terraform safely | read |
| 13 | the mistakes every beginner makes | keep it for later |
| 14 | everything on one page | the [cheatsheet](TERRAFORM-CHEATSHEET.md) |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says
at its bottom what its colours mean. Tables named **Line** point at the line numbers your editor shows. Each command
block says where it runs. Each step ends with a **cheatsheet** box; Step 14 and the
[cheatsheet page](TERRAFORM-CHEATSHEET.md) gather them.

---

## Step 1 — What Terraform is, and what it is for

**Without Terraform**, a new server is a list of clicks: open the vSphere Client, clone the template, type the name,
choose 2 CPU and 4 GB, choose the network, start it. Next month someone must make a second one *exactly the same*,
and remembers half the clicks. Nobody can review a click, and nobody can tell what changed since last time.

**With Terraform**, you write in a text file **what must exist**: "a VM named `app-staging`, 2 CPU, 4 GB, on the
network `VLAN10`, cloned from `ubuntu-24.04-cloud`". Terraform reads the file, looks at what exists, and does
**only what is missing**. That is called **infrastructure as code**: the servers are described in files, the files
live in git, and a change to a server is a commit that someone can read before it happens.

![Terraform in one picture: you describe what must exist, it makes it so](../diagrams/tf-01-idea.svg)

Three ideas make Terraform what it is:

| Idea | In plain words | What it gives you |
| --- | --- | --- |
| **Declarative** | you say *what* you want, not *how* to do it ("2 CPU", not "click here, then there") | the same file works for the first creation and for every change after it |
| **Idempotent** | running it again with the same file changes nothing | a pipeline can run it at every push, safely: the second run says `No changes.` |
| **Plan before apply** | it always shows what it *will* do before doing it | you read `+ create`, `~ change` or `- destroy` before anything real happens |

**What Terraform is for, and what it is not for.** Terraform makes and changes **things that an API can create**:
VMs, networks, DNS names, buckets, databases, users of a cloud. It does not install software *inside* a VM: that is
the job of a tool like **Ansible**. In the lab the work is split like this, one tool after the other
([The lab's sites, Step 9](CLOUD.md#step-9--how-a-vm-is-born-terraform-cloud-init-ansible)):

| Tool | Its question | In the lab |
| --- | --- | --- |
| **Terraform** | "what must exist?" | clones the template in vSphere: the VM, its size, its address |
| **cloud-init** | "who am I?", once, at the first start | creates the user `deploy`, sets the fixed address |
| **Ansible** | "what must be installed?" | Docker, MySQL, the nightly backup, the monitoring agent |

**How Terraform talks to vSphere, or to anything.** Terraform itself knows no cloud. It downloads a **provider**, a
plugin written for one API: `vmware/vsphere` for vSphere, `hashicorp/aws` for AWS, `hashicorp/azurerm` for Azure,
`hashicorp/local` for files on your own disk. Thousands exist on the [Terraform Registry](https://registry.terraform.io).
The language stays the same; only the provider and its resource names change.

**Terraform is a program, not a server.** It is one executable file, `terraform` (`terraform.exe` on Windows), used
from the command line, like `git` or `docker`. It has no window and no web page, and nothing of it stays running: you
type a command, it does the work, prints the result, and stops. It keeps no memory between two runs. Its memory is the
**state**, a file it reads at the start and writes at the end (Step 7).

| | Terraform | vCenter, GitLab |
| --- | --- | --- |
| What it is | a program you run | a server that is always on |
| When it runs | only while a command runs (`plan`, `apply`…), then it stops | all the time, waiting for requests |
| Where it runs | wherever you start it: your PC, or a job's container | on its own machine |

**Where Terraform runs on vSphere: on `applab`, and only during a job.** It is installed on **no** VM. The jobs that
need it (`infra:staging`, `<lab>:infra`) use the Docker image `hashicorp/terraform:1.9`, which already holds the
program. The lab's runner, on `applab`, starts a container from that image, runs `terraform init`, `plan` and
`apply` in it, and deletes the container when the job ends. The image stays in `applab`'s Docker, so the next job
starts faster.

| VM on vSphere | Has Terraform? | Its part in a run of Terraform |
| --- | --- | --- |
| `applab` (`10.10.0.10`) | **yes, during a job**, in a container that is deleted afterwards | runs it; its requests to vCenter go out through pfSense |
| the company GitLab | no | keeps the **state** (📍 **deploy › Operate › Terraform states**) and locks it during a job |
| vCenter (run by your provider or your IT team) | no | receives the requests and clones the template |
| `app-staging`, `app-demo` | no | they are what Terraform **creates**; nothing of Terraform runs on them |
| `pfsense` | no | lets `applab`'s requests out to vCenter (The lab's sites, Step 6) |

To run Terraform yourself, on your PC or on `applab`, install it (Step 3). Nothing in the lab needs that: the jobs
bring their own.

> **Cheatsheet — step 1**
> - 📜 **Terraform:** you describe what must exist in `.tf` files; it makes the real world match
> - 🔁 **Idempotent:** the same file twice = `No changes.`
> - 👀 **Plan before apply:** always read what it will do
> - 🧩 **Split of work:** Terraform makes the VM; cloud-init names it; Ansible fills it
> - 🖥️ **A program, not a server:** on vSphere it runs on `applab`, in the job's container `hashicorp/terraform:1.9`, and only during the job

---

## Step 2 — The ten words of Terraform

You meet these words on every page of Terraform, and in every error message:

| Word | Meaning | Example in the lab |
| --- | --- | --- |
| **HCL** | the language of `.tf` files (HashiCorp Configuration Language): blocks, `name = value`, `{ }` | every file of `terraform/` |
| **configuration** | all the `.tf` files of **one folder**, read together as one | `terraform/vm/` |
| **provider** | the plugin that talks to one API | `vmware/vsphere` |
| **resource** | one thing Terraform creates, changes and deletes | `vsphere_virtual_machine.vm` |
| **data source** | one thing Terraform only **reads**, to find its id | `data.vsphere_network.net` |
| **variable** | an input of the configuration | `var.name` = `app-staging` |
| **output** | a result printed at the end, or handed to a caller | `output "ip"` |
| **module** | a folder of `.tf` files used by another folder, like a function | `terraform/modules/instance` |
| **state** | Terraform's memory: which real object belongs to which resource | kept in GitLab, one per environment |
| **plan / apply** | plan = "what would change"; apply = "do it" | the jobs `infra:staging`, `<lab>:infra` |

Two more you meet later: the **backend** is *where* the state is kept (a local file, or GitLab); the **root module**
is the folder you run `terraform` in (`terraform/vm`), as opposed to a module it calls.

> **Cheatsheet — step 2**
> - 🧱 **resource** = creates · **data** = reads · **variable** = input · **output** = result
> - 📁 **One folder = one configuration**: all its `.tf` files are read together, in any order
> - 🧠 **state** = memory; **backend** = where the memory lives
> - 📦 **module** = a folder reused by another, with inputs and outputs

---

## Step 3 — Get Terraform on your PC

Choose **one** of the two ways. The lab's pipeline uses the image `hashicorp/terraform:1.9`, so version 1.9 or newer
is what you want.

**Way A — install it.** On **your Windows PC**, in PowerShell:

```powershell
winget install --id Hashicorp.Terraform -e
```

Close and open PowerShell again, then:

```powershell
terraform version
```

It prints `Terraform v1.x.y` and your platform. On **a Linux VM** (Ubuntu, like `applab`), from HashiCorp's own
package repository:

```bash
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install terraform
terraform version
```

**Way B — no install, with Docker Desktop.** The lab's PC already has Docker. On **your Windows PC**, in PowerShell,
define a short command `tf` that runs the same image as the pipeline, in the current folder:

```powershell
function tf { docker run --rm -it -v "${PWD}:/work" -w /work hashicorp/terraform:1.9 @args }
```

```powershell
tf version
```

The function lasts until you close PowerShell. Everywhere below, if you chose way B, type `tf` where the page says
`terraform`.

**Your editor.** In VS Code, install the extension **HashiCorp Terraform**: it colours `.tf` files, completes the
names of resources and arguments, and shows the errors as you type.

> **Cheatsheet — step 3**
> - 🪟 **Windows:** `winget install --id Hashicorp.Terraform -e`
> - 🐧 **Ubuntu:** HashiCorp's apt repository, then `sudo apt install terraform`
> - 🐳 **No install:** `docker run --rm -it -v "${PWD}:/work" -w /work hashicorp/terraform:1.9 …`
> - ✅ **Check:** `terraform version` shows 1.9 or newer

---

## Step 4 — Your first Terraform file, line by line

You write a configuration that creates **one text file** on your disk. It is harmless, it needs no account, and it
shows every idea you need for the lab's VM: a provider, a variable, a resource, an output.

On **your PC**, make a folder and open it:

```powershell
mkdir $HOME\tf-hello; cd $HOME\tf-hello
```

Create in it a file named `main.tf`, with exactly this text:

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

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `# My first …` | a **comment**: a note for people. Terraform skips everything after `#` (or `//`) on a line |
| 2 | `terraform {` | opens the **`terraform` block**: settings of Terraform itself, not of a thing to create |
| 3 | `required_version = ">= 1.9"` | refuse to run with a Terraform older than 1.9. A line `name = value` is an **argument** |
| 5 | `required_providers {` | a **nested block**: the list of providers this folder needs. A nested block has no `=` |
| 6 | `local = {` | the provider's **local name**: `local`. Its resources are all called `local_…` |
| 7 | `source = "hashicorp/local"` | where to download it: the publisher `hashicorp`, the provider `local`, on the Terraform Registry |
| 8 | `version = "~> 2.5"` | which versions are accepted. `~> 2.5` means "2.5 or newer, but below 3.0": fixes yes, breaking changes no |
| 9–11 | `}` | each `{` is closed by a `}`. The indentation (2 spaces) is for people; `terraform fmt` sets it for you |
| 13 | `variable "name" {` | an **input** named `name`. Other lines read it as `var.name` |
| 14 | `description = …` | a sentence for people; shown when Terraform asks for a missing value |
| 15 | `type = string` | the value must be text. Other types: `number`, `bool`, `list(…)`, `map(…)`, `object({…})` |
| 16 | `default = "lab"` | the value when nobody gives one. **Without a default, the variable is required** |
| 19 | `resource "local_file" "hello" {` | a **resource**: something Terraform creates and owns. `local_file` is its **type** (provider `local` + kind `file`); `hello` is its **local name**, used only inside the code |
| 20 | `filename = "${path.module}/hello.txt"` | where to write the file. `"…${…}…"` is a **template**: the expression inside `${ }` is replaced by its value. `path.module` is this folder |
| 21 | `content = "Hello, ${var.name}!\n"` | what to write in it. `var.name` reads the variable of line 13; `\n` is a line break |
| 24 | `output "file" {` | a **result**, printed after `apply` |
| 25 | `value = local_file.hello.filename` | read an attribute of the resource of line 19: `<type>.<name>.<attribute>` |

![Reading one block of Terraform, piece by piece](../diagrams/tf-03-anatomy.svg)

**Three rules of HCL you just used.** Text is between double quotes `"…"`; numbers and `true`/`false` are not. Every
block has the shape `type "label" "label" { … }`, with zero, one or two labels depending on its type. And **the order
of the blocks does not matter**: Terraform reads every `.tf` file of the folder, then works out the order itself
from the references (`local_file.hello` is used by the output, so it is made first).

> **Cheatsheet — step 4**
> - 🧱 **Block:** `type "label" "label" { … }` · **Argument:** `name = value` · **Comment:** `#`
> - 🔗 **Read a value:** `var.<name>` · `<type>.<name>.<attribute>` · `"text ${expression}"`
> - 📌 **Provider pin:** `source = "hashicorp/local"`, `version = "~> 2.5"`
> - ✅ **Remember:** order of blocks does not matter; references decide the order of work

---

## Step 5 — The workflow: init, plan, apply, destroy

![The Terraform workflow: write, init, plan, apply](../diagrams/tf-02-workflow.svg)

All the commands below run on **your PC**, in the folder `tf-hello`. The outputs were taken from Terraform 1.9.8 with
the provider `hashicorp/local` 2.9.1, and are shortened (`…`); yours show your exact versions and ids.

**1. `terraform init`: get ready.** It reads the `terraform` block, downloads the provider into a hidden folder
`.terraform/`, and writes `.terraform.lock.hcl`, which records the exact version chosen and its checksum. Run it once
per folder, and again after you add a provider or a module.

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

**2. `terraform fmt` and `terraform validate`: tidy and check.** `fmt` rewrites the files with the standard layout
(aligned `=`, two spaces). `validate` checks the grammar and the names, without touching anything real.

```powershell
terraform fmt
terraform validate
```

```text
Success! The configuration is valid.
```

**3. `terraform plan`: look before you leap.** Terraform compares three things: **the code**, **the state** (empty
for now), and **the real world**. It prints what it would do, and does nothing.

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

The `+` means *create*. `(known after apply)` is a value nobody knows yet (here, an id computed from the content):
it is normal, not an error.

**4. `terraform apply`: do it.** It makes a new plan, shows it, and asks. Only the word `yes` goes on.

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

Open `hello.txt`: it says `Hello, lab!`. A new file appeared next to it, `terraform.tfstate`: the **state** (Step 7).

**5. Run it again.** Same file, same world:

```powershell
terraform apply
```

```text
local_file.hello: Refreshing state... [id=…]

No changes. Your infrastructure matches the configuration.
…
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.
```

That is **idempotence**. The lab's jobs run Terraform at every pipeline for exactly this reason: the second run
costs a few seconds and changes nothing.

**6. `terraform destroy`: remove everything this folder created.** It shows a plan full of `-`, and asks for `yes`.

```powershell
terraform destroy
```

```text
Plan: 0 to add, 0 to change, 1 to destroy.
…
Destroy complete! Resources: 1 destroyed.
```

`hello.txt` is gone. Run `terraform apply` again to bring it back: you need it for Step 6.

> **Cheatsheet — step 5**
> - 📦 **`init`:** once per folder; downloads providers; writes `.terraform/` and `.terraform.lock.hcl`
> - 🧹 **`fmt` · `validate`:** layout · grammar; nothing real is touched
> - 👀 **`plan`:** compares code, state and the real world; changes nothing
> - ✍️ **`apply`:** shows the plan, waits for `yes`, does it · **`destroy`:** removes all it made

---

## Step 6 — Reading a plan

A plan puts one sign in front of every thing it will touch. Learn the five signs; they are the whole difference
between a quiet pipeline and a lost database.

![Reading a plan: the sign in front of each thing](../diagrams/tf-06-plan.svg)

**See a replacement with your own eyes.** Give the variable another value, on the command line:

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

`-/+` and `# forces replacement`: this provider cannot change a file's content in place, so it deletes the file and
writes a new one. For a text file, that is fine. **For a VM, a replacement means a new, empty disk**: the lab's
database lives on that disk. That is why the lab's job reads the plan before it applies, and stops when it sees a
delete (Step 12).

**See drift.** Delete `hello.txt` by hand, in the Explorer, then:

```powershell
terraform plan
```

Terraform notices the file is gone (a change made outside Terraform, called **drift**) and plans `+ create` to bring
it back. The same happens in vSphere when someone changes a VM by hand: the next plan shows how to put it back as the
file describes it.

**Three ways to read a plan.**

| How | Command | When |
| --- | --- | --- |
| On screen | `terraform plan` | while you learn and write |
| Saved, then applied **exactly** | `terraform plan -out=tfplan` then `terraform apply tfplan` | in a pipeline: what is applied is what was shown, nothing newer |
| As JSON, for a script | `terraform show -json tfplan` | to count the deletes automatically (the lab does it with `jq`) |

> **Cheatsheet — step 6**
> - ➕ **`+`** create · 🔧 **`~`** update in place · ♻️ **`-/+`** replace · ❌ **`-`** destroy
> - 🧮 **Last line:** `Plan: A to add, C to change, D to destroy.` — read D first
> - ⚠️ **`# forces replacement`** names the argument that makes a replace
> - 🌊 **Drift:** a change made by hand; the next plan undoes it

---

## Step 7 — The state: Terraform's memory

Open `terraform.tfstate` in your editor. It is JSON. Shortened:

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

**What the state is for.** It links each resource of the code (`local_file.hello`) to one real object (this file, or
in the lab, the VM with vSphere id `42…`). Without it, Terraform would not know that the VM `app-staging` in vSphere
is *its* VM: it would try to create a second one.

**Four rules about the state.**

| Rule | Why |
| --- | --- |
| **Never edit it by hand** | use the commands `terraform state …`; a broken state means Terraform forgets things that exist |
| **Never commit it to git** | it holds every attribute in clear text, passwords included (`sensitive` only hides them on screen) |
| **Never delete it** | Terraform would think nothing exists, and create everything again, next to the old ones |
| **Keep one state per environment** | `staging` and `demo` must never share one: a plan for one would delete the other |

**Commands that read the state.** Try them in `tf-hello`:

```powershell
terraform state list
terraform state show local_file.hello
terraform output
```

`state list` prints `local_file.hello`; `state show` prints its attributes; `output` prints the outputs again.

**Where the lab keeps its states: in GitLab.** A state on a laptop is lost with the laptop, and two people could
apply at the same time. So `terraform/vm/main.tf` says `backend "http" {}`, and the job gives the address of a
**state stored in GitLab**, one per environment (📍 **deploy › Operate › Terraform states**: `staging`, `demo`).
While a job uses a state, GitLab **locks** it: a second job waits or fails with `Error acquiring the state lock`, and
never writes at the same time.

> **Cheatsheet — step 7**
> - 🧠 **State** = which real object is which resource; JSON, holds secrets in clear
> - 🚫 **Never:** edit, commit, delete, or share it between environments
> - 🔍 **Read it:** `terraform state list` · `terraform state show <address>` · `terraform output`
> - 🦊 **Lab:** `backend "http" {}`, one state per environment in GitLab, locked during a job

---

## Step 8 — Variables: inputs, types, checks

The lab uses the same folder `terraform/vm` for **every** VM; only the inputs differ. Practise that in `tf-hello`.
Move the variable to its own file, as the lab does: cut the `variable "name"` block out of `main.tf`, and put it, with
a check, in a new file `variables.tf`:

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

| Line | Code | What it means |
| --- | --- | --- |
| 6 | `validation {` | a **check** run before any plan. A bad value stops Terraform with your own message |
| 7 | `condition = can(regex("^[a-z]+$", var.name))` | `regex` fails when the text does not match; `can(…)` turns "fails" into `false` and "works" into `true` |
| 8 | `error_message = …` | the sentence printed when the condition is `false` |
| 12 | `variable "greeting" {` | a second input, **without default**: it is **required** |
| 15 | `sensitive = false` | set it to `true` for a password: Terraform then prints `(sensitive value)` instead of it |

Use the new variable in `main.tf`: `content = "${var.greeting}, ${var.name}!\n"`. Now `terraform plan` asks for
`greeting` (it has no default). Stop it with Ctrl+C: there are better ways to give a value.

**Five ways to give a value, from weakest to strongest** (the stronger one wins):

| # | Where | Example |
| --- | --- | --- |
| 1 | `default` in the `variable` block | `default = "lab"` |
| 2 | an environment variable **`TF_VAR_<name>`** | `$env:TF_VAR_greeting = "Hello"` (PowerShell), `export TF_VAR_greeting=Hello` (bash) |
| 3 | a file **`terraform.tfvars`** in the folder, read by itself | `greeting = "Hello"` |
| 4 | files **`*.auto.tfvars`**, read by themselves, in alphabetical order | `dev.auto.tfvars` |
| 5 | the command line, `-var` or `-var-file` | `terraform plan -var="greeting=Hi" -var-file=prod.tfvars` |

Try way 2 and way 5:

```powershell
$env:TF_VAR_greeting = "Hello"
terraform plan
terraform plan -var="name=Lab1"
```

The first plan works without asking, and says `No changes.`: the file still reads `Hello, lab!`. The second stops on
your check, `Error: Invalid value for variable … name: lower case letters only, like lab or staging.` (the digit `1`
and the capitals are not allowed).

**The lab uses way 2 only.** The job never writes a `.tfvars` file: `scripts/lib.sh` turns `site.env`,
`clients/<lab>/instance.yml` and the CI/CD variables into `TF_VAR_name`, `TF_VAR_vm`, `TF_VAR_vsphere`, … A variable
of type `object` receives a JSON text: `TF_VAR_vm='{"ip":"10.10.0.20","cpu":2,…}'`.

> **Cheatsheet — step 8**
> - 🔤 **Types:** `string` `number` `bool` `list(string)` `map(string)` `object({ … })` `optional(type, default)`
> - ❗ **No `default`** = required · **`validation {}`** = your own check · **`sensitive = true`** = hidden on screen
> - 🏆 **Who wins:** `-var` > `*.auto.tfvars` > `terraform.tfvars` > `TF_VAR_…` > `default`
> - 🦊 **Lab:** only `TF_VAR_…`, exported by `scripts/lib.sh`; objects as JSON

---

## Step 9 — The eight kinds of block, and the expressions

Every `.tf` file is made of these eight kinds of block. You have used five; the lab uses all eight.

![The eight kinds of block, and the question each one answers](../diagrams/tf-04-blocks.svg)

| Block | Labels | Read elsewhere as | Example |
| --- | --- | --- | --- |
| `terraform` | none | — | `terraform { required_version = ">= 1.9" }` |
| `provider` | the provider's name | — | `provider "vsphere" { … }` |
| `variable` | its name | `var.<name>` | `variable "vm" { type = object({ … }) }` |
| `locals` | none | `local.<name>` | `locals { netplan = yamlencode({ … }) }` |
| `data` | type, name | `data.<type>.<name>.<attr>` | `data "vsphere_network" "net" { name = "VLAN10" }` |
| `resource` | type, name | `<type>.<name>.<attr>` | `resource "vsphere_virtual_machine" "vm" { … }` |
| `module` | its name | `module.<name>.<output>` | `module "instance" { source = "../modules/instance" }` |
| `output` | its name | (by the caller) `module.<m>.<name>` | `output "ip" { value = var.vm.ip }` |

**`resource` or `data`?** A `resource` is **owned**: Terraform creates it, changes it, and can delete it. A `data` is
**borrowed**: it exists already (the datacenter, the network, the template), Terraform only looks up its id, and
never touches it. Deleting a `data` block deletes nothing real.

**Expressions: what can go on the right of `=`.**

| Kind | Example | Gives |
| --- | --- | --- |
| text, number, bool | `"VLAN10"`, `2`, `true` | itself |
| list, map/object | `["10.10.0.1"]`, `{ ip = "10.10.0.20", cpu = 2 }` | itself |
| reference | `var.vm.cpu`, `data.vsphere_datacenter.dc.id` | a value from elsewhere |
| template | `"${var.vm.ip}/${var.vm.prefix_len}"` | `"10.10.0.20/24"` |
| condition | `var.vsphere.folder == "" ? null : var.vsphere.folder` | "if empty, no folder; else that folder" |
| function call | `max(40, 10)`, `base64encode("…")` | `40`, the text in base64 |

**`null`** means "as if this argument were not written". The functions the lab uses (try any of them in
`terraform console`, which you leave with `exit`):

| Function | What it does | Example |
| --- | --- | --- |
| `yamlencode(x)` | writes a value as YAML text | the netplan file and the cloud-init text |
| `join(sep, list)` | glues texts with a separator | `join("\n", ["#cloud-config", "…"])` |
| `trimspace(s)` | removes spaces and line breaks at both ends | the SSH key read from a file |
| `base64encode(s)` | encodes a text in base64 | the `user-data` given to vSphere |
| `sha256(s)` | a fingerprint of a text | changes when the text changes |
| `substr(s, start, len)` | a piece of a text | the first 8 characters of the fingerprint |
| `max(a, b)` | the larger number | the disk: never smaller than the template's |
| `regex(re, s)` / `can(x)` | match a pattern / "does this work?" | the checks of `variables.tf` |

**One meta-argument: `lifecycle`.** Any resource can hold a block `lifecycle { … }` that changes how Terraform
treats it. `ignore_changes = [a, b]`: differences on these arguments are ignored. `prevent_destroy = true`: any plan
that deletes it fails. `create_before_destroy = true`: on a replace, make the new one first. The lab uses the first
(Step 11).

> **Cheatsheet — step 9**
> - 🧱 **8 blocks:** terraform · provider · variable · locals · data · resource · module · output
> - 🔗 **Read:** `var.x` · `local.x` · `data.T.N.attr` · `T.N.attr` · `module.M.out`
> - 🏷️ **resource** = owned, may be deleted · **data** = borrowed, never touched
> - 🧪 **Try expressions:** `terraform console`

---

## Step 10 — The lab's root folder: `terraform/vm`, line by line

Now the real thing. `repos/deploy-cloud/terraform/` holds two folders:

```text
terraform/
├── vm/                    the ROOT: the folder the job runs terraform in
│   ├── main.tf            terraform block, provider, one module call, two outputs
│   └── variables.tf       the inputs, given by scripts/lib.sh as TF_VAR_…
└── modules/
    └── instance/          the MODULE: how ONE VM is made (used for staging and every lab)
        ├── versions.tf
        ├── variables.tf
        ├── main.tf
        └── outputs.tf
```

Why two folders? `vm/` knows **where** things come from (the state in GitLab, the vCenter account); `instance/` knows
**how** a VM is made. The same `vm/` folder makes `app-staging` and `app-demo`: only the inputs and the state's name
change. This is how one value, the number of CPUs, travels from git to vSphere:

![How one value travels: the VM's CPU count, from git to vSphere](../diagrams/tf-05-values.svg)

### `terraform/vm/main.tf`

| Line | Code | What it means |
| --- | --- | --- |
| 1–5 | `# The VM of ONE environment…` | comments: one root for every environment; the environment is the variable `name`; each has its own state; Terraform owns only the VM (the bucket is made by hand, MySQL by Ansible) |
| 6 | `terraform {` | Terraform's own settings |
| 7 | `required_version = ">= 1.9"` | the image of the jobs is `hashicorp/terraform:1.9`; older versions are refused |
| 10 | `backend "http" {}` | the state lives behind an HTTP address. The block is **empty on purpose**: the address, the login and the lock come from the environment (`TF_HTTP_…`, Step 12), so no URL and no token is written in git |
| 12–17 | `required_providers { vsphere = { source = "vmware/vsphere", version = "~> 2.10" } }` | one provider, VMware's own, any 2.x from 2.10 on |
| 21 | `provider "vsphere" {` | how to reach vCenter |
| 22 | `vsphere_server = var.vsphere_server` | its address, from `VSPHERE_SERVER` of `site.env` |
| 23–24 | `user = …`, `password = …` | the account `terraform` of [The lab's sites, Step 6](CLOUD.md#step-6--what-terraform-needs-a-vsphere-user-and-seven-names), from the CI/CD variables `VSPHERE_USER` and `VSPHERE_PASSWORD`: never in git |
| 25 | `allow_unverified_ssl = …` | `true` only if vCenter shows a certificate no authority signed |
| 28 | `module "instance" {` | call the module: "make one VM, with these inputs" |
| 29 | `source = "../modules/instance"` | a module is a folder; this path is relative to `vm/` |
| 31–34 | `name = var.name`, `vm = var.vm`, … | hand the root's inputs to the module's inputs, unchanged |
| 37–39 | `output "name" { value = module.instance.name }` | print the VM's name at the end, read from the module's output |
| 41–43 | `output "ip" { value = module.instance.ip }` | print its address |

### `terraform/vm/variables.tf`

| Line | Code | What it means |
| --- | --- | --- |
| 1–8 | `variable "name"` + `validation` | text; must match `^app-[a-z0-9][a-z0-9-]*$`: `app-staging` passes, `App_Staging` stops the job before vCenter is called |
| 10–21 | `variable "vm"`, `type = object({ ip, prefix_len, gateway, dns, cpu, memory_mb, disk_gb })` | one value holding the address and the size. An `object` lists each field and its type: a missing field or a text where a number is expected stops the plan |
| 23–34 | `variable "vsphere"`, `object({ datacenter, cluster, … folder = optional(string, "") })` | where vSphere puts the VM: the seven names of `site.env`, and the folder (`VSPHERE_FOLDER`). `optional(string, "")`: the field may be left out, and is then `""` |
| 36–39 | `variable "deploy_ssh_public_key"` | the **public** half of the deploy key; the job computes it from the private key |
| 41–49 | `vsphere_server`, `vsphere_user` | text, no default: required |
| 51–55 | `variable "vsphere_password"` … `sensitive = true` | Terraform prints `(sensitive value)` instead of the password, in plans and logs |
| 57–61 | `vsphere_allow_unverified_ssl`, `type = bool`, `default = false` | the safe value unless you say otherwise |

> **Cheatsheet — step 10**
> - 📁 **Root `terraform/vm`:** backend, provider, one `module "instance"`, two outputs
> - 🕳️ **`backend "http" {}` is empty on purpose:** address and token come from `TF_HTTP_…`
> - 🔐 **Secrets:** user and password from CI/CD variables; `sensitive = true` on the password
> - 🧪 **`validation`:** a bad name stops the job before vCenter is called

---

## Step 11 — The lab's module: `terraform/modules/instance`, line by line

### `versions.tf`, `variables.tf`, `outputs.tf`

| File · Line | Code | What it means |
| --- | --- | --- |
| `versions.tf` 1–9 | `terraform { required_version …, required_providers { vsphere … } }` | a module says which providers it needs, like a root. It has **no** `backend` and **no** `provider` block: those belong to the root |
| `variables.tf` 1–30 | `name`, `vm`, `vsphere` | the same three inputs as the root; the comments on lines 26–27 say what `network` and `template` are |
| `variables.tf` 32–36 | `variable "deploy_user"`, `default = "deploy"` | the only user of the VM. The root does not pass it, so the default is used |
| `variables.tf` 38–41 | `deploy_ssh_public_key` | "never the private one", says the description |
| `outputs.tf` 1–3 | `output "name" { value = vsphere_virtual_machine.vm.name }` | the name, read from the resource: known once it exists |
| `outputs.tf` 5–7 | `output "ip" { value = var.vm.ip }` | the address is fixed by us, so it is read from the input |

### `main.tf`, part 1: the `locals` (lines 1–68)

Lines 1–6 are comments: the VM is cloned from the Ubuntu 24.04 cloud template and set up at its first start by
**cloud-init**, which reads a text called **user-data**. Lines 8–68 compute that text, once, as local values.

| Line | Code | What it means |
| --- | --- | --- |
| 8 | `locals {` | values computed from the inputs, read as `local.<name>` |
| 10 | `netplan = yamlencode({` | build a netplan file (Ubuntu's network settings) as a value, then write it as YAML |
| 14–21 | `lan = { match = { name = "en*" }, dhcp4 = false, … }` | the card whose name starts with `en` gets a fixed address: no DHCP |
| 18 | `addresses = ["${var.vm.ip}/${var.vm.prefix_len}"]` | a template: `"10.10.0.20/24"` |
| 19 | `routes = [{ to = "default", via = var.vm.gateway }]` | everything else goes through the gateway (pfSense) |
| 20 | `nameservers = { addresses = var.vm.dns }` | the DNS servers: a `list(string)` |
| 27 | `userdata = join("\n", [` | the user-data is two pieces glued with a line break… |
| 28 | `"#cloud-config",` | …the first line cloud-init requires… |
| 29 | `yamlencode({` | …then the settings, written as YAML by Terraform: no quoting problem, even for the SSH key |
| 30–31 | `hostname = var.name`, `manage_etc_hosts = true` | the VM's own name |
| 33–40 | `users = [{ name = var.deploy_user, … ssh_authorized_keys = [trimspace(…)] }]` | one user, `deploy`, in the group `sudo`, no password (`lock_passwd = true`), one SSH key. No `"default"` in the list, so no `ubuntu` account |
| 41–43 | `ssh_pwauth = false`, `disable_root = true`, `package_update = false` | no password logins, no `root` login; package updates are Ansible's job |
| 44–61 | `write_files = [ … ]` | three files written at the first start: an SSH hardening file, a file that stops cloud-init from rewriting the network, and the netplan of line 10 (`content = local.netplan`) |
| 62–65 | `runcmd = [ ["rm", "-f", …], ["netplan", "apply"] ]` | two commands at the first start: remove cloud-init's own network file, apply ours |

### `main.tf`, part 2: the `data` sources (lines 70–98)

Six look-ups. Each turns a **name** you typed in `site.env` into the **id** vSphere needs. Terraform creates none of
them and never changes them.

| Line | Block | Finds | Used for |
| --- | --- | --- | --- |
| 71–73 | `data "vsphere_datacenter" "dc"` | the datacenter, by name | the `datacenter_id` of the five others |
| 75–78 | `data "vsphere_compute_cluster" "cluster"` | the cluster | (looked up so a wrong name fails early) |
| 80–83 | `data "vsphere_resource_pool" "pool"` | the resource pool | `resource_pool_id` of the VM |
| 85–88 | `data "vsphere_datastore" "ds"` | the datastore | where the disk goes |
| 90–93 | `data "vsphere_network" "net"` | the port group `VLAN10` | the VM's network card |
| 95–98 | `data "vsphere_virtual_machine" "template"` | the template `ubuntu-24.04-cloud` | the clone's source, its guest type, firmware, disk size |

Line 77, `datacenter_id = data.vsphere_datacenter.dc.id`, is a reference: Terraform reads the datacenter first,
because the others need its id. A name with one wrong letter fails here, with the name in the message.

### `main.tf`, part 3: the `resource` (lines 100–153)

The only thing this configuration **owns**: one VM.

| Line | Code | What it means |
| --- | --- | --- |
| 101 | `resource "vsphere_virtual_machine" "vm" {` | a VM; inside the code it is `vsphere_virtual_machine.vm` |
| 102 | `name = var.name` | its name in vSphere: `app-staging` |
| 103 | `annotation = "App Lab: ${var.name}. Created by Terraform…"` | the note shown in the vSphere Client: "do not edit by hand" |
| 104–105 | `resource_pool_id = data…pool.id`, `datastore_id = data…ds.id` | ids from the look-ups |
| 106 | `folder = var.vsphere.folder == "" ? null : var.vsphere.folder` | a **condition**: no folder given → `null` → "as if not written": the VM goes to the datacenter's root |
| 107–108 | `num_cpus = var.vm.cpu`, `memory = var.vm.memory_mb` | the size, from `site.env` or `instance.yml` |
| 109–111 | `guest_id`, `firmware`, `scsi_type` = the template's | copy the template's own settings, so the clone starts like it |
| 115 | `wait_for_guest_net_timeout = 5` | wait at most 5 minutes for VMware Tools to report an address; Ansible then waits for SSH |
| 117–120 | `network_interface { network_id = …, adapter_type = …[0] }` | one card, on `VLAN10`, of the template's type. `[0]` takes the first item of a list |
| 124–126 | `cdrom { client_device = true }` | keep a CD drive: vSphere hands the user-data to the VM through it |
| 128–132 | `disk { label = "disk0", size = max(var.vm.disk_gb, …template.disks[0].size), thin_provisioned = true }` | one disk, never smaller than the template's; thin: it uses space only as it fills |
| 134–137 | `clone { template_uuid = data…template.id }` | **this is the "clone the template" of the vSphere Client**. No `customize {}`: cloud-init does that work |
| 140–146 | `vapp { properties = { "instance-id" = …, "hostname" = …, "user-data" = base64encode(local.userdata) } }` | the three values the Ubuntu cloud image reads at its first start. `instance-id` holds a fingerprint of the user-data (`substr(sha256(…), 0, 8)`) |
| 148–152 | `lifecycle { ignore_changes = [clone, vapp] }` | after the first start these two are used up: changing them later would do nothing on the VM, so Terraform must **not** plan a replacement for them. To reconfigure a VM, use Ansible |

**Why `ignore_changes` matters to you.** Without line 151, a new SSH key in `PROD_DEPLOY_SSH_KEY` would change the
user-data, so the `vapp` block, and every plan would show a change that does nothing on a VM that has already
started. Worse, a new template in `site.env` would change the `clone` block, and a new clone means `-/+ must be
replaced`: a new VM, an empty disk, the database lost. With line 151, both give `No changes.`; Ansible changes the
key on the running VM, and the new template is used only by VMs created after it.

> **Cheatsheet — step 11**
> - 🧮 **`locals`:** netplan + cloud-init user-data, built with `yamlencode`, `join`, `trimspace`
> - 🔎 **6 `data`:** datacenter, cluster, pool, datastore, network, template: names → ids, never touched
> - 🖥️ **1 `resource`:** the VM: size, network, disk, `clone`, `vapp`
> - 🛡️ **`lifecycle.ignore_changes = [clone, vapp]`:** first-start settings never force a new VM

---

## Step 12 — How a pipeline job runs Terraform safely

Nobody runs `terraform apply` by hand on the lab's VMs. The job `infra:staging` (on every push on `main`) and the job
`<lab>:infra` (after a click on `<lab>:lancer`) call one function of `scripts/lib.sh`, `vm_terraform`, in the image
`hashicorp/terraform:1.9`.

![What vm_terraform does in a job, in eight steps](../diagrams/tf-07-pipeline.svg)

| Line of `lib.sh` | Code | What it means |
| --- | --- | --- |
| 95–96 | `: "${VSPHERE_USER:?…}" …` | stop at once, with a clear message, if a secret is missing |
| 98 | `export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$2"` | the address of the state in GitLab; `$2` is its name: `staging` or the lab's name |
| 99–100 | `TF_HTTP_LOCK_ADDRESS`, `…_METHOD=POST`, `…UNLOCK_METHOD=DELETE` | how to lock and unlock it: one job at a time |
| 101 | `TF_HTTP_USERNAME=gitlab-ci-token TF_HTTP_PASSWORD="$CI_JOB_TOKEN"` | log in with the job's own token, valid only while the job runs |
| 102 | `export TF_IN_AUTOMATION=1` | shorter messages, without "now run terraform apply" hints meant for people |
| 103–107 | `export TF_VAR_name=…`, `TF_VAR_vm='{…}'`, `TF_VAR_vsphere='{…}'`, … | every input of `variables.tf`, from `site.env`, `instance.yml` and the CI/CD variables |
| 110–112 | `TF_VAR_deploy_ssh_public_key="$(ssh-keygen -y -f …)"` | compute the public key from the private one |
| 114 | `cd terraform/vm` | the root folder |
| 116 | `terraform init -input=false -no-color` | download the provider, connect the GitLab state. `-input=false`: never wait for a person; `-no-color`: plain job logs |
| 117 | `terraform plan … -out=tfplan` | make the plan and **save** it |
| 118–121 | `terraform show -json tfplan > plan.json`, then `jq …` | count the changes and the deletes, and say it in one plain sentence |
| 124 | `if [ "$7" = plan ]; then … exit 0` | the mode `plan` (`PLAN_SEULEMENT=1` on `<lab>:lancer`) stops here: shown, nothing applied |
| 125 | `if [ "$changes" -eq 0 ]` | nothing to do: say so and stop |
| 126–128 | `if [ "$deletes" -gt 0 ] && [ "${8:-}" != 1 ]; then … exit 1` | **the safety catch**: a plan that destroys or replaces the VM stops the job, unless `PROD_REPLACE_VM=1` was given |
| 130 | `terraform apply -input=false -no-color tfplan` | apply **the saved plan**: exactly what the log shows above, nothing that changed since |

**Where you see it in GitLab.** 📍 **deploy › Build › Jobs › `infra:staging`**: the titles `Terraform: plan of the VM
app-staging` and `Terraform: apply`, the plan, and the plain sentence `In plain words: N resource(s) to create or
change, of which D to destroy or replace.` 📍 **deploy › Operate › Terraform states**: one line per environment, when
it last changed, whether it is locked, and a menu to download it or unlock it.

**Look without changing anything.** On `<lab>:lancer`, 📍 **Run job with variables**, key `PLAN_SEULEMENT`, value `1`:
the job `<lab>:infra` prints the plan and applies nothing. Do that before any change to `terraform/` or to a lab's
size.

**Then apply, or accept a destroy, from a new pipeline:** 📍 **deploy › Build › Pipelines › New pipeline**, branch `main`,
and click `<lab>:lancer` there. Clicked again in the same pipeline, the button runs, but GitLab does not start again the
jobs behind it that have already passed or failed.

> **Cheatsheet — step 12**
> - 🦊 **State:** `TF_HTTP_ADDRESS` → GitLab, name `staging` or `<lab>`, logged in with `CI_JOB_TOKEN`, locked
> - 🧾 **Plan saved:** `-out=tfplan`, read with `terraform show -json` + `jq`, applied as is
> - 🛑 **Safety catch:** a delete in the plan stops the job; `PROD_REPLACE_VM=1` accepts it. Only [the autoscaler](AUTOSCALE-VMS.md) may remove a VM without it: the newest, one
> - 👀 **Look only:** `PLAN_SEULEMENT=1` on `<lab>:lancer`; then a new pipeline to apply

---

## Step 13 — Mistakes every beginner makes

| What you see | Why | What to do |
| --- | --- | --- |
| `Error: Inconsistent dependency lock file` or `provider … not installed` | `init` was not run in this folder, or a provider changed | `terraform init` (add `-upgrade` to take a newer allowed version) |
| `No value for required variable "x"` | a variable without default got no value; in a job (`-input=false`) Terraform cannot ask | give it: `TF_VAR_x`, `-var`, or a `.tfvars` file; in the lab, check `site.env` and the CI/CD variables |
| `Invalid value for variable` with your own message | a `validation` refused the value | read the message: it says the expected shape |
| `Error acquiring the state lock` | another job uses the same state, or a job was killed while holding it | wait for the other job; if none runs, 📍 **Operate › Terraform states › ⋮ › Unlock** |
| `… not found` on a `data` block (datacenter, network, template) | the name in `site.env` differs from vSphere's by one letter, a space or a capital | copy the name again from the vSphere Client ([The lab's sites, Step 6](CLOUD.md#step-6--what-terraform-needs-a-vsphere-user-and-seven-names)) |
| `x509: certificate signed by unknown authority` | vCenter's certificate is not trusted by the job | prefer a trusted certificate; else `VSPHERE_ALLOW_UNVERIFIED_SSL=true` in `site.env` |
| The plan wants to change a VM nobody touched in git | someone changed it by hand in vSphere: **drift** | let Terraform put it back, or write the new value in git |
| The plan shows `-/+ … must be replaced` and the job stops | an argument that forces replacement changed | read the line marked `# forces replacement`; undo the change, or accept losing the disk: a new pipeline, `<lab>:lancer` with `PROD_REPLACE_VM=1` |
| `already exists` when creating a VM | the state was lost or is another one, so Terraform does not know the VM is its own | never delete a state; bring the VM back under Terraform with `terraform import`, or restore the state from GitLab |
| `terraform fmt -check` fails in `<lab>:lancer` | a `.tf` file is not in the standard layout | run `terraform fmt -recursive` in `terraform/`, commit |
| A password appears in a commit | `terraform.tfstate`, `tfplan` or `plan.json` was committed | they are in `.gitignore`; never force-add them. Change that password |

> **Cheatsheet — step 13**
> - 🔁 **Lock or provider error:** `terraform init`
> - 🔤 **Name not found:** copy it again from vSphere, letter by letter
> - 🔒 **Stuck lock:** Operate › Terraform states › Unlock, only when no job runs
> - ♻️ **Replace in the plan:** read `# forces replacement` before anything else

---

## Step 14 — Everything on one page

![The Terraform workflow: write, init, plan, apply](../diagrams/tf-02-workflow.svg)

| Stage | Command | Remember |
| --- | --- | --- |
| Get ready | `terraform init` | once per folder, and after a new provider or module |
| Tidy · check | `terraform fmt -recursive` · `terraform validate` | nothing real is touched |
| Look | `terraform plan` · `plan -out=tfplan` | read the last line: add, change, **destroy** |
| Do | `terraform apply` · `apply tfplan` | `yes` only after reading the plan |
| Read the memory | `terraform state list` · `state show <addr>` · `output` | never edit the state by hand |
| Remove | `terraform destroy` | everything this folder made |
| In the lab | `infra:staging`, `<lab>:infra` | state in GitLab; a delete stops the job; `PLAN_SEULEMENT=1` to look |

Every command, block, sign and function of this page, on two printable pages: the
**[Terraform cheatsheet](TERRAFORM-CHEATSHEET.md)** ([中文](TERRAFORM-CHEATSHEET.zh.md)).

**Clean up the exercise.** In `tf-hello`: `terraform destroy`, then delete the folder.

**Where to go next.** Terraform hands the lab an empty VM; [Ansible for beginners](ANSIBLE.md) explains the next
step, what fills it ([cheatsheet](ANSIBLE-CHEATSHEET.md)). [The deploy-cloud repo: a tour, file by file](DEPLOY.md) shows the rest of the repo around
these files; [The lab's sites on vSphere](CLOUD.md), Steps 11 and 12, runs them for real. The official tutorials
are at [developer.hashicorp.com/terraform/tutorials](https://developer.hashicorp.com/terraform/tutorials), and every
argument of the vSphere provider is on its page of the [Terraform Registry](https://registry.terraform.io/providers/vmware/vsphere/latest/docs).
