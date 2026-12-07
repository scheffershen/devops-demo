"""Draw the diagrams of docs/local/STATUS(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/status_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes status-*.svg and status-*.zh.svg next to this script.
Named status_diagrams.py, not status.py, so it is never mistaken for the lab's own status.py.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# STATUS.md — four commands, four kinds of API call
# =====================================================================================================================

d = diagram("status-01-four-commands", 1000, 400,
            T("status.py: four commands, and what each asks GitLab", "status.py：四条命令，以及每条命令向 GitLab 询问什么"))
d.node("you", 20, 160, 130, 70, "person", T("you", "你"), T("PowerShell", "PowerShell"))
d.lane(180, 16, 360, 368, T("python status.py …", "python status.py …"))
d.node("show", 196, 52, 328, 64, "person", T("(nothing)", "（不带参数）"),
       T("last 2 pipelines of each repo", "每个仓库最近 2 条流水线"))
d.node("wait", 196, 132, 328, 64, "person", "--wait", T("the same, every 20 s, max 15 min", "同上，每 20 秒一次，最多 15 分钟"))
d.node("log", 196, 212, 328, 64, "person", "--log <repo> <job> [lines]", T("the end of one job's log", "某个作业日志的结尾"))
d.node("play", 196, 292, 328, 64, "person", "--play <repo> <job> [K=V …]",
       T("click a manual job (▸)", "点击一个手动作业（▸）"))
for n in ("show", "wait", "log", "play"):
    d.edge("you", n, "r", "l", via=[(165, None), (None, d.nodes[n]["y"] + 32)])
d.lane(580, 16, 400, 368, T("GITLAB API · as root", "GITLAB API · 以 root 身份"), align="right")
d.node("pipes", 596, 52, 368, 64, "infra", T("read pipelines and jobs", "读取流水线和作业"),
       "GET …/pipelines · …/jobs")
d.node("trace", 596, 212, 368, 64, "infra", T("read a job's log", "读取作业日志"), "GET …/jobs/<id>/trace")
d.node("post", 596, 292, 368, 64, "deploy", T("start a manual job", "启动一个手动作业"), "POST …/jobs/<id>/play")
d.edge("show", "pipes")
d.edge("wait", "pipes", "r", "l", via=[(560, None), (None, 84)])
d.edge("log", "trace")
d.edge("play", "post", color="purple")
d.note(596, 150, T("Three commands only read: nothing changes.", "三条命令只读取：什么都不会改变。"), italic=True)
d.note(596, 172, T("--play acts: it starts a job, as the ▸ button does.", "--play 会执行操作：像 ▸ 按钮一样启动作业。"),
       italic=True, color="#6E49CB")


# =====================================================================================================================
# STATUS.md — the --wait loop
# =====================================================================================================================

d = diagram("status-02-wait-loop", 960, 300, T("How --wait decides to stop", "--wait 如何决定停止"))
d.node("start", 20, 110, 150, 64, "person", "--wait", T("prints the time", "打印时间"))
d.node("show", 210, 110, 190, 64, "infra", T("show the pipelines", "显示流水线"), T("like status.py", "和 status.py 一样"))
d.node("busy", 440, 92, 200, 100, "infra", T("still running?", "还有在运行的？"), shape="diamond")
d.node("late", 680, 92, 200, 100, "infra", T("15 min passed?", "超过 15 分钟？"), shape="diamond")
d.node("sleep", 440, 222, 200, 56, "infra", T("wait 20 s", "等待 20 秒"))
d.node("stop", 680, 20, 200, 54, "env", T("stop", "停止"), T("back to the prompt", "回到命令提示符"))
d.edge("start", "show", step=1)
d.edge("show", "busy", step=2)
d.edge("busy", "late", label=T("yes", "是"), step=3)
d.edge("busy", "stop", "t", "l", via=[(None, 47)], label=T("no", "否"), label_at=(570, 40), color="green", step=3)
d.edge("late", "stop", "t", "b", label=T("yes", "是"), label_at=(812, 86), color="green", step=4)
d.edge("late", "sleep", "b", "r", via=[(None, 250)], label=T("no", "否"), label_at=(760, 244), step=4)
d.edge("sleep", "show", "l", "b", via=[(305, None)], step=5)
d.note(20, 210, T("A manual job waiting for its", "等待点击的手动作业"), italic=True)
d.note(20, 228, T("click does not count as", "不算作“正在运行”。"), italic=True)
d.note(20, 246, T("\"running\".", ""), italic=True)


# =====================================================================================================================
# STATUS.md — step 1: the statuses of a job
# =====================================================================================================================

d = diagram("status-03-statuses", 1000, 400, T("The statuses of a job, and which ones count as busy", "作业的状态，以及哪些算作“忙”"))
d.lane(16, 16, 780, 170, T("BUSY  ·  --wait keeps watching", "BUSY · --wait 会继续等待"))
d.row(60, 72, 36, 20, [
    ("created", 120, "infra", "created", T("waits for the\njobs before it", "等前面的\n作业")),
    ("res", 190, "infra", "waiting_for_resource", T("waits for its\nresource_group", "等它的\nresource_group")),
    ("pending", 110, "infra", "pending", T("waits for\na runner", "等 runner")),
    ("prep", 120, "infra", "preparing", T("container\nstarts", "容器\n启动中")),
    ("run", 110, "app", "running", T("now", "正在运行")),
])
for a_, b_ in [("created", "res"), ("res", "pending"), ("pending", "prep"), ("prep", "run")]:
    d.edge(a_, b_)
d.node("manual", 816, 56, 164, 72, "person", "manual", T("waits for a\nclick on ▸", "等待点击 ▸"))
d.edge("manual", "pending", "b", "b", via=[(None, 170), (441, None)], label=T("click ▸", "点击 ▸"), label_at=(640, 166))
d.lane(16, 210, 968, 140, T("FINISHED  ·  --wait may stop", "已结束 · --wait 可以停止"), align="right")
d.node("ok", 36, 254, 200, 68, "env", "success", T("passed", "通过"))
d.node("ko", 266, 254, 200, 68, "danger", "failed", T("allow_failure: orange\nin GitLab, green pipeline", "allow_failure：GitLab 中\n显示橙色，流水线仍为绿色"))
d.node("cancel", 496, 254, 200, 68, "skip", "canceled", T("stopped by a person", "被人停止"))
d.node("skip", 726, 254, 240, 68, "skip", "skipped", T("a job before it\nfailed or never ran", "前面的作业\n失败了或没有运行"))
d.edge("run", "ok", ("b", 0.3), "t", via=[(None, 180), (136, None)], color="green")
d.edge("run", "ko", ("b", 0.7), "t", via=[(None, 196), (366, None)], color="red")
d.note(16, 380, T("BUSY is a set in status.py: j[\"status\"] in BUSY asks \"is this job still running?\".",
                  "BUSY 是 status.py 中的一个集合：j[\"status\"] in BUSY 问的是“这个作业还在运行吗？”。"), italic=True)

# =====================================================================================================================
# STATUS.md — step 2: reading one block of the output
# =====================================================================================================================

d = diagram("status-04-reading-a-block", 1000, 340, T("Reading one block of python status.py", "怎样读 python status.py 输出中的一块"))
d.lane(16, 16, 968, 136, T("THE FIRST LINE  ·  one pipeline", "第一行 · 一条流水线"))
d.row(56, 76, 30, 18, [
    ("p1", 140, "store", "deploy", T("the repo", "仓库")),
    ("p2", 220, "store", "#49", T("same number as\nBuild › Pipelines", "和 Build › Pipelines\n中的编号相同")),
    ("p3", 120, "store", "main", T("the branch", "分支")),
    ("p4", 220, "store", "bb65eba5", T("the commit, 8 characters\n= git log --oneline", "提交的前 8 个字符\n= git log --oneline")),
    ("p5", 160, "env", "success", T("the whole pipeline", "整条流水线")),
])
d.lane(16, 168, 968, 136, T("THEN ONE LINE PER JOB  ·  in the order GitLab created them", "然后每个作业一行 · 按 GitLab 创建它们的顺序"))
d.row(208, 76, 188, 18, [
    ("j1", 140, "store", "prod", T("the stage", "阶段")),
    ("j2", 220, "store", "demo:lancer", T("the job", "作业")),
    ("j3", 160, "person", "manual", T("waiting for ▸", "等待 ▸")),
    ("j4", 190, "skip", "… skipped", T("the chain behind it", "它后面的那串作业")),
])
d.note(16, 330, T("manual followed by skipped = the production button was not clicked in that pipeline.",
                  "manual 后面跟着 skipped = 那条流水线中没有人点击生产按钮。"), bold=True, color="#333")

# =====================================================================================================================
# STATUS.md — steps 4 and 5: how --log and --play find their job
# =====================================================================================================================

d = diagram("status-05-find-job", 1000, 390, T("How --log and --play find their job", "--log 和 --play 怎样找到作业"))
d.node("cmd", 20, 150, 180, 76, "person", T("--log or --play", "--log 或 --play"), "<repo> <job>")
d.node("find", 240, 150, 200, 76, "infra", "find_job()", T("last 5 pipelines,\nnewest first", "最近 5 条流水线，\n从新到旧"))
d.node("q", 480, 133, 140, 110, "infra", T("found?", "找到了？"), None, shape="diamond")
d.node("log", 680, 60, 300, 76, "infra", "--log", T("GET …/jobs/<id>/trace\nprints the last N lines (60)", "GET …/jobs/<id>/trace\n打印最后 N 行（60）"))
d.node("play", 680, 230, 300, 76, "deploy", "--play", T("POST …/jobs/<id>/play\nwith the KEY=VALUE variables", "POST …/jobs/<id>/play\n带上 KEY=VALUE 变量"))
d.node("stop", 450, 290, 200, 76, "danger", T("the script stops", "脚本停止"), T("no job … in the last\npipelines of …", "no job … in the last\npipelines of …"))
d.edge("cmd", "find")
d.edge("find", "q")
d.edge("q", "log", "r", "l", via=[(650, None), (None, 98)], label=T("yes", "是"), color="green", label_at=(650, 160))
d.edge("q", "play", "r", "l", via=[(650, None), (None, 268)], color="purple")
d.edge("q", "stop", "b", "t", label=T("no", "否"), color="red", label_at=(565, 270))
d.note(20, 270, T("It takes the newest job", "它取的是同名的"), bold=True, color="#333")
d.note(20, 290, T("with that name:", "最新作业："), bold=True, color="#333")
d.note(20, 312, T("run python status.py first", "先运行 python status.py"), italic=True)
d.note(20, 332, T("to see which pipeline.", "看看是哪条流水线。"), italic=True)

# =====================================================================================================================
# STATUS.md — step 5: what --play does
# =====================================================================================================================

d = diagram("status-06-play", 1000, 340, T("What --play does: check before you press Enter", "--play 做什么：按回车之前先检查"))
d.node("cmd", 20, 110, 200, 72, "person", "--play deploy", "demo:lancer")
d.node("q1", 260, 91, 170, 110, "infra", T("still\nmanual?", "仍然是\nmanual？"), None, shape="diamond")
d.node("used", 245, 246, 200, 70, "danger", "HTTP 400", T("Unplayable Job:\nuse Retry in GitLab", "Unplayable Job：\n在 GitLab 中用 Retry"))
d.node("q2", 470, 86, 240, 120, "infra", T("plan only?", "只做计划？"), "PLAN_SEULEMENT=1", shape="diamond")
d.node("plan", 740, 36, 240, 70, "env", T("plan only", "只做计划"), T("Terraform shows it,\napplies nothing", "Terraform 显示计划，\n什么都不应用"))
d.node("prod", 740, 176, 240, 76, "danger", T("deploys production", "部署生产环境"), "demo:infra → socle → deployer")
d.edge("cmd", "q1")
d.edge("q1", "q2", label=T("yes", "是"), color="green")
d.edge("q1", "used", "b", "t", label=T("no", "否"), color="red", label_at=(360, 228))
d.edge("q2", "plan", "r", "l", via=[(725, None), (None, 71)], label=T("yes", "是"), color="green", label_at=(737, 120))
d.edge("q2", "prod", "r", "l", via=[(725, None), (None, 214)], label=T("no", "否"), color="red", label_at=(737, 176))
d.note(500, 300, T("Then follow the chain: python status.py --wait.", "然后跟踪这串作业：python status.py --wait。"), bold=True, color="#2E8B57")
d.note(500, 322, T("--play is the only command that changes something.", "--play 是唯一会改变东西的命令。"), italic=True, color="#6E49CB")


if __name__ == "__main__":
    build.main()
