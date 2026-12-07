"""Draw the animated diagrams as SVG files: icons, hand-written letters, and dots that travel along the arrows.

    python docs/diagrams/flow_animated.py

Writes, next to this script, each diagram twice: `<name>.svg` (English) and `<name>.zh.svg` (Chinese).

    devops-flow        from git push to production: GitLab, its runner, the staging VM, the prod VM
    cloud-architecture   the machines and services on vSphere, and who talks to whom
    cloud-01 to cloud-05   the five other pictures of docs/cloud/CLOUD(.zh).md
    dcloud-01 to dcloud-07 the pictures of docs/cloud/DEPLOY(.zh).md, the tour of the deploy-cloud repo

The moving dots are SVG animations: they play in a browser and in a Markdown page, with no script. Edit the
descriptions here, never the SVG files: they are overwritten on every run. The script warns when a label is
probably wider than its box. No dependency beyond the Python standard library.

Their look is their own, not the one of build.py: each is one picture of a whole, where the others explain one step.
"""

from __future__ import annotations

import math
import os
from xml.sax.saxutils import escape

from svg_motion import fraction as f, moving_dot

HERE = os.path.dirname(os.path.abspath(__file__))

FONT = "'Comic Sans MS', 'Segoe Print', 'Chalkboard SE', 'Comic Neue', 'KaiTi', 'STKaiti', 'Kaiti SC', cursive"
INK = "#1F2D2B"
SUB = "#4F5F5C"
PANEL_FILL, PANEL_STROKE = "#EEF6F5", "#9DBDB8"
ZONE_FILL, ZONE_STROKE = "#F8FCFB", "#9DBDB8"
#           fill       stroke     icon fill  dot
TEAL = ("#CFE8E0", "#8CC5B6", "#3FBFA4", "#1FA455")
PURPLE = ("#DDD2EA", "#A56CC6", "#B46BD6", "#A14FCB")
CORAL = ("#F7D9D2", "#DD8E7F", "#EE7B66", "#D8442F")


def T(en: str, zh: str) -> dict:
    return {"en": en, "zh": zh}


# ---------------------------------------------------------------------------------------------------------------------
# Icons: drawn in a 28 x 28 square, dark outline, one accent colour.

def icon(name: str, x: float, y: float, accent: str) -> str:
    s = f'fill="none" stroke="{INK}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
    a = f'fill="{accent}" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round"'
    w = f'fill="#FFFFFF" stroke="{INK}" stroke-width="1.6" stroke-linejoin="round"'
    tick = 'fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"'
    if name == "tag":
        body = (f'<path {a} d="M3,4 H14 L25,15 L15,25 L3,13 Z"/>'
                f'<circle {w} cx="8.5" cy="9.5" r="2.2"/>')
    elif name == "repo":
        body = (f'<path {s} d="M8,8.5 V19.5 M20,12.5 C20,18 8,14.5 8,19.5"/>'
                f'<circle {a} cx="8" cy="6" r="3"/><circle {a} cx="8" cy="22" r="3"/><circle {w} cx="20" cy="10" r="3"/>')
    elif name == "pipeline":
        body = (f'<path {s} d="M7,14 H21"/>'
                f'<circle {a} cx="4.5" cy="14" r="4"/><circle {w} cx="14" cy="14" r="4"/><circle {a} cx="23.5" cy="14" r="4"/>'
                f'<path {s} d="M12.3,14.2 L13.6,15.5 L15.9,12.7"/>')
    elif name == "gear":
        teeth = "".join(
            f"M{14 + 7.5 * math.cos(k * math.pi / 4):.1f},{14 + 7.5 * math.sin(k * math.pi / 4):.1f} "
            f"L{14 + 11.5 * math.cos(k * math.pi / 4):.1f},{14 + 11.5 * math.sin(k * math.pi / 4):.1f} "
            for k in range(8))
        body = (f'<path fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round" d="{teeth}"/>'
                f'<circle {a} cx="14" cy="14" r="8"/><circle {w} cx="14" cy="14" r="3.2"/>')
    elif name == "box":
        body = (f'<path {a} d="M14,2.5 L24.5,8.2 V19.8 L14,25.5 L3.5,19.8 V8.2 Z"/>'
                f'<path {s} d="M3.5,8.2 L14,14 L24.5,8.2 M14,14 V25.5"/>')
    elif name == "send":
        body = (f'<path {a} d="M3,13 L25,3 L17,25 L13,16 Z"/>'
                f'<path {s} d="M13,16 L25,3"/>')
    elif name == "check":
        body = f'<circle {a} cx="14" cy="14" r="11"/><path {tick} d="M8.5,14.5 L12.5,18.5 L19.5,10"/>'
    elif name == "server":
        body = (f'<rect {w} x="3" y="4" width="22" height="9" rx="2.5"/><rect {a} x="3" y="15" width="22" height="9" rx="2.5"/>'
                f'<circle fill="{INK}" cx="7.5" cy="8.5" r="1.3"/><circle fill="{INK}" cx="7.5" cy="19.5" r="1.3"/>'
                f'<path {s} d="M12,8.5 H21 M12,19.5 H21"/>')
    elif name == "globe":
        body = (f'<circle {a} cx="14" cy="14" r="11"/>'
                f'<ellipse {s} cx="14" cy="14" rx="4.8" ry="11"/><path {s} d="M3,14 H25 M5,8 H23 M5,20 H23"/>')
    elif name == "person":
        body = (f'<path {a} d="M4,25.5 C4,18.5 8.5,15.5 14,15.5 C19.5,15.5 24,18.5 24,25.5 Z"/>'
                f'<circle {w} cx="14" cy="8.5" r="5.2"/>')
    elif name == "shield":
        body = (f'<path {a} d="M14,2.5 L24,6 V13 C24,19.5 19.8,23.6 14,25.8 C8.2,23.6 4,19.5 4,13 V6 Z"/>'
                f'<path {tick} d="M9.5,13.5 L12.8,17 L18.8,10.2"/>')
    elif name == "database":
        body = (f'<path {a} d="M4,6.5 V21.5 C4,23.7 8.5,25.5 14,25.5 C19.5,25.5 24,23.7 24,21.5 V6.5 Z"/>'
                f'<ellipse {w} cx="14" cy="6.5" rx="10" ry="4"/>'
                f'<path {s} d="M4,11.5 C4,13.7 8.5,15.5 14,15.5 C19.5,15.5 24,13.7 24,11.5 '
                f'M4,16.5 C4,18.7 8.5,20.5 14,20.5 C19.5,20.5 24,18.7 24,16.5"/>')
    elif name == "bucket":
        body = (f'<path {a} d="M4,7 L7.5,23.5 C7.5,24.8 10.4,25.8 14,25.8 C17.6,25.8 20.5,24.8 20.5,23.5 L24,7 Z"/>'
                f'<ellipse {w} cx="14" cy="7" rx="10" ry="3.6"/>'
                f'<path {s} d="M5.3,13.5 C8,15.3 20,15.3 22.7,13.5"/>')
    elif name == "key":
        body = (f'<path {s} d="M13.5,14 H25.5 M21.5,14 V19 M25.5,14 V17.5"/>'
                f'<circle {a} cx="8.5" cy="14" r="6"/><circle {w} cx="8.5" cy="14" r="2"/>')
    elif name == "cross":
        body = f'<circle {a} cx="14" cy="14" r="11"/><path {tick} d="M9.5,9.5 L18.5,18.5 M18.5,9.5 L9.5,18.5"/>'
    else:
        raise KeyError(name)
    return f'<g transform="translate({x:.1f},{y:.1f})">{body}</g>'


# ---------------------------------------------------------------------------------------------------------------------
# Diagram 1: from git push to production. One dot per arrow, each in its own part of the story.

def devops_flow() -> dict:
    cx, side = 370, 86  # centre of the main column; the release's own path, on the left
    p1, p2, p3, p4, p5, p6, p7 = (0.0, 1.2), (1.2, 2.2), (2.2, 3.4), (3.4, 4.6), (4.6, 5.6), (5.6, 6.6), (6.6, 7.6)
    edges = [
        # id     path                                                    colour  (start, end) of its dot
        ("e1a", "M250,122 C250,156 350,150 350,180", TEAL, p1),
        ("e1b", f"M{cx},122 V180", TEAL, p1),
        ("e1c", "M490,122 C490,156 390,150 390,180", TEAL, p1),
        ("e2", f"M{cx},246 V300", TEAL, p2),
        ("e3a", "M340,366 C340,398 227,388 227,420", TEAL, p3),
        ("e3b", f"M{cx},366 V420", TEAL, p3),
        ("e3c", "M400,366 C400,398 513,388 513,420", TEAL, p3),
        ("e4a", "M227,512 C227,546 350,536 350,566", TEAL, p4),
        ("e4b", f"M{cx},512 V566", TEAL, p4),
        ("e4c", "M513,512 C513,546 390,536 390,566", TEAL, p4),
        ("eR", f"M{side},122 V701 Q{side},725 {side + 24},725 H216", PURPLE, (0.0, 5.6)),
        ("e5", f"M{cx},632 V690", PURPLE, p5),
        ("e6", f"M{cx},756 V810", PURPLE, p6),
        ("e7", f"M{cx},876 V930", PURPLE, p7),
    ]
    return {
        "name": "devops-flow", "w": 640, "h": 1040, "cycle": 9.0,
        "title": T("From git push to production", "从 git push 到生产环境"),
        "zones": [],
        "nodes": [
            # id         shape    x    y    w    h   colour  icon        title                       subtitle
            ("release", "small", 40, 56, 92, 66, PURPLE, "tag", T("Release", "发布版本"), None),
            ("front", "small", 204, 56, 92, 66, TEAL, "repo", T("front", "front"), None),
            ("back", "small", 324, 56, 92, 66, TEAL, "repo", T("back", "back"), None),
            ("deploy", "small", 444, 56, 92, 66, TEAL, "repo", T("deploy", "deploy"), None),
            ("gitlab", "wide", 220, 184, 300, 62, TEAL, "pipeline", T("GitLab", "GitLab"),
             T("repos · pipelines · image registry", "仓库 · 流水线 · 镜像 registry")),
            ("runner", "wide", 220, 304, 300, 62, TEAL, "gear", T("GitLab Runner", "GitLab Runner"),
             T("one container per job", "每个作业一个容器")),
            ("build", "job", 160, 424, 134, 88, TEAL, "box", T("image:build", "image:build"),
             T("test · build · push", "测试 · 构建 · 推送")),
            ("stg", "job", 303, 424, 134, 88, TEAL, "send", T("deploy:staging", "deploy:staging"),
             T("over SSH", "通过 SSH")),
            ("e2e", "job", 446, 424, 134, 88, TEAL, "check", T("e2e:staging", "e2e:staging"),
             T("tests the real site", "测试真实的站点")),
            ("staging", "wide", 220, 570, 300, 62, TEAL, "server", T("Staging VM", "虚拟机 staging"),
             T("every new version lands here first", "每个新版本先到这里")),
            ("relpipe", "wide", 220, 694, 300, 62, PURPLE, "pipeline", T("Release pipeline", "发布流水线"),
             T("demo:lancer · same runner · Ansible", "demo:lancer · 同一个 runner · Ansible")),
            ("prod", "wide", 220, 814, 300, 62, PURPLE, "server", T("Prod VM", "虚拟机 prod"),
             T("the released version, two copies", "已发布的版本，两个副本")),
            ("site", "wide", 220, 934, 300, 62, PURPLE, "globe", T("Site in production", "生产站点"),
             T("https://demo.example.com", "https://demo.example.com")),
        ],
        "edges": [(i, d, False) for i, d, _, _ in edges],
        "dots": [(i, c, win, False) for i, _, c, win in edges],
        # Which box "lights up" when the dots reach it, and when.
        "arrivals": {"gitlab": [p1[1]], "runner": [p2[1]], "build": [p3[1]], "stg": [p3[1]], "e2e": [p3[1]],
                     "staging": [p4[1]], "relpipe": [p5[1]], "prod": [p6[1]], "site": [p7[1]]},
        "labels": [
            # x    y    anchor   text
            (232, 166, "end", T("git push", "git push")),
            (cx + 12, 278, "start", T("jobs", "作业")),
            (cx + 12, 666, "start", T("the pair of images tested here", "在这里测试过的那一对镜像")),
            (side + 14, 716, "start", T("one click", "点一下")),
        ],
        "legend": [
            (40, 1014, TEAL, T("every push: automatic, up to staging", "每次推送：自动，一直到 staging")),
            (330, 1014, PURPLE, T("a release: one click, up to production", "一次发布：点一下，一直到生产环境")),
        ],
    }


# ---------------------------------------------------------------------------------------------------------------------
# Diagram 2: the machines and services on vSphere. Two stories, one after the other: a visit, then a deployment.

def cloud_architecture() -> dict:
    # A visit (green): in through pfSense to a site; the site's back reads its database on its own VM, and fetches
    # its files by going out through pfSense.
    a1, a2, a3, a4 = (0.0, 1.0), (1.0, 2.0), (2.4, 3.4), (3.4, 4.4)
    # A deployment (purple): a push, GitLab hands the job to the runner VM, which installs over SSH.
    b1, b2, b3 = (5.2, 6.2), (6.2, 7.8), (7.8, 9.0)
    return {
        "name": "cloud-architecture", "w": 824, "h": 716, "cycle": 10.5,
        "title": T("The sites on vSphere: who talks to whom", "vSphere 上的站点：谁和谁通信"),
        "zones": [
            # x    y    w    h    label x, y   label
            (252, 300, 316, 334, 266, 622, T("Private network 10.10.0.0/24 · no public address",
                                             "私有网络 10.10.0.0/24 · 没有公网地址")),
            (600, 148, 208, 144, 614, 170, T("Provider service", "服务商的服务")),
        ],
        "nodes": [
            ("you", "small", 84, 56, 92, 66, PURPLE, "person", T("You", "你"), None),
            ("visitors", "small", 364, 56, 92, 66, TEAL, "globe", T("Visitors", "访客"), None),
            ("gitlab", "wide", 12, 184, 236, 62, PURPLE, "pipeline", T("GitLab VM", "虚拟机 gitlab"),
             T("pipelines · image registry", "流水线 · 镜像 registry")),
            ("pfsense", "wide", 280, 184, 260, 62, TEAL, "shield", T("pfSense", "pfSense"),
             T("203.0.113.4 · HAProxy · NAT", "203.0.113.4 · HAProxy · NAT")),
            ("s3", "wide", 614, 184, 180, 62, TEAL, "bucket", T("S3 storage", "S3 存储"),
             T("one bucket each", "每个环境一个存储桶")),
            ("staging", "job", 266, 340, 136, 106, TEAL, "server", T("Staging VM", "虚拟机 staging"),
             T("10.10.0.20\nsite + its MySQL", "10.10.0.20\n站点 + 它的 MySQL")),
            ("prod", "job", 418, 340, 136, 106, TEAL, "server", T("Prod VM", "虚拟机 prod"),
             T("10.10.0.30\nsite + its MySQL", "10.10.0.30\n站点 + 它的 MySQL")),
            ("applab", "job", 342, 506, 136, 106, PURPLE, "gear", T("applab VM", "虚拟机 applab"),
             T("10.10.0.10\nrunner · monitoring", "10.10.0.10\nrunner · 监控")),
        ],
        "edges": [
            # id     path                                       arrow heads at both ends
            ("t1", "M410,122 V180", False),
            ("t2a", "M380,246 C380,300 334,286 334,336", True),
            ("t2b", "M440,246 C440,300 486,286 486,336", True),
            ("t4", "M540,215 H610", False),
            ("p1", "M130,122 V180", False),
            ("p2", "M130,246 V535 Q130,559 154,559 H338", False),
            ("p3a", "M388,506 C388,470 334,486 334,450", False),
            ("p3b", "M432,506 C432,470 486,486 486,450", False),
        ],
        "dots": [
            # edge   colour  (start, end)  backwards
            ("t1", TEAL, a1, False),
            ("t2a", TEAL, a2, False), ("t2b", TEAL, a2, False),
            ("t2a", TEAL, a3, True), ("t2b", TEAL, a3, True),
            ("t4", TEAL, a4, False),
            ("p1", PURPLE, b1, False),
            ("p2", PURPLE, b2, False),
            ("p3a", PURPLE, b3, False), ("p3b", PURPLE, b3, False),
        ],
        "arrivals": {"pfsense": [a1[1], a3[1]], "staging": [a2[1], b3[1]], "prod": [a2[1], b3[1]],
                     "s3": [a4[1]], "gitlab": [b1[1]], "applab": [b2[1]]},
        "labels": [
            (142, 156, "start", T("git push", "git push")),
            (422, 156, "start", T("HTTPS", "HTTPS")),
            (142, 400, "start", T("jobs", "作业")),
            (410, 484, "middle", T("SSH", "SSH")),
            (614, 274, "start", T("over HTTPS, with a key", "走 HTTPS，凭密钥访问")),
        ],
        "legend": [
            (40, 668, TEAL, T("a visit: in through pfSense to a site; its database is on the same VM, its files in S3",
                              "一次访问：从 pfSense 进来，到达站点；数据库在同一台虚拟机上，文件在 S3 里")),
            (40, 690, PURPLE, T("a deployment: GitLab hands the job to applab, which creates and fills the two VMs over SSH",
                                "一次部署：GitLab 把作业交给 applab，applab 通过 SSH 创建并装好两台虚拟机")),
        ],
    }


# ---------------------------------------------------------------------------------------------------------------------
# The five diagrams of docs/cloud/CLOUD(.zh).md.

def cloud_what_you_build() -> dict:
    rows = [
        # id    on the PC          what it was                                    icon        its place                                       what it is now
        ("gl", "applab-gitlab", T("GitLab and its runner", "GitLab 和它的 runner"), "pipeline",
         T("GitLab VM + runner VM", "虚拟机 gitlab + runner"), T("already built: the vSphere guide", "已经建好：vSphere 指南")),
        ("gw", "app-gateway", T("HAProxy container", "HAProxy 容器"), "shield",
         T("pfSense VM", "虚拟机 pfsense"), T("firewall + HAProxy · the only public door", "防火墙 + HAProxy · 唯一的公网入口")),
        ("st", "app-staging", T("one front, one back", "一个 front，一个 back"), "server",
         T("Staging VM", "虚拟机 staging"), T("10.10.0.20 · cloned by Terraform", "10.10.0.20 · 由 Terraform 克隆")),
        ("pr", "app-demo-vm", T("app-prod-demo inside", "里面是 app-prod-demo"), "server",
         T("Prod VM", "虚拟机 prod"), T("10.10.0.30 · cloned by Terraform", "10.10.0.30 · 由 Terraform 克隆")),
        ("my", "applab-mysql", T("MySQL container", "MySQL 容器"), "database",
         T("A MySQL on each VM", "每台虚拟机上一个 MySQL"), T("next to the site · saved every night", "和站点在一起 · 每晚备份")),
        ("s3", "applab-minio", T("MinIO container", "MinIO 容器"), "bucket",
         T("Object Storage (S3)", "Object Storage（S3）"), T("a service a provider runs · HTTPS", "由服务商运行的服务 · HTTPS")),
        ("ru", "applab-runner", T("runner container", "runner 容器"), "gear",
         T("applab VM", "虚拟机 applab"), T("10.10.0.10 · the runner and the monitoring", "10.10.0.10 · runner 和监控")),
    ]
    lx, lw, rx, rw, y0, pitch = 30, 262, 372, 360, 78, 78
    nodes, edges, dots, arrivals = [], [], [], {}
    for i, (rid, left, left_sub, ico, right, right_sub) in enumerate(rows):
        y = y0 + i * pitch
        nodes.append((rid + "l", "wide", lx, y, lw, 62, PURPLE, "box", T(left, left), left_sub))
        nodes.append((rid + "r", "wide", rx, y, rw, 62, TEAL, ico, right, right_sub))
        edges.append((rid, f"M{lx + lw},{y + 31} H{rx - 4}", False))
        window = (0.4 + i * 0.7, 1.3 + i * 0.7)
        dots.append((rid, TEAL, window, False))
        arrivals[rid + "r"] = [window[1]]
    return {
        "name": "cloud-01-what-you-build", "w": 762, "h": 686, "cycle": 7.5,
        "title": T("Each of the four groups in a place of its own, behind one gateway",
                   "四个组各有自己的位置，都在一个网关后面"),
        "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals,
        "labels": [
            (lx, 66, "start", T("What Docker showed on your PC", "你的 PC 上 Docker 显示的")),
            (rx, 66, "start", T("Its place on vSphere", "它在 vSphere 上的位置")),
        ],
        "legend": [
            (40, 642, PURPLE, T("on your PC: every group in one Docker, found by its Docker name",
                                "在你的 PC 上：所有的组都在一个 Docker 里，靠 Docker 名字找到彼此")),
            (40, 664, TEAL, T("on vSphere: a machine or a service for each, found by its address",
                              "在 vSphere 上：每个组一台机器或一个服务，靠地址找到彼此")),
        ],
    }


def cloud_order() -> dict:
    steps = [
        # colour  icon       title                                    two small lines
        (PURPLE, "shield", T("1  pfSense", "1  pfSense"),
         T("WAN + private network\nfirewall · SSH door", "WAN + 私有网络\n防火墙 · SSH 入口")),
        (PURPLE, "server", T("2  applab, template", "2  applab 和模板"),
         T("one VM by hand\nthe Ubuntu cloud image", "手工建一台虚拟机\nUbuntu 云镜像")),
        (PURPLE, "key", T("3  vSphere and S3", "3  vSphere 和 S3"),
         T("a user for Terraform\n2 buckets · 2 S3 users", "给 Terraform 的用户\n2 个桶 · 2 个 S3 用户")),
        (PURPLE, "gear", T("4  lab's runner", "4  实验环境 runner"),
         T("bootstrap.py · register\n3 variables by hand", "bootstrap.py · register\n手工加 3 个变量")),
        (PURPLE, "globe", T("5  the routes", "5  路由"),
         T("HAProxy on pfSense\nthe certificate", "pfSense 上的 HAProxy\n证书")),
        (TEAL, "repo", T("6  fill in and push", "6  填好并推送"),
         T("deploy-cloud · site.env\ngit push", "deploy-cloud · site.env\ngit push")),
        (TEAL, "box", T("7  infra:staging", "7  infra:staging"),
         T("Terraform: the VM\nAnsible: Docker, MySQL", "Terraform：虚拟机\nAnsible：Docker、MySQL")),
        (TEAL, "send", T("8  staging", "8  预发布环境"),
         T("the pipeline deploys\napp-staging", "流水线部署\napp-staging")),
        (TEAL, "tag", T("9  a release", "9  一个发布版本"),
         T("release:record\ndemo:lancer: VM prod", "release:record\ndemo:lancer：虚拟机 prod")),
        (TEAL, "check", T("10  ops:apply", "10  ops:apply"),
         T("the monitoring\nGrafana", "监控\nGrafana")),
    ]
    bw, bh, gap, x0, rows_y = 146, 106, 34, 30, (78, 262)
    nodes, pos = [], []
    for i, (colour, ico, title, sub) in enumerate(steps):
        x, y = x0 + (i % 5) * (bw + gap), rows_y[i // 5]
        pos.append((x, y))
        nodes.append((f"s{i + 1}", "job", x, y, bw, bh, colour, ico, title, sub))
    edges, dots, arrivals, now = [], [], {"s1": [0.15]}, 0.3
    for i in range(9):
        (x, y), (nx, ny) = pos[i], pos[i + 1]
        if i == 4:  # from the end of the first row back to the start of the second
            a, b = x + bw / 2, nx + bw / 2
            path = f"M{a},{y + bh} V{y + bh + 26} Q{a},{y + bh + 38} {a - 12},{y + bh + 38} H{b + 12} Q{b},{y + bh + 38} {b},{y + bh + 50} V{ny - 4}"
            took = 1.4
        else:
            path, took = f"M{x + bw},{y + bh / 2} H{nx - 4}", 0.5
        edges.append((f"o{i + 1}", path, False))
        dots.append((f"o{i + 1}", steps[i + 1][0], (now, now + took), False))
        now += took
        arrivals[f"s{i + 2}"] = [now]
    w = 2 * x0 + 5 * bw + 4 * gap
    return {
        "name": "cloud-02-order", "w": w, "h": 428, "cycle": round(now + 1.8, 1),
        "title": T("The order: the places first, then the pipelines fill them", "顺序：先把位置建好，再让流水线把它们填满"),
        "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals,
        "labels": [
            (x0, 66, "start", T("By hand, once: the places", "手动，只做一次：位置")),
            (x0 + bw / 2 + 18, 246, "start", T("Then the pipelines: they create the two other VMs", "然后是流水线：由它们创建另外两台虚拟机")),
        ],
        "legend": [
            (40, 404, PURPLE, T("boxes 1 to 5: yours, by hand, once", "方框 1 到 5：由你手动做，只做一次")),
            (470, 404, TEAL, T("from box 6 on: a push or a click, the pipelines do the rest",
                               "从方框 6 起：推送或点一下，其余的由流水线完成")),
        ],
    }


def cloud_doors() -> dict:
    rows = [
        # colour  left icon  who asks                         by which door                              right icon  where it lands                        what is there
        (TEAL, "globe", T("staging.example.com", "staging.example.com"), T("ports 443 and 80", "443 和 80 端口"),
         "server", T("Staging VM", "虚拟机 staging"), T("10.10.0.20:3000", "10.10.0.20:3000")),
        (TEAL, "globe", T("demo.example.com", "demo.example.com"), T("ports 443 and 80", "443 和 80 端口"),
         "server", T("Prod VM", "虚拟机 prod"), T("10.10.0.30:3000–3003", "10.10.0.30:3000–3003")),
        (PURPLE, "person", T("Your office only", "只有你的办公室"), T("grafana.example.com, port 443", "grafana.example.com，443 端口"),
         "check", T("Grafana, on applab", "applab 上的 Grafana"), T("10.10.0.10:3000", "10.10.0.10:3000")),
        (PURPLE, "person", T("Your office only", "只有你的办公室"), T("port 2210", "2210 端口"),
         "key", T("SSH of applab", "applab 的 SSH"), T("then ssh staging or ssh prod", "再 ssh staging 或 ssh prod")),
        (PURPLE, "person", T("Your office only", "只有你的办公室"), T("port 8443", "8443 端口"),
         "shield", T("pfSense's own pages", "pfSense 自己的页面"), T("rules · HAProxy · certificates", "规则 · HAProxy · 证书")),
        (CORAL, "person", T("Everyone else", "其他所有人"), T("any other port or address", "任何其他端口或地址"),
         "cross", T("Refused", "被拒绝"), T("no rule allows it: blocked", "没有规则允许：一律拦截")),
    ]
    lx, lw, px, pw, rx, rw, y0, pitch = 24, 250, 322, 216, 586, 276, 74, 80
    starts = (0.3, 0.3, 2.5, 2.5, 2.5, 4.7)
    bottom = y0 + (len(rows) - 1) * pitch + 62
    nodes = [("pf", "tall", px, y0, pw, bottom - y0, TEAL, "shield", T("pfSense", "pfSense"),
              T("203.0.113.4\nHAProxy: HTTPS ends here\nNAT: one SSH door\nrules: who may enter",
                "203.0.113.4\nHAProxy：HTTPS 到这里为止\nNAT：一个 SSH 入口\n规则：谁可以进来"))]
    edges, dots, arrivals = [], [], {"pf": [1.2, 3.4, 5.6]}
    for i, (colour, lico, left, left_sub, rico, right, right_sub) in enumerate(rows):
        y, s = y0 + i * pitch, starts[i]
        nodes.append((f"d{i}l", "wide", lx, y, lw, 62, colour, lico, left, left_sub))
        nodes.append((f"d{i}r", "wide", rx, y, rw, 62, colour, rico, right, right_sub))
        edges.append((f"d{i}in", f"M{lx + lw},{y + 31} H{px - 4}", False))
        dots.append((f"d{i}in", colour, (s, s + 0.9), False))
        if colour is CORAL:  # nothing comes out on the other side
            arrivals[f"d{i}r"] = [s + 1.1]
        else:
            edges.append((f"d{i}out", f"M{px + pw},{y + 31} H{rx - 4}", False))
            dots.append((f"d{i}out", colour, (s + 0.9, s + 1.8), False))
            arrivals[f"d{i}r"] = [s + 1.8]
    return {
        "name": "cloud-03-doors", "w": 886, "h": bottom + 122, "cycle": 7.6,
        "title": T("The doors of pfSense: what comes in, and where it goes", "pfSense 的入口：什么进来，去哪里"),
        "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals,
        "labels": [
            (lx, 62, "start", T("From the internet", "来自互联网")),
            (rx, 62, "start", T("Behind pfSense", "pfSense 后面")),
            (lx, bottom + 28, "start", T("The VMs go out through pfSense too (updates, images, S3): the world sees them all as 203.0.113.4.",
                                         "虚拟机也通过 pfSense 出去（更新、镜像、S3）：对外都显示为 203.0.113.4。")),
        ],
        "legend": [
            (40, bottom + 56, TEAL, T("visitors: HAProxy reads the name asked for and sends the request to that site's VM",
                                      "访问者：HAProxy 读取被请求的名称，把请求送到该站点的虚拟机")),
            (40, bottom + 76, PURPLE, T("your office: Grafana, one SSH door to applab, and pfSense's own pages",
                                        "你的办公室：Grafana、通往 applab 的一个 SSH 入口，以及 pfSense 自己的页面")),
            (40, bottom + 96, CORAL, T("everyone else: pfSense blocks what no rule allows", "其他所有人：没有规则允许的，pfSense 一律拦截")),
        ],
    }


def cloud_deploy_paths() -> dict:
    rows = [
        # jobs                             how they reach the place                            icon        the place                             what happens there
        (T("infra:staging · demo:infra", "infra:staging · demo:infra"), T("Terraform, to vCenter", "Terraform，连到 vCenter"),
         "box", T("vSphere", "vSphere"), T("clones the template into a VM", "把模板克隆成一台虚拟机")),
        (T("infra:staging · demo:socle", "infra:staging · demo:socle"), T("Ansible, over SSH", "Ansible，通过 SSH"),
         "database", T("The new VM", "新的虚拟机"), T("Docker · MySQL · backups · agent", "Docker · MySQL · 备份 · 代理")),
        (T("deploy:staging", "deploy:staging"), T("Docker over SSH (DOCKER_HOST)", "通过 SSH 的 Docker（DOCKER_HOST）"),
         "server", T("Staging VM", "虚拟机 staging"), T("pull · migrate · compose up", "pull · 迁移 · compose up")),
        (T("demo:deployer", "demo:deployer"), T("Ansible, over SSH", "Ansible，通过 SSH"),
         "server", T("Prod VM", "虚拟机 prod"), T("backup · migrate · start the release", "备份 · 迁移 · 启动发布版本")),
        (T("e2e:staging · …", "e2e:staging · …"), T("HTTPS, like a visitor", "HTTPS，像访问者一样"),
         "shield", T("pfSense", "pfSense"), T("checks through the gateway", "经由网关做检查")),
    ]
    mx, mw, rx, rw, y0, pitch = 226, 316, 598, 290, 74, 82
    bottom = y0 + (len(rows) - 1) * pitch + 62
    mid = (y0 + bottom) / 2
    nodes = [("run", "job", 20, mid - 53, 150, 106, PURPLE, "gear", T("applab VM", "虚拟机 applab"),
              T("the lab's runner\none container per job", "实验环境的 runner\n每个作业一个容器"))]
    edges, dots, arrivals = [], [], {}
    for i, (jobs, how, ico, place, what) in enumerate(rows):
        y, s = y0 + i * pitch, 0.3 + i * 1.6
        nodes.append((f"j{i}", "wide", mx, y, mw, 62, PURPLE, "box", jobs, how))
        nodes.append((f"p{i}", "wide", rx, y, rw, 62, TEAL, ico, place, what))
        edges.append((f"r{i}in", f"M170,{mid} C200,{mid} 194,{y + 31} {mx - 4},{y + 31}", False))
        edges.append((f"r{i}out", f"M{mx + mw},{y + 31} H{rx - 4}", False))
        dots.append((f"r{i}in", PURPLE, (s, s + 0.8), False))
        dots.append((f"r{i}out", TEAL, (s + 0.8, s + 1.6), False))
        arrivals[f"j{i}"], arrivals[f"p{i}"] = [s + 0.8], [s + 1.6]
    return {
        "name": "cloud-04-deploy-paths", "w": 908, "h": bottom + 84, "cycle": round(0.3 + len(rows) * 1.6 + 1.7, 1),
        "title": T("How the jobs reach each place, from the lab's runner", "作业如何从实验环境的 runner 到达每个位置"),
        "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals,
        "labels": [
            (40, bottom + 32, "start", T("The runner holds no site and no data: it only sends orders. Each secret comes from a CI/CD variable of GitLab.",
                                         "runner 不保存任何站点和数据：它只负责发出指令。每个密钥都来自 GitLab 的 CI/CD 变量。")),
        ],
        "legend": [
            (40, bottom + 60, PURPLE, T("the jobs: each one in its own container, on applab", "作业：每个都在 applab 上自己的容器里")),
            (470, bottom + 60, TEAL, T("the places: reached by address, never by Docker name", "位置：靠地址访问，不再靠 Docker 名字")),
        ],
    }


def cloud_real_project() -> dict:
    rows = [
        # icon       in this guide                       how                                                    icon        in a real project                                       why
        ("database", T("The backups", "备份"), T("kept on the VM of the database", "留在数据库所在的虚拟机上"),
         "bucket", T("Encrypted, and copied to a bucket", "加密后复制到一个存储桶"),
         T("a VM that is lost must not take its backups with it", "虚拟机丢了，不能把备份也带走")),
        ("bucket", T("Buckets and S3 users", "存储桶和 S3 用户"), T("created in the storage's console", "在存储服务的控制台中手动创建"),
         "pipeline", T("Terraform, with the storage's provider", "Terraform，用存储服务的 provider"),
         T("like the VMs already are", "和虚拟机现在的做法一样")),
        ("check", T("The alerts", "告警"), T("shown in Grafana, sent to nobody", "显示在 Grafana 里，不发给任何人"),
         "person", T("Sent, with someone on call", "发出去，并且有人值班"),
         T("you hear of a problem before the visitors do", "在访客发现之前，你就知道出了问题")),
        ("shield", T("pfSense", "pfSense"), T("one gateway, set in its own pages", "一台网关，在它自己的页面中配置"),
         "shield", T("Two gateways, or a managed load balancer", "两台网关，或托管的负载均衡器"),
         T("one gateway alone stops every site when it stops", "只有一台网关时，它一停，所有站点都停")),
        ("gear", T("One runner for everything", "一个 runner 做所有事"), T("on applab, with the monitoring", "在 applab 上，和监控在一起"),
         "key", T("A runner per environment", "每个环境一个 runner"),
         T("a job of another branch never reaches production", "别的分支的作业永远到不了生产环境")),
        ("server", T("One VM for prod", "一台 prod 虚拟机"), T("one server holds the whole site", "一台服务器承载整个站点"),
         "server", T("Several VMs per site", "每个站点多台虚拟机"),
         T("the gateway spreads visitors over them", "网关把访问者分散到它们上面")),
    ]
    lx, lw, rx, rw, y0, pitch = 24, 330, 418, 470, 78, 78
    nodes, edges, dots, arrivals = [], [], [], {}
    for i, (lico, left, left_sub, rico, right, right_sub) in enumerate(rows):
        y, s = y0 + i * pitch, 0.4 + i * 0.8
        nodes.append((f"g{i}", "wide", lx, y, lw, 62, PURPLE, lico, left, left_sub))
        nodes.append((f"x{i}", "wide", rx, y, rw, 62, TEAL, rico, right, right_sub))
        edges.append((f"m{i}", f"M{lx + lw},{y + 31} H{rx - 4}", False))
        dots.append((f"m{i}", TEAL, (s, s + 0.9), False))
        arrivals[f"x{i}"] = [s + 0.9]
    return {
        "name": "cloud-05-real-project", "w": 912, "h": 614, "cycle": 7.4,
        "title": T("What this guide leaves out, and a real project adds", "本指南省掉、真实项目会加上的部分"),
        "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals,
        "labels": [
            (lx, 66, "start", T("In this guide", "在本指南中")),
            (rx, 66, "start", T("In a real project", "在真实项目中")),
            (40, 562, "start", T("The shape is already the real one: servers made by Terraform, a database and its backups on each, monitoring.",
                                 "形态已经是真实的了：由 Terraform 创建服务器，每台上有数据库和它的备份，还有监控。")),
        ],
        "legend": [
            (40, 590, PURPLE, T("in this guide: what a lab can do without", "在本指南中：实验环境可以省掉的部分")),
            (470, 590, TEAL, T("in a real project: the next step for each", "在真实项目中：每一项的下一步")),
        ],
    }


# ---------------------------------------------------------------------------------------------------------------------
# Two layouts used by the tour of the deploy-cloud repo, then its five diagrams.

def rows_diagram(name, title, headers, rows, legend, lw=300, rw=400, note=None) -> dict:
    """Pairs, one per line: a box on the left, an arrow, a box on the right. A dot crosses each arrow in turn.
    rows: (left colour, left icon, left title, left small line, right icon, right title, right small line)."""
    lx, y0, pitch = 24, 78, 78
    rx = lx + lw + 64
    nodes, edges, dots, arrivals = [], [], [], {}
    for i, (colour, lico, left, left_sub, rico, right, right_sub) in enumerate(rows):
        y, s = y0 + i * pitch, 0.4 + i * 0.7
        nodes.append((f"l{i}", "wide", lx, y, lw, 62, colour, lico, left, left_sub))
        nodes.append((f"r{i}", "wide", rx, y, rw, 62, TEAL, rico, right, right_sub))
        edges.append((f"a{i}", f"M{lx + lw},{y + 31} H{rx - 4}", False))
        dots.append((f"a{i}", colour, (s, s + 0.9), False))
        arrivals[f"r{i}"] = [s + 0.9]
    bottom = y0 + (len(rows) - 1) * pitch + 62
    labels = [(lx, 66, "start", headers[0]), (rx, 66, "start", headers[1])]
    if note:
        bottom += 28
        labels.append((40, bottom, "start", note))
    return {
        "name": name, "w": rx + rw + 24, "h": bottom + 30 + 22 * len(legend), "cycle": round(0.4 + len(rows) * 0.7 + 2.2, 1),
        "title": title, "zones": [], "nodes": nodes, "edges": edges, "dots": dots, "arrivals": arrivals, "labels": labels,
        "legend": [(40, bottom + 30 + 22 * k, colour, text) for k, (colour, text) in enumerate(legend)],
    }


def chain_diagram(name, title, steps, per_row, legend, headers=()) -> dict:
    """Steps in order, left to right, several rows if needed. One dot walks through them.
    steps: (colour, icon, title, two small lines). headers: one label above each row."""
    bw, bh, gap, x0, y0, pitch = 150, 106, 34, 30, 78, 184
    nodes, pos = [], []
    for i, (colour, ico, text, sub) in enumerate(steps):
        x, y = x0 + (i % per_row) * (bw + gap), y0 + (i // per_row) * pitch
        pos.append((x, y))
        nodes.append((f"s{i + 1}", "job", x, y, bw, bh, colour, ico, text, sub))
    edges, dots, arrivals, now = [], [], {"s1": [0.15]}, 0.3
    for i in range(len(steps) - 1):
        (x, y), (nx, ny) = pos[i], pos[i + 1]
        if ny != y:  # from the end of a row back to the start of the next one
            a, b = x + bw / 2, nx + bw / 2
            path = f"M{a},{y + bh} V{y + bh + 26} Q{a},{y + bh + 38} {a - 12},{y + bh + 38} H{b + 12} Q{b},{y + bh + 38} {b},{y + bh + 50} V{ny - 4}"
            took = 1.4
        else:
            path, took = f"M{x + bw},{y + bh / 2} H{nx - 4}", 0.6
        edges.append((f"c{i + 1}", path, False))
        dots.append((f"c{i + 1}", steps[i + 1][0], (now, now + took), False))
        now += took
        arrivals[f"s{i + 2}"] = [now]
    n_rows = (len(steps) - 1) // per_row + 1
    bottom = y0 + (n_rows - 1) * pitch + bh
    labels = [(x0 if k == 0 else x0 + bw / 2 + 18, 66 if k == 0 else y0 + k * pitch - 16, "start", text)
              for k, text in enumerate(headers)]
    return {
        "name": name, "w": 2 * x0 + per_row * bw + (per_row - 1) * gap, "h": bottom + 30 + 22 * len(legend),
        "cycle": round(now + 1.8, 1), "title": title, "zones": [], "nodes": nodes, "edges": edges, "dots": dots,
        "arrivals": arrivals, "labels": labels,
        "legend": [(40, bottom + 30 + 22 * k, colour, text) for k, (colour, text) in enumerate(legend)],
    }


def dcloud_map() -> dict:
    same = lambda s: T(s, s)  # noqa: E731
    return rows_diagram(
        "dcloud-01-map", T("The folders of deploy-cloud, and who reads each one", "deploy-cloud 的文件夹，以及谁读取它们"),
        (T("In the repo", "在仓库里"), T("Who reads it, and for what", "谁读取它，用来做什么")),
        [
            (PURPLE, "tag", same("site.env"), T("where things are · no secret", "东西在哪里 · 不含机密"),
             "gear", T("Every script", "每一个脚本"), T("through scripts/lib.sh, on its first lines", "通过 scripts/lib.sh，在最开头几行")),
            (PURPLE, "tag", same("staging.yml · releases/"), T("which versions", "哪些版本"),
             "box", T("prepare · the lab's chain", "prepare · 实验室的作业链"), T("the pair of images to deploy", "要部署的那一对镜像")),
            (PURPLE, "tag", same("clients/<lab>/instance.yml"), T("one lab = one file", "一个实验室 = 一个文件"),
             "server", T("validate · the lab's chain", "validate · 实验室的作业链"), T("its VM, its name, its bucket, its release", "它的虚拟机、名称、存储桶、发布版本")),
            (PURPLE, "pipeline", same(".gitlab-ci.yml · ci/"), T("which job, in which order", "哪个作业，按什么顺序"),
             "pipeline", T("GitLab", "GitLab"), T("it hands each job to the runner VM applab", "它把每个作业交给 runner 虚拟机 applab")),
            (PURPLE, "repo", same("scripts/"), T("what each job does", "每个作业做什么"),
             "gear", T("The job's container", "作业的容器"), T("one script per job, plus lib.sh", "每个作业一个脚本，再加 lib.sh")),
            (PURPLE, "box", same("compose/"), T("site · mysql · agent · ops", "站点 · mysql · 代理 · ops"),
             "server", T("Docker on every VM", "每台虚拟机上的 Docker"), T("the site, its database, its agent; the monitoring", "站点、它的数据库、它的代理；监控")),
            (PURPLE, "server", same("terraform/"), T("a VM cloned from the template", "从模板克隆的一台虚拟机"),
             "box", T("vSphere", "vSphere"), T("one VM per environment", "每个环境一台虚拟机")),
            (PURPLE, "key", same("ansible/"), T("prepare a VM, deploy, monitor", "准备虚拟机、部署、监控"),
             "server", T("Every VM, over SSH", "每一台虚拟机，通过 SSH"), T("Docker and MySQL, then the release", "先 Docker 和 MySQL，再发布版本")),
        ],
        [(PURPLE, T("in git: what you read and change", "在 git 里：你阅读和修改的东西")),
         (TEAL, T("outside git: who uses it when a pipeline runs", "在 git 之外：流水线运行时谁使用它"))],
        lw=310, rw=410)


def dcloud_pipeline() -> dict:
    d = chain_diagram(
        "dcloud-02-pipeline", T("The pipeline of deploy-cloud: six jobs for staging, four for a lab, one for the monitoring",
                              "deploy-cloud 的流水线：预发布环境六个作业，实验室四个，监控一个"),
        [
            (TEAL, "check", T("validate", "validate"), T("validate.sh\nno server touched", "validate.sh\n不碰任何服务器")),
            (TEAL, "box", T("prepare", "prepare"), T("staging-wait-images.sh\nwaits for both images", "staging-wait-images.sh\n等待两个镜像")),
            (TEAL, "server", T("infra:staging", "infra:staging"), T("staging-infra.sh\nthe VM, ready", "staging-infra.sh\n虚拟机，准备就绪")),
            (TEAL, "send", T("deploy:staging", "deploy:staging"), T("staging-deploy.sh\nCompose over SSH", "staging-deploy.sh\n通过 SSH 的 Compose")),
            (TEAL, "globe", T("e2e:staging", "e2e:staging"), T("staging-e2e.sh\n21 checks, as a visitor", "staging-e2e.sh\n21 项检查，像访客一样")),
            (PURPLE, "tag", T("release:record", "release:record"), T("release-record.sh\na click: RELEASE=x.y.z", "release-record.sh\n点一下：RELEASE=x.y.z")),
            (PURPLE, "person", T("demo:lancer", "demo:lancer"), T("lancer-mode.sh\na click: the lab's button", "lancer-mode.sh\n点一下：实验室的按钮")),
            (PURPLE, "server", T("demo:infra", "demo:infra"), T("prod-chaine.sh infra\nTerraform: the VM", "prod-chaine.sh infra\nTerraform：虚拟机")),
            (PURPLE, "database", T("demo:socle", "demo:socle"), T("prod-chaine.sh socle\nDocker, MySQL", "prod-chaine.sh socle\nDocker、MySQL")),
            (PURPLE, "send", T("demo:deployer", "demo:deployer"), T("prod-chaine.sh deployer\nAnsible: the release", "prod-chaine.sh deployer\nAnsible：发布版本")),
        ], 5,
        [(TEAL, T("on every change of main: staging follows by itself", "main 每次变化：staging 自动跟上")),
         (PURPLE, T("after a click: a release gets its name, then a lab runs it; ops:apply, alone, installs the monitoring",
                    "点一下之后：发布版本得到名字，然后实验室运行它；ops:apply 单独运行，安装监控"))],
        (T("Staging, by itself", "预发布环境，自动"), T("A release and a lab, after a click", "发布版本和实验室，点一下之后")))
    # One more job, alone: it waits for nothing and nothing waits for it.
    d["nodes"].append(("ops", "job", 30, 78 + 2 * 184, 150, 106, PURPLE, "check", T("ops:apply", "ops:apply"),
                       T("ops-apply.sh\na click: the monitoring", "ops-apply.sh\n点一下：监控")))
    d["labels"].append((30, 78 + 2 * 184 - 12, "start", T("The monitoring, whenever you click", "监控，随时可以点")))
    shift = 184
    d["h"] += shift
    d["legend"] = [(x, y + shift, colour, text) for x, y, colour, text in d["legend"]]
    return d


def dcloud_values() -> dict:
    same = lambda s: T(s, s)  # noqa: E731
    return rows_diagram(
        "dcloud-03-values", T("Where each setting of staging's back comes from", "staging 的 back 的每一项设置从哪里来"),
        (T("Where it is kept", "它保存在哪里"), T("What the back's container receives", "back 的容器收到什么")),
        [
            (PURPLE, "tag", same("staging.yml"), T("back: sha-…", "back: sha-…"),
             "box", same("image: …/back:sha-…"), T("which version runs", "运行哪个版本")),
            (PURPLE, "tag", same("site.env"), same("REGISTRY"),
             "box", same("image: gitlab…:5050/…"), T("where the image is pulled from", "从哪里拉取镜像")),
            (PURPLE, "box", same("compose/mysql"), T("the VM's own MySQL, on the network app-db", "虚拟机自己的 MySQL，在网络 app-db 上"),
             "database", same("DATABASE_URL"), T("the host: mysql, on the same VM", "主机：mysql，在同一台虚拟机上")),
            (CORAL, "key", T("CI/CD variable", "CI/CD 变量"), same("STAGING_DB_PASSWORD"),
             "database", same("DATABASE_URL"), T("the password, inside the same line", "密码，写在同一行里")),
            (PURPLE, "tag", same("site.env"), same("S3_ENDPOINT · S3_REGION · bucket · access key"),
             "bucket", same("S3_ENDPOINT, S3_BUCKET, …"), T("where the files go, and under which name", "文件放到哪里，用哪个名字")),
            (CORAL, "key", T("CI/CD variable", "CI/CD 变量"), same("STAGING_S3_SECRET"),
             "bucket", same("S3_SECRET_KEY"), T("the secret half of the S3 key", "S3 密钥中保密的那一半")),
        ],
        [(PURPLE, T("in git: versions and addresses, readable by everyone on the project", "在 git 里：版本和地址，项目里的每个人都能读")),
         (CORAL, T("in GitLab's variables: secrets, masked in the job logs", "在 GitLab 的变量里：机密，在作业日志中被遮盖")),
         (TEAL, T("in the container: what the back reads when it starts", "在容器里：back 启动时读取的内容"))],
        lw=390, rw=390)


def dcloud_staging_deploy() -> dict:
    return chain_diagram(
        "dcloud-04-staging-deploy", T("deploy:staging in four steps: the old version serves until step 3",
                                    "deploy:staging 的四个步骤：旧版本一直服务到第 3 步"),
        [
            (PURPLE, "key", T("SSH", "SSH"), T("deploy_ssh_setup\nDOCKER_HOST=ssh://…", "deploy_ssh_setup\nDOCKER_HOST=ssh://…")),
            (TEAL, "box", T("1/4 pull", "1/4 pull"), T("compose pull\nthe two new images", "compose pull\n两个新镜像")),
            (TEAL, "database", T("2/4 migrations", "2/4 migrations"), T("compose run --rm back\nphp bin/migrate.php", "compose run --rm back\nphp bin/migrate.php")),
            (TEAL, "send", T("3/4 start", "3/4 start"), T("compose up -d\nonly what changed", "compose up -d\n只重建变化的部分")),
            (TEAL, "check", T("4/4 check", "4/4 check"), T("/versions via pfSense\n/health in the back", "经 pfSense 的 /versions\nback 里的 /health")),
        ], 5,
        [(PURPLE, T("on applab: the job sets up SSH; from then on, docker means the staging VM's Docker", "在 applab 上：作业配置 SSH；之后 docker 指的是 staging 虚拟机的 Docker")),
         (TEAL, T("on the staging VM: a failure in 1/4 or 2/4 restarts nothing", "在 staging 虚拟机上：1/4 或 2/4 失败时什么都不会重启"))])


def dcloud_lab_chain() -> dict:
    return chain_diagram(
        "dcloud-05-lab-chain", T("A lab's chain: one click, then three jobs that wait for each other",
                               "实验室的作业链：点一下，然后三个作业依次等待"),
        [
            (PURPLE, "person", T("demo:lancer", "demo:lancer"), T("checks, then writes\nlancer.env (the mode)", "检查，然后写入\nlancer.env（模式）")),
            (TEAL, "server", T("demo:infra", "demo:infra"), T("Terraform: plan, apply\nthe VM app-demo", "Terraform：plan、apply\n虚拟机 app-demo")),
            (TEAL, "database", T("demo:socle", "demo:socle"), T("Ansible: socle.yml\nDocker, MySQL, agent", "Ansible：socle.yml\nDocker、MySQL、代理")),
            (TEAL, "tag", T("demo:deployer", "demo:deployer"), T("Ansible: deployer.yml\nbackup, migrate, up", "Ansible：deployer.yml\n备份、迁移、启动")),
            (TEAL, "globe", T("the site", "站点"), T("https://<host>/versions\nserves that release", "https://<host>/versions\n提供这个发布版本")),
        ], 5,
        [(PURPLE, T("you: the only manual job. PLAN_SEULEMENT=1 shows the plan and applies nothing", "你：唯一的手动作业。PLAN_SEULEMENT=1 只显示计划，什么都不应用")),
         (TEAL, T("the pipeline: each job reads lancer.env and stops if the mode is not clear", "流水线：每个作业读取 lancer.env，模式不明确就停下"))])


def dcloud_vm_birth() -> dict:
    return chain_diagram(
        "dcloud-06-vm-birth", T("infra:staging: from a template to a VM that is ready", "infra:staging：从模板到一台准备就绪的虚拟机"),
        [
            (PURPLE, "server", T("Terraform", "Terraform"), T("clones the template\nin vSphere", "在 vSphere 中\n克隆模板")),
            (PURPLE, "person", T("cloud-init", "cloud-init"), T("user deploy, its key\nthe fixed address", "用户 deploy 和它的密钥\n固定地址")),
            (TEAL, "box", T("Ansible: Docker", "Ansible：Docker"), T("docker.io, Compose\n/opt/app", "docker.io、Compose\n/opt/app")),
            (TEAL, "database", T("Ansible: MySQL", "Ansible：MySQL"), T("compose/mysql\na backup every night", "compose/mysql\n每晚备份")),
            (TEAL, "check", T("Ansible: agent", "Ansible：代理"), T("compose/agent\npushes to applab", "compose/agent\n推送到 applab")),
        ], 5,
        [(PURPLE, T("once, when the VM is created: a later pipeline finds it there and changes nothing", "只做一次，在虚拟机创建时：之后的流水线发现它已存在，什么都不改")),
         (TEAL, T("at every pipeline: a task that is already true changes nothing", "每条流水线都做：已经成立的任务不会改动任何东西"))])


def dcloud_monitoring() -> dict:
    same = lambda s: T(s, s)  # noqa: E731
    return rows_diagram(
        "dcloud-07-monitoring", T("The monitoring: every VM pushes, applab keeps and shows", "监控：每台虚拟机推送，applab 保存并展示"),
        (T("Who sends, from where", "谁发送，从哪里"), T("Who receives, on applab", "谁接收，在 applab 上")),
        [
            (PURPLE, "server", T("The agent of each VM", "每台虚拟机的代理"), T("CPU, memory, disk: every 30 seconds", "CPU、内存、磁盘：每 30 秒"),
             "database", same("Prometheus"), T("keeps the numbers 30 days", "把指标保存 30 天")),
            (PURPLE, "server", T("The agent of each VM", "每台虚拟机的代理"), T("the logs of its containers", "它的容器的日志"),
             "database", same("Loki"), T("keeps the logs 14 days", "把日志保存 14 天")),
            (PURPLE, "database", same("db-backup.sh"), T("last backup: when, and did it work", "上一次备份：什么时候，是否成功"),
             "check", same("Prometheus"), T("alerts BackupFailed, BackupTooOld", "告警 BackupFailed、BackupTooOld")),
            (PURPLE, "globe", same("blackbox"), T("asks each site every minute", "每分钟询问每个站点"),
             "check", same("Prometheus"), T("alerts SiteDown, CertificateExpiresSoon", "告警 SiteDown、CertificateExpiresSoon")),
            (CORAL, "cross", T("An alert becomes true", "一条告警成立"), T("a rule of prometheus/rules/", "prometheus/rules/ 中的一条规则"),
             "shield", same("Alertmanager"), T("groups it; sends it to nobody yet", "把它分组；目前不发给任何人")),
            (PURPLE, "database", same("Prometheus · Loki"), T("numbers and logs", "指标和日志"),
             "globe", same("Grafana"), T("the dashboard you open", "你打开的仪表盘")),
        ],
        [(PURPLE, T("what is sent: the VMs push, so applab never has to reach into them", "发送的内容：由虚拟机推送，所以 applab 不需要伸手进去")),
         (CORAL, T("an alert: shown in Grafana, sent to nobody until you add a receiver", "告警：显示在 Grafana 里，在你加上接收者之前不发给任何人")),
         (TEAL, T("on applab: started by the job ops:apply", "在 applab 上：由作业 ops:apply 启动"))],
        lw=360, rw=380)


# ---------------------------------------------------------------------------------------------------------------------
# Drawing

def width(text: str, size: float) -> float:
    """A rough width in pixels: enough to warn when a label is probably wider than its box."""
    return sum(size * (1.0 if ord(ch) > 0x2E7F else 0.5) for ch in text)


def node(n, lang: str, d: dict) -> str:
    nid, shape, x, y, w, h, colour, ico, title, sub = n
    fill, stroke, accent, _ = colour
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.6">']
    times = sorted(t / d["cycle"] for t in d["arrivals"].get(nid, []))
    if times:
        keys, values = ["0"], ["1.6"]
        for t in times:
            keys += [f(t), f(t + 0.02), f(t + 0.08)]
            values += ["1.6", "4", "1.6"]
        out.append(f'<animate attributeName="stroke-width" dur="{d["cycle"]}s" repeatCount="indefinite" '
                   f'values="{";".join(values + ["1.6"])}" keyTimes="{";".join(keys + ["1"])}"/>')
    out.append("</rect>")
    lines = sub[lang].split("\n") if sub else []
    room = w - 68 if shape == "wide" else w - 10
    for text, size in [(title[lang], 15.5 if shape == "wide" else 14)] + [(ln, 11.5 if shape == "wide" else 11) for ln in lines]:
        if width(text, size) > room:
            print(f'  warning: {d["name"]} ({lang}), box {nid}: "{text}" is probably wider than its box')
    if shape == "small":
        out.append(icon(ico, x + w / 2 - 14, y + 8, accent))
        out.append(f'<text x="{x + w / 2}" y="{y + 55}" text-anchor="middle" font-size="14" fill="{INK}">'
                   f'{escape(title[lang])}</text>')
    elif shape in ("job", "tall"):  # icon on top, then the title, then one small line or several
        top = y + (h - (79 + 15 * (len(lines) - 1))) / 2 if shape == "tall" else y
        out.append(icon(ico, x + w / 2 - 14, top + 9, accent))
        out.append(f'<text x="{x + w / 2}" y="{f(top + 56)}" text-anchor="middle" font-size="14" fill="{INK}">'
                   f'{escape(title[lang])}</text>')
        for k, line in enumerate(lines):
            out.append(f'<text x="{x + w / 2}" y="{f(top + 75 + 15 * k)}" text-anchor="middle" font-size="11" fill="{SUB}">'
                       f'{escape(line)}</text>')
    else:
        out.append(icon(ico, x + 18, y + h / 2 - 14, accent))
        out.append(f'<text x="{x + 60}" y="{y + 27}" font-size="15.5" fill="{INK}">{escape(title[lang])}</text>')
        out.append(f'<text x="{x + 60}" y="{y + 46}" font-size="11.5" fill="{SUB}">{escape(sub[lang])}</text>')
    return "".join(out)


def render(d: dict, lang: str) -> str:
    w, h = d["w"], d["h"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
         f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}" role="img">',
         f'<title>{escape(d["title"][lang])}</title>',
         "<style>@media (prefers-reduced-motion: reduce){.dot{display:none}}</style>",
         f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
         f'orient="auto-start-reverse"><path d="M1,1 L8,5 L1,9" fill="none" stroke="{INK}" stroke-width="1.6" '
         f'stroke-linecap="round" stroke-linejoin="round"/></marker></defs>',
         f'<rect x="8" y="8" width="{w - 16}" height="{h - 16}" rx="16" fill="{PANEL_FILL}" stroke="{PANEL_STROKE}" '
         f'stroke-width="1.4"/>',
         f'<text x="{w / 2}" y="36" text-anchor="middle" font-size="13.5" fill="{SUB}">{escape(d["title"][lang])}</text>']
    for zx, zy, zw, zh, lx, ly, text in d["zones"]:
        o.append(f'<rect x="{zx}" y="{zy}" width="{zw}" height="{zh}" rx="12" fill="{ZONE_FILL}" stroke="{ZONE_STROKE}" '
                 f'stroke-width="1.3" stroke-dasharray="6 5"/>')
        o.append(f'<text x="{lx}" y="{ly}" font-size="11.5" fill="{SUB}">{escape(text[lang])}</text>')
    for eid, path, both in d["edges"]:
        start = ' marker-start="url(#arrow)"' if both else ""
        o.append(f'<path id="{eid}" d="{path}" fill="none" stroke="{INK}" stroke-width="1.3"{start} '
                 f'marker-end="url(#arrow)"/>')
    for x, y, anchor, text in d["labels"]:
        o.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="11.5" fill="{SUB}">{escape(text[lang])}</text>')
    for n in d["nodes"]:
        o.append(node(n, lang, d))
    for eid, colour, window, backwards in d["dots"]:
        o.append(moving_dot(eid, colour[3], window, backwards, d["cycle"]))
    for x, y, colour, text in d["legend"]:
        o.append(f'<circle cx="{x}" cy="{y - 4}" r="4.2" fill="{colour[3]}"/>')
        o.append(f'<text x="{x + 10}" y="{y}" font-size="11.5" fill="{SUB}">{escape(text[lang])}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main() -> None:
    for d in (devops_flow(), cloud_architecture(), cloud_what_you_build(), cloud_order(), cloud_doors(), cloud_deploy_paths(),
              cloud_real_project(), dcloud_map(), dcloud_pipeline(), dcloud_values(), dcloud_staging_deploy(), dcloud_lab_chain(), dcloud_vm_birth(), dcloud_monitoring()):
        ids = {e[0] for e in d["edges"]}
        assert all(dt[0] in ids for dt in d["dots"]), d["name"] + ": a dot names an arrow that does not exist"
        for lang, suffix in (("en", ""), ("zh", ".zh")):
            path = os.path.join(HERE, f'{d["name"]}{suffix}.svg')
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(render(d, lang))
            print("wrote", os.path.relpath(path, os.path.dirname(os.path.dirname(HERE))))


if __name__ == "__main__":
    main()
