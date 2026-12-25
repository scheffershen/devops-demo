# Scaling on vSphere: more VMs for one site

**English** · [中文](SCALE-VMS.zh.md) · Back to [The lab's sites](CLOUD.md)

[The lab's sites](CLOUD.md) give production one VM, `app-demo`, with two copies of the front and two of the back on
it. Copies on one VM share its CPU and its memory: when that VM is full, every copy is
([Scaling, "On vSphere"](../local/SCALING.md#on-vsphere-the-same-copies-no-autoscaler)). Real capacity comes from
**more VMs**. This guide gives the site `demo` three VMs, made the same way by one Terraform module, filled the same
way by the same playbooks, behind the same pfSense door. The database stays where it is, on `app-demo`; the other VMs
reach it over the private network. You need no new tool: the code is in `repos/deploy-cloud` already.

> **⚠️ Not yet run on a real vSphere.** This guide and its code were written first, on 21 December 2026, and checked
> only on a PC (the list is in [What was tested](#what-was-tested-and-what-was-not)). No VM was made, no playbook ran
> on three hosts, pfSense never saw six servers, and **no time below was measured**. The words of pfSense's pages,
> HAProxy's last-check codes and Terraform's lines are the ones the code and the documentation lead us to expect. If
> a step behaves differently for you, the table [Mistakes every beginner makes](#mistakes-every-beginner-makes) is
> the place to start, and the run will correct this page.

| | Before this guide | After it |
| --- | --- | --- |
| Production's VMs | `app-demo` (`10.10.0.30`) | `app-demo`, `app-demo-2` (`10.10.0.32`), `app-demo-3` (`10.10.0.33`): three, the ceiling |
| `clients/demo/instance.yml` | `vm_ip: 10.10.0.30` | `vms: 3`, `min_vms: 2`, `max_vms: 3`, `vm_ips: …` (three addresses) |
| pfSense's backend `demo` | four servers: `10.10.0.30`, ports `3000` to `3003` | six servers: two ports, `3000` and `3001`, of each of the three addresses |
| Copies of the front and of the back | two, on one VM | two on **each** VM: six of each |
| The database `app_demo` | on `app-demo`, reached as `mysql` | still on `app-demo` only; the other VMs' backs reach `10.10.0.30:3306`, which only they may open |
| Who changes the number | you, in `instance.yml`, then ▸ `demo:lancer` | the same; later, if you want, [a program](AUTOSCALE-VMS.md) |

**What was decided** (21 December 2026):

| Choice | State | Here |
| --- | --- | --- |
| The database stays on `app-demo`; the other VMs reach it on `10.10.0.30:3306`; the site firewall lets in only the other production VMs | decided | Steps 1, 6, 7 |
| Terraform makes the VMs with `count`, and a `moved` block turns today's VM into number 0. A removal takes the highest number | decided | Step 5 |
| The vSphere has room for two more VMs of 2 vCPU, 4 GB, 40 GB | decided | Step 1 |
| Two copies of the front on each VM, so two places per VM in pfSense (`max_replicas: 2`) | decided | Steps 1, 3, 4 |
| The ceiling is three VMs, the vSphere's room: `min_vms: 2`, `vms: 3`, `max_vms: 3`, at `10.10.0.30`, `10.10.0.32` and `10.10.0.33` | decided | Steps 1, 4 |

**What you need.** [The lab's sites](CLOUD.md) done up to Step 12: production serves a release on `app-demo` behind
pfSense's backend `demo`. Backups that leave the VM ([the deploy-cloud repo's README](../../repos/deploy-cloud/README.md#encrypted-backups-and-a-restore-drill),
"Encrypted backups and a restore drill"): Step 2 saves the database before anything changes. Room on the vSphere for
two VMs of 2 vCPU, 4 GB and 40 GB, and the addresses `10.10.0.32` and `10.10.0.33` free on the private network.

**Words used on every page.** As in [The lab's sites](CLOUD.md): `gitlab.example.com`, `demo.example.com`,
`10.10.0.0/24` with pfSense at `10.10.0.1` and `applab` at `10.10.0.10`. Replace them with yours.

---

## Step 1 — The plan: three VMs, six places, one database

Write the plan before you click. Every later step reads its values from here.

| VM | Number in Terraform | Address | Size | Holds |
| --- | --- | --- | --- | --- |
| `app-demo` | `module.instance[0]` | `10.10.0.30` | 2 vCPU, 4 GB, 40 GB | two fronts, two backs, **the database `app_demo`** and its backups |
| `app-demo-2` | `module.instance[1]` | `10.10.0.32` | the same | two fronts, two backs |
| `app-demo-3` | `module.instance[2]` | `10.10.0.33` | the same | two fronts, two backs |

The addresses beside `.30` are not all free: `10.10.0.31` is the scratch lab's (`clients/scratch/instance.yml`), and
the lab's drills use `10.10.0.50` and `10.10.0.60`. That is why the new VMs take `.32` and `.33`.

Four rules follow from the plan:

1. **One module.** Every VM is cloned from the same template, with the same size and the same cloud-init; only its
   name and its address differ. They cannot drift apart.
2. **Each VM keeps nothing inside** but its copies: any VM can answer any visitor. The one exception is `app-demo`,
   which keeps the database. Stop `app-demo`, and every VM's back loses it (see
   [In a real project](#in-a-real-project)).
3. **pfSense lists every place once**, for the largest size: `max_vms` addresses × 2 ports = 6 servers. A place whose
   VM does not exist, or is not ready yet, fails its health check and gets no visitor. pfSense never changes when the
   number moves.
4. **Between a floor and a ceiling**: `1 ≤ min_vms ≤ vms ≤ max_vms`. The ceiling, `max_vms: 3`, is the vSphere's room
   (two VMs beside `app-demo`), the six places and the connections one database can take. The code accepts up to 4
   (`MAX_VMS=4` in `scripts/lib.sh`, which `validate` checks): that is its upper bound, not this lab's choice. The
   floor (`min_vms: 2`) keeps a VM free to stop; `validate` checks it, and [the autoscaler](AUTOSCALE-VMS.md) never goes below it.

> **Cheatsheet — step 1**
> - 🖥️ **Three VMs, the ceiling:** `app-demo` `.30`, `app-demo-2` `.32`, `app-demo-3` `.33`
> - 🗄️ **One database:** on `app-demo`, reached by the others on `10.10.0.30:3306`
> - 🚪 **Six places** in pfSense: three addresses × ports `3000`, `3001`
> - ✅ **Remember:** `1 ≤ min_vms ≤ vms ≤ max_vms`; here 2 ≤ 3 ≤ 3

---

## Step 2 — Save the database first

Nothing in this guide touches the data, but the socle job restarts `app-demo`'s MySQL once, to open its port (Step 6).
Make a backup now. **On `applab`**:

```bash
ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily
```

**What you should see:** the path of a new file under `/srv/app-mysql/backups/daily/`, and, if off-VM backups are
on, the `s3://…sql.gz.age` address it was copied to.

**If it fails:** `the container app-mysql-mysql-1 does not exist` means production is not as Step 12 of
[The lab's sites](CLOUD.md) leaves it: finish that first.

> **Cheatsheet — step 2**
> - 💾 **Backup now:** `ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily`
> - ✅ **Remember:** a copy off the VM is the one that counts

---

## Step 3 — pfSense: six places in the backend `demo`, entered once

Today the backend `demo` lists `front1` to `front4`, all at `10.10.0.30`, ports `3000` to `3003` (Step 10 of
[The lab's sites](CLOUD.md)). It becomes two ports on each of the three addresses.

**First, check where production's two fronts are.** The new list keeps `10.10.0.30` ports `3000` and `3001` only.
**On `applab`**:

```bash
ssh prod sudo docker ps --filter name=app-prod-demo-front --format "{{.Names}} {{.Ports}}"
```

**What you should see:** two lines, on `3000` and `3001`:

```text
app-prod-demo-front-1 0.0.0.0:3000->3000/tcp
app-prod-demo-front-2 0.0.0.0:3001->3000/tcp
```

**If one is on `3002` or `3003`:** keep the server of that port in the list below as a seventh line until Step 6 is
green (the deploy job moves both fronts to `3000` and `3001`), then delete it, Save, **Apply Changes**.

**The list.** 📍 **Services › HAProxy › Backend**, the pencil of `demo`. In **Server list**, change the third and the
fourth line and add two, to have exactly:

| Name | Address | Port |
| --- | --- | --- |
| `front1` | `10.10.0.30` | `3000` |
| `front2` | `10.10.0.30` | `3001` |
| `front3` | `10.10.0.32` | `3000` |
| `front4` | `10.10.0.32` | `3001` |
| `front5` | `10.10.0.33` | `3000` |
| `front6` | `10.10.0.33` | `3001` |

Each line: **Mode** `active`, **Forwardto** `Address+Port`, **Encrypt(SSL)** off, as the first ones. Leave
**Health checking** as Step 10 set it: **Health check method** `HTTP`, the URL `/health`, the check frequency
blank (one knock a second). Save, then **Apply Changes**. 📍 **Services › HAProxy › Backend** now shows `demo` with
**6** servers.

**What you should see:** 📍 **Services › HAProxy › Stats**, block `demo`: `front1` and `front2` **UP**, last check
`L7OK/200`; `front3` to `front6` **DOWN**: no VM holds their address yet. That is normal: a place waiting for its VM is not a
fault, and it gets no visitor. `https://demo.example.com` answers as before.

**If it fails:** the site answers `503`: no server of `demo` passes its check. The fronts are not on `3000` and
`3001` (the check above), or a line has a wrong address. Put the old four lines back, Apply, and look again.

> **Cheatsheet — step 3**
> - 🔎 **Before:** `ssh prod sudo docker ps --filter name=app-prod-demo-front` → `3000` and `3001`
> - 🚪 **Backend `demo`:** `front1` … `front6` = `.30`, `.32`, `.33` × `3000`, `3001`; same HTTP `/health` check
> - 🔴 **Four DOWN:** expected until the VMs exist
> - ✅ **Remember:** entered once; pfSense does not change when `vms` moves

---

## Step 4 — Ask for three VMs in `instance.yml`

**On the PC**, in `repos\deploy-cloud`, on an up-to-date `main`:

```powershell
git checkout main
git pull
git checkout -b demo-3-vms
```

Open `clients/demo/instance.yml`. Delete the line `vm_ip: 10.10.0.30`, write these four in its place (the file
holds them as comments, at its end: move them up and remove the `# `), and set `max_replicas` to `2`:

```yaml
vms: 3
min_vms: 2
max_vms: 3
vm_ips: 10.10.0.30 10.10.0.32 10.10.0.33
```

| Key | Means |
| --- | --- |
| `vms` | how many VMs production runs now |
| `min_vms`, `max_vms` | the floor and the ceiling of Step 1 |
| `vm_ips` | one address per place, `max_vms` of them, on one line; **the first is `app-demo`'s**. Never reorder them, never change the address of a VM that exists |
| `replicas` (unchanged, `2`) | copies of the front and of the back **on each VM** |
| `max_replicas: 2` | two places per VM in pfSense: never more copies on one VM |

`validate` checks the rule on every push: `1 ≤ min_vms ≤ vms ≤ max_vms ≤ 4` (4 is the code's bound), `vm_ips` with
exactly `max_vms` addresses, none used by the gateway, `applab`, staging, another lab or twice in this one,
`max_replicas ≤ 2`, and no `vm_ip` beside `vm_ips`. To run it on the PC first, as the pipeline does (PowerShell, in this folder):

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/validate.sh
```

**What you should see**, in the block `clients`:

```text
demo ok (release 1.2.0, 3 VMs (2 to 3))
```

Then send it through a merge request:

```powershell
git commit -am "demo: three VMs"
git push -u origin demo-3-vms
```

**If it fails:** each refusal names its rule, for example
`demo: min_vms '2', vms '4' and max_vms '3' must be numbers with 1 <= min_vms <= vms <= max_vms <= 4`, or
`demo: vm_ips holds 2 address(es): it must hold max_vms (3), one per VM pfSense lists`. The table
[Mistakes every beginner makes](#mistakes-every-beginner-makes) gives each fix.

> **Cheatsheet — step 4**
> - ✏️ **In place of `vm_ip`:** `vms: 3` · `min_vms: 2` · `max_vms: 3` · `vm_ips: .30 .32 .33` · and `max_replicas: 2`
> - 🧪 **`validate`:** `demo ok (release …, 3 VMs (2 to 3))`
> - ✅ **Remember:** the first address is `app-demo`'s; the order never changes

---

## Step 5 — What Terraform does with it: one module, `count`, and a `moved` block

Nothing to type here: `terraform/vm/main.tf` already reads the number. It is worth reading once:

```hcl
module "instance" {
  source = "../modules/instance"
  count  = var.vms

  name                  = count.index == 0 ? var.name : "${var.name}-${count.index + 1}"
  vm                    = merge(var.vm, { ip = var.ips[count.index] })
  vsphere               = var.vsphere
  deploy_ssh_public_key = var.deploy_ssh_public_key
}

moved {
  from = module.instance
  to   = module.instance[0]
}
```

| Line | What it means |
| --- | --- |
| `count = var.vms` | the same module, `vms` times: `module.instance[0]`, `[1]`, `[2]`. Staging and a lab without `vms` get `1` |
| `name = …` | number 0 keeps the name `app-demo`; the others are `app-demo-2`, `app-demo-3` |
| `vm = merge(var.vm, { ip = … })` | the same size and network for all; only the address is taken from `vm_ips`, in order |
| `moved { … }` | before `count`, the one VM was `module.instance`. This block says it is number 0 now, the same VM. Without it, the plan would destroy `app-demo` and make it again, and the plan guard would stop the job |

`scripts/lib.sh` hands Terraform the number and the addresses (`TF_VAR_vms`, `TF_VAR_ips`), and Terraform checks them
again: `vms` from 1 to 4 (the code's bound), one address per VM, the first one the VM's own. Lowering `vms` later removes the VMs of the
highest numbers: `app-demo-3` first.

**See the plan before anything is made.** Merge the merge request of Step 4 once `validate` is green. In the
pipeline that starts on `main`, column `prod`, open **`demo:lancer`**, 📍 **Run job with variables**: key
`PLAN_SEULEMENT`, value `1`, **Run job**. `demo:infra` follows by itself.

**What you should see** in `demo:infra`'s log (other lines left out):

```text
lab demo · mode plan · VMs app-demo, app-demo-2, app-demo-3 (10.10.0.30, 10.10.0.32, 10.10.0.33) · release 1.2.0 (…) · 2 copies of each, on each VM

===== Terraform: plan of the VMs of demo (3) =====
  # module.instance[1].vsphere_virtual_machine.vm will be created
  # module.instance[2].vsphere_virtual_machine.vm will be created
Plan: 2 to add, 0 to change, 0 to destroy.
module.instance[1].vsphere_virtual_machine.vm: create
module.instance[2].vsphere_virtual_machine.vm: create
Plan only: nothing is applied.
```

The two lines after the plan are the plan guard's (`scripts/tf-plan-guard.py`): two creates pass; a delete would stop
here, as in every launch a person makes. `app-demo` is not among them: it stays as it is.

**An older VM prints two lines more.** Did Terraform make your `app-demo` before `main.tf` had its `count`? Then the
plan and the guard also say, once, that it moved. Nothing changes in vSphere:

```text
  # module.instance.vsphere_virtual_machine.vm has moved to module.instance[0].vsphere_virtual_machine.vm
module.instance[0].vsphere_virtual_machine.vm: moved from module.instance.vsphere_virtual_machine.vm
```

**If it fails:** the plan says `1 to destroy`, or the job ends with `Automatic apply blocked for app-demo`: the
`moved` block is missing from your `main.tf`, or `vm_ips` does not start with `10.10.0.30`. Fix that; never launch
with `PROD_REPLACE_VM=1` here: it would rebuild `app-demo` empty.

**Every other lab, and staging.** They keep one VM. If it is older than the `count` too, their next plan shows the same
`has moved` line, once, with `0 to add, 0 to change, 0 to destroy`. The job applies it (only Terraform's memory
changes, nothing in vSphere), and the plans after it are empty again. The outputs gain two lines, `ips` and `names`, next to `ip` and `name`.

> **Cheatsheet — step 5**
> - 🧬 **`count = var.vms`:** one module, `vms` VMs, named `app-demo`, `app-demo-2`, `app-demo-3`
> - 🔀 **`moved`:** a VM made before `count` becomes number 0, untouched; a newer one is number 0 already
> - 👀 **Preview:** ▸ `demo:lancer` with `PLAN_SEULEMENT=1` → `Plan: 2 to add, 0 to change, 0 to destroy.`
> - ✅ **Remember:** a delete in the plan stops your launch; never answer it with `PROD_REPLACE_VM=1` here

---

## Step 6 — ▸ `demo:lancer`: the VMs are born, then filled

⚠️ **Choose a quiet hour, before you click.** `app-demo` works for real visitors, and it is touched twice. Its MySQL
restarts once, to publish its port: the site may show a database error for a few seconds. Then its two fronts are
started again once, as their range of ports shrinks to `3000`-`3001`: while the new VMs are not ready yet, the site may
answer `503` for those seconds. Is the backup of Step 2 done?

**A new pipeline first.** Clicking `demo:lancer` again in the preview's pipeline would not do it: GitLab runs the button
again, but not the three jobs behind it, as they have already passed; and **Retry** keeps the variable
`PLAN_SEULEMENT=1`. So: 📍 **App Lab › deploy › Build › Pipelines › New pipeline**, branch `main`, **New pipeline**. It
first runs staging's jobs again, with the pair that `staging.yml` names: normally, nothing changes there.

In that new pipeline, click ▸ **`demo:lancer`**, without a variable. Three jobs follow by themselves, as in Step 12 of
[The lab's sites](CLOUD.md), each now on three VMs. Keep pfSense's Stats page open beside the pipeline.

| Job | What it does now | Lines to look for |
| --- | --- | --- |
| `demo:infra` | Terraform: two clones of the template, side by side | `Apply complete! Resources: 2 added, 0 changed, 0 destroyed.`; the outputs `names` and `ips` with three entries |
| `demo:socle` | Ansible on three hosts at once: Docker, the site firewall, the agent on each; the database tasks on `app-demo` only, which now publishes `10.10.0.30:3306`; an empty network `app-db` on the two others | `===== Ansible: socle of the VMs of demo (3) =====`; `TASK [Start the database]` `changed: [app-demo]` (this first time only: Compose recreates the container to open its port; `ok` on later runs), `skipping: [app-demo-2]`, `skipping: [app-demo-3]`; a recap line per host |
| `demo:deployer` | Ansible on three hosts: the release on each VM, two fronts and two backs; the backup and the migrations on `app-demo` only; then each VM checks that pfSense reaches each of its fronts | six lines `pfSense received an HTTP 2xx reply from app-prod-demo front <id> on 10.10.0.3x:300x` |

**The moment between.** When `demo:infra` is green, the client shows `app-demo-2` and `app-demo-3` powered on, in the folder of
`VSPHERE_FOLDER` (`devops/apps`, beside `app-demo`), yet
pfSense still marks `front3` to `front6` **DOWN**: the VMs answer, nothing listens on their ports. A running VM is
not a ready one: Docker, the firewall and the copies come with the socle and deploy jobs, minutes later. Meanwhile the
health check keeps those places out, so every visitor still lands on `app-demo`. Expect `front3` to `front6` to turn
**UP** a few seconds after their VM's line in the deploy job.

**How long.** Not measured yet. Terraform makes both clones at the same time; the socle job installs Docker on two
fresh VMs; the deploy job pulls the images there. The first design guesses about eight minutes from the click to
the last UP: time it, and write your number here.

**What you should see** at the end of `demo:socle`, for each new VM:

```text
app-demo-2 is ready: Docker Compose …, database app_demo on 10.10.0.30, agent pushing to 10.10.0.10
```

and for `app-demo`, as before: `app-demo is ready: Docker Compose …, database app_demo, agent pushing to 10.10.0.10`.
The two short interruptions announced above are over when the deploy job is green.

**If it fails:** see [Mistakes every beginner makes](#mistakes-every-beginner-makes). The most likely: a deploy job
that waits 60 seconds and ends with `no fresh HTTP 2xx reply to pfSense on 10.10.0.32, ports [3000]` (the place is
missing in pfSense, or **Apply Changes** was not clicked in Step 3), and a back that cannot reach its database on a
new VM (Step 7 shows how to look).

> **Cheatsheet — step 6**
> - 🌙 **A quiet hour first:** `app-demo`'s database and fronts restart once
> - 🆕 **A new pipeline on `main`:** the preview's one does not run its three jobs a second time
> - ▶️ **▸ `demo:lancer`:** infra (2 added) → socle (three hosts, the database on `app-demo` only) → deployer (six ports checked)
> - 🔴 **Between infra and deploy:** the new places stay DOWN; no visitor goes there
> - ⏱️ **Time it:** from the click to the last UP; not measured yet
> - ✅ **Remember:** running is not ready

---

## Step 7 — Check: six places up, one database

**Give the new VMs a name on `applab`**, as Step 9 of [The lab's sites](CLOUD.md) did for `prod`:

```bash
cat >> ~/.ssh/config <<'EOF'
Host prod-2
    HostName 10.10.0.32
Host prod-3
    HostName 10.10.0.33
Host prod-2 prod-3
    User deploy
    IdentityFile ~/devops-lab/secrets/lab_ssh_key
EOF
```

**The copies of the second VM.** **On `applab`**:

```bash
ssh prod-2 sudo docker ps --filter name=app-prod-demo --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

**What you should see:** two fronts on `3000` and `3001`, two backs, and no MySQL:

```text
NAMES                   STATUS                   PORTS
app-prod-demo-front-1   Up 2 minutes (healthy)   0.0.0.0:3000->3000/tcp
app-prod-demo-front-2   Up 2 minutes (healthy)   0.0.0.0:3001->3000/tcp
app-prod-demo-back-1    Up 2 minutes (healthy)   80/tcp
app-prod-demo-back-2    Up 2 minutes (healthy)   80/tcp
```

**The database, open to the other VMs only.** **On `applab`**, three looks:

```bash
ssh prod sudo docker ps --filter name=app-mysql --format "{{.Names}} {{.Ports}}"
ssh prod sudo nft list chain inet app_lab_site db_sources
ssh prod-2 "timeout 3 bash -c '</dev/tcp/10.10.0.30/3306' 2>/dev/null && echo open || echo closed"
timeout 3 bash -c '</dev/tcp/10.10.0.30/3306' 2>/dev/null && echo open || echo closed
```

**What you should see:** MySQL published on the private address only; the rule with the two other places; the
port `open` from `app-demo-2`, and `closed` from `applab` itself:

```text
app-mysql-mysql-1 10.10.0.30:3306->3306/tcp, 33060/tcp
table inet app_lab_site {
	chain db_sources {
		ip saddr { 10.10.0.32, 10.10.0.33 } return
		drop
	}
}
open
closed
```

**pfSense.** 📍 **Services › HAProxy › Stats**, block `demo`: `front1` to `front6` **UP** (`L7OK/200`): every place has
its VM, none is left free. Open `https://demo.example.com` and reload it a few times: the
page is the same whichever VM answers. An hour later, the column **Total** of `front1` to `front6` shows close
numbers: pfSense gives each place its turn (`front1` and `front2` a little more, as they were alone at first).

**If it fails:** `closed` from `prod-2`: MySQL's port or the rule is missing on `app-demo` (the first two looks show
which); start a **new pipeline** on `main` and click ▸ `demo:lancer` there: its socle job writes both. `ssh prod-2` asks
for a password, or times out: the block above is missing or has a typo.

> **Cheatsheet — step 7**
> - 🔑 **`~/.ssh/config`:** `prod-2` → `.32`, `prod-3` → `.33`
> - 🐳 **`ssh prod-2 sudo docker ps --filter name=app-prod-demo`:** two fronts, two backs, no MySQL
> - 🗄️ **`10.10.0.30:3306`:** open from `prod-2`, closed from `applab`
> - ✅ **Remember:** six places UP, the ceiling reached; the database on `app-demo` alone

---

## Step 8 — Change the number later

| You want | In `instance.yml` | pfSense | What the plan says |
| --- | --- | --- | --- |
| A fourth VM | `vms: 4` is refused by `validate`: above `max_vms: 3` | — | — |
| A higher ceiling | first room on the vSphere and a free address; then `max_vms: 4` and a fourth address in `vm_ips` | two lines more, `front7` and `front8`, Apply | nothing, until `vms` rises |
| A fifth VM | `max_vms: 5` is refused by `validate`: 4 is the code's bound | — | — |
| One VM less | `vms: 2` | nothing | `module.instance[2]… will be destroyed`: **the job stops** (see below) |
| Back to one VM | not covered: the database's port and `vm_ips` stay as they are | — | — |

**Removing a VM.** A lower `vms` destroys the VM of the highest number, `app-demo-3` first, never `app-demo`. The
plan guard stops every delete in a launch made by a person. A VM other than `app-demo` keeps nothing, so losing it loses
no data, but its visitors of the moment would get errors until the health check takes it out. One removal passes the
guard: the autoscaler's, which takes the newest VM only, one at a time, and empties it first
([Autoscaling on vSphere](AUTOSCALE-VMS.md), Step 7). By hand, the only way is a reviewed plan and `PROD_REPLACE_VM=1`,
and only for a VM other than `app-demo`.

**With `autoscale: on`**, `vms` is no longer the number of VMs, only where it starts: read that guide first.

> **Cheatsheet — step 8**
> - ➕ **More:** raise `vms` up to `max_vms`; pfSense unchanged
> - ➖ **Fewer:** the plan deletes the highest number; the guard stops it, unless the autoscaler asked
> - ✅ **Remember:** never lower `vms` below `min_vms`; `validate` refuses it

---

## Step 9 — Everything on one page

**The order**

1. Backup: `ssh prod sudo /usr/local/lib/app-lab/db-backup.sh daily` (Step 2).
2. pfSense: production's fronts on `3000`, `3001`; the backend `demo` with `front1` … `front6`; Apply (Step 3).
3. `instance.yml`: `vms: 3`, `min_vms: 2`, `max_vms: 3`, `vm_ips: 10.10.0.30 10.10.0.32 10.10.0.33`, `max_replicas: 2`,
   no `vm_ip`; merge request; merge (Step 4).
4. ▸ `demo:lancer` with `PLAN_SEULEMENT=1`: two creates, nothing destroyed (Step 5).
5. At a quiet hour, a **new pipeline** on `main`, then ▸ `demo:lancer`: infra, socle, deployer; time it (Step 6).
6. `~/.ssh/config`: `prod-2`, `prod-3`; `docker ps`, the database's rule, Stats (Step 7).

**Commands you will use again**

| I want to… | Where | Command |
| --- | --- | --- |
| See a VM's copies | `applab` | `ssh prod-2 sudo docker ps --filter name=app-prod-demo` |
| See which places answer | pfSense | 📍 **Services › HAProxy › Stats** |
| See who may open the database | `applab` | `ssh prod sudo nft list chain inet app_lab_site db_sources` |
| See the plan without applying | GitLab | ▸ `demo:lancer` with `PLAN_SEULEMENT=1` |
| Check the file before pushing | PC | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/validate.sh` |

> **Cheatsheet — the three rules of more VMs**
> - 🧩 **More copies = more VMs**, each keeping nothing; the database apart, on `app-demo`
> - 🚪 **One module makes them identical; one door knocks on every place**, listed once
> - ⏱️ **A VM takes minutes:** scale early, between `min_vms` and `max_vms`

---

## Words

| Word | Meaning |
| --- | --- |
| Place | One server line of pfSense's backend: an address and a port where a copy of the front may be |
| `count` | A Terraform setting that makes several copies of a module or a resource, numbered from 0 |
| `moved` block | A Terraform block that says an object now has another address: no destroy, no create |
| Floor, ceiling | `min_vms` and `max_vms`: never fewer, never more VMs |
| Published port | A port of the VM that leads into a container; here `10.10.0.30:3306` into MySQL |
| `L7OK`, `L4CON`, `L4TOUT` | HAProxy's last check: the page answered / the connection was refused / nothing answered in time |

---

## Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `validate`: `vm_ip and vm_ips together` | `vm_ip` was kept | Delete `vm_ip`: the first address of `vm_ips` replaces it |
| `validate`: `… must be numbers with 1 <= min_vms <= vms <= max_vms <= 4` | a number out of order (`vms: 4` above `max_vms: 3`), above 4, or a word | Step 1's rule |
| `validate`: `vm_ips holds 2 address(es): it must hold max_vms (3)` | one address per place, `max_vms` of them | Write three addresses, even for a VM that does not exist yet |
| `validate`: `vm_ips: '10.10.0.31' is already used` | the address belongs to the gateway, `applab`, staging, another lab, or appears twice | A free address (Step 1) |
| `validate`: `… <= max_replicas <= 2` | more copies on one VM than its two places in pfSense | `max_replicas: 2` |
| The site answers `503` after Step 3 | the fronts of `app-demo` were on `3002` or `3003` | Step 3's check; keep that place until Step 6 |
| `demo:infra`: `1 to destroy`, then `Automatic apply blocked for app-demo` | an old `main.tf` without `moved`, `vm_ips` not starting with `10.10.0.30`, or a lower `vms` | Put it right; never `PROD_REPLACE_VM=1` for `app-demo` |
| `demo:infra`: `ips: at least one address per VM, and the first one is vm.ip.` | `lib.sh` and `terraform/vm` come from different versions of the repo | Pull both from the same commit |
| `demo:socle` waits five minutes on `app-demo-2`, then fails on SSH | the clone did not get its address: a VM already holds `10.10.0.32`, or cloud-init did not run | `ping 10.10.0.32` before the launch must fail; the template (Step 4 of [The lab's sites](CLOUD.md)) |
| `demo:deployer`: `no fresh HTTP 2xx reply to pfSense on 10.10.0.32, ports [3000]` | pfSense has no place `10.10.0.32:3000`, or its change was not applied | Step 3: the line, then **Apply Changes** |
| `demo:deployer`: the backs of `app-demo-2` never become healthy | they cannot reach `10.10.0.30:3306` | Step 7's three looks; then a new pipeline on `main` and ▸ `demo:lancer` there: its socle job writes `app-demo`'s rule and MySQL's port |
| No backup file and no backup timer on `app-demo-2` | only `app-demo` keeps the database | Expected: the backups are `app-demo`'s |

---

## What was tested, and what was not

On the PC, on 21 December 2026, without any vSphere, pfSense or GitLab:

- `scripts/test-scale-vms.py`: `validate`'s rule (accepted and refused cases), the plan guard with a move and two
  creates (and a delete still blocked), the inventory of three hosts and Ansible's added variables, the firewall and
  settings templates on the first VM and on the others; the lab's own `test-safeguards.py` and
  `test-gateway-replicas.py` unchanged and passing.
- Terraform 1.9: `fmt`, `validate`, and `terraform/vm/tests/vms.tftest.hcl` with a mock vSphere provider: one VM named
  and addressed as before; three VMs `app-demo`, `app-demo-2`, `app-demo-3`; five refused; too few addresses refused.
- Ansible: `--syntax-check` of the three playbooks. The rendered firewall rules passed `nft --check`.
- `validate.sh` on the lab's own `clients/` gives the same result as before.

Read in GitLab's documentation and code, not tried here: a second click on `demo:lancer` in the same pipeline does not
start again the jobs that have passed or failed; hence the new pipeline of Step 6.

Not tested, for the run: the `moved` line on a real state; two clones at once; the socle on three hosts; MySQL's
published port and the firewall rule on a real VM; the backs of `app-demo-2` reaching `10.10.0.30`; pfSense with six servers, and which last check it shows for a place without a VM
and for a VM not ready yet; every time.

---

## In a real project

| In this guide | In a real project | Why |
| --- | --- | --- |
| The database on `app-demo`, beside the copies | The database on a server of its own, or a managed one, with a replica | Then any VM can stop, `app-demo` included |
| pfSense lists six places by hand | The load balancer is told by the pipeline (an API, or service discovery) which VMs exist | No list to keep in step |
| The three VMs are deployed at once | One VM at a time (a rolling update), its place drained first | The site never loses all its copies together |
| You choose `vms`, then click; or [a scheduled pipeline](AUTOSCALE-VMS.md) every ten minutes | An autoscaling group behind a load balancer adds and removes VMs from a measure, between a minimum and a maximum | Nobody watches the load at night |
| A fresh VM installs Docker and pulls the images | A template that already holds them | Minutes become seconds |
| `count`: VMs numbered 0, 1, 2 | `for_each` with a name per VM | Removing one in the middle renumbers nothing |

Whatever the tools, the rules stay: copies that keep nothing inside, the state in one place, a health check on every
place, a floor and a ceiling, and scaling before the rush, because a VM takes minutes.
