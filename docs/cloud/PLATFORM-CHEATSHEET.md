# `deploy-cloud` and `platform` cheatsheet

**English** · [中文](PLATFORM-CHEATSHEET.zh.md) · The guide: [From the lab's repo to the real one](PLATFORM.md) · Back to [The lab's sites on vSphere](CLOUD.md)

Everything of [the guide](PLATFORM.md), on one page you can print. Each section points to the step that explains it.
The page describes the two repos as they were committed when it was written (`deploy-cloud` at `9143569`, `platform`
at `43550cb`): when it and `platform` disagree, `platform` is right.

![One skeleton in both repos, and what each one has alone](../diagrams/platform-01-skeleton.svg)

## 1. The two repos

| | `deploy-cloud` (the lab) | `platform` (the real one) |
| --- | --- | --- |
| Purpose | learning, with a demo application | deploying the company's application |
| Labs | one, `demo` | two real labs |
| Language | English | French |
| Files · lines · scripts | 53 · about 2,800 · 11 | 159 · about 15,000 · 64 |
| Documentation | the guides of this folder | `docs/` in the repo: staging, production, operations, migration |
| Builds images? | no | no |

## 2. The same folders ([Step 1](PLATFORM.md#step-1--two-repos-one-shape))

| Folder or file | Its work, in both repos |
| --- | --- |
| `staging.yml` | the pair of versions under test on staging |
| `releases/` | one file per tested pair; never changes once written |
| `clients/<lab>/instance.yml` | one folder per lab: its name, its release, its VM |
| `terraform/` | creates the VMs |
| `ansible/` | prepares a VM (`socle.yml`), then puts the site on it |
| `compose/` | `staging/`, `prod/`, and `ops/` for the monitoring |
| `scripts/` | the shell scripts the jobs call |
| `.gitlab-ci.yml`, `ci/labo.yml` | the pipeline, and the jobs of one lab |

**Three rules in both:** never the tag `latest` · no secret in the repo · every change to `main` through a merge
request with a green pipeline.

## 3. The pipeline, column by column ([Step 2](PLATFORM.md#step-2--the-same-pipeline))

| Column | `deploy-cloud` | `platform` |
| --- | --- | --- |
| `validate` | checks that need no server | the same |
| `prepare` | waits for the two images | the same |
| `infra` | `infra:staging` creates the VM `staging` | no such column: the VM exists |
| `deploy` | `deploy:staging` | the same |
| `e2e` | `e2e:staging`: 21 checks by a script | `e2e:staging`: a test image; `e2e:staging:full` every night |
| `release` | `release:record` writes `releases/x.y.z.yml` | a placeholder: a person writes the file |
| `prod` | the button `demo:lancer` | one button `<lab>:lancer` per lab |
| `prod:<lab>` | `infra` → `socle` → `deployer` | the same chain, plus `migrer`, `labo-vide`, `qualifier` by hand |
| `ops` | `ops:apply`: the monitoring | the same |

![The same columns, and where the two repos differ](../diagrams/platform-02-pipeline.svg)

## 4. Buttons and variables ([Step 2](PLATFORM.md#step-2--the-same-pipeline), [Step 3](PLATFORM.md#step-3--what-the-lab-left-out))

| Click or variable | What happens | In |
| --- | --- | --- |
| ▶ `<lab>:lancer` | `infra`, `socle` and `deployer` follow by themselves | both |
| `PLAN_SEULEMENT=1` | shows what would change, applies nothing | both |
| `PROD_REPLACE_VM=1` | accepts a plan that replaces a VM | both |
| ▶ `<lab>:migrer` | moves the old database and files to the lab | `platform` |
| ▶ `<lab>:labo-vide` | fills an empty database: tables, reference data, one administrator | `platform` |
| ▶ `<lab>:qualifier` | prints the proof of installation; changes nothing | `platform` |
| `CONFIRMER=<lab>` | without it, a data job does nothing | `platform` |

![A lab's column: one chain, and in platform three jobs by hand](../diagrams/platform-03-column.svg)

## 5. Only in `platform` ([Step 3](PLATFORM.md#step-3--what-the-lab-left-out))

| What | Where |
| --- | --- |
| A `cron` container, next to `back` and `front` | `compose/prod/compose.yml` |
| Branding: colours and two logos per lab | `clients/<lab>/`, `compose/staging/compose.branding.yml` |
| A mail catcher on staging | `mailpit` in `compose/staging/compose.yml` |
| Moving the old data | `<lab>:migrer`, `scripts/v3/`, `docs/migration-v3.md` |
| Starting a lab empty | `<lab>:labo-vide` |
| Proof of installation | `<lab>:qualifier`, `scripts/qualification.sh` |
| Guards on the data | `scripts/confirmer.sh`, `scripts/garde-labo-ouvert.sh` |
| Networks, DNS and bucket by Terraform | `clients/networks.yml`, `terraform/instances/` |
| More staging jobs | `staging:importer`, `staging:comptes-test`, `staging:bucket:*` |
| The `ops` VM installed by Ansible | `ansible/ops/` |
| More monitoring: container alerts, two dashboards, tests of the rules | `compose/ops/` |
| Tests of the scripts | `scripts/test-*.sh` |
| Two runners, one protected for production | the lines `tags:` |

## 6. Only in the lab, or done another way ([Step 4](PLATFORM.md#step-4--what-the-lab-changed-or-added))

| In `deploy-cloud` | In `platform` |
| --- | --- |
| `site.env`: one file for every address | `.gitlab-ci.yml`, `clients/networks.yml`, `ansible/group_vars/` |
| `replicas: 2`, `max_replicas: 4` | one front and one back per lab |
| the registry is the variable `REGISTRY` | the address is written in the Compose files |
| `infra:staging` creates the staging VM | the VM already existed |
| `release:record` writes the release | a placeholder for now |
| `compose/mysql/`: a Compose project of its own | `compose.localdb.yml`: an extra Compose file |
| one template, `env.j2` | three: `back.env.j2`, `front.env.j2`, `compose.env.j2` |
| one runner on `applab`, with both tags | two runners: the staging VM and the `ops` VM |

## 7. Where is my file? ([Step 5](PLATFORM.md#step-5--the-same-file-under-another-name))

| You know, in `deploy-cloud` | Open, in `platform` |
| --- | --- |
| `site.env` | `variables:` of `.gitlab-ci.yml`, `clients/networks.yml`, `ansible/group_vars/all.yml` |
| `clients/demo/instance.yml` | `clients/<lab>/instance.yml`, `clients/README.md` |
| `validate.sh`, `lib.sh`, `prod-chaine.sh`, `lancer-mode.sh` | the same names |
| `staging-deploy.sh`, `staging-e2e.sh`, `staging-wait-images.sh`, `db-backup.sh` | the same names |
| `staging-infra.sh`, `release-record.sh`, `ops-apply.sh` | nothing: only in the lab |
| `ansible/socle.yml`, `ansible/ops.yml` | the same names |
| `ansible/deployer.yml` | `ansible/deploy.yml` |
| `ansible/tasks/agent.yml` | `ansible/tasks/alloy.yml` |
| `ansible/templates/env.j2` | `back.env.j2`, `front.env.j2`, `compose.env.j2` |
| `compose/mysql/compose.yml` | `compose/prod/compose.localdb.yml`, `compose/staging/compose.localdb.yml` |
| `terraform/vm/`, `terraform/modules/instance/` | `terraform/instances/`, `terraform/modules/` |
| the guides of this folder | `docs/staging.md`, `docs/prod.md`, `docs/ops.md`, `docs/migration-v3.md` |

**Same name means same work, not same lines:** the scripts of `platform` are longer, and their messages are in French.

## 8. French words ([Step 6](PLATFORM.md#step-6--reading-platform-for-the-first-time))

| French | Meaning | French | Meaning |
| --- | --- | --- | --- |
| labo | a lab: one client | migrer | to migrate: move the old data |
| lancer | to launch | labo vide | empty lab |
| socle | base: Docker, the database | qualifier | to prove the installation is right |
| déployer | to deploy | confirmer | to confirm |
| chaîne | chain: jobs that follow by themselves | plan seulement | plan only |
| valider | to validate | couple | pair: a front and a back version |

## 9. A first reading, about one hour ([Step 6](PLATFORM.md#step-6--reading-platform-for-the-first-time))

1. `README.md`: the picture of the whole chain.
2. `staging.yml`, then one file of `releases/`.
3. `clients/README.md`, then one `instance.yml`.
4. `.gitlab-ci.yml`: the line `stages:` and the names of the jobs.
5. `ci/labo.yml`: the comments at the top.
6. `scripts/prod-chaine.sh`: `infra`, `socle`, `deployer`.
7. `docs/prod.md`: search in it when you need a detail.

![A first reading of platform, in seven stops](../diagrams/platform-04-reading.svg)

## 10. Do not look for this ([Mistakes](PLATFORM.md#mistakes-every-beginner-makes))

| You look for, in `platform` | Why you do not find it | Do this |
| --- | --- | --- |
| `site.env` | only in the lab | section 7, first row |
| `replicas` | one front and one back per lab | nothing to change |
| a release written by `release:record` | a placeholder | write `releases/x.y.z.yml` in a merge request (`releases/README.md`) |
| the `infra` column of staging | the staging VM already exists | nothing to create |

## 11. Five rules

1. 📖 **Read in `platform`, practise in the lab**: a click in `platform` reaches real clients.
2. 🛑 **Never add `CONFIRMER=<lab>` to try**: `migrer` and `labo-vide` write a lab's data.
3. 👀 **`PLAN_SEULEMENT=1` first**: look before a chain changes anything.
4. ✂️ **Do not copy a script between the repos**: same name, different lines.
5. 🧭 **The repo is the truth**: `platform` changes often; trust it and its `docs/` over this page.
