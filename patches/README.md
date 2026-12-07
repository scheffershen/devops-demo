# Patches

What differs for vSphere, kept here because the folder `repos/` is not versioned with the lab.

| Patch | For the repo | Made for commit | What it is for |
| --- | --- | --- | --- |
| `cloud-deploy.patch` | `deploy`, branch `main` | `0548d20` | the whole difference between `repos/deploy` and `repos/deploy-cloud` |

It is used by [The lab's sites on vSphere](../docs/cloud/CLOUD.md), Step 11. The repos `back` and `front` need no
change for vSphere.

## The two deploy repos

| Folder | For | Its project on GitLab |
| --- | --- | --- |
| `repos/deploy` | the local lab: everything in one Docker, on your PC | `app-lab/deploy` of the lab's GitLab |
| `repos/deploy-cloud` | vSphere: pfSense, VMs made by Terraform, a MySQL on each VM, S3, monitoring | `app-lab/deploy` of the company GitLab |

`repos/deploy-cloud` is `repos/deploy` at the commit of the table, plus `cloud-deploy.patch`. If the folder is
missing, make it again:

```powershell
git clone repos\deploy repos\deploy-cloud
cd repos\deploy-cloud
git remote remove origin
git checkout -q 0548d20 -B main
git apply ..\..\patches\cloud-deploy.patch
git add -A
git commit -m "feat: the vSphere layout"
```

After a change in `repos/deploy-cloud`, write the patch again, so this folder keeps the whole difference:

```powershell
git -C repos\deploy-cloud diff 0548d20 HEAD --output=..\..\patches\cloud-deploy.patch
```

## What was checked, and what was not

**Checked on the lab's PC:**

- `scripts/validate.sh`: red on the example values, green on a filled-in copy.
- `terraform fmt` and `terraform validate` on `terraform/vm`. No VM was created.
- `ansible-playbook --syntax-check` on the three playbooks. They ran on no machine.
- `compose/mysql` and `scripts/db-backup.sh`, for real: the database starts, its user reaches its own database only,
  three backups in a row keep the last two when `KEEP_DAILY=2`, a dump holds the data, the metric file is written.
- `promtool` on the Prometheus configuration and its seven alert rules; `amtool` on the Alertmanager configuration;
  the configuration checks of Loki, blackbox and the Alloy agent; `docker compose config` on the five Compose files.
- The agent, for real, against a Prometheus and a Loki: the VM's numbers arrive as `job="node"` with the label
  `host`, the dashboard's CPU query answers, the seven alert rules are loaded, the containers' logs arrive in Loki.
  (This test found that the agent named the numbers `integrations/unix`: fixed with a relabel block.)

**Not checked:** anything on a real vSphere. No VM was cloned, cloud-init never ran, no pipeline ran with this
repo on a company GitLab. Grafana and Alertmanager were not started, and blackbox probed no site.
