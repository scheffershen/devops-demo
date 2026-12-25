# The VM `applab` for beginners: the lab's runner and its monitoring

**English** · [中文](APPLAB.zh.md) · Cheatsheet: [APPLAB-CHEATSHEET.md](APPLAB-CHEATSHEET.md) · Also: [Terraform](TERRAFORM.md), [Ansible](ANSIBLE.md) · New to monitoring? [Monitoring for beginners](MONITORING.md) · Back to [The lab's sites on vSphere](CLOUD.md)

`applab` is the one VM of the lab you build by hand ([The lab's sites, Steps 4 and 5](CLOUD.md#step-4--the-vm-applab-and-a-template-for-the-others)).
It does two jobs. It is the lab's **GitLab runner**: every job of every pipeline runs there, including the jobs that
run Terraform and Ansible. And it is the lab's **monitoring**: Prometheus, Blackbox, Alertmanager, Loki and Grafana
keep the numbers, the logs and the alerts of every VM, and show them on one page. This page explains each of those
tools from zero: what it is, what it does on `applab`, and what every line of its files means. You run the lab's own
monitoring on your PC and watch it work: numbers, logs, a site probed, two alerts raised.

To follow Steps 4 to 10 you need Docker Desktop and the lab's repos on your PC, nothing else: no VM, no account.
Keep the folder `repos\deploy-cloud\compose` open in your editor next to this page.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | what runs on `applab`, always or only during a job | read |
| 2 | the fifteen words of the runner and the monitoring | read |
| 3 | the GitLab runner: how a job becomes a container | read its settings |
| 4 | the monitoring, on your PC | start it |
| 5 | Prometheus: the numbers | ask it questions in PromQL |
| 6 | Alloy: the agent of every VM | start one, see your PC appear |
| 7 | Loki: the logs | read a container's log |
| 8 | Blackbox: the HTTPS probes of the sites | probe a good site and a broken one |
| 9 | alert rules and Alertmanager | raise two alerts |
| 10 | Grafana: the page you open | log in, find the dashboard |
| 11 | the doors of `applab`, and what to protect | read |
| 12 | how the job `ops:apply` installs it all | read |
| 13 | `applab`, day to day | keep it for later |
| 14 | the mistakes every beginner makes | keep it for later |
| 15 | everything on one page | the [cheatsheet](APPLAB-CHEATSHEET.md) |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says
at its bottom what its colours mean. Tables named **Line** point at the line numbers your editor shows. Each command
block says where it runs. Each step ends with a **cheatsheet** box; Step 15 and the
[cheatsheet page](APPLAB-CHEATSHEET.md) gather them.

**What was tested.** Steps 4 to 10 were run for real on a Windows PC with Docker Desktop, with the lab's own files
from `repos/deploy-cloud/compose`: every output on this page comes from those runs. The runner's settings in Step 3 are
those of the local lab's runner. Nothing was run on `applab` on vSphere (see [The lab's sites](CLOUD.md), "What was
tested").

---

## Step 1 — What runs on `applab`

![What runs on applab: the lab's runner, and the monitoring of every VM](../diagrams/ops-01-applab.svg)

Three kinds of things run on `applab`, and they do not live the same way:

| Kind | What | How long it lives | Who puts it there |
| --- | --- | --- | --- |
| **Services of Ubuntu** | `gitlab-runner`, Docker | always; they start with the VM | you, by hand ([The lab's sites, Step 5](CLOUD.md#step-5--the-labs-runner-the-vm-applab)) |
| **Jobs' containers** | the image of the job: `hashicorp/terraform:1.9` (Terraform and Ansible), `docker:29.9.3-cli`, `alpine:3.20`… | only while the job runs, then deleted | the runner, for each job |
| **Containers of the monitoring** | Prometheus, Blackbox, Alertmanager, Loki, Grafana (`compose/ops`) and the agent Alloy (`compose/agent`) | always; Docker restarts them (`restart: unless-stopped`) | the job `ops:apply`, with Ansible |

So on `applab`, `docker ps` shows six containers that never stop, plus one per job while a job runs. `which
terraform` and `which ansible` print nothing: those two exist only inside a job's container.

**Why monitoring at all?** A pipeline tells you whether a deployment *worked*. It does not tell you, at three in
the morning, that a disk is full, that a site stopped answering, or that last night's backup failed. Monitoring
watches all of it, all the time, and raises an **alert** when something stays wrong. It answers four questions:

| Question | Tool | Kept for |
| --- | --- | --- |
| "How busy is each VM?" — CPU, memory, disk | **Prometheus** (numbers, pushed by **Alloy**) | 30 days |
| "What did the containers print?" — logs | **Loki** (lines, pushed by **Alloy**) | 14 days |
| "Do the sites answer, like a visitor sees them?" | **Blackbox**, asked by Prometheus | (numbers in Prometheus) |
| "Is something wrong right now?" | **alert rules** in Prometheus, then **Alertmanager** | while it lasts |

**Grafana** shows the four on one page. It is the only one of these tools you open.

> **Cheatsheet — step 1**
> - 🖥️ **Always on `applab`:** `gitlab-runner`, Docker, and six containers: Prometheus, Blackbox, Alertmanager, Loki, Grafana, Alloy
> - ⏱️ **Only during a job:** the job's container (Terraform and Ansible live there)
> - 📊 **Numbers** → Prometheus · **logs** → Loki · **probes** → Blackbox · **alerts** → Alertmanager · **pages** → Grafana
> - ✅ **Remember:** the VMs push to `applab`; `applab` never reaches into them

---

## Step 2 — The fifteen words

| Word | Meaning | Example in the lab |
| --- | --- | --- |
| **runner** | a program that asks GitLab for jobs and runs them | `gitlab-runner` on `applab` |
| **executor** | how a runner runs a job: in a shell, or in a Docker container | `docker` |
| **tag** | a word on a job and on a runner: a job goes only to a runner with all its tags | `deploy-runner` |
| **job** | one box of a pipeline: an image and a `script:` | `infra:staging` |
| **metric** | a number with a name, measured again and again | `node_memory_MemAvailable_bytes` |
| **label** | a `name="value"` pair that says which thing a number is about | `host="app-demo"` |
| **time series** | one metric with one set of labels: a line on a graph | memory of `app-demo` |
| **scrape** / **push** | Prometheus fetches numbers itself / an agent sends them | the lab: the agents **push** (remote write) |
| **exporter** | a program that turns something into metrics | Alloy's `unix` exporter; Blackbox |
| **PromQL** | the query language of Prometheus | `100 * (1 - avail / size)` |
| **LogQL** | the query language of Loki | `{host="app-demo"} \|= "error"` |
| **alert rule** | a PromQL condition that must stay true for a while to raise an alert | `SiteDown`, `for: 2m` |
| **receiver** | where Alertmanager sends an alert: e-mail, chat… | `nobody`, in the lab |
| **data source** | a place Grafana reads from | Prometheus, Loki, Alertmanager |
| **dashboard** | a page of panels in Grafana | **App Lab: sites and VMs** |

> **Cheatsheet — step 2**
> - 🏃 **runner** + **executor** `docker` + **tags** decide where and how a job runs
> - 🔢 **metric** + **labels** = one **time series**; **PromQL** reads them
> - 📜 **logs** have labels too; **LogQL** reads them
> - 🚨 **alert rule** → Alertmanager → **receiver**; **Grafana** shows everything

---

## Step 3 — The GitLab runner: how a job becomes a container

GitLab never runs a job itself. It keeps a list of **pending jobs**; a **runner**, a program on another machine,
asks every few seconds "any job for my tags?", takes one, runs it, and sends back the log and the result.

![How the runner turns a job of GitLab into a container, and back](../diagrams/ops-02-job.svg)

**The registration, word by word.** You registered `applab`'s runner in
[The lab's sites, Step 8](CLOUD.md#step-8--fill-gitlab-and-register-the-labs-runner) with one command:

```bash
sudo gitlab-runner register --non-interactive --url https://gitlab.example.com --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present --limit 2
```

| Part | What it means |
| --- | --- |
| `--non-interactive` | ask nothing: everything is on the command line |
| `--url https://gitlab.example.com` | which GitLab to ask for jobs |
| `--token "$(cat secrets/runner_token)"` | the runner's password (`glrt-…`), made by `bootstrap.py`. It also brings the runner's **tags**, set in GitLab: `back-runner`, `front-runner`, `staging-runner`, `deploy-runner` |
| `--name applab-runner` | its name in GitLab's list of runners |
| `--executor docker` | each job runs in a **fresh container**, deleted afterwards |
| `--docker-image alpine:3.20` | the image of a job that names none (every job of the lab names its own) |
| `--docker-volumes /var/run/docker.sock:/var/run/docker.sock` | give each job **the Docker socket of `applab`**: the jobs can build images and start containers. Whoever holds that socket controls `applab` (Step 11) |
| `--docker-pull-policy if-not-present` | reuse an image already on `applab` instead of downloading it at every job |
| `--limit 2` | this runner takes at most two jobs at once |

**Its settings: `/etc/gitlab-runner/config.toml`.** `register` writes them. This is the file of the local lab's
runner, which has the same shape (the token is hidden; read yours with `sudo cat`):

```toml
concurrent = 2
check_interval = 0
shutdown_timeout = 0

[session_server]
  session_timeout = 1800

[[runners]]
  name = "applab-runner"
  url = "http://localhost:8929"
  id = 1
  token = "glrt-…"
  executor = "docker"
  [runners.docker]
    tls_verify = false
    image = "alpine:3.20"
    privileged = false
    volumes = ["/var/run/docker.sock:/var/run/docker.sock", "/cache"]
    pull_policy = ["if-not-present"]
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `concurrent = 2` | at most two jobs at once **for the whole program**. A new file says `1`: with `--limit 2` but `concurrent = 1`, `applab` still runs one job at a time. Set it to `2` by hand, then `sudo gitlab-runner restart` |
| 2 | `check_interval = 0` | how often to ask GitLab; `0` means the default, 3 seconds |
| 8 | `[[runners]]` | one runner entry; a program can hold several |
| 10 | `url = …` | GitLab's address (here the local lab's; on vSphere, `https://gitlab.example.com`) |
| 12 | `token = "glrt-…"` | the runner's password: **a secret**, keep the file readable by `root` only |
| 13 | `executor = "docker"` | the executor |
| 16 | `privileged = false` | the job's container gets no extra rights on the kernel. Keep it `false` |
| 17 | `volumes = [ …docker.sock…, "/cache" ]` | the socket, and a folder that survives between jobs |
| 18 | `pull_policy = ["if-not-present"]` | the pull policy |

**Tags send each job to the right runner.** In the lab's `.gitlab-ci.yml`, `infra:staging` says
`tags: [staging-runner]` and `<lab>:infra` says `tags: [deploy-runner]`: only `applab-runner` has those, so they run
on `applab`. The company runner of [GITLAB-VSPHERE](GITLAB-VSPHERE.md) has the tag `docker` and never gets a lab job.
A job whose tags no runner has stays `pending` forever.

**Commands, on `applab`.**

| Command | What it shows |
| --- | --- |
| `sudo gitlab-runner list` | the runners of `config.toml`, with their URL |
| `sudo gitlab-runner verify` | asks GitLab whether each runner's token is still valid |
| `sudo gitlab-runner status` · `sudo gitlab-runner restart` | is the service running · restart it after editing `config.toml` |
| `sudo journalctl -u gitlab-runner -f` | the runner's own log: which job it took, and errors |
| `docker ps` | the jobs' containers running now (`runner-…-project-…`) next to the monitoring |

In GitLab: 📍 **Admin › CI/CD › Runners** shows the runner online, its tags and its last contact; 📍 **deploy › Build
› Jobs** shows each job and, at the top of its log, `Running with gitlab-runner … on applab-runner`.

> **Cheatsheet — step 3**
> - 🏃 **Runner:** asks GitLab every 3 s; executor `docker`: one fresh container per job
> - 🏷️ **Tags:** a job goes only to a runner with all its tags; no such runner = `pending` forever
> - ⚙️ **`/etc/gitlab-runner/config.toml`:** `concurrent` (whole program) and `limit` (one runner); then `gitlab-runner restart`
> - 🔐 **Secrets:** the token in `config.toml`; the Docker socket lent to the jobs

---

## Step 4 — The monitoring, on your PC

You start the lab's own monitoring files, unchanged, on Docker Desktop. On **your PC**, in PowerShell, in the
folder `devops-lab`:

```powershell
mkdir $HOME\ops-lab
Copy-Item -Recurse repos\deploy-cloud\compose\ops, repos\deploy-cloud\compose\agent $HOME\ops-lab\
cd $HOME\ops-lab\ops
```

Give it its two settings. On `applab`, Ansible writes this file from `site.env` and the CI/CD variable
`GRAFANA_ADMIN_PASSWORD`; here you write it:

```powershell
Set-Content .env "GRAFANA_HOST=localhost:3000`nGRAFANA_ADMIN_PASSWORD=lab-only-password"
```

And the list of sites to probe. On `applab`, the job writes it from `site.env` and `clients/`; here, one site that
works and one whose certificate has expired:

```powershell
Set-Content prometheus\targets\sites.json '[{"targets": ["https://example.com", "https://expired.badssl.com"]}]'
```

Start it, and look:

```powershell
docker compose up -d
docker compose ps --format "table {{.Service}}\t{{.Status}}\t{{.Ports}}"
```

```text
SERVICE        STATUS          PORTS
alertmanager   Up 21 seconds   127.0.0.1:9093->9093/tcp
blackbox       Up 21 seconds   9115/tcp
grafana        Up 21 seconds   0.0.0.0:3000->3000/tcp, [::]:3000->3000/tcp
loki           Up 21 seconds   0.0.0.0:3100->3100/tcp, [::]:3100->3100/tcp
prometheus     Up 21 seconds   0.0.0.0:9090->9090/tcp, [::]:9090->9090/tcp
```

Each tool answers a "ready" question (use `curl.exe` in PowerShell, `curl` elsewhere):

```text
$ curl.exe -s localhost:9090/-/ready
Prometheus Server is Ready.
$ curl.exe -s localhost:9093/-/ready
OK
$ curl.exe -s localhost:3000/api/health
{
  "database": "ok",
  "version": "13.2.5",
  …
}
$ curl.exe -s localhost:3100/ready
Ingester not ready: waiting for 15s after being ready
```

Loki needs a few more seconds; ask again and it says `ready`.

**`compose/ops/compose.yml`, the parts shared by all five services.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–9 | comments | one line per tool, and which ports are published: 9090 and 3100 for the agents, 3000 for the gateway; Alertmanager only on `127.0.0.1` |
| 10 | `name: app-ops` | the Compose project: containers are named `app-ops-<service>-1` |
| 12–16 | `x-logging: &logging` … `max-size: "10m"`, `max-file: "3"` | a block written once (`&logging`) and reused by each service (`logging: *logging`): each container keeps at most 3 × 10 MB of its own log, so a chatty one never fills the disk |
| 21 | `restart: unless-stopped` | Docker restarts it after a crash or a reboot of `applab` |
| 33, 43, 57, 69, 90–91 | `./prometheus:/etc/prometheus:ro` … | each tool reads its configuration from the folder next to `compose.yml`, read-only (`:ro`) |
| 34, 58, 70, 92 · 99–103 | `prometheus-data:/prometheus` … `volumes:` | each tool keeps its data in a named volume: it survives `docker compose down` and a new image |
| 35 · 96–97 | `networks: [ops]` · `networks: ops:` | one private network; inside it the services reach each other by name: `prometheus:9090`, `blackbox:9115`, `loki:3100` |

> **Cheatsheet — step 4**
> - 📁 **Copy** `compose/ops` and `compose/agent`; write `ops/.env` and `prometheus/targets/sites.json`
> - ▶️ **`docker compose up -d`**, then `docker compose ps`
> - ✅ **Ready?** `:9090/-/ready` · `:9093/-/ready` · `:3000/api/health` · `:3100/ready`
> - 💾 **Data in named volumes**; logs of each container capped at 3 × 10 MB

---

## Step 5 — Prometheus: the numbers

Prometheus keeps **time series**: for each metric and each set of labels, a value every 30 seconds, for 30 days. It
gets them two ways: it **scrapes** a few itself, and it **receives** what the agents push.

**Its service, `compose/ops/compose.yml` lines 19–36.**

| Line | Code | What it means |
| --- | --- | --- |
| 20 | `image: prom/prometheus:v3.15.1` | a fixed version: a new one comes only with a commit |
| 23 | `--config.file=/etc/prometheus/prometheus.yml` | its configuration |
| 24–25 | `--storage.tsdb.path=/prometheus` · `--storage.tsdb.retention.time=30d` | where it keeps the numbers, and for how long |
| 27 | `--storage.tsdb.retention.size=${OPS_PROMETHEUS_MAX_SIZE:-5GB}` | and at most 5 GB: past it, the oldest numbers go first. `${X:-5GB}` = "X, or 5GB if X is not set" |
| 29 | `--web.enable-remote-write-receiver` | accept numbers **pushed** to `/api/v1/write`: this is how the agents send theirs |
| 31 | `"9090:9090"` | published: the agents of the other VMs reach it on the private network |

**Its configuration, `compose/ops/prometheus/prometheus.yml`.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–2 | comments | the VMs push their numbers: nothing to declare for them here |
| 3–5 | `global: scrape_interval: 30s` · `evaluation_interval: 30s` | fetch every 30 s; check the alert rules every 30 s |
| 7–10 | `alerting: alertmanagers: … targets: ["alertmanager:9093"]` | where to send the alerts that fire: Alertmanager, by its name on the network `ops` |
| 12–13 | `rule_files: - /etc/prometheus/rules/*.yml` | the alert rules (Step 9) |
| 15–18 | `scrape_configs: - job_name: prometheus … targets: ["127.0.0.1:9090"]` | the one thing it scrapes directly: itself, to watch its own health |
| 20–37 | `- job_name: sites …` | the HTTPS probes, through Blackbox (Step 8) |

**Ask it questions.** Open `http://localhost:9090` in your browser: **Query**, type an expression, **Execute**, then
the tab **Graph**. Or ask its API, as below. Each answer is one line per time series.

```text
$ curl.exe -s "localhost:9090/api/v1/query?query=up"
up{instance="127.0.0.1:9090", job="prometheus"}            1
up{instance="https://example.com", job="sites"}            1
up{instance="https://expired.badssl.com", job="sites"}     1
```

(Results shortened to one line each.) `up` is `1` when Prometheus could fetch a target. For the sites it means
"Blackbox answered", not "the site answered": that is `probe_success` (Step 8).

**PromQL in five lines.** The lab's dashboard and rules use these shapes:

| Expression | Reads as |
| --- | --- |
| `node_memory_MemAvailable_bytes` | the raw number, one series per VM |
| `node_memory_MemAvailable_bytes{host="app-demo"}` | only the series whose label `host` is `app-demo`; `=~` takes a pattern: `{fstype=~"ext4\|xfs"}` |
| `rate(node_cpu_seconds_total[5m])` | how fast a counter grew, per second, over the last 5 minutes |
| `avg by (host) ( … )` | average the series, keep one per `host` |
| `100 * (1 - avail / total) > 85` | arithmetic and a comparison: keep only the series above 85 |

> **Cheatsheet — step 5**
> - 🗄️ **Prometheus:** time series, every 30 s, kept 30 days or 5 GB
> - 📥 **`--web.enable-remote-write-receiver`:** the agents push to `:9090/api/v1/write`
> - 🔎 **Ask:** `http://<applab>:9090` › Query, or `/api/v1/query?query=…`
> - 🧮 **PromQL:** `{label="x"}` · `rate(x[5m])` · `avg by (host)` · `> 85`

---

## Step 6 — Alloy: the agent of every VM

Prometheus has nothing about the VMs yet. On every VM (staging, each lab, and `applab` itself), Ansible starts an
**agent**, Grafana **Alloy**, which reads the VM's numbers and its containers' logs and **pushes** them to `applab`.

![A VM's numbers: from its kernel to a Grafana panel](../diagrams/ops-03-numbers.svg)

**Start one on your PC.** In a second PowerShell, its settings: its name, and where `applab` is (here, your PC):

```powershell
cd $HOME\ops-lab\agent
Set-Content .env "AGENT_HOST=my-pc`nOPS_IP=127.0.0.1"
```

On Docker Desktop one line of the agent's file cannot work: Docker Desktop's root folder cannot be mounted with
`rslave` (`path / is mounted on / but it is not a shared or slave mount`). A second Compose file, read by itself
after `compose.yml`, replaces that line **on your PC only**. Create `compose.override.yml`:

```yaml
# Only for Docker Desktop on a PC: its root folder cannot be mounted "rslave". The lab's VMs never use this file.
services:
  alloy:
    volumes:
      - /:/host:ro
```

```powershell
docker compose up -d
```

Within a minute, your PC is a host of the monitoring:

```text
$ curl.exe -s "localhost:9090/api/v1/query" --data-urlencode "query=100 * (1 - node_memory_MemAvailable_bytes{job=\"node\"} / node_memory_MemTotal_bytes{job=\"node\"})"
{host="my-pc", instance="docker-desktop", job="node"}    14.2
```

`14.2` % of the memory of Docker Desktop's Linux is used, measured by the agent, pushed, kept, and computed by
Prometheus. (In the browser, paste the expression after `query=` in **Query**: no escaping needed there.)

**`compose/agent/compose.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–3 | comments | the agent pushes; nothing on a VM listens for `applab` |
| 4 | `name: app-agent` | its own Compose project: `app-agent-alloy-1` |
| 8 | `image: grafana/alloy:v1.21.3` | Grafana Alloy, a fixed version |
| 10 | `command: ["run", …, "--server.http.listen-addr=127.0.0.1:12345", "/etc/alloy/config.alloy"]` | run this configuration; its own small web page listens on the VM itself only |
| 12–14 | `AGENT_HOST`, `PROMETHEUS_URL: http://${OPS_IP}:9090/api/v1/write`, `LOKI_URL: http://${OPS_IP}:3100/loki/api/v1/push` | its name, and the two addresses on `applab` it pushes to. `${X:?…}` stops Compose if `X` is missing |
| 16–17 | `network_mode: host` · `pid: host` | see the VM's own network and processes, not a container's |
| 21 | `/:/host:ro,rslave` | the whole disk of the VM, read-only: the agent measures the VM, not itself |
| 22 | `/var/run/docker.sock:/var/run/docker.sock:ro` | read the list of containers and their logs |
| 24 | `/var/lib/app-metrics:/var/lib/app-metrics:ro` | the folder where the backup script leaves its two numbers (Step 9) |

**`compose/agent/config.alloy`, line by line.** Alloy's language is made of **components**: a block
`type "name" { … }` that reads, transforms or sends, and passes its output on with `forward_to`.

| Line | Code | What it means |
| --- | --- | --- |
| 5–14 | `prometheus.exporter.unix "vm" { procfs_path = "/host/proc" … textfile { directory = "/var/lib/app-metrics" } }` | measure the VM: CPU, memory, disk, network (the same numbers as Prometheus' `node_exporter`), and read the `*.prom` files of that folder |
| 16–20 | `prometheus.scrape "vm" { targets = …exporter.unix.vm.targets scrape_interval = "30s" forward_to = [prometheus.relabel.vm.receiver] }` | read those numbers every 30 s and pass them on |
| 23–30 | `prometheus.relabel "vm" { rule { target_label = "job" replacement = "node" } }` | set the label `job="node"` on every number: the rules and the dashboard look for it |
| 33–35 | `discovery.docker "containers" { host = "unix:///var/run/docker.sock" }` | list the containers of the VM |
| 38–46 | `discovery.relabel "containers" { rule { source_labels = ["__meta_docker_container_name"] regex = "/(.*)" target_label = "container" } }` | Docker names a container `/app-staging-front-1`; keep it without the slash, as the label `container` |
| 49–54 | `loki.source.docker "containers" { … labels = {host = sys.env("AGENT_HOST")} forward_to = [loki.write.ops.receiver] }` | read each container's log, add the label `host`, pass it on |
| 57–63 | `prometheus.remote_write "ops" { external_labels = {host = sys.env("AGENT_HOST")} endpoint { url = sys.env("PROMETHEUS_URL") } }` | push the numbers to `applab`, each with the label `host` |
| 65–69 | `loki.write "ops" { endpoint { url = sys.env("LOKI_URL") } }` | push the logs to `applab` |

**Why push, not scrape?** If Prometheus scraped, `applab` would need a door into every VM. With push, the VMs need
only a way out to `applab`'s ports 9090 and 3100, and a new VM appears by itself, under its `AGENT_HOST`. The price:
a VM that is off sends nothing, so there is no `up == 0` for it. The rule `HostSilent` (Step 9) handles that.

> **Cheatsheet — step 6**
> - 📡 **Alloy, on every VM:** numbers (`prometheus.exporter.unix`) and logs (`loki.source.docker`), pushed to `applab`
> - 🏷️ **Labels:** `host` = `AGENT_HOST`; `job="node"`; `container` without its slash
> - 🔌 **Pushes to** `http://OPS_IP:9090/api/v1/write` and `http://OPS_IP:3100/loki/api/v1/push`
> - 🪟 **Docker Desktop only:** `compose.override.yml` with `- /:/host:ro`

---

## Step 7 — Loki: the logs

Loki keeps the lines the containers print, with labels, for 14 days. It indexes **only the labels**, not the words of
the lines: it is cheap, and you always start a search by naming a `host` or a `container`.

![A container's logs: from what it prints to Grafana](../diagrams/ops-04-logs.svg)

**Which labels arrived:**

```text
$ curl.exe -s localhost:3100/loki/api/v1/label/host/values
{"status":"success","data":["my-pc"]}
$ curl.exe -s localhost:3100/loki/api/v1/label/container/values
{"status":"success","data":["app-agent-alloy-1","app-ops-alertmanager-1","app-ops-blackbox-1","app-ops-grafana-1","app-ops-loki-1","app-ops-prometheus-1"]}
```

**LogQL in four lines.** In Grafana (Step 10), 📍 **Explore**, data source **Loki**, mode **Code**:

| Query | Reads as |
| --- | --- |
| `{host="app-demo"}` | every line of every container of `app-demo` |
| `{host="app-demo", container="app-prod-demo-back-1"}` | one container |
| `{host="app-demo"} \|= "error"` | only the lines that contain `error` (`!=` for "without") |
| `{host=~"app-.*"} \|~ "(?i)fatal\|panic"` | a pattern on the label, a pattern on the line |

**`compose/ops/loki/loki.yml`, the lines that matter.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–2 | `auth_enabled: false` | one tenant, no login: Loki is reached only on the private network |
| 4–8 | `http_listen_port: 3100` · `grpc_listen_address: 127.0.0.1` · `log_level: warn` | the port the agents push to; the internal port stays closed |
| 10–20 | `common: … replication_factor: 1 … storage: filesystem: …` | one process, one copy, kept on `applab`'s disk (the volume `loki-data`) |
| 22–30 | `schema_config: … from: "2026-11-01" store: tsdb schema: v13 … period: 24h` | how the index is written: one index file per day |
| 32–35 | `retention_period: 336h` · `reject_old_samples_max_age: 168h` | keep 14 days; refuse lines older than 7 days |
| 37–41 | `compactor: … retention_enabled: true` | the part that really deletes what is older than 14 days |
| 43–44 | `analytics: reporting_enabled: false` | send nothing to Grafana Labs |

> **Cheatsheet — step 7**
> - 📜 **Loki:** lines + labels, 14 days, on `applab`'s disk
> - 🏷️ **Start with labels:** `{host="…", container="…"}`, then filter: `|= "error"`
> - 🔎 **Where:** Grafana › Explore › Loki
> - 🧹 **Retention** only works with `compactor.retention_enabled: true`

---

## Step 8 — Blackbox: the HTTPS probes of the sites

Numbers from inside a VM say nothing about what a visitor sees: the gateway, the DNS name and the certificate are on
the way. **Blackbox** visits each site over HTTPS, like a browser, once a minute, and turns the visit into numbers.

![The HTTPS probes: Prometheus asks blackbox to visit each site](../diagrams/ops-05-probes.svg)

**What it found on your PC:**

```text
$ curl.exe -s "localhost:9090/api/v1/query?query=probe_success"
{instance="https://example.com", job="sites"}             1
{instance="https://expired.badssl.com", job="sites"}      0
$ curl.exe -s "localhost:9090/api/v1/query" --data-urlencode "query=(probe_ssl_earliest_cert_expiry{job=\"sites\"} - time()) / 86400"
{instance="https://example.com", job="sites"}             82.3
```

The good site: `1`, and 82 days before its certificate expires. The broken one: `0`, because its certificate has
expired; and no expiry date, because the visit stopped at the certificate.

**`compose/ops/blackbox/blackbox.yml`.**

| Line | Code | What it means |
| --- | --- | --- |
| 2–4 | `modules: https_2xx: prober: http` | a way of probing, named `https_2xx`, that makes an HTTP request |
| 5 | `timeout: 10s` | a site that takes longer has failed |
| 7–8 | `preferred_ip_protocol: ip4` · `ip_protocol_fallback: false` | IPv4 only |
| 9 | `fail_if_not_ssl: true` | an answer over plain HTTP is a failure |
| 10 | `follow_redirects: true` | follow a redirect, as a browser does |
| 11 | `valid_status_codes: []` | empty means "any 2xx" |

**How Prometheus asks it: `prometheus.yml` lines 20–37.** This is the hardest part of the lab's files; read it slowly.

| Line | Code | What it means |
| --- | --- | --- |
| 23 | `- job_name: sites` | the label `job="sites"` of every probe |
| 24 | `metrics_path: /probe` | Prometheus asks Blackbox's `/probe`, not `/metrics` |
| 25 | `scrape_interval: 60s` | once a minute per site |
| 26–27 | `params: module: [https_2xx]` | adds `?module=https_2xx` to the request |
| 28–29 | `file_sd_configs: - files: [/etc/prometheus/targets/sites.json]` | the list of sites is a file. Prometheus reads it again by itself when it changes |
| 32–33 | `source_labels: [__address__]` → `target_label: __param_target` | the site's address (`https://example.com`) becomes the parameter `?target=…` |
| 34–35 | `source_labels: [__param_target]` → `target_label: instance` | and the label `instance` of the results, so you see the site's name, not Blackbox's |
| 36–37 | `target_label: __address__` · `replacement: blackbox:9115` | the request itself goes to Blackbox. Result: `GET http://blackbox:9115/probe?module=https_2xx&target=https://example.com` |

**The list of sites.** `compose/ops/prometheus/targets/sites.json` is `[]` in git. The job `ops:apply` writes it
from `site.env` (`STAGING_HOST`) and from every `clients/<lab>/instance.yml` (`host`) before it copies the folder to
`applab` (Step 12). So a new lab is probed after the next `ops:apply`, with no list to keep by hand.

> **Cheatsheet — step 8**
> - 🌍 **Blackbox:** an HTTPS visit per site per minute, from `applab`, through pfSense
> - ✅ **`probe_success`** 1 = 2xx with a valid certificate · **`probe_ssl_earliest_cert_expiry`** = when it expires
> - 🔀 **relabel:** the site → `?target=`, and → label `instance`; the request → `blackbox:9115`
> - 📝 **`sites.json`:** written by `ops:apply` from `site.env` and `clients/`

---

## Step 9 — Alert rules and Alertmanager

An **alert rule** is a PromQL expression with a duration. Prometheus checks it every 30 s; when it has been true for
the whole duration, the alert **fires** and goes to **Alertmanager**.

![The life of an alert: from a rule to a message](../diagrams/ops-06-alert.svg)

**Raise two alerts on your PC.** The site with the expired certificate is already failing. For the second, pretend
last night's backup failed. On a VM, `scripts/db-backup.sh` writes two numbers into `/var/lib/app-metrics/` after
each run; the agent reads that folder. In PowerShell, write a failed run there (inside Docker Desktop's Linux):

```powershell
'app_db_backup_last_run_success{kind="daily"} 0' | docker run --rm -i -v /var/lib/app-metrics:/m alpine:3.20 sh -c 'tr -d ''\r'' > /m/db_backup_daily.prom'
```

`tr -d '\r'` removes the Windows line ending, which Prometheus' file format refuses. Wait about seven minutes, then
ask Prometheus, and Alertmanager:

```text
$ curl.exe -s localhost:9090/api/v1/alerts
firing   BackupFailed   critical  my-pc: the last nightly backup of the database failed
firing   SiteDown       critical  https://expired.badssl.com has not answered for 2 minutes
$ curl.exe -s localhost:9093/api/v2/alerts
active   BackupFailed   my-pc                        receivers: nobody
active   SiteDown       https://expired.badssl.com   receivers: nobody
```

(Each answer is JSON; shown here as the state, the name, the severity or the machine, and the summary or the
receiver.) In Grafana, 📍 **Alerting › Alert rules** lists the seven rules under the data source **Prometheus**
(data source-managed rules), these two as **Firing**. Before they fired, both were
**Pending** for their `for:`.

**The rules, `compose/ops/prometheus/rules/*.yml`.** Every rule has the same shape:

```yaml
groups:
  - name: sites
    rules:
      - alert: SiteDown                         # its name
        expr: probe_success{job="sites"} == 0   # PromQL: a result = a problem
        for: 2m                                 # true for 2 minutes before it fires
        labels:
          severity: critical                    # a label added to the alert
        annotations:
          summary: "{{ $labels.instance }} has not answered for 2 minutes"
          description: "The HTTPS probe fails: …"
```

| Alert (file) | Expression, in words | `for` | Severity |
| --- | --- | --- | --- |
| `SiteDown` (`sites.yml`) | `probe_success == 0`: the visit failed | 2m | critical |
| `CertificateExpiresSoon` (`sites.yml`) | `(cert expiry − now) / 86400 < 14`: fewer than 14 days | 1h | warning |
| `HostSilent` (`hosts.yml`) | a `host` seen in the last 24 h `unless` seen now: the agent stopped sending. A second `unless` leaves out a VM [the autoscaler](AUTOSCALE-VMS.md) removed | 3m | critical |
| `DiskAlmostFull` (`hosts.yml`) | more than 85 % of an `ext4` or `xfs` disk used | 10m | warning |
| `MemoryAlmostFull` (`hosts.yml`) | more than 90 % of the memory used | 10m | warning |
| `BackupFailed` (`backups.yml`) | `app_db_backup_last_run_success{kind="daily"} == 0` | 5m | critical |
| `BackupTooOld` (`backups.yml`) | `time() − last run > 129600`: no nightly backup for 36 h | 10m | warning |

`{{ $labels.host }}` and `{{ printf "%.0f" $value }}` in a summary are filled with the alert's labels and value:
`app-demo: / is 91 % full`. `HostSilent` is the answer to pushing (Step 6): `max_over_time(…[24h])` remembers the
hosts of the last day, and `unless` keeps those with nothing now.

**Alertmanager, `compose/ops/alertmanager/alertmanager.yml`.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–3 | comments | it sends the alerts nowhere yet; a receiver's password or address is a secret, kept on `applab`, not in git |
| 4–5 | `route: receiver: nobody` | every alert goes to the receiver `nobody` |
| 6 | `group_by: [alertname, host, instance]` | one message per alert name and per machine or site, not one per series |
| 7 | `group_wait: 30s` | wait 30 s before the first message: alerts born together leave together |
| 8 | `group_interval: 5m` | a group that changes is sent again at most every 5 minutes |
| 9 | `repeat_interval: 12h` | an alert that lasts is repeated every 12 hours |
| 11–12 | `receivers: - name: nobody` | a receiver with no address: nothing is sent |

**To be told, add a receiver.** For e-mail, `nobody` becomes a receiver with an `email_configs:` block (`to:`,
`from:`, `smarthost:`, `auth_password_file:` pointing at a file on `applab`), and `route.receiver` names it. The
[Alertmanager documentation](https://prometheus.io/docs/alerting/latest/configuration/) lists e-mail, Slack, Teams,
webhooks and others. Alertmanager is published on `127.0.0.1` only: from your PC,
`ssh -L 9093:127.0.0.1:9093 applab`, then open `http://localhost:9093`.

**Put the backup back.** Write a successful run, and the alert resolves:

```powershell
'app_db_backup_last_run_success{kind="daily"} 1' | docker run --rm -i -v /var/lib/app-metrics:/m alpine:3.20 sh -c 'tr -d ''\r'' > /m/db_backup_daily.prom'
```

> **Cheatsheet — step 9**
> - 🚨 **Rule:** `expr` (a result = a problem) + `for` + `labels.severity` + `annotations.summary`
> - ⏳ **States:** inactive → pending (true, waiting `for`) → firing → Alertmanager
> - 📨 **Alertmanager:** `group_by`, `group_wait 30s`, `repeat_interval 12h`; receiver `nobody` sends nothing
> - 🔐 **A receiver's password:** a file on `applab`, never in git

---

## Step 10 — Grafana: the page you open

Open `http://localhost:3000`. User `admin`, password `lab-only-password` (on `applab`: `https://grafana.example.com`
and the CI/CD variable `GRAFANA_ADMIN_PASSWORD`). 📍 **Dashboards › App Lab › App Lab: sites and VMs**.

Nobody clicked anything to get there: the data sources and the dashboard are **provisioned**, created by Grafana at
start from files. Ask its API:

```text
$ curl.exe -s -u admin:lab-only-password localhost:3000/api/datasources
Alertmanager   alertmanager   http://alertmanager:9093
Loki           loki           http://loki:3100
Prometheus     prometheus     http://prometheus:9090
$ curl.exe -s -u admin:lab-only-password "localhost:3000/api/search?type=dash-db"
App Lab / App Lab: sites and VMs   /d/app-lab-overview/app-lab3a-sites-and-vms
```

(Shortened to the name, the type and the address of each.)

**Its service, `compose/ops/compose.yml` lines 74–94.**

| Line | Code | What it means |
| --- | --- | --- |
| 75 | `image: grafana/grafana:13.2.5` | a fixed version |
| 78–79 | `GF_SERVER_DOMAIN`, `GF_SERVER_ROOT_URL: https://${GRAFANA_HOST}/` | its public address, so its links point at the gateway |
| 80–81 | `GF_SECURITY_ADMIN_USER: admin` · `GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_ADMIN_PASSWORD:?…}` | the first user; no password, no start |
| 82 | `GF_SECURITY_COOKIE_SECURE: "true"` | the login cookie travels over HTTPS only |
| 83–84 | `GF_USERS_ALLOW_SIGN_UP: "false"` · `GF_AUTH_ANONYMOUS_ENABLED: "false"` | nobody creates an account; nobody sees anything without logging in |
| 85–86 | `GF_ANALYTICS_…: "false"` | send nothing to Grafana Labs |
| 88 | `"3000:3000"` | published: pfSense sends `grafana.example.com` here |
| 90–91 | `./grafana/provisioning:…:ro` · `./grafana/dashboards:…:ro` | the provisioning files and the dashboard |

**`provisioning/datasources/datasources.yml`.** Three data sources, each with a fixed `uid` (`prometheus`, `loki`,
`alertmanager`) that the dashboard names; `url: http://prometheus:9090` is the address on the network `ops`;
`access: proxy` means Grafana's server asks, not your browser; `editable: false` locks them.

**`provisioning/dashboards/dashboards.yml`.** One provider, `app-lab`: every dashboard file of
`/etc/grafana/dashboards` goes into the folder **App Lab**; `disableDeletion: true` and `allowUiUpdates: false` mean
the file in git is the truth: a change made in the browser cannot be saved. To change the dashboard, export its JSON
(📍 **⋮ › Export › Export as JSON**), replace `grafana/dashboards/app-lab.json` in git, run `ops:apply`.

**The dashboard `app-lab.json`: seven panels.**

| Panel | Type | Query |
| --- | --- | --- |
| Sites: do they answer over HTTPS? | stat | `probe_success{job="sites"}` |
| Certificates: days left | stat | `(probe_ssl_earliest_cert_expiry{job="sites"} - time()) / 86400` |
| CPU used, per VM | time series | `100 * (1 - avg by (host) (rate(node_cpu_seconds_total{job="node", mode="idle"}[5m])))` |
| Memory used, per VM | time series | `100 * (1 - node_memory_MemAvailable_bytes{job="node"} / node_memory_MemTotal_bytes{job="node"})` |
| Disk used, per VM (/) | time series | the same with `node_filesystem_*{mountpoint="/"}` |
| Last nightly backup of each database | stat | `app_db_backup_last_run_success{kind="daily"}` |
| Logs of the containers | logs | `{host=~".+"}` (Loki) |

On your PC, the panel **Disk used** stays empty: Docker Desktop's root is not a disk the agent can name `/`. On a VM
it shows one line per host.

> **Cheatsheet — step 10**
> - 📊 **Grafana:** `https://grafana.example.com`, user `admin`, password `GRAFANA_ADMIN_PASSWORD`
> - 🧩 **Provisioned:** data sources and dashboard come from files; a change in the browser cannot be saved
> - ✏️ **Change a dashboard:** Export as JSON → replace the file in git → `ops:apply`
> - 🔒 **No sign-up, no anonymous access, secure cookie**

---

## Step 11 — The doors of `applab`, and what to protect

![The doors of applab: who reaches which port](../diagrams/ops-07-ports.svg)

| Door | Who comes in | Why it is safe |
| --- | --- | --- |
| `9090` Prometheus, `3100` Loki | the agents of the VMs, on the private network | pfSense does not forward these ports from the Internet; nothing outside `10.10.0.0/24` reaches them |
| `3000` Grafana | pfSense, for `https://grafana.example.com` | a login, no sign-up; pfSense lets in your office's address only ([The lab's sites, Step 10](CLOUD.md#step-10--pfsense-becomes-the-gateway-haproxy-and-a-certificate)) |
| `127.0.0.1:9093` Alertmanager | you, through an SSH tunnel | bound to `applab` itself |
| `9115` Blackbox | nobody: not published | only Prometheus, on the network `ops` |
| SSH | you (`admin`, by your key) and the jobs (`deploy`) | keys only, no password |
| **the Docker socket** | **every job** | **not safe by itself**: whoever holds it can start a container with `applab`'s whole disk mounted. That is why `applab` holds no site and no data of a site, and why only the lab's projects may use this runner |

**Two rules that follow.** Never register `applab`'s runner for other projects, or as a shared runner for the whole
GitLab: any project's pipeline would control `applab`. And keep `/etc/gitlab-runner/config.toml` (the token) and
`/opt/ops/.env` (Grafana's password) readable by `root` only; Ansible already writes the second with mode `0640`.

> **Cheatsheet — step 11**
> - 🔓 **Private network only:** 9090, 3100 · **through pfSense:** 3000 · **SSH tunnel:** 9093 · **closed:** 9115
> - ⚠️ **Docker socket = root on `applab`:** no site on it, the lab's projects only
> - 🔐 **Secrets on `applab`:** `config.toml` (runner token), `/opt/ops/.env` (Grafana)

---

## Step 12 — How the job `ops:apply` installs it all

On `applab` nobody types `docker compose up`. The manual job `ops:apply` does it, and does it again after any change
of `compose/ops` or `compose/agent`.

**The job, `.gitlab-ci.yml`.**

| Code | What it means |
| --- | --- |
| `ops:apply:` · `extends: .machines` | the image `hashicorp/terraform:1.9` plus Ansible, SSH, `curl`, `jq` |
| `tags: [deploy-runner]` | it runs on `applab` |
| `when: manual` · `allow_failure: true` | a button (▶) on pipelines of `main`; not clicking it blocks nothing |
| `needs: []` | it does not wait for the other jobs |
| `resource_group: ops` | two runs never overlap |
| `script: - sh scripts/ops-apply.sh` | the work |

**`scripts/ops-apply.sh`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 10 | `: "${GRAFANA_ADMIN_PASSWORD:?…}"` | stop at once without Grafana's password |
| 12–21 | `printf '[{"targets": ["https://%s"' "$STAGING_HOST"` · `for lab in $(labs) … printf ', "https://%s"' …` · `> compose/ops/prometheus/targets/sites.json` | write the list of sites: staging first, then each lab's `host`; print it in the log |
| 24 | `export GRAFANA_ADMIN_PASSWORD` | the password reaches Ansible through the environment |
| 25 | `ansible_setup app-ops "$OPS_IP"` | a one-line inventory: `app-ops ansible_host=10.10.0.10 …`. The job, in a container **on `applab`**, logs in to `applab` itself |
| 26 | `ansible-playbook -i inventory.ini ansible/ops.yml -e "ops_ip=$OPS_IP" -e "grafana_host=$GRAFANA_HOST"` | the playbook |

`ansible/ops.yml` checks Docker Compose, copies `compose/ops` to `/opt/ops`, writes `/opt/ops/.env`, runs
`docker compose up -d --remove-orphans`, asks Prometheus to read its files again when they changed
(`docker compose kill -s HUP prometheus`), starts `applab`'s own agent (named `app-ops`), and waits until Prometheus
and Grafana answer. [Ansible for beginners, Step 12](ANSIBLE.md#step-12--the-labs-deployeryml-and-opsyml-line-by-line)
reads it line by line. (Its comment names a `scripts/ops-render.sh`; that file does not exist: `ops-apply.sh` writes
the list itself, lines 12–21.)

**What the other VMs get.** The agent of `app-staging` and of each lab is started by `socle.yml`
(`tasks/agent.yml`), in the jobs `infra:staging` and `<lab>:socle`, with `ops_ip=10.10.0.10`. A new VM appears in
Grafana by itself, under its name.

> **Cheatsheet — step 12**
> - ▶️ **`ops:apply`:** manual, on `applab`, `resource_group: ops`
> - 📝 **`ops-apply.sh`:** writes `sites.json`, then `ansible/ops.yml` over SSH to `applab` itself
> - 🔁 **After a change** of `compose/ops`: run `ops:apply` again; Prometheus reloads by itself
> - 📡 **The other VMs' agents:** `socle.yml`, in `infra:staging` and `<lab>:socle`

---

## Step 13 — `applab`, day to day

All commands **on `applab`** (`ssh applab`).

| You want to… | Command |
| --- | --- |
| see everything that runs | `docker ps --format "table {{.Names}}\t{{.Status}}"` |
| see the monitoring only | `cd /opt/ops && docker compose ps` |
| read a tool's log | `cd /opt/ops && docker compose logs --tail 50 prometheus` |
| restart one tool | `cd /opt/ops && docker compose restart grafana` |
| check the agent of `applab` | `cd /opt/app-agent && docker compose logs --tail 20` |
| see the runner | `sudo gitlab-runner list` · `sudo gitlab-runner verify` |
| follow the runner | `sudo journalctl -u gitlab-runner -f` |
| see the space used | `df -h /` · `docker system df` |
| free old images of the jobs | `docker image prune -af --filter "until=168h"` |
| reach Alertmanager | from the PC: `ssh -L 9093:127.0.0.1:9093 applab`, then `http://localhost:9093` |
| reach Prometheus' page | from the PC: `ssh -L 9090:127.0.0.1:9090 applab`, then `http://localhost:9090` |

**What can fill `applab`'s disk** (80 GB): the images the jobs pull (prune them weekly), Prometheus (5 GB at most),
Loki (14 days of logs), and the containers' own logs (3 × 10 MB each). The alert `DiskAlmostFull` watches `applab`
too, as `app-ops`.

> **Cheatsheet — step 13**
> - 🐳 **Look:** `docker ps` · `/opt/ops`: `docker compose ps`, `logs`, `restart`
> - 🏃 **Runner:** `gitlab-runner list`, `verify`; `journalctl -u gitlab-runner -f`
> - 🧹 **Disk:** `docker system df`; `docker image prune -af --filter "until=168h"`
> - 🚇 **Tunnels:** `ssh -L 9093:127.0.0.1:9093 applab` (Alertmanager), `-L 9090:…` (Prometheus)

---

## Step 14 — Mistakes every beginner makes

| What you see | Why | What to do |
| --- | --- | --- |
| A job stays `pending` | no online runner has all the job's tags | 📍 Admin › CI/CD › Runners: is `applab-runner` online, with that tag? `sudo gitlab-runner verify` |
| Jobs run one at a time although `--limit 2` | `concurrent = 1` in `config.toml` | set `concurrent = 2`, then `sudo gitlab-runner restart` |
| `Cannot connect to the Docker daemon` in a job | the socket is not mounted, or Docker stopped on `applab` | the `volumes` line of `config.toml`; `sudo systemctl status docker` |
| `path / is mounted on / but it is not a shared or slave mount` | the agent on Docker Desktop | `compose.override.yml` of Step 6 (PC only) |
| A VM is missing in Grafana | its agent does not push: stopped, wrong `OPS_IP`, or 9090/3100 not reachable | on the VM: `cd /opt/app-agent && docker compose logs`; `curl -s http://10.10.0.10:9090/-/ready` |
| `Ingester not ready` from Loki | Loki just started | wait 15 seconds |
| `GRAFANA_ADMIN_PASSWORD required` | `.env` missing or without the password | on `applab`, run `ops:apply`; on your PC, Step 4 |
| A probe fails for a site that opens in your browser | `applab` reaches the site through pfSense: a route, a DNS name or the certificate seen from inside | `curl -v https://demo.example.com` on `applab` |
| `SiteDown` for a site that answers on HTTP only | `fail_if_not_ssl: true` | the site must answer over HTTPS |
| A new lab is not probed | `sites.json` was written before the lab existed | run `ops:apply` |
| A change in a dashboard cannot be saved | provisioned dashboard (`allowUiUpdates: false`) | Export as JSON, put it in git, `ops:apply` |
| No message when an alert fires | the receiver is `nobody` | add a receiver (Step 9) |
| `BackupTooOld` on a VM that was off at night | no backup ran: the timer catches up at the next start (`Persistent=true`) | check the next morning, or run `db-backup.sh daily` |

> **Cheatsheet — step 14**
> - 🏷️ **`pending`:** tags · **one job at a time:** `concurrent`
> - 📡 **Missing VM:** the agent's log, then `curl http://10.10.0.10:9090/-/ready` from that VM
> - 🌍 **Probe fails:** test the site from `applab` itself
> - 🔕 **No message:** the receiver is `nobody`

---

## Step 15 — Everything on one page

![What runs on applab: the lab's runner, and the monitoring of every VM](../diagrams/ops-01-applab.svg)

| Tool | Port | Files in `compose/` | Look at it |
| --- | --- | --- | --- |
| gitlab-runner | — | `/etc/gitlab-runner/config.toml` (not in git) | `sudo gitlab-runner list`, 📍 Admin › CI/CD › Runners |
| Prometheus | 9090 | `ops/prometheus/prometheus.yml`, `rules/*.yml`, `targets/sites.json` | Query page, `/api/v1/query` |
| Blackbox | 9115 (internal) | `ops/blackbox/blackbox.yml` | `probe_success` |
| Alertmanager | 127.0.0.1:9093 | `ops/alertmanager/alertmanager.yml` | SSH tunnel; Grafana › Alerting |
| Loki | 3100 | `ops/loki/loki.yml` | Grafana › Explore › Loki |
| Grafana | 3000 | `ops/grafana/provisioning/`, `ops/grafana/dashboards/app-lab.json` | `https://grafana.example.com` |
| Alloy | — | `agent/compose.yml`, `agent/config.alloy` | `docker compose logs` in `/opt/app-agent` |

Every command, query and file of this page, on two printable pages: the **[applab cheatsheet](APPLAB-CHEATSHEET.md)**
([中文](APPLAB-CHEATSHEET.zh.md)).

**Clean up the exercise.** Stop and delete the containers and their volumes, the fake backup file, and the folder:

```powershell
cd $HOME\ops-lab\agent; docker compose down -v
cd $HOME\ops-lab\ops; docker compose down -v
docker run --rm -v /var/lib/app-metrics:/m alpine:3.20 rm -f /m/db_backup_daily.prom
cd $HOME; Remove-Item -Recurse -Force $HOME\ops-lab
```

**Where to go next.** [Terraform for beginners](TERRAFORM.md) and [Ansible for beginners](ANSIBLE.md) explain what
the runner's jobs do; [The lab's sites on vSphere](CLOUD.md), Steps 5, 8 and 13, builds `applab` for real. The
official guides: [GitLab Runner](https://docs.gitlab.com/runner/), [Prometheus](https://prometheus.io/docs/introduction/overview/),
[Grafana Alloy](https://grafana.com/docs/alloy/latest/), [Loki](https://grafana.com/docs/loki/latest/),
[Grafana](https://grafana.com/docs/grafana/latest/).
