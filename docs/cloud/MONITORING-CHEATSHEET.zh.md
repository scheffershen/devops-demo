# 监控速查表

[English](MONITORING-CHEATSHEET.md) · **中文** · 教程：[监控入门](MONITORING.zh.md) · 另见：[`applab` 速查表](APPLAB-CHEATSHEET.zh.md) · 下一篇：[虚拟机 `applab` 入门](APPLAB.zh.md)

把[教程](MONITORING.zh.md)的全部内容放在一页上，可以打印出来。每一节都指向讲解它的那一步。图是会动的：圆点沿着箭头移动，一遍遍重演整个过程。版本和实验环境一致：Prometheus 3.15、
Blackbox 0.29、Alertmanager 0.34、Loki 3.6、Alloy 1.21、Grafana 13.2。

![六个工具：谁读取什么，谁保存什么，谁把它展示出来](../diagrams/mon-01-stack.zh.svg)

## 1. 四个问题，六个工具（[第 1 步和第 2 步](MONITORING.zh.md#第-1-步--监控回答什么)）

| 问题 | 数据 | 工具 | 端口 | 保存 |
| --- | --- | --- | --- | --- |
| **它还在吗？** | 探测 | **Blackbox** exporter | 9115 | 什么都不存 |
| **它健康吗？** | 数字 | **Prometheus**（也检查告警规则） | 9090 | 数字 |
| **发生了什么？** | 日志 | **Loki** | 3100 | 日志 |
| **谁必须知道？** | 告警 | **Alertmanager** | 9093 | 静默 |
| 一页看全部 | | **Grafana** | 3000 | 仪表盘、用户 |
| 读取一台机器，再发出去 | | **Alloy**，代理 | 12345 | 什么都不存 |

数字说明**出了问题**，日志说明**为什么**，探测说明**客户看到了什么**。Prometheus **决定**告警，Alertmanager **投递**告警。

## 2. 一个数字（[第 3 步](MONITORING.zh.md#第-3-步--prometheus-里的一个数字指标标签时间序列)）

![一个指标，多条时间序列：每组标签一条，每条一根线](../diagrams/mon-08-series.zh.svg)

```text
prometheus_http_requests_total   {code="200",handler="/"}   0
└─ 指标（结尾是单位）             └─ 标签：是哪一个          └─ 值
```

| 类型 | 像什么 | 怎么读 |
| --- | --- | --- |
| **counter** | 里程表：只增不减，重启后回到 0 | `rate(x[5m])` |
| **gauge** | 温度计：可升可降 | 直接读值 |
| **histogram** | 每个大小区间一个计数器 | `histogram_quantile(0.95, rate(x_bucket[5m]))` |

一个指标 + 一组标签 = 一条**时间序列** = 图上的一条线。**exporter** 把某个东西变成一个 `/metrics` 页面。

## 3. 拉还是推（[第 4 步](MONITORING.zh.md#第-4-步--拉还是推数字怎样到达-prometheus)）

![数字到达 Prometheus 的两种方式：它去拉，或者代理来推](../diagrams/mon-02-pull-push.zh.svg)

| | **拉**（scrape） | **推**（remote write） |
| --- | --- | --- |
| 怎么做 | Prometheus 对一个 **job** 的每个**目标**做 `GET /metrics` | 代理 `POST /api/v1/write` |
| 需要 | Prometheus 能连到每个目标 | `--web.enable-remote-write-receiver` |
| 加上的标签 | `job`、`instance` | 代理加的标签（`host`） |
| 一台机器关机了 | `up == 0` | 一片沉默：对**停掉的**数字告警 |
| 在实验环境中 | HTTPS 探测 | 每台虚拟机，通过它的 Alloy |

## 4. 练习环境（[第 5 步](MONITORING.zh.md#第-5-步--在你的电脑上搭一套小监控)）

![测试环境：七个容器在同一个网络里，五个端口开在 127.0.0.1 上](../diagrams/mon-09-setup.zh.svg)

一个文件夹 **`monitoring-101`**（它的名字就是 Compose 项目名，`config.alloy` 按它过滤），六个文件：

| 文件 | 内容 |
| --- | --- |
| `compose.yml` | 七个容器：`web` + 六个工具；端口只开在 `127.0.0.1` |
| `prometheus.yml` | 抓取间隔、job、规则文件、Alertmanager 的地址 |
| `rules.yml` | 告警规则 `SiteDown` |
| `alertmanager.yml` | 分组和接收者 |
| `config.alloy` | 代理读什么、推到哪里 |
| `grafana.yml` | Grafana 的三个数据源 |

| 页面 | 地址 | 准备好了吗？ |
| --- | --- | --- |
| Prometheus | <http://localhost:9090> | `/-/ready` → `Prometheus Server is Ready.` |
| Alertmanager | <http://localhost:9093> | `/-/ready` → `OK` |
| Alloy | <http://localhost:12345> | `/-/ready` → `Alloy is ready.` |
| Loki | 没有页面 | `/ready` → `ready`（启动后 15 秒） |
| Grafana | <http://localhost:3000>，`admin` / `learn-only` | `/api/health` → `"database": "ok"` |

在 PowerShell 中用 `curl.exe`，不要用 `curl`。在 Docker 里，容器**按服务名**互相访问：`prometheus:9090`、`blackbox:9115`、`loki:3100`。

## 5. PromQL（[第 6 步](MONITORING.zh.md#第-6-步--prometheus-和-promql)）

![一个 PromQL 查询，从里往外读](../diagrams/mon-10-promql.zh.svg)

| 查询 | 得到 |
| --- | --- |
| `up` | `up` 的每条序列：1 = 抓取成功，0 = 失败 |
| `up == 0` | 没有回答的目标 |
| `probe_success{instance="http://web:8080"}` | 按标签取一条序列（`!=`、`=~"re"`、`!~"re"`） |
| `rate(x_total[5m])` | 计数器在 5 分钟内每秒的增长 |
| `sum by (job) (up)` | `job` 每个取值的合计 |
| `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` | 已用内存，% |
| `100 * (1 - node_filesystem_avail_bytes / node_filesystem_size_bytes)` | 已用磁盘，% |
| `(probe_ssl_earliest_cert_expiry - time()) / 86400` | 证书还有几天过期 |
| `max_over_time(x[24h])` · `avg_over_time(x[1h])` | 在一个**区间** `[…]` 上计算 |

Prometheus 的页面：**Query**（Table · Graph）· **Alerts** · **Status › Target health**（`UP` = 抓取成功，不是站点正常）。

## 6. Blackbox（[第 7 步](MONITORING.zh.md#第-7-步--blackbox站点还在吗)）

![一次探测：Prometheus 请 Blackbox 像访客一样去访问网站](../diagrams/mon-03-probe.zh.svg)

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

| 指标 | 意思 |
| --- | --- |
| `probe_success` | 1 = 访问成功，0 = 失败 |
| `probe_http_status_code` | 回答的状态码；0 = 没有回答 |
| `probe_duration_seconds` | 这次访问花了多久 |
| `probe_ssl_earliest_cert_expiry` | 证书过期时间（Unix 时间） |

探测失败的原因写在 **Blackbox 的日志**里：`msg="Probe failed"`，然后是错误。

## 7. Alloy（[第 8 步](MONITORING.zh.md#第-8-步--alloy代理)）

![把 Alloy 的文件读成两条管道：读取、打标签、推送](../diagrams/mon-05-alloy-pipes.zh.svg)

用 `forward_to` 连起来的**组件**：读取 → 打标签 → 推送。

| 管道 | 组件 |
| --- | --- |
| 数字 | `prometheus.exporter.unix` → `prometheus.scrape` → `prometheus.remote_write`（`external_labels = {host = …}`） |
| 日志 | `discovery.docker`（按项目 `filter`）→ `discovery.relabel`（`container`）→ `loki.source.docker` → `loki.write` |

它的页面 `:12345`：每个组件都是绿色吗？**Graph** 画出管道；红色的组件会显示它的错误。

## 8. LogQL（[第 9 步](MONITORING.zh.md#第-9-步--loki-和-logql日志)）

![一个 LogQL 查询：先用标签挑出流，再过滤文字](../diagrams/mon-06-logql.zh.svg)

| 查询 | 得到 |
| --- | --- |
| `{container="c"}` | 一个容器的每一行：**总是先写选择器** |
| `{host="h"} \|= "error"` | 包含 `error` 的行 |
| `{host="h"} != "debug"` | 不包含 `debug` 的行 |
| `{host="h"} \|~ "(?i)timeout\|refused"` | 匹配一个正则的行，不分大小写 |
| `sum by (container) (count_over_time({host="h"}[5m]))` | 最近 5 分钟每个容器的行数 |

Loki **只索引标签**。标签的取值要少（`host`、`container`、`job`）；绝不放 ID、IP 或用户。

```powershell
curl.exe -s localhost:3100/loki/api/v1/labels                    # Loki 认识的标签
curl.exe -s localhost:3100/loki/api/v1/label/container/values    # 一个标签的取值
```

## 9. 告警（[第 10 步](MONITORING.zh.md#第-10-步--告警规则和-alertmanager)）

![一条告警的一生：从一条规则到一条消息](../diagrams/mon-04-alert-life.zh.svg)

| `rules.yml` 中 | 意思 |
| --- | --- |
| `alert: SiteDown` | 标签 `alertname` |
| `expr: probe_success == 0` | PromQL：**返回的每条序列 = 一条告警** |
| `for: 1m` | 为真这么久 → **firing**；在此之前 → **pending** |
| `labels: severity: critical` | 供 Alertmanager 路由使用 |
| `annotations: summary: "{{ $labels.instance }} …"` | 消息的文字 |

| `alertmanager.yml` 中 | 意思 |
| --- | --- |
| `receiver: nobody` | 通知谁（没有地址的接收者 = 没人） |
| `group_by: [alertname]` | 同名告警 → **一条**消息 |
| `group_wait: 10s` | 发第一条消息前等一等别的告警 |
| `group_interval: 1m` | 已经发过的组，等这么久才通知组里的新告警 |
| `repeat_interval: 4h` | 仍在触发时再发一次 |
| `email_configs:` · `slack_configs:` · `webhook_configs:` | 真正的接收者；`send_resolved: true` 会发"已解决"消息 |

```powershell
$am = "--alertmanager.url=http://localhost:9093"
docker compose exec alertmanager amtool alert query $am
docker compose exec alertmanager amtool silence add instance=http://nothing-here:8080 --duration=2h --author=me --comment="known" $am
docker compose exec alertmanager amtool silence query $am
docker compose exec alertmanager amtool silence expire <ID> $am
```

**静默**让消息安静，问题还在：Prometheus 仍然看到告警在触发。在页面上：**New Silence**；勾选 **Silenced** 可以看到被静默的告警。

## 10. Grafana（[第 11 步](MONITORING.zh.md#第-11-步--grafana一页看全部)）

![Grafana 什么都不保存：它读取三个数据源，然后画出来](../diagrams/mon-11-grafana.zh.svg)

| 要做的事 | 在哪里 |
| --- | --- |
| 看数据源 | ☰ › **Connections › Data sources** |
| 问一个问题 | ☰ › **Explore** › 数据源 › **Builder → Code** › 运行（**Shift+Enter**） |
| 做一个仪表盘 | ☰ › **Dashboards**，**New › New dashboard** › **Panel** › **Configure visualization** |
| 选一种画法 | **Time series** · **Stat** · **Logs** · **Table** |
| 看仪表盘的 JSON | 编辑模式 › **{ }**（**Edit as code**） |

Provisioning：`/etc/grafana/provisioning/datasources/*.yml` 在启动时创建数据源；实验环境也用同样的方式从 git 加载它的仪表盘 JSON。

## 11. 该看什么，该对什么告警（[第 12 步](MONITORING.zh.md#第-12-步--该看什么该对什么告警)）

![画成图还是发告警？由两个问题决定](../diagrams/mon-12-watch.zh.svg)

| 黄金信号 | 问题 |
| --- | --- |
| **延迟** | 一个回答要多久？ |
| **流量** | 每秒多少请求？ |
| **错误** | 多少失败了？ |
| **饱和度** | 机器有多满？ |

| 要告警 | 不要告警 |
| --- | --- |
| 站点挂了 2 分钟 | CPU 到 90 % 持续 10 秒 |
| 磁盘超过 85 % 持续 10 分钟 | 一行错误日志 |
| 证书 14 天后过期 | 证书 1 小时后过期 |
| 一台虚拟机 5 分钟没有数字 | 任何没有 `for:` 的规则 |

保留期：Prometheus 默认 15 天；实验环境保留 30 天的数字（最多 5 GB）和 14 天的日志。

## 12. 练习环境 → 实验环境（[第 13 步](MONITORING.zh.md#第-13-步--实验环境怎样用到这一切)）

![同样的六个工具：在你的电脑上，和在实验环境里](../diagrams/mon-07-lab.zh.svg)

| 练习环境 | 实验环境（[`applab`](APPLAB.zh.md)） |
| --- | --- |
| 一个 Compose 项目 | `applab` 上 `/opt/ops` 里的 `compose/ops`，由作业 `ops:apply` 部署 |
| Alloy 推送到 `prometheus:9090` | 每台虚拟机一个 Alloy，通过私有网络推送到 `applab` 的 :9090 和 :3100 |
| `host="my-pc"` | `host="app-staging"`、`host="app-demo"`…… |
| `http_2xx`，两个固定目标 | `https_2xx`；`targets/sites.json` 由 `site.env` 和 `clients/` 生成 |
| `SiteDown` | 再加上 `CertificateExpiresSoon`、`HostSilent`、`DiskAlmostFull`、`MemoryAlmostFull`、备份、副本数 |
| `up == 0` | `HostSilent`：最近 24 小时见过，现在沉默 |
| 接收者 `nobody` | 也是 `nobody`；真正的接收者把密钥放在 `applab` 上，绝不进 git |
| Grafana 在 `127.0.0.1:3000` | `https://grafana.example.com`，经过网关；仪表盘 **App Lab: sites and VMs** |

## 13. 出问题时（[第 14 步](MONITORING.zh.md#第-14-步--每个初学者都会犯的错误)）

| 症状 | 先做什么 |
| --- | --- |
| Target health 里一个目标是 `DOWN` | 读它的 **Error** 列：一个名字、一个端口、一个路径 |
| `UP`，但站点挂了 | 看 `probe_success`，不是 `up` |
| 没有 `node_…` 数字 | `:12345`：有红色的组件吗？ |
| Loki 里没有日志 | 文件夹名不是 `monitoring-101`，或者容器还什么都没打印 |
| `Ingester not ready` | 等 15 秒 |
| LogQL 被拒绝 | 先写一个选择器 `{…}` |
| 告警一直不触发 | Prometheus **Alerts**：还在 pending？`expr` 在 **Query** 里有返回结果吗？ |
| 告警触发了，没有消息 | 被静默了吗？用的是哪个 `receiver`？ |
| 改了 `prometheus.yml` 不生效 | `docker compose restart prometheus`，再看 `docker compose logs prometheus` |
| 一条只会往上爬的线 | 那是计数器：套上 `rate()` |
| Prometheus 或 Loki 变慢、内存耗尽 | 某个标签的取值太多 |

```powershell
docker compose up -d                       # 启动，或者应用改过的 compose.yml
docker compose ps                          # 什么在运行
docker compose logs -f prometheus          # 一个工具自己的日志
docker compose restart prometheus          # 重新读取它的文件
docker compose stop web; docker compose start web    # 弄坏站点，再修好它
docker compose down -v                     # 删除一切，包括数据
```

## 14. 六条规则

1. 🌐 每个站点都要有**外部探测**：那就是客户看到的。
2. 📈 **对计数器用 `rate()`**，绝不看它的原始值。
3. ⏱️ **每条告警都有 `for:`**，并且需要一个人去处理。
4. 🏷️ **标签的取值要少**：绝不放 ID、IP、用户。
5. 🔒 **什么都不对互联网开放**，git 里没有密钥。
6. 📄 **一切都写在文件里**：规则、数据源、仪表盘；服务器只读取它们。
