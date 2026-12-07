"""Draw the diagrams of docs/local/VALIDATE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/validate_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes validate-*.svg and validate-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# VALIDATE.md — the six checks, in order
# =====================================================================================================================

d = diagram("validate-01-six-checks", 1000, 375,
            T("validate.sh: six checks, in order, without touching a server",
              "validate.sh：六项检查，按顺序进行，不碰任何服务器"))
checks = [
    ("c1", T("1 · staging.yml", "1 · staging.yml"), T("two pinned tags", "两个固定的标签")),
    ("c2", T("2 · releases", "2 · releases"), T("every file's tags", "每个文件的标签")),
    ("c3", T("3 · clients", "3 · clients"), T("each lab's file", "每个实验室的文件")),
    ("c4", T("4 · no latest", "4 · 没有 latest"), T("in compose/", "在 compose/ 中")),
    ("c5", T("5 · compose", "5 · compose"), "config -q"),
    ("c6", T("6 · gateway", "6 · 网关"), "haproxy -c"),
]
x = 20
for nid, label, sub in checks:
    d.node(nid, x, 40, 150, 70, "deploy" if nid != "c6" else "infra", label, sub)
    x += 162
for a, b in (("c1", "c2"), ("c2", "c3"), ("c3", "c4"), ("c4", "c5"), ("c5", "c6")):
    d.edge(a, b)
d.node("count", 20, 170, 470, 70, "store", T("every ERROR line adds 1 to a counter", "每一行 ERROR 都让计数器加 1"),
       T("the script goes on: you see every mistake at once", "脚本继续运行：你一次看到所有错误"))
d.node("gate", 520, 170, 290, 70, "infra", T("check 6 runs only if", "第 6 项只在以下情况运行"),
       T("the counter is still 0", "计数器仍为 0"))
d.edge("count", "gate")
d.edge("gate", "c6", "t", ("b", 0.3), via=[(None, 140), (875, None)], dashed=True)
d.node("ok", 840, 170, 140, 70, "env", T("0 errors", "0 个错误"), T("exit 0: green", "exit 0：绿色"))
d.node("ko", 840, 260, 140, 70, "danger", T("N error(s)", "N 个错误"), T("exit 1: red", "exit 1：红色"))
d.edge("c6", "ok", ("b", 0.8), ("t", 0.785))
d.edge("count", "ko", "b", "l", via=[(None, 295)], color="red")
d.note(20, 330, T("No secret, no server, no deployment: only files of the repo, Docker and openssl.",
                  "不需要秘密、服务器或部署：只需要仓库中的文件、Docker 和 openssl。"), italic=True)
d.note(20, 352, T("About 5 seconds. The same script runs on your PC and in the job validate.",
                  "大约 5 秒。同一个脚本在你的电脑上和 validate 作业中运行。"), italic=True)


# =====================================================================================================================
# VALIDATE.md — where it runs
# =====================================================================================================================

d = diagram("validate-02-where-it-runs", 1000, 330, T("Where validate.sh runs", "validate.sh 在哪里运行"))
d.node("you", 20, 40, 170, 70, "person", T("you", "你"), T("edit a file", "修改一个文件"))
d.node("pc", 250, 20, 320, 74, "infra", T("your PC: docker run …", "你的电脑：docker run …"),
       T("docker:29.9.3-cli + openssl", "docker:29.9.3-cli + openssl"))
d.node("branch", 250, 130, 320, 74, "deploy", T("push a branch / merge request", "推送分支 / 合并请求"),
       T("pipeline = validate only", "流水线 = 只有 validate"))
d.node("main", 250, 236, 320, 74, "deploy", T("push on main", "推送到 main"),
       T("validate, then the deployment", "先 validate，然后部署"))
d.node("fast", 640, 20, 340, 74, "env", T("an answer in 5 seconds", "5 秒内得到答案"), T("before any commit", "在任何提交之前"))
d.node("mr", 640, 130, 340, 74, "app", T("a red or green mark", "一个红色或绿色的标记"),
       T("on the merge request", "在合并请求上"))
d.node("dep", 640, 236, 340, 74, "app", T("red: prepare … never start", "红色：prepare … 都不会开始"),
       T("nothing reaches a server", "没有任何东西到达服务器"))
d.edge("you", "pc", "r", "l", via=[(220, None), (None, 57)])
d.edge("you", "branch", "r", "l", via=[(220, None), (None, 167)])
d.edge("you", "main", "r", "l", via=[(220, None), (None, 273)])
d.edge("pc", "fast")
d.edge("branch", "mr")
d.edge("main", "dep")


# =====================================================================================================================
# VALIDATE.md — what is already used
# =====================================================================================================================

d = diagram("validate-03-already-used", 1000, 330,
            T("Three lists of what is already taken: a lab may not reuse a value",
              "三张“已被占用”的清单：实验室不能重复使用其中的值"))
d.node("h0", 20, 20, 300, 96, "store", T("host names", "主机名"), "staging.localhost")
d.node("p0", 350, 20, 300, 96, "store", T("gateway ports", "网关端口"), "80 · 443 · 8404")
d.node("b0", 680, 20, 300, 96, "store", T("buckets", "存储桶"), "app-staging-media")
d.node("demo", 20, 160, 960, 64, "env", T("lab demo: checked, then added to the lists",
                                          "demo 实验室：先检查，再加入清单"),
       "demo.localhost · 2222 · app-demo-media")
d.node("demo2", 20, 252, 960, 64, "danger", T("lab demo2, copied from demo: three ERROR lines",
                                              "从 demo 复制来的 demo2 实验室：三行 ERROR"),
       "demo.localhost · 2222 · app-demo-media  →  already used")
for n in ("h0", "p0", "b0"):
    d.edge(n, "demo", "b", ("t", {"h0": 0.15625, "p0": 0.5, "b0": 0.84375}[n]))
d.edge("demo", "demo2", "b", "t", color="red")


if __name__ == "__main__":
    build.main()
