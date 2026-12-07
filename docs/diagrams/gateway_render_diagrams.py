"""Draw the diagrams of docs/local/GATEWAY-RENDER(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/gateway_render_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes gwr-*.svg and gwr-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# GATEWAY-RENDER.md — inputs, the script, the file, and who uses it
# =====================================================================================================================

d = diagram("gwr-01-inputs-output", 1000, 380,
            T("gateway-render.sh: files in, one configuration out", "gateway-render.sh：读入文件，写出一份配置"))
d.lane(16, 16, 250, 340, T("what it reads", "它读取什么"))
d.node("lib", 30, 56, 222, 84, "store", "scripts/lib.sh", "GATEWAY_SLOTS=8\nGATEWAY_STATS_PORT=8404")
d.node("stg", 30, 156, 222, 64, "store", "STAGING_HOST", "staging.localhost")
d.node("labs", 30, 236, 222, 100, "store", "clients/*/instance.yml", T("host: demo.localhost\nssh_port: 2222\n(one per lab)",
                                                                       "host: demo.localhost\nssh_port: 2222\n（每个实验室一个）"))
d.node("script", 310, 136, 200, 110, "deploy", "gateway-render.sh",
       T("fixed text\n+ variables\n+ 3 loops over labs", "固定文本\n+ 变量\n+ 3 个实验室循环"))
d.node("cfg", 560, 146, 160, 90, "infra", "haproxy.cfg", T("91 lines\nprinted", "91 行\n打印出来"))
d.node("val", 780, 40, 200, 74, "deploy", "validate", T("haproxy -c: accepted?", "haproxy -c：接受吗？"))
d.node("apply", 780, 154, 200, 74, "deploy", "gateway:apply", T("changed? check, reload", "变了吗？检查，重新加载"))
d.node("gw", 780, 268, 200, 74, "env", "app-gateway", "/usr/local/etc/haproxy")
for n in ("lib", "stg", "labs"):
    d.edge(n, "script", "r", "l", via=[(282, None), (None, 191)])
d.edge("script", "cfg")
d.edge("cfg", "val", "r", "l", via=[(750, None), (None, 77)])
d.edge("cfg", "apply", "r", "l", via=[(750, None), (None, 191)])
d.edge("apply", "gw", "b", "t", color="purple")
d.note(310, 300, T("Same files in = same text out.", "输入的文件相同 = 输出的文本相同。"), italic=True)
d.note(310, 322, T("Nobody edits the file on the gateway.", "没有人在网关上编辑这个文件。"), italic=True)


# =====================================================================================================================
# GATEWAY-RENDER.md — the file, piece by piece, coloured by where each piece comes from
# =====================================================================================================================

d = diagram("gwr-02-pieces", 1000, 470, T("The 91 lines, piece by piece: where each one comes from",
                                          "91 行，一块一块地看：每一块从哪里来"))
pieces = [
    ("p1", "global · defaults · resolvers docker", T("fixed text", "固定文本"), "infra"),
    ("p2", "frontend http", T("fixed text", "固定文本"), "infra"),
    ("p3", "frontend https", T("$GATEWAY_CONF · $STAGING_HOST", "$GATEWAY_CONF · $STAGING_HOST"), "app"),
    ("p4", "    use_backend lab-<lab> if { … <host> }", T("loop 1: one line per lab", "循环 1：每个实验室一行"), "deploy"),
    ("p5", "backend no-site", T("fixed text", "固定文本"), "infra"),
    ("p6", "backend staging", "$GATEWAY_SLOTS", "app"),
    ("p7", "backend lab-<lab>", T("loop 2: one section per lab", "循环 2：每个实验室一节"), "deploy"),
    ("p8", "listen ssh-<lab>   bind :<ssh_port>", T("loop 3: one section per lab", "循环 3：每个实验室一节"), "deploy"),
    ("p9", "frontend stats", "$GATEWAY_STATS_PORT", "app"),
]
y = 16
for nid, label, sub, kind in pieces:
    d.node(nid, 20, y, 500, 40, kind, label)
    d.note(540, y + 25, sub, italic=True)
    y += 48
d.node("k1", 840, 40, 140, 44, "infra", T("fixed text", "固定文本"))
d.node("k2", 840, 100, 140, 44, "app", T("+ a variable", "+ 一个变量"))
d.node("k3", 840, 160, 140, 44, "deploy", T("a loop over labs", "实验室循环"))


# =====================================================================================================================
# GATEWAY-RENDER.md — adding a lab
# =====================================================================================================================

d = diagram("gwr-03-add-a-lab", 1000, 300, T("A new folder clients/acme/: three pieces appear, nothing else changes",
                                             "新文件夹 clients/acme/：出现三块，其他什么都不变"))
d.node("folder", 20, 100, 200, 90, "person", "clients/acme/", "host: acme.localhost\nssh_port: 2223")
d.node("a1", 300, 20, 400, 56, "deploy", "+ use_backend lab-acme if { … acme.localhost }", T("+1 line", "+1 行"))
d.node("a2", 300, 104, 400, 64, "deploy", "+ backend lab-acme", T("+7 lines: app-prod-acme-front:3000", "+7 行：app-prod-acme-front:3000"))
d.node("a3", 300, 196, 400, 64, "deploy", "+ listen ssh-acme", T("+8 lines: bind :2223 → app-acme-vm:22", "+8 行：bind :2223 → app-acme-vm:22"))
for n in ("a1", "a2", "a3"):
    d.edge("folder", n, "r", "l", via=[(260, None), (None, d.nodes[n]["y"] + d.nodes[n]["h"] / 2)])
d.node("total", 760, 104, 220, 64, "infra", T("91 → 107 lines", "91 → 107 行"), T("labs in alphabetical order", "实验室按字母顺序"))
d.edge("a2", "total")


if __name__ == "__main__":
    build.main()
