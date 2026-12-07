"""Draw the diagrams of docs/local/SCALING(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/scaling_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes scaling-*.svg and scaling-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# SCALING.md — several copies, and who spreads the work
# =====================================================================================================================

d = diagram("scaling-01-copies", 1000, 400, T("Several copies, and who spreads the work", "多个副本，以及谁来分配工作"))
d.node("you", 20, 150, 130, 76, "person", T("visitors", "访客"), "loadtest.py")
d.node("gw", 180, 130, 170, 116, "infra", "app-gateway",
       T("server-template\nfront1 … front8\nround robin", "server-template\nfront1 … front8\n轮流分配"))
d.lane(380, 16, 400, 300, T("LAB demo · app-prod-demo", "demo 实验室 · app-prod-demo"))
d.node("f1", 400, 56, 170, 54, "app", "front-1", ":3000")
d.node("f2", 400, 122, 170, 54, "app", "front-2", ":3000")
d.node("f3", 400, 188, 170, 54, "skip", "front-3", T("added under load", "负载高时加上"))
d.node("b1", 590, 56, 170, 54, "app", "back-1", ":80")
d.node("b2", 590, 122, 170, 54, "app", "back-2", ":80")
d.node("b3", 590, 188, 170, 54, "skip", "back-3", T("added under load", "负载高时加上"))
d.note(400, 272, T("The name \"back\" leads to every back:", "名字 “back” 通向每一个 back："), italic=True)
d.note(400, 292, T("Docker's DNS spreads the calls.", "Docker 的 DNS 分配这些调用。"), italic=True)
d.node("db", 820, 70, 160, 80, "store", "applab-mysql", T("app_demo\n(one server)", "app_demo\n（一台服务器）"))
d.node("s3", 820, 170, 160, 80, "store", "applab-minio", "app-demo-media")
d.edge("you", "gw")
for f in ("f1", "f2", "f3"):
    d.edge("gw", f, "r", "l", via=[(365, None), (None, d.nodes[f]["y"] + 27)], dashed=(f == "f3"))
for f, b in (("f1", "b1"), ("f2", "b2"), ("f3", "b3")):
    d.edge(f, b, dashed=(f == "f3"))
d.edge("b1", "db", "r", ("l", 0.3), via=[(790, None), (None, 94)], color="green")
d.edge("b2", "s3", "r", ("l", 0.3), via=[(800, None), (None, 194)], color="green")
d.node("auto", 180, 300, 170, 80, "deploy", "autoscale.py",
       T("reads gateway stats\nadds / removes copies", "读取网关的统计\n增加 / 删除副本"))
d.edge("gw", "auto", "b", "t", color="purple", label=T("req_tot", "req_tot"), label_at=(300, 280))
d.edge("auto", "f3", "r", ("b", 0.5), via=[(485, None)], color="purple", dashed=True,
       label=T("SSH: compose --scale", "SSH：compose --scale"), label_at=(560, 362))
d.note(820, 300, T("Copies of a front or a back keep", "front 和 back 的副本"), italic=True)
d.note(820, 320, T("nothing: any copy answers any", "什么都不保存：任何副本都能"), italic=True)
d.note(820, 340, T("request. The database is one.", "回答任何请求。数据库只有一个。"), italic=True)


# =====================================================================================================================
# SCALING.md — the real demo run, minute by minute
# =====================================================================================================================

d = diagram("scaling-02-demo-run", 1000, 300,
            T("The real demo run: load, scale up, calm down, scale down", "真实的演示：负载、扩容、冷却、缩容"))
d.note(20, 34, T("time", "时间"), bold=True)
d.note(20, 104, T("requests/s", "每秒请求数"), bold=True)
d.note(20, 174, T("copies", "副本"), bold=True)
steps = [
    ("t1", "12:06:21", "0", "2", "env", T("keep 2", "保持 2")),
    ("t2", "12:06:41", "47.8", "2 → 3", "deploy", T("scale up to 3", "扩容到 3")),
    ("t3", "12:07:17", "47.9", "3", "env", T("keep 3", "保持 3")),
    ("t4", "12:07:37", "0", "3", "infra", T("low 10 s of 40", "低负载 10/40 秒")),
    ("t5", "12:08:07", "0", "3 → 2", "deploy", T("scale down to 2", "缩容到 2")),
    ("t6", "12:08:18", "0", "2", "env", T("keep 2", "保持 2")),
]
x = 120
for nid, time_, rate, copies, kind, decision in steps:
    d.node(nid + "t", x, 16, 140, 32, "infra", time_)
    d.node(nid + "r", x, 86, 140, 32, "store", rate)
    d.node(nid, x, 150, 140, 64, kind, copies, decision)
    x += 146
for a, b in (("t1", "t2"), ("t2", "t3"), ("t3", "t4"), ("t4", "t5"), ("t5", "t6")):
    d.edge(a, b)
d.note(20, 250, T("loadtest.py --workers 4 --seconds 60 · autoscale.py --interval 10 --cooldown 40 · target 20 requests/s per copy",
                  "loadtest.py --workers 4 --seconds 60 · autoscale.py --interval 10 --cooldown 40 · 每个副本 20 个请求/秒"),
       italic=True)
d.note(20, 272, T("2783 requests, all answered 200, while copies were added and removed.",
                  "2783 个请求在增加和删除副本期间全部得到 200 回应。"), italic=True)


if __name__ == "__main__":
    build.main()
