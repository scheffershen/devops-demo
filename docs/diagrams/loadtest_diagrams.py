"""Draw the diagrams of docs/local/LOADTEST(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/loadtest_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes loadtest-*.svg and loadtest-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# LOADTEST.md — what loadtest.py does
# =====================================================================================================================

d = diagram("loadtest-01-how", 1000, 400, T("loadtest.py: workers, one connection each, and a tally",
                                            "loadtest.py：多个 worker，每个一条连接，再加一张计数表"))
d.lane(16, 16, 300, 368, T("loadtest.py on your PC", "你电脑上的 loadtest.py"))
d.node("w1", 36, 56, 120, 46, "person", "worker 1")
d.node("w2", 36, 116, 120, 46, "person", "worker 2")
d.node("wn", 36, 176, 120, 46, "person", "worker …", "--workers N")
d.node("tally", 36, 250, 260, 70, "store", T("the tally", "计数表"),
       T("200: 1411 · 404: … · errors", "200: 1411 · 404: … · 错误"))
d.node("print", 180, 116, 116, 106, "infra", T("printer", "打印"), T("every 10 s:\nrequests/s", "每 10 秒：\n每秒请求数"))
d.node("gw", 380, 110, 170, 112, "infra", "app-gateway", T("HTTPS 127.0.0.1:443\nname: demo.localhost", "HTTPS 127.0.0.1:443\n名字：demo.localhost"))
d.node("front", 600, 70, 160, 64, "app", T("fronts", "front 副本"), "/health · /documents")
d.node("back", 600, 200, 160, 64, "app", T("backs", "back 副本"), "/api/v1/documents")
d.node("db", 820, 200, 160, 64, "store", "applab-mysql", "app_demo")
for w in ("w1", "w2", "wn"):
    d.edge(w, "gw", "r", "l", via=[(340, None), (None, 166)], step=1)
d.edge("gw", "front", ("r", 0.3), "l", via=[(575, None), (None, 102)], label="HTTP", label_at=(565, 128), step=2)
d.edge("front", "back", "b", "t", label=T("only /documents", "只有 /documents"), label_at=(735, 172), step=3)
d.edge("back", "db", color="green", step=4)
d.edge("wn", "tally", "b", ("t", 0.3), via=[(None, 236)], step=5)
d.edge("tally", "print", ("t", 0.85), "b", dashed=True, step=6)
d.note(380, 296, T("Each worker sends a request, waits for the answer, adds the status to the tally,",
                   "每个 worker 发出一个请求，等待回答，把状态记进计数表，"), italic=True)
d.note(380, 316, T("and sends the next one on the same connection, until --seconds is over.",
                   "然后用同一条连接发下一个，直到 --seconds 结束。"), italic=True)
d.note(380, 346, T("It checks the certificate with secrets/gateway_ca.crt.", "它用 secrets/gateway_ca.crt 检查证书。"),
       italic=True)
d.note(380, 366, T("It writes nothing: /documents only reads.", "它不写入任何东西：/documents 只读取。"), italic=True)


# =====================================================================================================================
# LOADTEST.md — where the time goes: /health against /documents
# =====================================================================================================================

d = diagram("loadtest-02-where-time-goes", 1000, 300,
            T("Where the time goes: the same gateway and fronts, two pages", "时间花在哪里：同样的网关和 front，两个页面"))
d.node("h_gw", 20, 30, 150, 56, "infra", "app-gateway")
d.node("h_f", 200, 30, 170, 56, "app", "front", T("answers by itself", "自己回答"))
d.node("h_res", 650, 22, 330, 72, "env", T("/health: 300 to 520 requests/s", "/health：每秒 300 到 520 个请求"),
       T("2 to 5 ms per request", "每个请求 2 到 5 毫秒"))
d.edge("h_gw", "h_f")
d.edge("h_f", "h_res", label=T("1 worker → 10 workers", "1 个 → 10 个 worker"), label_at=(510, 50))
d.node("d_gw", 20, 150, 150, 56, "infra", "app-gateway")
d.node("d_f", 200, 150, 170, 56, "app", "front", T("asks the back", "询问 back"))
d.node("d_b", 400, 150, 100, 56, "app", "back")
d.node("d_db", 530, 150, 100, 56, "store", "MySQL")
d.node("d_res", 650, 142, 330, 72, "danger", T("/documents: about 47 requests/s", "/documents：每秒约 47 个请求"),
       T("same with 1, 4 or 10 workers", "1、4 或 10 个 worker 都一样"))
d.edge("d_gw", "d_f")
d.edge("d_f", "d_b")
d.edge("d_b", "d_db", color="green")
d.edge("d_db", "d_res")
d.note(20, 250, T("The gateway and the fronts can do ten times more. The limit is behind the front, and every copy",
                  "网关和 front 能处理十倍的量。限制在 front 后面，而且负载期间每个副本"), italic=True)
d.note(20, 272, T("uses little CPU during the load: the chain spends its time waiting, not computing.",
                  "只用很少的 CPU：这条链把时间花在等待上，而不是计算上。"), italic=True)


# =====================================================================================================================
# LOADTEST.md — more workers: same rate, longer waits
# =====================================================================================================================

d = diagram("loadtest-03-queue", 1000, 330, T("More workers on /documents: the same rate, a longer wait",
                                              "给 /documents 更多 worker：速率不变，等待更长"))
d.note(20, 40, T("workers", "worker 数"), bold=True)
d.note(20, 104, T("requests/s", "每秒请求数"), bold=True)
d.note(20, 168, T("time per request", "每个请求的时间"), bold=True)
rows = [
    ("q1", "1", "47", T("≈ 21 ms", "≈ 21 毫秒"), "env"),
    ("q4", "4", "48", T("≈ 83 ms", "≈ 83 毫秒"), "infra"),
    ("q10", "10", "47", T("≈ 210 ms", "≈ 210 毫秒"), "danger"),
]
x = 180
for nid, workers, rate, per, kind in rows:
    d.node(nid + "w", x, 16, 220, 40, "person", workers)
    d.node(nid + "r", x, 80, 220, 40, "store", rate)
    d.node(nid, x, 144, 220, 40, kind, per)
    x += 260
for a, b in (("q1", "q4"), ("q4", "q10")):
    d.edge(a, b)
d.node("law", 180, 222, 740, 56, "deploy", T("requests waiting at once = requests/s × time per request",
                                             "同时在等的请求数 = 每秒请求数 × 每个请求的时间"),
       T("10 workers = 47/s × 0.21 s   (the gateway measured 192 ms on average)",
         "10 个 worker = 47/秒 × 0.21 秒（网关测得平均 192 毫秒）"))
d.note(20, 310, T("A worker always has one request waiting, so more workers only make the queue longer.",
                  "每个 worker 总有一个请求在等，所以更多 worker 只会让队伍更长。"), italic=True)


if __name__ == "__main__":
    build.main()
