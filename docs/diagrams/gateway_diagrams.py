"""Draw the diagrams of docs/local/GATEWAY(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/gateway_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes gateway-*.svg and gateway-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# GATEWAY.md — four doors, one per port
# =====================================================================================================================

d = diagram("gateway-01-routes", 1000, 470, T("One gateway, four doors", "一个网关，四扇门"))
d.node("you", 20, 190, 130, 80, "person", T("you", "你"), T("browser · ssh", "浏览器 · ssh"))
d.lane(180, 16, 340, 440, T("app-gateway · HAProxy · 127.0.0.1", "app-gateway · HAProxy · 127.0.0.1"))
d.node("p80", 200, 56, 300, 64, "infra", ":80  frontend http", T("redirect to HTTPS (301)", "重定向到 HTTPS（301）"))
d.node("p443", 200, 140, 300, 110, "infra", ":443  frontend https",
       T("HTTPS ends here\nthe host name picks the site:\nstaging.localhost → staging\ndemo.localhost → lab-demo\nanything else → no-site",
         "HTTPS 在这里结束\n由主机名选择站点：\nstaging.localhost → staging\ndemo.localhost → lab-demo\n其他名字 → no-site"))
d.node("p2222", 200, 270, 300, 64, "infra", ":2222  listen ssh-demo", T("raw TCP, bytes only", "原始 TCP，只转发字节"))
d.node("p8404", 200, 354, 300, 64, "infra", ":8404  frontend stats", T("status page, read-only", "状态页，只读"))
d.lane(560, 16, 420, 440, T("NETWORK app-edge · nothing published", "网络 app-edge · 不发布任何端口"), align="right")
d.node("stg", 580, 120, 380, 54, "app", "app-staging-front:3000", T("staging's front · 1 copy: front1", "预发布环境的 front · 1 个副本：front1"))
# The lab runs two copies of its front: a second box peeks out behind the first.
d.node("lab2", 588, 194, 380, 54, "app", "", None)
d.node("lab", 580, 186, 380, 54, "app", "app-prod-demo-front:3000", T("the lab's front · 2 copies: front1, front2", "实验室的 front · 2 个副本：front1、front2"))
d.node("none", 580, 52, 380, 54, "danger", "no-site", T("404 \"No site is published under this name.\"", "404 “No site is published under this name.”"))
d.node("vm", 580, 270, 380, 64, "env", "app-demo-vm:22", T("the lab's server: SSH ends here", "实验室的服务器：SSH 在这里结束"))
for n in ("p80", "p443", "p2222", "p8404"):
    d.edge("you", n, "r", "l", via=[(165, None), (None, d.nodes[n]["y"] + d.nodes[n]["h"] / 2)])
d.edge("p443", "none", ("r", 0.2), "l", via=[(540, None), (None, 79)])
d.edge("p443", "stg", ("r", 0.45), "l", via=[(540, None), (None, 147)])
d.edge("p443", "lab", ("r", 0.7), "l", via=[(550, None), (None, 213)])
d.edge("p2222", "vm", color="green")
d.note(580, 370, T("The gateway finds each container by name, through", "网关通过 Docker 的 DNS，按名字找到每个容器，"), italic=True)
d.note(580, 390, T("Docker's DNS: a recreated container is found again.", "所以重新创建的容器也能再次被找到。"), italic=True)
d.note(580, 410, T("server-template front 8: up to 8 copies per site,", "server-template front 8：每个站点最多 8 个副本，"), italic=True)
d.note(580, 430, T("requests spread over them in turn.", "请求轮流分给它们。"), italic=True)


# =====================================================================================================================
# GATEWAY.md — the five steps of gateway:apply
# =====================================================================================================================

d = diagram("gateway-02-apply", 1000, 330, T("gateway:apply in five steps", "gateway:apply 的五个步骤"))
d.row(40, 150, 20, 22, [
    ("a1", 176, "infra", T("1  network", "1  网络"), T("app-edge exists?\nelse create it", "app-edge 存在吗？\n不存在就创建")),
    ("a2", 176, "store", T("2  certificate", "2  证书"),
     T("new only if: none,\nnames changed, other\nauthority, or < 30 days\nleft. Else: kept",
       "只在以下情况新建：\n还没有、名字变了、\n换了颁发机构、或剩余\n不到 30 天。否则保留")),
    ("a3", 176, "deploy", T("3  configuration", "3  配置"),
     T("render the file,\nhaproxy -c checks it;\nrefused → keep the\ncurrent one", "生成文件，\nhaproxy -c 检查它；\n被拒绝 → 保留\n当前的配置")),
    ("a4", 176, "infra", T("4  container", "4  容器"),
     T("same ports: reload\n(open SSH not cut)\nnew port: recreate", "端口不变：重新加载\n（不切断已有 SSH）\n新端口：重新创建")),
    ("a5", 176, "env", T("5  check", "5  检查"),
     T("HTTPS 404 by address\nHTTP → 301\nevery host: a route", "按地址访问 HTTPS → 404\nHTTP → 301\n每个主机名：都有路由")),
])
for a, b in (("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a4", "a5")):
    d.edge(a, b)
d.note(20, 230, T("A second run with nothing new prints \"certificate: kept\", \"configuration: unchanged\", \"Nothing changed.\"",
                  "没有任何新内容时再运行一次，会打印 “certificate: kept”、“configuration: unchanged”、“Nothing changed.”"),
       italic=True)
d.note(20, 252, T("Nothing is ever typed on the gateway: the repo is the only source of its configuration.",
                  "从不在网关上手动输入任何东西：仓库是它配置的唯一来源。"), italic=True)


# =====================================================================================================================
# GATEWAY.md — who trusts whom: the certificate
# =====================================================================================================================

d = diagram("gateway-03-certificate", 1000, 330, T("HTTPS in the lab: who signs, who checks", "实验环境中的 HTTPS：谁签发，谁检查"))
d.node("ca", 20, 60, 230, 110, "store", T("the lab's authority", "实验环境的颁发机构"),
       T("CN=App Lab local CA\nsecrets/gateway_ca.crt\nits key: a protected\nCI/CD variable", "CN=App Lab local CA\nsecrets/gateway_ca.crt\n它的私钥：一个受保护的\nCI/CD 变量"))
d.node("site", 290, 60, 260, 110, "infra", T("the site certificate", "站点证书"),
       T("staging.localhost\ndemo.localhost\nlocalhost · 127.0.0.1\n1 year · on the gateway only", "staging.localhost\ndemo.localhost\nlocalhost · 127.0.0.1\n1 年 · 只放在网关上"))
d.node("browser", 590, 60, 190, 110, "person", T("your browser", "你的浏览器"),
       T("is the signer\nin my list?", "签发者在我的\n信任列表里吗？"), shape="box")
d.node("yes", 820, 40, 160, 64, "env", T("yes: padlock", "是：显示锁"), T("after certutil", "执行 certutil 之后"))
d.node("no", 820, 126, 160, 64, "danger", T("no: warning", "否：警告"), T("Advanced › Continue", "高级 › 继续"))
d.edge("ca", "site", label=T("signs", "签发"))
d.edge("site", "browser", label=T("shown", "出示"))
d.edge("browser", "yes", ("r", 0.25), "l", color="green")
d.edge("browser", "no", ("r", 0.75), "l", color="red")
d.note(20, 220, T("The authority's key only signs, in the job gateway:apply. The site's own key is made there and goes to the gateway only.",
                  "颁发机构的私钥只在作业 gateway:apply 中用于签名。站点自己的私钥在那里生成，只交给网关。"), italic=True)
d.note(20, 242, T("Behind the gateway, the sites speak plain HTTP on the private network app-edge.",
                  "在网关后面，各个站点在私有网络 app-edge 上使用普通 HTTP。"), italic=True)


if __name__ == "__main__":
    build.main()
