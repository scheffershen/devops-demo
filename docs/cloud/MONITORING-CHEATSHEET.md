# Monitoring cheatsheet

**English** · [中文](MONITORING-CHEATSHEET.zh.md) · The tutorial: [Monitoring for beginners](MONITORING.md) · Also: [`applab` cheatsheet](APPLAB-CHEATSHEET.md) · Next: [The VM `applab` for beginners](APPLAB.md)

Everything of [the tutorial](MONITORING.md), on one page you can print. Each section points to the step that explains
it. The pictures move: dots travel along the arrows and replay the story. Versions as in the lab: Prometheus 3.15, Blackbox 0.29, Alertmanager 0.34, Loki 3.6, Alloy 1.21, Grafana 13.2.

![The six tools: who reads what, who keeps what, who shows it](../diagrams/mon-01-stack.svg)

## 1. The four questions, the six tools ([Steps 1 and 2](MONITORING.md#step-1--what-monitoring-answers))

| Question | Data | Tool | Port | Keeps |
| --- | --- | --- | --- | --- |
| **Is it up?** | probes | **Blackbox** exporter | 9115 | nothing |
| **Is it healthy?** | numbers | **Prometheus** (also checks the alert rules) | 9090 | numbers |
| **What happened?** | logs | **Loki** | 3100 | logs |
| **Who must know?** | alerts | **Alertmanager** | 9093 | silences |
| everything, on one page | | **Grafana** | 3000 | dashboards, users |
| reads a machine, sends it on | | **Alloy**, the agent | 12345 | nothing |

Numbers say **that**, logs say **why**, probes say **what the customer sees**. Prometheus **decides** an alert,
Alertmanager **delivers** it.

## 2. A number ([Step 3](MONITORING.md#step-3--a-number-in-prometheus-metric-labels-time-series))

![One metric, many time series: one per set of labels, one line each](../diagrams/mon-08-series.svg)

```text
prometheus_http_requests_total   {code="200",handler="/"}   0
└─ metric (unit at the end)       └─ labels: which one       └─ value
```

| Type | Behaves like | Read it with |
| --- | --- | --- |
| **counter** | an odometer: only up, 0 after a restart | `rate(x[5m])` |
| **gauge** | a thermometer: up and down | its value |
| **histogram** | counters per bucket of size | `histogram_quantile(0.95, rate(x_bucket[5m]))` |

One metric + one set of labels = one **time series** = one line on a graph. An **exporter** turns something into a
`/metrics` page.

## 3. Pull or push ([Step 4](MONITORING.md#step-4--pull-or-push-how-numbers-reach-prometheus))

![Two ways for a number to reach Prometheus: it pulls, or an agent pushes](../diagrams/mon-02-pull-push.svg)

| | **Pull** (scrape) | **Push** (remote write) |
| --- | --- | --- |
| How | Prometheus `GET /metrics` of each **target** of a **job** | the agent `POST /api/v1/write` |
| Needs | Prometheus reaches every target | `--web.enable-remote-write-receiver` |
| Labels added | `job`, `instance` | whatever the agent adds (`host`) |
| A machine is off | `up == 0` | silence: alert on numbers that **stopped** |
| In the lab | the HTTPS probes | every VM, through its Alloy |

## 4. The playground ([Step 5](MONITORING.md#step-5--build-a-small-monitoring-on-your-pc))

![The test setup: seven containers on one network, five ports on 127.0.0.1](../diagrams/mon-09-setup.svg)

One folder **`monitoring-101`** (its name is the Compose project, which `config.alloy` filters on), six files:

| File | Holds |
| --- | --- |
| `compose.yml` | the seven containers: `web` + the six tools; ports on `127.0.0.1` only |
| `prometheus.yml` | scrape interval, jobs, rule file, Alertmanager's address |
| `rules.yml` | the alert rule `SiteDown` |
| `alertmanager.yml` | grouping and receivers |
| `config.alloy` | what the agent reads, where it pushes |
| `grafana.yml` | Grafana's three data sources |

| Page | Address | Ready? |
| --- | --- | --- |
| Prometheus | <http://localhost:9090> | `/-/ready` → `Prometheus Server is Ready.` |
| Alertmanager | <http://localhost:9093> | `/-/ready` → `OK` |
| Alloy | <http://localhost:12345> | `/-/ready` → `Alloy is ready.` |
| Loki | no page | `/ready` → `ready` (15 s after start) |
| Grafana | <http://localhost:3000>, `admin` / `learn-only` | `/api/health` → `"database": "ok"` |

In PowerShell: `curl.exe`, not `curl`. Inside Docker, containers reach each other **by service name**:
`prometheus:9090`, `blackbox:9115`, `loki:3100`.

## 5. PromQL ([Step 6](MONITORING.md#step-6--prometheus-and-promql))

![A PromQL query, read from the inside out](../diagrams/mon-10-promql.svg)

| Query | Gives |
| --- | --- |
| `up` | every series of `up`: 1 = scraped, 0 = not |
| `up == 0` | targets that do not answer |
| `probe_success{instance="http://web:8080"}` | one series by label (`!=`, `=~"re"`, `!~"re"`) |
| `rate(x_total[5m])` | per-second growth of a counter, over 5 min |
| `sum by (job) (up)` | a total per value of `job` |
| `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` | memory used, % |
| `100 * (1 - node_filesystem_avail_bytes / node_filesystem_size_bytes)` | disk used, % |
| `(probe_ssl_earliest_cert_expiry - time()) / 86400` | days before a certificate expires |
| `max_over_time(x[24h])` · `avg_over_time(x[1h])` | over a **range** `[…]` |

Prometheus pages: **Query** (Table · Graph) · **Alerts** · **Status › Target health** (`UP` = the scrape worked,
not the site).

## 6. Blackbox ([Step 7](MONITORING.md#step-7--blackbox-is-the-site-up))

![A probe: Prometheus asks Blackbox to visit a site, as a visitor would](../diagrams/mon-03-probe.svg)

```yaml
  - job_name: sites
    metrics_path: /probe
    params:
      module: [http_2xx]                 # https_2xx in the lab
    static_configs:
      - targets: ["http://web:8080"]
    relabel_configs:                     # the same three rules everywhere
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox:9115
```

| Metric | Means |
| --- | --- |
| `probe_success` | 1 = the visit worked, 0 = it failed |
| `probe_http_status_code` | the answer; 0 = none |
| `probe_duration_seconds` | how long the visit took |
| `probe_ssl_earliest_cert_expiry` | when the certificate expires (Unix time) |

A failed probe says why in **Blackbox's log**: `msg="Probe failed"`, then the error.

## 7. Alloy ([Step 8](MONITORING.md#step-8--alloy-the-agent))

![Alloy's file, read as two pipes: read, label, push](../diagrams/mon-05-alloy-pipes.svg)

**Components** joined by `forward_to`: read → label → push.

| Pipe | Components |
| --- | --- |
| numbers | `prometheus.exporter.unix` → `prometheus.scrape` → `prometheus.remote_write` (`external_labels = {host = …}`) |
| logs | `discovery.docker` (`filter` on the project) → `discovery.relabel` (`container`) → `loki.source.docker` → `loki.write` |

Its page `:12345`: every component green? **Graph** draws the pipes; a red one shows its error.

## 8. LogQL ([Step 9](MONITORING.md#step-9--loki-and-logql-the-logs))

![A LogQL query: labels choose the streams, then the text is filtered](../diagrams/mon-06-logql.svg)

| Query | Gives |
| --- | --- |
| `{container="c"}` | every line of a container: **a selector first, always** |
| `{host="h"} \|= "error"` | lines containing `error` |
| `{host="h"} != "debug"` | lines not containing `debug` |
| `{host="h"} \|~ "(?i)timeout\|refused"` | lines matching a regex, any case |
| `sum by (container) (count_over_time({host="h"}[5m]))` | lines per container, last 5 min |

Loki indexes **labels only**. Labels with few values (`host`, `container`, `job`); never an ID, an IP or a user.

```powershell
curl.exe -s localhost:3100/loki/api/v1/labels                    # the labels Loki knows
curl.exe -s localhost:3100/loki/api/v1/label/container/values    # the values of one label
```

## 9. Alerts ([Step 10](MONITORING.md#step-10--alert-rules-and-alertmanager))

![The life of an alert, from a rule to a message](../diagrams/mon-04-alert-life.svg)

| In `rules.yml` | Means |
| --- | --- |
| `alert: SiteDown` | the label `alertname` |
| `expr: probe_success == 0` | PromQL: **each series returned = one alert** |
| `for: 1m` | true that long → **firing**; before → **pending** |
| `labels: severity: critical` | for routing in Alertmanager |
| `annotations: summary: "{{ $labels.instance }} …"` | the message's text |

| In `alertmanager.yml` | Means |
| --- | --- |
| `receiver: nobody` | who is told (a receiver with no address = nobody) |
| `group_by: [alertname]` | same name → **one** message |
| `group_wait: 10s` | wait for others before the first message |
| `group_interval: 1m` | wait before telling about new alerts of a group already sent |
| `repeat_interval: 4h` | send again while still firing |
| `email_configs:` · `slack_configs:` · `webhook_configs:` | real receivers; `send_resolved: true` for a "resolved" message |

```powershell
$am = "--alertmanager.url=http://localhost:9093"
docker compose exec alertmanager amtool alert query $am
docker compose exec alertmanager amtool silence add instance=http://nothing-here:8080 --duration=2h --author=me --comment="known" $am
docker compose exec alertmanager amtool silence query $am
docker compose exec alertmanager amtool silence expire <ID> $am
```

A **silence** mutes the message, not the problem: Prometheus still sees the alert firing. On the page: **New
Silence**; tick **Silenced** to see muted alerts.

## 10. Grafana ([Step 11](MONITORING.md#step-11--grafana-one-page-for-everything))

![Grafana keeps nothing: it reads three data sources and draws them](../diagrams/mon-11-grafana.svg)

| To | Where |
| --- | --- |
| see the data sources | ☰ › **Connections › Data sources** |
| ask one question | ☰ › **Explore** › data source › **Builder → Code** › run (**Shift+Enter**) |
| make a dashboard | ☰ › **Dashboards**, **New › New dashboard** › **Panel** › **Configure visualization** |
| choose a drawing | **Time series** · **Stat** · **Logs** · **Table** |
| see a dashboard's JSON | edit mode › **{ }** (**Edit as code**) |

Provisioning: `/etc/grafana/provisioning/datasources/*.yml` creates the data sources at start; the lab also loads its
dashboard JSON from git the same way.

## 11. What to watch, what to alert on ([Step 12](MONITORING.md#step-12--what-to-watch-and-what-to-alert-on))

![A graph or an alert? Two questions decide](../diagrams/mon-12-watch.svg)

| Golden signal | Question |
| --- | --- |
| **latency** | how long does an answer take? |
| **traffic** | how many requests per second? |
| **errors** | how many fail? |
| **saturation** | how full is the machine? |

| Alert on | Not on |
| --- | --- |
| site down for 2 min | CPU at 90 % for 10 s |
| disk over 85 % for 10 min | one error line |
| certificate expires in 14 days | certificate expires in 1 hour |
| no numbers from a VM for 5 min | anything without `for:` |

Retention: Prometheus 15 days by default; the lab keeps 30 days of numbers (5 GB at most) and 14 days of logs.

## 12. Playground → lab ([Step 13](MONITORING.md#step-13--how-the-lab-uses-all-of-this))

![The same six tools: on your PC, and in the lab](../diagrams/mon-07-lab.svg)

| Playground | Lab ([`applab`](APPLAB.md)) |
| --- | --- |
| one Compose project | `compose/ops` in `/opt/ops` on `applab`, by the job `ops:apply` |
| Alloy pushes to `prometheus:9090` | one Alloy per VM, pushing to `applab`:9090 and :3100 over the private network |
| `host="my-pc"` | `host="app-staging"`, `host="app-demo"`… |
| `http_2xx`, two fixed targets | `https_2xx`; `targets/sites.json` written from `site.env` and `clients/` |
| `SiteDown` | + `CertificateExpiresSoon`, `HostSilent`, `DiskAlmostFull`, `MemoryAlmostFull`, backups, replicas |
| `up == 0` | `HostSilent`: seen in the last 24 h, silent now |
| receiver `nobody` | `nobody` too; a real one keeps its secret on `applab`, never in git |
| Grafana on `127.0.0.1:3000` | `https://grafana.example.com`, through the gateway; dashboard **App Lab: sites and VMs** |

## 13. When it goes wrong ([Step 14](MONITORING.md#step-14--mistakes-every-beginner-makes))

| Symptom | First thing to do |
| --- | --- |
| a target `DOWN` in Target health | read its **Error** column: a name, a port, a path |
| `UP`, but the site is down | read `probe_success`, not `up` |
| no `node_…` numbers | `:12345`: a red component? |
| no logs in Loki | folder not named `monitoring-101`, or the container printed nothing yet |
| `Ingester not ready` | wait 15 s |
| LogQL refused | start with a selector `{…}` |
| an alert never fires | Prometheus **Alerts**: still pending? does `expr` return something in **Query**? |
| an alert fires, no message | silenced? which `receiver`? |
| a change of `prometheus.yml` ignored | `docker compose restart prometheus`, then `docker compose logs prometheus` |
| a line that only climbs | a counter: wrap it in `rate()` |
| Prometheus or Loki slow, out of memory | a label with too many values |

```powershell
docker compose up -d                       # start, or apply a changed compose.yml
docker compose ps                          # what runs
docker compose logs -f prometheus          # a tool's own log
docker compose restart prometheus          # read its files again
docker compose stop web; docker compose start web    # break the site, repair it
docker compose down -v                     # delete everything, data included
```

## 14. Six rules

1. 🌐 **A probe from outside** for every site: it is what the customer sees.
2. 📈 **`rate()` on counters**, never their raw value.
3. ⏱️ **Every alert has a `for:`**, and needs a person to act.
4. 🏷️ **Labels with few values**: never an ID, an IP, a user.
5. 🔒 **Nothing open to the internet**, no secret in git.
6. 📄 **Everything in files**: rules, data sources, dashboards; the server only reads them.
