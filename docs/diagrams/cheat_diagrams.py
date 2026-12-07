"""Draw the diagrams of docs/local/CHEATSHEET(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/cheat_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes cheat-*.svg and cheat-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# CHEATSHEET.md — section 1: which door for what
# =====================================================================================================================

d = diagram("cheat-01-doors", 1000, 430, T("Which door for what: every address of the lab", "哪扇门做什么：实验环境的所有地址"))
d.node("you", 20, 165, 180, 90, "person", T("you, on this PC", "你，在这台电脑上"), T("browser\nterminal", "浏览器\n终端"))
d.node("gitlab", 280, 20, 320, 70, "infra", "GitLab  :8929", T("repos, pipelines, variables\nregistry :5050", "仓库、流水线、变量\n镜像仓库 :5050"))
d.node("gw", 280, 120, 320, 96, "infra", "app-gateway  :443 · :2222",
       "staging.localhost\ndemo.localhost\nssh -p 2222 deploy@127.0.0.1")
d.node("status", 280, 236, 320, 56, "infra", T("gateway status  :8404", "网关状态页  :8404"), T("read-only", "只读"))
d.node("dev", 280, 312, 320, 64, "app", T("dev stack  :3000 · :8000", "开发环境  :3000 · :8000"), "repos/docker-compose.yml")
d.node("stg", 680, 110, 300, 46, "env", T("staging", "预发布环境"), None)
d.node("demo", 680, 168, 300, 46, "env", T("lab demo (production)", "demo 实验室（生产）"), None)
d.node("vm", 680, 226, 300, 46, "env", T("the lab's server", "实验室的服务器"), "app-demo-vm")
for n in ("gitlab", "gw", "status", "dev"):
    d.edge("you", n, "r", "l", via=[(240, None), (None, d.nodes[n]["y"] + d.nodes[n]["h"] / 2)])
d.edge("gw", "stg", "r", "l", via=[(640, None), (None, 133)])
d.edge("gw", "demo", "r", "l", via=[(640, None), (None, 191)])
d.edge("gw", "vm", "r", "l", via=[(640, None), (None, 249)])
d.note(680, 320, T("MinIO (S3) has no web console:", "MinIO（S3）没有网页控制台："), italic=True)
d.note(680, 338, T("docker exec applab-minio mc ls …", "docker exec applab-minio mc ls …"), italic=True)
d.note(680, 364, T("One MySQL for every environment, 127.0.0.1:3307:", "所有环境共用一个 MySQL，127.0.0.1:3307："), italic=True)
d.note(680, 382, T("docker exec -it applab-mysql mysql -uroot -p", "docker exec -it applab-mysql mysql -uroot -p"), italic=True)
d.note(20, 410, T("Everything listens on 127.0.0.1 only. The sites and the server are reached through the gateway, never directly.",
                  "所有端口只监听 127.0.0.1。站点和服务器都通过网关访问，从不直接访问。"), italic=True)


# =====================================================================================================================
# CHEATSHEET.md — section 2: the GitLab menu, as a map
# =====================================================================================================================

d = diagram("cheat-02-gitlab-map", 1000, 450, T("Where is it in GitLab: the left menu, as a map", "在 GitLab 的哪里：把左侧菜单画成地图"))
d.node("top", 340, 20, 320, 56, "person", T("App Lab › a repo", "App Lab › 一个仓库"), "http://localhost:8929/app-lab")
cols = [
    ("code", "Code", [("commits", "Commits", T("what the bot wrote · L3", "机器人写了什么 · 第 3 课"))]),
    ("buildm", "Build", [("pipes", "Pipelines", T("› #n › Tests · L1, L4", "› #编号 › Tests · 1、4 课")),
                         ("jobs", "Jobs", T("a job's log · L2", "作业日志 · 第 2 课"))]),
    ("deploym", "Deploy", [("reg", "Container registry", T("the images · L2", "镜像 · 第 2 课"))]),
    ("operate", "Operate", [("envs", "Environments", T("what runs where · L4", "哪里运行什么 · 第 4 课")),
                            ("tf", "Terraform states", T("Terraform's memory · L6", "Terraform 记忆 · 第 6 课"))]),
    ("settings", "Settings", [("vars", "CI/CD › Variables", T("the secrets · L8", "密钥 · 第 8 课"))]),
]
for i, (cid, title, items) in enumerate(cols):
    x = 20 + i * 195
    d.node(cid, x, 120, 180, 44, "infra", title, None)
    d.edge("top", cid, "b", "t", via=[(None, 98), (x + 90, None)])
    prev = cid
    for j, (iid, label, sub) in enumerate(items):
        d.node(iid, x, 196 + j * 82, 180, 62, "app", label, sub)
        d.edge(prev, iid, "b", "t")
        prev = iid
d.node("admin", 20, 370, 400, 56, "danger", T("Admin (button, top right) › CI/CD › Runners", "Admin（右上角按钮）› CI/CD › Runners"),
       T("the runner: online? · L8", "runner：在线吗？ · 第 8 课"))
d.note(450, 392, T("L3 = lesson 3 of the tutorial. Code, Build, Deploy, Operate and Settings", "第 3 课 = 教程的第 3 课。Code、Build、Deploy、Operate 和 Settings"), italic=True)
d.note(450, 410, T("are in the left menu of every repo; Admin is for the whole GitLab.", "在每个仓库的左侧菜单中；Admin 针对整个 GitLab。"), italic=True)


# =====================================================================================================================
# CHEATSHEET.md — section 6: what broke, in four questions
# =====================================================================================================================

d = diagram("cheat-03-what-broke", 1000, 360, T("Something is wrong: four questions, in order", "出问题了：按顺序问四个问题"))
qs = [
    ("q1", T("GitLab\nanswers?", "GitLab\n有响应？")),
    ("q2", T("a job\nis red?", "有作业\n是红的？")),
    ("q3", T("the site\nanswers?", "站点\n有响应？")),
    ("q4", T("the right\nversion?", "版本\n对吗？")),
]
for i, (qid, label) in enumerate(qs):
    d.node(qid, 30 + i * 250, 30, 170, 110, "infra", label, None, shape="diamond")
acts = [
    ("a1", "danger", T("wait 3 to 5 min", "等 3 到 5 分钟"), "docker ps\napplab-gitlab healthy?"),
    ("a2", "danger", T("read the end of its log", "读它日志的结尾"), "python status.py\n--log <repo> <job>"),
    ("a3", "danger", T("which line is red?", "哪一行是红的？"), "http://localhost:8404\ndocker start …"),
    ("a4", "danger", T("not shipped yet", "还没发布"), "staging: staging.yml\nprod: ▸ demo:lancer"),
]
for i, (aid, kind, label, sub) in enumerate(acts):
    d.node(aid, 10 + i * 250, 200, 210, 84, kind, label, sub)
d.edge("q1", "a1", "b", "t", color="red", label=T("no", "否"), label_at=(130, 175))
d.edge("q2", "a2", "b", "t", color="red", label=T("yes", "是"), label_at=(380, 175))
d.edge("q3", "a3", "b", "t", color="red", label=T("no", "否"), label_at=(630, 175))
d.edge("q4", "a4", "b", "t", color="red", label=T("no", "否"), label_at=(880, 175))
d.edge("q1", "q2", color="green", label=T("yes", "是"), label_at=(240, 77))
d.edge("q2", "q3", color="green", label=T("no", "否"), label_at=(490, 77))
d.edge("q3", "q4", color="green", label=T("yes", "是"), label_at=(740, 77))
d.note(20, 320, T("Section 6 has the details of each case. A red job never changes what already runs: staging and production keep the old version.",
                  "每种情况的细节见第 6 节。红色的作业从不改变已经在运行的东西：预发布环境和生产环境保留旧版本。"), italic=True)
d.note(20, 340, T("The job's log names the file, the test or the step that broke: read its last lines first.",
                  "作业日志会写出出错的文件、测试或步骤：先读它的最后几行。"), italic=True)


# =====================================================================================================================
# CHEATSHEET.md — section 3: a change, from your editor to production
# =====================================================================================================================

d = diagram("cheat-04-everyday", 1000, 280, T("A change, from your editor to production: one command per step", "一次修改，从编辑器到生产环境：每一步一条命令"))
d.row(40, 96, 10, 40, [
    ("e1", 164, "person", T("edit", "编辑"), "repos/back\nrepos/front"),
    ("e2", 164, "app", T("try it on the PC", "在电脑上试"), "docker compose up -d\nlocalhost:3000"),
    ("e3", 164, "app", T("push on dev", "推送到 dev"), "git push\nstatus.py --wait"),
    ("e4", 164, "env", T("staging", "预发布环境"), "staging:bump\ndeploy:staging"),
    ("e5", 164, "env", T("production", "生产环境"), "releases/x.y.z.yml\n▸ demo:lancer"),
])
d.edge("e1", "e2")
d.edge("e2", "e3")
d.edge("e3", "e4")
d.edge("e4", "e5")
d.note(92, 166, T("in repos/", "在 repos/ 中"), anchor="middle", italic=True)
d.note(296, 166, T("tests in the container", "在容器里测试"), anchor="middle", italic=True)
d.note(500, 166, T("lint, tests, image", "lint、测试、镜像"), anchor="middle", italic=True)
d.note(704, 166, T("e2e through the gateway", "经过网关的 e2e"), anchor="middle", italic=True)
d.note(908, 166, T("merge request + ▸", "合并请求 + ▸"), anchor="middle", italic=True)
d.note(20, 230, T("Each step is a gate: a change goes on only once the step before is green.", "每一步都是一道关卡：前一步变绿之后，修改才会继续往前走。"),
       bold=True, color="#2E8B57")
d.note(20, 254, T("The dev stack: DEV.md · the pipeline: GITLAB-CI.md · staging and releases: DEPLOY.md.",
                  "开发环境：DEV.md · 流水线：GITLAB-CI.md · 预发布环境和发布：DEPLOY.md。"), italic=True)


if __name__ == "__main__":
    build.main()
