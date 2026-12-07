"""Draw the diagrams of docs/local/GATEWAY-APPLY(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/gateway_apply_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes gwa-*.svg and gwa-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# GATEWAY-APPLY.md — five steps, each with "nothing to do" or "do it"
# =====================================================================================================================

d = diagram("gwa-01-five-steps", 1000, 330, T("gateway:apply: five steps, each one does only what is missing",
                                              "gateway:apply：五个步骤，每一步只做缺少的事"))
steps = [
    ("s1", T("1 · network", "1 · 网络"), T("already there", "已经存在"), T("created", "创建")),
    ("s2", T("2 · certificate", "2 · 证书"), T("kept", "保留"), T("new certificate", "新证书")),
    ("s3", T("3 · configuration", "3 · 配置"), T("unchanged", "未改变"), T("replaced", "替换")),
    ("s4", T("4 · container", "4 · 容器"), T("nothing to reload", "无需重新加载"), T("reloaded / created", "重新加载 / 创建")),
    ("s5", T("5 · check", "5 · 检查"), T("like a visitor", "像访客一样"), None),
]
x = 20
for nid, label, same, new in steps:
    d.node(nid, x, 30, 180, 56, "deploy", label)
    d.node(nid + "a", x, 110, 180, 50, "env", same)
    if new:
        d.node(nid + "b", x, 176, 180, 50, "app", new)
    x += 196
for a, b in (("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s4", "s5")):
    d.edge(a, b)
d.node("nothing", 20, 256, 470, 56, "env", "Nothing changed.", T("the usual end of a run", "一次运行的通常结局"))
d.node("changed", 510, 256, 470, 56, "app", "Changed: configuration container",
       T("names what this run did", "列出这次运行做了什么"))
d.note(20, 104, T("green: nothing to do", "绿色：无事可做"), italic=True, size=11.5)
d.note(20, 244, T("blue: something was missing or old", "蓝色：缺少了或过时了"), italic=True, size=11.5)


# =====================================================================================================================
# GATEWAY-APPLY.md — the certificate: four questions
# =====================================================================================================================

d = diagram("gwa-02-certificate", 1000, 380, T("Step 2: four questions decide if the certificate is renewed",
                                               "第 2 步：四个问题决定是否更新证书"))
qs = [
    ("q1", T("is there a certificate?", "有证书吗？"), T("no → there is none yet", "没有 → there is none yet")),
    ("q2", T("same list of names?", "名字清单相同吗？"), T("no → the list of host names changed", "不同 → the list of host names changed")),
    ("q3", T("signed by this authority?", "由这个机构签发？"), T("no → not signed by this authority", "不是 → not signed by this authority")),
    ("q4", T("valid for 30 more days?", "还能用 30 天以上？"), T("no → expires in less than 30 days", "不能 → expires in less than 30 days")),
]
y = 20
for nid, q, why in qs:
    d.node(nid, 20, y, 300, 56, "infra", q)
    d.note(340, y + 46, why, italic=True)
    y += 76
for a, b in (("q1", "q2"), ("q2", "q3"), ("q3", "q4")):
    d.edge(a, b, "b", "t", label=T("yes", "是"), label_at=(190, d.nodes[a]["y"] + 68))
d.node("kept", 20, 324, 300, 48, "env", T("all yes: certificate: kept", "全部为是：certificate: kept"))
d.edge("q4", "kept", "b", "t", label=T("yes", "是"), label_at=(190, 316))
d.node("new", 680, 120, 300, 150, "app", T("any no: new certificate", "任何一个为否：新证书"),
       T("site key made in the job\nsigned by the lab's authority\nsite.pem + site.sans\nwritten on the volume",
         "站点密钥在作业中生成\n由实验环境的机构签发\nsite.pem + site.sans\n写到卷上"))
for nid in ("q1", "q2", "q3", "q4"):
    d.edge(nid, "new", ("r", 0.2), "l", via=[(640, None), (None, 195)], color="purple", dashed=True)


# =====================================================================================================================
# GATEWAY-APPLY.md — the container: reload or recreate
# =====================================================================================================================

d = diagram("gwa-03-reload-or-recreate", 1000, 340, T("Step 4: reload the gateway, or create it again",
                                                      "第 4 步：重新加载网关，还是重新创建它"))
d.node("now", 20, 20, 300, 80, "infra", T("what runs now", "现在运行的"), "true|haproxy:3.0-alpine|80 443 8404 2222")
d.node("want", 20, 130, 300, 80, "store", T("what the repo asks for", "仓库要求的"), "true|haproxy:3.0-alpine|80 443 8404 2222")
d.node("cmp", 380, 75, 160, 120, "deploy", T("the same?", "相同吗？"), shape="diamond")
d.edge("now", "cmp", "r", ("l", 0.5), via=[(350, None), (None, 135)])
d.edge("want", "cmp", "r", ("l", 0.5), via=[(350, None), (None, 135)])
d.node("hup", 600, 20, 380, 74, "env", T("same: reload (docker kill -s HUP)", "相同：重新加载（docker kill -s HUP）"),
       T("only if steps 1–3 changed something", "只有第 1–3 步改变了什么时"))
d.node("rm", 600, 176, 380, 74, "app", T("different: remove, then docker run", "不同：删除，然后 docker run"),
       T("-p 127.0.0.1:<port>:<port> for every port", "每个端口 -p 127.0.0.1:<端口>:<端口>"))
d.edge("cmp", "hup", "t", "l", via=[(None, 57)], label=T("yes", "是"), label_at=(480, 50))
d.edge("cmp", "rm", "b", "l", via=[(None, 213)], label=T("no", "否"), label_at=(480, 230))
d.note(20, 270, T("Job 260: the demo lab's ssh_port became 2223 → \"replacing app-gateway\", ports 80 443 8404 2223.",
                  "作业 260：demo 实验室的 ssh_port 变成 2223 → “replacing app-gateway”，端口 80 443 8404 2223。"),
       italic=True)
d.note(20, 292, T("A reload keeps open connections (a deployment's SSH session); a new container cuts them.",
                  "重新加载会保留已打开的连接（部署的 SSH 会话）；新容器会切断它们。"), italic=True)


if __name__ == "__main__":
    build.main()
