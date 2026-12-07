"""Draw the diagrams of docs/local/BOOTSTRAP(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/bootstrap_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes bootstrap-*.svg and bootstrap-*.zh.svg next to this script.
Named bootstrap_diagrams.py, not bootstrap.py, so it is never mistaken for the lab's own bootstrap.py.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# BOOTSTRAP.md — the first setup of the lab, in order
# =====================================================================================================================

d = diagram("bootstrap-01-first-setup", 1000, 300,
            T("The first setup of the lab, in order", "实验环境的第一次搭建，按顺序"))
d.note(20, 34, T("Files you create on this PC (once)", "你在这台电脑上创建的文件（一次）"), bold=True)
d.row(48, 74, 20, 26, [
    ("s1", 220, "store", T("1  .env", "1  .env"), T("passwords\nadmin token", "密码\n管理员令牌")),
    ("s2", 220, "store", T("2  SSH key", "2  SSH 密钥"), "secrets/lab_ssh_key"),
    ("s3", 220, "store", T("3  gateway CA", "3  网关 CA"), "secrets/gateway_ca.*"),
    ("s4", 220, "infra", T("4  start GitLab", "4  启动 GitLab"), "docker compose up -d\ngitlab minio"),
])
d.note(150, 170, T("Then GitLab is filled in", "然后填充 GitLab"), bold=True)
d.row(180, 74, 20, 26, [
    ("s5", 220, "infra", T("5  admin token", "5  管理员令牌"), "gitlab-rails runner"),
    ("s6", 220, "deploy", T("6  bootstrap.py", "6  bootstrap.py"),
     T("bootstrap.py · up -d mysql\nthen bootstrap.py dev", "bootstrap.py · up -d mysql\n然后 bootstrap.py dev")),
    ("s7", 220, "infra", T("7  register runner", "7  注册 runner"), "secrets/runner_token"),
    ("s8", 220, "person", T("8  push the repos", "8  推送三个仓库"), "back · front · deploy"),
])
for a, b in (("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s5", "s6"), ("s6", "s7"), ("s7", "s8")):
    d.edge(a, b)
d.edge("s4", "s5", "b", "t", via=[(None, 146), (130, None)])
d.note(20, 284, T("Steps 1 to 5 and 7 are done once by hand. Step 6 can be run again at any time.",
                  "第 1 到 5 步和第 7 步只需手动做一次。第 6 步随时可以再运行。"), italic=True)


# =====================================================================================================================
# BOOTSTRAP.md — what the script reads, and what it creates
# =====================================================================================================================

d = diagram("bootstrap-02-what-it-does", 1000, 440,
            T("What bootstrap.py reads, and what it creates", "bootstrap.py 读取什么、创建什么"))
d.lane(16, 16, 270, 408, T("THIS PC · devops-lab/", "这台电脑 · devops-lab/"))
d.node("env", 32, 56, 238, 64, "store", ".env", T("admin token · MinIO login\n+ passwords it adds", "管理员令牌 · MinIO 登录\n+ 它补上的密码"))
d.node("ssh", 32, 138, 238, 64, "store", "secrets/lab_ssh_key", T("+ .pub (the lab's server)", "+ .pub（实验室服务器）"))
d.node("ca", 32, 220, 238, 64, "store", "secrets/gateway_ca.*", T("signs the HTTPS certificate", "签发 HTTPS 证书"))
d.node("rt", 32, 336, 238, 64, "store", "secrets/runner_token", T("written by the script", "由脚本写入"))
d.node("bs", 340, 170, 190, 96, "deploy", "bootstrap.py", T("GitLab API\nas root", "GitLab API\n以 root 身份"))
d.node("dev", 330, 40, 226, 80, "store", "applab-mysql · applab-minio",
       T("app_dev · app-dev-media\ndocker exec · bootstrap.py dev", "app_dev · app-dev-media\ndocker exec · bootstrap.py dev"))
d.edge("bs", "dev", "t", ("b", 105 / 226), color="green", label=T("dev env", "开发环境"), label_at=(475, 148))
d.lane(584, 16, 400, 408, T("GITLAB · localhost:8929", "GITLAB · localhost:8929"), align="right")
d.node("set", 600, 52, 368, 56, "infra", T("instance settings", "实例设置"),
       T("no sign-up · no Auto DevOps", "禁止注册 · 关闭 Auto DevOps"))
d.node("grp", 600, 122, 368, 74, "infra", T("group app-lab (\"App Lab\")", "群组 app-lab（“App Lab”）"),
       T("projects back · front · deploy\nvariable DEPLOY_REPO_TOKEN", "项目 back · front · deploy\n变量 DEPLOY_REPO_TOKEN"))
d.node("var", 600, 210, 368, 112, "deploy", T("project deploy: 13 variables", "deploy 项目：13 个变量"),
       T("SSH key · MinIO login · MySQL root\n2 database passwords · 2 S3 keys\ngateway CA · registry pull token",
         "SSH 密钥 · MinIO 登录 · MySQL root\n2 个数据库密码 · 2 把 S3 密钥\n网关 CA · 镜像拉取令牌"))
d.node("run", 600, 336, 368, 64, "infra", T("instance runner", "实例 runner"),
       "back-runner · front-runner\nstaging-runner · deploy-runner")
for source in ("env", "ssh", "ca"):   # three inputs, one bus into the script
    d.edge(source, "bs", "r", "l", via=[(305, None), (None, 218)])
d.note(296, 302, T("reads", "读取"), italic=True, anchor="middle")
d.edge("bs", "rt", ("b", 0.5), "r", via=[(None, 368)], color="green", dashed=True,
       label=T("writes", "写入"), label_at=(470, 362))
for target, f in (("set", 0.1), ("grp", 0.3), ("var", 0.55), ("run", 0.85)):
    d.edge("bs", target, ("r", f), "l", via=[(560, None), (None, d.nodes[target]["y"] + d.nodes[target]["h"] / 2)])


# =====================================================================================================================
# BOOTSTRAP.md — running it again: what is kept, what is sent again
# =====================================================================================================================

d = diagram("bootstrap-03-run-again", 980, 300,
            T("Running bootstrap.py again: what happens to each thing", "再次运行 bootstrap.py：每样东西会怎样"))
d.node("keep", 20, 40, 300, 230, "store", T("created once, then kept", "只创建一次，之后保留"),
       T("group and projects\nDEPLOY_REPO_TOKEN\nregistry pull token\n2 database passwords\n2 S3 keys\nrunner token\n\n\"already set\" / \"exists\"",
         "群组和项目\nDEPLOY_REPO_TOKEN\n镜像拉取令牌\n2 个数据库密码\n2 把 S3 密钥\nrunner 令牌\n\n“already set” / “exists”"))
d.node("sync", 340, 40, 300, 230, "deploy", T("sent again from your files", "从你的文件重新发送"),
       T("PROD_DEPLOY_SSH_KEY\nPROD_DEPLOY_SSH_PUBLIC_KEY\nMINIO_ROOT_USER\nMINIO_ROOT_PASSWORD\nMYSQL_ROOT_PASSWORD\nGATEWAY_CA_KEY\nGATEWAY_CA_CERT\n\n\"updated\"",
         "PROD_DEPLOY_SSH_KEY\nPROD_DEPLOY_SSH_PUBLIC_KEY\nMINIO_ROOT_USER\nMINIO_ROOT_PASSWORD\nMYSQL_ROOT_PASSWORD\nGATEWAY_CA_KEY\nGATEWAY_CA_CERT\n\n“updated”"))
d.node("always", 660, 40, 300, 230, "infra", T("applied every time", "每次都会应用"),
       T("sign-up off\nAuto DevOps off\n\n(no message)", "关闭注册\n关闭 Auto DevOps\n\n（没有提示信息）"))
d.note(20, 290, T("Why kept: Terraform gives the password to the database user, the deployment to the back; both must agree.",
                  "为什么保留：Terraform 把密码交给数据库用户，部署把它交给 back；两边必须一致。"), italic=True)


# =====================================================================================================================
# BOOTSTRAP.md — steps 4 and 5: look first, then create
# =====================================================================================================================

d = diagram("bootstrap-04-look-then-create", 1000, 380,
            T("The pattern of the whole script: look first, then create", "整个脚本的套路：先看，再创建"))
d.node("bs", 20, 62, 170, 76, "deploy", "bootstrap.py", 'api("GET", …)')
d.node("api", 230, 62, 190, 76, "infra", "GitLab API", T("header PRIVATE-TOKEN\n= LAB_ROOT_TOKEN", "请求头 PRIVATE-TOKEN\n= LAB_ROOT_TOKEN"))
d.node("q", 450, 45, 160, 110, "infra", T("status\n200?", "状态码\n是 200？"), None, shape="diamond")
d.node("keep", 640, 20, 340, 56, "store", T("it exists: keep it", "已经存在：保留"), T('prints "exists" / "already set"', '打印 "exists" / "already set"'))
d.node("post", 640, 150, 340, 64, "deploy", T("it is missing: create it", "不存在：创建它"), 'must(api("POST", …))')
d.node("ok", 640, 270, 150, 60, "env", T("201 created", "201 已创建"), None)
d.node("stop", 810, 270, 170, 76, "danger", T("other status", "其他状态码"), T("must() stops\nwith the message", "must() 停止\n并给出信息"))
d.edge("bs", "api", label="GET /groups/app-lab", label_at=(210, 54))
d.edge("api", "q")
d.edge("q", "keep", "r", "l", via=[(625, None), (None, 48)], color="green", label=T("yes", "是"), label_at=(640, 100))
d.edge("q", "post", "b", "l", via=[(None, 182)], label=T("no", "否"), label_at=(560, 176))
d.edge("post", "ok", ("b", 0.221), "t", color="green")
d.edge("post", "stop", ("b", 0.75), "t", color="red", dashed=True)
d.note(20, 216, T("HTTP statuses you will meet", "会遇到的 HTTP 状态码"), bold=True, color="#333")
d.note(20, 238, T("200 OK · 201 created · 204 done", "200 成功 · 201 已创建 · 204 已完成"), italic=True)
d.note(20, 258, T("401 the token is refused · 404 not found", "401 令牌被拒绝 · 404 找不到"), italic=True)
d.note(20, 278, T("400 the request is wrong (the answer says why)", "400 请求有误（回答会说明原因）"), italic=True)
d.note(20, 360, T("Ask first, create only what is missing: that is why the script can run again at any time.",
                  "先问，只创建缺少的：所以这个脚本随时可以再运行。"), bold=True, color="#2E8B57")

# =====================================================================================================================
# BOOTSTRAP.md — step 6: three tokens, the smallest rights each
# =====================================================================================================================

d = diagram("bootstrap-05-tokens", 1000, 430, T("Three tokens: where each lives, who uses it, what it may do",
                                               "三个令牌：放在哪里、谁使用、可以做什么"))
for x, text in [(20, T("TOKEN", "令牌")), (270, T("STORED IN", "存放在")), (520, T("USED BY", "使用者")), (750, T("IT MAY", "它可以"))]:
    d.note(x, 30, text, bold=True, color=build.LANE_TEXT, size=12.5)
tokens = [
    ("LAB_ROOT_TOKEN", T("personal access token\nof root · 300 days", "root 的个人访问令牌\n· 300 天"),
     ".env", T("this PC only", "只在这台电脑上"), "deploy", "bootstrap.py", None,
     "infra", T("do everything, as root", "以 root 身份做任何事"), T("api · repos · runners", "api · 仓库 · runner")),
    ("pipeline-bot", T("project access token\nMaintainer of deploy", "项目访问令牌\ndeploy 的 Maintainer"),
     T("group variable", "群组变量"), T("DEPLOY_REPO_TOKEN\nmasked · not protected", "DEPLOY_REPO_TOKEN\nmasked · 非 protected"),
     "app", "staging:bump", T("back · front, on dev", "back · front，在 dev 上"),
     "env", T("commit staging.yml", "提交 staging.yml"), T("in deploy only", "只在 deploy 中")),
    ("registry-pull", T("deploy token\nread_registry", "部署令牌\nread_registry"),
     T("deploy variables", "deploy 的变量"), T("REGISTRY_PULL_*\nprotected (main)", "REGISTRY_PULL_*\nprotected（main）"),
     "deploy", "deploy:staging", "demo:deployer",
     "env", T("pull images", "拉取镜像"), T("never push", "绝不推送")),
]
y = 46
for i, (name, nsub, where, wsub, ukind, user, usub, dkind, does, dsub) in enumerate(tokens):
    d.node(f"t{i}", 20, y, 220, 84, "store", name, nsub)
    d.node(f"w{i}", 270, y, 220, 84, "store", where, wsub)
    d.node(f"u{i}", 520, y, 200, 84, ukind, user, usub)
    d.node(f"d{i}", 750, y, 230, 84, dkind, does, dsub)
    d.edge(f"t{i}", f"w{i}")
    d.edge(f"w{i}", f"u{i}")
    d.edge(f"u{i}", f"d{i}")
    y += 110
d.note(20, 410, T("Each program gets its own token, with the smallest rights that work.", "每个程序都有自己的令牌，只给够用的最小权限。"),
       bold=True, color="#2E8B57")

# =====================================================================================================================
# BOOTSTRAP.md — step 8: a database password is created once
# =====================================================================================================================

d = diagram("bootstrap-06-db-password-once", 1000, 360, T("Why a database password is created once and never changed",
                                                         "为什么数据库密码只创建一次、从不修改"))
d.row(50, 80, 15, 30, [
    ("es", 170, "deploy", "ensure_secret()", T("creates it once", "只创建一次")),
    ("env", 170, "store", ".env", T("STAGING_DB_\nPASSWORD=…", "STAGING_DB_\nPASSWORD=…")),
    ("var", 170, "store", T("GitLab variable", "GitLab 变量"), "masked · protected"),
    ("tf", 170, "deploy", "storage:staging", T("Terraform: user\napp_staging", "Terraform：用户\napp_staging")),
    ("dep", 170, "deploy", "deploy:staging", T("gives it to\nthe back", "交给\nback")),
])
for a_, b_ in [("es", "env"), ("env", "var"), ("var", "tf"), ("tf", "dep")]:
    d.edge(a_, b_)
d.note(15, 186, T("If the script changed the variable later:", "如果脚本之后修改了这个变量："), bold=True, color="#B42318")
d.row(204, 64, 215, 30, [
    ("ch", 200, "danger", T("a new value", "新的值"), T("in GitLab", "在 GitLab 中")),
    ("bk", 200, "danger", T("the back gets it", "back 拿到它"), T("at the next deploy", "在下一次部署时")),
    ("lk", 230, "danger", T("MySQL refuses it", "MySQL 拒绝它"), T("the user has the old one", "用户还是旧密码")),
])
d.edge("ch", "bk", color="red", dashed=True)
d.edge("bk", "lk", color="red", dashed=True)
d.note(15, 330, T("So the script asks has_variable() first: \"already set\" → it leaves the value alone.",
                  "所以脚本先调用 has_variable()：“already set” → 不动这个值。"), bold=True, color="#2E8B57")
d.note(15, 350, T("The two S3 keys follow the same rule: Terraform and the back must keep the same key.",
                  "两把 S3 密钥遵循同样的规则：Terraform 和 back 必须使用同一把密钥。"), italic=True)

# =====================================================================================================================
# BOOTSTRAP.md — step 10: a runner is made of two halves
# =====================================================================================================================

d = diagram("bootstrap-07-runner-halves", 1000, 380, T("A runner is made of two halves", "一个 runner 由两半组成"))
d.lane(16, 16, 968, 140, T("HALF 1 · bootstrap.py, in GitLab", "第一半 · bootstrap.py，在 GitLab 中"))
d.node("bs", 36, 58, 200, 76, "deploy", "bootstrap.py", "POST /user/runners")
d.node("entry", 300, 58, 280, 76, "infra", T("runner entry in GitLab", "GitLab 中的 runner 条目"),
       T("instance_type · 4 tags\nrun_untagged: false", "instance_type · 4 个标签\nrun_untagged: false"))
d.node("tok", 660, 58, 300, 76, "store", "secrets/runner_token", T("its token · git ignores it", "它的令牌 · git 忽略它"))
d.edge("bs", "entry", step=1)
d.edge("entry", "tok", label=T("writes", "写入"), label_at=(620, 50), step=2)
d.lane(16, 172, 968, 140, T("HALF 2 · by hand, once (Step 2, item 7)", "第二半 · 手动做一次（第 2 步第 7 项）"))
d.node("reg", 660, 214, 300, 76, "person", "gitlab-runner register", '--token "$(cat …)"')
d.node("cfg", 330, 214, 250, 76, "store", "config.toml", T("volume\napplab_runner_config", "卷\napplab_runner_config"))
d.node("rn", 36, 214, 220, 76, "infra", "applab-runner", T("asks GitLab for jobs", "向 GitLab 领取作业"))
d.edge("tok", "reg", "b", "t", step=3)
d.edge("reg", "cfg", "l", "r", step=4)
d.edge("cfg", "rn", "l", "r", step=5)
d.edge("rn", "entry", "t", ("b", 0.3), via=[(None, 164), (384, None)], color="green", dashed=True,
       label=T("online, picks jobs", "在线，领取作业"), label_at=(220, 160), step=6)
d.note(16, 342, T("Delete secrets/runner_token and run the script again → a second runner; delete the old one in GitLab.",
                  "删除 secrets/runner_token 再运行脚本 → 第二个 runner；请在 GitLab 中删除旧的那个。"), italic=True, color="#B42318")
d.note(16, 364, T("A job runs on this runner only if the runner has every tag the job asks for.",
                  "只有当 runner 拥有作业要求的全部标签时，作业才会在这个 runner 上运行。"), italic=True)


if __name__ == "__main__":
    build.main()
