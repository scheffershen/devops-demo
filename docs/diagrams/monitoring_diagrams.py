"""Draw the diagrams of docs/cloud/MONITORING(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/monitoring_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes mon-*.svg and mon-*.zh.svg next to this
script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# Step 2 — the six tools of the playground, and what flows between them
# =====================================================================================================================

d = diagram("mon-01-stack", 1000, 470, T("The six tools: who reads what, who keeps what, who shows it",
                                         "六个工具：谁读取什么，谁保存什么，谁把它展示出来"))
d.node("web", 20, 40, 200, 64, "env", T("the site", "网站"), "web:8080")
d.node("ctr", 20, 180, 200, 64, "env", T("the containers", "容器"), T("what they print", "它们打印的内容"))
d.node("mach", 20, 320, 200, 64, "env", T("the machine", "机器"), T("CPU · memory · disk", "CPU · 内存 · 磁盘"))
d.node("bb", 280, 40, 190, 64, "infra", "Blackbox", T("visits a site", "访问一个网站"))
d.node("alloy", 280, 180, 190, 64, "app", "Alloy", T("the agent", "代理"))
d.node("prom", 530, 40, 200, 64, "store", "Prometheus", T("numbers · rules", "数字 · 规则"))
d.node("loki", 530, 320, 200, 64, "store", "Loki", T("logs", "日志"))
d.node("am", 790, 40, 190, 64, "danger", "Alertmanager", T("groups · silences", "分组 · 静默"))
d.node("graf", 790, 250, 190, 64, "app", "Grafana", T("the page you open", "你打开的页面"))
d.node("you", 790, 380, 190, 50, "person", T("you", "你"), T("a browser", "浏览器"))
d.edge("prom", "bb", "l", "r", label=T("probe", "探测"), label_at=(500, 62), step=1)
d.edge("bb", "web", "l", "r", label=T("visit", "访问"), label_at=(250, 62), step=2)
d.edge("ctr", "alloy", step=1)
d.edge("mach", "alloy", "r", ("l", 0.75), via=[(250, None), (None, 228)], step=1)
d.edge("alloy", "prom", ("t", 0.7), ("b", 0.25), via=[(None, 150), (580, None)], color="green",
       label=T("numbers", "数字"), label_at=(500, 140), step=2)
d.edge("alloy", "loki", ("b", 0.7), "l", via=[(None, 352)], color="green", label=T("logs", "日志"),
       label_at=(470, 340), step=2)
d.edge("prom", "am", label=T("alerts", "告警"), label_at=(760, 62), color="red", step=3)
d.edge("prom", "graf", ("r", 0.75), ("l", 0.25), via=[(750, None), (None, 266)], dashed=True, step=4)
d.edge("loki", "graf", "r", ("l", 0.75), via=[(770, None), (None, 298)], dashed=True, step=4)
d.edge("am", "graf", "b", "t", dashed=True, step=4)
d.edge("you", "graf", "t", "b", step=5)
d.note(20, 455, T("Green: numbers and logs pushed by the agent. Red: alerts. Dashed: Grafana reads; it keeps nothing itself.",
                  "绿色：代理推送的数字和日志。红色：告警。虚线：Grafana 读取；它自己什么都不保存。"), italic=True)


# =====================================================================================================================
# Step 4 — pull and push
# =====================================================================================================================

d = diagram("mon-02-pull-push", 1000, 330, T("Two ways for a number to reach Prometheus: it pulls, or an agent pushes",
                                             "数字到达 Prometheus 的两种方式：它去拉，或者代理来推"))
d.lane(16, 14, 468, 270, T("PULL  ·  SCRAPE", "拉 · 抓取（SCRAPE）"))
d.lane(516, 14, 468, 270, T("PUSH  ·  REMOTE WRITE", "推 · 远程写入（REMOTE WRITE）"))
d.node("p1", 40, 70, 150, 64, "store", "Prometheus", T("every 15 s", "每 15 秒"))
d.node("t1", 310, 70, 150, 64, "env", T("a target", "一个目标"), "…/metrics")
d.edge("p1", "t1", ("r", 0.3), ("l", 0.3), label="GET /metrics", label_at=(250, 76), step=1)
d.edge("t1", "p1", ("l", 0.7), ("r", 0.7), color="green", dashed=True, label=T("text", "文本"),
       label_at=(250, 140), step=2)
d.node("a2", 540, 70, 150, 64, "app", "Alloy", T("every 15 s", "每 15 秒"))
d.node("p2", 810, 70, 150, 64, "store", "Prometheus", "/api/v1/write")
d.edge("a2", "p2", label="POST", label_at=(750, 92), color="green", step=1)
d.note(40, 180, T("Prometheus decides when, and must reach the target.", "Prometheus 决定何时抓，而且必须能连到目标。"))
d.note(40, 204, T("A target that does not answer: up = 0.", "目标没有应答：up = 0。"))
d.note(40, 240, T("Here: Prometheus itself, Blackbox.", "这里：Prometheus 自己、Blackbox。"), italic=True)
d.note(540, 180, T("The agent decides when; nothing reaches into the machine.", "代理决定何时发；没有人需要连进这台机器。"))
d.note(540, 204, T("A machine that is off sends nothing: no up = 0.", "关机的机器什么都不发：没有 up = 0。"))
d.note(540, 240, T("Here: Alloy. In the lab: the agent of every VM.", "这里：Alloy。实验环境中：每台虚拟机的代理。"),
       italic=True)
d.note(20, 314, T("Either way the number lands in the same place, with the same name and labels.",
                  "不管哪种方式，数字都落在同一个地方，名字和标签都一样。"), italic=True)


# =====================================================================================================================
# Step 7 — a probe
# =====================================================================================================================

d = diagram("mon-03-probe", 1000, 330, T("A probe: Prometheus asks Blackbox to visit a site, as a visitor would",
                                         "一次探测：Prometheus 请 Blackbox 像访客一样去访问网站"))
d.node("prom", 20, 70, 200, 64, "store", "Prometheus", T("job sites, every 15 s", "job sites，每 15 秒"))
d.node("bb", 360, 70, 200, 64, "infra", "Blackbox", T("module http_2xx", "模块 http_2xx"))
d.node("web", 700, 40, 280, 64, "env", "http://web:8080", T("answers 200: success 1", "应答 200：success 1"))
d.node("bad", 700, 170, 280, 64, "danger", "http://nothing-here:8080", T("no such name: success 0", "没有这个名字：success 0"))
d.edge("prom", "bb", ("r", 0.3), ("l", 0.3), label="/probe?target=…", label_at=(290, 80), step=1)
d.edge("bb", "web", ("r", 0.3), ("l", 0.5), via=[(630, None), (None, 72)], label="GET /", label_at=(660, 62), step=2)
d.edge("bb", "bad", ("r", 0.7), ("l", 0.5), via=[(630, None), (None, 202)], color="red", dashed=True, step=2)
d.edge("bb", "prom", ("l", 0.7), ("r", 0.7), color="green", dashed=True, label="probe_success",
       label_at=(290, 140), step=3)
d.note(20, 270, T("Blackbox keeps nothing: it answers Prometheus with numbers about the visit it just made.",
                  "Blackbox 什么都不保存：它把刚才那次访问的数字回答给 Prometheus。"))
d.note(20, 300, T("The label instance keeps the site's address, so each site has its own line.",
                  "标签 instance 保存网站的地址，所以每个网站有自己的一条线。"), italic=True)


# =====================================================================================================================
# Step 9 — the life of an alert
# =====================================================================================================================

d = diagram("mon-04-alert-life", 1000, 330, T("The life of an alert, from a rule to a message",
                                              "一条告警的一生：从一条规则到一条消息"))
d.row(50, 72, 20, 30, [
    ("ina", 170, "skip", "inactive", T("expr is false", "expr 为假")),
    ("pen", 170, "person", "pending", T("true, for < 1m", "为真，不到 1m")),
    ("fir", 170, "danger", "firing", T("true for 1m", "持续为真 1m")),
    ("am", 170, "infra", "Alertmanager", T("group · wait\nsilence", "分组 · 等待\n静默")),
    ("rcv", 170, "app", "receiver", T("e-mail, chat…\nhere: nobody", "邮件、聊天…\n这里：nobody")),
])
d.edge("ina", "pen", step=1)
d.edge("pen", "fir", step=2)
d.edge("fir", "am", color="red", step=3)
d.edge("am", "rcv", color="red", step=4)
d.edge("fir", "ina", ("b", 0.5), ("b", 0.5), via=[(None, 180), (105, None)], color="green", dashed=True,
       label=T("expr false again: resolved", "expr 又变为假：已解决"), label_at=(305, 200), step=5)
d.edge("pen", "ina", ("b", 0.3), ("b", 0.7), via=[(None, 150), (139, None)], dashed=True, step=5)
d.note(20, 250, T("Prometheus checks each rule every 15 s. A rule true for less than its for: never fires: one bad",
                  "Prometheus 每 15 秒检查一次每条规则。为真的时间不到 for: 的规则永远不会触发："))
d.note(20, 272, T("second does not wake anyone.", "一秒钟的异常不会把人叫醒。"))
d.note(20, 310, T("A silence, in Alertmanager, mutes the alerts it matches; Prometheus still sees them firing.",
                  "静默（在 Alertmanager 中）让匹配的告警不再通知；Prometheus 仍然看到它们在触发。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 7 — Alloy's two pipes
# =====================================================================================================================

d = diagram("mon-05-alloy-pipes", 1000, 330, T("Alloy's file, read as two pipes: read, label, push",
                                               "把 Alloy 的文件读成两条管道：读取、打标签、推送"))
d.lane(16, 24, 968, 106, T("NUMBERS", "数字"))
d.lane(16, 164, 968, 106, T("LOGS", "日志"))
d.node("exp", 20, 54, 170, 64, "app", "exporter.unix", T("CPU · memory · disk", "CPU · 内存 · 磁盘"))
d.node("scr", 215, 54, 170, 64, "app", "scrape", T("every 15 s", "每 15 秒"))
d.node("rw", 410, 54, 170, 64, "app", "remote_write", "+ host=my-pc")
d.node("prom", 800, 54, 170, 64, "store", "Prometheus", "/api/v1/write")
d.node("dd", 20, 194, 170, 64, "app", "discovery.docker", T("this project only", "只要本项目"))
d.node("dr", 215, 194, 170, 64, "app", "discovery.relabel", T("/name → container", "/name → container"))
d.node("lsd", 410, 194, 170, 64, "app", "source.docker", T("reads the logs", "读取日志"))
d.node("lw", 605, 194, 170, 64, "app", "loki.write", "+ host=my-pc")
d.node("loki", 800, 194, 170, 64, "store", "Loki", "/loki/api/v1/push")
d.edge("exp", "scr", step=1)
d.edge("scr", "rw", label="forward_to", label_at=(397, 46), step=2)
d.edge("rw", "prom", color="green", label=T("push", "推送"), label_at=(690, 76), step=3)
d.edge("dd", "dr", label="targets", label_at=(202, 186), step=1)
d.edge("dr", "lsd", label="output", label_at=(397, 186), step=2)
d.edge("lsd", "lw", label="forward_to", label_at=(592, 186), step=3)
d.edge("lw", "loki", color="green", label=T("push", "推送"), label_at=(787, 186), step=4)
d.note(20, 300, T("Each block is a component with a type and a name; it hands its output to the next one by forward_to or by name.",
                  "每个块是一个带类型和名字的组件；它用 forward_to 或者引用名字，把输出交给下一个。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 8 — a LogQL query
# =====================================================================================================================

d = diagram("mon-06-logql", 1000, 300, T("A LogQL query: labels choose the streams, then the text is filtered",
                                         "一个 LogQL 查询：先用标签挑出流，再过滤文字"))
d.node("all", 20, 70, 190, 72, "store", T("all the streams", "所有的流"), T("one per set of labels", "每组标签一个"))
d.node("sel", 260, 70, 210, 72, "app", T("selector", "选择器"), '{container="…web-1"}')
d.node("flt", 520, 70, 190, 72, "app", T("line filter", "行过滤"), '|= "error"')
d.node("lines", 760, 40, 220, 64, "env", T("lines", "日志行"), T("Explore · Logs panel", "Explore · Logs 面板"))
d.node("num", 760, 150, 220, 64, "env", T("a number", "一个数字"), "count_over_time(…[5m])")
d.edge("all", "sel", label=T("index", "索引"), label_at=(235, 62), step=1)
d.edge("sel", "flt", label=T("text", "文字"), label_at=(495, 62), step=2)
d.edge("flt", "lines", ("r", 0.3), "l", via=[(735, None), (None, 72)], color="green", step=3)
d.edge("flt", "num", ("r", 0.7), "l", via=[(735, None), (None, 182)], color="green", dashed=True, step=3)
d.note(20, 250, T("The selector uses the index: fast. The filter reads the text of only the streams chosen.",
                  "选择器用的是索引：很快。过滤只读被选中的那些流的文字。"))
d.note(20, 280, T("So a query always starts with {…}, and labels keep few values.", "所以查询总是以 {…} 开头，标签的取值要少。"),
       italic=True)


# =====================================================================================================================
# Cheatsheet, section 12 — the playground and the lab
# =====================================================================================================================

d = diagram("mon-07-lab", 1000, 380, T("The same six tools: on your PC, and in the lab",
                                       "同样的六个工具：在你的电脑上，和在实验环境里"))
d.lane(16, 30, 380, 300, T("YOUR PC  ·  monitoring-101", "你的电脑 · monitoring-101"))
d.lane(416, 30, 568, 300, T("THE LAB, ON vSPHERE", "实验环境，在 vSphere 上"))
d.node("web", 40, 70, 150, 56, "env", "web", "web:8080")
d.node("alloy", 40, 230, 150, 56, "app", "Alloy", "host=my-pc")
d.node("tools", 225, 140, 150, 72, "store", T("the six tools", "六个工具"), "127.0.0.1")
d.edge("tools", "web", ("t", 0.5), "r", via=[(None, 98)], dashed=True, label=T("probe", "探测"), label_at=(320, 90), step=1)
d.edge("alloy", "tools", "r", ("b", 0.5), via=[(300, None)], color="green", label=T("push", "推送"), label_at=(250, 250), step=2)
d.node("vm1", 440, 60, 170, 56, "env", "app-staging", "+ Alloy")
d.node("vm2", 440, 148, 170, 56, "env", "app-demo", "+ Alloy")
d.node("vm3", 440, 236, 170, 56, "env", T("each lab", "每个实验"), "+ Alloy")
d.node("applab", 660, 140, 150, 72, "store", "applab", T("the six tools", "六个工具"))
d.node("gw", 845, 140, 130, 72, "infra", "pfSense", T("gateway", "网关"))
d.node("you", 845, 260, 130, 56, "person", T("you", "你"), "HTTPS")
d.edge("vm1", "applab", "r", ("l", 0.25), via=[(635, None), (None, 158)], color="green", step=2)
d.edge("vm2", "applab", "r", "l", color="green", label=T("push", "推送"), label_at=(635, 168), step=2)
d.edge("vm3", "applab", "r", ("l", 0.75), via=[(635, None), (None, 194)], color="green", step=2)
d.edge("you", "gw", "t", "b", step=3)
d.edge("gw", "applab", "l", "r", step=4)
d.note(20, 360, T("Same tools, same versions. In the lab, one Alloy per VM pushes over the private network; Grafana is reached through the gateway.",
                  "同样的工具、同样的版本。在实验环境中，每台虚拟机一个 Alloy，通过私有网络推送；Grafana 经由网关访问。"), italic=True)


# =====================================================================================================================
# Step 3 — one metric, many time series
# =====================================================================================================================

d = diagram("mon-08-series", 1000, 330, T("One metric, many time series: one per set of labels, one line each",
                                          "一个指标，多条时间序列：每组标签一条，每条一根线"))
d.node("m", 20, 112, 250, 72, "store", T("one metric", "一个指标"), "prometheus_http_requests_total")
d.node("s1", 340, 40, 330, 56, "env", '{code="200",handler="/"}', T("a time series", "一条时间序列"))
d.node("s2", 340, 120, 330, 56, "env", '{code="200",handler="/-/healthy"}', T("another one", "另一条"))
d.node("s3", 340, 200, 330, 56, "env", '{code="200",handler="/-/ready"}', T("and another", "又一条"))
d.node("g", 740, 112, 240, 72, "app", T("a graph", "一张图"), T("three lines · a point / 15 s", "三根线 · 每 15 秒一个点"))
d.edge("m", "s1", ("r", 0.3), "l", via=[(305, None), (None, 68)], label=T("labels", "标签"), label_at=(305, 50), step=1)
d.edge("m", "s2", ("r", 0.5), "l", step=1)
d.edge("m", "s3", ("r", 0.7), "l", via=[(305, None), (None, 228)], step=1)
d.edge("s1", "g", "r", ("l", 0.3), via=[(705, None), (None, 134)], color="green", step=2)
d.edge("s2", "g", "r", "l", color="green", step=2)
d.edge("s3", "g", "r", ("l", 0.7), via=[(705, None), (None, 162)], color="green", step=2)
d.note(20, 290, T("Same name, other labels: another series. Every 15 s each series gets one more sample: a value and its time.",
                  "名字相同、标签不同：另一条序列。每 15 秒，每条序列多一个样本：一个值加上它的时间。"))
d.note(20, 316, T("A label with many values (a user id, a full URL) makes many series: keep label values few.",
                  "取值很多的标签（用户 ID、完整 URL）会产生很多序列：标签的取值要少。"), italic=True)


# =====================================================================================================================
# Step 5 — the test setup: seven containers, one network, five ports on 127.0.0.1
# =====================================================================================================================

d = diagram("mon-09-setup", 1000, 370, T("The test setup: seven containers on one network, five ports on 127.0.0.1",
                                         "测试环境：七个容器在同一个网络里，五个端口开在 127.0.0.1 上"))
d.node("file", 20, 60, 170, 64, "deploy", "compose.yml", T("+ five config files", "+ 五个配置文件"))
d.node("up", 20, 200, 170, 64, "deploy", "docker compose up", "-d")
d.lane(226, 14, 758, 300, T("PROJECT monitoring-101  ·  ONE NETWORK", "项目 monitoring-101 · 同一个网络"))
d.row(60, 64, 240, 14, [
    ("prom", 136, "store", "Prometheus", "127.0.0.1:9090"),
    ("am", 136, "danger", "Alertmanager", "127.0.0.1:9093"),
    ("loki", 136, "store", "Loki", "127.0.0.1:3100"),
    ("alloy", 136, "app", "Alloy", "127.0.0.1:12345"),
    ("graf", 136, "app", "Grafana", "127.0.0.1:3000"),
])
d.node("bb", 240, 210, 136, 64, "infra", "Blackbox", T("inside only", "只在内部"))
d.node("web", 480, 210, 136, 64, "env", "web", T("inside only", "只在内部"))
d.node("you", 840, 210, 136, 64, "person", T("you", "你"), T("a browser", "浏览器"))
d.edge("file", "up", "b", "t", step=1)
d.edge("up", "bb", label=T("starts", "启动"), label_at=(208, 222), step=2)
d.edge("prom", "bb", "b", "t", dashed=True, label="blackbox:9115", label_at=(338, 168), step=3)
d.edge("bb", "web", dashed=True, label="web:8080", label_at=(428, 230), step=4)
d.edge("you", "graf", "t", "b", label="localhost:3000", label_at=(860, 168), step=5)
d.note(20, 334, T("Inside, containers reach each other by name. From your PC, only the five ports on 127.0.0.1: nobody else on the network.",
                  "在内部，容器之间用名字互相访问。从你的电脑，只能访问 127.0.0.1 上的五个端口：网络上的其他人访问不到。"))
d.note(20, 358, T("docker compose down -v removes the containers and the data: start again from zero.",
                  "docker compose down -v 删除容器和数据：从零开始。"), italic=True)


# =====================================================================================================================
# Step 6 — a PromQL query, read from the inside out
# =====================================================================================================================

d = diagram("mon-10-promql", 1000, 300, T("A PromQL query, read from the inside out", "一个 PromQL 查询，从里往外读"))
d.row(60, 72, 20, 30, [
    ("sel", 170, "store", T("selector", "选择器"), 'x{job="…"}'),
    ("rng", 170, "app", T("range", "范围"), T("[5m]: the points\nof 5 minutes", "[5m]：5 分钟\n内的点")),
    ("fn", 170, "app", T("function", "函数"), T("rate(): per\nsecond", "rate()：每秒")),
    ("agg", 170, "app", T("aggregation", "聚合"), "sum by (job)"),
    ("ans", 170, "env", T("the answer", "答案"), "Table · Graph"),
])
d.edge("sel", "rng", step=1)
d.edge("rng", "fn", step=2)
d.edge("fn", "agg", step=3)
d.edge("agg", "ans", color="green", step=4)
d.note(20, 190, T("sum by (job) (rate(x{job=\"…\"}[5m]))", "sum by (job) (rate(x{job=\"…\"}[5m]))"))
d.note(20, 230, T("A selector alone gives the last value of each series. [5m] gives many points; rate() turns them into one",
                  "单独一个选择器给出每条序列的最新值。[5m] 给出很多点；rate() 把它们变成"))
d.note(20, 252, T("number per second; sum by adds the series up, one result per value of the label.",
                  "每秒一个数字；sum by 把序列加起来，标签的每个值一个结果。"))
d.note(20, 284, T("You type it from the outside in; Prometheus works from the inside out, as drawn above.",
         "你从外往里写；Prometheus 从里往外算，就像上面画的那样。"),
       italic=True)


# =====================================================================================================================
# Step 11 — Grafana reads three data sources
# =====================================================================================================================

d = diagram("mon-11-grafana", 1000, 380, T("Grafana keeps nothing: it reads three data sources and draws them",
                                           "Grafana 什么都不保存：它读取三个数据源，然后画出来"))
d.node("prom", 20, 40, 190, 64, "store", "Prometheus", T("numbers · PromQL", "数字 · PromQL"))
d.node("loki", 20, 150, 190, 64, "store", "Loki", T("logs · LogQL", "日志 · LogQL"))
d.node("am", 20, 260, 190, 64, "danger", "Alertmanager", T("alerts · silences", "告警 · 静默"))
d.node("yml", 330, 30, 200, 56, "deploy", "grafana.yml", T("provisioning", "预配置"))
d.node("graf", 330, 150, 200, 64, "app", "Grafana", "127.0.0.1:3000")
d.node("exp", 640, 80, 170, 64, "env", "Explore", T("one query", "一个查询"))
d.node("dash", 640, 220, 170, 64, "env", T("a dashboard", "仪表板"), T("panels · JSON", "面板 · JSON"))
d.node("you", 850, 150, 130, 64, "person", T("you", "你"), "admin")
d.edge("yml", "graf", "b", "t", label=T("at start", "启动时"), label_at=(470, 118), step=1)
d.edge("graf", "prom", ("l", 0.25), "r", via=[(270, None), (None, 72)], dashed=True, step=2)
d.edge("graf", "loki", dashed=True, label=T("query", "查询"), label_at=(238, 172), step=2)
d.edge("graf", "am", ("l", 0.75), "r", via=[(270, None), (None, 292)], dashed=True, step=2)
d.edge("graf", "exp", ("r", 0.25), "l", via=[(585, None), (None, 112)], color="green", step=3)
d.edge("graf", "dash", ("r", 0.75), "l", via=[(585, None), (None, 252)], color="green", step=3)
d.edge("you", "exp", ("l", 0.3), "r", via=[(830, None), (None, 112)], step=4)
d.edge("you", "dash", ("l", 0.7), "r", via=[(830, None), (None, 252)], step=4)
d.note(20, 352, T("Explore asks one question; a dashboard keeps many, as panels. In the lab its JSON lives in git, loaded at start like the data sources.",
                  "Explore 问一个问题；仪表板以面板的形式保存很多个。在实验环境中，它的 JSON 放在 git 里，启动时像数据源一样被加载。"),
       italic=True)


# =====================================================================================================================
# Step 12 — a graph or an alert?
# =====================================================================================================================

d = diagram("mon-12-watch", 1000, 330, T("A graph or an alert? Two questions decide", "画成图还是发告警？由两个问题决定"))
d.node("num", 20, 50, 190, 72, "store", T("a signal", "一个信号"), T("latency · traffic\nerrors · saturation",
                                                                     "延迟 · 流量\n错误 · 饱和度"))
d.node("q1", 260, 50, 210, 72, "infra", T("do customers feel it?", "客户感觉得到吗？"), T("broken, or about to be", "坏了，或快要坏了"))
d.node("q2", 530, 50, 210, 72, "infra", T("can a person act now?", "现在有人能处理吗？"), T("and it lasts: for:", "而且持续：for:"))
d.node("alert", 800, 50, 180, 72, "danger", T("an alert", "一条告警"), T("someone is called", "有人被叫起来"))
d.node("graph", 530, 200, 210, 64, "app", T("a graph", "一张图"), T("on a dashboard", "在仪表板上"))
d.edge("num", "q1", step=1)
d.edge("q1", "q2", label=T("yes", "是"), label_at=(500, 78), step=2)
d.edge("q2", "alert", color="red", label=T("yes", "是"), label_at=(770, 78), step=3)
d.edge("q1", "graph", "b", "l", via=[(None, 232)], dashed=True, label=T("no", "否"), label_at=(380, 222), step=2)
d.edge("q2", "graph", "b", "t", dashed=True, label=T("no", "否"), label_at=(655, 160), step=3)
d.note(20, 300, T("Twenty useless alerts a day, and nobody reads the twenty-first, the real one.",
                  "一天二十条没用的告警，第二十一条、真正的那条，就没人看了。"), italic=True)


if __name__ == "__main__":
    build.main()
