"""Draw the diagrams of docs/cloud/GITLAB-VSPHERE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/vsphere_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes vs-*.svg and vs-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# GITLAB-VSPHERE.md — what you build
# =====================================================================================================================

d = diagram("vs-01-what-you-build", 1000, 490,
            T("How the team and runner reach GitLab on vSphere", "团队和 runner 如何访问 vSphere 上的 GitLab"))
d.node("team", 20, 60, 170, 110, "person", T("the team", "团队"), T("browsers · git\ndocker login", "浏览器 · git\ndocker login"))
d.node("admin", 20, 300, 170, 70, "person", T("you, the admin", "你，管理员"), T("vSphere Client · ssh", "vSphere Client · ssh"))
d.lane(250, 16, 734, 404, T("VMWARE VSPHERE  ·  VMNetwork, block 203.0.113.0/28",
                            "VMWARE VSPHERE · VMNetwork，地址块 203.0.113.0/28"), align="right")
d.node("gitlab", 280, 60, 300, 110, "infra", T("VM gitlab · 203.0.113.2", "虚拟机 gitlab · 203.0.113.2"),
       T("GitLab, Linux package\nopen: 22, 80, 443, 5050", "GitLab，Linux 软件包\n开放：22、80、443、5050"))
d.node("runner", 664, 60, 300, 110, "infra", T("VM runner · 203.0.113.3", "虚拟机 runner · 203.0.113.3"),
       T("Docker + GitLab Runner\nopen: 22 only", "Docker + GitLab Runner\n只开放 22"))
d.node("data", 280, 200, 300, 64, "store", T("data disk, 200 GB", "数据盘，200 GB"),
       T("/var/opt/gitlab: repos, DB, registry", "/var/opt/gitlab：仓库、数据库、镜像仓库"))
d.node("jobs", 664, 200, 300, 64, "app", T("job containers", "作业容器"), T("one per job, removed after", "每个作业一个，用完删除"))
d.node("backup", 280, 300, 300, 64, "store", T("backups, every night", "备份，每晚一次"),
       T("copied to an S3 bucket, off the VM", "复制到虚拟机之外的 S3 存储桶"))
d.node("vsphere", 664, 300, 300, 64, "app", "vSphere Client",
       T("vcenter…/ui · your IP authorised", "vcenter…/ui · 你的 IP 已授权"))
d.edge("team", "gitlab", label="443 · 5050", label_at=(222, 104), step=2)
d.edge("runner", "gitlab", "l", "r", label="HTTPS", label_at=(622, 104), step=3)
d.edge("runner", "jobs", "b", "t", step=4)
d.edge("gitlab", "data", "b", "t", color="green", dashed=True, step=3)
d.edge("data", "backup", "b", "t", color="green", dashed=True, label="gitlab-backup", label_at=(480, 286), step=4)
d.edge("admin", "vsphere", "b", "b", via=[(None, 398), (814, None)], color="purple", dashed=True,
       label=T("creates the VMs", "创建虚拟机"), label_at=(620, 392), step=1)
d.note(20, 450, T("The runner calls GitLab to ask for jobs; nothing calls the runner, so it opens no port but SSH.",
                  "runner 主动调用 GitLab 询问作业；没有任何东西调用 runner，所以它除了 SSH 不开放任何端口。"), italic=True)
d.note(20, 472, T("Jobs run code from every push: on the runner VM, never on GitLab's.",
                  "作业会运行每次推送的代码：在 runner 虚拟机上运行，绝不在 GitLab 的虚拟机上。"), italic=True, bold=True,
       color="#D0342C")


# =====================================================================================================================
# GITLAB-VSPHERE.md — the build, in order
# =====================================================================================================================

d = diagram("vs-02-install-order", 1000, 310, T("From the vSphere plan to the first GitLab pipeline", "从 vSphere 部署规划到第一条 GitLab 流水线"))
d.note(24, 34, T("In vSphere and on the GitLab VM", "在 vSphere 中和 GitLab 虚拟机上"), bold=True)
d.row(48, 80, 24, 18, [
    ("s1", 176, "person", T("1  plan", "1  计划"), T("sizes · 2 addresses\nDNS record", "规格 · 2 个地址\nDNS 记录")),
    ("s2", 176, "app", T("2  vSphere", "2  vSphere"), T("your IP authorised\nUbuntu ISO uploaded", "授权你的 IP\n上传 Ubuntu ISO")),
    ("s3", 176, "app", T("3  VM gitlab", "3  虚拟机 gitlab"), T("VMNetwork\n50 + 200 GB", "VMNetwork\n50 + 200 GB")),
    ("s4", 176, "infra", T("4  Ubuntu", "4  Ubuntu"), T("manual IPv4\narping the gateway", "手动 IPv4\narping 网关")),
    ("s5", 176, "store", T("5  data + firewall", "5  数据盘 + 防火墙"), T("/var/opt/gitlab\nufw 22 80 443 5050", "/var/opt/gitlab\nufw 22 80 443 5050")),
])
d.note(24, 168, T("GitLab, then its runner", "先 GitLab，再 runner"), bold=True)
d.row(182, 80, 24, 18, [
    ("s6", 176, "infra", T("6  GitLab", "6  GitLab"), T("EXTERNAL_URL=https://…\napt install gitlab-ee", "EXTERNAL_URL=https://…\napt install gitlab-ee")),
    ("s7", 176, "env", T("7  HTTPS", "7  HTTPS"), T("Let's Encrypt or\ncompany certificate", "Let's Encrypt 或\n公司证书")),
    ("s8", 176, "person", T("8  settings", "8  设置"), T("sign-up off · 2FA\naccounts · SMTP", "关闭注册 · 2FA\n账户 · SMTP")),
    ("s9", 176, "infra", T("9  VM runner", "9  虚拟机 runner"), T("Docker · Runner\nregister glrt-…", "Docker · Runner\n注册 glrt-…")),
    ("s10", 176, "env", T("10  prove + keep", "10  验证 + 保存"), T("green pipeline\nnightly backup", "绿色流水线\n每晚备份")),
])
for step in range(1, 10):
    if step == 5:
        d.edge("s5", "s6", "b", "t", via=[(None, 150), (112, None)], step=step)
    else:
        d.edge(f"s{step}", f"s{step + 1}", step=step)
d.note(24, 296, T("Steps 2 to 5 again for the runner VM (Step 12 of the guide), or clone the VM before GitLab is installed.",
                  "为 runner 虚拟机再做一遍第 2 到 5 步（指南第 12 步），或者在安装 GitLab 之前克隆虚拟机。"), italic=True)


# =====================================================================================================================
# GITLAB-VSPHERE.md — HTTPS: two ways
# =====================================================================================================================

d = diagram("vs-03-https", 1000, 330, T("GitLab HTTPS with Let’s Encrypt or a company certificate", "使用 Let’s Encrypt 或公司证书为 GitLab 启用 HTTPS"))
d.note(24, 36, T("The VM is reachable from the internet on port 80", "虚拟机可以从互联网通过 80 端口访问"), bold=True)
d.row(50, 80, 24, 50, [
    ("a1", 280, "infra", "external_url 'https://…'", T("in EXTERNAL_URL or gitlab.rb", "在 EXTERNAL_URL 或 gitlab.rb 中")),
    ("a2", 280, "app", "Let's Encrypt", T("checks http://gitlab.example.com\non port 80", "检查 http://gitlab.example.com\n（80 端口）")),
    ("a3", 280, "env", T("certificate", "证书"), T("installed and renewed\nby GitLab itself", "由 GitLab 自己\n安装和续期")),
])
d.note(24, 176, T("The VM is private: only the company's VPN reaches it", "虚拟机是私有的：只有公司的 VPN 能访问它"), bold=True)
d.row(190, 80, 24, 50, [
    ("b1", 280, "person", T("company certificate", "公司证书"), T("gitlab.example.com.crt\n+ .key", "gitlab.example.com.crt\n+ .key")),
    ("b2", 280, "infra", "/etc/gitlab/ssl/", "letsencrypt['enable'] = false"),
    ("b3", 280, "danger", T("certificate", "证书"), T("renew it yourself,\nbefore it expires", "自己续期，\n在过期之前")),
])
for route in ("a", "b"):
    d.edge(route + "1", route + "2", step=1)
    d.edge(route + "2", route + "3", step=2)
d.note(24, 312, T("Either way, the registry on gitlab.example.com:5050 uses the same certificate. Then: sudo gitlab-ctl reconfigure.",
                  "两种方式下，gitlab.example.com:5050 上的镜像仓库都使用同一张证书。然后：sudo gitlab-ctl reconfigure。"), italic=True)


# =====================================================================================================================
# GITLAB-VSPHERE.md — a runner, two halves
# =====================================================================================================================

d = diagram("vs-04-runner", 1000, 340, T("How a GitLab runner registers and picks up jobs",
                                          "GitLab runner 如何注册并领取作业"))
d.note(24, 36, T("Register once", "注册一次"), bold=True)
d.row(50, 80, 24, 26, [
    ("e1", 218, "infra", T("entry in GitLab", "GitLab 中的条目"), T("Admin › CI/CD › Runners\n› Create instance runner", "Admin › CI/CD › Runners\n› Create instance runner")),
    ("e2", 218, "danger", T("token glrt-…", "令牌 glrt-…"), T("shown once:\ncopy it now", "只显示一次：\n现在就复制")),
    ("e3", 218, "deploy", "gitlab-runner register", T("--url https://…\n--token glrt-…", "--url https://…\n--token glrt-…")),
    ("e4", 218, "store", "config.toml", T("executor docker\nconcurrent = 4", "executor docker\nconcurrent = 4")),
])
d.note(24, 176, T("Then, for every job", "然后，每个作业"), bold=True)
d.row(190, 80, 24, 70, [
    ("j1", 270, "infra", "GitLab", T("the jobs waiting,\nwith their tags", "等待中的作业，\n以及它们的标签")),
    ("j2", 270, "app", T("runner VM", "runner 虚拟机"), T("asks every few seconds\nover HTTPS", "每隔几秒\n通过 HTTPS 询问")),
    ("j3", 270, "env", T("job container", "作业容器"), T("image of the job,\nremoved after", "作业的镜像，\n用完删除")),
])
for step in range(1, 4):
    d.edge(f"e{step}", f"e{step + 1}", step=step)
d.edge("j2", "j1", "l", "r", label=T("any job?", "有作业吗？"), label_at=(329, 220), step=4)
d.edge("j2", "j3", label=T("runs it", "运行它"), label_at=(669, 220), step=5)
d.note(24, 318, T("GitLab never calls the runner: the runner VM needs no open port, only a way out to gitlab.example.com:443.",
                  "GitLab 从不调用 runner：runner 虚拟机不需要开放端口，只需要能访问 gitlab.example.com:443。"), italic=True)


# =====================================================================================================================
# GITLAB-VSPHERE.md — backups
# =====================================================================================================================

d = diagram("vs-05-backups", 1000, 340, T("Where to keep GitLab backups and recovery secrets", "GitLab 备份与恢复所需密钥的存放位置"))
d.note(24, 36, T("Every night", "每晚"), bold=True)
d.row(50, 80, 24, 50, [
    ("b1", 280, "infra", "gitlab-backup create", T("cron, 02:00\nCRON=1", "cron，02:00\nCRON=1")),
    ("b2", 280, "store", "<timestamp>_gitlab_backup.tar", T("repos · database\nuploads · registry", "仓库 · 数据库\n上传文件 · 镜像仓库")),
    ("b3", 280, "env", T("S3 bucket, off the VM", "虚拟机之外的 S3 存储桶"), T("S3 object storage\na week kept", "S3 对象存储\n保留一周")),
])
d.note(24, 176, T("Not in the tar, needed to restore it", "不在 tar 里，但恢复时需要"), bold=True)
d.row(190, 80, 24, 50, [
    ("s1", 280, "danger", "gitlab-secrets.json + gitlab.rb", T("without them, CI/CD variables\nand 2FA are unreadable", "没有它们，CI/CD 变量\n和 2FA 都无法读取")),
    ("s2", 280, "store", T("a safe place, apart", "另一个安全的地方"), T("vault, password manager,\nnot next to the backups", "保险库、密码管理器，\n不和备份放在一起")),
    ("s3", 280, "skip", T("vSphere snapshot", "vSphere 快照"), T("before an upgrade only,\nthen deleted: not a backup", "只在升级之前，\n之后删除：不是备份")),
])
d.edge("b1", "b2", step=1)
d.edge("b2", "b3", step=2)
d.edge("s1", "s2", step=1)
d.note(24, 318, T("Restore = the same GitLab version + the two files + sudo gitlab-backup restore. Test it once, on a scratch VM.",
                  "恢复 = 相同的 GitLab 版本 + 这两个文件 + sudo gitlab-backup restore。在一台临时虚拟机上测试一次。"),
       italic=True, bold=True, color="#2E8B57")


if __name__ == "__main__":
    build.main()
