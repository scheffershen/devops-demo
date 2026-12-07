# `applab` 速查表：runner 和监控

[English](APPLAB-CHEATSHEET.md) · **中文** · 教程：[虚拟机 applab 入门](APPLAB.zh.md) · 另见：[Terraform](TERRAFORM-CHEATSHEET.zh.md)、[Ansible](ANSIBLE-CHEATSHEET.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

[教程](APPLAB.zh.md)里的全部内容，放在一页可以打印的纸上。每一节都指向讲解它的那一步。

![applab 上运行着什么：实验环境的 runner，以及所有虚拟机的监控](../diagrams/ops-01-applab.zh.svg)

## 1. `applab` 上运行着什么（[第 1 步](APPLAB.zh.md#第-1-步--applab-上运行着什么)）

| 工具 | 端口 | 生存方式 | 由谁安装 | 保存的数据 |
| --- | --- | --- | --- | --- |
| gitlab-runner | — | 一直（服务） | 你，手动 | `/etc/gitlab-runner/config.toml` |
| Docker | 套接字 | 一直（服务） | 你，手动 | 镜像、卷 |
| 作业的容器（Terraform、Ansible……） | — | 只在作业期间 | runner | 无 |
| Prometheus | 9090 | 一直（容器） | `ops:apply` | 30 天，最多 5 GB |
| Blackbox | 9115，内部 | 一直 | `ops:apply` | 无 |
| Alertmanager | 127.0.0.1:9093 | 一直 | `ops:apply` | 静默设置、状态 |
| Loki | 3100 | 一直 | `ops:apply` | 14 天的日志 |
| Grafana | 3000 | 一直 | `ops:apply` | 用户、设置 |
| Alloy（代理 `app-ops`） | 127.0.0.1:12345 | 一直 | `ops:apply` | 一个小缓冲区 |

## 2. Runner（[第 3 步](APPLAB.zh.md#第-3-步--gitlab-runner一个作业怎样变成一个容器)）

| 命令（在 `applab` 上） | 做什么 |
| --- | --- |
| `sudo gitlab-runner register --non-interactive --url … --token … --executor docker …` | 注册一个 runner（把实验环境的站点装到 vSphere） |
| `sudo gitlab-runner list` · `verify` | 列出 runner · 向 GitLab 核对它们的令牌 |
| `sudo gitlab-runner status` · `restart` | 服务是否在运行 · 编辑 `config.toml` 后重启 |
| `sudo journalctl -u gitlab-runner -f` | 跟踪 runner 的日志 |
| `sudo gitlab-runner unregister --name applab-runner` | 删除一个 runner（也要在 GitLab 里删除） |

| `config.toml` | 意思 |
| --- | --- |
| `concurrent = 2` | 整个程序同时运行的作业数（新文件里是 `1`） |
| `[[runners]] limit = 2` | 这个 runner 同时运行的作业数 |
| `check_interval = 0` | 每 3 秒问一次 GitLab（默认） |
| `executor = "docker"` | 每个作业一个全新的容器 |
| `[runners.docker] image = "alpine:3.20"` | 没有指定镜像的作业用的镜像 |
| `privileged = false` | 保持这样 |
| `volumes = ["/var/run/docker.sock:/var/run/docker.sock", "/cache"]` | 把 Docker 借给作业 = `applab` 上的 root |
| `pull_policy = ["if-not-present"]` | 复用本地镜像 |
| `token = "glrt-…"` | **机密**：文件只让 root 读 |

**标签：** 作业只在拥有它**全部**标签的 runner 上运行。`applab-runner`：`back-runner`、`front-runner`、`staging-runner`、
`deploy-runner`。没有匹配的在线 runner = 永远 `pending`。

## 3. 在电脑上运行监控（[第 4 步](APPLAB.zh.md#第-4-步--监控在你的电脑上)）

```powershell
mkdir $HOME\ops-lab
Copy-Item -Recurse repos\deploy-cloud\compose\ops, repos\deploy-cloud\compose\agent $HOME\ops-lab\
cd $HOME\ops-lab\ops
Set-Content .env "GRAFANA_HOST=localhost:3000`nGRAFANA_ADMIN_PASSWORD=lab-only-password"
Set-Content prometheus\targets\sites.json '[{"targets": ["https://example.com", "https://expired.badssl.com"]}]'
docker compose up -d
cd ..\agent
Set-Content .env "AGENT_HOST=my-pc`nOPS_IP=127.0.0.1"
# 仅限 Docker Desktop：compose.override.yml 写  services: alloy: volumes: - /:/host:ro
docker compose up -d
```

| 准备好了吗？ | 回答 |
| --- | --- |
| `curl.exe -s localhost:9090/-/ready` | `Prometheus Server is Ready.` |
| `curl.exe -s localhost:9093/-/ready` | `OK` |
| `curl.exe -s localhost:3000/api/health` | `"database": "ok"` |
| `curl.exe -s localhost:3100/ready` | `ready`（约 15 秒后） |

清理：在 `agent` 和 `ops` 里各执行 `docker compose down -v`。

## 4. Prometheus 和 PromQL（[第 5 步](APPLAB.zh.md#第-5-步--prometheus数字)）

| 表达式 | 读作 |
| --- | --- |
| `up` | 1 = 这个目标能取到 |
| `metric{label="x"}` · `{label=~"a\|b"}` · `{label!="x"}` | 按标签过滤：等于 · 模式 · 不等于 |
| `rate(counter[5m])` | 5 分钟内每秒的增长 |
| `avg by (host) (…)` · `sum by (…)` · `max_over_time(x[24h])` | 分组 · 求和 · 一段时间内的最大值 |
| `a / b * 100 > 85` | 算术，然后只保留大于 85 的序列 |
| `x unless y` | `x` 里有、`y` 里没有的序列 |
| `time()` | 现在，以秒为单位 |

| 实验环境的指标 | 来自 |
| --- | --- |
| `node_cpu_seconds_total`、`node_memory_*`、`node_filesystem_*`、`node_boot_time_seconds`（`job="node"`） | 代理 |
| `probe_success`、`probe_ssl_earliest_cert_expiry`（`job="sites"`） | Blackbox |
| `app_db_backup_last_run_success`、`app_db_backup_last_run_timestamp_seconds` | `db-backup.sh`，经由代理 |

API：`/api/v1/query?query=…` · `/api/v1/targets` · `/api/v1/rules` · `/api/v1/alerts`。

## 5. Alloy，代理（[第 6 步](APPLAB.zh.md#第-6-步--alloy每台虚拟机的代理)）

| `config.alloy` 里的组件 | 作用 |
| --- | --- |
| `prometheus.exporter.unix "vm"`（+ `textfile`） | 虚拟机的数字，以及 `/var/lib/app-metrics` 里的 `*.prom` 文件 |
| `prometheus.scrape "vm"` | 每 30 秒读取它们 |
| `prometheus.relabel "vm"` | 设置 `job="node"` |
| `prometheus.remote_write "ops"` | 推送到 `http://OPS_IP:9090/api/v1/write`，带标签 `host` |
| `discovery.docker` + `discovery.relabel` | 列出容器；标签 `container` 去掉斜杠 |
| `loki.source.docker` + `loki.write "ops"` | 读取它们的日志；推送到 `http://OPS_IP:3100/loki/api/v1/push` |

设置：`/opt/app-agent/.env` → `AGENT_HOST`、`OPS_IP`。推送，而不是拉取：`applab` 从不进入虚拟机。

## 6. Loki 和 LogQL（[第 7 步](APPLAB.zh.md#第-7-步--loki日志)）

| 查询 | 读作 |
| --- | --- |
| `{host="app-demo"}` | 一台虚拟机的每一行 |
| `{host="app-demo", container="app-prod-demo-back-1"}` | 一个容器 |
| `{…} \|= "error"` · `!= "debug"` | 包含 · 不包含某个词的行 |
| `{…} \|~ "(?i)fatal\|panic"` | 匹配某个模式的行 |
| `count_over_time({…} \|= "error" [5m])` | 5 分钟内有多少这样的行 |

API：`/loki/api/v1/label/host/values` · `/loki/api/v1/query_range?query=…`。保存 14 天（`retention_period: 336h`）。

## 7. Blackbox 和探测（[第 8 步](APPLAB.zh.md#第-8-步--blackbox站点的-https-探测)）

```text
GET http://blackbox:9115/probe?module=https_2xx&target=https://demo.example.com
```

| 部分 | 在哪里 |
| --- | --- |
| 模块 `https_2xx`：10 秒、IPv4、必须 HTTPS、跟随重定向、任何 2xx | `blackbox/blackbox.yml` |
| 作业 `sites`，每 60 秒，`metrics_path: /probe` | `prometheus/prometheus.yml` 第 23–37 行 |
| relabel：地址 → `?target=` → 标签 `instance`；请求 → `blackbox:9115` | 同上，第 30–37 行 |
| 站点列表 | `prometheus/targets/sites.json`，由 `ops:apply` 写入 |

## 8. 告警（[第 9 步](APPLAB.zh.md#第-9-步--告警规则和-alertmanager)）

| 告警 | 什么时候触发 | `for` |
| --- | --- | --- |
| `SiteDown` | `probe_success == 0` | 2m |
| `CertificateExpiresSoon` | 不到 14 天 | 1h |
| `HostSilent` | 24 小时内出现过的主机现在什么都不发 | 3m |
| `DiskAlmostFull` · `MemoryAlmostFull` | 磁盘 > 85 % · 内存 > 90 % | 10m |
| `BackupFailed` · `BackupTooOld` | 上次每晚备份失败 · 36 小时没有备份 | 5m · 10m |

状态：**inactive → pending → firing**。Alertmanager：`group_by [alertname, host, instance]`、`group_wait 30s`、`group_interval 5m`、
`repeat_interval 12h`，接收者 `nobody`（什么都不发）。想收到通知：加一个接收者（`email_configs`、Slack、webhook），它的密码是 `applab`
上的一个文件。

![一个告警的一生：从一条规则到一条消息](../diagrams/ops-06-alert.zh.svg)

## 9. Grafana（[第 10 步](APPLAB.zh.md#第-10-步--grafana你打开的那个页面)）

| 什么 | 在哪里 |
| --- | --- |
| 地址 · 用户 | `https://grafana.example.com` · `admin` / `GRAFANA_ADMIN_PASSWORD` |
| 仪表盘 | 📍 Dashboards › App Lab › **App Lab: sites and VMs**（7 个面板） |
| 日志 | 📍 Explore › Loki |
| 告警 | 📍 Alerting › Alert rules（数据源管理：Prometheus） |
| 数据源 | `provisioning/datasources/datasources.yml`（uid 为 `prometheus`、`loki`、`alertmanager`） |
| 修改仪表盘 | Export as JSON → git 里的 `grafana/dashboards/app-lab.json` → `ops:apply` |

## 10. 门和机密（[第 11 步](APPLAB.zh.md#第-11-步--applab-的门以及要保护什么)）

| 门 | 谁 | |
| --- | --- | --- |
| 9090、3100 | 代理，私有网络 | pfSense 不转发 |
| 3000 | pfSense → `grafana.example.com` | 只放行办公室地址，要登录 |
| 127.0.0.1:9093 | `ssh -L 9093:127.0.0.1:9093 applab` | |
| 9115 | 只有 Prometheus | 没有发布 |
| Docker 套接字 | 每个作业 | = `applab` 上的 root：上面不放站点，只给实验环境的项目用 |

`applab` 上的机密：`/etc/gitlab-runner/config.toml`（runner 令牌）、`/opt/ops/.env`（Grafana 密码）。

## 11. `ops:apply`（[第 12 步](APPLAB.zh.md#第-12-步--作业-opsapply-怎样把这一切装上)）

在 `main` 上 ▶ 手动 · `tags: [deploy-runner]` · `resource_group: ops` → `scripts/ops-apply.sh`：写入 `sites.json`（staging + 每个实验室
的 `host`），然后通过 SSH 对 `applab` 自己（`app-ops`、`10.10.0.10`）运行 `ansible/ops.yml`：复制到 `/opt/ops`、`.env`、
`docker compose up -d --remove-orphans`、重新加载 Prometheus、启动代理、等待。

## 12. 日常和出错时（[第 13–14 步](APPLAB.zh.md#第-14-步--每个初学者都会犯的错误)）

| 需要 | 命令（在 `applab` 上） |
| --- | --- |
| 在运行什么 | `docker ps` · `cd /opt/ops && docker compose ps` |
| 一个工具的日志 · 重启它 | `docker compose logs --tail 50 <服务>` · `docker compose restart <服务>` |
| 磁盘 | `df -h /` · `docker system df` · `docker image prune -af --filter "until=168h"` |

| 症状 | 先做什么 |
| --- | --- |
| 作业 `pending` | runner 在线并有全部标签吗？`gitlab-runner verify` |
| 一次只跑一个作业 | `config.toml` 里 `concurrent = 2`，重启 |
| Grafana 里少了一台虚拟机 | 它的代理日志；从那台虚拟机 `curl http://10.10.0.10:9090/-/ready` |
| 探测失败，但浏览器能打开站点 | 从 `applab` 上 `curl -v https://<站点>` |
| 新实验室没有被探测 | `ops:apply` |
| 仪表盘修改保存不了 | 它是预置的：在 git 里改 JSON |
| 有告警却没有消息 | 接收者是 `nobody` |

## 13. 五条规则

1. 🔐 **Docker 套接字就是 root**：`applab` 上不放站点，它的 runner 只服务实验环境的项目。
2. 📡 **只推送，从不拉取**：虚拟机发到 `applab:9090` 和 `:3100`；`applab` 不需要进入它们的门。
3. 📝 **文件才是准**：规则、数据源和仪表盘都在 git 里；`ops:apply` 把它们放到 `applab` 上。
4. 🚨 **没人接收的告警只是一行日志**：上生产之前加一个接收者。
5. 🧹 **看好 `applab` 自己的磁盘**：作业的镜像、5 GB 的 Prometheus、14 天的 Loki。
