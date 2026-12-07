# deploy (demo)

**English** · [中文](README-zh.md)

Deployment repo of the local DevOps lab. It builds nothing: it says **which versions run where**, and holds the tools
that put them there. Every deployment is a commit here; nobody types a command on a server.

## What decides the versions

| File | What it says | Who changes it |
| --- | --- | --- |
| `staging.yml` | The front + back pair staging runs | The `staging:bump` jobs of back and front, after every push on `dev` |
| `releases/<version>.yml` | A pair validated on staging, given a name. Never changed once written | You, to ship |
| `clients/<lab>/instance.yml` | One lab: `release`, `host`, `ssh_port`, `bucket`, `vm_template`, `name`, and optionally `replicas` / `max_replicas` (copies of the front and the back, 1 by default) | You |

All three use flat `key: value` lines only: the scripts read them with `sed` (`yaml_get` in `scripts/lib.sh`).

## How they get there

- **Staging** (https://staging.localhost) follows every change of `staging.yml` on `main`, by itself:
  `validate` → `prepare` → `gateway:apply` → `storage:staging` (Terraform: staging's bucket and database) →
  `deploy:staging` (Compose,
  `compose/staging/compose.yml`) → `e2e:staging`.
- **A lab** (https://demo.localhost) changes only when a person clicks ▶ `<lab>:lancer`: `<lab>:infra` (Terraform,
  `terraform/instances/labo`: the VM, the bucket and the database) → `<lab>:socle` and `<lab>:deployer` (Ansible over SSH,
  `ansible/`: the release, with a database backup before any migration). Run `<lab>:lancer` with
  `PLAN_SEULEMENT=1` to see the Terraform plan and apply nothing.

## Folders

| Folder | Holds |
| --- | --- |
| `compose/` | The containers of staging, and of one lab (copied to its VM) |
| `terraform/` | `modules/storage` (one bucket + one user + one policy per environment), `modules/database` (one database + one user + one grant per environment, on the shared MySQL), `staging/`, `instances/labo/` |
| `ansible/` | `socle.yml` (prepares a lab VM), `deployer.yml` (deploys a release), `templates/env.j2` |
| `scripts/` | One script per job, and `lib.sh` (shared helpers) |
| `ci/labo.yml` | The production jobs of one lab, included once per lab by `.gitlab-ci.yml` |

## Everyday tasks

- **Ship to a lab:** write `releases/X.Y.Z.yml` with the pair of `staging.yml` (once its `e2e:staging` is green), set
  `release: X.Y.Z` in `clients/<lab>/instance.yml`, push on `main`, click ▶ `<lab>:lancer`.
- **Roll back:** the same with the previous release. The database stays migrated; the backup is in
  `/opt/app/backups/` on the lab's VM.
- **Add a lab:** `clients/<lab>/instance.yml` (new host, port and bucket), the stage `prod:<lab>` and an `include` of
  `ci/labo.yml` in `.gitlab-ci.yml`, and the CI/CD variables `PROD_<LAB>_DB_PASSWORD` and
  `PROD_<LAB>_S3_SECRET`. Push on `main`, then click ▶ `<lab>:lancer`.
- **Change the gateway:** never by hand. `scripts/gateway-render.sh` builds it from `instance.yml` on every pipeline.

## Checks

`validate` runs on every push and merge request, without touching a server. To run it on your PC exactly as the
pipeline does (PowerShell, in this folder):

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
```

In the lab, a step-by-step tour of this repo is in `devops-lab/docs/local/DEPLOY.md`.
