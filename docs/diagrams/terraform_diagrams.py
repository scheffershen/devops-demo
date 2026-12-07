"""Draw the diagrams of docs/cloud/TERRAFORM(.zh).md, the Terraform tutorial for beginners.

    python docs/diagrams/terraform_diagrams.py

Same look and helpers as flow_animated.py (icons, hand-written letters, dots that travel along the arrows), with a
larger title on top of each picture. Writes, next to this script, each diagram twice: `<name>.svg` (English) and
`<name>.zh.svg` (Chinese). Edit the descriptions here, never the SVG files: they are overwritten on every run.

    tf-01-idea       what Terraform is: you describe, it makes the real world match
    tf-02-workflow   write, init, fmt/validate, plan, apply, the state, destroy
    tf-03-anatomy    one block of HCL, piece by piece
    tf-04-blocks     the eight kinds of block, and the question each one answers
    tf-05-values     how one value travels from site.env to the VM in vSphere
    tf-06-plan       reading a plan: the sign in front of each line
    tf-07-pipeline   what scripts/lib.sh (vm_terraform) does in a job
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


def tf_idea() -> dict:
    return rows_diagram(
        "tf-01-idea", T("Terraform in one picture: you describe what must exist, it makes it so",
                        "一张图看懂 Terraform：你描述应该存在什么，它让现实变成那样"),
        (T("What you write in a .tf file", "你在 .tf 文件里写的"), T("What Terraform then does in vSphere", "Terraform 随后在 vSphere 里做的")),
        [
            (PURPLE, "repo", T("A block for one VM, 2 CPU", "一个虚拟机块，2 个 CPU"), same("num_cpus = 2"),
             "server", T("The VM is created", "虚拟机被创建"), same("Plan: 1 to add, 0 to change, 0 to destroy.")),
            (PURPLE, "check", T("The same file, run again", "同一个文件，再运行一次"), T("nothing edited", "什么都没改"),
             "check", T("Nothing happens", "什么都不发生"), same("No changes.")),
            (PURPLE, "gear", T("One value edited", "改了一个值"), same("num_cpus = 4"),
             "server", T("The same VM, changed in place", "同一台虚拟机，原地修改"), same("Plan: 0 to add, 1 to change, 0 to destroy.")),
            (CORAL, "cross", T("The block deleted", "删掉这个块"), T("the VM is no longer in the file", "文件里不再有这台虚拟机"),
             "cross", T("The VM is destroyed", "虚拟机被销毁"), same("Plan: 0 to add, 0 to change, 1 to destroy.")),
        ],
        [(PURPLE, T("in git: the description you write, review and keep", "在 git 里：你编写、审查并保存的描述")),
         (CORAL, T("a change that deletes something: always read the plan first", "会删除东西的修改：一定先读 plan")),
         (TEAL, T("the real world, made to match the file, and nothing more", "现实世界：被改成和文件一致，仅此而已"))],
        lw=330, rw=420)


def tf_workflow() -> dict:
    return chain_diagram(
        "tf-02-workflow", T("The Terraform workflow: write, init, plan, apply", "Terraform 的工作流程：编写、init、plan、apply"),
        [
            (PURPLE, "person", T("write", "编写"), T("main.tf, variables.tf\nwhat must exist", "main.tf、variables.tf\n应该存在什么")),
            (TEAL, "box", same("terraform init"), T("downloads providers\nconnects the state", "下载 provider\n连接状态")),
            (TEAL, "check", same("fmt · validate"), T("tidies the layout\nchecks the grammar", "整理格式\n检查语法")),
            (TEAL, "tag", same("terraform plan"), T("compares, then prints\n+ ~ -/+ - per thing", "比较，然后为每样东西\n打印 + ~ -/+ -")),
            (CORAL, "send", same("terraform apply"), T("does exactly the plan\nafter your yes", "你确认后\n正好执行这份计划")),
            (TEAL, "database", T("the state", "状态"), same("terraform.tfstate\nids of what exists")),
            (CORAL, "cross", same("terraform destroy"), T("removes everything\nthis folder created", "删除这个文件夹\n创建过的一切")),
        ], 4,
        [(PURPLE, T("you: text files in git", "你：git 里的文本文件")),
         (TEAL, T("safe at any time: nothing real changes", "任何时候都安全：现实中什么都不变")),
         (CORAL, T("changes real things: only after reading the plan", "改变现实中的东西：读完 plan 之后才做"))],
        (T("Prepare and look: nothing changes yet", "准备和查看：还什么都没改"), T("Change the real world", "改变现实世界")))


def tf_anatomy() -> dict:
    return rows_diagram(
        "tf-03-anatomy", T("Reading one block of Terraform, piece by piece", "逐个部分读懂一个 Terraform 块"),
        (T("A piece of the code", "代码的一个部分"), T("What it means", "它的意思")),
        [
            (PURPLE, "tag", same("resource"), T("the block type", "块类型"),
             "gear", T("Something Terraform creates and owns", "Terraform 创建并管理的东西"),
             T("others: terraform, provider, variable, data, output…", "其他：terraform、provider、variable、data、output…")),
            (PURPLE, "tag", same('"vsphere_virtual_machine"'), T("the resource type", "资源类型"),
             "server", T("Which kind of thing: a vSphere VM", "哪一种东西：一台 vSphere 虚拟机"),
             T("<provider>_<kind>: vsphere + virtual_machine", "<provider>_<种类>：vsphere + virtual_machine")),
            (PURPLE, "tag", same('"vm"'), T("the local name", "本地名称"),
             "key", T("Its name inside the code, never in vSphere", "它在代码里的名字，不是 vSphere 里的"),
             T("others read it as vsphere_virtual_machine.vm.name", "别处这样读它：vsphere_virtual_machine.vm.name")),
            (PURPLE, "tag", same("num_cpus = var.vm.cpu"), T("an argument: name = value", "参数：名字 = 值"),
             "gear", T("One setting of the VM", "虚拟机的一项设置"),
             T("left: a name the provider knows · right: a value", "左边：provider 认识的名字 · 右边：一个值")),
            (PURPLE, "tag", same("var.vm.cpu"), T("an expression", "表达式"),
             "tag", T("A value read from somewhere else", "从别处读来的值"),
             T("var. a variable · data. a lookup · local. a local", "var. 变量 · data. 查询结果 · local. 本地值")),
            (PURPLE, "box", same("disk { … }"), T("a nested block", "嵌套块"),
             "box", T("A group of settings inside the block", "块里面的一组设置"),
             T("no = sign: disk, clone, vapp, lifecycle", "没有 = 号：disk、clone、vapp、lifecycle")),
            (PURPLE, "repo", same("# The VM …"), T("a comment", "注释"),
             "check", T("A note for people: Terraform skips it", "给人看的说明：Terraform 跳过它"),
             T("# or // for one line, /* … */ for several", "# 或 // 写一行，/* … */ 写多行")),
        ],
        [(PURPLE, T("what you type in main.tf", "你在 main.tf 里输入的")),
         (TEAL, T("what Terraform understands when it reads it", "Terraform 读到它时理解的意思"))],
        lw=330, rw=470)


def tf_blocks() -> dict:
    return rows_diagram(
        "tf-04-blocks", T("The eight kinds of block, and the question each one answers", "八种块，以及每一种回答的问题"),
        (T("The block", "块"), T("The question it answers · how others refer to it", "它回答的问题 · 别处怎么引用它")),
        [
            (PURPLE, "gear", same("terraform { }"), T("Terraform's own settings", "Terraform 自身的设置"),
             "gear", T("Which version, which providers, where is the state?", "哪个版本、哪些 provider、状态在哪？"),
             same("required_version · required_providers · backend")),
            (PURPLE, "key", same('provider "vsphere"'), T("the plugin that talks to an API", "和 API 对话的插件"),
             "server", T("How do I reach vCenter, with which account?", "怎么连上 vCenter，用哪个账号？"),
             same("vsphere_server · user · password")),
            (PURPLE, "tag", same('variable "name"'), T("an input", "输入"),
             "tag", T("What may differ from one run to the next?", "每次运行可以不同的是什么？"), same("var.name")),
            (PURPLE, "gear", same("locals { }"), T("values computed once", "只计算一次的值"),
             "gear", T("What do I compute from the inputs?", "我从输入计算出什么？"), same("local.userdata")),
            (PURPLE, "globe", same('data "vsphere_network"'), T("a lookup, read only", "查询，只读"),
             "globe", T("What exists already, that I must find?", "有什么已经存在、需要我去找？"),
             same("data.vsphere_network.net.id")),
            (PURPLE, "server", same('resource "…" "vm"'), T("a thing it creates and owns", "它创建并管理的东西"),
             "server", T("What must exist, with which settings?", "什么必须存在，用什么设置？"),
             same("vsphere_virtual_machine.vm")),
            (PURPLE, "box", same('module "instance"'), T("a folder of .tf files, reused", "复用的一个 .tf 文件夹"),
             "box", T("Which recipe do I reuse, with which inputs?", "复用哪份配方，给它什么输入？"),
             same('source = "../modules/instance"')),
            (PURPLE, "send", same('output "ip"'), T("a result", "结果"),
             "send", T("What do I print, or hand back to the caller?", "打印什么，或交回给调用者什么？"),
             same("module.instance.ip")),
        ],
        [(PURPLE, T("the block, as you write it in a .tf file", "块，就像你在 .tf 文件里写的那样")),
         (TEAL, T("its job, and the name other lines use to read it", "它的作用，以及别的行用来读取它的名字"))],
        lw=300, rw=500)


def tf_values() -> dict:
    return chain_diagram(
        "tf-05-values", T("How one value travels: the VM's CPU count, from git to vSphere",
                          "一个值怎样传递：虚拟机的 CPU 数量，从 git 到 vSphere"),
        [
            (PURPLE, "tag", same("site.env"), T("STAGING_VM_CPU=2\n(a lab: instance.yml)", "STAGING_VM_CPU=2\n（实验室：instance.yml）")),
            (TEAL, "gear", same("scripts/lib.sh"), T("export TF_VAR_vm=\n'{…\"cpu\":2…}'", "export TF_VAR_vm=\n'{…\"cpu\":2…}'")),
            (TEAL, "tag", same("vm/variables.tf"), same('variable "vm"\ntype = object({cpu…})')),
            (TEAL, "repo", same("vm/main.tf"), same('module "instance" {\n  vm = var.vm')),
            (TEAL, "tag", same("variables.tf"), T("of modules/instance\nvariable \"vm\"", "modules/instance 的\nvariable \"vm\"")),
            (TEAL, "server", same("main.tf"), T("of modules/instance\nnum_cpus = var.vm.cpu", "modules/instance 的\nnum_cpus = var.vm.cpu")),
            (CORAL, "send", same("terraform apply"), T("asks vCenter: clone\nthe template, 2 CPU", "请求 vCenter：克隆\n模板，2 个 CPU")),
            (TEAL, "server", same("app-staging"), T("the VM, 2 CPU\nwritten in the state", "虚拟机，2 个 CPU\n写进状态")),
        ], 4,
        [(PURPLE, T("a fact in git: one line per environment", "git 里的一个事实：每个环境一行")),
         (TEAL, T("handed on, unchanged, by each file", "每个文件原样往下传")),
         (CORAL, T("the only moment something real changes", "唯一真正改变现实的时刻"))],
        (T("From git into Terraform", "从 git 进入 Terraform"), T("Into the module, then into vSphere", "进入模块，再进入 vSphere")))


def tf_plan() -> dict:
    return rows_diagram(
        "tf-06-plan", T("Reading a plan: the sign in front of each thing", "读懂 plan：每样东西前面的符号"),
        (T("The sign in the plan, and why", "plan 里的符号，以及原因"), T("What apply will do", "apply 将要做什么")),
        [
            (TEAL, "check", same("+  create"), T("in the code, not in the state", "代码里有，状态里没有"),
             "server", T("Creates it", "创建它"), same("Plan: 1 to add")),
            (TEAL, "gear", same("~  update in-place"), T("a setting differs", "某个设置不同"),
             "gear", T("Changes it: it stays the same thing", "修改它：还是同一个东西"), same("Plan: 1 to change")),
            (CORAL, "cross", same("-/+  replace"), T("a setting that cannot change in place", "不能原地修改的设置"),
             "cross", T("Destroys it, then creates a new one", "先销毁，再新建一个"),
             T("# forces replacement · the lab refuses it", "# forces replacement · 实验室默认拒绝")),
            (CORAL, "cross", same("-  destroy"), T("in the state, not in the code", "状态里有，代码里没有"),
             "cross", T("Deletes it, and what is inside it", "删除它，连同里面的东西"), same("Plan: 1 to destroy")),
            (TEAL, "check", same("No changes."), T("code = state = real world", "代码 = 状态 = 现实"),
             "check", T("Does nothing: the second run of a job", "什么都不做：作业的第二次运行"),
             same("Your infrastructure matches the configuration.")),
            (PURPLE, "tag", same("(known after apply)"), T("a value not known yet", "还不知道的值"),
             "tag", T("Filled in by apply, e.g. an id", "由 apply 填入，例如 id"), T("normal, not an error", "正常，不是错误")),
        ],
        [(TEAL, T("safe: nothing is lost", "安全：什么都不会丢")),
         (CORAL, T("something is lost (a VM's disk, its database): read every line before apply", "有东西会丢（虚拟机的磁盘、它的数据库）：apply 之前逐行读")),
         (PURPLE, T("not a change at all: a value only apply can know", "根本不是修改：只有 apply 才知道的值"))],
        lw=330, rw=440)


def tf_pipeline() -> dict:
    return chain_diagram(
        "tf-07-pipeline", T("What vm_terraform does in a job, in eight steps", "vm_terraform 在一个作业里做的八个步骤"),
        [
            (PURPLE, "person", same("infra:staging"), T("or <lab>:infra\nafter <lab>:lancer", "或 <lab>:infra\n在 <lab>:lancer 之后")),
            (TEAL, "key", same("TF_HTTP_…"), T("the state in GitLab\nlogin: CI_JOB_TOKEN", "状态放在 GitLab\n登录：CI_JOB_TOKEN")),
            (TEAL, "tag", same("TF_VAR_…"), T("every input as an\nenvironment variable", "每个输入都是\n一个环境变量")),
            (TEAL, "box", same("terraform init"), T("vsphere provider 2.x\nhttp backend opened", "下载 vsphere provider\n连接 http 后端")),
            (TEAL, "tag", same("terraform plan"), T("-out=tfplan, then\njq counts the deletes", "-out=tfplan，然后\njq 数出要删的数量")),
            (CORAL, "shield", T("destroy? stop", "要销毁？停下"), T("unless\nPROD_REPLACE_VM=1", "除非\nPROD_REPLACE_VM=1")),
            (CORAL, "send", same("terraform apply"), T("tfplan: exactly\nthe plan shown", "tfplan：正好是\n显示过的那份")),
            (TEAL, "server", T("the VM", "虚拟机"), T("then Ansible\nover SSH", "然后 Ansible\n通过 SSH")),
        ], 4,
        [(PURPLE, T("a job of the pipeline: the button, or a push on main", "流水线的一个作业：按钮，或推送到 main")),
         (TEAL, T("scripts/lib.sh, function vm_terraform: prepares and looks", "scripts/lib.sh 的函数 vm_terraform：准备和查看")),
         (CORAL, T("the safety catch, then the change. PLAN_SEULEMENT=1 stops before it", "保险，然后才修改。PLAN_SEULEMENT=1 在它之前停下"))],
        (T("Set up: where the state is, what the inputs are", "准备：状态在哪，输入是什么"), T("Plan, check, apply", "计划、检查、应用")))


def main() -> None:
    for d in (tf_idea(), tf_workflow(), tf_anatomy(), tf_blocks(), tf_values(), tf_plan(), tf_pipeline()):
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
