# The deploy-cloud repo: a tour, file by file

**English** · [中文](DEPLOY.zh.md) · Back to [The lab's sites on OVHcloud](CLOUD.md)

`repos/deploy-cloud` is the repo that puts the lab's sites on OVHcloud. It holds about 2,800 lines in 53 files, and it builds nothing: it says **which versions run where**, and holds the tools that put them there. It is shaped after a real production repo: Terraform creates the servers, each server keeps its own database and saves it every night, a job records a release, and a monitoring stack watches the whole. This tour opens every folder and every script, and says what each line or block of lines does. You need nothing installed to read it. To follow along, open the folder `repos\deploy-cloud` in your editor and keep it next to this page.

[The lab's sites on OVHcloud](CLOUD.md) tells you what to **do**, step by step. This page tells you what the repo does **when you have done it**. The local lab has the same tour for its own repo: [The deploy repo: a guided tour](../local/DEPLOY.md).

| Step | You open | You learn |
| --- | --- | --- |
| 1 | the whole folder | what each folder is for |
| 2 | `site.env`, `staging.yml`, `releases/`, `clients/` | the four files that hold facts |
| 3 | `.gitlab-ci.yml` | which job runs when |
| 4 | `scripts/lib.sh` | the tools every script shares |
| 5 | `scripts/validate.sh` | the checks that need no server |
| 6 | `scripts/staging-wait-images.sh` | how a job waits for the images |
| 7 | `terraform/` | how a VM is cloned and sets itself up |
| 8 | `scripts/staging-infra.sh`, `ansible/socle.yml` | how a new VM becomes ready for a site |
| 9 | `compose/mysql`, `scripts/db-backup.sh` | a VM's own database, and its backups |
| 10 | `compose/staging`, `scripts/staging-deploy.sh` | how staging is deployed over SSH |
| 11 | `scripts/staging-e2e.sh` | the 21 checks a pipeline makes as a visitor |
| 12 | `scripts/release-record.sh` | how a tested pair gets a name |
| 13 | `ci/labo.yml`, `scripts/prod-chaine.sh`, `ansible/deployer.yml` | the button of a lab, and its three jobs |
| 14 | `compose/agent`, `compose/ops`, `ansible/ops.yml` | the monitoring |
| 15 | this page | everything on one page |

![The folders of deploy-cloud, and who reads each one](../diagrams/dcloud-01-map.svg)

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says at its bottom what its colours mean. Tables named **Line** point at the line numbers your editor shows. A line that starts with `#` in a file is a comment: a note for the reader, which the computer skips. Each step ends with a **cheatsheet** box; Step 15 gathers them.

**Three words before you start.**

| Word | Meaning |
| --- | --- |
| Job | One task of a pipeline. GitLab hands it to the runner, which runs it in a fresh container on the VM `applab` |
| Script | A text file of commands, run from top to bottom. Here they are all `sh` scripts |
| Variable | A name that holds a value: `$STAGING_HOST` means "the value of `STAGING_HOST`" |

---

## Step 1 — The map: ten entries, three kinds of files

```
deploy-cloud/
├── site.env                  the addresses of this installation
├── staging.yml               the pair of versions staging runs
├── releases/1.1.0.yml        a pair, frozen under a name
├── clients/demo/instance.yml one lab
├── .gitlab-ci.yml            the pipeline
├── ci/labo.yml               the jobs of one lab
├── scripts/                  one script per job, lib.sh, db-backup.sh
├── compose/                  staging, prod (a site) · mysql · agent · ops
├── terraform/                the VMs
└── ansible/                  what is installed on a VM
```

Every file is one of three kinds:

| Kind | Files | Who changes it |
| --- | --- | --- |
| **Facts**: what must be true | `site.env`, `staging.yml`, `releases/`, `clients/` | you, the `staging:bump` jobs of back and front, and the job `release:record` |
| **Orchestration**: which job, when | `.gitlab-ci.yml`, `ci/labo.yml` | rarely anybody |
| **Tools**: how a job does its work | `scripts/`, `compose/`, `terraform/`, `ansible/` | rarely anybody |

A deployment is a change of a **fact** file, committed in git. The tools notice the change and make the servers match. Nobody types a command on a server.

**What the repo does not hold.** No password and no secret key: they are CI/CD variables of GitLab. And nothing creates the gateway, the VM `applab`, the template or the buckets: those are made by hand, once, in the other guide.

> **Cheatsheet — step 1**
> - 🧾 **Facts:** `site.env` (where), `staging.yml` and `releases/` (which versions), `clients/` (which labs)
> - 🎼 **Orchestration:** `.gitlab-ci.yml` and `ci/labo.yml`
> - 🧰 **Tools:** `scripts/`, `compose/`, `terraform/`, `ansible/`
> - ✅ **Remember:** to deploy is to change a fact file and push

---

## Step 2 — The four fact files

### `site.env`: where things are

The only file you must fill in before the first push. It has 52 lines, 26 of them values, in six groups.

| Line | Name | What it holds |
| --- | --- | --- |
| 1–3 | comments | the rule of the file: addresses here, secrets never |
| 6 | `REGISTRY` | the image registry of the company GitLab, with its port |
| 10–12 | `NET_PREFIX`, `NET_GATEWAY`, `NET_DNS` | the private network: every VM Terraform creates gets these three |
| 14–15 | `DNS_ZONE`, `PUBLIC_IP` | only for a managed client's optional DNS record |
| 18 | `OPS_IP` | the VM `applab`: the runner and the monitoring |
| 23–28 | `VSPHERE_SERVER` … `VSPHERE_NETWORK` | where vSphere puts a new VM: vCenter, datacenter, cluster, resource pool, datastore, port group |
| 30 | `VSPHERE_TEMPLATE` | the template every VM is cloned from |
| 32 | `VSPHERE_FOLDER` | the folder of the VMs Terraform makes (`devops/apps`); empty: the datacenter's root |
| 35 | `STAGING_HOST` | the public name of staging: a route of the gateway |
| 36–39 | `STAGING_VM_IP`, `_CPU`, `_MEMORY_MB`, `_DISK_GB` | the address and the size of the staging VM |
| 43–44 | `S3_ENDPOINT`, `S3_REGION` | the address of the Object Storage |
| 46–47 | `STAGING_S3_BUCKET`, `STAGING_S3_ACCESS_KEY` | staging's bucket, and the **name** of its S3 key |
| 48 | `PROD_DEMO_S3_ACCESS_KEY` | the name of the lab demo's S3 key |
| 52 | `GRAFANA_HOST` | the public name of the monitoring's pages |

An S3 key has two halves. The **access key** is a name, like a login: it sits here. The **secret key** is the password: it is a CI/CD variable. The file is plain `NAME=value` lines, because `scripts/lib.sh` reads it with one command (Step 4).

### `staging.yml`: what staging runs

```yaml
front: sha-ce78123c
back: sha-d07c2d11
```

Two lines that matter, lines 4 and 5. Each names an image by its **tag**: `sha-` and the first 8 characters of the commit that built it. You never edit this file. The job `staging:bump` of back and of front writes its line after each push on `dev`, and that commit starts this repo's pipeline.

### `releases/1.1.0.yml`: a pair, frozen

Same two lines, under a version number. A release is a pair that passed the checks on staging **together**. Once written, the file never changes: `1.1.0` means the same two images forever. You do not write it either: the job `release:record` proposes it (Step 12).

### `clients/demo/instance.yml`: one lab

| Line | Key | What it says |
| --- | --- | --- |
| 3 | `name: Demo Lab` | the name the site shows |
| 4 | `release: 1.1.0` | which file of `releases/` this lab runs |
| 7 | `vm_ip` | the address of the lab's VM on the private network |
| 8–10 | `vm_cpu`, `vm_memory_mb`, `vm_disk_gb` | the size of that VM |
| 12 | `host` | the public name of the lab's site |
| 14 | `bucket` | the lab's bucket in the Object Storage |
| 17 | `replicas: 2` | copies of the front and of the back a deployment starts |
| 18 | `max_replicas: 4` | the most copies allowed: the gateway knows four ports |

To move a lab to another release, you change line 4 and push. That is the whole act of "shipping to production". Lines 7 to 10 are enough for Terraform to create the server: no other file describes it.

![Where each setting of staging's back comes from](../diagrams/dcloud-03-values.svg)

> **Cheatsheet — step 2**
> - 📍 **`site.env`:** addresses, vSphere names and key **names**; filled in once
> - 🔖 **`staging.yml`:** two tags, written by `staging:bump`, never by you
> - 🧊 **`releases/X.Y.Z.yml`:** a pair that never changes, proposed by `release:record`
> - 🏷️ **`clients/<lab>/instance.yml`:** the lab's VM, and `release:`, the line you change to ship
> - ✅ **Remember:** an access key is a name; a secret key is a CI/CD variable

---

## Step 3 — The pipeline: `.gitlab-ci.yml`

This file tells GitLab which jobs exist and when they run. It has 137 lines.

| Line | What it does |
| --- | --- |
| 5–10 | `workflow`: when a pipeline exists at all. One for a merge request, one for a push on a branch, never both for the same commit |
| 13 | `stages`: the columns of the pipeline, left to right. `prod` holds a lab's button, `prod:demo` its three jobs, `ops` the monitoring |
| 15–18 | `include`: reads `ci/labo.yml` once, with `lab: demo`. That creates the four jobs of the lab (Step 13) |
| 20–21 | `default: image`: unless a job says otherwise, it runs in a container that holds the Docker client |
| 23–25 | `.on-main`: a rule with a name. A job that uses it runs on `main` only, and never in a merge request |
| 28–33 | `.machines`: a second shared block: the Terraform image, with Ansible, SSH, `curl` and `jq` added. The jobs that create or prepare a machine use it (`extends`) |
| 35–39 | `validate`: runs on every pipeline. One line of work: `sh scripts/validate.sh` |
| 41–53 | `prepare`: waits for the images, then publishes `tags.env` as a **dotenv report**: GitLab turns its lines into variables of the next jobs |
| 58–65 | `infra:staging`: makes the staging VM exist and be ready (Steps 7 to 9) |
| 67–83 | `deploy:staging`: waits for `prepare` and `infra:staging` (`needs`), adds an SSH client, then one script |
| 85–103 | `e2e:staging`: one script; its results are kept 7 days and shown in the pipeline's **Tests** tab |
| 107–120 | `release:record`: a manual job, in a small Alpine image with `curl` and `jq` |
| 124–137 | `ops:apply`: a manual job, alone in its column; `needs: []` lets it start without waiting for any other |

Four words come back in every job:

| Word | Meaning |
| --- | --- |
| `tags: [staging-runner]` | which runner may take the job. Step 8 of the other guide gave these tags to the runner of `applab` |
| `rules: !reference [.on-main, rules]` | "use the rule named `.on-main`": one place to change it for all jobs |
| `resource_group: staging` | two pipelines never run this job at the same time: the second waits |
| `after_script: rm -rf …/.docker-config` | removes the registry login the job wrote, even when the job failed |

Two jobs may end with the exit code 3, which GitLab shows as a warning, not a failure: `e2e:staging`, when a newer pipeline replaced its pair (Step 11), and `release:record`, when it was clicked without a version (Step 12). `release:record` is optional (`allow_failure: true` in its rule): any failure of it is orange too, so read its log.

![The pipeline of deploy-cloud: six jobs for staging, four for a lab, one for the monitoring](../diagrams/dcloud-02-pipeline.svg)

> **Cheatsheet — step 3**
> - 🧱 **Stages:** `validate` → `prepare` → `infra` → `deploy` → `e2e` → `release` → `prod` → `prod:demo` → `ops`
> - 🔀 **On a merge request:** `validate` only · **on `main`:** everything
> - 🔗 **`needs`:** a job starts as soon as the jobs it names are green
> - 🖐️ **Three manual jobs:** `release:record`, `demo:lancer`, `ops:apply`
> - ✅ **Remember:** every job is one line, `sh scripts/<something>.sh`: the work is in the scripts

---

## Step 4 — The toolbox: `scripts/lib.sh`

Every script starts with `. scripts/lib.sh`. The dot means "read this file as if its lines were written here": the script gets all the names and tools below. The file has 132 lines.

| Line | Name | What it gives |
| --- | --- | --- |
| 5 | `. ./site.env` | every address of `site.env` becomes a variable. This is why that file is plain `NAME=value` |
| 6 | `REGISTRY_GROUP` | `app-lab`, the group that holds the images |
| 9–11 | `yaml_get FILE KEY` | the value of a `key: value` line. `yaml_get staging.yml front` prints `sha-ce78123c` |
| 14–16 | `title TEXT` | prints `===== TEXT =====` in the job log, so you see which step broke |
| 19–26 | `registry_login` | logs Docker in to the registry with the read-only **deploy token**, kept in the job's own folder |
| 30 | `GATEWAY_SLOTS=4` | the gateway lists four ports per lab: never more copies of a front than that |
| 35–43 | `deploy_ssh_setup` | installs the SSH key of the user `deploy` in the job |
| 46–50 | `ansible_setup NAME IP` | the same, then writes an **inventory**: a one-line file that tells Ansible where the machine is |
| 53–58 | `labs` | prints the names of the labs: the folders of `clients/` |
| 61–64 | `STAGING_DB_NAME`, `db_name LAB` | the names of the databases: `app_staging`, and `app_demo` for the lab `demo` |
| 68–70 | `site_get HOST PATH` | fetches `https://HOST/PATH` like a visitor; fails on an error page |
| 73–75 | `site_code HOST PATH` | the same request, but prints only the status (200, 404, …) |
| 79–81 | `s3_status KEY SECRET BUCKET` | asks the storage "list this bucket" with that key: 200 means allowed, 403 refused |
| 84–86 | `s3_keys KEY SECRET BUCKET` | lists the files under `documents/` in a bucket |
| 94–132 | `vm_terraform …` | creates or updates one VM with Terraform (Step 7) |

**`yaml_get`, word by word** (line 10). `sed -n "s/^front:[[:space:]]*//p"` keeps only the line that starts with `front:` and removes that start. `head -n 1` keeps the first match. The second `sed` removes a trailing comment and quotes. This is why the fact files use flat `key: value` lines only: three small commands read them, and no YAML tool is needed in any job.

**`deploy_ssh_setup`, line by line.**

| Line | What it does |
| --- | --- |
| 36 | stops the job with a clear message when the variable `PROD_DEPLOY_SSH_KEY` is missing |
| 37 | creates the folder `~/.ssh` in the job's container |
| 39 | copies the key there, without empty lines and with a final line end: SSH refuses a key without one |
| 40 | `chmod 600`: readable by its owner only. SSH refuses a key that others can read |
| 41 | writes an SSH configuration: connect as `deploy`, with this key, and trust a host met for the first time |

**`: "${NAME:?message}"`** appears in many scripts. It means: "if `NAME` is empty, stop here and print the message". A job then fails on its first line with a sentence, not later with a puzzle.

> **Cheatsheet — step 4**
> - 📎 **`. scripts/lib.sh`:** first line of work of every script; it reads `site.env`
> - 🔍 **`yaml_get FILE KEY`:** reads one value of a fact file
> - 🔑 **`deploy_ssh_setup`, `ansible_setup`:** the job becomes able to reach a VM as `deploy`
> - 🧪 **`s3_status`:** "can this key open that bucket?": the answer is 200 or 403
> - ✅ **Remember:** `: "${NAME:?…}"` stops a job early when a variable is missing

---

## Step 5 — `scripts/validate.sh`: checks without any server

The job `validate` runs this script on every push and every merge request. It needs no secret and reaches no server, so it is safe to run on any branch. A red `validate` blocks the merge. 129 lines.

| Line | What it does |
| --- | --- |
| 5 | `set -eu`: stop at the first command that fails (`e`), and at the first variable that does not exist (`u`) |
| 8–9 | a counter, and `fail`: prints `ERROR: …` and adds one. The script goes on, to show **all** the errors at once |
| 11–13 | `result`: prints `NAME ok` only when `NAME` added no error |
| 14 | `tag_ok`: a tag must look like `sha-` plus 8 characters, or `vX.Y.Z` |
| 17–22 | **`site.env`**: fails when `example.com`, `xxxxxxxx` or `replace-with` is still in a value of `site.env` or of a lab's file |
| 24–30 | **`staging.yml`**: both lines exist and hold a valid tag. `latest` is refused |
| 32–40 | **`releases/`**: every release file holds two valid tags |
| 43–44 | two small tests: `ip_ok` (four numbers and three dots) and `number_ok` (a number, at least so much) |
| 46–48 | remembers the names, the addresses and the buckets already taken, to refuse a lab that reuses one |
| 52–66 | **the network and the staging VM**: four addresses, the prefix, the size of the VM, and no empty `VSPHERE_…` line |
| 68–104 | **`clients/`**: one pass per lab, detailed below |
| 106–107 | no image in `compose/` may use the tag `latest` |
| 109–122 | `docker compose config -q` on the five Compose files, with dummy values: a typo in them is caught here |
| 124–129 | one error or more: prints the count and ends with `exit 1`, which turns the job red |

**The pass on one lab** (lines 69–104):

| Line | It refuses |
| --- | --- |
| 74–76 | a lab's file without `name`, `release`, `vm_ip`, `vm_cpu`, `vm_memory_mb`, `vm_disk_gb`, `host` or `bucket` |
| 77–78 | a `release:` that has no file in `releases/` |
| 81–83 | a `host` that is not a host name, or that another site already uses |
| 84–86 | a `vm_ip` that is not an address, or that the gateway, `applab`, staging or another lab already has |
| 87–89 | a VM with no CPU, less than 2048 MB of memory or less than 20 GB of disk |
| 90–93 | a `bucket` with a name S3 refuses, or a bucket another environment already uses |
| 96–101 | `replicas` and `max_replicas` that do not satisfy 1 ≤ `replicas` ≤ `max_replicas` ≤ 4 |
| 102 | a lab that has no `include` in `.gitlab-ci.yml`: it would have no button |

Run it on your PC, in `repos\deploy-cloud`, exactly as the pipeline does:

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh scripts/validate.sh
```

On a fresh copy it ends with `1 error(s).`: the example values of `site.env`. That is the check doing its job.

> **Cheatsheet — step 5**
> - 🛡️ **Runs on:** every push and every merge request; no secret, no server
> - 🧮 **Counts errors:** it shows them all, then fails once
> - 🚫 **Refuses:** example values, `latest`, a missing release, two VMs on one address, two sites on one name or bucket
> - ✅ **Remember:** a mistake in a fact file stops here, before it can reach a server

---

## Step 6 — `scripts/staging-wait-images.sh`: the job `prepare`

`staging:bump` commits here as soon as **one** image is pushed. The other image may still be building. This script waits for both. 33 lines.

| Line | What it does |
| --- | --- |
| 9–10 | reads the two tags of `staging.yml` with `yaml_get` |
| 11 | stops when one is missing |
| 14 | `registry_login`: the job may now ask the registry |
| 16 | the longest wait: 600 seconds, unless the variable `WAIT_MAX_SECONDS` says otherwise |
| 18–19 | for each of the two images, builds its full name: registry, group, name, tag |
| 20 | `docker manifest inspect`: asks the registry "do you have this image?" without downloading it |
| 21–24 | waited too long: says which image is missing and fails |
| 25–27 | otherwise says it is waiting, sleeps 15 seconds, asks again |
| 32 | writes `FRONT_TAG`, `BACK_TAG` and `STAGING_HOST` into `tags.env` |

`tags.env` is the **dotenv report** of `.gitlab-ci.yml`: `deploy:staging`, `e2e:staging` and `release:record` receive those three names as variables. The pair is read **once**, here, and every later job of the pipeline works on that same pair.

> **Cheatsheet — step 6**
> - ⏳ **Waits** up to 10 minutes for the two images of `staging.yml`
> - 📨 **Hands over** `FRONT_TAG`, `BACK_TAG`, `STAGING_HOST` through `tags.env`
> - 🔴 **Red with `still missing`:** an `image:build` job of back or front is not green yet; retry `prepare` after it
> - ✅ **Remember:** one pipeline, one pair, read once

---

## Step 7 — A VM from a template: `terraform/`

**Terraform** is a tool that reads a description of what must exist, compares it with what exists, and makes the difference. The description is in `terraform/`; here it describes VMs, and nothing else.

### `terraform/modules/instance/main.tf`: the recipe of one VM

A **module** is a recipe used several times. This one makes **one** VM. 153 lines, in three parts.

**Part 1, lines 8–68: the text the VM reads at its first start.** The template is Ubuntu's **cloud image**. A program inside it, **cloud-init**, runs once, at the first start, and does what a text tells it. Terraform writes that text.

| Line | What the text says |
| --- | --- |
| 10–25 | the network: no DHCP, this fixed address, this gateway, this DNS server, for the card whose name starts with `en` |
| 30 | the host name of the VM |
| 33–40 | one user, `deploy`: member of `sudo` without a password, no password of its own (`lock_passwd`), and one SSH key allowed |
| 41–42 | no login by password, no login as `root` |
| 44–61 | three files to write: SSH hardening, "do not touch the network again", and the network settings of lines 10–25 |
| 62–65 | two commands: remove the default network file, apply ours |

Only the **public** half of the key is in that text. `yamlencode` (lines 10 and 29) turns Terraform's values into YAML, so no quote can be misplaced.

**Part 2, lines 71–98: six lookups.** Each `data` block asks vSphere for one thing by its name: the datacenter, the cluster, the resource pool, the datastore, the network, the template. A wrong name in `site.env` fails here, with the name in the message.

**Part 3, lines 101–153: the VM.**

| Line | What it does |
| --- | --- |
| 102–110 | its name, a note that says "created by Terraform", where it goes, its CPUs and memory, and three settings copied from the template |
| 115 | does not wait long for the VM's address: the next job waits for SSH itself |
| 117–120 | one network card, on the private port group |
| 124–126 | keeps the virtual CD-ROM drive: the text of Part 1 reaches the VM through it |
| 128–132 | the disk: the size asked for, never smaller than the template's, and thin (it takes only the space it uses) |
| 134–137 | `clone`: copy the template |
| 140–146 | `vapp properties`: hands the VM its name and the text, written in base64 |
| 148–152 | `ignore_changes`: once the VM exists, a change of the text or of the template does nothing. cloud-init ran once; to reconfigure, Ansible |

`variables.tf` lists what the recipe needs; `versions.tf` names the plug-in that talks to vSphere (`vmware/vsphere`).

### `terraform/vm/`: the recipe, used for staging and for every lab

`main.tf` has 43 lines.

| Line | What it does |
| --- | --- |
| 6–18 | the settings of Terraform itself. `backend "http" {}` means: keep the **state** on a web server, which will be GitLab |
| 21–26 | the connection to vCenter: its address, a user and a password |
| 28–35 | calls the module once |
| 37–43 | gives back the VM's name and address |

The **state** is Terraform's memory of what it created. Without it, a second run would try to create the VM again. The same folder serves staging and every lab: each has its **own state** in GitLab (`staging`, `demo`), so they never mix.

### `vm_terraform`, in `scripts/lib.sh`: one function runs it all

| Line | What it does |
| --- | --- |
| 95–96 | stops when the vSphere user, its password or the deploy key is missing |
| 98–101 | tells Terraform where its state lives: in this GitLab project, under the name it was given, locked while a job uses it |
| 103–107 | `TF_VAR_…`: the way to give values to Terraform. The VM's address and size, and the seven vSphere names, travel as two small JSON texts |
| 110–112 | `ssh-keygen -y`: computes the public key from the private one. The private key never leaves the job |
| 116 | `terraform init`: downloads the vSphere plug-in and connects to the state |
| 117 | `terraform plan`: computes what would change, and saves it in the file `tfplan`. Nothing is changed yet |
| 118–121 | turns the plan into JSON and counts, with `jq`, the changes and the destructions; says it in one plain sentence |
| 124 | mode `plan`: stop here, green |
| 125 | no change: nothing to apply |
| 126–129 | the plan destroys or replaces the VM: the job **refuses**, unless it was launched with `PROD_REPLACE_VM=1`. The database is on that VM |
| 130 | otherwise `terraform apply tfplan`: makes exactly what the plan said |

> **Cheatsheet — step 7**
> - 🧬 **Module `instance`:** clone the template, hand it a text; cloud-init does the rest at the first start
> - 👤 **A new VM has:** one user `deploy`, one key, a fixed address, no password login
> - 🧠 **State:** kept in GitLab (📍 **deploy › Operate › Terraform states**), one per environment
> - 🧯 **A plan that destroys the VM** is refused: the job stops and tells you
> - ✅ **Remember:** `plan` shows, `apply` does; the job always shows first

---

## Step 8 — A VM ready for a site: `staging-infra.sh` and `ansible/socle.yml`

### `scripts/staging-infra.sh`: the job `infra:staging`

37 lines, three parts.

| Line | What it does |
| --- | --- |
| 12–13 | stops when a password or staging's S3 secret is missing |
| 16 | **1. the VM**: `vm_terraform app-staging staging …` with the address and the size of `site.env`, in mode `appliquer` |
| 19–20 | **2. Ansible**: prepares SSH and the inventory for `app-staging` |
| 22 | exports the two database passwords: Ansible reads them from the environment |
| 23 | runs the playbook `ansible/socle.yml`, with the database's name and the address of `applab` |
| 28–31 | **3. isolation**: staging's S3 key lists staging's bucket (status 200) |
| 32–37 | for every lab: the same key gets 403 on the lab's bucket. Otherwise the job fails |

Lines 28–37 test a promise. A policy says "this key opens this bucket only"; the job tries it with the key itself, on every pipeline. The databases need no such test: each is a container on its own VM, with no port open to the others.

### `ansible/socle.yml`: what every VM needs

**Ansible** connects to a machine over SSH and runs a list of **tasks**, in order. A file of tasks is a **playbook**. Each task says what must be true; a task that is already true changes nothing, so a playbook can run again at every pipeline. "Socle" is French for "base". 93 lines; `become: true` (line 7) means "run as root, with `sudo`".

| Line | Task |
| --- | --- |
| 12–14 | waits up to 5 minutes until the VM accepts SSH: Terraform has just created it |
| 16–19 | waits until cloud-init has finished its first start |
| 21–23 | reads a few facts about the VM (its Ubuntu version) |
| 27–37 | makes the package sources use HTTPS, and refreshes the list when that changed something |
| 39–46 | gives up on a package server that stays silent for 30 seconds |
| 48–57 | installs `docker.io`, `docker-compose-v2`, `curl` and `ca-certificates` |
| 60–64 | puts `deploy` in the group `docker`: `deploy:staging` sends its Docker commands as that user |
| 66–72 | creates `/opt/app`, owned by `deploy` |
| 74–78 | writes a login message that says what this server is |
| 80–83 | asks `docker compose version`: proof that Docker is ready |
| 85–86 | includes `tasks/localdb.yml`: the database (Step 9) |
| 88–89 | includes `tasks/agent.yml`: the monitoring agent (Step 14) |
| 91–93 | one sentence: the VM is ready |

`ansible/ansible.cfg` (9 lines) sets four habits: no question about a new host key, quiet choice of Python, readable output, and `pipelining`, which makes each task faster.

![infra:staging: from a template to a VM that is ready](../diagrams/dcloud-06-vm-birth.svg)

> **Cheatsheet — step 8**
> - 🪜 **`infra:staging`:** Terraform (the VM) → Ansible (the socle) → the S3 isolation proof
> - 🧱 **`socle.yml`:** waits for the VM, then Docker, `/opt/app`, the database, the agent
> - 🔁 **Every pipeline** runs it again: a VM that is ready costs about a minute
> - ✅ **Remember:** no person logs in to prepare a server

---

## Step 9 — A VM's own database: `compose/mysql` and `db-backup.sh`

### `compose/mysql/compose.yml`

**Compose** starts containers from one file. This one starts a single container. 33 lines.

| Line | What it does |
| --- | --- |
| 5 | `name: app-mysql`: a project of its own, apart from the site's. Redeploying the site never restarts the database |
| 9–10 | the MySQL image, at a fixed version; Docker starts it again after a crash or a reboot |
| 12 | the password of MySQL's administrator, `root` |
| 15–17 | on the **very first** start, MySQL creates this database and this user, who may do everything on it and nothing elsewhere |
| 18 | how much memory MySQL keeps for its data: 256 MB unless told otherwise |
| 20 | the data is the folder `/srv/app-mysql/data` **of the VM**: it outlives the container |
| 22–24 | no published port. Only the containers of the network `app-db` reach it, under the name `mysql` |
| 25–29 | a health check: every 10 seconds, "do you answer?" |
| 31–33 | the network gets a fixed name, `app-db`, so the site's Compose file can join it |

### `ansible/tasks/localdb.yml`: installing it

85 lines, seven tasks.

| Line | Task |
| --- | --- |
| 3–16 | creates five folders. `/srv/app-mysql/data` belongs to the user 999, which is `mysql` inside the image |
| 18–24 | copies the Compose file to `/opt/app-mysql` |
| 26–33 | writes `/opt/app-mysql/.env` from `templates/mysql.env.j2`: the two passwords, read from the job's environment; `no_log` keeps them out of the log |
| 35–40 | `docker compose up -d --wait`: starts the database and waits until it is healthy |
| 42–48 | copies `scripts/db-backup.sh` to `/usr/local/lib/app-lab/` |
| 50–78 | describes two things to **systemd**, the program that starts everything on a Linux machine: a service ("run the backup script") and a timer ("every night at 02:30") |
| 80–85 | turns the timer on |

### `scripts/db-backup.sh`: the backup

This script does not run in a job: Ansible installs it **on the VM**, where the timer starts it. 57 lines.

| Line | What it does |
| --- | --- |
| 12–13 | `set -eu`, and `umask 077`: the files it creates are readable by root only |
| 15–16 | the kind of backup: `daily` or `pre-migrate`; anything else is refused |
| 18–24 | reads the database's name and the number of backups to keep from `/opt/app-mysql/.env`. The file is read, never executed |
| 26–27 | where the file goes: `/srv/app-mysql/backups/<kind>/<database>-<date>-<time>.sql.gz` |
| 32–37 | `metric`: writes two numbers for the monitoring: "when did the last run end", "did it work" |
| 38 | `fail`: an error message, the unfinished file removed, the number "it failed" written |
| 40 | stops when the database's container does not exist |
| 44–46 | `mysqldump` runs **inside** the container, with the password the container already holds. `--single-transaction` copies without blocking the site. The result is compressed into a file named `.tmp` |
| 47–48 | two checks: the file is a valid compressed file, and its last line says `Dump completed` |
| 49 | only then the file gets its final name: a file with the final name is always a whole backup |
| 52–54 | rotation: beyond 7 daily backups (5 of the kind `pre-migrate`), the oldest are removed |
| 56–57 | writes "it worked", and says where the file is |

The backups are on the same VM as the database. They protect against a bad migration or a deleted row; they do not protect against the loss of the VM.

> **Cheatsheet — step 9**
> - 🗄️ **One MySQL per VM:** project `app-mysql`, data in `/srv/app-mysql/data`, reached as `mysql` on the network `app-db`
> - 🌙 **Every night at 02:30:** `/srv/app-mysql/backups/daily/`, the last 7 kept
> - 🧷 **Before each migration:** `/srv/app-mysql/backups/pre-migrate/`, the last 5 kept
> - 📈 **Two numbers** go to the monitoring after each run
> - ✅ **Remember:** a backup on the same VM is half a backup: copy it elsewhere

---

## Step 10 — Deploying staging: `compose/staging` and `staging-deploy.sh`

### `compose/staging/compose.yml`: the two containers

46 lines, two services.

| Line | What it does |
| --- | --- |
| 6 | `name: app-staging`: the group's name. The containers are `app-staging-back-1` and `app-staging-front-1` |
| 10 | the back's image: registry, `app-lab/back`, and the tag. `${BACK_TAG:?BACK_TAG required}` stops Compose when the tag is missing |
| 11 | `init: true`: a tiny first process that forwards the stop signal, so the container stops at once |
| 12 | `restart: unless-stopped`: Docker starts it again after a crash or a reboot of the VM |
| 14–15 | `APP_ENV`, `BRAND_NAME`: what the site calls itself |
| 17 | `DATABASE_URL`: one line with the user, the password, the host `mysql`, the port and the database |
| 19–23 | the five `S3_…` settings: the address, the region, the bucket and the two halves of the key |
| 24 | the back joins two networks, `internal` and `db`, and publishes **no** port: nothing outside the VM reaches it |
| 30 | the front's image |
| 33 | `API_BASE: http://back/api/v1/`: the front calls the back by its service name; Docker turns `back` into an address |
| 36 | `depends_on: [back]`: start the back first |
| 37–38 | `ports: "3000:3000"`: the only door of the VM. The gateway sends staging's visitors to it |
| 39 | the front joins `internal` only: it cannot reach the database |
| 41–46 | the two networks. `db` is `external`: it exists already, created by the database's project (Step 9) |

Every `${NAME}` is filled in by the script below, from the three sources of the picture in Step 2.

### `scripts/staging-deploy.sh`: the job `deploy:staging`

| Line | What it does |
| --- | --- |
| 10–11 | stops when a tag or the database password is missing |
| 12 | `export`: makes the tags and the registry visible to Compose |
| 14 | the database settings: the name `app_staging`, and the password from the CI/CD variable |
| 16–17 | the storage settings, from `site.env` and from the CI/CD variable |
| 18 | a shortcut: `$COMPOSE` is `docker compose -p app-staging -f compose/staging/compose.yml` |
| 21 | `deploy_ssh_setup`: the job can now connect as `deploy` |
| 22 | **`DOCKER_HOST="ssh://deploy@$STAGING_VM_IP"`**: from this line on, every `docker` command is carried over SSH and executed by the staging VM's Docker |
| 23–24 | `docker version`: a first call, to fail with a clear sentence when SSH or Docker does not answer |
| 26–28 | **1/4 pull**: logs in to the registry, downloads the two images on the staging VM |
| 32–34 | **2/4 migrations**: starts a throwaway container of the **new** back and runs `php bin/migrate.php` in it |
| 37–39 | **3/4 start**: `up -d` recreates only the containers whose image or settings changed; `ps` lists them |
| 42–55 | **4/4 check**: asks `https://<STAGING_HOST>/versions` up to 30 times, 2 seconds apart, until both tags are the new ones |
| 48–52 | after 60 seconds without success: prints the last answer, a hint about the gateway, the last 30 log lines, and fails |
| 59–60 | asks the back, inside its container, `/api/v1/health?db=1&storage=1`: 200 only if it reaches its database and its bucket |
| 62 | the last line of a green job: what staging serves, and where |

**Why this order.** During steps 1/4 and 2/4 the old containers still serve the site. A download that fails, or a migration that fails, stops the job before anything was restarted: staging keeps its version. Only step 3/4 changes what visitors see.

**Why the check goes through the gateway.** `site_get` asks the public name, over HTTPS. A green job therefore proves the whole path: the DNS record, pfSense, its certificate, its route, the port 3000 of the VM, the front, the back.

![deploy:staging in four steps: the old version serves until step 3](../diagrams/dcloud-04-staging-deploy.svg)

> **Cheatsheet — step 10**
> - 🚪 **One port:** the front's 3000; the back is reachable from the front only, the database from the back only
> - 🛰️ **`DOCKER_HOST=ssh://deploy@…`:** the job is on `applab`, the containers start on `staging`
> - 🔢 **Four steps:** pull → migrations → start → check
> - 🧷 **Safe order:** nothing restarts before the migrations passed
> - ✅ **Remember:** the check asks the public name: it tests the gateway too

---

## Step 11 — `scripts/staging-e2e.sh`: 21 checks as a visitor

"e2e" means end to end: the script uses the site the way a person does, through the gateway. A red `e2e:staging` does **not** undo the deployment; it tells you staging is broken. 150 lines.

| Line | What it does |
| --- | --- |
| 8 | `set -u` only, without `-e`: a check that fails must not stop the script, the next checks still run |
| 13–18 | the site's name, a results folder, three counters |
| 20–31 | `run NAME COMMAND`: runs one check, prints `ok` or `FAIL`, and adds a line to the report |
| 35–51 | `replaced_by_newer_pair`: reads `staging.yml` of `main` **as it is now**, and says whether it asks for another pair |
| 56–63 | the two functions that test the gateway itself |
| 66–75 | runs those two checks, then six checks of the home page |
| 78–80 | one check of the database: the visit counter goes up by exactly one between two views |
| 83–120 | the tools of the document checks: a temporary folder, three small files, and one small function per check |
| 123–134 | twelve checks of the documents |
| 139–145 | a failure, but the pair was replaced: writes a report that says "skipped" and ends with code 3 |
| 147–150 | writes the JUnit report and ends green only when no check failed |

**The 21 checks:**

| Lines | Checks | What they prove |
| --- | --- | --- |
| 66–67 | 2 | plain HTTP is redirected to HTTPS; a name the gateway does not know gets no site |
| 69–75 | 6 | the home page answers with a trusted certificate, says `staging`, shows both tags, reaches the back and the database |
| 80 | 1 | a visit is written to the database and read back |
| 123–128 | 6 | the documents page opens; a file is uploaded, listed, present in staging's bucket, downloaded identical, and offered as a download |
| 129–130 | 2 | the title can change; a new file replaces the old one in the bucket |
| 131–132 | 2 | a `.php` file is refused; an empty title is refused |
| 133–134 | 2 | the document can be deleted; its file is gone from the bucket |

**The exit code 3.** Two pushes close together give two pipelines. The second can deploy between the first one's deployment and its checks. The first pipeline would then test a site that no longer runs its pair, and fail for no reason. Lines 139–145 see this, judge nothing, and end with 3. `.gitlab-ci.yml` shows that code as a warning. The checks of the newer pipeline are the ones to read.

**Where to read the results.** 📍 **deploy › Build › Pipelines › the pipeline › Tests**: one line per check, from the file `e2e-results/junit.xml`.

> **Cheatsheet — step 11**
> - 🧍 **As a visitor:** every request goes through the gateway, over HTTPS
> - 🧾 **21 checks:** 2 gateway · 6 home page · 1 database · 12 documents
> - 🟠 **Orange (code 3):** a newer pipeline replaced this pair; read that one
> - 🔴 **Red:** staging is deployed and broken; the report says which check
> - ✅ **Remember:** e2e tells, it does not roll back

---

## Step 12 — `scripts/release-record.sh`: a tested pair gets a name

A release file must hold a pair that was tested **together**. The surest way is to let the pipeline that tested it write the file. That is this manual job, placed after `e2e:staging`. 49 lines.

| Line | What it does |
| --- | --- |
| 11 | stops when the tags are missing: they come from `prepare`, the pair this pipeline deployed and tested |
| 12–16 | launched without the variable `RELEASE`: says what to do and ends with the code 3. A click by mistake changes nothing |
| 17 | `RELEASE` must look like `1.2.0` |
| 18 | refuses a version whose file exists already: a release never changes |
| 19 | needs the token of the pipeline bot, `DEPLOY_REPO_TOKEN` |
| 26–29 | `api`: sends one request to GitLab, and gives back the status |
| 31–33 | writes the two-line file, with a comment that names this pipeline, and shows it in the log |
| 36–41 | asks GitLab for **one commit on a new branch**, `release-1.2.0`, cut from `main`, that adds the file |
| 43–47 | opens a **merge request** from that branch to `main` |
| 48–49 | prints the link |

The job does not write on `main` itself. `validate` runs on the merge request, and a person clicks **Merge**: the same road as any change.

> **Cheatsheet — step 12**
> - ▶️ **`release:record`** with `RELEASE=1.2.0` (📍 **Run job with variables**)
> - 📄 **Result:** a merge request that adds `releases/1.2.0.yml`
> - 🟠 **Orange:** clicked without `RELEASE`: nothing was done
> - ✅ **Remember:** the pair in the file is the one this very pipeline tested

---

## Step 13 — A lab's button: `ci/labo.yml`, `prod-chaine.sh`, `deployer.yml`

Staging follows `main` by itself. A lab changes only when a person clicks. One exception, off unless its `instance.yml`
says `autoscale: on`: a scheduled pipeline may change its number of VMs, with a fifth job, `demo:autoscale`, in the
button's place ([Autoscaling on vSphere](AUTOSCALE-VMS.md)).

### `ci/labo.yml`: four jobs from one template

This file is included once per lab. Everywhere it says `$[[ inputs.lab ]]`, GitLab writes the lab's name: with `lab: demo`, the jobs are `demo:lancer`, `demo:infra`, `demo:socle` and `demo:deployer`. 70 lines.

| Line | What it does |
| --- | --- |
| 7–11 | `spec: inputs`: the file takes one value, `lab`, made of lower case letters, digits and dashes |
| 13–26 | `.labo-demo`: what the four jobs share. The Terraform image, the tag `deploy-runner`, and Ansible, SSH and `jq` added before each script |
| 19 | `resource_group: prod-demo`: a lab never runs twice at the same time; two labs can run side by side |
| 28–43 | **`demo:lancer`**: `when: manual` (line 33) makes it a button |
| 36–39 | before anything is touched, the button runs `validate.sh` again, `terraform fmt -check`, and Ansible's syntax check |
| 40 | then `lancer-mode.sh`, which writes the file `lancer.env` |
| 41–43 | keeps `lancer.env` as an **artifact**: the three next jobs receive it |
| 51–55 | **`demo:infra`**: waits for the button (`needs`), then `prod-chaine.sh demo infra` |
| 57–61 | **`demo:socle`**: waits for `infra`, then `prod-chaine.sh demo socle` |
| 63–70 | **`demo:deployer`**: waits for `socle`, then `prod-chaine.sh demo deployer`; `action: start` records a deployment in the environment `prod-demo` |

### `scripts/lancer-mode.sh`: the mode of this launch

19 lines. It turns what you typed on the button into a file.

| Line | What it does |
| --- | --- |
| 9 | the mode is `appliquer` (French for "apply") unless you say otherwise |
| 10 | with the variable `PLAN_SEULEMENT=1`, the mode is `plan`: show, apply nothing |
| 12–16 | writes `APP_LAB`, `APP_MODE`, and `APP_REMPLACER_VM=1` when you set `PROD_REPLACE_VM=1` |
| 18–19 | prints the file in the log |

A **file**, not a variable: a variable passed between jobs loses against a project variable of the same name. A file cannot be overridden by accident.

### `scripts/prod-chaine.sh`: one script, three steps

`prod-chaine.sh <lab> infra|socle|deployer`. 83 lines.

| Line | What it does |
| --- | --- |
| 10–13 | reads the lab and the step; stops when the lab has no `instance.yml` |
| 16–22 | **the mode**. No `lancer.env`, a file written for another lab, or a mode that is neither `plan` nor `appliquer`: the script stops and applies nothing |
| 25–34 | reads the lab's file and its release: the two tags, the VM's name (`app-demo`) and address, the public name, the bucket, the number of copies |
| 37 | `demo` becomes `DEMO`: the names of the lab's variables are built from it |
| 38–40 | the lab's S3 key: its name from `site.env` (`PROD_DEMO_S3_ACCESS_KEY`), its secret from the CI/CD variable `PROD_DEMO_S3_SECRET` |
| 42–43 | the lab's database is `app_demo`; its password is the CI/CD variable `PROD_DEMO_DB_PASSWORD` |
| 44 | one line in the log that says everything: lab, mode, VM, release, tags, copies |
| 47–51 | **`infra`**: `vm_terraform` (Step 7), with the lab's own state, its mode, and the flag that accepts a replacement |
| 53–62 | **`socle`**: nothing in mode `plan`; otherwise the same playbook as for staging (Step 8), with this lab's database |
| 64–78 | **`deployer`**: checks the secrets, exports the two it must hide, and runs `ansible/deployer.yml` with 13 values (`-e name=value`) |

Line 70 exports `DB_PASSWORD` and `S3_SECRET_KEY`. They are **not** in the list of `-e` values: a value on a command line shows in the log. Ansible reads those two from the environment.

### `ansible/deployer.yml`: deploy one release

119 lines, thirteen tasks. Until the task of line 82, the previous version keeps serving the site.

| Line | Task |
| --- | --- |
| 13–15 | two names: the folder `/opt/app`, and the group `app-prod-demo` |
| 18–24 | copies `compose/prod/compose.yml` to the VM |
| 26–33 | writes `/opt/app/.env` from `templates/env.j2`; `no_log: true` keeps its secrets out of the log |
| 35–40 | logs Docker in to the registry; the token arrives on standard input, not on the command line |
| 42–46 | `docker compose pull`: downloads the images of the release |
| 49–56 | asks the **new** back, in a throwaway container, how many migrations are pending |
| 58–61 | remembers that number |
| 66–69 | **only when a migration is pending**: runs the VM's backup script with the kind `pre-migrate` (Step 9) |
| 71–76 | applies the migrations, with the same condition |
| 78–80 | prints the backup's line and what was migrated, or that nothing was |
| 82–87 | `docker compose up -d`: starts or updates the containers. This is where visitors get the new version |
| 90–102 | from the job (`delegate_to: localhost`), asks `https://<host>/versions` up to 30 times until both tags are the release's |
| 106–112 | asks the back, in its container, whether it reaches its database and its bucket |
| 114–119 | one sentence: which lab serves which release, where |

`ansible/templates/env.j2` is a **template**: Ansible replaces each `{{ name }}` with a value and writes the result as `/opt/app/.env`. It has 15 lines: a comment and 14 settings. Lines 13 and 15 read the two secrets from the environment with `lookup('env', …)`.

`compose/prod/compose.yml` is the staging file with three differences:

| Line | Difference | Why |
| --- | --- | --- |
| 14–15, 32–33 | `deploy: replicas: ${BACK_REPLICAS:-1}` | several copies of the back and of the front run side by side |
| 17, 36 | `APP_ENV: production` | the site knows where it is |
| 42–43 | `ports: "3000-3003:3000"` | each copy of the front takes one free port between 3000 and 3003 |

Nothing is kept inside a container, so any copy can answer any visitor. The gateway watches the four ports and sends visitors to the ones that answer.

![A lab's chain: one click, then three jobs that wait for each other](../diagrams/dcloud-05-lab-chain.svg)

> **Cheatsheet — step 13**
> - ▶️ **`demo:lancer`:** the only manual job of the chain; it re-checks everything, then writes `lancer.env`
> - 👀 **`PLAN_SEULEMENT=1`:** see the Terraform plan, apply nothing
> - 🧨 **`PROD_REPLACE_VM=1`:** accept a plan that destroys or replaces the VM, and the database on it
> - 🧵 **`prod-chaine.sh`:** `infra` (the VM) → `socle` (Docker, MySQL, agent) → `deployer` (the release)
> - ✅ **Remember:** the previous version serves the site until `docker compose up -d`

---

## Step 14 — The monitoring: `compose/agent`, `compose/ops`, `ansible/ops.yml`

Two halves: an **agent** on every VM, which sends; a **stack** on the VM `applab`, which receives, keeps and shows.

### `compose/agent/`: the agent

`compose.yml` (27 lines) starts one container, Grafana Alloy.

| Line | What it does |
| --- | --- |
| 12–14 | three settings: the VM's name, and the two addresses on `applab` it pushes to |
| 16–17 | `network_mode: host`, `pid: host`: the agent sees the VM's own network and programs, so the numbers are the VM's |
| 19–24 | what it may read, all read-only: its configuration, the VM's files, the Docker socket, and `/var/lib/app-metrics` |

`config.alloy` (69 lines) says what to do, in five blocks of work.

| Line | Block | What it does |
| --- | --- | --- |
| 5–14 | `prometheus.exporter.unix` | measures the VM: CPU, memory, disk, network. Also reads the small files of `/var/lib/app-metrics`: the backup's two numbers |
| 16–20 | `prometheus.scrape` | every 30 seconds, takes those numbers and passes them on |
| 23–30 | `prometheus.relabel` | names them `job="node"`: the exporter calls them `integrations/unix`, and the alert rules and the dashboard look for `node` |
| 33–46 | `discovery.docker`, `discovery.relabel` | finds the containers of the VM, and gives each its name as a label |
| 49–54 | `loki.source.docker` | reads the logs of those containers |
| 57–69 | `prometheus.remote_write`, `loki.write` | sends everything to `applab`, with the label `host` |

The agent **pushes**. `applab` never has to reach into a VM, so no port is opened on the VMs for it. `ansible/tasks/agent.yml` (42 lines, four tasks) installs it: two folders, the two files, a three-line `.env`, `docker compose up -d`.

### `compose/ops/`: the stack

`compose.yml` (103 lines) starts five containers.

| Line | Container | Its work | Reached at |
| --- | --- | --- | --- |
| 19–36 | `prometheus` | keeps the numbers for 30 days (or 5 GB); `--web.enable-remote-write-receiver` (line 29) lets the agents push | port 9090, from the private network |
| 38–45 | `blackbox` | asks a site "do you answer over HTTPS?" when Prometheus tells it to | inside the stack only |
| 47–60 | `alertmanager` | receives and groups the alerts | `127.0.0.1:9093` only |
| 62–72 | `loki` | keeps the logs for 14 days | port 3100, from the private network |
| 74–95 | `grafana` | shows the numbers and the logs; its password is `GRAFANA_ADMIN_PASSWORD` | port 3000, through the gateway |

Next to it, one small file per tool:

| File | What it holds |
| --- | --- |
| `prometheus/prometheus.yml` | every 60 seconds, probe each site of `targets/sites.json` through `blackbox` |
| `prometheus/rules/sites.yml` | two alerts: a site down for 2 minutes; a certificate with less than 14 days left |
| `prometheus/rules/hosts.yml` | three alerts: a VM that sends nothing; a disk more than 85 % full; memory more than 90 % used |
| `prometheus/rules/backups.yml` | two alerts: the last nightly backup failed; no backup for 36 hours |
| `blackbox/blackbox.yml` | what "answers" means: HTTPS, a valid certificate, a status 2xx |
| `alertmanager/alertmanager.yml` | where alerts go: to a receiver named `nobody`, which sends nothing yet |
| `loki/loki.yml` | where the logs are kept, and for how long |
| `grafana/provisioning/`, `grafana/dashboards/app-lab.json` | the three data sources, and one dashboard, created at start |

An alert rule is one question asked of the numbers, again and again. `probe_success{job="sites"} == 0` with `for: 2m` reads: "a site's probe has failed for 2 minutes".

### `scripts/ops-apply.sh` and `ansible/ops.yml`: the job `ops:apply`

| Line of `ops-apply.sh` | What it does |
| --- | --- |
| 10 | stops when the variable `GRAFANA_ADMIN_PASSWORD` is missing |
| 14–20 | writes `targets/sites.json`: staging's address, then one address per lab of `clients/`. Nobody keeps that list by hand |
| 24–26 | exports the password, prepares SSH to `applab` itself, runs the playbook |

`ansible/ops.yml` (79 lines) has nine tasks: check Docker (13), create `/opt/ops` (18), copy the whole folder `compose/ops` (27), write its `.env` (36), `docker compose up -d` (48), tell Prometheus to read its files again when one changed (56), install the agent of `applab` itself (63), wait until Prometheus and Grafana answer (66), report (77). It installs neither Docker nor the runner, and restarts neither: the job that runs this playbook is a container on that same VM.

![The monitoring: every VM pushes, applab keeps and shows](../diagrams/dcloud-07-monitoring.svg)

> **Cheatsheet — step 14**
> - 📡 **Agent (Alloy), on every VM:** pushes numbers to port 9090 and logs to port 3100 of `applab`
> - 🗃️ **Stack, on `applab`:** Prometheus, blackbox, Alertmanager, Loki, Grafana
> - 🚨 **Seven alert rules,** in `compose/ops/prometheus/rules/`
> - 🧾 **`targets/sites.json`:** written by the job from `site.env` and `clients/`
> - ✅ **Remember:** alerts are shown in Grafana; they are sent to nobody until you add a receiver

---

## Step 15 — Everything on one page

> **Cheatsheet — the deploy-cloud repo**
> - 🧾 **Facts:** `site.env` (where) · `staging.yml`, `releases/` (which versions) · `clients/<lab>/instance.yml` (which labs, on which VM)
> - 🎼 **Pipeline:** `validate` → `prepare` → `infra:staging` → `deploy:staging` → `e2e:staging` → ▸ `release:record`; ▸ `<lab>:lancer` → `infra` → `socle` → `deployer`; ▸ `ops:apply`
> - 🧰 **One script per job:** `validate.sh` · `staging-wait-images.sh` · `staging-infra.sh` · `staging-deploy.sh` · `staging-e2e.sh` · `release-record.sh` · `lancer-mode.sh` · `prod-chaine.sh` · `ops-apply.sh`
> - 📎 **`lib.sh`:** `yaml_get`, `registry_login`, `deploy_ssh_setup`, `ansible_setup`, `site_get`, `s3_status`, `vm_terraform`
> - 🧬 **Terraform:** one VM per environment, cloned from the cloud image; state in GitLab; a plan that destroys is refused
> - 🤖 **Ansible:** `socle.yml` prepares a VM, `deployer.yml` deploys a release, `ops.yml` installs the monitoring
> - 🚢 **Compose:** `staging` and `prod` (a site) · `mysql` (its database) · `agent` (its monitoring agent) · `ops` (the stack)
> - 💾 **Backups:** `db-backup.sh`, on each VM: every night, and before each migration
> - 🔐 **Secrets:** never in git; CI/CD variables, passed through the environment, never on a command line
> - ✅ **Remember:** to deploy is to change a fact file and push; to ship to a lab, change `release:` and click

**"I want to…"**

| I want to… | The file | The line |
| --- | --- | --- |
| Point the repo at my installation | `site.env` | every value |
| See what staging runs | `staging.yml` | 4 and 5 |
| Ship a release to the lab demo | `clients/demo/instance.yml` | 4, then click `demo:lancer` |
| Give a lab's VM more memory | `clients/demo/instance.yml` | 9, then click `demo:lancer` (to read the plan first: `PLAN_SEULEMENT=1`, then a new pipeline to apply) |
| Run more copies of a lab | `clients/demo/instance.yml` | 17 and 18 |
| Wait longer for the images | `scripts/staging-wait-images.sh` | 16, or the variable `WAIT_MAX_SECONDS` |
| Add a check after a deployment | `scripts/staging-e2e.sh` | a function, and a line `run "…"` after 134 |
| Add a package on every VM | `ansible/socle.yml` | 51–54 |
| Keep more nightly backups | `ansible/templates/mysql.env.j2` | `KEEP_DAILY`, line 6 |
| Add an alert | `compose/ops/prometheus/rules/` | a new rule, then ▸ `ops:apply` |
| Be told of an alert | `compose/ops/alertmanager/alertmanager.yml` | a receiver, then ▸ `ops:apply` |
| Add a setting to the back | `compose/*/compose.yml`, `ansible/templates/env.j2` | the `environment:` block; a line of the template |

**Words of this page**

| Word | Meaning |
| --- | --- |
| Fact file | A file that says what must be true: a version, an address, a lab |
| Tag | The version label of an image: `sha-` and 8 characters |
| Dotenv report | A file of `NAME=value` lines that a job gives to the next jobs as variables |
| Artifact | A file a job keeps for the next jobs, or for you to download |
| Module | A Terraform recipe, used several times with different values |
| State | Terraform's memory of what it created |
| Plan, apply | Show what would change; make the change |
| Template, clone | A VM kept as a model; a copy of it that becomes a real VM |
| cloud-init | The program in a cloud image that sets the VM up at its first start, from a text it is given |
| Playbook, task | A list of things Ansible makes true on a machine; one item of the list |
| Inventory | The file that tells Ansible where the machines are |
| Migration | A change of the database's tables that a new version of the back needs |
| Throwaway container | A container started for one command and removed after it (`--rm`) |
| systemd timer | The Linux way to run a command at a given hour |
| Agent | A program on each VM that sends its numbers and logs to the monitoring |
| Probe | A request the monitoring sends to a site to see whether it answers |
| Alert rule | A question asked of the numbers again and again; when the answer is yes, an alert is raised |

**Mistakes every beginner makes**

| Symptom | Cause | Fix |
| --- | --- | --- |
| `validate` is red on `site.env` | An example value is left | Fill in every line of `site.env`, and `host:` in the lab's file |
| A job fails on its first line with `variable … missing` | A CI/CD variable does not exist in this project | 📍 **deploy › Settings › CI/CD › Variables**; Step 8 of the other guide creates them |
| `prepare` is red with `still missing` | An `image:build` of back or front is not finished, or failed | Wait for it to be green, then **Retry** on `prepare` |
| `infra:staging` fails in Terraform with a name `not found` | A `VSPHERE_…` line of `site.env` does not match vSphere | Step 6 of the other guide |
| Ansible waits 5 minutes for SSH, then fails | cloud-init did not run on the new VM: the template was started once | Step 4 of the other guide: deploy the cloud image again |
| A job says `This plan destroys or replaces the VM` | A value that cannot change on a living VM was changed | Put it back; or save the database first, then a new pipeline on `main` and `demo:lancer` with `PROD_REPLACE_VM=1` |
| `deploy:staging` waits 60 seconds, then fails with status 503 | The containers run, but the gateway's route does not lead to port 3000 of the VM | pfSense, 📍 **Services › HAProxy › Backend** |
| `release:record` is orange | It was clicked without the variable `RELEASE` | **Run job with variables** |
| `demo:infra` says `MODE INCONNU` | It ran without a fresh `lancer.env` | Start a new pipeline on `main` (📍 **Build › Pipelines › New pipeline**) and click `demo:lancer` there; clicked again in the old one, it does not restart the failed `demo:infra` |
| You edited `/opt/app/.env` on the VM and the change is gone | Ansible rewrites that file at every deployment | Change the template or the fact file, and deploy |
| A new lab's site is not in Grafana | The list of sites is written by `ops:apply` | Click ▸ `ops:apply` after the lab is deployed |
