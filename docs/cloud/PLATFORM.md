# From the lab's repo to the real one: `deploy-cloud` and `platform`

**English** · [中文](PLATFORM.zh.md) · Cheatsheet: [PLATFORM-CHEATSHEET.md](PLATFORM-CHEATSHEET.md) · Back to [The lab's sites on vSphere](CLOUD.md)

The lab's deploy repo, `repos/deploy-cloud`, is shaped after a real production repo. In the company that repo is
called **`platform`**: it deploys the real application to real clients. This guide puts the two side by side, so that
the day you open `platform` you already know your way. You need nothing installed: you only read. It helps to have
read [The deploy-cloud repo: a tour, file by file](DEPLOY.md) first.

| | `deploy-cloud` (the lab) | `platform` (the real one) |
| --- | --- | --- |
| What it is for | learning, with a demo application | deploying the company's application |
| Who it serves | one lab, `demo`, with example addresses | two labs: one that started empty, one in real production with data moved from the older version of the application |
| Language of the comments and docs | English, with a Chinese README | French |
| Size | 53 files, about 2,800 lines, 11 scripts | 159 files, about 15,000 lines, 64 scripts |
| Its own documentation | none inside: the guides of this folder | `docs/`: four long pages (staging, production, operations, migration) |
| What it builds | nothing | nothing |

![One skeleton in both repos, and what each one has alone](../diagrams/platform-01-skeleton.svg)

The middle row is the path both repos follow, from a pair of versions to a lab's VM. The row above is what only
the lab has (Step 4); the row below is what only `platform` has (Step 3).

**How to read this guide.** Each step compares one thing, in a table with one column per repo. A name in `code` is
a file, a folder or a job you can open. Each step ends with a **cheatsheet** box; Step 7 gathers them. The guide
describes the two repos as they were committed when it was written (`deploy-cloud` at `9143569`, `platform` at
`43550cb`): `platform` changes often, so trust the repo over this page. Real addresses, client names and
secrets are left out on purpose.

---

## Step 1 — Two repos, one shape

Both repos answer the same question: **which versions run where?** Neither builds an image. The repos `front` and
`back` build the images and push them to a registry; the deploy repo only names the versions and puts them on the
servers. That is why the top of the two folders looks almost the same:

| Folder or file | Its work, in both repos |
| --- | --- |
| `staging.yml` | the pair of versions (front and back) under test on staging |
| `releases/` | one file per pair that passed the tests: a release, which never changes once written |
| `clients/<lab>/instance.yml` | one folder per lab: its name, its release, its VM |
| `terraform/` | creates the VMs |
| `ansible/` | prepares a VM (`socle.yml`), then puts the site on it |
| `compose/` | the Compose files: `staging/`, `prod/`, and `ops/` for the monitoring |
| `scripts/` | the shell scripts the jobs call |
| `.gitlab-ci.yml`, `ci/labo.yml` | the pipeline, and the jobs of **one** lab, included once per lab |

The same three rules hold in both: never the tag `latest`, no secret in the repo, and every change to `main` goes
through a merge request with a green pipeline.

> **Cheatsheet — step 1**
> - 🧭 **Same question:** which versions run where
> - 📁 **Same folders:** `staging.yml`, `releases/`, `clients/`, `terraform/`, `ansible/`, `compose/`, `scripts/`
> - ✅ **Remember:** if you can find your way in one, you can in the other

---

## Step 2 — The same pipeline

Read the line `stages:` at the top of each `.gitlab-ci.yml`: it lists the columns of the pipeline, from left to
right.

| Column | `deploy-cloud` | `platform` |
| --- | --- | --- |
| `validate` | `validate`: the checks that need no server | the same |
| `prepare` | `prepare`: waits for the two images | the same |
| `infra` | `infra:staging`: Terraform creates the VM `staging` | **no such column**: the staging VM already exists |
| `deploy` | `deploy:staging` | the same |
| `e2e` | `e2e:staging`: 21 checks made by a script | `e2e:staging`: a small set of tests run from an image named `e2e`; plus `e2e:staging:full`, the whole set, every night |
| `release` | `release:record` writes `releases/x.y.z.yml` | `release:record` exists but does nothing yet: a person writes the release file in a merge request |
| `prod` | the button `demo:lancer` | one button `<lab>:lancer` per lab |
| `prod:<lab>` | `demo:infra` → `demo:socle` → `demo:deployer` | the same chain, plus three jobs you start by hand (Step 3) |
| `ops` | `ops:apply`: the monitoring | the same |

![The same columns, and where the two repos differ](../diagrams/platform-02-pipeline.svg)

The production chain is the heart of both, and it is the same: a click on `<lab>:lancer`, then `infra` (Terraform),
`socle` (Ansible prepares the VM) and `deployer` (Ansible puts the release on it) follow by themselves. The two
options of the button are the same too: `PLAN_SEULEMENT=1` shows what would change and applies nothing, and
`PROD_REPLACE_VM=1` accepts a plan that replaces a VM.

> **Cheatsheet — step 2**
> - ▶️ **Same chain:** `<lab>:lancer` → `infra` → `socle` → `deployer`
> - 🧪 **Staging:** the lab creates its VM (`infra:staging`); `platform` uses a VM that exists
> - 🏷️ **Releases:** the lab's job writes the file; in `platform` a person does
> - ✅ **Remember:** read `stages:` first, in any pipeline

---

## Step 3 — What the lab left out

`platform` is five times bigger. Almost all of the difference is here: things a real application needs, and a
learner cannot reproduce on a PC.

| In `platform` only | What it is for | Where |
| --- | --- | --- |
| A `cron` container | the application's scheduled tasks, next to `back` and `front` | `compose/prod/compose.yml` |
| Branding | each lab has its colours and its two logos | `clients/<lab>/`, `compose/staging/compose.branding.yml` |
| A mail catcher | on staging, every mail is caught and shown, and none is really sent | `mailpit` in `compose/staging/compose.yml` |
| Moving the old data | the labs come from an older version of the application: a job moves the database and the files | `<lab>:migrer`, `scripts/v3/` (12 scripts), `docs/migration-v3.md` |
| Starting a lab empty | a job fills the empty database of a new lab: the tables, the reference data and one administrator | `<lab>:labo-vide` |
| Proof of installation | a read-only job prints one block per test: date, command, result | `<lab>:qualifier`, `scripts/qualification.sh` |
| Guards on the data | a data job does nothing without `CONFIRMER=<lab>`, and refuses a lab that is in service | `scripts/confirmer.sh`, `scripts/garde-labo-ouvert.sh` |
| Networks and DNS | one file describes each network, and a lab only names the one it is on; Terraform also creates the DNS record and the bucket | `clients/networks.yml`, `terraform/instances/` |
| A richer lab file | colours, network, DNS, whether mails are on, the VM's vSphere settings | `clients/<lab>/instance.yml` |
| More staging jobs | load a copy of the real data, create test accounts, create the bucket | `staging:importer`, `staging:comptes-test`, `staging:bucket:*` |
| The `ops` VM by Ansible | its disk, Docker, firewall and the runner itself are installed by a playbook | `ansible/ops/` |
| More monitoring | a fourth file of alert rules (the containers), two dashboards, tests of the rules | `compose/ops/` |
| Tests of the scripts | the scripts have their own tests | `scripts/test-*.sh` |
| Two runners | one on the staging VM; one **protected**, for production only | the lines `tags:` |

![A lab's column: one chain, and in platform three jobs by hand](../diagrams/platform-03-column.svg)

The picture shows a lab's column in `platform`: the chain you know from the lab, and below it the three jobs
started by hand, with the guard that stands in front of the lab's data.

In the lab you do by hand, once, what `platform` automates: you create the buckets in the storage's console, the DNS
records at your provider, and you install the VM `applab` yourself ([The lab's sites on vSphere](CLOUD.md), Steps 4
to 8).

> **Cheatsheet — step 3**
> - ⏰ **`cron`**, 🎨 **branding**, ✉️ **mail catcher:** what a real application adds around `front` and `back`
> - 🚚 **Data jobs:** `<lab>:migrer`, `<lab>:labo-vide`, guarded by `CONFIRMER=<lab>`
> - 🧾 **`<lab>:qualifier`:** proof of installation, changes nothing
> - ✅ **Remember:** the lab kept the skeleton, and left out what needs real clients and real data

---

## Step 4 — What the lab changed or added

A few things go the other way: the lab has them, and `platform` does not, or does them differently.

| In `deploy-cloud` | In `platform` | Why the lab differs |
| --- | --- | --- |
| `site.env`: **one file** holds every address of the installation | the addresses are spread over `.gitlab-ci.yml`, `clients/networks.yml` and `ansible/group_vars/` | you fill in one file to make the lab yours |
| `replicas: 2`, `max_replicas: 4`: several copies of the front and the back | one front and one back per lab; the front is published on port 80 of its VM | to teach scaling ([Scaling](CLOUD.md#scaling-who-decides-the-number-of-copies)) |
| the registry is a variable, `REGISTRY` | the registry's address is written in the Compose files | your GitLab has another address |
| `infra:staging` creates the staging VM | staging is a VM that already existed | to show Terraform on a harmless VM first |
| `release:record` really writes the release | a placeholder for now | to show the whole path from a push to a release |
| `compose/mysql/`: the database is a Compose project of its own | `compose.localdb.yml`: an extra Compose file added to the site's | simpler to read alone |
| one template for the settings, `env.j2` | three: `back.env.j2`, `front.env.j2`, `compose.env.j2` | the demo application has few settings |
| one runner on `applab` carries both tags | two runners on two machines: the staging VM and the `ops` VM | one machine less to build |

> **Cheatsheet — step 4**
> - 📄 **`site.env`:** only in the lab; `platform` keeps its addresses in several files
> - 🔢 **`replicas`:** only in the lab
> - 🏷️ **`release:record`:** works in the lab, a placeholder in `platform`
> - ✅ **Remember:** not everything in the lab exists in `platform`: check before you look for it

---

## Step 5 — The same file under another name

When you know a file of the lab, this table tells you what to open in `platform`.

| You know, in `deploy-cloud` | Open, in `platform` |
| --- | --- |
| `site.env` | the block `variables:` of `.gitlab-ci.yml`, `clients/networks.yml`, `ansible/group_vars/all.yml` |
| `clients/demo/instance.yml` | `clients/<lab>/instance.yml`, and `clients/README.md`, which explains every key |
| `scripts/validate.sh`, `lib.sh`, `prod-chaine.sh`, `lancer-mode.sh` | the same names |
| `scripts/staging-deploy.sh`, `staging-e2e.sh`, `staging-wait-images.sh`, `db-backup.sh` | the same names |
| `scripts/staging-infra.sh`, `release-record.sh`, `ops-apply.sh` | nothing: these three exist only in the lab |
| `ansible/socle.yml`, `ansible/ops.yml` | the same names |
| `ansible/deployer.yml` | `ansible/deploy.yml` |
| `ansible/tasks/agent.yml` | `ansible/tasks/alloy.yml` |
| `ansible/templates/env.j2` | `back.env.j2`, `front.env.j2`, `compose.env.j2` |
| `compose/mysql/compose.yml` | `compose/prod/compose.localdb.yml`, `compose/staging/compose.localdb.yml` |
| `terraform/vm/`, `terraform/modules/instance/` | `terraform/instances/` (one folder per kind of machine), `terraform/modules/` |
| `compose/ops/grafana/dashboards/app-lab.json` | the two dashboards of the same folder |
| the guides of this folder | `docs/staging.md`, `docs/prod.md`, `docs/ops.md`, `docs/migration-v3.md` |

Eight scripts have the same name in both repos. They do the same work, but they are not copies: the ones of
`platform` are longer, and their messages are in French.

> **Cheatsheet — step 5**
> - 🔁 **Same names:** `validate.sh`, `lib.sh`, `prod-chaine.sh`, `socle.yml`, `ops.yml`, `ci/labo.yml`
> - ✏️ **Renamed:** `deployer.yml` → `deploy.yml` · `agent.yml` → `alloy.yml` · `env.j2` → three templates
> - ✅ **Remember:** same name means same work, not same lines

---

## Step 6 — Reading `platform` for the first time

`platform` is written in French, and the lab kept its French job names. These words come back everywhere:

| French word | Meaning | You see it in |
| --- | --- | --- |
| labo | a lab: one client, with its own VM, database and bucket | `clients/<labo>/`, `ci/labo.yml` |
| lancer | to launch | the button `<lab>:lancer` |
| socle | base: what a VM needs before a site (Docker, the database) | `<lab>:socle`, `ansible/socle.yml` |
| déployer | to deploy | `<lab>:deployer` |
| chaîne | chain: the jobs that follow by themselves | `scripts/prod-chaine.sh` |
| valider | to validate | `scripts/prod-valider.sh` |
| migrer | to migrate: move the old data | `<lab>:migrer` |
| labo vide | empty lab | `<lab>:labo-vide` |
| qualifier | to qualify: prove the installation is right | `<lab>:qualifier` |
| confirmer | to confirm | the variable `CONFIRMER` |
| plan seulement | plan only | the variable `PLAN_SEULEMENT` |
| couple | pair: a front version and a back version tested together | `staging.yml`, `releases/` |

A good order for a first reading, about one hour:

1. `README.md`: one page, with the picture of the whole chain.
2. `staging.yml`, then one file of `releases/`: three lines each. You already know them.
3. `clients/README.md`, then one `instance.yml`: what a lab is made of.
4. `.gitlab-ci.yml`: only the line `stages:` and the names of the jobs.
5. `ci/labo.yml`: the comments at the top tell the whole story of a lab's column.
6. `scripts/prod-chaine.sh`: the three parts `infra`, `socle`, `deployer`, as in the lab.
7. `docs/prod.md`, when you need a detail: it is long, so search in it instead of reading it all.

![A first reading of platform, in seven stops](../diagrams/platform-04-reading.svg)

**Do not practise on `platform`.** A click there reaches real clients. Read it, and try things in the lab: the
buttons have the same names, and nothing real is behind them.

> **Cheatsheet — step 6**
> - 🇫🇷 **Words:** labo = lab · socle = base · lancer = launch · chaîne = chain · couple = pair
> - 📖 **Order:** `README.md` → `staging.yml` → `clients/` → `stages:` → `ci/labo.yml` → `prod-chaine.sh`
> - ✅ **Remember:** read in `platform`, practise in the lab

---

## Step 7 — Everything on one page

| | `deploy-cloud` | `platform` |
| --- | --- | --- |
| Purpose | learning | real production |
| Labs | `demo` | two real labs |
| Language | English | French |
| Files, lines, scripts | 53 · about 2,800 · 11 | 159 · about 15,000 · 64 |
| Addresses | one file, `site.env` | several files |
| Staging VM | created by `infra:staging` | already exists |
| Tests on staging | 21 checks by a script | a test image; the whole set every night |
| `release:record` | writes the release | a placeholder |
| Production chain | `lancer` → `infra` → `socle` → `deployer` | the same |
| Other jobs of a lab | none | `migrer`, `labo-vide`, `qualifier` |
| Containers of a lab | fronts and backs | `front`, `back`, `cron` |
| Copies | 2, up to 4 | 1 |
| Bucket and DNS | by hand | by Terraform |
| The monitoring VM | installed by hand | installed by Ansible |
| Runners | one, with both tags | two, one protected |
| Documentation | the guides of this folder | `docs/` in the repo |

> **Cheatsheet — the three things to keep**
> - 🧬 **Same skeleton:** the folders, the pipeline and the production chain are the same
> - ➕ **`platform` adds** what real clients need: data, mails, branding, DNS, proofs, guards
> - ✅ **Remember:** the lab is where you try; `platform` is where it counts

Every table of this page, shortened, is on a page you can print: the
**[`deploy-cloud` and `platform` cheatsheet](PLATFORM-CHEATSHEET.md)** ([中文](PLATFORM-CHEATSHEET.zh.md)).

---

## Mistakes every beginner makes

| Mistake | Why it is one | Do this |
| --- | --- | --- |
| Looking for `site.env` in `platform` | it exists only in the lab | Step 5, first row |
| Looking for `replicas` in `platform` | each lab runs one front and one back | nothing to change there |
| Expecting `release:record` to write the release in `platform` | it is a placeholder | write `releases/x.y.z.yml` in a merge request, with a pair already deployed on staging (`releases/README.md`) |
| Copying a script from one repo to the other | same name, different lines | read both before you change one |
| Thinking a lab's column can be clicked freely, as in the lab | `migrer` and `labo-vide` write a lab's data | they do nothing without `CONFIRMER=<lab>`: never add it to try |
| Reading this page instead of the repo | `platform` changes often | the repo and its `docs/` are the truth |

---

## In a real project

You have just read one. A teaching repo and a production repo that share a skeleton is a common pattern: the small
one lets a newcomer break things without harm, and the big one keeps the same names so that what was learned still
applies. The cost is that the two drift apart: when `platform` gains a job or renames a file, someone must decide
whether the lab follows. When this page and `platform` disagree, `platform` is right.
