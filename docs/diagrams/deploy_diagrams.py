"""Draw the diagrams of docs/local/DEPLOY(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/deploy_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes deploy-*.svg and deploy-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# DEPLOY.md — which file decides which versions run where
# =====================================================================================================================

d = diagram("deploy-01-what-runs-where", 1000, 380,
            T("Three kinds of file decide what runs where", "三种文件决定什么在哪里运行"))
d.lane(10, 16, 980, 150, T("STAGING · changes by itself", "预发布环境 · 自动变化"))
d.node("bot", 26, 60, 200, 80, "app", T("pipeline bot", "流水线机器人"),
       T("staging:bump commits\nafter a push on dev", "推送到 dev 后\nstaging:bump 提交"))
d.node("stg", 256, 60, 200, 80, "store", "staging.yml", "front: sha-…\nback: sha-…")
d.node("dstg", 486, 60, 280, 80, "deploy", "deploy:staging", "compose/staging/compose.yml")
d.node("estg", 796, 60, 180, 80, "env", "staging.localhost", T("front · back\ndata: MySQL, MinIO", "front · back\n数据：MySQL、MinIO"))
d.edge("bot", "stg")
d.edge("stg", "dstg")
d.edge("dstg", "estg")
d.lane(10, 186, 980, 176, T("A LAB · changes when a person decides", "实验室 · 由人决定何时变化"))
d.node("inst", 26, 230, 200, 80, "store", "clients/demo/\ninstance.yml", "release: 1.1.0")
d.node("rel", 256, 230, 200, 80, "store", "releases/1.1.0.yml", "front: sha-…\nback: sha-…")
d.node("dlab", 486, 230, 280, 80, "deploy", T("▶ demo:lancer → infra\n→ socle → deployer", "▶ demo:lancer → infra\n→ socle → deployer"),
       "terraform · ansible · compose/prod")
d.node("elab", 796, 230, 180, 80, "env", "demo.localhost", "app-demo-vm")
d.edge("inst", "rel")
d.edge("rel", "dlab")
d.edge("dlab", "elab")
d.note(26, 340, T("You write instance.yml and releases/*.yml in a commit on main, then click ▶. A release file never changes.",
                  "你在 main 上的一次提交中写好 instance.yml 和 releases/*.yml，然后点击 ▶。发布文件一旦写好就不再修改。"),
       italic=True)


# =====================================================================================================================
# DEPLOY.md — staging and a lab are deployed in two different ways
# =====================================================================================================================

d = diagram("deploy-02-two-ways", 1000, 430,
            T("Staging and a lab are deployed in two different ways", "预发布环境和实验室用两种不同的方式部署"))
d.lane(10, 16, 440, 400, T("STAGING · Compose, directly", "预发布环境 · 直接用 Compose"))
d.node("j1", 30, 56, 400, 64, "deploy", "deploy:staging", "scripts/staging-deploy.sh")
d.node("c1", 30, 150, 400, 74, "infra", T("docker compose -p app-staging", "docker compose -p app-staging"),
       T("-f compose/staging/compose.yml\non the PC's Docker (runner's socket)", "-f compose/staging/compose.yml\n在电脑的 Docker 上（通过 runner 的套接字）"))
d.row(260, 64, 30, 20, [
    ("sf", 120, "app", "front", "app-edge"),
    ("sb", 120, "app", "back", "app-s3 · app-db"),
    ("sd", 120, "infra", "MySQL", T("shared (app-db)", "共享（app-db）")),
])
d.edge("j1", "c1", "b", "t")
d.edge("c1", "sb", "b", "t")
d.note(30, 370, T("One job, one command: pull, migrate,", "一个作业、一条命令：拉取、迁移、"), italic=True)
d.note(30, 390, T("start, check through the gateway.", "启动、通过网关检查。"), italic=True)

d.lane(470, 16, 520, 400, T("A LAB · Terraform, then Ansible over SSH", "实验室 · 先 Terraform，再通过 SSH 用 Ansible"))
d.node("ji", 490, 56, 230, 64, "deploy", "demo:infra", T("Terraform: VM + bucket + DB", "Terraform：虚拟机、存储桶、数据库"))
d.node("js", 490, 150, 230, 64, "deploy", "demo:socle", T("Ansible: packages, /opt/app", "Ansible：软件包、/opt/app"))
d.node("jd", 490, 244, 230, 80, "deploy", "demo:deployer",
       T("Ansible: compose.yml + .env\nbackup, migrate, start", "Ansible：compose.yml + .env\n备份、迁移、启动"))
d.node("vm", 760, 56, 210, 268, "env", "app-demo-vm",
       T("the lab's \"server\"\nSSH via gateway :2222\n\n/opt/app/compose.yml\n/opt/app/.env\n/opt/app/backups/\n\nfront ×2 · back ×2",
         "实验室的“服务器”\nSSH 经网关 :2222\n\n/opt/app/compose.yml\n/opt/app/.env\n/opt/app/backups/\n\nfront ×2 · back ×2"))
d.edge("ji", "vm", "r", ("l", 0.1))
d.edge("js", "vm", "r", ("l", 0.43), color="purple")
d.edge("jd", "vm", "r", ("l", 0.82), color="purple")
d.edge("ji", "js", "b", "t")
d.edge("js", "jd", "b", "t")
d.note(490, 370, T("Like a real server: created once by Terraform, then reached by SSH", "就像真实的服务器：由 Terraform 创建一次，之后通过 SSH 访问，"),
       italic=True)
d.note(490, 390, T("through the gateway; the files go to /opt/app.", "经过网关；文件放到 /opt/app。"), italic=True)


# =====================================================================================================================
# DEPLOY.md — adding a lab
# =====================================================================================================================

d = diagram("deploy-03-add-a-lab", 1000, 210, T("Adding a lab, in five steps", "新增一个实验室，五个步骤"))
d.row(40, 120, 20, 22, [
    ("a1", 178, "store", T("1  instance.yml", "1  instance.yml"),
     T("clients/<lab>/\nname · release\nhost · ssh_port\nbucket · vm_template\nreplicas (optional)",
       "clients/<lab>/\nname · release\nhost · ssh_port\nbucket · vm_template\nreplicas（可选）")),
    ("a2", 178, "store", T("2  .gitlab-ci.yml", "2  .gitlab-ci.yml"),
     T("one stage prod:<lab>\none include of\nci/labo.yml", "一个阶段 prod:<lab>\n一个 include\nci/labo.yml")),
    ("a3", 178, "infra", T("3  2 variables", "3  2 个变量"),
     "PROD_<LAB>_DB_PASSWORD\nPROD_<LAB>_S3_SECRET"),
    ("a4", 178, "deploy", T("4  push on main", "4  推送到 main"),
     T("validate checks it\ngateway:apply adds\nits two routes", "validate 检查\ngateway:apply 加上\n它的两条路由")),
    ("a5", 178, "person", T("5  ▶ <lab>:lancer", "5  ▶ <lab>:lancer"),
     T("VM, bucket, DB, socle,\nrelease: the lab is up", "虚拟机、存储桶、数据库、\n基础、发布：实验室上线")),
])
for a, b in (("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a4", "a5")):
    d.edge(a, b)
d.note(20, 190, T("Steps 1 and 2 go in one commit. Step 3 is done in GitLab (or in bootstrap.py), never in a file.",
                  "第 1 步和第 2 步放在同一次提交中。第 3 步在 GitLab 中完成（或在 bootstrap.py 中），绝不写进文件。"),
       italic=True)


# =====================================================================================================================
# DEPLOY.md — step 5: staging's networks, and why it has no port
# =====================================================================================================================

d = diagram("deploy-04-staging-networks", 1000, 410, T("Staging's networks: the gateway is the only way in", "预发布环境的网络：网关是唯一的入口"))
d.node("br", 20, 64, 160, 64, "person", T("your browser", "你的浏览器"), "staging.localhost")
d.node("gw", 220, 64, 170, 64, "infra", "app-gateway", ":443")
d.lane(430, 20, 340, 230, "app-staging  ·  compose/staging")
d.node("fr", 450, 64, 300, 64, "app", "front", T("networks: internal, edge\nalias app-staging-front", "网络：internal、edge\n别名 app-staging-front"))
d.node("bk", 450, 164, 300, 64, "app", "back", T("networks: internal, s3, db", "网络：internal、s3、db"))
d.node("db", 810, 264, 170, 64, "store", "applab-mysql", T("shared · alias mysql", "共享 · 别名 mysql"))
d.node("mn", 810, 164, 170, 64, "store", "applab-minio", T("alias s3", "别名 s3"))
d.edge("br", "gw", label="HTTPS", label_at=(200, 88))
d.edge("gw", "fr", label="app-edge", label_at=(410, 88))
d.edge("fr", "bk", "b", "t", label="internal", label_at=(640, 152))
d.edge("bk", "db", "b", "l", via=[(None, 296)], color="green", label="app-db · mysql:3306", label_at=(690, 288))
d.edge("bk", "mn", color="green", label="app-s3 · s3:9000", label_at=(790, 156))
d.note(20, 186, T("No ports: in compose/staging:", "compose/staging 中没有 ports:"), bold=True, color="#333")
d.note(20, 206, T("nothing of staging is published", "预发布环境的任何东西都不对外发布，"), italic=True)
d.note(20, 226, T("on your PC.", "不在你的电脑上开端口。"), italic=True)
d.note(20, 380, T("app-edge, app-s3 and app-db are external: they belong to the gateway, the storage and the database, not to staging.",
                  "app-edge、app-s3 和 app-db 是 external：它们属于网关、存储和数据库，不属于预发布环境。"), italic=True)
d.note(20, 400, T("A missing tag or password (${X:?…}) stops Compose before anything starts.", "缺少标签或密码（${X:?…}）时，Compose 在启动任何东西之前就停止。"),
       italic=True)

# =====================================================================================================================
# DEPLOY.md — step 5: the four steps of staging-deploy.sh
# =====================================================================================================================

d = diagram("deploy-05-staging-steps", 1000, 300, T("deploy:staging in four titled steps", "deploy:staging 的四个带标题的步骤"))
d.row(50, 84, 19, 28, [
    ("s1", 170, "deploy", "1/4 pull", T("read-only key,\ndownload the pair", "只读密钥，\n下载这一对镜像")),
    ("s2", 170, "deploy", T("2/4 migrate", "2/4 迁移"), T("in a throwaway\ncontainer of the\nnew back", "在新 back 的\n一次性容器中")),
    ("s3", 170, "deploy", "3/4 start", "up -d\n--remove-orphans"),
    ("s4", 170, "deploy", "4/4 check", T("/versions through\nthe gateway, 60 s", "经网关访问\n/versions，60 秒")),
    ("s5", 170, "env", T("staging updated", "预发布已更新"), T("then e2e:staging", "然后 e2e:staging")),
])
for a_, b_ in [("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s4", "s5")]:
    d.edge(a_, b_)
d.node("fail", 177, 190, 250, 64, "danger", T("a migration fails", "某个迁移失败"), T("job stops: staging keeps\nits current version", "作业停止：预发布环境\n保持当前版本"))
d.edge("s2", "fail", "b", "t", color="red", dashed=True)
d.note(470, 214, T("Until step 3, the old containers keep serving the site.", "在第 3 步之前，旧容器一直在提供服务。"), bold=True,
       color="#2E8B57")
d.note(470, 236, T("Step 3 recreates only what changed (image or settings).", "第 3 步只重建有变化的部分（镜像或设置）。"), italic=True)
d.note(470, 256, T("When a job fails, the last title in the log names the step.", "作业失败时，日志中最后一个标题就是出错的那一步。"), italic=True)

# =====================================================================================================================
# DEPLOY.md — step 6: the order of deployer.yml
# =====================================================================================================================

d = diagram("deploy-06-deployer-order", 1000, 400, T("deployer.yml: the order that keeps the lab safe", "deployer.yml：保证实验室安全的顺序"))
d.row(50, 76, 20, 24, [
    ("t1", 220, "deploy", T("1 · copy", "1 · 复制"), "compose.yml"),
    ("t2", 220, "deploy", T("2 · write", "2 · 写入"), T(".env (no_log)", ".env（no_log）")),
    ("t3", 220, "deploy", T("3 · pull", "3 · 拉取"), T("the images", "镜像")),
])
d.node("q", 756, 33, 170, 110, "infra", T("migrations\npending?", "有待执行\n的迁移？"), "4", shape="diamond")
for a_, b_ in [("t1", "t2"), ("t2", "t3"), ("t3", "q")]:
    d.edge(a_, b_)
d.node("bak", 756, 210, 170, 76, "store", T("5 · backup", "5 · 备份"), T("via app-db\npre-migrate-…", "经 app-db\npre-migrate-…"))
d.node("mig", 572, 210, 160, 76, "deploy", T("6 · migrate", "6 · 迁移"), None)
d.node("up", 388, 210, 160, 76, "env", T("7 · start", "7 · 启动"), T("the new version", "新版本"))
d.node("ver", 204, 210, 160, 76, "deploy", T("8 · check", "8 · 检查"), T("/versions via\nthe gateway", "经网关访问\n/versions"))
d.node("hc", 20, 210, 160, 76, "deploy", T("9 · check", "9 · 检查"), T("database\nand bucket", "数据库\n和存储桶"))
d.edge("q", "bak", "b", "t", label=T("yes", "是"), color="green", label_at=(856, 176))
d.edge("q", "mig", "r", "b", via=[(985, None), (None, 320), (652, None)], label=T("no", "否"), label_at=(820, 314))
for a_, b_ in [("bak", "mig"), ("mig", "up"), ("up", "ver"), ("ver", "hc")]:
    d.edge(a_, b_, "l", "r")
d.note(20, 352, T("Until step 7, a failure changes nothing on the lab: the previous version keeps serving.",
                  "在第 7 步之前，任何失败都不会改变实验室：旧版本一直在提供服务。"), bold=True, color="#2E8B57")
d.note(20, 374, T("The passwords reach Ansible through the job's environment, never on the command line.",
                  "密码通过作业的环境变量交给 Ansible，绝不出现在命令行上。"), italic=True)

# =====================================================================================================================
# DEPLOY.md — step 7: one storage module, used twice
# =====================================================================================================================

d = diagram("deploy-07-storage-module", 1000, 380, T("The storage and database modules, used for staging and for every lab",
                                                      "存储模块和数据库模块，供预发布环境和每个实验室使用"))
d.node("stg", 20, 60, 230, 76, "deploy", "terraform/staging", T("job storage:staging", "作业 storage:staging"))
d.node("mod", 375, 50, 250, 96, "store", "terraform/modules/", T("storage: bucket + user\n+ policy · database:\ndatabase + user + grant\neach limited to its own",
                                                                    "storage：存储桶 + 用户\n+ 策略 · database：\n数据库 + 用户 + 授权\n各自只限于自己的"))
d.node("lab", 750, 60, 230, 76, "deploy", "terraform/instances/labo", T("job <lab>:infra", "作业 <lab>:infra"))
d.edge("stg", "mod", label=T("uses", "使用"), label_at=(312, 90))
d.edge("lab", "mod", "l", "r", label=T("uses", "使用"), label_at=(688, 90))
d.node("bs", 20, 210, 300, 70, "env", "app-staging-media", T("user app-staging\n+ database app_staging", "用户 app-staging\n+ 数据库 app_staging"))
d.node("bl", 680, 210, 300, 70, "env", "app-demo-media", T("user app-demo\n+ database app_demo", "用户 app-demo\n+ 数据库 app_demo"))
d.edge("mod", "bs", ("b", 0.3), "t", via=[(None, 180), (170, None)], color="green")
d.edge("mod", "bl", ("b", 0.7), "t", via=[(None, 180), (830, None)], color="green")
d.node("no", 375, 296, 250, 74, "danger", T("staging → the lab's data", "预发布 → 实验室的数据"),
       T("bucket 403 · DB refused\n(storage:staging checks it)", "存储桶 403 · 数据库拒绝\n（storage:staging 会检查）"))
d.edge("bs", "no", "b", "l", via=[(None, 332)], color="red", dashed=True)
d.note(680, 322, T("Same modules, same rules:", "同样的模块，同样的规则："), bold=True, color="#333")
d.note(680, 342, T("no environment reads another's files or data.", "没有哪个环境能读另一个环境的文件或数据。"), italic=True)


if __name__ == "__main__":
    build.main()
