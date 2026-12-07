# `applab` cheatsheet: the runner and the monitoring

**English** · [中文](APPLAB-CHEATSHEET.zh.md) · The tutorial: [The VM applab for beginners](APPLAB.md) · Also: [Terraform](TERRAFORM-CHEATSHEET.md), [Ansible](ANSIBLE-CHEATSHEET.md) · Back to [The lab's sites on vSphere](CLOUD.md)

Everything of [the tutorial](APPLAB.md), on one page you can print. Each section points to the step that explains it.

![What runs on applab: the lab's runner, and the monitoring of every VM](../diagrams/ops-01-applab.svg)

## 1. What runs on `applab` ([Step 1](APPLAB.md#step-1--what-runs-on-applab))

| Tool | Port | Lives | Installed by | Data kept |
| --- | --- | --- | --- | --- |
| gitlab-runner | — | always (service) | you, by hand | `/etc/gitlab-runner/config.toml` |
| Docker | socket | always (service) | you, by hand | images, volumes |
| a job's container (Terraform, Ansible…) | — | the job only | the runner | nothing |
| Prometheus | 9090 | always (container) | `ops:apply` | 30 days, 5 GB at most |
| Blackbox | 9115, internal | always | `ops:apply` | nothing |
| Alertmanager | 127.0.0.1:9093 | always | `ops:apply` | silences, state |
| Loki | 3100 | always | `ops:apply` | 14 days of logs |
| Grafana | 3000 | always | `ops:apply` | users, settings |
| Alloy (agent `app-ops`) | 127.0.0.1:12345 | always | `ops:apply` | a small buffer |

## 2. The runner ([Step 3](APPLAB.md#step-3--the-gitlab-runner-how-a-job-becomes-a-container))

| Command (on `applab`) | What it does |
| --- | --- |
| `sudo gitlab-runner register --non-interactive --url … --token … --executor docker …` | register a runner (The lab's sites, Step 8) |
| `sudo gitlab-runner list` · `verify` | list the runners · check their tokens with GitLab |
| `sudo gitlab-runner status` · `restart` | is the service up · restart after editing `config.toml` |
| `sudo journalctl -u gitlab-runner -f` | follow the runner's log |
| `sudo gitlab-runner unregister --name applab-runner` | remove a runner (also delete it in GitLab) |

| `config.toml` | Meaning |
| --- | --- |
| `concurrent = 2` | jobs at once, whole program (a new file says `1`) |
| `[[runners]] limit = 2` | jobs at once, this runner |
| `check_interval = 0` | ask GitLab every 3 s (default) |
| `executor = "docker"` | one fresh container per job |
| `[runners.docker] image = "alpine:3.20"` | image of a job that names none |
| `privileged = false` | keep it so |
| `volumes = ["/var/run/docker.sock:/var/run/docker.sock", "/cache"]` | lend Docker to the jobs = root on `applab` |
| `pull_policy = ["if-not-present"]` | reuse local images |
| `token = "glrt-…"` | **secret**: file readable by root only |

**Tags:** a job runs only on a runner that has **all** its tags. `applab-runner`: `back-runner`, `front-runner`,
`staging-runner`, `deploy-runner`. No matching runner online = `pending` forever.

## 3. Run the monitoring on a PC ([Step 4](APPLAB.md#step-4--the-monitoring-on-your-pc))

```powershell
mkdir $HOME\ops-lab
Copy-Item -Recurse repos\deploy-cloud\compose\ops, repos\deploy-cloud\compose\agent $HOME\ops-lab\
cd $HOME\ops-lab\ops
Set-Content .env "GRAFANA_HOST=localhost:3000`nGRAFANA_ADMIN_PASSWORD=lab-only-password"
Set-Content prometheus\targets\sites.json '[{"targets": ["https://example.com", "https://expired.badssl.com"]}]'
docker compose up -d
cd ..\agent
Set-Content .env "AGENT_HOST=my-pc`nOPS_IP=127.0.0.1"
# Docker Desktop only: compose.override.yml with  services: alloy: volumes: - /:/host:ro
docker compose up -d
```

| Ready? | Answer |
| --- | --- |
| `curl.exe -s localhost:9090/-/ready` | `Prometheus Server is Ready.` |
| `curl.exe -s localhost:9093/-/ready` | `OK` |
| `curl.exe -s localhost:3000/api/health` | `"database": "ok"` |
| `curl.exe -s localhost:3100/ready` | `ready` (after ~15 s) |

Clean up: `docker compose down -v` in `agent` and in `ops`.

## 4. Prometheus and PromQL ([Step 5](APPLAB.md#step-5--prometheus-the-numbers))

| Expression | Reads as |
| --- | --- |
| `up` | 1 = the target could be fetched |
| `metric{label="x"}` · `{label=~"a\|b"}` · `{label!="x"}` | filter by label: equal · pattern · not equal |
| `rate(counter[5m])` | growth per second over 5 minutes |
| `avg by (host) (…)` · `sum by (…)` · `max_over_time(x[24h])` | group · add · the largest over a period |
| `a / b * 100 > 85` | arithmetic, then keep series above 85 |
| `x unless y` | series of `x` that `y` does not have |
| `time()` | now, in seconds |

| Lab metric | From |
| --- | --- |
| `node_cpu_seconds_total`, `node_memory_*`, `node_filesystem_*`, `node_boot_time_seconds` (`job="node"`) | the agents |
| `probe_success`, `probe_ssl_earliest_cert_expiry` (`job="sites"`) | Blackbox |
| `app_db_backup_last_run_success`, `app_db_backup_last_run_timestamp_seconds` | `db-backup.sh` via the agent |

API: `/api/v1/query?query=…` · `/api/v1/targets` · `/api/v1/rules` · `/api/v1/alerts`.

## 5. Alloy, the agent ([Step 6](APPLAB.md#step-6--alloy-the-agent-of-every-vm))

| Component in `config.alloy` | Role |
| --- | --- |
| `prometheus.exporter.unix "vm"` (+ `textfile`) | the VM's numbers, and the `*.prom` files of `/var/lib/app-metrics` |
| `prometheus.scrape "vm"` | read them every 30 s |
| `prometheus.relabel "vm"` | set `job="node"` |
| `prometheus.remote_write "ops"` | push to `http://OPS_IP:9090/api/v1/write`, label `host` |
| `discovery.docker` + `discovery.relabel` | list containers; label `container` without its slash |
| `loki.source.docker` + `loki.write "ops"` | read their logs; push to `http://OPS_IP:3100/loki/api/v1/push` |

Settings: `/opt/app-agent/.env` → `AGENT_HOST`, `OPS_IP`. Push, not scrape: `applab` never reaches into a VM.

## 6. Loki and LogQL ([Step 7](APPLAB.md#step-7--loki-the-logs))

| Query | Reads as |
| --- | --- |
| `{host="app-demo"}` | every line of one VM |
| `{host="app-demo", container="app-prod-demo-back-1"}` | one container |
| `{…} \|= "error"` · `!= "debug"` | lines with · without a word |
| `{…} \|~ "(?i)fatal\|panic"` | lines matching a pattern |
| `count_over_time({…} \|= "error" [5m])` | how many such lines in 5 minutes |

API: `/loki/api/v1/label/host/values` · `/loki/api/v1/query_range?query=…`. Kept 14 days (`retention_period: 336h`).

## 7. Blackbox and the probes ([Step 8](APPLAB.md#step-8--blackbox-the-https-probes-of-the-sites))

```text
GET http://blackbox:9115/probe?module=https_2xx&target=https://demo.example.com
```

| Piece | Where |
| --- | --- |
| module `https_2xx`: 10 s, IPv4, HTTPS required, follow redirects, any 2xx | `blackbox/blackbox.yml` |
| job `sites`, every 60 s, `metrics_path: /probe` | `prometheus/prometheus.yml` lines 23–37 |
| relabel: address → `?target=` → label `instance`; request → `blackbox:9115` | same, lines 30–37 |
| list of sites | `prometheus/targets/sites.json`, written by `ops:apply` |

## 8. Alerts ([Step 9](APPLAB.md#step-9--alert-rules-and-alertmanager))

| Alert | Fires when | `for` |
| --- | --- | --- |
| `SiteDown` | `probe_success == 0` | 2m |
| `CertificateExpiresSoon` | fewer than 14 days | 1h |
| `HostSilent` | a host seen in 24 h sends nothing now | 3m |
| `DiskAlmostFull` · `MemoryAlmostFull` | > 85 % disk · > 90 % memory | 10m |
| `BackupFailed` · `BackupTooOld` | last nightly backup failed · none for 36 h | 5m · 10m |

States: **inactive → pending → firing**. Alertmanager: `group_by [alertname, host, instance]`, `group_wait 30s`,
`group_interval 5m`, `repeat_interval 12h`, receiver `nobody` (sends nothing). To be told: a receiver
(`email_configs`, Slack, webhook) whose password is a file on `applab`.

![The life of an alert: from a rule to a message](../diagrams/ops-06-alert.svg)

## 9. Grafana ([Step 10](APPLAB.md#step-10--grafana-the-page-you-open))

| What | Where |
| --- | --- |
| Address · user | `https://grafana.example.com` · `admin` / `GRAFANA_ADMIN_PASSWORD` |
| Dashboard | 📍 Dashboards › App Lab › **App Lab: sites and VMs** (7 panels) |
| Logs | 📍 Explore › Loki |
| Alerts | 📍 Alerting › Alert rules (data source-managed: Prometheus) |
| Data sources | `provisioning/datasources/datasources.yml` (uids `prometheus`, `loki`, `alertmanager`) |
| Change a dashboard | Export as JSON → `grafana/dashboards/app-lab.json` in git → `ops:apply` |

## 10. Doors and secrets ([Step 11](APPLAB.md#step-11--the-doors-of-applab-and-what-to-protect))

| Door | Who | |
| --- | --- | --- |
| 9090, 3100 | agents, private network | not forwarded by pfSense |
| 3000 | pfSense → `grafana.example.com` | office address only, login |
| 127.0.0.1:9093 | `ssh -L 9093:127.0.0.1:9093 applab` | |
| 9115 | Prometheus only | not published |
| Docker socket | every job | = root on `applab`: no site on it, lab projects only |

Secrets on `applab`: `/etc/gitlab-runner/config.toml` (runner token), `/opt/ops/.env` (Grafana password).

## 11. `ops:apply` ([Step 12](APPLAB.md#step-12--how-the-job-opsapply-installs-it-all))

▶ manual on `main` · `tags: [deploy-runner]` · `resource_group: ops` → `scripts/ops-apply.sh`: writes `sites.json`
(staging + every lab's `host`), then `ansible/ops.yml` over SSH to `applab` itself (`app-ops`, `10.10.0.10`):
copy to `/opt/ops`, `.env`, `docker compose up -d --remove-orphans`, reload Prometheus, start the agent, wait.

## 12. Day to day and when it goes wrong ([Steps 13–14](APPLAB.md#step-14--mistakes-every-beginner-makes))

| Need | Command (on `applab`) |
| --- | --- |
| What runs | `docker ps` · `cd /opt/ops && docker compose ps` |
| A tool's log · restart it | `docker compose logs --tail 50 <svc>` · `docker compose restart <svc>` |
| Disk | `df -h /` · `docker system df` · `docker image prune -af --filter "until=168h"` |

| Symptom | First thing to do |
| --- | --- |
| job `pending` | runner online with all the tags? `gitlab-runner verify` |
| one job at a time | `concurrent = 2` in `config.toml`, restart |
| a VM missing in Grafana | its agent's log; `curl http://10.10.0.10:9090/-/ready` from that VM |
| probe fails, site opens in your browser | `curl -v https://<site>` from `applab` |
| new lab not probed | `ops:apply` |
| dashboard change not saved | it is provisioned: change the JSON in git |
| alert but no message | the receiver is `nobody` |

## 13. Five rules

1. 🔐 **The Docker socket is root**: `applab` holds no site, and its runner serves the lab's projects only.
2. 📡 **Push, never pull**: VMs send to `applab:9090` and `:3100`; `applab` needs no door into them.
3. 📝 **Files are the truth**: rules, data sources and dashboards live in git; `ops:apply` puts them on `applab`.
4. 🚨 **An alert nobody receives is a log line**: add a receiver before going to production.
5. 🧹 **Watch `applab`'s own disk**: job images, 5 GB of Prometheus, 14 days of Loki.
