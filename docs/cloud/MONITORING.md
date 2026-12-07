# Monitoring for beginners: Prometheus, Blackbox, Alertmanager, Loki, Grafana, Alloy

**English** · [中文](MONITORING.zh.md) · Cheatsheet: [MONITORING-CHEATSHEET.md](MONITORING-CHEATSHEET.md) · The lab's own monitoring: [The VM `applab` for beginners](APPLAB.md) · Also: [VMware vSphere for beginners](VSPHERE.md) · Back to [The lab's sites on vSphere](CLOUD.md)

A site that nobody watches breaks in silence: the first to know is a customer. **Monitoring** is the set of tools that
watch for you: they keep the numbers of each machine, the logs of each program, visit each site every few seconds,
and tell someone when something goes wrong. This page explains the six tools the lab uses for that, from zero, for
someone who has never used any of them. You build a small monitoring of your own on your PC, file by file, and watch
it work: numbers, logs, a site probed, an alert raised, silenced and resolved.

You need **Docker Desktop** and an editor, nothing else: no VM, no account, no lab. When you know the six tools,
[The VM `applab` for beginners](APPLAB.md) shows the lab's real monitoring, which is the same six tools at a larger
scale.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | the four questions monitoring answers | read |
| 2 | the six tools, and who does what | read |
| 3 | a number in Prometheus: metric, labels, time series | read a `/metrics` page |
| 4 | pull or push: how the numbers reach Prometheus | read |
| 5 | a small monitoring on your PC | write six files, start it |
| 6 | Prometheus and PromQL | ask it questions |
| 7 | Blackbox: is the site up? | probe a good site and a missing one |
| 8 | Alloy: the agent | see your machine's numbers arrive |
| 9 | Loki and LogQL: the logs | find why a probe failed |
| 10 | alert rules and Alertmanager | raise an alert, silence it, resolve it |
| 11 | Grafana: one page for everything | log in, explore, build a panel |
| 12 | what to watch, and what to alert on | read |
| 13 | how the lab uses all of this | read |
| 14 | the mistakes every beginner makes | keep it for later |
| 15 | everything on one page | the [cheatsheet](MONITORING-CHEATSHEET.md) |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says
at its bottom what its colours mean. Tables named **Line** point at the line numbers your editor shows. Each step ends
with a **cheatsheet** box; Step 15 and the [cheatsheet page](MONITORING-CHEATSHEET.md) gather them.

**What was tested.** Steps 5 to 11 were run for real on a Windows PC with Docker Desktop, with the files exactly as
written on this page, and the same image versions as the lab: every output shown comes from those runs. Your times,
IDs and numbers will differ.

---

## Step 1 — What monitoring answers

Monitoring answers four questions, each with its own kind of data:

| Question | Data | Example | Tool |
| --- | --- | --- | --- |
| **Is it up?** | a **probe**: visit the site as a customer would | `https://demo.example.com` answered `200` in 0.07 s | Blackbox |
| **Is it healthy?** | **numbers**, measured again and again | memory 14 % used; disk 62 % full | Prometheus |
| **What happened?** | **logs**: the lines a program prints | `level=ERROR msg="Probe failed"` | Loki |
| **Who must know?** | **alerts**: a rule that stays true too long | `SiteDown` for 1 minute → a message | Alertmanager |

Numbers say **that** something is wrong; logs say **why**. A probe says what the customer sees, whatever the cause.
An alert means nobody has to stare at a screen: the monitoring watches, and calls a person only when needed.

One more tool, **Grafana**, shows all of it on one web page, and one more, **Alloy**, is the **agent**: a small program
on each machine that reads its numbers and logs and sends them on.

> **Cheatsheet — step 1**
> - ❓ **Up?** probes · **Healthy?** numbers · **What happened?** logs · **Who must know?** alerts
> - 🔢 numbers say **that**, 📜 logs say **why**, 🌐 probes say **what the customer sees**

---

## Step 2 — The six tools, and who does what

![The six tools: who reads what, who keeps what, who shows it](../diagrams/mon-01-stack.svg)

| Tool | Made by | Its job, in one line | Keeps data? | Port |
| --- | --- | --- | --- | --- |
| **Prometheus** | the Prometheus project (CNCF) | keeps the **numbers**, checks the **alert rules** every few seconds | yes: a time-series database | 9090 |
| **Blackbox** exporter | the Prometheus project | **visits** a site when Prometheus asks, answers with numbers about the visit | no | 9115 |
| **Alertmanager** | the Prometheus project | receives the **alerts** of Prometheus, groups them, mutes them, sends them to people | only its silences | 9093 |
| **Loki** | Grafana Labs | keeps the **logs**, finds lines by their labels | yes | 3100 |
| **Alloy** | Grafana Labs | the **agent**: reads a machine's numbers and its containers' logs, **pushes** them to Prometheus and Loki | no | 12345 |
| **Grafana** | Grafana Labs | the **web page** a person opens: graphs, logs and alerts side by side | only its dashboards and users | 3000 |

Three things to remember from the picture:

1. **Two stores**: Prometheus for numbers, Loki for logs. Everything else reads from them or writes to them.
2. **Grafana keeps nothing** of the data: it asks Prometheus, Loki and Alertmanager each time you open a page. Its
   name for each of them is a **data source**.
3. **Alerts are decided by Prometheus** (it checks the rules), and **delivered by Alertmanager** (it decides who is
   told, and when). Two programs, two jobs.

All six are free and open source; each runs as one container.

> **Cheatsheet — step 2**
> - 🗄️ **Prometheus** numbers + rules · **Loki** logs: the two stores
> - 🌐 **Blackbox** visits sites · 🕵️ **Alloy** the agent on each machine
> - 🚨 **Alertmanager** delivers alerts · 📊 **Grafana** shows everything, keeps nothing

---

## Step 3 — A number in Prometheus: metric, labels, time series

![One metric, many time series: one per set of labels, one line each](../diagrams/mon-08-series.svg)

Every program that Prometheus watches shows its numbers on a web page, usually at `/metrics`, as plain text. Here are
four lines of Prometheus's own page, `http://localhost:9090/metrics` (you will open it in Step 5):

```text
# HELP prometheus_http_requests_total Counter of HTTP requests.
# TYPE prometheus_http_requests_total counter
prometheus_http_requests_total{code="200",handler="/"} 0
prometheus_http_requests_total{code="200",handler="/-/healthy"} 0
```

Read a line from left to right:

```text
prometheus_http_requests_total   {code="200",handler="/"}   0
└─ metric name                    └─ labels                 └─ value
```

| Word | Meaning | Here |
| --- | --- | --- |
| **metric** | the name of what is measured; by habit it ends with its unit: `_seconds`, `_bytes`, `_total` | `prometheus_http_requests_total` |
| **label** | a `name="value"` pair that says **which one**: which page, which site, which machine | `handler="/"` |
| **sample** | one value, at one moment | `0`, at 09:40:15 |
| **time series** | one metric with one exact set of labels, measured every 15 s: **one line on a graph** | the requests to `/` that answered `200` |

So one metric is usually **many** time series: one per combination of labels. `prometheus_http_requests_total` has
one per page and per answer code.

**Three kinds of metric.** The line `# TYPE` says which:

| Type | Behaves like | Example | You read it with |
| --- | --- | --- | --- |
| **counter** | a car's odometer: only goes up (back to 0 when the program restarts) | requests served, bytes sent, errors | `rate(…[5m])`: how fast it grows |
| **gauge** | a thermometer: up and down | memory free, temperature, `probe_success` | its value |
| **histogram** | many counters, one per bucket of size | how long requests took: how many under 0.1 s, under 0.5 s… | `histogram_quantile(…)` |

The raw value of a counter is almost never what you want: "1 042 397 requests since the start" says nothing; "12
requests per second, now" says a lot. That is what `rate()` gives (Step 6).

**Exporter.** A program that does not speak Prometheus gets a translator: an **exporter**, which reads it and shows
its numbers on a `/metrics` page. Blackbox is one (it turns a visit into numbers); Alloy has one built in for the
machine (`prometheus.exporter.unix`, called `node_exporter` when it runs alone).

> **Cheatsheet — step 3**
> - 🔢 **metric{labels} value**: one set of labels = one **time series** = one line on a graph
> - 📈 **counter** only goes up → read it with `rate()` · **gauge** up and down → read its value
> - 🔌 **exporter**: turns something into a `/metrics` page

---

## Step 4 — Pull or push: how numbers reach Prometheus

![Two ways for a number to reach Prometheus: it pulls, or an agent pushes](../diagrams/mon-02-pull-push.svg)

**Pull (scrape).** Prometheus's own way. Every 15 seconds it fetches the `/metrics` page of each **target** on its
list and stores what it reads. Each fetch is a **scrape**. A list of targets of the same kind is a **job**: the labels
`job` and `instance` (the target's address) are added to every number, so you always know where a number came from.

Pull has one free gift: after each scrape, Prometheus writes `up{job="…", instance="…"}`, **1** if the target answered
and **0** if not. A dead program cannot say it is dead; `up == 0` says it for it.

**Push (remote write).** An agent next to the numbers sends them to Prometheus by itself: `POST /api/v1/write`.
Prometheus accepts that only when started with `--web.enable-remote-write-receiver`. Push is the right choice when
Prometheus **cannot reach** the machines: behind a firewall, on a private network, or simply when you do not want one
open port per machine. The price: a machine that is off sends nothing, and nothing writes `up = 0` for it. A rule
must notice that the numbers **stopped** (the lab's `HostSilent`, Step 13).

| | Pull | Push |
| --- | --- | --- |
| Who starts | Prometheus | the agent |
| Who must reach whom | Prometheus → each target | each agent → Prometheus |
| A machine is off | `up = 0` | silence: watch for missing numbers |
| In the playground | Prometheus itself, Blackbox's probes | Alloy's numbers of the machine |
| In the lab | the HTTPS probes of the sites | every VM, through its Alloy |

> **Cheatsheet — step 4**
> - ⬇️ **pull** = **scrape**: Prometheus fetches `/metrics` of each **target** of a **job** · free `up` (1 / 0)
> - ⬆️ **push** = **remote write**: the agent POSTs to `/api/v1/write` · needs `--web.enable-remote-write-receiver`
> - 🔕 with push, an off machine is **silent**: alert on missing numbers

---

## Step 5 — Build a small monitoring on your PC

![The test setup: seven containers on one network, five ports on 127.0.0.1](../diagrams/mon-09-setup.svg)

You write six small files in one folder, and Docker Compose starts the six tools plus one site to watch. On **your
PC**, in PowerShell:

```powershell
mkdir $HOME\monitoring-101
cd $HOME\monitoring-101
code .        # or open the folder in any editor
```

The folder's name matters: Docker Compose names the project after it (`monitoring-101`), and Alloy uses that name to
find the containers whose logs it reads (Step 8).

Create the six files below, each with exactly the name shown, and paste their contents. Each one is explained in the
step of its tool.

**`compose.yml`**: the seven containers.

```yaml
# A small monitoring, to learn on your PC. Every port listens on 127.0.0.1 only.
services:
  web:                                  # the "site" we watch: a tiny web server that logs each visit
    image: node:20-alpine
    command:
      - node
      - -e
      - |
        require("http").createServer((req, res) => {
          console.log(new Date().toISOString(), req.method, req.url, req.headers["user-agent"]);
          res.end("hello");
        }).listen(8080);

  prometheus:                           # keeps the numbers, checks the rules
    image: prom/prometheus:v3.15.1
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --web.enable-remote-write-receiver
    ports: ["127.0.0.1:9090:9090"]
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./rules.yml:/etc/prometheus/rules.yml:ro

  blackbox:                             # visits a site when Prometheus asks
    image: prom/blackbox-exporter:v0.29.1

  alertmanager:                         # receives the alerts, groups them
    image: prom/alertmanager:v0.34.2
    command: ["--config.file=/etc/alertmanager/alertmanager.yml"]
    ports: ["127.0.0.1:9093:9093"]
    volumes:
      - ./alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro

  loki:                                 # keeps the logs
    image: grafana/loki:3.6.19
    command: ["-config.file=/etc/loki/local-config.yaml"]
    ports: ["127.0.0.1:3100:3100"]

  alloy:                                # the agent: reads numbers and logs, pushes them
    image: grafana/alloy:v1.21.3
    command: ["run", "--server.http.listen-addr=0.0.0.0:12345", "/etc/alloy/config.alloy"]
    ports: ["127.0.0.1:12345:12345"]
    volumes:
      - ./config.alloy:/etc/alloy/config.alloy:ro
      - /var/run/docker.sock:/var/run/docker.sock:ro

  grafana:                              # the page you open
    image: grafana/grafana:13.2.5
    environment:
      GF_SECURITY_ADMIN_PASSWORD: learn-only
    ports: ["127.0.0.1:3000:3000"]
    volumes:
      - ./grafana.yml:/etc/grafana/provisioning/datasources/grafana.yml:ro
```

**`prometheus.yml`**: what Prometheus fetches, which rules it checks, where it sends alerts.

```yaml
global:
  scrape_interval: 15s                  # fetch every target every 15 seconds
  evaluation_interval: 15s              # check the rules every 15 seconds

rule_files: [/etc/prometheus/rules.yml]

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]

scrape_configs:
  - job_name: prometheus                # Prometheus watches itself
    static_configs:
      - targets: ["localhost:9090"]

  - job_name: sites                     # ask blackbox to visit each site
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets: ["http://web:8080", "http://nothing-here:8080"]
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target    # the site becomes ?target=… of the request
      - source_labels: [__param_target]
        target_label: instance          # and the label instance of the numbers
      - target_label: __address__
        replacement: blackbox:9115      # the request goes to blackbox
```

**`rules.yml`**: one alert rule.

```yaml
groups:
  - name: sites
    rules:
      - alert: SiteDown
        expr: probe_success == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "{{ $labels.instance }} does not answer"
```

**`alertmanager.yml`**: how alerts are grouped, and who receives them.

```yaml
route:
  receiver: nobody                      # where alerts go: nowhere yet, you read them on the page
  group_by: [alertname]
  group_wait: 10s
  group_interval: 1m
  repeat_interval: 4h

receivers:
  - name: nobody
```

**`config.alloy`**: what the agent reads, and where it sends it.

```alloy
// 1. The numbers of the machine: CPU, memory, disk, network
prometheus.exporter.unix "machine" { }

prometheus.scrape "machine" {
  targets         = prometheus.exporter.unix.machine.targets
  scrape_interval = "15s"
  forward_to      = [prometheus.remote_write.main.receiver]
}

prometheus.remote_write "main" {
  external_labels = {host = "my-pc"}
  endpoint {
    url = "http://prometheus:9090/api/v1/write"
  }
}

// 2. The logs of this project's containers
discovery.docker "containers" {
  host = "unix:///var/run/docker.sock"
  filter {
    name   = "label"
    values = ["com.docker.compose.project=monitoring-101"]
  }
}

discovery.relabel "containers" {
  targets = discovery.docker.containers.targets
  rule {
    source_labels = ["__meta_docker_container_name"]
    regex         = "/(.*)"
    target_label  = "container"
  }
}

loki.source.docker "containers" {
  host       = "unix:///var/run/docker.sock"
  targets    = discovery.relabel.containers.output
  labels     = {host = "my-pc"}
  forward_to = [loki.write.main.receiver]
}

loki.write "main" {
  endpoint {
    url = "http://loki:3100/loki/api/v1/push"
  }
}
```

**`grafana.yml`**: the three data sources of Grafana.

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    url: http://prometheus:9090
    isDefault: true
  - name: Loki
    type: loki
    url: http://loki:3100
  - name: Alertmanager
    type: alertmanager
    url: http://alertmanager:9093
    jsonData:
      implementation: prometheus
```

Start it all (the first time, Docker downloads the images: a few minutes):

```powershell
docker compose up -d
docker compose ps --format "table {{.Service}}\t{{.Status}}\t{{.Ports}}"
```

```text
SERVICE        STATUS          PORTS
alertmanager   Up 27 seconds   127.0.0.1:9093->9093/tcp
alloy          Up 27 seconds   127.0.0.1:12345->12345/tcp
blackbox       Up 27 seconds   9115/tcp
grafana        Up 27 seconds   127.0.0.1:3000->3000/tcp
loki           Up 27 seconds   127.0.0.1:3100->3100/tcp
prometheus     Up 27 seconds   127.0.0.1:9090->9090/tcp
web            Up 27 seconds
```

Each tool answers a "ready" question (in PowerShell write `curl.exe`, not `curl`):

```text
> curl.exe -s localhost:9090/-/ready
Prometheus Server is Ready.
> curl.exe -s localhost:9093/-/ready
OK
> curl.exe -s localhost:12345/-/ready
Alloy is ready.
> curl.exe -s localhost:3100/ready
Ingester not ready: waiting for 15s after being ready
> curl.exe -s localhost:3000/api/health
{
  "database": "ok",
  "version": "13.2.5",
  …
}
```

Loki needs about 15 seconds more; ask again and it says `ready`. Blackbox has no port on your PC: only Prometheus
talks to it, inside Docker's network.

**`compose.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 3–12 | `web:` … `node -e …` | the site you watch: ten lines of Node.js that answer `hello` on port 8080 and print one log line per visit |
| 15, 25, 28, 35, 40, 48 | `image: prom/prometheus:v3.15.1` … | the same versions as the lab; a fixed version, never `latest`, so a restart never changes the program |
| 18 | `--web.enable-remote-write-receiver` | lets Alloy **push** numbers (Step 4) |
| 19, 30, 37, 42, 51 | `ports: ["127.0.0.1:9090:9090"]` | the page is reachable from **your PC only**: `127.0.0.1`, not the whole network |
| 21–22, 32, 44, 53 | `./prometheus.yml:/etc/prometheus/prometheus.yml:ro` | each tool reads its file from this folder, read-only (`:ro`) |
| 36 | `-config.file=/etc/loki/local-config.yaml` | Loki's image has a ready-made file for one machine; the lab writes its own (`loki.yml`) |
| 45 | `/var/run/docker.sock:…:ro` | Alloy asks Docker for the list of containers and their logs |
| 50 | `GF_SECURITY_ADMIN_PASSWORD: learn-only` | the password of Grafana's user `admin`: fine on your PC, **never** on a server (the lab takes it from a masked CI/CD variable) |

Inside Docker's network the containers reach each other **by service name**: `prometheus:9090`, `blackbox:9115`,
`loki:3100`, `web:8080`. That is why the files say `alertmanager:9093` and not an IP address.

> **Cheatsheet — step 5**
> - 📁 one folder `monitoring-101`, six files: `compose.yml` · `prometheus.yml` · `rules.yml` · `alertmanager.yml` · `config.alloy` · `grafana.yml`
> - ▶️ **`docker compose up -d`**, then `docker compose ps`
> - ✅ ready? `:9090/-/ready` · `:9093/-/ready` · `:12345/-/ready` · `:3100/ready` · `:3000/api/health`
> - 🔒 ports on `127.0.0.1` only; containers talk by **service name**

---

## Step 6 — Prometheus and PromQL

![A PromQL query, read from the inside out](../diagrams/mon-10-promql.svg)

**`prometheus.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 2 | `scrape_interval: 15s` | every target is fetched every 15 s: a point every 15 s on every line |
| 3 | `evaluation_interval: 15s` | every alert rule is checked every 15 s |
| 5 | `rule_files:` | the file of alert rules (Step 10) |
| 7–10 | `alerting:` … `alertmanager:9093` | where to send alerts that fire |
| 13–15 | `job_name: prometheus` … `localhost:9090` | Prometheus scrapes its own `/metrics`: a job with one target |
| 17–29 | `job_name: sites` … | the probes, explained in Step 7 |

**Look at its targets.** Open <http://localhost:9090> and choose **Status › Target health**. Two jobs, three
targets, all `UP`: `prometheus` (one) and `sites` (two). Alloy is not there: Prometheus does not scrape it, Alloy
pushes. And `UP` means "the scrape worked", not "the site works": `http://nothing-here:8080` is `UP` too, because
Blackbox answered; whether the site answered is in the numbers (Step 7).

**Ask questions.** The **Query** page has one box. Type a question in **PromQL**, the query language of Prometheus,
press **Execute**, and read the **Table** (the value now) or the **Graph** (the last hour). The answers below come from
the test run:

```text
up
up{instance="localhost:9090", job="prometheus"}                         1
up{instance="http://web:8080", job="sites"}                             1
up{instance="http://nothing-here:8080", job="sites"}                    1
up{host="my-pc", instance="f7c8af9671a4", job="integrations/unix"}      1
```

A name alone gives **every** time series of that metric. Labels in braces keep only some:

```text
probe_success{job="sites"}
probe_success{instance="http://web:8080", job="sites"}                  1
probe_success{instance="http://nothing-here:8080", job="sites"}         0
```

The six forms you will use every day:

| PromQL | Means | Answer in the test |
| --- | --- | --- |
| `up` | every series of the metric `up` | four series, all `1` |
| `probe_success{instance="http://web:8080"}` | only the series with that label (`!=`, `=~` a regex, `!~` also work) | `1` |
| `probe_success == 0` | only the series whose value is 0: **the basis of every alert** | `nothing-here`, `0` |
| `rate(prometheus_http_requests_total{handler="/-/ready"}[5m])` | how fast a **counter** grew per second, averaged over the last 5 minutes | `0.0035` (you asked a few times) |
| `sum by (job) (up)` | add the series up, one result per value of `job` | `prometheus 1` · `sites 2` · `integrations/unix 1` |
| `round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))` | arithmetic between two metrics with the same labels: memory used, in % | `14` |

`[5m]` asks for **the last 5 minutes** of points instead of the last one: a **range**. Functions such as `rate()`,
`max_over_time()` and `avg_over_time()` take a range and give back one value per series.

> **Cheatsheet — step 6**
> - 🧭 **Status › Target health**: every target, `UP` or `DOWN`, and its last error
> - 🔎 **Query** page: `metric` · `metric{label="v"}` · `=~"regex"` · `metric == 0`
> - 📈 counters: **`rate(x[5m])`** · totals: **`sum by (label) (x)`** · percents: `100 * a / b`

---

## Step 7 — Blackbox: is the site up?

![A probe: Prometheus asks Blackbox to visit a site, as a visitor would](../diagrams/mon-03-probe.svg)

Prometheus cannot visit a site by itself: it only reads `/metrics` pages. **Blackbox** fills the gap: Prometheus
fetches `http://blackbox:9115/probe?module=http_2xx&target=http://web:8080`, Blackbox visits `http://web:8080` right
then, and answers with numbers about that visit. "Black box" because it looks at the site **from outside**, like a
customer, without knowing anything of what runs inside.

**The job `sites` of `prometheus.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 18 | `metrics_path: /probe` | fetch `/probe`, not `/metrics` |
| 19–20 | `params: module: [http_2xx]` | adds `?module=http_2xx`: the kind of visit; `http_2xx` = a `GET` that must answer 2xx. It comes with Blackbox's image, with `tcp_connect`, `icmp` and a few others |
| 22 | `targets: ["http://web:8080", "http://nothing-here:8080"]` | the sites; the second **does not exist**, on purpose |
| 24–25 | `__address__` → `__param_target` | the site's address becomes `?target=…` of the request |
| 26–27 | `__param_target` → `instance` | …and the label `instance` of its numbers, so each site keeps its own line |
| 28–29 | `__address__` = `blackbox:9115` | the request itself goes to Blackbox |

These three **relabel** rules are the same in every Prometheus that uses Blackbox; copy them as they are.

What comes back, from the test run:

| PromQL | `http://web:8080` | `http://nothing-here:8080` | Means |
| --- | --- | --- | --- |
| `probe_success` | `1` | `0` | the visit worked, as the module defines "worked" |
| `probe_http_status_code` | `200` | `0` | the HTTP answer; 0 = no answer at all |
| `probe_duration_seconds` | `0.07` | `7.6` | how long the visit took, failures included |

For HTTPS sites, Blackbox also gives `probe_ssl_earliest_cert_expiry`: the date the site's certificate expires. The
lab alerts 14 days before (Step 13).

The site sees the visits. Its log, one line every 15 seconds:

```text
> docker compose logs --no-log-prefix web --tail 3
2026-12-04T09:40:33.642Z GET / Blackbox-Exporter/0.29.1
2026-12-04T09:40:48.643Z GET / Blackbox-Exporter/0.29.1
2026-12-04T09:41:03.642Z GET / Blackbox-Exporter/0.29.1
```

> **Cheatsheet — step 7**
> - 🌐 Prometheus → `blackbox:9115/probe?module=…&target=…` → Blackbox visits → numbers back
> - 🔁 the **three relabel rules**: target → `__param_target` → `instance`; address → `blackbox:9115`
> - ✅ **`probe_success`** 1/0 · `probe_http_status_code` · `probe_duration_seconds` · `probe_ssl_earliest_cert_expiry`

---

## Step 8 — Alloy: the agent

![Alloy's file, read as two pipes: read, label, push](../diagrams/mon-05-alloy-pipes.svg)

**Alloy** runs next to what it watches (in the lab, one per VM). It reads, it labels, it forwards. Its file is made of
**components**: blocks with a type and a name, `prometheus.scrape "machine" { … }`, each doing one thing. A component
hands its output to the next with **`forward_to`** or by naming it (`discovery.docker.containers.targets`): read the
file as pipes.

**`config.alloy`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 2 | `prometheus.exporter.unix "machine" { }` | the built-in exporter of the machine: CPU, memory, disks, network (`node_exporter` inside Alloy) |
| 4–8 | `prometheus.scrape "machine"` | scrape that exporter every 15 s, `forward_to` the next block |
| 10–15 | `prometheus.remote_write "main"` | **push** the numbers to Prometheus, adding the label `host="my-pc"` to all of them |
| 18–24 | `discovery.docker "containers"` | ask Docker for the list of containers, **only** those of the project `monitoring-101` |
| 26–33 | `discovery.relabel "containers"` | Docker names a container `/monitoring-101-web-1`; keep it without the `/` as the label `container` |
| 35–40 | `loki.source.docker "containers"` | read those containers' logs through Docker, add `host="my-pc"` |
| 42–46 | `loki.write "main"` | **push** the lines to Loki |

**See its pipes.** Open <http://localhost:12345>: Alloy's page lists each component, green when healthy, and
**Graph** draws how they connect. A red component shows its error there; that is the first place to look when numbers
or logs are missing.

**See your machine's numbers.** In Prometheus's **Query** page:

```text
round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))
{host="my-pc", instance="f7c8af9671a4", job="integrations/unix"}     14
```

Every `node_…` metric comes from Alloy. On Docker Desktop, "the machine" is the small Linux VM that Docker Desktop
runs, not Windows itself; on a real server it is the server. The lab gives Alloy the host's `/proc`, `/sys` and `/`
so that it reads the VM and not its own container ([`applab`, Step 6](APPLAB.md#step-6--alloy-the-agent-of-every-vm)).

> **Cheatsheet — step 8**
> - 🕵️ Alloy = **components** joined by **`forward_to`**: read → label → push
> - 🔢 `prometheus.exporter.unix` → `prometheus.scrape` → `prometheus.remote_write`
> - 📜 `discovery.docker` → `discovery.relabel` → `loki.source.docker` → `loki.write`
> - 🩺 its page `:12345`: every component green? **Graph** shows the pipes

---

## Step 9 — Loki and LogQL: the logs

![A LogQL query: labels choose the streams, then the text is filtered](../diagrams/mon-06-logql.svg)

**Loki** keeps log lines, and finds them by their **labels**, not by their words. Each line arrives with a few labels
(here `container` and `host`, from Alloy); Loki indexes only those, and keeps the text itself compressed. That is why
Loki is cheap, and why its queries always **start with labels**.

Ask Loki which labels it knows, and their values:

```text
> curl.exe -s localhost:3100/loki/api/v1/labels
{"status":"success","data":["container","host","service_name"]}
> curl.exe -s localhost:3100/loki/api/v1/label/container/values
{"status":"success","data":["monitoring-101-alertmanager-1","monitoring-101-alloy-1","monitoring-101-blackbox-1","monitoring-101-grafana-1","monitoring-101-loki-1","monitoring-101-prometheus-1","monitoring-101-web-1"]}
```

The seven containers of the project, and only them: the filter of `config.alloy` leaves your other containers out.
`service_name` is added by Loki itself.

**LogQL**, the query language of Loki, looks like PromQL on purpose:

| LogQL | Means |
| --- | --- |
| `{container="monitoring-101-web-1"}` | every line of that container: **a selector, always first**, in braces |
| `{host="my-pc"} \|= "error"` | lines that **contain** `error` (`!=` does not contain, `\|~` a regex, `!~` not the regex) |
| `{container="monitoring-101-blackbox-1"} \|= "nothing-here"` | why the probe of the missing site fails |
| `sum by (container) (count_over_time({host="my-pc"}[5m]))` | **lines per container** in the last 5 minutes: logs turned into numbers |

You will read logs in Grafana (Step 11); here is the answer of the third query, from the test run:

```text
time=2026-12-04T09:52:34.185Z level=ERROR source=handler.go:140 msg="Probe failed" module=http_2xx target=http://nothing-here:8080 duration_seconds=8.002651
time=2026-12-04T09:52:34.185Z level=ERROR source=http.go:408 msg="Error resolving address" module=http_2xx target=http://nothing-here:8080 err="lookup nothing-here on 127.0.0.11:53: server misbehaving"
```

There it is: the number said **that** the probe failed (`probe_success 0`); the log says **why**: the name
`nothing-here` does not resolve. Numbers and logs together, as promised in Step 1.

**Labels: few, and with few values.** `host`, `container`, `job`, `env` are good labels. A user ID, an IP address or
a request ID are **not**: each new value creates a new stream, and Loki (like Prometheus) slows down under millions of
them. Search for such values with `|=` in the text instead.

> **Cheatsheet — step 9**
> - 📜 Loki indexes **labels only**: a query starts with `{label="value"}`
> - 🔎 then filter the text: `|= "x"` · `!= "x"` · `|~ "regex"`
> - 🔢 `count_over_time({…}[5m])`: logs → numbers
> - 🏷️ labels with **few values**; never an ID, an IP or a user in a label

---

## Step 10 — Alert rules and Alertmanager

![The life of an alert, from a rule to a message](../diagrams/mon-04-alert-life.svg)

**`rules.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 1–3 | `groups:` `name: sites` `rules:` | rules come in named groups; a group is checked as a whole |
| 4 | `alert: SiteDown` | the alert's name: the label `alertname` |
| 5 | `expr: probe_success == 0` | a PromQL query: **each series it returns is one alert** |
| 6 | `for: 1m` | the query must return that series for 1 minute in a row before the alert **fires**; until then it is **pending** |
| 7–8 | `labels: severity: critical` | labels added to the alert; Alertmanager can route on them |
| 9–10 | `annotations: summary:` | the text of the message; `{{ $labels.instance }}` is replaced by the series' label |

**`alertmanager.yml`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 2 | `receiver: nobody` | who gets the alerts: here, nobody; you read them on its page |
| 3 | `group_by: [alertname]` | alerts with the same name travel together, in **one** message: ten sites down = one message listing ten sites, not ten messages |
| 4 | `group_wait: 10s` | wait 10 s after the first alert of a group, in case others follow |
| 5 | `group_interval: 1m` | a group already sent waits 1 min before telling about new alerts in it |
| 6 | `repeat_interval: 4h` | an alert still firing is sent again every 4 hours |
| 8–9 | `receivers: - name: nobody` | a receiver with no address; a real one adds `email_configs:`, `slack_configs:`, `webhook_configs:`… |

**One alert fires at once.** `http://nothing-here:8080` has failed since the start. On <http://localhost:9090/alerts>:
group `sites`, rule `SiteDown`, **FIRING (1)**. Ask Alertmanager with its own tool, `amtool`, which is inside its
container:

```powershell
docker compose exec alertmanager amtool alert query --alertmanager.url=http://localhost:9093
```

```text
Alertname  Starts At                Summary                                   State
SiteDown   2026-12-04 09:40:04 UTC  http://nothing-here:8080 does not answer  active
```

**Break the real site.** Stop it, and watch the alert go through its life:

```powershell
docker compose stop web
```

Thirty seconds later, the page **Alerts** of Prometheus shows `http://web:8080` **pending**; one minute later,
**firing**. Alertmanager now holds two alerts, in **one** group, because both are named `SiteDown`:

```text
Alertname  Starts At                Summary                                   State
SiteDown   2026-12-04 09:40:04 UTC  http://nothing-here:8080 does not answer  active
SiteDown   2026-12-04 09:47:19 UTC  http://web:8080 does not answer           active
```

**Silence the one you know about.** `nothing-here` will never answer; a **silence** mutes it for two hours. On
<http://localhost:9093>, **New Silence**, matcher `instance="http://nothing-here:8080"`, a duration and a comment; or
in PowerShell:

```powershell
docker compose exec alertmanager amtool silence add instance=http://nothing-here:8080 --duration=2h --author=me --comment="this site does not exist" --alertmanager.url=http://localhost:9093
```

```text
2205bc7b-064b-44db-8545-2048568a0369
```

The silenced alert disappears from the list (tick **Silenced** on the page to see it again); Prometheus still sees it
firing: a silence mutes the message, not the problem.

```text
Alertname  Starts At                Summary                          State
SiteDown   2026-12-04 09:47:19 UTC  http://web:8080 does not answer  active
```

**Repair.** Start the site again:

```powershell
docker compose start web
```

At the next probe `probe_success` is back to 1, the rule returns nothing for that site, and the alert is **resolved**:
it leaves Prometheus's page and Alertmanager's list. A real receiver gets a "resolved" message too when it has
`send_resolved: true`.

> **Cheatsheet — step 10**
> - 📏 rule = **`expr`** (PromQL; each series returned = one alert) + **`for:`** + labels + annotations
> - 🔄 **inactive → pending → firing → resolved**; Prometheus page **Alerts**
> - 📦 Alertmanager: **`group_by`** · `group_wait` · `group_interval` · `repeat_interval` · **receivers**
> - 🔇 **silence**: `:9093` › New Silence, or `amtool silence add label=value --duration=2h --comment=…`

---

## Step 11 — Grafana: one page for everything

![Grafana keeps nothing: it reads three data sources and draws them](../diagrams/mon-11-grafana.svg)

**`grafana.yml`, line by line.** A file in `/etc/grafana/provisioning/datasources/` creates data sources when Grafana
starts: nothing to click, and the same on every machine.

| Line | Code | What it means |
| --- | --- | --- |
| 3–6 | `name: Prometheus` … `isDefault: true` | the data source used when a panel names none |
| 7–9 | `name: Loki` … | the logs |
| 10–14 | `name: Alertmanager` … `implementation: prometheus` | the alerts and silences; `implementation: prometheus` = the Alertmanager of the Prometheus project |

**Log in.** Open <http://localhost:3000>, user `admin`, password `learn-only` (line 50 of `compose.yml`). Then
**☰ › Connections › Data sources** lists the three, `Prometheus` marked `default`.

**Explore: ask without building anything.** **☰ › Explore**, choose a data source at the top left, switch the query
editor from **Builder** to **Code**, type a query, and run it with the blue button at the top right (or
**Shift+Enter**):

- Prometheus: `probe_success`: two lines over time, one at 1, one at 0; and the dip of `web` while it was stopped.
- Loki: `{container="monitoring-101-web-1"}`: the visits of Blackbox, newest first; the gap is the stop.
- Loki: `{container="monitoring-101-blackbox-1"} |= "nothing-here"`: the reason of the failure, from Step 9.

**A dashboard of your own.** A **dashboard** is a page of **panels**; a panel is one query drawn one way.

1. **☰ › Dashboards**, **New › New dashboard** (or <http://localhost:3000/dashboard/new>).
2. In the **Add** pane on the right, click **Panel**, then **Configure visualization** on the new panel.
3. Data source **Prometheus**; switch **Builder** to **Code**; type `probe_success`; **Run queries**.
4. On the right, choose **Time series** (or **Stat** for one big number per site), and give the panel a title:
   `Sites up`.
5. **Save**, name the dashboard `My first dashboard`.

A second panel with `round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))` and a third with
a **Logs** visualization over `{host="my-pc"}` make a small but complete page: up, healthy, what happened.

**Dashboards as code.** A dashboard is JSON: the **{ }** button (**Edit as code**) on the right of a dashboard in
edit mode shows it. The lab never clicks its dashboard
together on the server: it keeps the JSON in git, and a provisioning file loads it at start, like `grafana.yml` loads
the data sources here ([`applab`, Step 10](APPLAB.md#step-10--grafana-the-page-you-open)).

> **Cheatsheet — step 11**
> - 🔌 **data sources** from a provisioning file: `/etc/grafana/provisioning/datasources/*.yml`
> - 🧪 **Explore**: one query, no dashboard · switch **Builder → Code**
> - 📊 **dashboard** = panels; panel = query + visualization (**Time series**, **Stat**, **Logs**)
> - 💾 dashboards as **JSON in git**, loaded by provisioning

---

## Step 12 — What to watch, and what to alert on

![A graph or an alert? Two questions decide](../diagrams/mon-12-watch.svg)

**Watch the symptoms first.** Customers feel four things, the "four golden signals" of Google's SRE book:

| Signal | Question | Typical PromQL |
| --- | --- | --- |
| **latency** | how long does an answer take? | `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))` |
| **traffic** | how many requests per second? | `sum(rate(http_requests_total[5m]))` |
| **errors** | how many of them fail? | `sum(rate(http_requests_total{code=~"5.."}[5m]))` |
| **saturation** | how full is the machine? | memory, disk and CPU used, in % |

A probe from outside (Blackbox) is the cheapest way to watch the first three for a site you cannot change.

**Alert on what needs a person, now.** Every alert must answer yes to: "Is something broken or about to break for
customers? Can a person do something about it?" If not, it is a graph, not an alert. A team that gets twenty useless
alerts a day stops reading the twenty-first, the real one.

| Good alert | Why | Bad alert | Why |
| --- | --- | --- | --- |
| site down for 2 minutes | customers see it | CPU at 90 % for 10 seconds | a build does that; nobody is hurt |
| disk over 85 % for 10 minutes | it will be full; there is time to act | one error line in a log | errors happen; alert on a **rate** |
| certificate expires in 14 days | time to renew calmly | certificate expires in 1 hour | too late to be useful |
| no numbers from a VM for 5 minutes | the VM or its agent is gone | anything without `for:` | one bad second wakes someone |

**Keep data as long as it is useful.** Prometheus keeps 15 days unless told otherwise
(`--storage.tsdb.retention.time`); the lab keeps 30 days of numbers and 14 days of logs, with a size limit so the
disk never fills.

> **Cheatsheet — step 12**
> - 🎯 watch **latency · traffic · errors · saturation**; a probe from outside first
> - 🚨 alert only when a **person must act now**; always a `for:`; on a **rate**, not one line
> - 🗓️ set **retention** by time **and** by size

---

## Step 13 — How the lab uses all of this

![The same six tools: on your PC, and in the lab](../diagrams/mon-07-lab.svg)

The lab runs the same six tools, at the same versions, on the VM `applab`. What changes is the scale: many VMs,
HTTPS sites, real rules.

| In this playground | In the lab | Where to read it |
| --- | --- | --- |
| one Compose project | `compose/ops/compose.yml` on `applab` (`/opt/ops`), copied by the job `ops:apply` | [`applab`, Steps 4 and 12](APPLAB.md#step-4--the-monitoring-on-your-pc) |
| Alloy in the same project, pushing to `prometheus:9090` | one Alloy **on every VM**, pushing over the private network to `applab`'s ports 9090 and 3100 | [`applab`, Step 6](APPLAB.md#step-6--alloy-the-agent-of-every-vm) |
| the label `host="my-pc"` | `host="app-staging"`, `host="app-demo"`…: one per VM | |
| module `http_2xx`, two fixed targets | module `https_2xx` (HTTPS required, certificate checked); the list `targets/sites.json` written from `site.env` and `clients/` | [`applab`, Step 8](APPLAB.md#step-8--blackbox-the-https-probes-of-the-sites) |
| one rule, `SiteDown` | `SiteDown`, `CertificateExpiresSoon`, `HostSilent`, `DiskAlmostFull`, `MemoryAlmostFull`, and rules about backups and replicas | [`applab`, Step 9](APPLAB.md#step-9--alert-rules-and-alertmanager) |
| `up == 0` would work | the VMs **push**, so there is no `up`: `HostSilent` looks for a VM seen in the last 24 h but silent now | |
| Loki's ready-made file | `loki.yml`: 14 days, then deleted | [`applab`, Step 7](APPLAB.md#step-7--loki-the-logs) |
| receiver `nobody` | receiver `nobody` too, for now: add e-mail or chat, with its secret on `applab`, never in git | |
| Grafana on `127.0.0.1:3000`, password in the file | Grafana behind the gateway, at `https://grafana.example.com`, password from a masked CI/CD variable; a ready dashboard **App Lab: sites and VMs** | [`applab`, Step 10](APPLAB.md#step-10--grafana-the-page-you-open) |
| every port on `127.0.0.1` | 9090 and 3100 open to the private network only; 3000 to the gateway; 9093 on `127.0.0.1`, reached through an SSH tunnel | [`applab`, Step 11](APPLAB.md#step-11--the-doors-of-applab-and-what-to-protect) |

Once this page is done, [The VM `applab` for beginners](APPLAB.md) reads easily: it walks through the lab's own files
line by line, and you will recognise every block.

> **Cheatsheet — step 13**
> - 🏠 same six tools, same versions, on **`applab`**; one **Alloy per VM**, pushing
> - 🔒 HTTPS probes (`https_2xx`), `HostSilent` instead of `up`, secrets never in git
> - 📖 next: [The VM `applab` for beginners](APPLAB.md)

---

## Step 14 — Mistakes every beginner makes

| Mistake | What happens | Instead |
| --- | --- | --- |
| reading a **counter** as is | a line that only climbs; says nothing | `rate(x[5m])` |
| an alert without **`for:`** | one slow second fires it; people learn to ignore alerts | `for: 1m` at least; more for warnings |
| an ID, an IP or a user as a **label** | millions of series; Prometheus or Loki slow down, then run out of memory | labels with few values; search the text with `\|=` |
| `UP` in **Target health** read as "the site works" | the probe answered, the site may still be down | read `probe_success` |
| a LogQL query **without a selector** | refused: Loki needs `{…}` first | `{container="…"} \|= "x"` |
| `up == 0` for machines that **push** | never true: nothing is written for a silent machine | alert on numbers that **stopped** (`HostSilent`) |
| a receiver's password or webhook **in git** | the secret is public to anyone who reads the repo | a file on the server, or a masked CI/CD variable |
| Grafana or Prometheus **open to the internet** | anyone reads your numbers; Prometheus has no login | `127.0.0.1`, a private network, a gateway with HTTPS and a login |
| alerting on everything | twenty messages a day; the real one is missed | alert on symptoms customers feel; graph the rest |
| no retention set | the disk fills, and the monitoring falls with the machine it watches | `retention.time` **and** `retention.size` |
| `curl` in PowerShell | it is `Invoke-WebRequest`, with other options | `curl.exe` |

---

## Words

| Word | Meaning |
| --- | --- |
| **metric** | the name of a measured thing: `probe_success` |
| **label** | `name="value"` saying which one: `instance="http://web:8080"` |
| **time series** | one metric + one set of labels: one line on a graph |
| **sample** | one value at one moment |
| **counter** / **gauge** / **histogram** | only goes up / up and down / counts per bucket of size |
| **target** / **job** / **instance** | a `/metrics` page to scrape / a list of targets of one kind / a target's address, as a label |
| **scrape** | Prometheus fetches a target's `/metrics` (pull) |
| **remote write** | an agent sends numbers to Prometheus (push) |
| **exporter** | a program that turns something into a `/metrics` page |
| **probe** | a visit of a site by Blackbox, turned into numbers |
| **module** | a kind of probe in Blackbox: `http_2xx`, `https_2xx`, `tcp_connect`… |
| **relabel** | rewrite labels before storing: the three rules of the probes |
| **PromQL** / **LogQL** | the query languages of Prometheus / Loki |
| **range** | `[5m]`: the points of the last 5 minutes |
| **alert rule** | a PromQL `expr` + `for:`; each series it returns is one alert |
| **pending** / **firing** / **resolved** | true but not long enough / true for the whole `for:` / no longer true |
| **receiver** | where Alertmanager sends: e-mail, chat, webhook… |
| **grouping** | several alerts in one message (`group_by`) |
| **silence** | mutes the alerts that match it, for a while |
| **stream** | in Loki: all the lines with one exact set of labels |
| **component** | a block of Alloy's file: one job, joined by `forward_to` |
| **data source** | a place Grafana reads from |
| **dashboard** / **panel** | a page of Grafana / one query drawn on it |
| **provisioning** | files that create Grafana's data sources and dashboards at start |
| **retention** | how long data is kept |

---

## Step 15 — Everything on one page

![The six tools: who reads what, who keeps what, who shows it](../diagrams/mon-01-stack.svg)

**Pages of the playground.**

| Page | Address | For |
| --- | --- | --- |
| Prometheus | <http://localhost:9090> | **Query** · **Alerts** · **Status › Target health** |
| Alertmanager | <http://localhost:9093> | alerts, **New Silence**, **Silences** |
| Alloy | <http://localhost:12345> | components, **Graph** |
| Loki | <http://localhost:3100/ready> | no page: read it in Grafana |
| Grafana | <http://localhost:3000> | `admin` / `learn-only`: **Explore**, **Dashboards** |

**PromQL.**

| Query | Gives |
| --- | --- |
| `up == 0` | targets that do not answer a scrape |
| `probe_success == 0` | sites that fail their probe |
| `rate(x_total[5m])` | per-second growth of a counter |
| `sum by (job) (x)` | a total per value of `job` |
| `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` | memory used, % |
| `(probe_ssl_earliest_cert_expiry - time()) / 86400` | days until a certificate expires |

**LogQL.**

| Query | Gives |
| --- | --- |
| `{container="c"}` | every line of a container |
| `{host="h"} \|= "error"` | lines containing `error` |
| `{host="h"} \|~ "(?i)timeout\|refused"` | lines matching a regex, any case |
| `sum by (container) (count_over_time({host="h"}[5m]))` | lines per container, last 5 min |

**Commands, in the folder `monitoring-101`.**

```powershell
docker compose up -d                       # start, or apply a changed compose.yml
docker compose ps                          # what runs
docker compose logs -f prometheus          # a tool's own log: start here when it misbehaves
docker compose restart prometheus          # read prometheus.yml and rules.yml again
docker compose exec alertmanager amtool alert query --alertmanager.url=http://localhost:9093
docker compose exec alertmanager amtool silence query --alertmanager.url=http://localhost:9093
docker compose stop web; docker compose start web    # break the site, repair it
docker compose down -v                     # stop and delete everything, data included
```

**When it goes wrong.**

| Symptom | First thing to do |
| --- | --- |
| a target `DOWN` in Target health | read its **Error** column: a name, a port, a path |
| no `node_…` numbers | <http://localhost:12345>: a red component? its error says why |
| no logs in Loki | the folder is not named `monitoring-101` (the filter of `config.alloy`), or the container printed nothing yet |
| Loki says `Ingester not ready` | wait 15 s |
| an alert never fires | Prometheus **Alerts**: is it pending? `for:` not over yet; is `expr` returning something in **Query**? |
| an alert fires, no message | Alertmanager: is it silenced? which `receiver`? |
| a change of `prometheus.yml` has no effect | `docker compose restart prometheus`, then `docker compose logs prometheus` for a syntax error |

**Six rules.**

1. 🌐 **A probe from outside** for every site: it is what the customer sees.
2. 📈 **`rate()` on counters**, never their raw value.
3. ⏱️ **Every alert has a `for:`**, and needs a person to act.
4. 🏷️ **Labels with few values**: never an ID, an IP, a user.
5. 🔒 **Nothing open to the internet**, no secret in git.
6. 📄 **Everything in files**: rules, data sources, dashboards; the server only reads them.

**Clean up.** When you are done:

```powershell
docker compose down -v
```

The containers and the data go; your six files stay, ready for `docker compose up -d` again.

All of this on one printable page: the **[monitoring cheatsheet](MONITORING-CHEATSHEET.md)**
([中文](MONITORING-CHEATSHEET.zh.md)).

Next: [The VM `applab` for beginners](APPLAB.md), the lab's real monitoring, file by file.
