# 虚拟机 `applab` 入门：实验环境的 runner 和它的监控

[English](APPLAB.md) · **中文** · 速查表：[APPLAB-CHEATSHEET.zh.md](APPLAB-CHEATSHEET.zh.md) · 另见：[Terraform](TERRAFORM.zh.md)、[Ansible](ANSIBLE.zh.md) · 第一次接触监控？[监控入门](MONITORING.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

`applab` 是实验环境里唯一一台你手动搭建的虚拟机（[把实验环境的站点装到 vSphere](CLOUD.zh.md)）。它做两件事。它是实验环境的
**GitLab runner**：每条流水线的每个作业都在这里运行，包括运行 Terraform 和 Ansible 的作业。它也是实验环境的**监控**：Prometheus、
Blackbox、Alertmanager、Loki 和 Grafana 保存每台虚拟机的数字、日志和告警，并把它们展示在一个页面上。本页从零讲解每一个工具：它是
什么、它在 `applab` 上做什么，以及它的文件里每一行的意思。你会在自己的电脑上运行实验环境自己的监控，看着它工作：数字、日志、一个被
探测的站点、两个被触发的告警。

跟着做第 4 步到第 10 步，你只需要 Docker Desktop 和电脑上的实验环境仓库，别的都不需要：没有虚拟机，没有账号。在编辑器里打开文件夹
`repos\deploy-cloud\compose`，把它放在本页旁边。

| 步骤 | 你学到 | 你要做的 |
| --- | --- | --- |
| 1 | `applab` 上运行着什么，一直运行的还是只在作业期间运行的 | 阅读 |
| 2 | runner 和监控的十五个词 | 阅读 |
| 3 | GitLab runner：一个作业怎样变成一个容器 | 阅读它的设置 |
| 4 | 监控，在你的电脑上 | 启动它 |
| 5 | Prometheus：数字 | 用 PromQL 向它提问 |
| 6 | Alloy：每台虚拟机的代理 | 启动一个，看到你的电脑出现 |
| 7 | Loki：日志 | 读一个容器的日志 |
| 8 | Blackbox：站点的 HTTPS 探测 | 探测一个正常的站点和一个坏掉的站点 |
| 9 | 告警规则和 Alertmanager | 触发两个告警 |
| 10 | Grafana：你打开的那个页面 | 登录，找到仪表盘 |
| 11 | `applab` 的门，以及要保护什么 | 阅读 |
| 12 | 作业 `ops:apply` 怎样把这一切装上 | 阅读 |
| 13 | `applab` 的日常 | 留着以后查 |
| 14 | 每个初学者都会犯的错误 | 留着以后查 |
| 15 | 一页看完全部内容 | [速查表](APPLAB-CHEATSHEET.zh.md) |

**怎样阅读本页。** 图是会动的：小圆点沿着箭头移动，一遍遍重演整个过程。每张图的底部都说明了颜色的含义。名为**行**的表格
指向编辑器里显示的行号。每个命令块都说明在哪里运行。每一步结尾都有一个**速查**框；第 15 步和[速查表页面](APPLAB-CHEATSHEET.zh.md)
把它们汇总在一起。

**测试过什么。** 第 4 步到第 10 步都在一台装有 Docker Desktop 的 Windows 电脑上真实运行过，用的是 `repos/deploy-cloud/compose` 里
实验环境自己的文件：本页的每一段输出都来自那些运行。第 3 步里 runner 的设置来自本地实验环境的 runner。没有在 vSphere 上的 `applab`
上运行过任何东西（见[把实验环境的站点装到 vSphere](CLOUD.zh.md)）。

---

## 第 1 步 — `applab` 上运行着什么

![applab 上运行着什么：实验环境的 runner，以及所有虚拟机的监控](../diagrams/ops-01-applab.zh.svg)

`applab` 上运行着三类东西，它们的生存方式不一样：

| 类别 | 是什么 | 活多久 | 谁把它放在那里 |
| --- | --- | --- | --- |
| **Ubuntu 的服务** | `gitlab-runner`、Docker | 一直运行；随虚拟机一起启动 | 你，手动安装（[把实验环境的站点装到 vSphere](CLOUD.zh.md)） |
| **作业的容器** | 作业的镜像：`hashicorp/terraform:1.9`（Terraform 和 Ansible）、`docker:29.9.3-cli`、`alpine:3.20`…… | 只在作业运行期间，然后被删除 | runner，每个作业一个 |
| **监控的容器** | Prometheus、Blackbox、Alertmanager、Loki、Grafana（`compose/ops`）以及代理 Alloy（`compose/agent`） | 一直运行；Docker 会重启它们（`restart: unless-stopped`） | 作业 `ops:apply`，通过 Ansible |

所以在 `applab` 上，`docker ps` 会显示六个从不停止的容器，作业运行时每个作业再多一个。`which terraform` 和 `which ansible` 什么都
不打印：这两个只存在于作业的容器里。

**为什么需要监控？** 流水线告诉你一次部署*成功了没有*。它不会在凌晨三点告诉你磁盘满了、某个站点不再响应，或者昨晚的备份失败了。
监控时时刻刻看着这一切，当某件事一直不对时，发出一个**告警**。它回答四个问题：

| 问题 | 工具 | 保存多久 |
| --- | --- | --- |
| “每台虚拟机有多忙？”——CPU、内存、磁盘 | **Prometheus**（数字，由 **Alloy** 推送） | 30 天 |
| “容器打印了什么？”——日志 | **Loki**（日志行，由 **Alloy** 推送） | 14 天 |
| “站点有响应吗，就像访客看到的那样？” | **Blackbox**，由 Prometheus 来问 | （数字存在 Prometheus 里） |
| “现在有什么不对吗？” | Prometheus 里的**告警规则**，然后是 **Alertmanager** | 持续期间 |

**Grafana** 把这四样展示在一个页面上。它是这些工具里你唯一要打开的。

> **速查 — 第 1 步**
> - 🖥️ **`applab` 上一直运行：** `gitlab-runner`、Docker，以及六个容器：Prometheus、Blackbox、Alertmanager、Loki、Grafana、Alloy
> - ⏱️ **只在作业期间：** 作业的容器（Terraform 和 Ansible 在里面）
> - 📊 **数字** → Prometheus · **日志** → Loki · **探测** → Blackbox · **告警** → Alertmanager · **页面** → Grafana
> - ✅ **记住：** 虚拟机推送到 `applab`；`applab` 从不进入它们

---

## 第 2 步 — 十五个词

| 词 | 意思 | 实验环境里的例子 |
| --- | --- | --- |
| **runner** | 一个向 GitLab 要作业并运行它们的程序 | `applab` 上的 `gitlab-runner` |
| **executor（执行器）** | runner 怎样运行一个作业：在 shell 里，或在 Docker 容器里 | `docker` |
| **tag（标签）** | 作业和 runner 上的一个词：作业只会交给拥有它全部标签的 runner | `deploy-runner` |
| **job（作业）** | 流水线里的一个格子：一个镜像和一段 `script:` | `infra:staging` |
| **metric（指标）** | 一个有名字的数字，被一次又一次地测量 | `node_memory_MemAvailable_bytes` |
| **label（标签）** | 一个 `name="value"` 对，说明这个数字是关于哪个东西的 | `host="app-demo"` |
| **time series（时间序列）** | 一个指标加上一组标签：图上的一条线 | `app-demo` 的内存 |
| **scrape（拉取）/ push（推送）** | Prometheus 自己去取数字 / 由代理把数字送过来 | 实验环境：代理**推送**（remote write） |
| **exporter（导出器）** | 把某样东西变成指标的程序 | Alloy 的 `unix` 导出器；Blackbox |
| **PromQL** | Prometheus 的查询语言 | `100 * (1 - avail / size)` |
| **LogQL** | Loki 的查询语言 | `{host="app-demo"} \|= "error"` |
| **alert rule（告警规则）** | 一个 PromQL 条件，持续为真一段时间就触发告警 | `SiteDown`，`for: 2m` |
| **receiver（接收者）** | Alertmanager 把告警发到哪里：邮件、聊天…… | 实验环境里是 `nobody` |
| **data source（数据源）** | Grafana 读取数据的地方 | Prometheus、Loki、Alertmanager |
| **dashboard（仪表盘）** | Grafana 里由多个面板组成的一页 | **App Lab: sites and VMs** |

> **速查 — 第 2 步**
> - 🏃 **runner** + **执行器** `docker` + **标签**决定作业在哪里、怎样运行
> - 🔢 **指标** + **标签** = 一条**时间序列**；用 **PromQL** 读取
> - 📜 **日志**也有标签；用 **LogQL** 读取
> - 🚨 **告警规则** → Alertmanager → **接收者**；**Grafana** 展示一切

---

## 第 3 步 — GitLab runner：一个作业怎样变成一个容器

GitLab 自己从不运行作业。它保存一份**待运行作业**的列表；**runner** 是另一台机器上的一个程序，每隔几秒问一次“有我这些标签的作业
吗？”，拿走一个，运行它，再把日志和结果送回去。

![runner 怎样把 GitLab 的一个作业变成一个容器，再交回结果](../diagrams/ops-02-job.zh.svg)

**注册命令，逐个词讲解。** 你在[把实验环境的站点装到 vSphere](CLOUD.zh.md)里用一条命令注册了 `applab` 的 runner：

```bash
sudo gitlab-runner register --non-interactive --url https://gitlab.example.com --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present --limit 2
```

| 部分 | 意思 |
| --- | --- |
| `--non-interactive` | 什么都不问：所有东西都在命令行上 |
| `--url https://gitlab.example.com` | 向哪个 GitLab 要作业 |
| `--token "$(cat secrets/runner_token)"` | runner 的密码（`glrt-…`），由 `bootstrap.py` 生成。它也带来了 runner 的**标签**，这些标签在 GitLab 里设置：`back-runner`、`front-runner`、`staging-runner`、`deploy-runner` |
| `--name applab-runner` | 它在 GitLab 的 runner 列表里的名字 |
| `--executor docker` | 每个作业都在一个**全新的容器**里运行，之后删除 |
| `--docker-image alpine:3.20` | 没有指定镜像的作业用的镜像（实验环境的每个作业都指定了自己的镜像） |
| `--docker-volumes /var/run/docker.sock:/var/run/docker.sock` | 把 **`applab` 的 Docker 套接字**交给每个作业：作业可以构建镜像、启动容器。谁拿着这个套接字，谁就控制 `applab`（第 11 步） |
| `--docker-pull-policy if-not-present` | `applab` 上已有的镜像就直接用，不必每个作业都重新下载 |
| `--limit 2` | 这个 runner 同时最多接两个作业 |

**它的设置：`/etc/gitlab-runner/config.toml`。** 由 `register` 写入。下面是本地实验环境 runner 的文件，结构相同（令牌已隐藏；用
`sudo cat` 读你自己的）：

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

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1 | `concurrent = 2` | **整个程序**同时最多两个作业。新文件里写的是 `1`：即使有 `--limit 2`，只要 `concurrent = 1`，`applab` 仍然一次只运行一个作业。手动改成 `2`，然后 `sudo gitlab-runner restart` |
| 2 | `check_interval = 0` | 多久问一次 GitLab；`0` 表示默认值，3 秒 |
| 8 | `[[runners]]` | 一个 runner 条目；一个程序可以有多个 |
| 10 | `url = …` | GitLab 的地址（这里是本地实验环境的；在 vSphere 上是 `https://gitlab.example.com`） |
| 12 | `token = "glrt-…"` | runner 的密码：**是机密**，让这个文件只有 `root` 能读 |
| 13 | `executor = "docker"` | 执行器 |
| 16 | `privileged = false` | 作业的容器在内核上没有额外权限。保持 `false` |
| 17 | `volumes = [ …docker.sock…, "/cache" ]` | 套接字，以及一个在作业之间保留的文件夹 |
| 18 | `pull_policy = ["if-not-present"]` | 拉取策略 |

**标签把每个作业送到正确的 runner。** 在实验环境的 `.gitlab-ci.yml` 里，`infra:staging` 写的是 `tags: [staging-runner]`，`<lab>:infra`
写的是 `tags: [deploy-runner]`：只有 `applab-runner` 有这些标签，所以它们在 `applab` 上运行。[GITLAB-VSPHERE](GITLAB-VSPHERE.zh.md) 里
公司的 runner 有标签 `docker`，永远拿不到实验环境的作业。一个作业的标签如果没有任何 runner 拥有，它就会一直 `pending`。

**命令，在 `applab` 上。**

| 命令 | 显示什么 |
| --- | --- |
| `sudo gitlab-runner list` | `config.toml` 里的 runner，以及它们的 URL |
| `sudo gitlab-runner verify` | 问 GitLab 每个 runner 的令牌是否仍然有效 |
| `sudo gitlab-runner status` · `sudo gitlab-runner restart` | 服务是否在运行 · 编辑 `config.toml` 之后重启它 |
| `sudo journalctl -u gitlab-runner -f` | runner 自己的日志：它接了哪个作业，以及错误 |
| `docker ps` | 正在运行的作业容器（`runner-…-project-…`），在监控容器旁边 |

在 GitLab 里：📍 **Admin › CI/CD › Runners** 显示 runner 在线、它的标签和最后一次联系的时间；📍 **deploy › Build › Jobs** 显示每个
作业，日志顶部写着 `Running with gitlab-runner … on applab-runner`。

> **速查 — 第 3 步**
> - 🏃 **Runner：** 每 3 秒问一次 GitLab；执行器 `docker`：每个作业一个全新的容器
> - 🏷️ **标签：** 作业只交给拥有它全部标签的 runner；没有这样的 runner = 永远 `pending`
> - ⚙️ **`/etc/gitlab-runner/config.toml`：** `concurrent`（整个程序）和 `limit`（单个 runner）；然后 `gitlab-runner restart`
> - 🔐 **机密：** `config.toml` 里的令牌；借给作业的 Docker 套接字

---

## 第 4 步 — 监控，在你的电脑上

你在 Docker Desktop 上原样启动实验环境自己的监控文件。在**你的电脑**上，在 PowerShell 里，在文件夹 `devops-lab` 中：

```powershell
mkdir $HOME\ops-lab
Copy-Item -Recurse repos\deploy-cloud\compose\ops, repos\deploy-cloud\compose\agent $HOME\ops-lab\
cd $HOME\ops-lab\ops
```

给它两个设置。在 `applab` 上，Ansible 根据 `site.env` 和 CI/CD 变量 `GRAFANA_ADMIN_PASSWORD` 写这个文件；这里由你来写：

```powershell
Set-Content .env "GRAFANA_HOST=localhost:3000`nGRAFANA_ADMIN_PASSWORD=lab-only-password"
```

还有要探测的站点列表。在 `applab` 上，作业根据 `site.env` 和 `clients/` 写它；这里写一个正常的站点，和一个证书已经过期的站点：

```powershell
Set-Content prometheus\targets\sites.json '[{"targets": ["https://example.com", "https://expired.badssl.com"]}]'
```

启动它，看一看：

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

每个工具都会回答一个“准备好了吗”的问题（在 PowerShell 里用 `curl.exe`，在其他地方用 `curl`）：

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

Loki 还需要几秒钟；再问一次，它会说 `ready`。

**`compose/ops/compose.yml` 里五个服务共有的部分。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–9 | 注释 | 每个工具一行，以及发布了哪些端口：9090 和 3100 给代理，3000 给网关；Alertmanager 只在 `127.0.0.1` 上 |
| 10 | `name: app-ops` | Compose 项目名：容器名为 `app-ops-<服务>-1` |
| 12–16 | `x-logging: &logging` … `max-size: "10m"`、`max-file: "3"` | 写一次（`&logging`）、每个服务复用（`logging: *logging`）的一块：每个容器最多保留 3 × 10 MB 自己的日志，话多的容器也不会把磁盘写满 |
| 21 | `restart: unless-stopped` | 崩溃后或 `applab` 重启后，Docker 会重启它 |
| 33、43、57、69、90–91 | `./prometheus:/etc/prometheus:ro` … | 每个工具从 `compose.yml` 旁边的文件夹读取配置，只读（`:ro`） |
| 34、58、70、92 · 99–103 | `prometheus-data:/prometheus` … `volumes:` | 每个工具把数据保存在一个命名卷里：`docker compose down` 和换新镜像后都还在 |
| 35 · 96–97 | `networks: [ops]` · `networks: ops:` | 一个私有网络；在里面服务之间用名字互相访问：`prometheus:9090`、`blackbox:9115`、`loki:3100` |

> **速查 — 第 4 步**
> - 📁 **复制** `compose/ops` 和 `compose/agent`；写好 `ops/.env` 和 `prometheus/targets/sites.json`
> - ▶️ **`docker compose up -d`**，然后 `docker compose ps`
> - ✅ **准备好了吗？** `:9090/-/ready` · `:9093/-/ready` · `:3000/api/health` · `:3100/ready`
> - 💾 **数据在命名卷里**；每个容器自己的日志上限 3 × 10 MB

---

## 第 5 步 — Prometheus：数字

Prometheus 保存**时间序列**：每个指标、每组标签，每 30 秒一个值，保存 30 天。它通过两种方式得到它们：自己**拉取**少数几个，并**接收**
代理推送过来的。

**它的服务，`compose/ops/compose.yml` 第 19–36 行。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 20 | `image: prom/prometheus:v3.15.1` | 固定的版本：新版本只随一次提交到来 |
| 23 | `--config.file=/etc/prometheus/prometheus.yml` | 它的配置 |
| 24–25 | `--storage.tsdb.path=/prometheus` · `--storage.tsdb.retention.time=30d` | 数字存在哪里，存多久 |
| 27 | `--storage.tsdb.retention.size=${OPS_PROMETHEUS_MAX_SIZE:-5GB}` | 而且最多 5 GB：超过后，最旧的数字先删掉。`${X:-5GB}` = “X，如果 X 没设就是 5GB” |
| 29 | `--web.enable-remote-write-receiver` | 接受**推送**到 `/api/v1/write` 的数字：代理就是这样把数字送过来的 |
| 31 | `"9090:9090"` | 发布出来：其他虚拟机的代理在私有网络上访问它 |

**它的配置，`compose/ops/prometheus/prometheus.yml`。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–2 | 注释 | 虚拟机自己推送数字：这里不需要为它们声明什么 |
| 3–5 | `global: scrape_interval: 30s` · `evaluation_interval: 30s` | 每 30 秒拉取一次；每 30 秒检查一次告警规则 |
| 7–10 | `alerting: alertmanagers: … targets: ["alertmanager:9093"]` | 触发的告警发到哪里：Alertmanager，用它在 `ops` 网络里的名字 |
| 12–13 | `rule_files: - /etc/prometheus/rules/*.yml` | 告警规则（第 9 步） |
| 15–18 | `scrape_configs: - job_name: prometheus … targets: ["127.0.0.1:9090"]` | 它直接拉取的唯一一样东西：它自己，用来看自己是否健康 |
| 20–37 | `- job_name: sites …` | HTTPS 探测，通过 Blackbox（第 8 步） |

**向它提问。** 在浏览器里打开 `http://localhost:9090`：**Query**，输入一个表达式，**Execute**，然后切到 **Graph** 标签页。或者像下面
这样问它的 API。每个答案是每条时间序列一行。

```text
$ curl.exe -s "localhost:9090/api/v1/query?query=up"
up{instance="127.0.0.1:9090", job="prometheus"}            1
up{instance="https://example.com", job="sites"}            1
up{instance="https://expired.badssl.com", job="sites"}     1
```

（结果每条缩成一行。）当 Prometheus 能取到一个目标时，`up` 为 `1`。对站点来说，它的意思是“Blackbox 回答了”，而不是“站点回答了”：
那是 `probe_success`（第 8 步）。

**五行学会 PromQL。** 实验环境的仪表盘和规则用的就是这些形式：

| 表达式 | 读作 |
| --- | --- |
| `node_memory_MemAvailable_bytes` | 原始数字，每台虚拟机一条序列 |
| `node_memory_MemAvailable_bytes{host="app-demo"}` | 只要标签 `host` 为 `app-demo` 的序列；`=~` 接受一个模式：`{fstype=~"ext4\|xfs"}` |
| `rate(node_cpu_seconds_total[5m])` | 一个计数器在最近 5 分钟里每秒增长多快 |
| `avg by (host) ( … )` | 求平均，每个 `host` 保留一条 |
| `100 * (1 - avail / total) > 85` | 算术和比较：只保留大于 85 的序列 |

> **速查 — 第 5 步**
> - 🗄️ **Prometheus：** 时间序列，每 30 秒一次，保存 30 天或 5 GB
> - 📥 **`--web.enable-remote-write-receiver`：** 代理推送到 `:9090/api/v1/write`
> - 🔎 **提问：** `http://<applab>:9090` › Query，或 `/api/v1/query?query=…`
> - 🧮 **PromQL：** `{label="x"}` · `rate(x[5m])` · `avg by (host)` · `> 85`

---

## 第 6 步 — Alloy：每台虚拟机的代理

Prometheus 里还没有任何关于虚拟机的东西。在每台虚拟机上（staging、每个实验室，以及 `applab` 自己），Ansible 都会启动一个**代理**，
即 Grafana **Alloy**，它读取虚拟机的数字和它容器的日志，并把它们**推送**到 `applab`。

![一台虚拟机的数字：从它的内核到 Grafana 的面板](../diagrams/ops-03-numbers.zh.svg)

**在你的电脑上启动一个。** 在第二个 PowerShell 里，写它的设置：它的名字，以及 `applab` 在哪里（这里就是你的电脑）：

```powershell
cd $HOME\ops-lab\agent
Set-Content .env "AGENT_HOST=my-pc`nOPS_IP=127.0.0.1"
```

在 Docker Desktop 上，代理文件里有一行不能用：Docker Desktop 的根目录不能以 `rslave` 方式挂载（`path / is mounted on / but it is not a
shared or slave mount`）。第二个 Compose 文件会在 `compose.yml` 之后被自动读取，它**只在你的电脑上**替换那一行。创建
`compose.override.yml`：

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

一分钟之内，你的电脑就成了监控里的一台主机：

```text
$ curl.exe -s "localhost:9090/api/v1/query" --data-urlencode "query=100 * (1 - node_memory_MemAvailable_bytes{job=\"node\"} / node_memory_MemTotal_bytes{job=\"node\"})"
{host="my-pc", instance="docker-desktop", job="node"}    14.2
```

Docker Desktop 的 Linux 用掉了 `14.2` % 的内存：由代理测量、推送，由 Prometheus 保存并计算。（在浏览器里，把 `query=` 后面的表达式
粘贴到 **Query** 里即可：那里不需要转义。）

**`compose/agent/compose.yml`，逐行讲解。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–3 | 注释 | 代理只推送；虚拟机上没有任何东西为 `applab` 监听 |
| 4 | `name: app-agent` | 它自己的 Compose 项目：`app-agent-alloy-1` |
| 8 | `image: grafana/alloy:v1.21.3` | Grafana Alloy，固定版本 |
| 10 | `command: ["run", …, "--server.http.listen-addr=127.0.0.1:12345", "/etc/alloy/config.alloy"]` | 运行这份配置；它自己的小网页只在虚拟机本机上监听 |
| 12–14 | `AGENT_HOST`、`PROMETHEUS_URL: http://${OPS_IP}:9090/api/v1/write`、`LOKI_URL: http://${OPS_IP}:3100/loki/api/v1/push` | 它的名字，以及它推送到 `applab` 的两个地址。`${X:?…}` 在 `X` 缺失时让 Compose 停下 |
| 16–17 | `network_mode: host` · `pid: host` | 看到虚拟机自己的网络和进程，而不是一个容器的 |
| 21 | `/:/host:ro,rslave` | 虚拟机的整个磁盘，只读：代理测量的是虚拟机，不是它自己 |
| 22 | `/var/run/docker.sock:/var/run/docker.sock:ro` | 读取容器列表和它们的日志 |
| 24 | `/var/lib/app-metrics:/var/lib/app-metrics:ro` | 备份脚本留下两个数字的文件夹（第 9 步） |

**`compose/agent/config.alloy`，逐行讲解。** Alloy 的语言由**组件**组成：一个 `类型 "名称" { … }` 块负责读取、转换或发送，并用
`forward_to` 把输出交给下一个。

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 5–14 | `prometheus.exporter.unix "vm" { procfs_path = "/host/proc" … textfile { directory = "/var/lib/app-metrics" } }` | 测量虚拟机：CPU、内存、磁盘、网络（和 Prometheus 的 `node_exporter` 是同样的数字），并读取那个文件夹里的 `*.prom` 文件 |
| 16–20 | `prometheus.scrape "vm" { targets = …exporter.unix.vm.targets scrape_interval = "30s" forward_to = [prometheus.relabel.vm.receiver] }` | 每 30 秒读取那些数字，交给下一个 |
| 23–30 | `prometheus.relabel "vm" { rule { target_label = "job" replacement = "node" } }` | 给每个数字加上标签 `job="node"`：规则和仪表盘会找它 |
| 33–35 | `discovery.docker "containers" { host = "unix:///var/run/docker.sock" }` | 列出虚拟机上的容器 |
| 38–46 | `discovery.relabel "containers" { rule { source_labels = ["__meta_docker_container_name"] regex = "/(.*)" target_label = "container" } }` | Docker 把容器命名为 `/app-staging-front-1`；去掉斜杠，作为标签 `container` 保留 |
| 49–54 | `loki.source.docker "containers" { … labels = {host = sys.env("AGENT_HOST")} forward_to = [loki.write.ops.receiver] }` | 读取每个容器的日志，加上标签 `host`，交给下一个 |
| 57–63 | `prometheus.remote_write "ops" { external_labels = {host = sys.env("AGENT_HOST")} endpoint { url = sys.env("PROMETHEUS_URL") } }` | 把数字推送到 `applab`，每个都带上标签 `host` |
| 65–69 | `loki.write "ops" { endpoint { url = sys.env("LOKI_URL") } }` | 把日志推送到 `applab` |

**为什么推送，而不是拉取？** 如果 Prometheus 来拉取，`applab` 就需要一扇进入每台虚拟机的门。用推送，虚拟机只需要一条通往 `applab`
的 9090 和 3100 端口的出路，而且新虚拟机会以它的 `AGENT_HOST` 自动出现。代价是：关机的虚拟机什么都不发送，所以没有它的 `up == 0`。
规则 `HostSilent`（第 9 步）处理这种情况。

> **速查 — 第 6 步**
> - 📡 **Alloy，每台虚拟机上都有：** 数字（`prometheus.exporter.unix`）和日志（`loki.source.docker`），推送到 `applab`
> - 🏷️ **标签：** `host` = `AGENT_HOST`；`job="node"`；`container` 去掉斜杠
> - 🔌 **推送到** `http://OPS_IP:9090/api/v1/write` 和 `http://OPS_IP:3100/loki/api/v1/push`
> - 🪟 **仅限 Docker Desktop：** 带有 `- /:/host:ro` 的 `compose.override.yml`

---

## 第 7 步 — Loki：日志

Loki 保存容器打印的日志行，带着标签，保存 14 天。它**只索引标签**，不索引日志里的文字：这样很省，而你开始搜索时总是先指定一个
`host` 或一个 `container`。

![一个容器的日志：从它打印的内容到 Grafana](../diagrams/ops-04-logs.zh.svg)

**到了哪些标签：**

```text
$ curl.exe -s localhost:3100/loki/api/v1/label/host/values
{"status":"success","data":["my-pc"]}
$ curl.exe -s localhost:3100/loki/api/v1/label/container/values
{"status":"success","data":["app-agent-alloy-1","app-ops-alertmanager-1","app-ops-blackbox-1","app-ops-grafana-1","app-ops-loki-1","app-ops-prometheus-1"]}
```

**四行学会 LogQL。** 在 Grafana 里（第 10 步），📍 **Explore**，数据源 **Loki**，模式 **Code**：

| 查询 | 读作 |
| --- | --- |
| `{host="app-demo"}` | `app-demo` 上每个容器的每一行 |
| `{host="app-demo", container="app-prod-demo-back-1"}` | 一个容器 |
| `{host="app-demo"} \|= "error"` | 只要包含 `error` 的行（`!=` 表示“不包含”） |
| `{host=~"app-.*"} \|~ "(?i)fatal\|panic"` | 对标签用模式，对日志行也用模式 |

**`compose/ops/loki/loki.yml`，重要的几行。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–2 | `auth_enabled: false` | 一个租户，不用登录：Loki 只能在私有网络上访问 |
| 4–8 | `http_listen_port: 3100` · `grpc_listen_address: 127.0.0.1` · `log_level: warn` | 代理推送到的端口；内部端口保持关闭 |
| 10–20 | `common: … replication_factor: 1 … storage: filesystem: …` | 一个进程、一份副本，保存在 `applab` 的磁盘上（卷 `loki-data`） |
| 22–30 | `schema_config: … from: "2026-11-01" store: tsdb schema: v13 … period: 24h` | 索引怎样写：每天一个索引文件 |
| 32–35 | `retention_period: 336h` · `reject_old_samples_max_age: 168h` | 保存 14 天；拒绝超过 7 天的旧日志行 |
| 37–41 | `compactor: … retention_enabled: true` | 真正删除超过 14 天内容的那部分 |
| 43–44 | `analytics: reporting_enabled: false` | 不向 Grafana Labs 发送任何东西 |

> **速查 — 第 7 步**
> - 📜 **Loki：** 日志行 + 标签，14 天，在 `applab` 的磁盘上
> - 🏷️ **先写标签：** `{host="…", container="…"}`，再过滤：`|= "error"`
> - 🔎 **在哪里：** Grafana › Explore › Loki
> - 🧹 **保留期**只有在 `compactor.retention_enabled: true` 时才生效

---

## 第 8 步 — Blackbox：站点的 HTTPS 探测

虚拟机内部的数字说明不了访客看到的东西：网关、DNS 名称和证书都在路上。**Blackbox** 像浏览器一样，每分钟通过 HTTPS 访问每个站点
一次，并把这次访问变成数字。

![HTTPS 探测：Prometheus 让 blackbox 去访问每个站点](../diagrams/ops-05-probes.zh.svg)

**它在你的电脑上发现了什么：**

```text
$ curl.exe -s "localhost:9090/api/v1/query?query=probe_success"
{instance="https://example.com", job="sites"}             1
{instance="https://expired.badssl.com", job="sites"}      0
$ curl.exe -s "localhost:9090/api/v1/query" --data-urlencode "query=(probe_ssl_earliest_cert_expiry{job=\"sites\"} - time()) / 86400"
{instance="https://example.com", job="sites"}             82.3
```

正常的站点：`1`，离证书过期还有 82 天。坏掉的站点：`0`，因为它的证书已经过期；也没有过期日期，因为访问在证书那一步就停下了。

**`compose/ops/blackbox/blackbox.yml`。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 2–4 | `modules: https_2xx: prober: http` | 一种探测方式，名为 `https_2xx`，发送一个 HTTP 请求 |
| 5 | `timeout: 10s` | 超过这个时间的站点就算失败 |
| 7–8 | `preferred_ip_protocol: ip4` · `ip_protocol_fallback: false` | 只用 IPv4 |
| 9 | `fail_if_not_ssl: true` | 用普通 HTTP 回答就算失败 |
| 10 | `follow_redirects: true` | 像浏览器一样跟随重定向 |
| 11 | `valid_status_codes: []` | 空表示“任何 2xx” |

**Prometheus 怎样问它：`prometheus.yml` 第 20–37 行。** 这是实验环境文件里最难的部分；慢慢读。

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 23 | `- job_name: sites` | 每次探测的标签 `job="sites"` |
| 24 | `metrics_path: /probe` | Prometheus 访问 Blackbox 的 `/probe`，而不是 `/metrics` |
| 25 | `scrape_interval: 60s` | 每个站点每分钟一次 |
| 26–27 | `params: module: [https_2xx]` | 给请求加上 `?module=https_2xx` |
| 28–29 | `file_sd_configs: - files: [/etc/prometheus/targets/sites.json]` | 站点列表是一个文件。它变化时，Prometheus 会自己重新读取 |
| 32–33 | `source_labels: [__address__]` → `target_label: __param_target` | 站点的地址（`https://example.com`）变成参数 `?target=…` |
| 34–35 | `source_labels: [__param_target]` → `target_label: instance` | 同时变成结果的标签 `instance`，这样你看到的是站点的名字，不是 Blackbox 的 |
| 36–37 | `target_label: __address__` · `replacement: blackbox:9115` | 请求本身发往 Blackbox。结果：`GET http://blackbox:9115/probe?module=https_2xx&target=https://example.com` |

**站点列表。** `compose/ops/prometheus/targets/sites.json` 在 git 里是 `[]`。作业 `ops:apply` 根据 `site.env`（`STAGING_HOST`）和每个
`clients/<lab>/instance.yml`（`host`）写入它，然后才把文件夹复制到 `applab`（第 12 步）。所以新实验室会在下一次 `ops:apply` 之后被探测，
不需要手动维护列表。

> **速查 — 第 8 步**
> - 🌍 **Blackbox：** 每个站点每分钟一次 HTTPS 访问，从 `applab` 出发，经过 pfSense
> - ✅ **`probe_success`** 1 = 2xx 且证书有效 · **`probe_ssl_earliest_cert_expiry`** = 证书何时过期
> - 🔀 **relabel：** 站点 → `?target=`，并且 → 标签 `instance`；请求 → `blackbox:9115`
> - 📝 **`sites.json`：** 由 `ops:apply` 根据 `site.env` 和 `clients/` 写入

---

## 第 9 步 — 告警规则和 Alertmanager

**告警规则**是一个带持续时间的 PromQL 表达式。Prometheus 每 30 秒检查一次；当它在整个持续时间内都为真时，告警就**触发**（firing），
并发给 **Alertmanager**。

![一个告警的一生：从一条规则到一条消息](../diagrams/ops-06-alert.zh.svg)

**在你的电脑上触发两个告警。** 那个证书过期的站点已经在失败了。第二个，假装昨晚的备份失败了。在虚拟机上，`scripts/db-backup.sh` 每次
运行后都会在 `/var/lib/app-metrics/` 里写两个数字；代理读取那个文件夹。在 PowerShell 里，往那里写一次失败的运行（在 Docker Desktop
的 Linux 里）：

```powershell
'app_db_backup_last_run_success{kind="daily"} 0' | docker run --rm -i -v /var/lib/app-metrics:/m alpine:3.20 sh -c 'tr -d ''\r'' > /m/db_backup_daily.prom'
```

`tr -d '\r'` 去掉 Windows 的行尾，Prometheus 的文件格式不接受它。等大约七分钟，然后问 Prometheus 和 Alertmanager：

```text
$ curl.exe -s localhost:9090/api/v1/alerts
firing   BackupFailed   critical  my-pc: the last nightly backup of the database failed
firing   SiteDown       critical  https://expired.badssl.com has not answered for 2 minutes
$ curl.exe -s localhost:9093/api/v2/alerts
active   BackupFailed   my-pc                        receivers: nobody
active   SiteDown       https://expired.badssl.com   receivers: nobody
```

（每个答案都是 JSON；这里只显示状态、名称、严重程度或机器，以及摘要或接收者。）在 Grafana 里，📍 **Alerting › Alert rules** 在数据源
**Prometheus** 下（数据源管理的规则）列出七条规则，这两条显示为 **Firing**。在触发之前，它们都在各自的 `for:` 期间处于 **Pending**。

**规则，`compose/ops/prometheus/rules/*.yml`。** 每条规则都是同样的形状：

```yaml
groups:
  - name: sites
    rules:
      - alert: SiteDown                         # 它的名字
        expr: probe_success{job="sites"} == 0   # PromQL：有结果 = 有问题
        for: 2m                                 # 持续为真 2 分钟才触发
        labels:
          severity: critical                    # 加到告警上的标签
        annotations:
          summary: "{{ $labels.instance }} has not answered for 2 minutes"
          description: "The HTTPS probe fails: …"
```

| 告警（文件） | 表达式的意思 | `for` | 严重程度 |
| --- | --- | --- | --- |
| `SiteDown`（`sites.yml`） | `probe_success == 0`：访问失败 | 2m | critical |
| `CertificateExpiresSoon`（`sites.yml`） | `(证书过期时间 − 现在) / 86400 < 14`：不到 14 天 | 1h | warning |
| `HostSilent`（`hosts.yml`） | 过去 24 小时见过的 `host`，`unless` 现在见到的：代理不再发送。第二个 `unless` 排除[自动扩缩容程序](AUTOSCALE-VMS.zh.md)移除的 VM | 3m | critical |
| `DiskAlmostFull`（`hosts.yml`） | `ext4` 或 `xfs` 磁盘使用超过 85 % | 10m | warning |
| `MemoryAlmostFull`（`hosts.yml`） | 内存使用超过 90 % | 10m | warning |
| `BackupFailed`（`backups.yml`） | `app_db_backup_last_run_success{kind="daily"} == 0` | 5m | critical |
| `BackupTooOld`（`backups.yml`） | `time() − 上次运行 > 129600`：36 小时没有每晚备份 | 10m | warning |

摘要里的 `{{ $labels.host }}` 和 `{{ printf "%.0f" $value }}` 会用告警的标签和值填好：`app-demo: / is 91 % full`。`HostSilent` 是对
推送方式的回答（第 6 步）：`max_over_time(…[24h])` 记住过去一天出现过的主机，`unless` 留下现在没有数据的那些。

**Alertmanager，`compose/ops/alertmanager/alertmanager.yml`。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 1–3 | 注释 | 它目前不把告警发到任何地方；接收者的密码或地址是机密，放在 `applab` 上，不放进 git |
| 4–5 | `route: receiver: nobody` | 每个告警都发给接收者 `nobody` |
| 6 | `group_by: [alertname, host, instance]` | 每个告警名、每台机器或每个站点一条消息，而不是每条序列一条 |
| 7 | `group_wait: 30s` | 第一条消息之前等 30 秒：一起出现的告警一起发出 |
| 8 | `group_interval: 5m` | 一个组有变化时，最多每 5 分钟再发一次 |
| 9 | `repeat_interval: 12h` | 持续存在的告警每 12 小时重复一次 |
| 11–12 | `receivers: - name: nobody` | 一个没有地址的接收者：什么都不发送 |

**想收到通知，就加一个接收者。** 用邮件的话，把 `nobody` 换成一个带 `email_configs:` 块（`to:`、`from:`、`smarthost:`，以及指向
`applab` 上一个文件的 `auth_password_file:`）的接收者，并让 `route.receiver` 指向它。[Alertmanager 文档](https://prometheus.io/docs/alerting/latest/configuration/)
列出了邮件、Slack、Teams、webhook 等。Alertmanager 只发布在 `127.0.0.1` 上：在你的电脑上执行 `ssh -L 9093:127.0.0.1:9093 applab`，
然后打开 `http://localhost:9093`。

**把备份改回来。** 写一次成功的运行，告警就会解除：

```powershell
'app_db_backup_last_run_success{kind="daily"} 1' | docker run --rm -i -v /var/lib/app-metrics:/m alpine:3.20 sh -c 'tr -d ''\r'' > /m/db_backup_daily.prom'
```

> **速查 — 第 9 步**
> - 🚨 **规则：** `expr`（有结果 = 有问题）+ `for` + `labels.severity` + `annotations.summary`
> - ⏳ **状态：** inactive → pending（为真，等待 `for`）→ firing → Alertmanager
> - 📨 **Alertmanager：** `group_by`、`group_wait 30s`、`repeat_interval 12h`；接收者 `nobody` 什么都不发
> - 🔐 **接收者的密码：** `applab` 上的一个文件，绝不进 git

---

## 第 10 步 — Grafana：你打开的那个页面

打开 `http://localhost:3000`。用户 `admin`，密码 `lab-only-password`（在 `applab` 上：`https://grafana.example.com` 和 CI/CD 变量
`GRAFANA_ADMIN_PASSWORD`）。📍 **Dashboards › App Lab › App Lab: sites and VMs**。

没有人点过任何东西就能到这里：数据源和仪表盘都是**预置**（provisioned）的，由 Grafana 启动时根据文件创建。问它的 API：

```text
$ curl.exe -s -u admin:lab-only-password localhost:3000/api/datasources
Alertmanager   alertmanager   http://alertmanager:9093
Loki           loki           http://loki:3100
Prometheus     prometheus     http://prometheus:9090
$ curl.exe -s -u admin:lab-only-password "localhost:3000/api/search?type=dash-db"
App Lab / App Lab: sites and VMs   /d/app-lab-overview/app-lab3a-sites-and-vms
```

（每个都缩成名称、类型和地址。）

**它的服务，`compose/ops/compose.yml` 第 74–94 行。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 75 | `image: grafana/grafana:13.2.5` | 固定的版本 |
| 78–79 | `GF_SERVER_DOMAIN`、`GF_SERVER_ROOT_URL: https://${GRAFANA_HOST}/` | 它的公网地址，这样它的链接指向网关 |
| 80–81 | `GF_SECURITY_ADMIN_USER: admin` · `GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_ADMIN_PASSWORD:?…}` | 第一个用户；没有密码就不启动 |
| 82 | `GF_SECURITY_COOKIE_SECURE: "true"` | 登录 cookie 只通过 HTTPS 传输 |
| 83–84 | `GF_USERS_ALLOW_SIGN_UP: "false"` · `GF_AUTH_ANONYMOUS_ENABLED: "false"` | 没人能注册账号；不登录什么都看不到 |
| 85–86 | `GF_ANALYTICS_…: "false"` | 不向 Grafana Labs 发送任何东西 |
| 88 | `"3000:3000"` | 发布出来：pfSense 把 `grafana.example.com` 送到这里 |
| 90–91 | `./grafana/provisioning:…:ro` · `./grafana/dashboards:…:ro` | 预置文件和仪表盘 |

**`provisioning/datasources/datasources.yml`。** 三个数据源，每个都有固定的 `uid`（`prometheus`、`loki`、`alertmanager`），仪表盘
用它们来指定数据源；`url: http://prometheus:9090` 是 `ops` 网络里的地址；`access: proxy` 表示由 Grafana 的服务器去问，而不是你的
浏览器；`editable: false` 把它们锁定。

**`provisioning/dashboards/dashboards.yml`。** 一个提供者 `app-lab`：`/etc/grafana/dashboards` 里的每个仪表盘文件都放进文件夹
**App Lab**；`disableDeletion: true` 和 `allowUiUpdates: false` 表示 git 里的文件才是准：在浏览器里做的修改无法保存。要修改仪表盘，
导出它的 JSON（📍 **⋮ › Export › Export as JSON**），在 git 里替换 `grafana/dashboards/app-lab.json`，然后运行 `ops:apply`。

**仪表盘 `app-lab.json`：七个面板。**

| 面板 | 类型 | 查询 |
| --- | --- | --- |
| Sites: do they answer over HTTPS? | stat | `probe_success{job="sites"}` |
| Certificates: days left | stat | `(probe_ssl_earliest_cert_expiry{job="sites"} - time()) / 86400` |
| CPU used, per VM | time series | `100 * (1 - avg by (host) (rate(node_cpu_seconds_total{job="node", mode="idle"}[5m])))` |
| Memory used, per VM | time series | `100 * (1 - node_memory_MemAvailable_bytes{job="node"} / node_memory_MemTotal_bytes{job="node"})` |
| Disk used, per VM (/) | time series | 同样的写法，用 `node_filesystem_*{mountpoint="/"}` |
| Last nightly backup of each database | stat | `app_db_backup_last_run_success{kind="daily"}` |
| Logs of the containers | logs | `{host=~".+"}`（Loki） |

在你的电脑上，面板 **Disk used** 一直是空的：Docker Desktop 的根目录不是代理能命名为 `/` 的磁盘。在虚拟机上，它会为每台主机显示一条线。

> **速查 — 第 10 步**
> - 📊 **Grafana：** `https://grafana.example.com`，用户 `admin`，密码 `GRAFANA_ADMIN_PASSWORD`
> - 🧩 **预置：** 数据源和仪表盘来自文件；浏览器里的修改无法保存
> - ✏️ **修改仪表盘：** Export as JSON → 替换 git 里的文件 → `ops:apply`
> - 🔒 **不能注册、不能匿名访问、cookie 安全**

---

## 第 11 步 — `applab` 的门，以及要保护什么

![applab 的门：谁访问哪个端口](../diagrams/ops-07-ports.zh.svg)

| 门 | 谁进来 | 为什么安全 |
| --- | --- | --- |
| `9090` Prometheus、`3100` Loki | 虚拟机的代理，在私有网络上 | pfSense 不会把这些端口从互联网转发进来；`10.10.0.0/24` 之外的任何东西都到不了它们 |
| `3000` Grafana | pfSense，为 `https://grafana.example.com` 转发 | 要登录，不能注册；pfSense 只放行你办公室的地址 |
| `127.0.0.1:9093` Alertmanager | 你，通过 SSH 隧道 | 只绑定在 `applab` 自己身上 |
| `9115` Blackbox | 没有人：没有发布端口 | 只有 Prometheus，在 `ops` 网络里 |
| SSH | 你（`admin`，用你的密钥）和作业（`deploy`） | 只用密钥，不用密码 |
| **Docker 套接字** | **每个作业** | **本身并不安全**：谁拿着它，谁就能启动一个挂载了 `applab` 整个磁盘的容器。所以 `applab` 上不放任何站点和站点的数据，而且只有实验环境的项目可以使用这个 runner |

**由此得出的两条规则。** 绝不要把 `applab` 的 runner 注册给其他项目，或注册成整个 GitLab 的共享 runner：任何项目的流水线都会控制
`applab`。并且让 `/etc/gitlab-runner/config.toml`（令牌）和 `/opt/ops/.env`（Grafana 的密码）只有 `root` 能读；Ansible 写第二个文件时
已经用了权限 `0640`。

> **速查 — 第 11 步**
> - 🔓 **只在私有网络上：** 9090、3100 · **经过 pfSense：** 3000 · **SSH 隧道：** 9093 · **关闭：** 9115
> - ⚠️ **Docker 套接字 = `applab` 上的 root：** 上面不放站点，只给实验环境的项目用
> - 🔐 **`applab` 上的机密：** `config.toml`（runner 令牌）、`/opt/ops/.env`（Grafana）

---

## 第 12 步 — 作业 `ops:apply` 怎样把这一切装上

在 `applab` 上没有人输入 `docker compose up`。手动作业 `ops:apply` 来做这件事，并且在 `compose/ops` 或 `compose/agent` 每次修改之后
再做一次。

**作业，`.gitlab-ci.yml`。**

| 代码 | 意思 |
| --- | --- |
| `ops:apply:` · `extends: .machines` | 镜像 `hashicorp/terraform:1.9`，加上 Ansible、SSH、`curl`、`jq` |
| `tags: [deploy-runner]` | 它在 `applab` 上运行 |
| `when: manual` · `allow_failure: true` | `main` 的流水线上的一个按钮（▶）；不点它也不会阻塞任何东西 |
| `needs: []` | 它不等待其他作业 |
| `resource_group: ops` | 两次运行永远不会重叠 |
| `script: - sh scripts/ops-apply.sh` | 要做的工作 |

**`scripts/ops-apply.sh`，逐行讲解。**

| 行 | 代码 | 意思 |
| --- | --- | --- |
| 10 | `: "${GRAFANA_ADMIN_PASSWORD:?…}"` | 没有 Grafana 的密码就立刻停下 |
| 12–21 | `printf '[{"targets": ["https://%s"' "$STAGING_HOST"` · `for lab in $(labs) … printf ', "https://%s"' …` · `> compose/ops/prometheus/targets/sites.json` | 写站点列表：先 staging，再每个实验室的 `host`；并打印到日志里 |
| 24 | `export GRAFANA_ADMIN_PASSWORD` | 密码通过环境变量交给 Ansible |
| 25 | `ansible_setup app-ops "$OPS_IP"` | 一行的清单：`app-ops ansible_host=10.10.0.10 …`。作业在 **`applab` 上**的一个容器里，登录 `applab` 自己 |
| 26 | `ansible-playbook -i inventory.ini ansible/ops.yml -e "ops_ip=$OPS_IP" -e "grafana_host=$GRAFANA_HOST"` | playbook |

`ansible/ops.yml` 检查 Docker Compose，把 `compose/ops` 复制到 `/opt/ops`，写入 `/opt/ops/.env`，运行
`docker compose up -d --remove-orphans`，文件改变时让 Prometheus 重新读取它们（`docker compose kill -s HUP prometheus`），启动
`applab` 自己的代理（名为 `app-ops`），然后等 Prometheus 和 Grafana 有响应。[Ansible 入门，第 12 步](ANSIBLE.zh.md#第-12-步--实验环境的-deployeryml-和-opsyml逐行讲解)
逐行讲解了它。（它的注释提到一个 `scripts/ops-render.sh`；这个文件并不存在：`ops-apply.sh` 第 12–21 行自己写了列表。）

**其他虚拟机得到什么。** `app-staging` 和每个实验室的代理由 `socle.yml`（`tasks/agent.yml`）启动，在作业 `infra:staging` 和
`<lab>:socle` 里，带着 `ops_ip=10.10.0.10`。新虚拟机会以它的名字自动出现在 Grafana 里。

> **速查 — 第 12 步**
> - ▶️ **`ops:apply`：** 手动，在 `applab` 上，`resource_group: ops`
> - 📝 **`ops-apply.sh`：** 写 `sites.json`，然后通过 SSH 对 `applab` 自己运行 `ansible/ops.yml`
> - 🔁 **修改** `compose/ops` 之后：再运行一次 `ops:apply`；Prometheus 会自己重新加载
> - 📡 **其他虚拟机的代理：** `socle.yml`，在 `infra:staging` 和 `<lab>:socle` 里

---

## 第 13 步 — `applab` 的日常

所有命令都**在 `applab` 上**（`ssh applab`）。

| 你想…… | 命令 |
| --- | --- |
| 看所有在运行的东西 | `docker ps --format "table {{.Names}}\t{{.Status}}"` |
| 只看监控 | `cd /opt/ops && docker compose ps` |
| 读一个工具的日志 | `cd /opt/ops && docker compose logs --tail 50 prometheus` |
| 重启一个工具 | `cd /opt/ops && docker compose restart grafana` |
| 检查 `applab` 的代理 | `cd /opt/app-agent && docker compose logs --tail 20` |
| 看 runner | `sudo gitlab-runner list` · `sudo gitlab-runner verify` |
| 跟踪 runner | `sudo journalctl -u gitlab-runner -f` |
| 看用了多少空间 | `df -h /` · `docker system df` |
| 清理作业留下的旧镜像 | `docker image prune -af --filter "until=168h"` |
| 访问 Alertmanager | 在电脑上：`ssh -L 9093:127.0.0.1:9093 applab`，然后 `http://localhost:9093` |
| 访问 Prometheus 的页面 | 在电脑上：`ssh -L 9090:127.0.0.1:9090 applab`，然后 `http://localhost:9090` |

**什么会把 `applab` 的磁盘（80 GB）写满：** 作业拉取的镜像（每周清理一次）、Prometheus（最多 5 GB）、Loki（14 天的日志），以及容器
自己的日志（每个 3 × 10 MB）。告警 `DiskAlmostFull` 也看着 `applab`，名字是 `app-ops`。

> **速查 — 第 13 步**
> - 🐳 **看：** `docker ps` · `/opt/ops`：`docker compose ps`、`logs`、`restart`
> - 🏃 **Runner：** `gitlab-runner list`、`verify`；`journalctl -u gitlab-runner -f`
> - 🧹 **磁盘：** `docker system df`；`docker image prune -af --filter "until=168h"`
> - 🚇 **隧道：** `ssh -L 9093:127.0.0.1:9093 applab`（Alertmanager）、`-L 9090:…`（Prometheus）

---

## 第 14 步 — 每个初学者都会犯的错误

| 你看到的 | 原因 | 怎么办 |
| --- | --- | --- |
| 一个作业一直 `pending` | 没有在线的 runner 拥有这个作业的全部标签 | 📍 Admin › CI/CD › Runners：`applab-runner` 在线吗，有那个标签吗？`sudo gitlab-runner verify` |
| 虽然有 `--limit 2`，作业却一次只运行一个 | `config.toml` 里 `concurrent = 1` | 设 `concurrent = 2`，然后 `sudo gitlab-runner restart` |
| 作业里出现 `Cannot connect to the Docker daemon` | 套接字没有挂载，或 `applab` 上的 Docker 停了 | `config.toml` 的 `volumes` 那一行；`sudo systemctl status docker` |
| `path / is mounted on / but it is not a shared or slave mount` | 在 Docker Desktop 上运行代理 | 第 6 步的 `compose.override.yml`（仅限电脑） |
| Grafana 里少了一台虚拟机 | 它的代理没有推送：停了、`OPS_IP` 不对，或者到不了 9090/3100 | 在那台虚拟机上：`cd /opt/app-agent && docker compose logs`；`curl -s http://10.10.0.10:9090/-/ready` |
| Loki 说 `Ingester not ready` | Loki 刚刚启动 | 等 15 秒 |
| `GRAFANA_ADMIN_PASSWORD required` | `.env` 不存在，或里面没有密码 | 在 `applab` 上运行 `ops:apply`；在你的电脑上，见第 4 步 |
| 一个在浏览器里能打开的站点探测失败 | `applab` 经过 pfSense 访问站点：路由、DNS 名称或从内部看到的证书有问题 | 在 `applab` 上 `curl -v https://demo.example.com` |
| 只用 HTTP 回答的站点出现 `SiteDown` | `fail_if_not_ssl: true` | 站点必须通过 HTTPS 回答 |
| 新实验室没有被探测 | `sites.json` 是在这个实验室存在之前写的 | 运行 `ops:apply` |
| 仪表盘的修改无法保存 | 预置的仪表盘（`allowUiUpdates: false`） | Export as JSON，放进 git，`ops:apply` |
| 告警触发了却没有消息 | 接收者是 `nobody` | 加一个接收者（第 9 步） |
| 一台夜里关机的虚拟机出现 `BackupTooOld` | 没有运行备份：timer 会在下次启动时补上（`Persistent=true`） | 第二天早上再看，或运行 `db-backup.sh daily` |

> **速查 — 第 14 步**
> - 🏷️ **`pending`：** 标签 · **一次只跑一个作业：** `concurrent`
> - 📡 **少了一台虚拟机：** 代理的日志，然后从那台虚拟机 `curl http://10.10.0.10:9090/-/ready`
> - 🌍 **探测失败：** 从 `applab` 自己测试站点
> - 🔕 **没有消息：** 接收者是 `nobody`

---

## 第 15 步 — 一页看完全部内容

![applab 上运行着什么：实验环境的 runner，以及所有虚拟机的监控](../diagrams/ops-01-applab.zh.svg)

| 工具 | 端口 | `compose/` 里的文件 | 怎么看它 |
| --- | --- | --- | --- |
| gitlab-runner | — | `/etc/gitlab-runner/config.toml`（不在 git 里） | `sudo gitlab-runner list`，📍 Admin › CI/CD › Runners |
| Prometheus | 9090 | `ops/prometheus/prometheus.yml`、`rules/*.yml`、`targets/sites.json` | Query 页面，`/api/v1/query` |
| Blackbox | 9115（内部） | `ops/blackbox/blackbox.yml` | `probe_success` |
| Alertmanager | 127.0.0.1:9093 | `ops/alertmanager/alertmanager.yml` | SSH 隧道；Grafana › Alerting |
| Loki | 3100 | `ops/loki/loki.yml` | Grafana › Explore › Loki |
| Grafana | 3000 | `ops/grafana/provisioning/`、`ops/grafana/dashboards/app-lab.json` | `https://grafana.example.com` |
| Alloy | — | `agent/compose.yml`、`agent/config.alloy` | 在 `/opt/app-agent` 里 `docker compose logs` |

本页的每个命令、查询和文件，都汇总在两页可打印的 **[applab 速查表](APPLAB-CHEATSHEET.zh.md)**里（[English](APPLAB-CHEATSHEET.md)）。

**清理练习。** 停止并删除容器和它们的卷、假的备份文件，以及文件夹：

```powershell
cd $HOME\ops-lab\agent; docker compose down -v
cd $HOME\ops-lab\ops; docker compose down -v
docker run --rm -v /var/lib/app-metrics:/m alpine:3.20 rm -f /m/db_backup_daily.prom
cd $HOME; Remove-Item -Recurse -Force $HOME\ops-lab
```

**接下来去哪里。** [Terraform 入门](TERRAFORM.zh.md)和 [Ansible 入门](ANSIBLE.zh.md)讲解 runner 的作业做了什么；
[把实验环境的站点装到 vSphere](CLOUD.zh.md)会真正搭建 `applab`。官方指南：[GitLab Runner](https://docs.gitlab.com/runner/)、
[Prometheus](https://prometheus.io/docs/introduction/overview/)、[Grafana Alloy](https://grafana.com/docs/alloy/latest/)、
[Loki](https://grafana.com/docs/loki/latest/)、[Grafana](https://grafana.com/docs/grafana/latest/)。
