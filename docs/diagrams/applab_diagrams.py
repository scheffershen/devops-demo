"""Draw the diagrams of docs/cloud/APPLAB(.zh).md: the tools of the VM applab, the lab's runner and its monitoring.

    python docs/diagrams/applab_diagrams.py

Same look and helpers as flow_animated.py, terraform_diagrams.py and ansible_diagrams.py (icons, hand-written letters,
dots that travel along the arrows, a title on top). Writes, next to this script, each diagram twice: `<name>.svg`
(English) and `<name>.zh.svg` (Chinese). Edit the descriptions here, never the SVG files.

    ops-01-applab    what runs on applab: always, or only during a job
    ops-02-job       how the runner turns a job of GitLab into a container, and back
    ops-03-numbers   a VM's numbers: from its kernel to a Grafana panel
    ops-04-logs      a container's logs: from its output to Grafana
    ops-05-probes    the HTTPS probes of the sites: Prometheus asks blackbox
    ops-06-alert     the life of an alert: inactive, pending, firing, Alertmanager
    ops-07-ports     the doors of applab: who reaches which port
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_animated import (CORAL, HERE, INK, PURPLE, SUB, TEAL, T, chain_diagram, render,  # noqa: E402
                           rows_diagram)


def same(s: str) -> dict:
    return T(s, s)


def ops_applab() -> dict:
    return rows_diagram(
        "ops-01-applab", T("What runs on applab: the lab's runner, and the monitoring of every VM",
                           "applab 上运行着什么：实验环境的 runner，以及所有虚拟机的监控"),
        (T("The tool", "工具"), T("What it does · when it runs", "它做什么 · 什么时候运行")),
        [
            (PURPLE, "pipeline", same("gitlab-runner"), T("a service of Ubuntu", "Ubuntu 的一个服务"),
             "pipeline", T("Asks GitLab for jobs, every few seconds", "每隔几秒向 GitLab 要作业"),
             T("always · installed by hand (sites guide, Step 5)", "一直运行 · 手动安装（站点指南第 5 步）")),
            (PURPLE, "box", same("Docker"), T("the engine of the containers", "容器的引擎"),
             "box", T("Runs each job in a fresh container", "在一个全新的容器里运行每个作业"),
             T("always · its socket is lent to the jobs", "一直运行 · 它的套接字借给作业使用")),
            (CORAL, "gear", T("Terraform, Ansible", "Terraform、Ansible"), same("hashicorp/terraform:1.9"),
             "gear", T("Create and fill the VMs", "创建并填充虚拟机"),
             T("only during a job · deleted with its container", "只在作业期间 · 随容器一起删除")),
            (TEAL, "database", same("Prometheus  :9090"), T("numbers, 30 days", "数字，30 天"),
             "database", T("Keeps the numbers the agents push", "保存代理推送过来的数字"),
             T("always · and checks the alert rules every 30 s", "一直运行 · 每 30 秒检查一次告警规则")),
            (TEAL, "globe", same("Blackbox  :9115"), T("the prober", "探测器"),
             "globe", T("Opens each site over HTTPS, as a visitor", "像访客一样通过 HTTPS 打开每个站点"),
             T("always · asked by Prometheus every minute", "一直运行 · Prometheus 每分钟问它一次")),
            (TEAL, "shield", same("Alertmanager  :9093"), T("the alerts", "告警"),
             "shield", T("Groups the alerts Prometheus raises", "把 Prometheus 发出的告警分组"),
             T("always · sends them nowhere yet", "一直运行 · 目前不发送到任何地方")),
            (TEAL, "repo", same("Loki  :3100"), T("logs, 14 days", "日志，14 天"),
             "repo", T("Keeps the containers' logs the agents push", "保存代理推送过来的容器日志"),
             T("always", "一直运行")),
            (TEAL, "check", same("Grafana  :3000"), T("the dashboards", "仪表盘"),
             "check", T("Shows all of it: the only page you open", "把这一切展示出来：你唯一要打开的页面"),
             same("https://grafana.example.com")),
            (TEAL, "send", same("Alloy"), T("the agent, on every VM", "代理，每台虚拟机上都有"),
             "send", T("Pushes numbers and logs to applab", "把数字和日志推送到 applab"),
             T("always · applab has its own, named app-ops", "一直运行 · applab 自己也有一个，名为 app-ops")),
        ],
        [(PURPLE, T("installed by hand on applab: the runner and Docker", "手动安装在 applab 上：runner 和 Docker")),
         (CORAL, T("only inside a job's container, never installed", "只在作业的容器里，从不安装")),
         (TEAL, T("containers started by the job ops:apply (compose/ops, compose/agent)", "由作业 ops:apply 启动的容器（compose/ops、compose/agent）"))],
        lw=330, rw=470)


def ops_job() -> dict:
    return chain_diagram(
        "ops-02-job", T("How the runner turns a job of GitLab into a container, and back",
                        "runner 怎样把 GitLab 的一个作业变成一个容器，再交回结果"),
        [
            (PURPLE, "pipeline", T("a pending job", "一个待运行的作业"), T("in GitLab, with tags\n[deploy-runner]", "在 GitLab 里，带标签\n[deploy-runner]")),
            (TEAL, "send", T("the runner asks", "runner 来要"), T("every 3 s: any job\nfor my tags?", "每 3 秒：有我这些\n标签的作业吗？")),
            (TEAL, "box", same("docker pull"), T("the job's image,\nif not there yet", "作业的镜像，\n还没有时才拉取")),
            (TEAL, "key", T("a container", "一个容器"), T("+ the Docker socket\n+ CI variables", "+ Docker 套接字\n+ CI 变量")),
            (TEAL, "repo", same("git clone"), T("the repo, at the\npipeline's commit", "仓库，在流水线的\n那次提交上")),
            (TEAL, "gear", same("script:"), T("each line in order;\nstops at an error", "按顺序执行每一行；\n出错就停")),
            (TEAL, "send", T("the log", "日志"), T("streamed to GitLab\nas it is written", "边写边传到\nGitLab")),
            (PURPLE, "check", T("passed / failed", "通过 / 失败"), T("the container\nis deleted", "容器被删除")),
        ], 4,
        [(PURPLE, T("in GitLab: what you see in Build › Jobs", "在 GitLab 里：你在 Build › Jobs 看到的")),
         (TEAL, T("on applab: the runner and Docker do the work", "在 applab 上：runner 和 Docker 干活"))],
        (T("Find a job, prepare its container", "找到作业，准备它的容器"), T("Run it, report it, throw it away", "运行它、报告它、扔掉它")))


def ops_numbers() -> dict:
    return chain_diagram(
        "ops-03-numbers", T("A VM's numbers: from its kernel to a Grafana panel",
                            "一台虚拟机的数字：从它的内核到 Grafana 的面板"),
        [
            (PURPLE, "server", T("the VM", "虚拟机"), T("/proc, /sys: CPU,\nmemory, disk", "/proc、/sys：CPU、\n内存、磁盘")),
            (TEAL, "gear", T("Alloy reads", "Alloy 读取"), same("prometheus.exporter\n.unix, every 30 s")),
            (TEAL, "tag", T("labels", "标签"), same("job=\"node\"\nhost=\"app-demo\"")),
            (TEAL, "send", same("remote_write"), T("POST to applab\n:9090/api/v1/write", "POST 到 applab\n:9090/api/v1/write")),
            (TEAL, "database", same("Prometheus"), T("keeps 30 days\n(5 GB at most)", "保存 30 天\n（最多 5 GB）")),
            (CORAL, "shield", T("alert rules", "告警规则"), T("DiskAlmostFull,\nHostSilent…", "DiskAlmostFull、\nHostSilent……")),
            (TEAL, "tag", same("PromQL"), T("100 * (1 - avail\n/ size)", "100 * (1 - avail\n/ size)")),
            (TEAL, "check", T("Grafana panel", "Grafana 面板"), T("Disk used, per VM:\none line per host", "每台虚拟机的磁盘：\n每个 host 一条线")),
        ], 4,
        [(PURPLE, T("on each VM: the numbers are born there", "在每台虚拟机上：数字在那里产生")),
         (TEAL, T("pushed by the agent: applab never reaches into a VM", "由代理推送：applab 从不进入虚拟机")),
         (CORAL, T("checked every 30 s: an alert when a rule stays true", "每 30 秒检查一次：规则一直为真就告警"))],
        (T("On the VM", "在虚拟机上"), T("On applab", "在 applab 上")))


def ops_logs() -> dict:
    return chain_diagram(
        "ops-04-logs", T("A container's logs: from what it prints to Grafana",
                         "一个容器的日志：从它打印的内容到 Grafana"),
        [
            (PURPLE, "box", T("a container", "一个容器"), T("app-prod-demo-back-1\nprints a line", "app-prod-demo-back-1\n打印一行")),
            (TEAL, "repo", same("Docker"), T("keeps it (json-file,\n3 × 10 MB)", "保存它（json-file，\n3 × 10 MB）")),
            (TEAL, "key", T("Alloy reads", "Alloy 读取"), T("through the socket\n(read-only)", "通过套接字\n（只读）")),
            (TEAL, "tag", T("labels", "标签"), same("host=\"app-demo\"\ncontainer=\"…-back-1\"")),
            (TEAL, "send", T("push", "推送"), same("applab:3100/loki\n/api/v1/push")),
            (TEAL, "database", same("Loki"), T("keeps 14 days\non applab's disk", "在 applab 的磁盘上\n保存 14 天")),
            (TEAL, "tag", same("LogQL"), same("{host=\"app-demo\"}\n|= \"error\"")),
            (TEAL, "check", T("Grafana", "Grafana"), T("Explore, or the\npanel Logs", "Explore，或者\nLogs 面板")),
        ], 4,
        [(PURPLE, T("on each VM: what the site's containers print", "在每台虚拟机上：站点容器打印的内容")),
         (TEAL, T("labels decide how you find a line later: host and container", "标签决定之后怎样找到一行：host 和 container"))],
        (T("On the VM", "在虚拟机上"), T("On applab", "在 applab 上")))


def ops_probes() -> dict:
    return chain_diagram(
        "ops-05-probes", T("The HTTPS probes: Prometheus asks blackbox to visit each site",
                           "HTTPS 探测：Prometheus 让 blackbox 去访问每个站点"),
        [
            (PURPLE, "gear", same("ops:apply"), T("writes sites.json\nfrom site.env, clients/", "根据 site.env、clients/\n写入 sites.json")),
            (TEAL, "tag", same("file_sd"), T("Prometheus reads\nthe list by itself", "Prometheus 自己\n读取这份列表")),
            (TEAL, "send", same("blackbox:9115"), T("/probe?target=\nhttps://demo…", "/probe?target=\nhttps://demo…")),
            (TEAL, "globe", T("HTTPS visit", "HTTPS 访问"), T("through pfSense,\nlike a visitor", "经过 pfSense，\n像访客一样")),
            (TEAL, "check", same("probe_success"), T("1 = 2xx and a\nvalid certificate", "1 = 2xx 且\n证书有效")),
            (TEAL, "tag", same("cert expiry"), same("probe_ssl_earliest\n_cert_expiry")),
            (CORAL, "shield", same("SiteDown"), T("probe_success == 0\nfor 2 minutes", "probe_success == 0\n持续 2 分钟")),
            (TEAL, "check", T("Grafana", "Grafana"), T("Sites: UP / DOWN\nCertificates: days", "站点：UP / DOWN\n证书：剩余天数")),
        ], 4,
        [(PURPLE, T("the list of sites is written by the job: a new lab is probed after ops:apply", "站点列表由作业写入：新实验室在 ops:apply 之后开始被探测")),
         (TEAL, T("one HTTPS visit per site and per minute", "每个站点每分钟一次 HTTPS 访问")),
         (CORAL, T("an alert when a site stays down", "站点一直宕机就告警"))],
        (T("Who to probe, and how", "探测谁，怎么探测"), T("What comes back", "返回了什么")))


def ops_alert() -> dict:
    return chain_diagram(
        "ops-06-alert", T("The life of an alert: from a rule to a message",
                          "一个告警的一生：从一条规则到一条消息"),
        [
            (TEAL, "check", same("inactive"), T("the rule's expr\nis false", "规则的 expr\n为假")),
            (TEAL, "tag", same("pending"), T("expr true, but not\nfor long enough", "expr 为真，但\n持续时间还不够")),
            (CORAL, "shield", same("firing"), T("true for the whole\nfor: (2m, 5m, 10m)", "在整个 for: 期间\n都为真（2m、5m、10m）")),
            (TEAL, "send", same("Alertmanager"), T("group_by alertname,\nhost, instance", "按 alertname、\nhost、instance 分组")),
            (TEAL, "gear", T("wait, group", "等待、分组"), T("group_wait 30 s\nrepeat every 12 h", "group_wait 30 秒\n每 12 小时重复")),
            (PURPLE, "person", T("receiver", "接收者"), T("nobody (lab):\nadd e-mail or chat", "nobody（实验环境）：\n加上邮件或聊天")),
        ], 3,
        [(TEAL, T("Prometheus checks every rule every 30 s", "Prometheus 每 30 秒检查一次每条规则")),
         (CORAL, T("firing: shown in Grafana › Alerting, and sent to Alertmanager", "firing：显示在 Grafana › Alerting，并发送给 Alertmanager")),
         (PURPLE, T("who is told: the receiver; in the lab, nobody yet", "谁会收到通知：接收者；实验环境里目前没有人"))],
        (T("In Prometheus", "在 Prometheus 里"), T("In Alertmanager", "在 Alertmanager 里")))


def ops_ports() -> dict:
    return rows_diagram(
        "ops-07-ports", T("The doors of applab: who reaches which port", "applab 的门：谁访问哪个端口"),
        (T("Who knocks", "谁来敲门"), T("Which door of applab, and why", "applab 的哪扇门，为什么")),
        [
            (PURPLE, "send", T("the agents of the VMs", "虚拟机的代理"), same("10.10.0.20, 10.10.0.30"),
             "database", same(":9090  Prometheus"), T("remote write of the numbers · private network", "推送数字（remote write）· 私有网络")),
            (PURPLE, "send", T("the agents of the VMs", "虚拟机的代理"), same("10.10.0.20, 10.10.0.30"),
             "repo", same(":3100  Loki"), T("push of the logs · private network", "推送日志 · 私有网络")),
            (PURPLE, "globe", T("you, through pfSense", "你，经过 pfSense"), same("https://grafana.example.com"),
             "check", same(":3000  Grafana"), T("the only public page; office address only", "唯一的公开页面；只允许办公室地址")),
            (PURPLE, "key", T("you, with an SSH tunnel", "你，通过 SSH 隧道"), same("ssh -L 9093:127.0.0.1:9093 applab"),
             "shield", same("127.0.0.1:9093  Alertmanager"), T("bound to applab itself: no one else", "只绑定在 applab 自己身上：别人进不来")),
            (CORAL, "cross", T("nobody from outside", "外面的任何人都不行"), T("not published", "没有发布端口"),
             "globe", same("blackbox :9115"), T("only Prometheus, on the network ops", "只有 Prometheus，在 ops 网络里")),
            (CORAL, "box", T("the jobs' containers", "作业的容器"), same("/var/run/docker.sock"),
             "box", T("Docker itself", "Docker 本身"), T("whoever holds the socket controls applab", "谁拿着套接字，谁就控制 applab")),
        ],
        [(PURPLE, T("allowed on purpose", "有意允许的")),
         (CORAL, T("closed, or powerful: keep it that way", "关闭的，或者权力很大的：保持这样"))],
        lw=330, rw=440)


def main() -> None:
    for d in (ops_applab(), ops_job(), ops_numbers(), ops_logs(), ops_probes(), ops_alert(), ops_ports()):
        ids = {e[0] for e in d["edges"]}
        assert all(dt[0] in ids for dt in d["dots"]), d["name"] + ": a dot names an arrow that does not exist"
        for lang, suffix in (("en", ""), ("zh", ".zh")):
            svg = render(d, lang)
            svg = svg.replace(f'y="36" text-anchor="middle" font-size="13.5" fill="{SUB}">',
                              f'y="38" text-anchor="middle" font-size="17" font-weight="700" fill="{INK}">', 1)
            path = os.path.join(HERE, f'{d["name"]}{suffix}.svg')
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(svg)
            print("wrote", os.path.relpath(path, os.path.dirname(os.path.dirname(HERE))))


if __name__ == "__main__":
    main()
