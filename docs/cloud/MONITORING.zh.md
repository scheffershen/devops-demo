# 监控入门：Prometheus、Blackbox、Alertmanager、Loki、Grafana、Alloy

[English](MONITORING.md) · **中文** · 速查表：[MONITORING-CHEATSHEET.zh.md](MONITORING-CHEATSHEET.zh.md) · 实验环境自己的监控：[虚拟机 `applab` 入门](APPLAB.zh.md) · 另见：[VMware vSphere 入门](VSPHERE.zh.md) · 返回 [把实验环境的站点装到 vSphere](CLOUD.zh.md)

一个没人盯着的站点会悄无声息地坏掉：第一个发现的是客户。**监控**就是替你盯着的一组工具：它们保存每台机器的数字、每个程序的日志，
每隔几秒访问一次每个站点，出问题时通知某个人。本页从零讲解实验环境为此使用的六个工具，写给一个都没用过的人。你会在自己的电脑上，
一个文件一个文件地搭起一套小监控，看着它工作：数字、日志、一个被探测的站点、一条告警被触发、被静默、被解决。

你只需要 **Docker Desktop** 和一个编辑器：不需要虚拟机，不需要账号，不需要实验环境。认识了这六个工具之后，
[虚拟机 `applab` 入门](APPLAB.zh.md)会带你看实验环境真正的监控：同样的六个工具，规模更大。

| 步骤 | 你学到 | 你要做的 |
| --- | --- | --- |
| 1 | 监控回答的四个问题 | 阅读 |
| 2 | 六个工具，以及谁做什么 | 阅读 |
| 3 | Prometheus 里的一个数字：指标、标签、时间序列 | 读一个 `/metrics` 页面 |
| 4 | 拉还是推：数字怎样到达 Prometheus | 阅读 |
| 5 | 在你的电脑上搭一套小监控 | 写六个文件，启动它 |
| 6 | Prometheus 和 PromQL | 向它提问 |
| 7 | Blackbox：站点还在吗？ | 探测一个正常的站点和一个不存在的站点 |
| 8 | Alloy：代理 | 看你机器的数字到达 |
| 9 | Loki 和 LogQL：日志 | 找出一次探测失败的原因 |
| 10 | 告警规则和 Alertmanager | 触发一条告警，静默它，解决它 |
| 11 | Grafana：一页看全部 | 登录、探索、做一个面板 |
| 12 | 该看什么，该对什么告警 | 阅读 |
| 13 | 实验环境怎样用到这一切 | 阅读 |
| 14 | 每个初学者都会犯的错误 | 留着以后查 |
| 15 | 一页看完全部内容 | [速查表](MONITORING-CHEATSHEET.zh.md) |

**怎么读这一页。** 图是会动的：圆点沿着箭头移动，一遍遍重演整个过程。每张图的底部说明它的颜色代表什么。名为**行号**的表格指向编辑器里显示的行号。
每一步都以一个**速查**框结束；第 15 步和[速查表页面](MONITORING-CHEATSHEET.zh.md)把它们汇总在一起。

**测试了什么。** 第 5 步到第 11 步在一台装了 Docker Desktop 的 Windows 电脑上真实运行过，文件和本页写的完全一样，镜像版本和实验环境相同：
本页的每段输出都来自这些运行。你的时间、ID 和数字会不一样。

---

## 第 1 步 — 监控回答什么

监控回答四个问题，每个问题有自己的一种数据：

| 问题 | 数据 | 例子 | 工具 |
| --- | --- | --- | --- |
| **它还在吗？** | **探测**：像客户一样访问站点 | `https://demo.example.com` 在 0.07 秒内回答了 `200` | Blackbox |
| **它健康吗？** | **数字**，一遍又一遍地测量 | 内存用了 14 %；磁盘满了 62 % | Prometheus |
| **发生了什么？** | **日志**：程序打印的那些行 | `level=ERROR msg="Probe failed"` | Loki |
| **谁必须知道？** | **告警**：一条持续为真太久的规则 | `SiteDown` 持续 1 分钟 → 一条消息 | Alertmanager |

数字说明**出了**问题；日志说明**为什么**。探测说明客户看到了什么，不管原因是什么。有了告警，就没人需要一直盯着屏幕：监控替你看着，
只在需要时才叫人。

还有一个工具 **Grafana**，把这一切显示在一个网页上；另一个工具 **Alloy** 是**代理**：每台机器上的一个小程序，读取机器的数字和日志，
再把它们发出去。

> **速查 — 第 1 步**
> - ❓ **在吗？** 探测 · **健康吗？** 数字 · **发生了什么？** 日志 · **谁必须知道？** 告警
> - 🔢 数字说明**出了问题**，📜 日志说明**为什么**，🌐 探测说明**客户看到了什么**

---

## 第 2 步 — 六个工具，以及谁做什么

![六个工具：谁读取什么，谁保存什么，谁把它展示出来](../diagrams/mon-01-stack.zh.svg)

| 工具 | 出自 | 一句话说明它的工作 | 保存数据吗？ | 端口 |
| --- | --- | --- | --- | --- |
| **Prometheus** | Prometheus 项目（CNCF） | 保存**数字**，每隔几秒检查一次**告警规则** | 是：一个时间序列数据库 | 9090 |
| **Blackbox** exporter | Prometheus 项目 | Prometheus 要求时去**访问**一个站点，用数字回答这次访问的情况 | 否 | 9115 |
| **Alertmanager** | Prometheus 项目 | 接收 Prometheus 的**告警**，分组、静默，再发给人 | 只保存它的静默 | 9093 |
| **Loki** | Grafana Labs | 保存**日志**，按标签找到日志行 | 是 | 3100 |
| **Alloy** | Grafana Labs | **代理**：读取机器的数字和容器的日志，**推送**给 Prometheus 和 Loki | 否 | 12345 |
| **Grafana** | Grafana Labs | 人打开的那个**网页**：图表、日志和告警并排显示 | 只保存它的仪表盘和用户 | 3000 |

从图里记住三件事：

1. **两个仓库**：Prometheus 存数字，Loki 存日志。其他工具要么从它们读，要么往它们写。
2. **Grafana 不保存任何数据**：每次你打开一个页面，它都去问 Prometheus、Loki 和 Alertmanager。它把这几个来源叫作**数据源**。
3. **告警由 Prometheus 决定**（它检查规则），**由 Alertmanager 投递**（它决定通知谁、什么时候通知）。两个程序，两份工作。

六个工具都是免费开源的；每个都作为一个容器运行。

> **速查 — 第 2 步**
> - 🗄️ **Prometheus** 数字 + 规则 · **Loki** 日志：两个仓库
> - 🌐 **Blackbox** 访问站点 · 🕵️ **Alloy** 每台机器上的代理
> - 🚨 **Alertmanager** 投递告警 · 📊 **Grafana** 显示一切，什么都不保存

---

## 第 3 步 — Prometheus 里的一个数字：指标、标签、时间序列

![一个指标，多条时间序列：每组标签一条，每条一根线](../diagrams/mon-08-series.zh.svg)

Prometheus 监视的每个程序都在一个网页上展示自己的数字，通常在 `/metrics`，是纯文本。下面是 Prometheus 自己的页面
`http://localhost:9090/metrics` 中的四行（你会在第 5 步打开它）：

```text
# HELP prometheus_http_requests_total Counter of HTTP requests.
# TYPE prometheus_http_requests_total counter
prometheus_http_requests_total{code="200",handler="/"} 0
prometheus_http_requests_total{code="200",handler="/-/healthy"} 0
```

从左往右读一行：

```text
prometheus_http_requests_total   {code="200",handler="/"}   0
└─ 指标名                         └─ 标签                    └─ 值
```

| 词 | 意思 | 这里 |
| --- | --- | --- |
| **指标**（metric） | 被测量的东西的名字；按习惯以单位结尾：`_seconds`、`_bytes`、`_total` | `prometheus_http_requests_total` |
| **标签**（label） | 一个 `name="value"` 对，说明是**哪一个**：哪个页面、哪个站点、哪台机器 | `handler="/"` |
| **样本**（sample） | 某一时刻的一个值 | `0`，在 09:40:15 |
| **时间序列**（time series） | 一个指标加上一组确定的标签，每 15 秒测一次：**图上的一条线** | 对 `/` 的、回答为 `200` 的请求 |

所以一个指标通常是**很多条**时间序列：每种标签组合一条。`prometheus_http_requests_total` 对每个页面、每个响应码各有一条。

**三种指标。** `# TYPE` 这一行说明是哪一种：

| 类型 | 像什么 | 例子 | 你怎么读它 |
| --- | --- | --- | --- |
| **counter**（计数器） | 汽车的里程表：只增不减（程序重启时回到 0） | 处理过的请求、发送的字节、错误 | `rate(…[5m])`：它增长得多快 |
| **gauge**（仪表） | 温度计：可升可降 | 空闲内存、温度、`probe_success` | 直接读它的值 |
| **histogram**（直方图） | 很多个计数器，每个大小区间一个 | 请求耗时：多少个在 0.1 秒以内，多少个在 0.5 秒以内…… | `histogram_quantile(…)` |

计数器的原始值几乎从来不是你想要的："启动以来共 1 042 397 个请求"什么也说明不了；"现在每秒 12 个请求"就说明了很多。这正是
`rate()` 给出的（第 6 步）。

**Exporter。** 一个不会说 Prometheus 语言的程序需要一个翻译：**exporter**，它读取这个程序，把它的数字展示在一个 `/metrics` 页面上。
Blackbox 就是一个（它把一次访问变成数字）；Alloy 内置了一个读机器的 exporter（`prometheus.exporter.unix`，单独运行时叫
`node_exporter`）。

> **速查 — 第 3 步**
> - 🔢 **metric{labels} value**：一组标签 = 一条**时间序列** = 图上的一条线
> - 📈 **counter** 只增不减 → 用 `rate()` 读 · **gauge** 可升可降 → 直接读值
> - 🔌 **exporter**：把某个东西变成一个 `/metrics` 页面

---

## 第 4 步 — 拉还是推：数字怎样到达 Prometheus

![数字到达 Prometheus 的两种方式：它去拉，或者代理来推](../diagrams/mon-02-pull-push.zh.svg)

**拉（scrape，抓取）。** 这是 Prometheus 自己的方式。它每 15 秒读取列表上每个**目标**（target）的 `/metrics` 页面，把读到的存起来。
每读一次叫一次 **scrape**。同一类目标组成的列表是一个 **job**：标签 `job` 和 `instance`（目标的地址）会加到每个数字上，所以你总能知道
一个数字从哪里来。

拉模式附送一样东西：每次抓取之后，Prometheus 写下 `up{job="…", instance="…"}`，目标回答了是 **1**，没回答是 **0**。
一个死掉的程序没法说自己死了；`up == 0` 替它说。

**推（remote write，远程写入）。** 数字旁边的一个代理自己把它们发给 Prometheus：`POST /api/v1/write`。只有用
`--web.enable-remote-write-receiver` 启动时，Prometheus 才接受。当 Prometheus **连不到**这些机器时，推是正确的选择：在防火墙后面、
在私有网络里，或者只是你不想每台机器都开一个端口。代价是：关机的机器什么都不发，也没有任何东西替它写 `up = 0`。必须有一条规则发现
数字**停了**（实验环境的 `HostSilent`，第 13 步）。

| | 拉 | 推 |
| --- | --- | --- |
| 谁发起 | Prometheus | 代理 |
| 谁必须连到谁 | Prometheus → 每个目标 | 每个代理 → Prometheus |
| 一台机器关机了 | `up = 0` | 一片沉默：要盯住消失的数字 |
| 在本练习中 | Prometheus 自己、Blackbox 的探测 | Alloy 读到的机器数字 |
| 在实验环境中 | 站点的 HTTPS 探测 | 每台虚拟机，通过它的 Alloy |

> **速查 — 第 4 步**
> - ⬇️ **拉** = **scrape**：Prometheus 读取一个 **job** 里每个**目标**的 `/metrics` · 附送 `up`（1 / 0）
> - ⬆️ **推** = **remote write**：代理 POST 到 `/api/v1/write` · 需要 `--web.enable-remote-write-receiver`
> - 🔕 推模式下，关机的机器是**沉默的**：对消失的数字告警

---

## 第 5 步 — 在你的电脑上搭一套小监控

![测试环境：七个容器在同一个网络里，五个端口开在 127.0.0.1 上](../diagrams/mon-09-setup.zh.svg)

你在一个文件夹里写六个小文件，Docker Compose 启动这六个工具，外加一个被监视的站点。在**你的电脑**上，在 PowerShell 中：

```powershell
mkdir $HOME\monitoring-101
cd $HOME\monitoring-101
code .        # 或者用任意编辑器打开这个文件夹
```

文件夹的名字很重要：Docker Compose 用它给项目命名（`monitoring-101`），Alloy 用这个名字找到要读日志的容器（第 8 步）。

创建下面六个文件，每个文件的名字必须和显示的完全一样，再把内容粘进去。每个文件在它对应工具的那一步里讲解。文件里的注释保留英文，
这样行号和英文版一致。

**`compose.yml`**：七个容器。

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

**`prometheus.yml`**：Prometheus 抓取什么，检查哪些规则，把告警发到哪里。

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

**`rules.yml`**：一条告警规则。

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

**`alertmanager.yml`**：告警怎样分组，谁来接收。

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

**`config.alloy`**：代理读什么，发到哪里。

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

**`grafana.yml`**：Grafana 的三个数据源。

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

全部启动（第一次 Docker 要下载镜像：需要几分钟）：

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

每个工具都能回答一个"准备好了吗"的问题（在 PowerShell 里写 `curl.exe`，不要写 `curl`）：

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

Loki 还要大约 15 秒；再问一次它就回答 `ready`。Blackbox 在你的电脑上没有端口：只有 Prometheus 在 Docker 的网络里和它说话。

**`compose.yml`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 3–12 | `web:` … `node -e …` | 你监视的站点：十行 Node.js，在 8080 端口回答 `hello`，每次访问打印一行日志 |
| 15, 25, 28, 35, 40, 48 | `image: prom/prometheus:v3.15.1` … | 版本和实验环境相同；固定版本，从不用 `latest`，所以重启永远不会换掉程序 |
| 18 | `--web.enable-remote-write-receiver` | 允许 Alloy **推送**数字（第 4 步） |
| 19, 30, 37, 42, 51 | `ports: ["127.0.0.1:9090:9090"]` | 页面**只有你的电脑**能访问：`127.0.0.1`，不是整个网络 |
| 21–22, 32, 44, 53 | `./prometheus.yml:/etc/prometheus/prometheus.yml:ro` | 每个工具从这个文件夹读自己的文件，只读（`:ro`） |
| 36 | `-config.file=/etc/loki/local-config.yaml` | Loki 的镜像自带一个单机用的文件；实验环境自己写了一个（`loki.yml`） |
| 45 | `/var/run/docker.sock:…:ro` | Alloy 向 Docker 要容器列表和它们的日志 |
| 50 | `GF_SECURITY_ADMIN_PASSWORD: learn-only` | Grafana 用户 `admin` 的密码：在你的电脑上没问题，在服务器上**绝对不行**（实验环境从一个被屏蔽的 CI/CD 变量取得它） |

在 Docker 的网络里，容器**按服务名**互相访问：`prometheus:9090`、`blackbox:9115`、`loki:3100`、`web:8080`。所以文件里写的是
`alertmanager:9093`，而不是 IP 地址。

> **速查 — 第 5 步**
> - 📁 一个文件夹 `monitoring-101`，六个文件：`compose.yml` · `prometheus.yml` · `rules.yml` · `alertmanager.yml` · `config.alloy` · `grafana.yml`
> - ▶️ **`docker compose up -d`**，然后 `docker compose ps`
> - ✅ 准备好了吗？`:9090/-/ready` · `:9093/-/ready` · `:12345/-/ready` · `:3100/ready` · `:3000/api/health`
> - 🔒 端口只开在 `127.0.0.1`；容器之间按**服务名**通信

---

## 第 6 步 — Prometheus 和 PromQL

![一个 PromQL 查询，从里往外读](../diagrams/mon-10-promql.zh.svg)

**`prometheus.yml`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 2 | `scrape_interval: 15s` | 每个目标每 15 秒抓取一次：每条线每 15 秒一个点 |
| 3 | `evaluation_interval: 15s` | 每条告警规则每 15 秒检查一次 |
| 5 | `rule_files:` | 告警规则文件（第 10 步） |
| 7–10 | `alerting:` … `alertmanager:9093` | 触发的告警发到哪里 |
| 13–15 | `job_name: prometheus` … `localhost:9090` | Prometheus 抓取它自己的 `/metrics`：一个只有一个目标的 job |
| 17–29 | `job_name: sites` … | 探测，在第 7 步讲解 |

**看看它的目标。** 打开 <http://localhost:9090>，选择 **Status › Target health**。两个 job，三个目标，全是 `UP`：`prometheus`（一个）
和 `sites`（两个）。Alloy 不在那里：Prometheus 不抓取它，是 Alloy 自己推送。而且 `UP` 的意思是"抓取成功了"，不是"站点正常"：
`http://nothing-here:8080` 也是 `UP`，因为 Blackbox 回答了；站点有没有回答，要看数字（第 7 步）。

**提问。** **Query** 页面只有一个输入框。用 **PromQL**（Prometheus 的查询语言）写一个问题，按 **Execute**，看 **Table**（现在的值）
或 **Graph**（最近一小时）。下面的回答来自测试运行：

```text
up
up{instance="localhost:9090", job="prometheus"}                         1
up{instance="http://web:8080", job="sites"}                             1
up{instance="http://nothing-here:8080", job="sites"}                    1
up{host="my-pc", instance="f7c8af9671a4", job="integrations/unix"}      1
```

只写一个名字，得到这个指标的**所有**时间序列。花括号里的标签只保留其中一部分：

```text
probe_success{job="sites"}
probe_success{instance="http://web:8080", job="sites"}                  1
probe_success{instance="http://nothing-here:8080", job="sites"}         0
```

你每天都会用到的六种写法：

| PromQL | 意思 | 测试中的回答 |
| --- | --- | --- |
| `up` | 指标 `up` 的每一条序列 | 四条序列，全是 `1` |
| `probe_success{instance="http://web:8080"}` | 只要带这个标签的序列（`!=`、正则 `=~`、`!~` 也可以） | `1` |
| `probe_success == 0` | 只要值为 0 的序列：**每条告警的基础** | `nothing-here`，`0` |
| `rate(prometheus_http_requests_total{handler="/-/ready"}[5m])` | 一个**计数器**每秒增长多少，按最近 5 分钟平均 | `0.0035`（你问过几次） |
| `sum by (job) (up)` | 把序列加起来，`job` 的每个值一个结果 | `prometheus 1` · `sites 2` · `integrations/unix 1` |
| `round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))` | 两个标签相同的指标之间做算术：已用内存，单位 % | `14` |

`[5m]` 要的是**最近 5 分钟**的所有点，而不是最后一个点：这叫一个**区间**（range）。`rate()`、`max_over_time()`、`avg_over_time()`
这样的函数接收一个区间，每条序列返回一个值。

> **速查 — 第 6 步**
> - 🧭 **Status › Target health**：每个目标，`UP` 或 `DOWN`，以及它最近的错误
> - 🔎 **Query** 页面：`metric` · `metric{label="v"}` · `=~"regex"` · `metric == 0`
> - 📈 计数器：**`rate(x[5m])`** · 合计：**`sum by (label) (x)`** · 百分比：`100 * a / b`

---

## 第 7 步 — Blackbox：站点还在吗？

![一次探测：Prometheus 请 Blackbox 像访客一样去访问网站](../diagrams/mon-03-probe.zh.svg)

Prometheus 自己没法访问一个站点：它只会读 `/metrics` 页面。**Blackbox** 补上了这个缺口：Prometheus 去读
`http://blackbox:9115/probe?module=http_2xx&target=http://web:8080`，Blackbox 当场访问 `http://web:8080`，再用数字回答这次访问的情况。
叫"黑盒"是因为它**从外面**看站点，就像一个客户，对里面运行着什么一无所知。

**`prometheus.yml` 里的 job `sites`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 18 | `metrics_path: /probe` | 读 `/probe`，不是 `/metrics` |
| 19–20 | `params: module: [http_2xx]` | 加上 `?module=http_2xx`：访问的方式；`http_2xx` = 一个必须回答 2xx 的 `GET`。它随 Blackbox 的镜像自带，还有 `tcp_connect`、`icmp` 等几个 |
| 22 | `targets: ["http://web:8080", "http://nothing-here:8080"]` | 站点；第二个**不存在**，是故意的 |
| 24–25 | `__address__` → `__param_target` | 站点的地址变成请求里的 `?target=…` |
| 26–27 | `__param_target` → `instance` | ……也变成它的数字的标签 `instance`，所以每个站点有自己的线 |
| 28–29 | `__address__` = `blackbox:9115` | 请求本身发给 Blackbox |

这三条 **relabel**（重写标签）规则在每个使用 Blackbox 的 Prometheus 里都一样；原样照抄即可。

测试运行中得到的结果：

| PromQL | `http://web:8080` | `http://nothing-here:8080` | 意思 |
| --- | --- | --- | --- |
| `probe_success` | `1` | `0` | 按模块对"成功"的定义，这次访问成功了 |
| `probe_http_status_code` | `200` | `0` | HTTP 的回答；0 = 完全没有回答 |
| `probe_duration_seconds` | `0.07` | `7.6` | 这次访问花了多久，失败的也算 |

对 HTTPS 站点，Blackbox 还给出 `probe_ssl_earliest_cert_expiry`：站点证书的过期日期。实验环境在过期前 14 天告警（第 13 步）。

站点看得到这些访问。它的日志，每 15 秒一行：

```text
> docker compose logs --no-log-prefix web --tail 3
2026-12-04T09:40:33.642Z GET / Blackbox-Exporter/0.29.1
2026-12-04T09:40:48.643Z GET / Blackbox-Exporter/0.29.1
2026-12-04T09:41:03.642Z GET / Blackbox-Exporter/0.29.1
```

> **速查 — 第 7 步**
> - 🌐 Prometheus → `blackbox:9115/probe?module=…&target=…` → Blackbox 去访问 → 数字返回
> - 🔁 **三条 relabel 规则**：target → `__param_target` → `instance`；地址 → `blackbox:9115`
> - ✅ **`probe_success`** 1/0 · `probe_http_status_code` · `probe_duration_seconds` · `probe_ssl_earliest_cert_expiry`

---

## 第 8 步 — Alloy：代理

![把 Alloy 的文件读成两条管道：读取、打标签、推送](../diagrams/mon-05-alloy-pipes.zh.svg)

**Alloy** 运行在它监视的东西旁边（在实验环境里，每台虚拟机一个）。它读取、打标签、转发。它的文件由**组件**（component）组成：
带类型和名字的块，`prometheus.scrape "machine" { … }`，每个只做一件事。一个组件用 **`forward_to`** 或者直接引用名字
（`discovery.docker.containers.targets`）把输出交给下一个：把这个文件当成一串管道来读。

**`config.alloy`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 2 | `prometheus.exporter.unix "machine" { }` | 内置的机器 exporter：CPU、内存、磁盘、网络（Alloy 里的 `node_exporter`） |
| 4–8 | `prometheus.scrape "machine"` | 每 15 秒抓取这个 exporter，`forward_to` 下一个块 |
| 10–15 | `prometheus.remote_write "main"` | 把数字**推送**给 Prometheus，并给它们全部加上标签 `host="my-pc"` |
| 18–24 | `discovery.docker "containers"` | 向 Docker 要容器列表，**只要**项目 `monitoring-101` 的 |
| 26–33 | `discovery.relabel "containers"` | Docker 把容器叫作 `/monitoring-101-web-1`；去掉 `/`，存为标签 `container` |
| 35–40 | `loki.source.docker "containers"` | 通过 Docker 读这些容器的日志，加上 `host="my-pc"` |
| 42–46 | `loki.write "main"` | 把日志行**推送**给 Loki |

**看它的管道。** 打开 <http://localhost:12345>：Alloy 的页面列出每个组件，健康的是绿色，**Graph** 画出它们怎样连接。出错的组件是红色，
错误就显示在那里；数字或日志缺失时，这是第一个要看的地方。

**看你机器的数字。** 在 Prometheus 的 **Query** 页面：

```text
round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))
{host="my-pc", instance="f7c8af9671a4", job="integrations/unix"}     14
```

每个 `node_…` 指标都来自 Alloy。在 Docker Desktop 上，"这台机器"是 Docker Desktop 运行的那台小 Linux 虚拟机，而不是 Windows 本身；
在真正的服务器上就是服务器。实验环境把宿主机的 `/proc`、`/sys` 和 `/` 交给 Alloy，让它读的是虚拟机而不是它自己的容器
（[`applab`，第 6 步](APPLAB.zh.md#第-6-步--alloy每台虚拟机的代理)）。

> **速查 — 第 8 步**
> - 🕵️ Alloy = 用 **`forward_to`** 连起来的**组件**：读取 → 打标签 → 推送
> - 🔢 `prometheus.exporter.unix` → `prometheus.scrape` → `prometheus.remote_write`
> - 📜 `discovery.docker` → `discovery.relabel` → `loki.source.docker` → `loki.write`
> - 🩺 它的页面 `:12345`：每个组件都是绿色吗？**Graph** 显示管道

---

## 第 9 步 — Loki 和 LogQL：日志

![一个 LogQL 查询：先用标签挑出流，再过滤文字](../diagrams/mon-06-logql.zh.svg)

**Loki** 保存日志行，并按**标签**找到它们，而不是按其中的文字。每一行带着几个标签到达（这里是 `container` 和 `host`，来自 Alloy）；
Loki 只给标签建索引，文字本身压缩保存。这就是 Loki 便宜的原因，也是它的查询总是**从标签开始**的原因。

问 Loki 它认识哪些标签，以及标签的取值：

```text
> curl.exe -s localhost:3100/loki/api/v1/labels
{"status":"success","data":["container","host","service_name"]}
> curl.exe -s localhost:3100/loki/api/v1/label/container/values
{"status":"success","data":["monitoring-101-alertmanager-1","monitoring-101-alloy-1","monitoring-101-blackbox-1","monitoring-101-grafana-1","monitoring-101-loki-1","monitoring-101-prometheus-1","monitoring-101-web-1"]}
```

正是这个项目的七个容器，也只有它们：`config.alloy` 的过滤条件把你的其他容器排除在外。`service_name` 是 Loki 自己加的。

**LogQL** 是 Loki 的查询语言，故意设计得像 PromQL：

| LogQL | 意思 |
| --- | --- |
| `{container="monitoring-101-web-1"}` | 这个容器的每一行：**选择器，总是写在最前面**，放在花括号里 |
| `{host="my-pc"} \|= "error"` | **包含** `error` 的行（`!=` 不包含，`\|~` 匹配正则，`!~` 不匹配正则） |
| `{container="monitoring-101-blackbox-1"} \|= "nothing-here"` | 为什么对那个不存在的站点的探测失败了 |
| `sum by (container) (count_over_time({host="my-pc"}[5m]))` | 最近 5 分钟**每个容器的行数**：把日志变成数字 |

你会在 Grafana 里读日志（第 11 步）；下面是第三个查询在测试运行中的回答：

```text
time=2026-12-04T09:52:34.185Z level=ERROR source=handler.go:140 msg="Probe failed" module=http_2xx target=http://nothing-here:8080 duration_seconds=8.002651
time=2026-12-04T09:52:34.185Z level=ERROR source=http.go:408 msg="Error resolving address" module=http_2xx target=http://nothing-here:8080 err="lookup nothing-here on 127.0.0.11:53: server misbehaving"
```

就是这样：数字说明探测**失败了**（`probe_success 0`）；日志说明**为什么**：名字 `nothing-here` 解析不了。数字和日志配合使用，正如
第 1 步所说。

**标签：要少，取值也要少。** `host`、`container`、`job`、`env` 是好标签。用户 ID、IP 地址或请求 ID **不是**：每个新值都会产生一个新的
流（stream），Loki（和 Prometheus 一样）在几百万个流下会变慢。这类值请用 `|=` 在文字里搜索。

> **速查 — 第 9 步**
> - 📜 Loki **只索引标签**：查询从 `{label="value"}` 开始
> - 🔎 然后过滤文字：`|= "x"` · `!= "x"` · `|~ "regex"`
> - 🔢 `count_over_time({…}[5m])`：日志 → 数字
> - 🏷️ 标签的**取值要少**；绝不把 ID、IP 或用户放进标签

---

## 第 10 步 — 告警规则和 Alertmanager

![一条告警的一生：从一条规则到一条消息](../diagrams/mon-04-alert-life.zh.svg)

**`rules.yml`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 1–3 | `groups:` `name: sites` `rules:` | 规则按命名的组存放；一个组作为整体被检查 |
| 4 | `alert: SiteDown` | 告警的名字：标签 `alertname` |
| 5 | `expr: probe_success == 0` | 一个 PromQL 查询：**它返回的每条序列就是一条告警** |
| 6 | `for: 1m` | 查询必须连续 1 分钟返回这条序列，告警才**触发**（firing）；在此之前它是**待定**（pending） |
| 7–8 | `labels: severity: critical` | 加在告警上的标签；Alertmanager 可以按它们路由 |
| 9–10 | `annotations: summary:` | 消息的文字；`{{ $labels.instance }}` 会被替换成序列的标签值 |

**`alertmanager.yml`，逐行说明。**

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 2 | `receiver: nobody` | 谁接收告警：这里没人；你在它的页面上看 |
| 3 | `group_by: [alertname]` | 名字相同的告警一起走，放在**一条**消息里：十个站点挂了 = 一条列出十个站点的消息，而不是十条消息 |
| 4 | `group_wait: 10s` | 一个组的第一条告警到达后等 10 秒，以防还有别的跟着来 |
| 5 | `group_interval: 1m` | 已经发出过的组，要等 1 分钟才通知组里的新告警 |
| 6 | `repeat_interval: 4h` | 一直在触发的告警，每 4 小时再发一次 |
| 8–9 | `receivers: - name: nobody` | 一个没有地址的接收者；真正的接收者会加上 `email_configs:`、`slack_configs:`、`webhook_configs:`…… |

**一条告警马上就触发了。** `http://nothing-here:8080` 从一开始就失败。在 <http://localhost:9090/alerts>：组 `sites`，规则 `SiteDown`，
**FIRING (1)**。用 Alertmanager 自己的工具 `amtool` 问它，这个工具就在它的容器里：

```powershell
docker compose exec alertmanager amtool alert query --alertmanager.url=http://localhost:9093
```

```text
Alertname  Starts At                Summary                                   State
SiteDown   2026-12-04 09:40:04 UTC  http://nothing-here:8080 does not answer  active
```

**把真正的站点弄坏。** 停掉它，看着告警走过它的一生：

```powershell
docker compose stop web
```

三十秒后，Prometheus 的 **Alerts** 页面显示 `http://web:8080` 为 **pending**；一分钟后变成 **firing**。Alertmanager 现在有两条告警，
在**同一个**组里，因为它们都叫 `SiteDown`：

```text
Alertname  Starts At                Summary                                   State
SiteDown   2026-12-04 09:40:04 UTC  http://nothing-here:8080 does not answer  active
SiteDown   2026-12-04 09:47:19 UTC  http://web:8080 does not answer           active
```

**把你已经知道的那条静默掉。** `nothing-here` 永远不会回答；一个**静默**（silence）让它安静两小时。在 <http://localhost:9093> 点
**New Silence**，匹配条件写 `instance="http://nothing-here:8080"`，填上时长和说明；或者在 PowerShell 中：

```powershell
docker compose exec alertmanager amtool silence add instance=http://nothing-here:8080 --duration=2h --author=me --comment="this site does not exist" --alertmanager.url=http://localhost:9093
```

```text
2205bc7b-064b-44db-8545-2048568a0369
```

被静默的告警从列表里消失了（在页面上勾选 **Silenced** 可以再看到它）；Prometheus 仍然看到它在触发：静默让消息安静，问题还在。

```text
Alertname  Starts At                Summary                          State
SiteDown   2026-12-04 09:47:19 UTC  http://web:8080 does not answer  active
```

**修好它。** 重新启动站点：

```powershell
docker compose start web
```

下一次探测时 `probe_success` 回到 1，规则对这个站点不再返回任何东西，告警就**解决**（resolved）了：它离开 Prometheus 的页面和
Alertmanager 的列表。真正的接收者如果设置了 `send_resolved: true`，还会收到一条"已解决"的消息。

> **速查 — 第 10 步**
> - 📏 规则 = **`expr`**（PromQL；返回的每条序列 = 一条告警）+ **`for:`** + labels + annotations
> - 🔄 **inactive → pending → firing → resolved**；Prometheus 页面 **Alerts**
> - 📦 Alertmanager：**`group_by`** · `group_wait` · `group_interval` · `repeat_interval` · **receivers**
> - 🔇 **静默**：`:9093` › New Silence，或者 `amtool silence add label=value --duration=2h --comment=…`

---

## 第 11 步 — Grafana：一页看全部

![Grafana 什么都不保存：它读取三个数据源，然后画出来](../diagrams/mon-11-grafana.zh.svg)

**`grafana.yml`，逐行说明。** 放在 `/etc/grafana/provisioning/datasources/` 里的文件会在 Grafana 启动时创建数据源：不用点任何东西，
每台机器上都一样。

| 行号 | 代码 | 意思 |
| --- | --- | --- |
| 3–6 | `name: Prometheus` … `isDefault: true` | 面板没指定数据源时用的那个 |
| 7–9 | `name: Loki` … | 日志 |
| 10–14 | `name: Alertmanager` … `implementation: prometheus` | 告警和静默；`implementation: prometheus` = Prometheus 项目的 Alertmanager |

**登录。** 打开 <http://localhost:3000>，用户 `admin`，密码 `learn-only`（`compose.yml` 第 50 行）。然后
**☰ › Connections › Data sources** 列出这三个数据源，`Prometheus` 标着 `default`。

**Explore：不用搭任何东西就能提问。** **☰ › Explore**，在左上角选一个数据源，把查询编辑器从 **Builder** 切到 **Code**，输入一个查询，
用右上角的蓝色按钮运行（或者按 **Shift+Enter**）：

- Prometheus：`probe_success`：随时间变化的两条线，一条在 1，一条在 0；还有 `web` 被停掉时的那个缺口。
- Loki：`{container="monitoring-101-web-1"}`：Blackbox 的访问，最新的在最上面；中间的空档就是停掉的那段时间。
- Loki：`{container="monitoring-101-blackbox-1"} |= "nothing-here"`：失败的原因，和第 9 步一样。

**做一个你自己的仪表盘。** **仪表盘**（dashboard）是一页**面板**（panel）；一个面板就是一个查询用一种方式画出来。

1. **☰ › Dashboards**，**New › New dashboard**（或者 <http://localhost:3000/dashboard/new>）。
2. 在右侧的 **Add** 窗格里点 **Panel**，再在新面板上点 **Configure visualization**。
3. 数据源选 **Prometheus**；把 **Builder** 切到 **Code**；输入 `probe_success`；点 **Run queries**。
4. 在右侧选择 **Time series**（或者 **Stat**，每个站点一个大数字），给面板起个标题：`Sites up`。
5. **Save**，仪表盘命名为 `My first dashboard`。

再加一个面板 `round(100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))`，第三个面板用 **Logs** 可视化显示
`{host="my-pc"}`，就是一个小而完整的页面：在不在、健不健康、发生了什么。

**仪表盘即代码。** 仪表盘就是 JSON：在编辑模式下，仪表盘右侧的 **{ }** 按钮（**Edit as code**）会显示它。实验环境从不在服务器上用鼠标
拼出它的仪表盘：它把 JSON 放在 git 里，由一个 provisioning 文件在启动时加载，就像这里的 `grafana.yml` 加载数据源一样
（[`applab`，第 10 步](APPLAB.zh.md#第-10-步--grafana你打开的那个页面)）。

> **速查 — 第 11 步**
> - 🔌 **数据源**来自 provisioning 文件：`/etc/grafana/provisioning/datasources/*.yml`
> - 🧪 **Explore**：一个查询，不需要仪表盘 · 切换 **Builder → Code**
> - 📊 **仪表盘** = 面板；面板 = 查询 + 可视化（**Time series**、**Stat**、**Logs**）
> - 💾 仪表盘以 **JSON 放在 git 里**，由 provisioning 加载

---

## 第 12 步 — 该看什么，该对什么告警

![画成图还是发告警？由两个问题决定](../diagrams/mon-12-watch.zh.svg)

**先看症状。** 客户能感受到四件事，也就是 Google SRE 书中的"四个黄金信号"：

| 信号 | 问题 | 典型的 PromQL |
| --- | --- | --- |
| **延迟**（latency） | 一个回答要多久？ | `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))` |
| **流量**（traffic） | 每秒多少请求？ | `sum(rate(http_requests_total[5m]))` |
| **错误**（errors） | 其中多少失败了？ | `sum(rate(http_requests_total{code=~"5.."}[5m]))` |
| **饱和度**（saturation） | 机器有多满？ | 已用内存、磁盘和 CPU，单位 % |

对一个你改不了的站点，从外部探测（Blackbox）是盯住前三个信号最便宜的办法。

**只对需要人马上处理的事告警。** 每条告警都必须对这两个问题回答"是"："对客户来说，是不是有东西坏了或者快要坏了？一个人能不能做点什么？"
如果不是，那它是一张图，不是一条告警。一个每天收到二十条无用告警的团队，不会再去读第二十一条，而那条恰恰是真的。

| 好的告警 | 为什么 | 坏的告警 | 为什么 |
| --- | --- | --- | --- |
| 站点挂了 2 分钟 | 客户看得到 | CPU 到 90 % 持续 10 秒 | 一次构建就会这样；没人受影响 |
| 磁盘超过 85 % 持续 10 分钟 | 它会满；还有时间处理 | 日志里出现一行错误 | 错误总会发生；要对**速率**告警 |
| 证书 14 天后过期 | 有时间从容续期 | 证书 1 小时后过期 | 太晚了，没用 |
| 一台虚拟机 5 分钟没有数字 | 虚拟机或它的代理没了 | 任何没有 `for:` 的规则 | 一秒钟的异常就把人叫醒 |

**数据只保留有用的时长。** 除非另行设置（`--storage.tsdb.retention.time`），Prometheus 保留 15 天；实验环境保留 30 天的数字和 14 天的
日志，并设置了大小上限，磁盘永远不会被写满。

> **速查 — 第 12 步**
> - 🎯 盯住 **延迟 · 流量 · 错误 · 饱和度**；先做外部探测
> - 🚨 只在**有人必须马上处理**时告警；永远带 `for:`；对**速率**告警，而不是对一行日志
> - 🗓️ 设置**保留期**，既按时间**也**按大小

---

## 第 13 步 — 实验环境怎样用到这一切

![同样的六个工具：在你的电脑上，和在实验环境里](../diagrams/mon-07-lab.zh.svg)

实验环境在虚拟机 `applab` 上运行同样的六个工具，版本也相同。变的是规模：很多台虚拟机、HTTPS 站点、真正的规则。

| 在本练习中 | 在实验环境中 | 在哪里读 |
| --- | --- | --- |
| 一个 Compose 项目 | `applab` 上的 `compose/ops/compose.yml`（`/opt/ops`），由作业 `ops:apply` 复制过去 | [`applab`，第 4 步和第 12 步](APPLAB.zh.md#第-4-步--监控在你的电脑上) |
| Alloy 在同一个项目里，推送到 `prometheus:9090` | **每台虚拟机上**一个 Alloy，通过私有网络推送到 `applab` 的 9090 和 3100 端口 | [`applab`，第 6 步](APPLAB.zh.md#第-6-步--alloy每台虚拟机的代理) |
| 标签 `host="my-pc"` | `host="app-staging"`、`host="app-demo"`……：每台虚拟机一个 | |
| 模块 `http_2xx`，两个固定的目标 | 模块 `https_2xx`（必须 HTTPS，检查证书）；列表 `targets/sites.json` 由 `site.env` 和 `clients/` 生成 | [`applab`，第 8 步](APPLAB.zh.md#第-8-步--blackbox站点的-https-探测) |
| 一条规则 `SiteDown` | `SiteDown`、`CertificateExpiresSoon`、`HostSilent`、`DiskAlmostFull`、`MemoryAlmostFull`，以及关于备份和副本数的规则 | [`applab`，第 9 步](APPLAB.zh.md#第-9-步--告警规则和-alertmanager) |
| `up == 0` 可以用 | 虚拟机是**推送**的，所以没有 `up`：`HostSilent` 找的是最近 24 小时见过、但现在沉默的虚拟机 | |
| Loki 自带的文件 | `loki.yml`：保留 14 天，然后删除 | [`applab`，第 7 步](APPLAB.zh.md#第-7-步--loki日志) |
| 接收者 `nobody` | 目前也是 `nobody`：加上邮件或聊天时，它的密钥放在 `applab` 上，绝不放进 git | |
| Grafana 在 `127.0.0.1:3000`，密码写在文件里 | Grafana 在网关后面，地址 `https://grafana.example.com`，密码来自一个被屏蔽的 CI/CD 变量；有一个现成的仪表盘 **App Lab: sites and VMs** | [`applab`，第 10 步](APPLAB.zh.md#第-10-步--grafana你打开的那个页面) |
| 每个端口都在 `127.0.0.1` | 9090 和 3100 只对私有网络开放；3000 对网关开放；9093 在 `127.0.0.1`，通过 SSH 隧道访问 | [`applab`，第 11 步](APPLAB.zh.md#第-11-步--applab-的门以及要保护什么) |

读完本页后，[虚拟机 `applab` 入门](APPLAB.zh.md)就很好读了：它逐行讲解实验环境自己的文件，你会认出其中的每一个块。

> **速查 — 第 13 步**
> - 🏠 同样的六个工具、同样的版本，在 **`applab`** 上；**每台虚拟机一个 Alloy**，推送
> - 🔒 HTTPS 探测（`https_2xx`），用 `HostSilent` 代替 `up`，密钥绝不进 git
> - 📖 下一篇：[虚拟机 `applab` 入门](APPLAB.zh.md)

---

## 第 14 步 — 每个初学者都会犯的错误

| 错误 | 会发生什么 | 正确做法 |
| --- | --- | --- |
| 直接读**计数器**的值 | 一条只会往上爬的线；什么也说明不了 | `rate(x[5m])` |
| 告警没有 **`for:`** | 慢一秒就触发；大家学会了无视告警 | 至少 `for: 1m`；warning 级别更长 |
| 把 ID、IP 或用户当作**标签** | 几百万条序列；Prometheus 或 Loki 变慢，然后内存耗尽 | 标签取值要少；用 `\|=` 搜文字 |
| 把 **Target health** 里的 `UP` 当成"站点正常" | 探测回答了，站点仍然可能挂着 | 看 `probe_success` |
| LogQL 查询**没有选择器** | 被拒绝：Loki 要求先写 `{…}` | `{container="…"} \|= "x"` |
| 对**推送**的机器用 `up == 0` | 永远不会为真：沉默的机器什么都没写下 | 对**停掉的**数字告警（`HostSilent`） |
| 接收者的密码或 webhook **放进 git** | 任何能读仓库的人都拿到了密钥 | 放在服务器上的文件里，或者一个被屏蔽的 CI/CD 变量 |
| Grafana 或 Prometheus **对互联网开放** | 任何人都能读你的数字；Prometheus 没有登录 | `127.0.0.1`、私有网络、带 HTTPS 和登录的网关 |
| 什么都告警 | 一天二十条消息；真正的那条被漏掉 | 对客户能感受到的症状告警；其余的画成图 |
| 没设置保留期 | 磁盘写满，监控和它监视的机器一起倒下 | `retention.time` **和** `retention.size` |
| 在 PowerShell 里用 `curl` | 那是 `Invoke-WebRequest`，选项不一样 | `curl.exe` |

---

## 术语

| 词 | 意思 |
| --- | --- |
| **指标**（metric） | 被测量的东西的名字：`probe_success` |
| **标签**（label） | 说明是哪一个的 `name="value"`：`instance="http://web:8080"` |
| **时间序列**（time series） | 一个指标 + 一组标签：图上的一条线 |
| **样本**（sample） | 某一时刻的一个值 |
| **counter** / **gauge** / **histogram** | 只增不减 / 可升可降 / 按大小区间计数 |
| **target** / **job** / **instance** | 一个要抓取的 `/metrics` 页面 / 同一类目标的列表 / 目标的地址，作为标签 |
| **scrape**（抓取） | Prometheus 读取一个目标的 `/metrics`（拉） |
| **remote write**（远程写入） | 代理把数字发给 Prometheus（推） |
| **exporter** | 把某个东西变成一个 `/metrics` 页面的程序 |
| **探测**（probe） | Blackbox 对一个站点的一次访问，变成数字 |
| **模块**（module） | Blackbox 里的一种探测：`http_2xx`、`https_2xx`、`tcp_connect`…… |
| **relabel** | 存储前重写标签：探测用的那三条规则 |
| **PromQL** / **LogQL** | Prometheus / Loki 的查询语言 |
| **区间**（range） | `[5m]`：最近 5 分钟的点 |
| **告警规则**（alert rule） | 一个 PromQL `expr` + `for:`；它返回的每条序列就是一条告警 |
| **pending** / **firing** / **resolved** | 为真但还不够久 / 在整个 `for:` 期间为真 / 不再为真 |
| **接收者**（receiver） | Alertmanager 发送的目的地：邮件、聊天、webhook…… |
| **分组**（grouping） | 几条告警放进一条消息（`group_by`） |
| **静默**（silence） | 在一段时间内让匹配的告警不再通知 |
| **流**（stream） | 在 Loki 中：带着同一组确定标签的所有行 |
| **组件**（component） | Alloy 文件里的一个块：一件工作，用 `forward_to` 连接 |
| **数据源**（data source） | Grafana 读取数据的地方 |
| **仪表盘** / **面板** | Grafana 的一页 / 页上画出的一个查询 |
| **provisioning** | 在启动时创建 Grafana 数据源和仪表盘的文件 |
| **保留期**（retention） | 数据保存多久 |

---

## 第 15 步 — 一页看完全部内容

![六个工具：谁读取什么，谁保存什么，谁把它展示出来](../diagrams/mon-01-stack.zh.svg)

**本练习的页面。**

| 页面 | 地址 | 用途 |
| --- | --- | --- |
| Prometheus | <http://localhost:9090> | **Query** · **Alerts** · **Status › Target health** |
| Alertmanager | <http://localhost:9093> | 告警、**New Silence**、**Silences** |
| Alloy | <http://localhost:12345> | 组件、**Graph** |
| Loki | <http://localhost:3100/ready> | 没有页面：在 Grafana 里读 |
| Grafana | <http://localhost:3000> | `admin` / `learn-only`：**Explore**、**Dashboards** |

**PromQL。**

| 查询 | 得到 |
| --- | --- |
| `up == 0` | 抓取时没有回答的目标 |
| `probe_success == 0` | 探测失败的站点 |
| `rate(x_total[5m])` | 计数器每秒的增长 |
| `sum by (job) (x)` | `job` 每个取值的合计 |
| `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` | 已用内存，% |
| `(probe_ssl_earliest_cert_expiry - time()) / 86400` | 证书还有几天过期 |

**LogQL。**

| 查询 | 得到 |
| --- | --- |
| `{container="c"}` | 一个容器的每一行 |
| `{host="h"} \|= "error"` | 包含 `error` 的行 |
| `{host="h"} \|~ "(?i)timeout\|refused"` | 匹配一个正则的行，不分大小写 |
| `sum by (container) (count_over_time({host="h"}[5m]))` | 最近 5 分钟每个容器的行数 |

**命令，在文件夹 `monitoring-101` 中。**

```powershell
docker compose up -d                       # 启动，或者应用改过的 compose.yml
docker compose ps                          # 什么在运行
docker compose logs -f prometheus          # 一个工具自己的日志：它不正常时从这里开始
docker compose restart prometheus          # 重新读取 prometheus.yml 和 rules.yml
docker compose exec alertmanager amtool alert query --alertmanager.url=http://localhost:9093
docker compose exec alertmanager amtool silence query --alertmanager.url=http://localhost:9093
docker compose stop web; docker compose start web    # 弄坏站点，再修好它
docker compose down -v                     # 停止并删除一切，包括数据
```

**出问题时。**

| 症状 | 先做什么 |
| --- | --- |
| Target health 里一个目标是 `DOWN` | 读它的 **Error** 列：一个名字、一个端口、一个路径 |
| 没有 `node_…` 数字 | <http://localhost:12345>：有红色的组件吗？它的错误会说明原因 |
| Loki 里没有日志 | 文件夹名不是 `monitoring-101`（`config.alloy` 的过滤条件），或者容器还什么都没打印 |
| Loki 说 `Ingester not ready` | 等 15 秒 |
| 告警一直不触发 | Prometheus **Alerts**：它是 pending 吗？`for:` 还没到；`expr` 在 **Query** 里有返回结果吗？ |
| 告警触发了，却没有消息 | Alertmanager：它被静默了吗？用的是哪个 `receiver`？ |
| 改了 `prometheus.yml` 没有效果 | `docker compose restart prometheus`，再用 `docker compose logs prometheus` 查语法错误 |

**六条规则。**

1. 🌐 每个站点都要有**外部探测**：那就是客户看到的。
2. 📈 **对计数器用 `rate()`**，绝不看它的原始值。
3. ⏱️ **每条告警都有 `for:`**，并且需要一个人去处理。
4. 🏷️ **标签的取值要少**：绝不放 ID、IP、用户。
5. 🔒 **什么都不对互联网开放**，git 里没有密钥。
6. 📄 **一切都写在文件里**：规则、数据源、仪表盘；服务器只读取它们。

**清理。** 做完之后：

```powershell
docker compose down -v
```

容器和数据都没了；你的六个文件还在，随时可以再 `docker compose up -d`。

这一切放在一页可打印的纸上：**[监控速查表](MONITORING-CHEATSHEET.zh.md)**（[English](MONITORING-CHEATSHEET.md)）。

下一篇：[虚拟机 `applab` 入门](APPLAB.zh.md)，实验环境真正的监控，一个文件一个文件地讲。
