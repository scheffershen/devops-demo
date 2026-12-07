"""Draw the diagram of docs/cloud/PLATFORM(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/platform_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes platform-*.svg and platform-*.zh.svg next
to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# The intro — one skeleton, and what each repo has alone
# =====================================================================================================================

d = diagram("platform-01-skeleton", 1000, 440, T("One skeleton in both repos, and what each one has alone",
                                                 "两个仓库同一副骨架，以及各自独有的东西"))
d.lane(16, 14, 968, 108, T("ONLY IN deploy-cloud  ·  THE LAB", "只有 deploy-cloud 有 · 实验环境"))
d.lane(16, 138, 968, 116, T("THE SAME IN BOTH REPOS", "两个仓库都一样"))
d.lane(16, 270, 968, 116, T("ONLY IN platform  ·  THE REAL ONE", "只有 platform 有 · 真实的仓库"))

# the shared path: from a pair of versions to a lab's VM
d.row(174, 64, 25, 22, [
    ("pair", 140, "store", "staging.yml", T("the pair on test", "正在测试的一对")),
    ("stg", 140, "env", "staging", "deploy · e2e"),
    ("rel", 140, "store", "releases/", T("a tested pair", "测试通过的一对")),
    ("btn", 140, "person", "<lab>:lancer", T("the button", "按钮")),
    ("chain", 140, "deploy", T("the chain", "这条链"), "infra · socle\ndeployer"),
    ("vm", 140, "env", T("the lab's VM", "实验室的 VM"), "front · back"),
])
d.edge("pair", "stg", step=1)
d.edge("stg", "rel", step=2)
d.edge("rel", "btn", step=3)
d.edge("btn", "chain", step=4)
d.edge("chain", "vm", step=5)

# only in the lab
d.node("env", 25, 46, 140, 60, "store", "site.env", T("every address", "所有的地址"))
d.node("infra", 187, 46, 140, 60, "deploy", "infra:staging", T("creates the VM", "创建这台 VM"))
d.node("rec", 349, 46, 140, 60, "deploy", "release:record", T("writes the file", "写入这个文件"))
d.node("rep", 835, 46, 140, 60, "store", "replicas: 2", T("up to 4 copies", "最多 4 个副本"))
d.edge("infra", "stg", "b", "t", color="green", dashed=True, step=1)
d.edge("rec", "rel", "b", "t", color="green", dashed=True, step=2)
d.edge("rep", "vm", "b", "t", color="green", dashed=True, step=5)

# only in platform
d.node("e2e", 187, 304, 140, 64, "deploy", T("a test image", "一个测试镜像"), T("the whole set\nevery night", "每晚运行\n全部测试"))
d.node("who", 349, 304, 140, 64, "person", T("a person", "一个人"), T("writes the file", "写入这个文件"))
d.node("data", 511, 304, 302, 64, "deploy", "migrer · labo-vide · qualifier",
       T("started by hand · CONFIRMER=<lab>", "手动启动 · CONFIRMER=<lab>"))
d.node("more", 835, 304, 140, 64, "store", T("cron container", "cron 容器"),
       T("branding\nDNS · bucket", "品牌外观\nDNS · 存储桶"))
d.edge("e2e", "stg", "t", "b", color="purple", dashed=True, step=1)
d.edge("who", "rel", "t", "b", color="purple", dashed=True, step=2)
d.edge("data", "vm", ("r", 0.5), ("b", 0.25), via=[(824, None), (824, 262), (870, 262)], color="purple", dashed=True,
       step=5)
d.edge("more", "vm", ("t", 0.6), ("b", 0.6), color="purple", dashed=True, step=5)

d.note(20, 410, T("Middle row: the path both repos follow. Green, dashed: what only the lab does. Purple, dashed: what only platform does.",
                  "中间一行：两个仓库都走的路。绿色虚线：只有实验环境做的事。紫色虚线：只有 platform 做的事。"), italic=True)
d.note(20, 430, T("site.env feeds every job of the lab, so it has no arrow of its own.",
                  "site.env 供实验环境的每个作业使用，所以它没有自己的箭头。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 3 — the pipeline of each repo, column by column
# =====================================================================================================================

d = diagram("platform-02-pipeline", 1000, 330, T("The same columns, and where the two repos differ",
                                                 "同样的列，以及两个仓库不同的地方"))
d.lane(16, 14, 968, 118, "deploy-cloud")
d.lane(16, 148, 968, 118, "platform")
d.row(48, 68, 20, 12, [
    ("l1", 96, "deploy", "validate", T("checks", "检查")),
    ("l2", 96, "deploy", "prepare", T("2 images", "2 个镜像")),
    ("l3", 96, "deploy", "infra", T("creates\nthe VM", "创建\n这台 VM")),
    ("l4", 96, "deploy", "deploy", "staging"),
    ("l5", 96, "deploy", "e2e", T("21 checks", "21 项检查")),
    ("l6", 96, "deploy", "release", T("writes\nthe file", "写入\n这个文件")),
    ("l7", 96, "person", "prod", "demo:lancer"),
    ("l8", 96, "deploy", "prod:demo", T("the chain", "这条链")),
    ("l9", 96, "deploy", "ops", T("monitoring", "监控")),
])
d.row(182, 68, 20, 12, [
    ("p1", 96, "deploy", "validate", T("checks", "检查")),
    ("p2", 96, "deploy", "prepare", T("2 images", "2 个镜像")),
    ("p3", 96, "skip", "infra", T("no column:\nVM exists", "没有这一列：\nVM 已存在")),
    ("p4", 96, "deploy", "deploy", "staging"),
    ("p5", 96, "deploy", "e2e", T("test image\n+ nightly", "测试镜像\n+ 每晚")),
    ("p6", 96, "skip", "release", T("placeholder", "占位")),
    ("p7", 96, "person", "prod", T("one button\nper lab", "每个实验室\n一个按钮")),
    ("p8", 96, "deploy", "prod:<lab>", T("the chain\n+ 3 by hand", "这条链\n+ 3 个手动")),
    ("p9", 96, "deploy", "ops", T("monitoring", "监控")),
])
for row in "lp":
    for i in range(1, 9):
        d.edge(f"{row}{i}", f"{row}{i + 1}", step=i)
d.note(20, 292, T("Grey, dashed: in platform no job does this. The staging VM is already there, and a person writes the release file.",
                  "灰色虚线：在 platform 中没有作业做这件事。预发布环境的 VM 早已存在，发布版本文件由人来写。"), italic=True)
d.note(20, 314, T("Yellow: a button a person clicks. Everything before it runs by itself after a push on main.",
                  "黄色：由人点击的按钮。它之前的一切，在推送到 main 之后自动运行。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 4 — a lab's column: the chain, and the three jobs started by hand
# =====================================================================================================================

d = diagram("platform-03-column", 1000, 400, T("A lab's column: one chain, and in platform three jobs by hand",
                                               "一个实验室的那一列：一条链，以及 platform 中三个手动的作业"))
d.lane(16, 14, 968, 116, T("THE CHAIN  ·  IN BOTH REPOS", "这条链 · 两个仓库都有"))
d.lane(16, 146, 968, 196, T("STARTED BY HAND  ·  ONLY IN platform", "手动启动 · 只有 platform 有"))
d.row(48, 64, 20, 24, [
    ("you", 140, "person", T("you", "你"), T("one click", "点一下")),
    ("btn", 140, "person", "<lab>:lancer", T("the button", "按钮")),
    ("infra", 140, "deploy", "<lab>:infra", "Terraform"),
    ("socle", 140, "deploy", "<lab>:socle", "Ansible"),
    ("dep", 140, "deploy", "<lab>:deployer", "Ansible"),
    ("vm", 140, "env", T("the lab's VM", "实验室的 VM"), "front · back"),
])
d.edge("you", "btn", step=1)
d.edge("btn", "infra", step=2)
d.edge("infra", "socle", step=3)
d.edge("socle", "dep", step=4)
d.edge("dep", "vm", step=5)
d.node("mig", 20, 180, 140, 60, "deploy", "<lab>:migrer", T("moves old data", "迁移旧数据"))
d.node("vide", 20, 264, 140, 60, "deploy", "<lab>:labo-vide", T("fills empty DB", "填充空数据库"))
d.node("guard", 240, 216, 190, 72, "danger", "CONFIRMER=<lab>", T("missing:\nthe job does nothing", "没有它：\n作业什么都不做"))
d.node("data", 512, 220, 140, 64, "store", T("the lab's data", "实验室的数据"), T("database · files", "数据库 · 文件"))
d.node("qual", 840, 220, 140, 64, "deploy", "<lab>:qualifier", T("the proof", "安装证明"))
d.edge("mig", "guard", "r", ("l", 0.3), via=[(200, None), (None, 237.6)], step=1)
d.edge("vide", "guard", "r", ("l", 0.7), via=[(200, None), (None, 266.4)], step=1)
d.edge("guard", "data", color="red", label=T("writes", "写入"), label_at=(471, 242), step=2)
d.edge("qual", "vm", "t", "b", color="green", dashed=True, label=T("reads only", "只读"), label_at=(868, 166), step=3)
d.note(20, 368, T("PLAN_SEULEMENT=1 on the button: the chain shows what would change and applies nothing.",
                  "在按钮上加 PLAN_SEULEMENT=1：这条链显示将要改变什么，不应用任何东西。"), italic=True)
d.note(20, 390, T("PROD_REPLACE_VM=1 on the button: accepts a plan that replaces the VM.",
                  "在按钮上加 PROD_REPLACE_VM=1：接受一个会替换 VM 的计划。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 9 — a first reading of platform
# =====================================================================================================================

d = diagram("platform-04-reading", 1000, 170, T("A first reading of platform, in seven stops",
                                                "第一次阅读 platform，分七站"))
d.row(40, 68, 18, 16, [
    ("r1", 124, "store", "README.md", T("the whole chain", "整条链")),
    ("r2", 124, "store", "staging.yml", T("+ one release", "+ 一个发布版本")),
    ("r3", 124, "store", "clients/", T("what a lab is", "实验室的组成")),
    ("r4", 124, "store", ".gitlab-ci.yml", T("stages: · jobs", "stages: · 作业")),
    ("r5", 124, "store", "ci/labo.yml", T("top comments", "顶部的注释")),
    ("r6", 124, "store", "prod-chaine.sh", T("the 3 parts", "三个部分")),
    ("r7", 124, "store", "docs/prod.md", T("search in it", "在里面搜索")),
])
for i in range(1, 7):
    d.edge(f"r{i}", f"r{i + 1}", step=i)
d.note(20, 146, T("About one hour. Read in platform, practise in the lab.",
                  "大约一小时。在 platform 中阅读，在实验环境中练习。"), italic=True)


if __name__ == "__main__":
    build.main()
