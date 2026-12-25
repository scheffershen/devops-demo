# deploy-ovh (demo)

**English** · [中文](README-zh.md)

Deployment repo of the DevOps lab **on OVHcloud**. It is the lab's `deploy` repo, reshaped after a real production
repo: Terraform creates the VMs in vSphere, each VM holds its own MySQL with a backup every night, a release is
recorded by a job, and a monitoring stack watches the sites and the VMs. It builds nothing: it says **which versions
run where**, and holds the tools that put them there. Every deployment is a commit here; nobody types a command on a
server.

The local lab, where everything runs in one Docker on a PC, keeps its own repo, `deploy`. On the company GitLab this
repo is pushed as the project `app-lab/deploy`.

## What decides the versions

| File | What it says | Who changes it |
| --- | --- | --- |
| `site.env` | The addresses of this installation: registry, private network, vSphere, staging's VM, the S3 storage, Grafana. No secret | You, once |
| `staging.yml` | The front + back pair staging runs | The `staging:bump` jobs of back and front, after every push on `dev` |
| `releases/<version>.yml` | A pair validated on staging, given a name. Never changed once written | The job `release:record`, through a merge request |
| `clients/<lab>/instance.yml` | One lab: `name`, `release`, its VM (`vm_ip`, `vm_cpu`, `vm_memory_mb`, `vm_disk_gb`), `host`, `bucket`, and optionally `replicas` / `max_replicas`. For several VMs, `vms`, `min_vms`, `max_vms` and `vm_ips` in place of `vm_ip` (guide SCALE-VMS); then `autoscale: on` lets a scheduled pipeline choose the number (guide AUTOSCALE-VMS) | You |

The last three use flat `key: value` lines only: the scripts read them with `sed` (`yaml_get` in `scripts/lib.sh`).
`validate` refuses a `site.env` or an `instance.yml` that still holds an example value (`example.com`, `xxxxxxxx`,
`replace-with`).

## How they get there

Every job runs on the lab's runner, on the ops VM, and reaches the other machines by address.

- **Staging** (`https://<STAGING_HOST>`) follows every change of `staging.yml` on `main`, by itself:
  `validate` → `prepare` → `infra:staging` (Terraform: the VM; Ansible: Docker, MySQL, backups, the monitoring
  agent) → `deploy:staging` (Compose on the staging VM, over SSH with `DOCKER_HOST`) → `e2e:staging` (through the
  gateway). Then ▶ `release:record` with `RELEASE=x.y.z` proposes `releases/x.y.z.yml`.
- **A lab** (`https://<host>`) changes only when a person clicks ▶ `<lab>:lancer`: `<lab>:infra` (Terraform: the
  lab's VM) → `<lab>:socle` (Ansible: Docker, MySQL, backups, the agent) → `<lab>:deployer` (Ansible: the release,
  with a database backup before any migration). Run `<lab>:lancer` with `PLAN_SEULEMENT=1` to see the Terraform plan
  and apply nothing.
- **Its number of VMs**, only with `autoscale: on` and a pipeline schedule with `AUTOSCALE=<lab>`: `<lab>:autoscale`
  measures and decides, then the same three jobs run. Never a new release.
- **Monitoring**: ▶ `ops:apply` installs Prometheus, Loki, Grafana and Alertmanager on the ops VM. The agent of each
  VM pushes its numbers and its containers' logs there.

The ops VM and its runner, pfSense routes, and the Ubuntu template are installed separately. Staging and `demo`
use manually provisioned media storage. The disposable `scratch` client provisions its storage during its launch.

## Folders

| Folder | Holds |
| --- | --- |
| `compose/` | `staging/` and `prod/` (the site), `mysql/` (a VM's own database), `agent/` (a VM's monitoring agent), `ops/` (the monitoring stack) |
| `terraform/` | `modules/instance` and `vm/` provision vSphere VMs. `media/` provisions a managed client's OVH storage and optional DNS |
| `ansible/` | `socle.yml` (prepares a VM), `deployer.yml` (deploys a release), `drain.yml` (empties a VM that leaves), `ops.yml` (the monitoring), `tasks/`, `templates/` |
| `scripts/` | One script per job, `lib.sh` (shared helpers; it reads `site.env`) and `db-backup.sh` (installed on each VM) |
| `ci/labo.yml` | The production jobs of one lab, included once per lab by `.gitlab-ci.yml` |

## Everyday tasks

- **Ship to a lab:** once `e2e:staging` is green, ▶ `release:record` with `RELEASE=X.Y.Z` and merge its merge
  request; set `release: X.Y.Z` in `clients/<lab>/instance.yml`, push on `main`, click ▶ `<lab>:lancer`.
- **Roll back:** the same with the previous release. The database stays migrated; the backup is in
  `/srv/app-mysql/backups/pre-migrate/` on the lab's VM.
- **Add a lab with manually managed media:** a bucket and an S3 user, a route on the gateway; then `clients/<lab>/instance.yml` (a free address
  of the private network), the line `PROD_<LAB>_S3_ACCESS_KEY` in `site.env`, the stage `prod:<lab>` and an
  `include` of `ci/labo.yml` in `.gitlab-ci.yml`, and the CI/CD variables `PROD_<LAB>_DB_PASSWORD` and
  `PROD_<LAB>_S3_SECRET`. Push on `main`, click ▶ `<lab>:lancer`: the VM is created. Then ▶ `ops:apply`, so the new
  site is probed.
- **Change the gateway:** in pfSense's own pages. This repo does not build it.

## Provision the disposable scratch client

`clients/scratch/instance.yml` selects release 1.1.0, example VM address `10.10.0.31`, one replica, and a
dedicated bucket. Set its real hostname, a free VM address and an available bucket name for your installation.
Configure its HAProxy route and certificate. Set the protected `PROD_SCRATCH_DB_PASSWORD` for `prod-scratch`.
The managed storage uses a separate GitLab Terraform state named `media.scratch`. Restrict access to that state:
it contains the generated S3 secret. The VM state remains `scratch`.

* For `prod-scratch`, configure protected `TF_VAR_ovh_service_name` (the lab Public Cloud project ID),
  `OVH_ENDPOINT`, `OVH_APPLICATION_KEY`, `OVH_APPLICATION_SECRET`, and `OVH_CONSUMER_KEY`. Grant the token
  access to manage the client user, S3 policy and credentials, and storage in the configured region.
  Keep the existing demo credentials available in `prod-demo` for the two-client check.
* DNS defaults to `manual`. To manage a new A record, set `dns: terraform` in the scratch manifest and set
  `DNS_ZONE` and `PUBLIC_IP` in `site.env` to the OVH zone and the public IPv4 address of pfSense. Grant the
  token permission to manage that record. For manual DNS, supply the record through your existing DNS service.
* Preview with `PLAN_SEULEMENT=1` on **scratch:lancer**. Then start a new pipeline on `main`
  and launch there without it, to provision storage and VM: a second click in the same pipeline does not run again the
  jobs that have passed or failed.
  The OVH policy is installed before Terraform issues an S3 key. The app reads that key from the state at deployment.
  No generated credential is copied into Git, a pipeline artifact or a dotenv report.
* **scratch:infra** runs a second, refreshed Terraform plan against each state and fails on drift or a provider
  error. **scratch:verify-media** uses each client's application credentials. It writes and reads a unique probe in
  each bucket, requires an explicit access denial for cross-client list, read, write and delete in both directions,
  then deletes the probes. A failed check blocks **scratch:socle**. Plan-only mode skips the probes.

Existing clients without a `media` field continue to use their configured S3 keys. The ordinary client launch blocks
OVH deletions and replacements. For deliberate retirement, empty the disposable bucket and review a destroy plan in
its dedicated `media.scratch` state before applying it. Keep the demo bucket and VM state outside that operation.

## Encrypted backups and a restore drill

The nightly timer and the pre-migration step use the same backup script. By default they keep compressed dumps on
the VM. To enable off-VM recovery for an environment:

1. Create a dedicated backup bucket and a write credential limited to its backup prefix. Use separate read credentials
   for recovery. Set retention on the bucket itself; local rotation only removes local dumps.
2. On the recovery workstation run `age-keygen -o recovery.agekey`. Keep the identity in your recovery key store.
   Get its public recipient with `age-keygen -y recovery.agekey`. Only the public recipient goes to GitLab and the VM.
3. Add a protected GitLab **File** variable named `STAGING_BACKUP_ENV` (scope `staging`) or
   `PROD_DEMO_BACKUP_ENV` (scope `prod-demo`; substitute the lab name for other labs). Use six unquoted lines:

   ```dotenv
   BACKUP_S3_ENDPOINT=https://<object-storage-endpoint>
   BACKUP_S3_REGION=<region>
   BACKUP_S3_BUCKET=<dedicated-backup-bucket>
   BACKUP_S3_ACCESS_KEY=<write-key-id>
   BACKUP_S3_SECRET_KEY=<write-key-secret>
   BACKUP_AGE_RECIPIENT=<public-age1-recipient>
   ```

4. Run the normal staging infrastructure job or client launch. Ansible installs `age` and the root-only configuration.
   The VM needs registry access for `amazon/aws-cli:2.39.4`. Rerunning the playbook with a new File variable rotates
   the configuration. An already configured VM retains its installed settings if the variable is omitted.

**Run the drill** on a lab with the documents feature. Upload a small test document with a unique title, then run
`sudo /usr/local/lib/app-lab/db-backup.sh daily` on its database VM. Copy the exact `s3://…sql.gz.age` URI printed
after a successful upload. On a separate recovery workstation with Bash, Docker, the AWS CLI and age, select the
read-only AWS profile and run:

```bash
export AWS_PROFILE=lab-backup-reader
export AWS_DEFAULT_REGION='your-backup-region'
export BACKUP_S3_ENDPOINT='https://your-backup-endpoint'
bash scripts/restore-drill.sh 's3://bucket/exact-object-from-backup-log.sql.gz.age' \
  /secure/path/recovery.agekey 'the unique document title'
```

The drill downloads and decrypts that object, imports it into a fresh MySQL 8.4.13 container with networking disabled,
and passes only if the expected database row exists exactly once. It removes its container, volume and temporary
files on exit. Media file contents live in the separate application bucket and have their own recovery requirements.
If encryption or upload fails, the local dump is retained, the job reports failure, and a pending migration stops.

## Site VM network access

The staging and client VMs accept SSH on TCP 22 from the runner's LAN address (`OPS_IP`) and front traffic on TCP
3000–3003 from pfSense (`NET_GATEWAY`). In a lab with several VMs, the first VM also accepts TCP 3306, its database,
from the lab's other VM addresses only. These values must match the source addresses the site VMs see. Before applying
the rules, Ansible checks the current SSH peer and destination. It then verifies a new SSH connection from the runner.
The VM loads its own nftables table at boot. It filters host traffic and checks Docker-forwarded connections
against the original published port before Docker accepts them.

Configure HAProxy to send HTTP `/health` checks from its LAN address to staging port 3000 and to all four client
slots. During a deployment the runner checks the public HTTPS release, then the site VM discovers the ports of the
running front containers. The job waits up to 60 seconds for a fresh HTTP 2xx reply to pfSense on **each occupied port**.
Idle slots do not count. A missing reply fails the job and identifies the port to look up in HAProxy's backend stats.
To repeat the check on a client VM, run `sudo app-lab-check-gateway app-prod-demo 2 <VM-IPv4>` with the deployed
project name and replica count. Staging uses `app-staging 1`.

## Replica monitoring and failover drill

Deployment waits up to 120 seconds for the front and back replicas' Docker health checks before it verifies
the public release. The site provisioning job installs a timer that samples Docker every 30 seconds. Alloy sends each front and
back container's readiness to Prometheus. A stopped container or failed Docker health check raises
`AppReplicaUnavailable` after two minutes of observed failure. Its labels identify the host, project, service
and container. If a container is removed, `AppReplicaMissing` compares the observed count with the configured
count. A stalled collector raises `AppReplicaCollectionStale`. The public HTTPS probe runs independently.

Run `ops:apply` to load the rules and Grafana panel. Run the normal staging or client provisioning chain to
install the timer on the site VM. In Grafana, **Ready and expected application replicas** shows lost capacity
even while **Sites: do they answer over HTTPS?** stays green.

To repeat the drill on a workstation with Docker Compose and Python 3, supply the registry holding release 1.1.0:

```sh
python scripts/test-replica-failover.py --registry localhost:5050
```

The drill creates a temporary Compose project with three application fronts, a back, MySQL, HAProxy, Alloy and Prometheus.
It stops one front while requesting `/versions` through HAProxy, checks the firing alert and both surviving
fronts, then restarts the replica and checks recovery. The gateway and Prometheus use temporary loopback ports.

## Terraform safeguards

Use `PLAN_SEULEMENT=1` on the client's launch job to preview the saved plan. A normal CPU or memory update can apply.
Deletes, replacements and in-place changes to VM network, datastore or resource pool require review. For a client,
review the plan, then set `PROD_REPLACE_VM=1` on the launch job of a new pipeline. Automatic staging has no
such override.
Both launch flags accept only `0`, `1` or unset. An invalid or conflicting launch artifact stops the downstream job.
The `safeguards` CI job exercises those cases offline using the production scripts and a simulated Terraform CLI.

## Checks

`validate` runs on every push and merge request, without touching a server. To run it on your PC exactly as the
pipeline does (PowerShell, in this folder):

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh scripts/validate.sh
```

In the lab, the step-by-step guide of this installation is in `devops-lab/docs/ovh/OVHCLOUD.md`, and a tour of this
repo, file by file, in `devops-lab/docs/ovh/DEPLOY-OVH.md`.
