"""Draw the diagrams of docs/local/PROD-CHAINE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/prod_chaine_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes pc-*.svg and pc-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# PROD-CHAINE.md — one button, three steps
# =====================================================================================================================

d = diagram("pc-01-chain", 1000, 360, T("One button, then three steps of one script", "一个按钮，然后是同一个脚本的三个步骤"))
d.node("you", 20, 40, 130, 70, "person", T("you", "你"), T("click ▶", "点击 ▶"))
d.node("lancer", 180, 30, 190, 90, "deploy", "demo:lancer", T("checks, then\nwrites lancer.env", "检查，然后\n写出 lancer.env"))
d.node("infra", 410, 30, 170, 90, "deploy", "demo:infra", T("prod-chaine.sh\ndemo infra", "prod-chaine.sh\ndemo infra"))
d.node("socle", 610, 30, 170, 90, "deploy", "demo:socle", T("prod-chaine.sh\ndemo socle", "prod-chaine.sh\ndemo socle"))
d.node("dep", 810, 30, 170, 90, "deploy", "demo:deployer", T("prod-chaine.sh\ndemo deployer", "prod-chaine.sh\ndemo deployer"))
d.edge("you", "lancer")
d.edge("lancer", "infra")
d.edge("infra", "socle")
d.edge("socle", "dep")
d.node("tf", 410, 170, 170, 80, "store", "Terraform", T("VM · bucket · database", "VM · 存储桶 · 数据库"))
d.node("an1", 610, 170, 170, 80, "app", "Ansible", T("socle.yml:\npackages, folders", "socle.yml：\n软件包、文件夹"))
d.node("an2", 810, 170, 170, 80, "app", "Ansible", T("deployer.yml:\nrelease, migrations", "deployer.yml：\n发布版本、迁移"))
d.edge("infra", "tf", "b", "t")
d.edge("socle", "an1", "b", "t")
d.edge("dep", "an2", "b", "t")
d.node("env", 180, 170, 190, 80, "infra", "lancer.env", T("artifact, 7 days\nread by each step", "产物，保留 7 天\n每一步都读取它"))
d.edge("lancer", "env", "b", "t", dashed=True)
d.note(20, 290, T("Only demo:lancer is manual; the three steps start by themselves after it (needs:).",
                  "只有 demo:lancer 是手动的；三个步骤在它之后自己开始（needs:）。"), italic=True)
d.note(20, 312, T("resource_group: prod-demo: one launch of a lab at a time; two labs may run side by side.",
                  "resource_group: prod-demo：一个实验室一次只运行一次发布；两个实验室可以同时运行。"), italic=True)


# =====================================================================================================================
# PROD-CHAINE.md — the mode
# =====================================================================================================================

d = diagram("pc-02-modes", 1000, 330, T("lancer.env decides what the three steps may do", "lancer.env 决定三个步骤可以做什么"))
d.node("opts", 20, 110, 220, 110, "person", T("options of ▶ lancer", "▶ lancer 的选项"),
       T("(none)\nPLAN_SEULEMENT=1\nPROD_REPLACE_VM=1", "（无）\nPLAN_SEULEMENT=1\nPROD_REPLACE_VM=1"))
d.node("file", 290, 110, 220, 110, "store", "lancer.env", "APP_LAB=demo\nAPP_MODE=…\nAPP_REMPLACER_VM=1")
d.edge("opts", "file", label="lancer-mode.sh", label_at=(265, 100))
d.node("apply", 580, 20, 400, 80, "env", T("APP_MODE=appliquer", "APP_MODE=appliquer"),
       T("infra applies the plan, socle and deployer run", "infra 应用计划，socle 和 deployer 运行"))
d.node("plan", 580, 125, 400, 80, "infra", T("APP_MODE=plan", "APP_MODE=plan"),
       T("infra shows the plan; socle, deployer: nothing", "infra 只显示计划；socle、deployer：什么都不做"))
d.node("bad", 580, 230, 400, 80, "danger", T("no file · another lab · another mode", "没有文件 · 别的实验室 · 别的模式"),
       T("MODE INCONNU : RIEN N'EST APPLIQUÉ", "MODE INCONNU : RIEN N'EST APPLIQUÉ"))
for n in ("apply", "plan", "bad"):
    d.edge("file", n, "r", "l", via=[(545, None), (None, d.nodes[n]["y"] + 40)], color="red" if n == "bad" else "default")


# =====================================================================================================================
# PROD-CHAINE.md — infra: plan, count, decide
# =====================================================================================================================

d = diagram("pc-03-infra", 1000, 360, T("infra: make a plan, count it, then decide", "infra：做一个计划，数一数，然后决定"))
d.node("plan", 20, 30, 200, 80, "store", "terraform plan", "-out=tfplan")
d.node("count", 260, 30, 220, 80, "deploy", T("count with jq", "用 jq 计数"), T("changes · deletes", "changes · deletes"))
d.edge("plan", "count")
rows = [
    ("r1", T("mode plan", "模式 plan"), T("Plan only (PLAN_SEULEMENT=1): nothing is applied.", "Plan only (PLAN_SEULEMENT=1)：什么都不应用。"), "infra"),
    ("r2", T("0 changes", "0 个改变"), T("No change: nothing to apply.", "No change：没有要应用的。"), "env"),
    ("r3", T("deletes > 0, no PROD_REPLACE_VM=1", "deletes > 0，没有 PROD_REPLACE_VM=1"), T("refused: the job fails, nothing touched", "拒绝：作业失败，什么都不碰"), "danger"),
    ("r4", T("otherwise", "其他情况"), "terraform apply tfplan", "app"),
]
y = 30
for nid, cond, result, kind in rows:
    d.node(nid, 540, y, 440, 64, kind, cond, result)
    d.edge("count", nid, "r", "l", via=[(510, None), (None, y + 32)], color="red" if kind == "danger" else "default")
    y += 78
d.note(20, 170, T("Asked in this order: the first", "按这个顺序询问：第一个"), italic=True)
d.note(20, 190, T("answer that fits decides.", "符合的答案就决定结果。"), italic=True)
d.note(20, 230, T("Job 264: vm_template 24.04 → 24.04-r2", "作业 264：vm_template 24.04 → 24.04-r2"), italic=True)
d.note(20, 250, T("= 2 resources to replace → refused.", "= 2 个资源要替换 → 被拒绝。"), italic=True)


# =====================================================================================================================
# PROD-CHAINE.md — how Ansible reaches the VM
# =====================================================================================================================

d = diagram("pc-04-reach-vm", 1000, 300, T("socle and deployer reach the VM through the gateway", "socle 和 deployer 通过网关到达 VM"))
d.node("job", 20, 40, 230, 110, "deploy", T("the job's container", "作业的容器"),
       "inventory.ini\n~/.ssh/lab_key")
d.node("gw", 330, 50, 200, 90, "infra", "app-gateway", "127.0.0.1:2222")
d.node("vm", 610, 50, 180, 90, "env", "app-demo-vm", T("sshd, user deploy", "sshd，用户 deploy"))
d.node("app", 840, 50, 140, 90, "app", "/opt/app", T("compose stack", "compose 栈"))
d.edge("job", "gw", label="SSH", label_at=(290, 85))
d.edge("gw", "vm", label="ssh-demo", label_at=(570, 85))
d.edge("vm", "app")
d.note(20, 200, "app-demo ansible_host=127.0.0.1 ansible_port=2222 ansible_user=deploy ansible_ssh_private_key_file=…",
       italic=True)
d.note(20, 225, T("The VM publishes no port. Passwords and keys reach Ansible through the environment, never the command line.",
                  "VM 不发布任何端口。密码和密钥通过环境变量到达 Ansible，从不出现在命令行上。"), italic=True)


if __name__ == "__main__":
    build.main()
