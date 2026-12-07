"""Draw the diagrams of docs/local/GITLAB(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/gitlab_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes gl-*.svg and gl-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# GITLAB.md — your first ten minutes: the route through the pages
# =====================================================================================================================

d = diagram("gl-01-first-tour", 1000, 290, T("Your first ten minutes in GitLab: one route, ten pages", "在 GitLab 里的头十分钟：一条路线，十个页面"))
row1 = [("t1", "person", T("Sign in", "登录"), T("page 1", "第 1 页")),
        ("t2", "infra", T("Home", "首页"), T("page 2", "第 2 页")),
        ("t3", "infra", T("group App Lab", "群组 App Lab"), T("page 4", "第 4 页")),
        ("t4", "app", T("project front", "项目 front"), T("page 5", "第 5 页")),
        ("t5", "app", T("a file", "一个文件"), T("page 6", "第 6 页"))]
row2 = [("t6", "app", "Pipelines", T("page 10", "第 10 页")),
        ("t7", "app", T("one pipeline", "一条流水线"), T("page 10", "第 10 页")),
        ("t8", "app", T("a job's log", "作业日志"), T("page 11", "第 11 页")),
        ("t9", "env", "Environments", T("page 16", "第 16 页")),
        ("t10", "deploy", "CI/CD Variables", T("page 18", "第 18 页"))]
d.row(30, 64, 20, 20, [(i, 176, k, l, s) for i, k, l, s in row1])
d.row(160, 64, 20, 20, [(i, 176, k, l, s) for i, k, l, s in row2])
for a, b in zip([r[0] for r in row1][:-1], [r[0] for r in row1][1:]):
    d.edge(a, b)
for a, b in zip([r[0] for r in row2][:-1], [r[0] for r in row2][1:]):
    d.edge(a, b)
d.edge("t5", "t6", "b", "t", via=[(None, 127), (108, None)])
d.note(20, 256, T("Look, don't change: on this route nothing is clicked that starts a job or changes a setting.",
                  "只看，不改：这条路线上不会点击任何启动作业或修改设置的东西。"), bold=True, color="#2E8B57")
d.note(20, 278, T("The other pages of the guide are for when you need them: merge requests, a pipeline by hand, protected branches…",
                  "指南中的其他页面留到需要时再看：合并请求、手动运行流水线、受保护分支……"), italic=True)


# =====================================================================================================================
# GITLAB.md — the anatomy of every page
# =====================================================================================================================

d = diagram("gl-02-page-anatomy", 1000, 420, T("Every GitLab page has the same four parts", "每个 GitLab 页面都有同样的四个部分"))
d.node("top", 20, 20, 960, 50, "infra", T("1  top bar: search · + · your counters · Admin · your avatar",
                                          "1  顶栏：搜索 · + · 你的计数 · Admin · 你的头像"), None)
d.node("side", 20, 86, 230, 300, "infra", T("2  left menu", "2  左侧菜单"),
       "Pinned\nManage · Plan\nCode · Build\nDeploy · Operate\nSettings")
d.node("crumb", 270, 86, 710, 44, "store", T("3  breadcrumb: App Lab / front / Pipelines", "3  面包屑：App Lab / front / Pipelines"), None)
d.node("main", 270, 146, 710, 240, "app", T("4  the page itself", "4  页面本身"),
       T("tabs, lists, buttons\nthe dark button is the main action\nthe ⋮ button holds the rest",
         "标签页、列表、按钮\n深色按钮是主要操作\n⋮ 按钮里是其余的操作"))
d.note(20, 410, T("The left menu changes with where you are: Your work, a group, a project, or the Admin area.",
                  "左侧菜单随你所在的位置变化：Your work、一个群组、一个项目，或 Admin 区域。"), italic=True)


# =====================================================================================================================
# GITLAB.md — what GitLab holds: instance, group, projects, menus
# =====================================================================================================================

d = diagram("gl-03-what-it-holds", 1000, 440, T("What GitLab holds: one instance, one group, three projects", "GitLab 装着什么：一个实例、一个群组、三个项目"))
d.node("inst", 20, 50, 230, 90, "infra", T("GitLab instance", "GitLab 实例"), T("localhost:8929\nAdmin: users, runners", "localhost:8929\nAdmin：用户、runner"))
d.node("grp", 310, 50, 230, 90, "infra", T("group App Lab", "群组 App Lab"), T("members\ngroup CI/CD variables", "成员\n群组 CI/CD 变量"))
d.node("back", 600, 20, 180, 46, "app", "back", T("the API", "API"))
d.node("front", 600, 76, 180, 46, "app", "front", T("the site", "网站"))
d.node("deploy", 600, 132, 180, 46, "deploy", "deploy", T("what runs where", "哪里运行什么"))
d.edge("inst", "grp")
d.edge("grp", "back", "r", "l", via=[(570, None), (None, 43)])
d.edge("grp", "front", "r", "l", via=[(570, None), (None, 99)])
d.edge("grp", "deploy", "r", "l", via=[(570, None), (None, 155)])
d.note(800, 48, T("one project", "每个仓库"), italic=True)
d.note(800, 66, T("per repo", "一个项目"), italic=True)
d.lane(20, 210, 960, 210, T("inside each project: the sections of the left menu", "每个项目里面：左侧菜单的各个部分"))
secs = [("code", "Code", T("Repository\nBranches · Commits\nMerge requests", "Repository\nBranches · Commits\nMerge requests")),
        ("buildm", "Build", T("Pipelines · Jobs\nPipeline editor", "Pipelines · Jobs\nPipeline editor")),
        ("deploym", "Deploy", T("Container registry", "Container registry")),
        ("operate", "Operate", T("Environments\nTerraform states", "Environments\nTerraform states")),
        ("settings", "Settings", T("CI/CD › Variables\nRepository ›\nprotected branches", "CI/CD › Variables\nRepository ›\nprotected branches"))]
for i, (sid, title, sub) in enumerate(secs):
    d.node(sid, 36 + i * 188, 250, 176, 110, "app", title, sub)
d.note(36, 395, T("Manage › Members lists who may do what. The pages keep their English names: GitLab's menus are in English here.",
                  "Manage › Members 列出谁可以做什么。页面保留英文名：这里 GitLab 的菜单是英文的。"), italic=True)


# =====================================================================================================================
# GITLAB.md — a merge request, from a branch to main
# =====================================================================================================================

d = diagram("gl-04-merge-request", 1000, 300, T("A merge request: from a branch to main", "合并请求：从一个分支到 main"))
d.row(40, 96, 20, 20, [
    ("m1", 176, "person", T("1  a branch", "1  一个分支"), "git checkout -b\nmy-change"),
    ("m2", 176, "person", T("2  git push", "2  git push"), T("a pipeline runs\non the branch", "分支上运行\n一条流水线")),
    ("m3", 176, "app", T("3  New merge\nrequest", "3  新建\n合并请求"), "from my-change\ninto main"),
    ("m4", 176, "app", T("4  review", "4  审查"), T("Changes tab\npipeline · comments", "Changes 标签页\n流水线 · 评论")),
    ("m5", 176, "env", T("5  Merge", "5  合并"), T("into main\npipeline on main", "合入 main\nmain 上的流水线")),
])
for a, b in [("m1", "m2"), ("m2", "m3"), ("m3", "m4"), ("m4", "m5")]:
    d.edge(a, b)
d.note(20, 186, T("main is protected (page 19): only Maintainers may push or merge into it.", "main 是受保护的（第 19 页）：只有 Maintainer 可以推送或合并到它。"),
       italic=True)
d.note(20, 206, T("In the lab, back and front push straight to dev; a release of the deploy repo goes through a merge request.",
                  "在实验环境中，back 和 front 直接推送到 dev；deploy 仓库的发布要经过一个合并请求。"), italic=True)
d.note(20, 238, T("The pipeline on the branch must be green before you merge: GitLab shows it at the top of the merge request.",
                  "合并之前，分支上的流水线必须是绿色的：GitLab 在合并请求的顶部显示它。"), bold=True, color="#2E8B57")


if __name__ == "__main__":
    build.main()
