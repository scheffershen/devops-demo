"""Draw the diagrams of docs/local/AUTOSCALE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/autoscale_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes autoscale-*.svg and autoscale-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# AUTOSCALE.md — the loop: wait, measure, decide, act
# =====================================================================================================================

d = diagram("autoscale-01-loop", 1000, 410,
            T("autoscale.py: one loop, four steps, again and again", "autoscale.py：一个循环，四个步骤，周而复始"))
d.lane(16, 16, 220, 330, T("read once, at the start", "启动时读取一次"))
d.node("inst", 30, 56, 192, 104, "store", "instance.yml", "replicas: 2\nmax_replicas: 4\nssh_port: 2222")
d.node("opts", 30, 196, 192, 120, "person", T("your options", "你的选项"),
       "--target 20\n--interval 10\n--cooldown 60")
d.node("wait", 260, 160, 150, 90, "infra", T("1 · wait", "1 · 等待"), T("--interval s", "--interval 秒"))
d.node("measure", 450, 40, 200, 74, "deploy", T("2 · measure", "2 · 测量"), T("requests/s\nfronts UP", "每秒请求数\nUP 的 front"))
d.node("decide", 600, 168, 190, 74, "deploy", T("3 · decide", "3 · 决定"), T("how many copies?", "要几个副本？"))
d.node("act", 450, 290, 200, 74, "deploy", T("4 · act", "4 · 执行"), T("only if it changes", "只在数量改变时"))
d.node("gw", 810, 40, 170, 74, "infra", "app-gateway", ":8404/;csv")
d.node("vm", 810, 290, 170, 74, "env", "app-demo-vm", "/opt/app")
d.edge("inst", "wait", "r", ("l", 0.3), via=[(240, None), (None, 187)], step=1)
d.edge("opts", "wait", "r", ("l", 0.7), via=[(240, None), (None, 223)], step=1)
d.edge("wait", "measure", "t", "l", via=[(335, None), (None, 77)], step=2)
d.edge("gw", "measure", ("l", 0.3), ("r", 0.3), label=T("req_tot · UP", "req_tot · UP"), label_at=(730, 54), step=2)
d.edge("measure", "decide", ("r", 0.7), "t", via=[(695, None)], step=3)
d.edge("decide", "act", "b", ("r", 0.3), via=[(None, 312)], step=4)
d.edge("act", "vm", ("r", 0.7), ("l", 0.7), color="purple", label=T("SSH: --scale N", "SSH：--scale N"),
       label_at=(730, 334), step=5)
d.edge("act", "wait", "l", "b", via=[(335, None)], step=6)
d.note(810, 140, T("The gateway counts every", "网关统计实验室收到的"), italic=True)
d.note(810, 160, T("request the lab receives.", "每一个请求。"), italic=True)
d.note(810, 396, T("compose up --no-recreate", "compose up --no-recreate"), italic=True)
d.note(260, 396, T("Ctrl+C stops the loop: the lab keeps the copies it has.",
                   "Ctrl+C 停止循环：实验室保留它当时的副本。"), italic=True)


# =====================================================================================================================
# AUTOSCALE.md — the decision: up at once, down slowly
# =====================================================================================================================

d = diagram("autoscale-02-decide", 1000, 380, T("The decision: up at once, down slowly", "决定：立即扩容，慢慢缩容"))
d.node("rate", 20, 150, 170, 80, "store", T("requests/s", "每秒请求数"), T("from the gateway", "来自网关"))
d.node("wanted", 220, 136, 200, 108, "deploy", T("copies wanted", "想要的副本数"),
       T("⌈rate ÷ target⌉\nat least replicas\nat most max_replicas", "⌈速率 ÷ 目标⌉\n至少 replicas\n至多 max_replicas"))
d.node("cmp", 455, 120, 160, 140, "infra", T("wanted vs\nnow", "想要 vs\n现在"), shape="diamond")
d.node("up", 680, 20, 300, 80, "deploy", T("more: add them now", "更多：立即加上"), T("the timer stops", "计时器停止"))
d.node("keep", 680, 150, 300, 80, "env", T("same: keep", "相同：保持"), T("the timer stops", "计时器停止"))
d.node("down", 680, 280, 300, 84, "infra", T("fewer: the low-load timer", "更少：低负载计时器"),
       T("timer ≥ cooldown: remove ONE,\nrestart the timer · else keep", "计时 ≥ cooldown：删除一个，\n重新计时 · 否则保持"))
d.edge("rate", "wanted")
d.edge("wanted", "cmp")
d.edge("cmp", "up", "t", "l", via=[(535, None), (None, 60)], label=">", label_at=(560, 52))
d.edge("cmp", "keep", "r", "l", label="=", label_at=(648, 182))
d.edge("cmp", "down", "b", "l", via=[(535, None), (None, 322)], label="<", label_at=(560, 314))
d.note(20, 300, T("Adding late makes pages slow:", "加得太晚，页面会变慢："), italic=True)
d.note(20, 320, T("go up at once. Removing too early", "所以立即扩容。删得太早，"), italic=True)
d.note(20, 340, T("makes copies come and go: wait.", "副本会来来去去：所以要等。"), italic=True)


# =====================================================================================================================
# AUTOSCALE.md — a real run with --target 10: the ceiling, then down one by one
# =====================================================================================================================

d = diagram("autoscale-03-ceiling-run", 1000, 330,
            T("A real run with --target 10: up to the ceiling, then down one copy at a time",
              "--target 10 的真实运行：扩到上限，然后一次删一个副本"))
d.note(20, 34, T("time", "时间"), bold=True)
d.note(20, 88, T("requests/s", "每秒请求数"), bold=True)
d.note(20, 142, T("wanted", "想要"), bold=True)
d.note(20, 206, T("copies", "副本"), bold=True)
steps = [
    ("s1", "14:08:04", "0", T("0 → min 2", "0 → 至少 2"), "2", "env", T("keep 2", "保持 2")),
    ("s2", "14:08:14", "36.7", "3.67 → 4", "2 → 4", "deploy", T("scale up to 4", "扩容到 4")),
    ("s3", "14:08:44", "47.7", T("4.77 → 5 → max 4", "4.77 → 5 → 至多 4"), "4", "env", T("keep 4", "保持 4")),
    ("s4", "14:09:04", "10.3", T("1.03 → 2 → min 2", "1.03 → 2 → 至少 2"), "4", "infra", T("low 0 s of 30", "低负载 0/30 秒")),
    ("s5", "14:09:35", "0", T("min 2", "至少 2"), "4 → 3", "deploy", T("scale down to 3", "缩容到 3")),
    ("s6", "14:10:06", "0", T("min 2", "至少 2"), "3 → 2", "deploy", T("scale down to 2", "缩容到 2")),
]
x = 120
for nid, time_, rate, wanted, copies, kind, decision in steps:
    d.node(nid + "t", x, 16, 140, 32, "infra", time_)
    d.node(nid + "r", x, 70, 140, 32, "store", rate)
    d.node(nid + "w", x, 124, 140, 32, "person", wanted)
    d.node(nid, x, 176, 140, 64, kind, copies, decision)
    x += 146
for a, b in (("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s4", "s5"), ("s5", "s6")):
    d.edge(a, b)
d.note(20, 276, T("loadtest.py --workers 4 --seconds 50 · autoscale.py --target 10 --interval 10 --cooldown 30",
                  "loadtest.py --workers 4 --seconds 50 · autoscale.py --target 10 --interval 10 --cooldown 30"),
       italic=True)
d.note(20, 298, T("After each removal the 30-second wait starts again. 2297 requests, all answered 200.",
                  "每删除一个副本，30 秒的等待就重新开始。2297 个请求，全部得到 200 回应。"), italic=True)


if __name__ == "__main__":
    build.main()
