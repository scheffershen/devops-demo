"""Draw the diagrams of docs/cloud/ANSIBLE(.zh).md, the Ansible tutorial for beginners.

    python docs/diagrams/ansible_diagrams.py

Same look and helpers as flow_animated.py and terraform_diagrams.py (icons, hand-written letters, dots that travel
along the arrows, a title on top). Writes, next to this script, each diagram twice: `<name>.svg` (English) and
`<name>.zh.svg` (Chinese). Edit the descriptions here, never the SVG files: they are overwritten on every run.

    ans-01-idea       what Ansible is: you describe the state of a machine, it gets there over SSH
    ans-02-run        what ansible-playbook does, from the command to the PLAY RECAP
    ans-03-anatomy    one play of socle.yml, piece by piece
    ans-04-recap      reading a run: ok, changed, skipping, failed, unreachable
    ans-05-values     how a secret travels, from a GitLab variable to MySQL on the VM
    ans-06-socle      the order of socle.yml
    ans-07-deployer   the order of deployer.yml
    ans-08-pipeline   where Ansible runs: on applab, in the job, over SSH to the VM
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_animated import (CORAL, HERE, INK, PURPLE, SUB, TEAL, T, chain_diagram, render,  # noqa: E402
                           rows_diagram)


def same(s: str) -> dict:
    """Code is the same in both languages."""
    return T(s, s)


def ans_idea() -> dict:
    return rows_diagram(
        "ans-01-idea", T("Ansible in one picture: you describe the state of a machine, it gets there over SSH",
                         "一张图看懂 Ansible：你描述机器应有的状态，它通过 SSH 让机器达到"),
        (T("What the playbook says, or what happened", "playbook 写的，或者发生的事"),
         T("What Ansible does on the VM, and reports", "Ansible 在虚拟机上做什么，报告什么")),
        [
            (PURPLE, "box", T("Docker must be installed", "必须装好 Docker"), same("apt: name: docker.io, state: present"),
             "server", T("Installs it: changed", "安装它：changed"), T("first run: the package was missing", "第一次运行：软件包还没有")),
            (PURPLE, "check", T("The same playbook, run again", "同一个 playbook，再运行一次"), T("nothing edited", "什么都没改"),
             "check", T("Nothing to do: ok", "什么都不用做：ok"),
             T("it checks first, then does only what is missing", "先检查，只做缺少的部分")),
            (PURPLE, "gear", T("Someone changed /opt/app by hand", "有人手动改了 /opt/app"),
             T("mode 0777 instead of 0750", "权限 0777，不是 0750"),
             "server", T("Puts it back as written: changed", "改回写好的样子：changed"),
             T("drift is fixed at the next run", "下一次运行就修好漂移")),
            (CORAL, "cross", T("A command task, no changed_when", "command 任务，没有 changed_when"),
             same("command: docker compose version"),
             "cross", T("Says changed at every run", "每次运行都说 changed"),
             T("Ansible cannot know what a command did", "Ansible 不知道一条命令做了什么")),
        ],
        [(PURPLE, T("in git: the playbook you write and review", "在 git 里：你编写并审查的 playbook")),
         (CORAL, T("a command or shell task: tell Ansible when it really changes something",
                   "command 或 shell 任务：告诉 Ansible 它什么时候真的改了东西")),
         (TEAL, T("the VM, reached over SSH as deploy: made to match the playbook",
                  "虚拟机，以 deploy 通过 SSH 连接：被改成和 playbook 一致"))],
        lw=330, rw=440)


def ans_run() -> dict:
    return chain_diagram(
        "ans-02-run", T("What ansible-playbook does, from your command to the PLAY RECAP",
                        "ansible-playbook 做了什么：从你的命令到 PLAY RECAP"),
        [
            (PURPLE, "person", same("ansible-playbook"), same("-i inventory.ini\nsocle.yml -e …")),
            (TEAL, "tag", same("inventory"), T("which machines:\nname, address, user", "哪些机器：\n名称、地址、用户")),
            (TEAL, "key", same("SSH"), T("logs in as deploy\nwith the key, no agent", "以 deploy 登录\n用密钥，无需代理")),
            (TEAL, "gear", same("facts"), T("reads the OS, IPs,\nversions (setup)", "读取系统、IP、\n版本（setup）")),
            (TEAL, "box", T("a task", "一个任务"), T("sends a module,\nruns it with sudo", "发送一个模块，\n用 sudo 运行它")),
            (TEAL, "check", T("the result", "结果"), same("ok · changed\nskipping · failed")),
            (PURPLE, "pipeline", T("next task", "下一个任务"),
             T("in order, top to\nbottom; stops at failed", "从上到下依次执行；\nfailed 就停下")),
            (TEAL, "check", same("PLAY RECAP"), T("one line per host:\nok= changed= failed=", "每台主机一行：\nok= changed= failed=")),
        ], 4,
        [(PURPLE, T("you, or a job: one command, then Ansible works alone", "你，或一个作业：一条命令，然后 Ansible 自己完成")),
         (TEAL, T("on the VM, over SSH: nothing to install there but Python", "在虚拟机上，通过 SSH：那里除了 Python 什么都不用装"))],
        (T("Connect", "连接"), T("Run each task, in order", "按顺序运行每个任务")))


def ans_anatomy() -> dict:
    return rows_diagram(
        "ans-03-anatomy", T("Reading a playbook, piece by piece", "逐个部分读懂一个 playbook"),
        (T("A piece of socle.yml", "socle.yml 的一个部分"), T("What it means", "它的意思")),
        [
            (PURPLE, "tag", same("- name: Socle of a VM"), T("a play: one item of a list", "一个 play：列表中的一项"),
             "pipeline", T("A play: which machines, which tasks", "一个 play：哪些机器、哪些任务"),
             T("a playbook is a list of plays", "playbook 就是 play 的列表")),
            (PURPLE, "tag", same("hosts: all"), T("the target", "目标"),
             "server", T("Which machines of the inventory", "清单中的哪些机器"),
             T("all, a group ([lab]), or one name", "all、一个组（[lab]）或一个名称")),
            (PURPLE, "key", same("become: true"), T("sudo", "sudo"),
             "key", T("Run the tasks as root, with sudo", "以 root 运行任务，通过 sudo"),
             T("deploy may use sudo without a password", "deploy 用 sudo 不需要密码")),
            (PURPLE, "repo", same("tasks:"), T("the list of tasks", "任务列表"),
             "pipeline", T("Run in order, top to bottom", "按顺序从上到下运行"),
             T("each one starts with - name:", "每个都以 - name: 开头")),
            (PURPLE, "box", same("ansible.builtin.apt:"), T("the module", "模块"),
             "gear", T("Which tool does the work: apt", "哪个工具干活：apt"),
             T("collection.module: the full name (FQCN)", "集合.模块：完整名称（FQCN）")),
            (PURPLE, "tag", same("state: present"), T("an argument of the module", "模块的一个参数"),
             "check", T("The state wanted, not a command", "想要的状态，不是命令"),
             same("present, absent, directory, started…")),
            (PURPLE, "tag", same("{{ db_name }}"), T("Jinja2", "Jinja2"),
             "tag", T("A variable, replaced before the task runs", "一个变量，任务运行前被替换"),
             same("from -e, vars:, register:, facts")),
            (PURPLE, "gear", same("register · when · loop"), T("task keywords", "任务关键字"),
             "gear", T("Keep a result · a condition · repeat", "保存结果 · 条件 · 重复"),
             T("around the module, not inside it", "写在模块外面，不在里面")),
        ],
        [(PURPLE, T("what you type in a playbook (YAML: two spaces per level)", "你在 playbook 里输入的（YAML：每层两个空格）")),
         (TEAL, T("what Ansible understands when it reads it", "Ansible 读到它时理解的意思"))],
        lw=330, rw=470)


def ans_recap() -> dict:
    return rows_diagram(
        "ans-04-recap", T("Reading a run: the word in front of each task", "读懂一次运行：每个任务前面的词"),
        (T("The word, and why", "这个词，以及原因"), T("What it means for you", "它对你意味着什么")),
        [
            (TEAL, "check", same("ok"), T("already as written", "已经和写的一样"),
             "check", T("Nothing was done: good", "什么都没做：很好"),
             T("the normal state of a second run", "第二次运行的正常状态")),
            (TEAL, "gear", same("changed"), T("Ansible made a change", "Ansible 做了修改"),
             "gear", T("Something installed, written or started", "装了、写了或启动了某样东西"),
             T("the first run, or after a change in git", "第一次运行，或 git 里有修改之后")),
            (PURPLE, "tag", same("skipping"), T("when: was false", "when: 为 false"),
             "tag", T("Not needed this time", "这次不需要"), T("or a command in --check mode", "或 --check 模式下的命令")),
            (CORAL, "cross", same("failed"), T("the module said no", "模块说不行"),
             "cross", T("The play stops for this host", "这台主机的 play 停下"),
             T("read the msg: just below it", "读它下面的 msg:")),
            (CORAL, "cross", same("unreachable"), T("no SSH", "连不上 SSH"),
             "cross", T("Ansible could not even log in", "Ansible 连登录都做不到"),
             T("address, key, user, or the VM is not up yet", "地址、密钥、用户，或虚拟机还没起来")),
            (TEAL, "check", same("PLAY RECAP"), T("one line per host", "每台主机一行"),
             "check", T("Read failed= and unreachable= first", "先看 failed= 和 unreachable="),
             T("the job fails if either is above 0", "任何一个大于 0，作业就失败")),
        ],
        [(TEAL, T("fine", "正常")),
         (PURPLE, T("not run this time: normal when a when: or --check says so", "这次没运行：有 when: 或 --check 时是正常的")),
         (CORAL, T("the run stopped for that host: read the message under the task", "这台主机的运行停下了：读任务下面的信息"))],
        lw=330, rw=440)


def ans_values() -> dict:
    return chain_diagram(
        "ans-05-values", T("How a secret travels: the database password, from GitLab to MySQL",
                           "一个机密怎样传递：数据库密码，从 GitLab 到 MySQL"),
        [
            (CORAL, "key", T("CI/CD variable", "CI/CD 变量"), T("PROD_DEMO_DB_…\n…PASSWORD, masked", "PROD_DEMO_DB_…\n…PASSWORD，遮盖")),
            (TEAL, "gear", same("prod-chaine.sh"), T("export DB_PASSWORD\n(never on the cmd line)", "export DB_PASSWORD\n（绝不放在命令行）")),
            (TEAL, "tag", same("ansible-playbook"), same("socle.yml\n-e db_name=app_demo")),
            (TEAL, "repo", same("mysql.env.j2"), same("lookup('env',\n'DB_PASSWORD')")),
            (TEAL, "shield", same("no_log: true"), T("the task's output\nis hidden in the log", "任务的输出\n在日志里被隐藏")),
            (TEAL, "send", T("SSH, as deploy", "SSH，以 deploy"), T("the file is sent\nto the VM", "文件被发送\n到虚拟机")),
            (TEAL, "server", same("/opt/app-mysql/.env"), T("mode 0640\nowner root, group deploy", "权限 0640\n属主 root，组 deploy")),
            (TEAL, "database", same("MySQL"), T("docker compose\nreads the .env", "docker compose\n读取 .env")),
        ], 4,
        [(CORAL, T("a secret: only in GitLab's variables, never in git", "机密：只在 GitLab 的变量里，绝不进 git")),
         (TEAL, T("handed on through the environment and a template; never printed", "通过环境变量和模板往下传；绝不打印"))],
        (T("From GitLab into Ansible", "从 GitLab 进入 Ansible"), T("From Ansible onto the VM", "从 Ansible 到虚拟机上")))


def ans_socle() -> dict:
    return chain_diagram(
        "ans-06-socle", T("socle.yml: what every VM gets before a site is deployed on it",
                          "socle.yml：部署站点之前，每台虚拟机都会得到的东西"),
        [
            (PURPLE, "key", T("wait for SSH", "等待 SSH"), T("wait_for_connection\nup to 300 s", "wait_for_connection\n最多 300 秒")),
            (PURPLE, "gear", T("wait cloud-init", "等 cloud-init"), same("cloud-init status\n--wait")),
            (TEAL, "tag", same("facts"), T("setup: min\nOS name, version", "setup: min\n系统名称、版本")),
            (TEAL, "globe", T("apt over HTTPS", "apt 走 HTTPS"), T("replace: http→https\n30 s timeouts", "replace: http→https\n30 秒超时")),
            (TEAL, "box", same("Docker"), same("apt: docker.io,\ndocker-compose-v2")),
            (TEAL, "person", T("user deploy", "用户 deploy"), T("group docker\n/opt/app, /etc/motd", "加入 docker 组\n/opt/app、/etc/motd")),
            (TEAL, "database", same("localdb.yml"), T("MySQL container\n+ nightly backup", "MySQL 容器\n+ 每晚备份")),
            (TEAL, "check", same("agent.yml"), T("monitoring agent\npushes to applab", "监控代理\n推送到 applab")),
            (TEAL, "send", T("Report", "报告"), T("Docker Compose x.y,\ndatabase, agent", "Docker Compose 版本、\n数据库、代理")),
        ], 5,
        [(PURPLE, T("waits: Terraform has just created the VM", "等待：Terraform 刚刚创建了虚拟机")),
         (TEAL, T("install and start: a task already true says ok and changes nothing",
                  "安装和启动：已经满足的任务说 ok，什么都不改"))],
        (T("Wait, then look", "等待，然后查看"), T("Install, then start", "安装，然后启动")))


def ans_deployer() -> dict:
    return chain_diagram(
        "ans-07-deployer", T("deployer.yml: the old version serves until the stack is started",
                             "deployer.yml：在 stack 启动之前，旧版本一直在服务"),
        [
            (PURPLE, "box", same("compose.yml"), same("copy:\n/opt/app/compose.yml")),
            (PURPLE, "shield", same(".env"), same("template: env.j2\nno_log, mode 0600")),
            (PURPLE, "key", T("registry login", "登录镜像仓库"), same("docker login\n--password-stdin")),
            (PURPLE, "box", same("pull"), T("docker compose pull\nthe release's images", "docker compose pull\n发布版本的镜像")),
            (PURPLE, "tag", T("pending?", "有待迁移？"), T("migrate.php --pending\nin the new back image", "migrate.php --pending\n在新的 back 镜像里")),
            (CORAL, "database", T("backup", "备份"), same("when: pending > 0\ndb-backup.sh")),
            (CORAL, "gear", T("migrate", "迁移"), same("when: pending > 0\nphp bin/migrate.php")),
            (CORAL, "send", T("start", "启动"), same("compose up -d\n--remove-orphans")),
            (TEAL, "globe", same("/versions"), T("until: front, back\n= this release", "until: front、back\n= 这个发布版本")),
            (TEAL, "check", T("report", "报告"), T("/health: database\nand bucket reached", "/health：数据库\n和存储桶都连通")),
        ], 5,
        [(PURPLE, T("steps 1 to 5: a failure here changes nothing; the old version keeps serving",
                    "第 1 到 5 步：这里失败什么都不改变；旧版本继续服务")),
         (CORAL, T("steps 6 to 8: backup and migrations only if some are pending, then the new containers",
                   "第 6 到 8 步：有待迁移时才备份和迁移，然后启动新容器")),
         (TEAL, T("steps 9 and 10: asked like a visitor, then inside the back", "第 9 和 10 步：像访客一样访问，再在 back 里面检查"))],
        (T("Prepare: the site still serves the old version", "准备：站点仍在提供旧版本"),
         T("Change, then prove it", "修改，然后证明它")))


def ans_pipeline() -> dict:
    return chain_diagram(
        "ans-08-pipeline", T("Where Ansible runs: on applab, in the job, then over SSH to the VM",
                             "Ansible 在哪里运行：在 applab 上的作业里，再通过 SSH 到虚拟机"),
        [
            (PURPLE, "person", same("<lab>:socle"), T("or infra:staging,\n<lab>:deployer, ops:apply", "或 infra:staging、\n<lab>:deployer、ops:apply")),
            (TEAL, "box", T("the job's container", "作业的容器"), same("hashicorp/terraform:1.9\n+ apk add ansible-core")),
            (TEAL, "key", same("ansible_setup"), T("~/.ssh/lab_key\ninventory.ini: 1 line", "~/.ssh/lab_key\ninventory.ini：一行")),
            (CORAL, "shield", T("secrets", "机密"), T("export DB_PASSWORD…\nfrom CI/CD variables", "export DB_PASSWORD…\n来自 CI/CD 变量")),
            (TEAL, "tag", same("ansible-playbook"), same("-i inventory.ini\nsocle.yml -e …")),
            (TEAL, "send", T("SSH as deploy", "以 deploy 走 SSH"), T("applab → 10.10.0.30\nport 22, private net", "applab → 10.10.0.30\n22 端口，私有网络")),
            (TEAL, "server", same("app-demo"), T("tasks run with sudo\n(become: true)", "任务用 sudo 运行\n（become: true）")),
            (TEAL, "check", same("PLAY RECAP"), T("failed=0: next job\nfailed>0: job fails", "failed=0：下一个作业\nfailed>0：作业失败")),
        ], 4,
        [(PURPLE, T("a job: the button, or a push on main", "一个作业：按钮，或推送到 main")),
         (TEAL, T("applab runs Ansible; the VM only receives SSH, and needs nothing but Python",
                  "applab 运行 Ansible；虚拟机只接收 SSH，除了 Python 什么都不需要")),
         (CORAL, T("secrets go through the environment, never on the command line", "机密通过环境变量传递，绝不放在命令行上"))],
        (T("On applab, in the job", "在 applab 上，在作业里"), T("Over SSH, on the VM", "通过 SSH，在虚拟机上")))


def main() -> None:
    for d in (ans_idea(), ans_run(), ans_anatomy(), ans_recap(), ans_values(), ans_socle(), ans_deployer(),
              ans_pipeline()):
        ids = {e[0] for e in d["edges"]}
        assert all(dt[0] in ids for dt in d["dots"]), d["name"] + ": a dot names an arrow that does not exist"
        for lang, suffix in (("en", ""), ("zh", ".zh")):
            svg = render(d, lang)
            # A larger, darker title than flow_animated's: each picture here stands alone in a tutorial.
            svg = svg.replace(f'y="36" text-anchor="middle" font-size="13.5" fill="{SUB}">',
                              f'y="38" text-anchor="middle" font-size="17" font-weight="700" fill="{INK}">', 1)
            path = os.path.join(HERE, f'{d["name"]}{suffix}.svg')
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(svg)
            print("wrote", os.path.relpath(path, os.path.dirname(os.path.dirname(HERE))))


if __name__ == "__main__":
    main()
