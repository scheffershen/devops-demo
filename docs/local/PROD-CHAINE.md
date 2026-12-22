# Launching a lab: `prod-chaine.sh` step by step

**English** · [中文](PROD-CHAINE.zh.md) · Back to [the tutorial](TUTORIAL.md)

A lab is the lab's version of production: a "VM" of its own (`app-demo-vm`), its own bucket, its own database, and a
release that only changes when a person decides. That decision is one click on ▶ `demo:lancer` in the deploy
pipeline. Three jobs then follow by themselves, and each one runs the same script,
`repos/deploy/scripts/prod-chaine.sh`, with a different step: `infra`, `socle`, `deployer`. This guide opens that
script: how it knows what to do, how it refuses to do something dangerous, and how it reaches the lab's server. Every
log is real. You need no shell background. What Terraform and Ansible do for the lab is described in
[the deploy repo guide](DEPLOY.md), Step 6; here we look at the script that drives them.

| Job | Runs | What it does |
| --- | --- | --- |
| ▶ `demo:lancer` | `lancer-mode.sh` (after checks) | The only manual job: checks the repo, writes the mode of this launch into `lancer.env` |
| `demo:infra` | `prod-chaine.sh demo infra` | Terraform: the VM, the bucket, the database |
| `demo:socle` | `prod-chaine.sh demo socle` | Ansible: prepares the VM (packages, folders) |
| `demo:deployer` | `prod-chaine.sh demo deployer` | Ansible: puts the release on the VM, starts it, checks it |

![One button, then three steps of one script](../diagrams/pc-01-chain.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, purple: the jobs, green: data and
running sites, blue: Ansible and the app, grey: files and the gateway, red: a refusal). Each step ends with a
**cheatsheet** box; Step 14 gathers every command. The French words come from the jobs' names: *lancer* = launch,
*socle* = base, *déployer* = deploy, *appliquer* = apply, *plan seulement* = plan only.

---

## Step 1 — Why a lab waits for a click

The deploy repo has two ways to deploy:

| | Staging | A lab |
| --- | --- | --- |
| When | Every change of `staging.yml` on `main`, by itself | When a person clicks ▶ `<lab>:lancer` |
| What | The pair of images being tested | A frozen **release** (`releases/1.1.0.yml`) |
| Who decides | The pipeline | A person |

A lab plays the role of a customer's production: nobody wants it to change because someone pushed a commit. So its
jobs are **in every pipeline of `main`**, but they wait. The pipeline shows ▶ `demo:lancer` as a manual job; until
someone clicks it, `demo:infra`, `demo:socle` and `demo:deployer` stay `skipped`.

> **Cheatsheet — step 1**
> - 🕹️ **Staging:** automatic · **lab:** one click on ▶ `<lab>:lancer`
> - 🧊 **A lab runs a release**, frozen in `releases/`
> - ✅ **Remember:** until the click, the three steps are `skipped`

---

## Step 2 — The chain in the pipeline

The four jobs come from one template, `repos/deploy/ci/labo.yml`, included once per lab in `.gitlab-ci.yml`
(`inputs: lab: demo`). Its important lines:

```yaml
  # A lab never runs twice at the same time; two labs can run in parallel (one group per lab).
  resource_group: prod-$[[ inputs.lab ]]
```

```yaml
$[[ inputs.lab ]]:infra:
  extends: .chaine-$[[ inputs.lab ]]
  needs: ["$[[ inputs.lab ]]:lancer"]
  script:
    - sh scripts/prod-chaine.sh "$LAB" infra
```

- **`$[[ inputs.lab ]]`** is replaced by the lab's name when the file is included: `demo:infra`, `prod-demo`.
- **`needs:`** chains the jobs: `infra` starts as soon as `lancer` is done, `socle` after `infra`, `deployer` after
  `socle`. Each also "needs" `lancer`, to receive its file `lancer.env`.
- **`resource_group: prod-demo`**: two launches of the same lab never overlap; another lab could run at the same time.
- **`environment: prod-demo`**: GitLab lists every deployment of the lab in **Operate ▸ Environments ▸ prod-demo**.
- The jobs run in the image `hashicorp/terraform:1.9`, to which `before_script` adds Ansible, SSH, `jq` and
  `openssl`.

> **Cheatsheet — step 2**
> - 🧩 **One template per lab:** `ci/labo.yml`, `inputs: lab: <lab>`
> - 🔗 **needs:** lancer → infra → socle → deployer
> - 🚦 **resource_group:** one launch of a lab at a time
> - ✅ **Remember:** Operate ▸ Environments ▸ prod-demo lists every deployment

---

## Step 3 — `lancer`: check, then write the mode

▶ `demo:lancer` checks the whole repo once more before anything touches the lab, then writes the mode. From its real
log:

```
$ sh scripts/validate.sh
…
Everything is valid.
$ terraform -chdir=terraform fmt -check -recursive
$ ANSIBLE_CONFIG=ansible/ansible.cfg ansible-playbook --syntax-check -i localhost, ansible/socle.yml ansible/deployer.yml
playbook: ansible/socle.yml
playbook: ansible/deployer.yml
$ sh scripts/lancer-mode.sh "$LAB"
Mode of this launch:
APP_LAB=demo
APP_MODE=appliquer
```

1. `validate.sh`: every file of the repo ([Checking before deploying](VALIDATE.md)).
2. `terraform fmt -check`: the Terraform files are written in Terraform's standard layout.
3. `ansible-playbook --syntax-check`: the two playbooks can be read by Ansible.
4. `lancer-mode.sh`: writes `lancer.env`, kept for 7 days as an **artifact** of the job (a file GitLab passes on to
   the next jobs).

Why a file and not a variable? A variable passed from one job to the next loses against a project or group variable
of the same name. A file named in `needs:` arrives as it was written.

> **Cheatsheet — step 3**
> - ✅ **Checks:** validate.sh · terraform fmt · ansible syntax-check
> - 📄 **lancer.env:** the mode of this launch, an artifact kept 7 days
> - ✅ **Remember:** a failed check stops the launch before the lab is touched

---

## Step 4 — The mode, and its safety rule

![lancer.env decides what the three steps may do](../diagrams/pc-02-modes.svg)

▶ `demo:lancer` accepts two options, given as variables when you start it (in GitLab: the ▶ button's
**Run job with variables**; from the terminal: `python status.py --play deploy demo:lancer PLAN_SEULEMENT=1`):

| Option | In `lancer.env` | Effect |
| --- | --- | --- |
| (none) | `APP_MODE=appliquer` | Normal launch: infra applies, socle and deployer run |
| `PLAN_SEULEMENT=1` | `APP_MODE=plan` | infra shows Terraform's plan and applies nothing; socle and deployer do nothing |
| `PROD_REPLACE_VM=1` | `APP_REMPLACER_VM=1` | Accepts a plan that destroys or replaces something (Step 8) |

Every step of `prod-chaine.sh` starts by reading that file, and refuses anything unexpected:

```sh
unknown_mode() { echo "MODE INCONNU : RIEN N'EST APPLIQUÉ ($1)" >&2; exit 1; }
[ -f lancer.env ] || unknown_mode "lancer.env missing: relaunch $LAB:lancer"
env_get() { sed -n "s/^$1=//p" lancer.env | head -n 1; }
[ "$(env_get APP_LAB)" = "$LAB" ] || unknown_mode "lancer.env was written for another lab"
APP_MODE="$(env_get APP_MODE)"
case "$APP_MODE" in plan|appliquer) ;; *) unknown_mode "APP_MODE='$APP_MODE'" ;; esac
```

`MODE INCONNU : RIEN N'EST APPLIQUÉ` means "unknown mode: nothing is applied". Three cases lead there: no file (for
example a job retried more than 7 days later, when the artifact has expired), a file written for another lab, or a
mode that is neither `plan` nor `appliquer`. In doubt, the script does **nothing**: the safe default for production.

> **Cheatsheet — step 4**
> - 🎛️ **Options:** `PLAN_SEULEMENT=1` (look only) · `PROD_REPLACE_VM=1` (accept a replacement)
> - 🛑 **MODE INCONNU:** no file, another lab, or an odd mode → nothing applied
> - ✅ **Remember:** in doubt, do nothing

---

## Step 5 — What the lab must run

Next, the script reads the lab's file and its release:

```sh
RELEASE="$(yaml_get "$INSTANCE" release)"
FRONT_TAG="$(yaml_get "releases/$RELEASE.yml" front)"
BACK_TAG="$(yaml_get "releases/$RELEASE.yml" back)"
```

`clients/demo/instance.yml` says `release: 1.1.0`; `releases/1.1.0.yml` names the two images. The same way it reads
`ssh_port`, `host`, `bucket` and `replicas` (1 when absent). Its first printed line sums it all up (real):

```
lab demo · mode appliquer · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
```

Every step prints this line first, so each job's log says what it worked on.

> **Cheatsheet — step 5**
> - 📄 **instance.yml → release → releases/X.yml → two tags**
> - 🧾 **First line:** lab · mode · release · tags · copies
> - ✅ **Remember:** to ship another release, change `release:` and click ▶

---

## Step 6 — Each lab's own secrets

A lab has its own S3 key and its own database password, stored as CI/CD variables whose names contain the lab's name:

| For the lab `demo` | Variable |
| --- | --- |
| S3 secret key (user `app-demo`) | `PROD_DEMO_S3_SECRET` |
| Database password (user `app_demo`) | `PROD_DEMO_DB_PASSWORD` |

The script builds those names from the lab's:

```sh
LAB_UPPER="$(printf '%s' "$LAB" | tr 'a-z-' 'A-Z_')"
S3_ACCESS_KEY="app-$LAB"
eval "S3_SECRET_KEY=\${PROD_${LAB_UPPER}_S3_SECRET:-}"
```

- `tr 'a-z-' 'A-Z_'` turns `demo` into `DEMO` (and a dash into `_`).
- `eval` runs a line the script builds itself: here `S3_SECRET_KEY=${PROD_DEMO_S3_SECRET:-}`. It is how a shell reads a
  variable whose **name** is only known while running.

Each step then checks what it needs with `: "${NAME:?message}"`, which stops with a clear message when a variable is
missing, for example `variable PROD_DEMO_S3_SECRET missing`. The values are never printed.

> **Cheatsheet — step 6**
> - 🔑 **Per lab:** `PROD_<LAB>_S3_SECRET`, `PROD_<LAB>_DB_PASSWORD`
> - 🔤 **`tr`** makes the name, **`eval`** reads the variable
> - ✅ **Remember:** a missing secret stops the step with its name, never its value

---

## Step 7 — `infra`: Terraform, counted in plain words

**Where Terraform keeps its memory.** Terraform remembers what it created in a **state**. The script tells it to keep
that state in GitLab, one per lab, locked while a job uses it:

```sh
    export TF_HTTP_ADDRESS="$CI_API_V4_URL/projects/$CI_PROJECT_ID/terraform/state/$LAB"
```

You can see it in GitLab: **Operate ▸ Terraform states**, a state named `demo`.

**What Terraform needs to know** is passed as `TF_VAR_<name>` variables: `TF_VAR_lab`, `TF_VAR_bucket`,
`TF_VAR_vm_template`, the S3 key, the database name and password. Terraform reads them as its inputs.

**Plan, then count.** Terraform writes its plan to a file, then the script counts it with `jq` (a tool that reads JSON):

```sh
    terraform plan -input=false -no-color -out=tfplan
    terraform show -json tfplan > plan.json
    changes="$(jq '[.resource_changes[]? | select(.change.actions != ["no-op"])] | length' plan.json)"
    deletes="$(jq '[.resource_changes[]? | select(.change.actions | index("delete"))] | length' plan.json)"
    echo "In plain words: $changes resource(s) to create or change, of which $deletes to destroy or replace."
```

The real end of the last `demo:infra`:

```
No changes. Your infrastructure matches the configuration.
…
In plain words: 0 resource(s) to create or change, of which 0 to destroy or replace.
===== 2/2 Terraform: apply =====
No change: nothing to apply.
```

The VM, the bucket and the database were all there already, as the repo describes them.

> **Cheatsheet — step 7**
> - 🧠 **State:** in GitLab, Operate ▸ Terraform states, one per lab
> - 📥 **Inputs:** `TF_VAR_*`
> - 🧮 **In plain words:** changes and deletes, counted by `jq`
> - ✅ **Remember:** `No change: nothing to apply.` is the usual end

---

## Step 8 — The safety stop: nothing is destroyed by accident

![infra: make a plan, count it, then decide](../diagrams/pc-03-infra.svg)

After counting, `infra` asks four questions, in order:

```sh
    if [ "$APP_MODE" = plan ]; then echo "Plan only (PLAN_SEULEMENT=1): nothing is applied."; exit 0; fi
    if [ "$changes" -eq 0 ]; then echo "No change: nothing to apply."; exit 0; fi
    if [ "$deletes" -gt 0 ] && [ "$APP_REMPLACER_VM" != 1 ]; then
```

The third one protects the lab. Replacing the VM means a new, empty server: whatever was on the old one is gone. So a
plan that destroys or replaces anything is **refused**, unless the launch said `PROD_REPLACE_VM=1`.

A real case. To test another VM template, `clients/demo/instance.yml` was changed to `vm_template:
applab/vm-template:24.04-r2`. Terraform's plan (shortened):

```
  # docker_container.vm must be replaced
-/+ resource "docker_container" "vm" {
…
  # docker_image.template must be replaced
-/+ resource "docker_image" "template" {
      ~ name         = "applab/vm-template:24.04" -> "applab/vm-template:24.04-r2" # forces replacement
…
Plan: 2 to add, 0 to change, 2 to destroy.
In plain words: 2 resource(s) to create or change, of which 2 to destroy or replace.
===== 2/2 Terraform: apply =====
This plan destroys or replaces 2 resource(s). Read it above, then relaunch demo:lancer with PROD_REPLACE_VM=1 to accept it.
```

`-/+` means "destroy, then create a replacement", and `# forces replacement` names the change that causes it. The job
failed, `socle` and `deployer` were skipped, and the lab kept running untouched. The test was undone by the next
commit.

> **Cheatsheet — step 8**
> - ❓ **In order:** plan mode? no change? destroys without permission? otherwise apply
> - `-/+` **= replace** · `# forces replacement` **= why**
> - ✅ **Remember:** read the plan; only if you mean it, `PROD_REPLACE_VM=1` in a new pipeline (Step 9 says why)

---

## Step 9 — Looking without touching: `PLAN_SEULEMENT=1`

To see what a launch **would** do, start ▶ `demo:lancer` with `PLAN_SEULEMENT=1`. A real run, started from the
terminal on the last pipeline of `main`:

```powershell
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
```

```
played demo:lancer (job #406) with 1 variable(s)
```

The four jobs, real ends of their logs:

```
Mode of this launch:
APP_LAB=demo
APP_MODE=plan
```

```
In plain words: 0 resource(s) to create or change, of which 0 to destroy or replace.
===== 2/2 Terraform: apply =====
Plan only (PLAN_SEULEMENT=1): nothing is applied.
```

```
lab demo · mode plan · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
===== 1/1 Ansible: socle =====
Plan only: nothing to do.
```

```
lab demo · mode plan · release 1.1.0 (front:sha-206e9b28 back:sha-4627c4cb) · 2 copies of each
===== 1/1 Ansible: deploy release 1.1.0 =====
Plan only: nothing to do.
```

All four green, and the lab untouched: the same four containers kept running, and the site kept answering. Use it
before any launch you are unsure of: change `instance.yml` or a release on `main`, start a plan-only launch, read
`demo:infra`, and only then launch for real.

⚠️ **Launch for real from a new pipeline:** 📍 **deploy › Build › Pipelines › New pipeline**, branch `main`, and click ▶
`demo:lancer` there. Clicked again in the same pipeline, the button runs, but GitLab does not start again the jobs behind
it that have already passed or failed; and **Retry** keeps the variables of the first launch. The same goes for
accepting a plan with `PROD_REPLACE_VM=1` (Step 8).

One side effect to know: GitLab counts the green `demo:deployer` as a deployment, so **Operate ▸ Environments ▸
prod-demo** lists this run too, although nothing was deployed. The job's log says `mode plan`.

> **Cheatsheet — step 9**
> - 👀 **PLAN_SEULEMENT=1:** infra shows the plan, nothing is applied, socle and deployer do nothing
> - 🧪 **Use it first** when unsure what a launch will do; then a new pipeline to launch for real
> - ✅ **Remember:** the environment lists it as a deployment; the log says `mode plan`

---

## Step 10 — `socle` and `deployer`: reaching the VM

![socle and deployer reach the VM through the gateway](../diagrams/pc-04-reach-vm.svg)

Ansible connects to a server over SSH. The lab's VM publishes no port: its SSH server is reached through the gateway,
on the lab's `ssh_port`. The script prepares that before each Ansible step:

```sh
  printf 'app-%s ansible_host=127.0.0.1 ansible_port=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' \
    "$LAB" "$SSH_PORT" "$HOME/.ssh/lab_key" > inventory.ini
```

- The private key, the File variable `PROD_DEPLOY_SSH_KEY`, is copied to `~/.ssh/lab_key`, readable by its owner only.
- `inventory.ini`, Ansible's list of servers, gets one line: the server `app-demo` is at `127.0.0.1`, port `2222`, user
  `deploy`. The gateway passes the connection on to `app-demo-vm` ([the gateway guide](GATEWAY.md), Step 8).

**`socle`** runs `ansible/socle.yml`. Real end of the last run:

```
TASK [Show the Compose version] ************************************************
ok: [app-demo] => 
    msg: Docker Compose 2.40.3+ds1-0ubuntu1~24.04.1 is ready on app-demo
PLAY RECAP *********************************************************************
app-demo                   : ok=9    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0   
```

The **recap** is Ansible's summary: `ok` tasks found things as they should be, `changed` tasks had to change
something, `skipped` ones did not apply. `changed=0`: the VM was already prepared.

**`deployer`** needs more: the read-only registry token, the lab's database password and S3 key (passed to Ansible
through the **environment**, never on its command line, where any process could read them), and a line in the job's
`/etc/hosts`, so its final check can ask `https://demo.localhost` like a visitor. Then:

```sh
    ansible-playbook -i inventory.ini ansible/deployer.yml \
```

with every fact of Step 5 given as `-e name=value`. Real end of the last run:

```
TASK [Show what was migrated] **************************************************
ok: [app-demo] => 
    msg: 'No pending migration: no backup, nothing applied.'
TASK [Start or update the stack] ***********************************************
changed: [app-demo]
…
TASK [Report] ******************************************************************
ok: [app-demo] => 
    msg: 'Lab demo serves release 1.1.0 (front sha-206e9b28, back sha-4627c4cb) on https://demo.localhost.
        Database and storage: {"status":"ok","version":"sha-4627c4cb","database":{"status":"ok","migrations":2,"visits":7},"storage":{"status":"ok"}}'
PLAY RECAP *********************************************************************
app-demo                   : ok=12   changed=3    unreachable=0    failed=0    skipped=2    rescued=0    ignored=0   
```

Three tasks changed something (the Compose file, the lab's settings with its new number of copies, the running
stack); the backup and the migrations were skipped because no migration was pending. What each task does is in
[the deploy repo guide](DEPLOY.md), Step 6.

> **Cheatsheet — step 10**
> - 🔑 **Key:** `PROD_DEPLOY_SSH_KEY` → `~/.ssh/lab_key`
> - 📋 **inventory.ini:** `127.0.0.1`, the lab's `ssh_port`, user `deploy`
> - 📊 **Recap:** ok · changed · skipped · failed
> - ✅ **Remember:** secrets go through the environment, never the command line

---

## Step 11 — Reading the code: one script, three steps

The script's skeleton is a `case` on its second argument:

```sh
LAB="${1:?usage: prod-chaine.sh <lab> <step>}"
STEP="${2:?usage: prod-chaine.sh <lab> <step>}"
```

```sh
case "$STEP" in
  infra)
```

Everything before the `case` (the mode, the release, the secrets) is shared by the three steps; each branch does only
its own part. A step name it does not know ends with `unknown step '<step>'`. One script for three jobs means one
place to read, and the three jobs always agree on the release and the mode.

> **Cheatsheet — step 11**
> - 🧩 **Shared part:** mode, release, secrets · **case:** infra, socle, deployer
> - ✅ **Remember:** `prod-chaine.sh <lab> <step>`

---

## Step 12 — Try it yourself

1. **Read the last launch.** In `devops-lab`: `python status.py --log deploy demo:infra 20`, then the same for
   `demo:socle` and `demo:deployer`. Find the first line of Step 5 and each recap.
2. **Open Terraform's memory.** In GitLab, the deploy project, **Operate ▸ Terraform states**: the state `demo`.
3. **Open the environment.** **Operate ▸ Environments ▸ prod-demo**: every launch that reached `deployer`.
4. **Look without touching.** On the last pipeline of `main`: `python status.py --play deploy demo:lancer
   PLAN_SEULEMENT=1`, then `python status.py --wait`. Read `demo:infra`: does it say `Plan only`?
5. **Read the mode file.** In GitLab, open the job `demo:lancer` of that pipeline, then **Browse** its artifacts:
   `lancer.env`.

---

## Step 13 — Command cheat sheet

| I want to… | How |
| --- | --- |
| Launch the lab | ▶ `demo:lancer` on the last pipeline of `main`, or `python status.py --play deploy demo:lancer`; already launched there? A **New pipeline** first |
| Only see Terraform's plan | the same, with `PLAN_SEULEMENT=1` |
| Accept a plan that replaces the VM | the same, with `PROD_REPLACE_VM=1`, after reading the plan |
| Read a step's log | `python status.py --log deploy demo:infra` (or `demo:socle`, `demo:deployer`) |
| Wait for the chain | `python status.py --wait` |
| See Terraform's state | GitLab: Operate ▸ Terraform states |
| See the lab's deployments | GitLab: Operate ▸ Environments ▸ prod-demo |

---

## Step 14 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Manual job | A job that waits for a click | ▶ `demo:lancer` |
| Artifact | A file a job leaves for the next jobs | `lancer.env` |
| Mode | What this launch may do | `appliquer`, `plan` |
| State | Terraform's memory of what it created | GitLab, Operate ▸ Terraform states |
| Plan | What Terraform would change, before changing it | `tfplan`, `plan.json` |
| Replacement | Destroy, then create again | `-/+`, refused without `PROD_REPLACE_VM=1` |
| Inventory | Ansible's list of servers | `inventory.ini` |
| Recap | Ansible's summary of a run | `ok=12 changed=3 …` |
| `eval` | Run a command the script builds while running | reading `PROD_<LAB>_…` |

---

## Step 15 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The lab did not change after a push | A lab changes only on a click | Click ▶ `demo:lancer` |
| `MODE INCONNU : RIEN N'EST APPLIQUÉ (lancer.env missing: relaunch demo:lancer)` | A step was retried after its artifact expired (7 days) | Start a new pipeline on `main` and click ▶ `demo:lancer` there |
| `This plan destroys or replaces N resource(s). …` | The plan replaces the VM or something else | Read the plan; only if it is wanted, a new pipeline and ▶ `demo:lancer` with `PROD_REPLACE_VM=1` |
| `variable PROD_DEMO_S3_SECRET missing` (or `…_DB_PASSWORD`) | The lab's secrets were never created | Run `python bootstrap.py` ([Setting up GitLab](BOOTSTRAP.md)) |
| `File variable PROD_DEPLOY_SSH_KEY missing` | The deploy key is absent | Run `python bootstrap.py` |
| `unknown lab 'x' (no clients/x/instance.yml)` | The job names a lab without its folder | Add `clients/x/instance.yml`, or fix the include in `.gitlab-ci.yml` |
| Ansible: `UNREACHABLE` | Nothing answers on `127.0.0.1:<ssh_port>` | Is the gateway running, with the lab's SSH route? `docker ps`; [Bringing the gateway up to date](GATEWAY-APPLY.md) |
| A launch waits before starting | Another launch of the same lab is running (`resource_group`) | Wait for it to end |

---

## In a real project

The pieces are the same in most companies. A **manual approval** (a protected environment, a "deploy to production"
button, sometimes two people) starts the release. **Terraform** runs `plan`, a person reads it, and only then `apply`,
often in a tool like Atlantis or Terraform Cloud that posts the plan on the merge request. A plan that destroys
something needs an explicit approval, as `PROD_REPLACE_VM=1` here. **Ansible** (or another configuration tool)
prepares the servers and deploys the release, reaching them through a **bastion** host the way the lab reaches its VM
through the gateway, with keys from a secret manager. And every production change leaves a trace: who clicked, which
release, which plan, for example for `app.example.com`. The rules of this guide stay: one click, a safe default, a
plan you can read, and nothing destroyed by accident.
