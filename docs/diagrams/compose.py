"""Draw the diagrams of docs/local/COMPOSE(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/compose.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes compose-*.svg and compose-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# COMPOSE.md — what compose.yml creates, and what it does not
# =====================================================================================================================

d = diagram("compose-01-what-it-creates", 1000, 610,
            T("What compose.yml creates on this PC", "compose.yml 在这台电脑上创建了什么"))
d.node("you", 20, 150, 150, 140, "person", T("you", "你"), T("browser · git\nmc · SQL client", "浏览器 · git\nmc · SQL 客户端"))
d.lane(190, 16, 560, 404, T("compose.yml  ·  project applab", "compose.yml · 项目 applab"))
d.node("gitlab", 210, 56, 240, 74, "infra", "applab-gitlab", "127.0.0.1:8929 web\n127.0.0.1:5050 registry")
d.node("minio", 210, 146, 240, 74, "store", "applab-minio", T("127.0.0.1:9000 S3 API\nno web console: mc", "127.0.0.1:9000 S3 API\n没有网页控制台：用 mc"))
d.node("mysql", 210, 236, 240, 74, "store", "applab-mysql",
       T("127.0.0.1:3307 → 3306\none database per env", "127.0.0.1:3307 → 3306\n每个环境一个数据库"))
d.node("runner", 210, 326, 240, 74, "infra", "applab-runner",
       T("no port · network: host\nuses docker.sock", "无端口 · network: host\n使用 docker.sock"))
d.node("vg", 500, 56, 230, 74, "store", T("3 volumes", "3 个卷"),
       "applab_gitlab_config\napplab_gitlab_logs\napplab_gitlab_data")
d.node("vm", 500, 146, 230, 74, "store", T("1 volume", "1 个卷"), T("applab_minio_data\n(the buckets)", "applab_minio_data\n（存储桶）"))
d.node("vy", 500, 236, 230, 74, "store", T("1 volume", "1 个卷"), T("applab_mysql_data\n(the databases)", "applab_mysql_data\n（数据库）"))
d.node("vr", 500, 326, 230, 74, "store", T("1 volume", "1 个卷"),
       T("applab_runner_config\n(config.toml)", "applab_runner_config\n（config.toml）"))
d.edge("gitlab", "vg", color="green", dashed=True)
d.edge("minio", "vm", color="green", dashed=True)
d.edge("mysql", "vy", color="green", dashed=True)
d.edge("runner", "vr", color="green", dashed=True)
d.edge("you", "gitlab", "t", "l", via=[(None, 93)], label=":8929", label_at=(150, 86))
d.edge("you", "minio", ("r", 0.236), "l", label="mc", label_at=(190, 176))
d.edge("you", "mysql", ("r", 0.879), "l", label=":3307", label_at=(190, 266))

d.lane(780, 16, 200, 404, T("NOT in compose.yml", "不在 compose.yml 中"))
d.note(794, 52, T("made by the deploy pipeline", "由 deploy 流水线创建"), italic=True)
d.node("gw", 794, 66, 172, 60, "infra", "app-gateway", ":443 :80 :2222")
d.node("stg", 794, 150, 172, 60, "env", "app-staging", "front · back")
d.node("prd", 794, 234, 172, 60, "env", "app-prod-demo", T("2 fronts · 2 backs", "2 个 front · 2 个 back"))
d.node("vmd", 794, 318, 172, 60, "env", "app-demo-vm", T("the lab's server", "实验室的服务器"))

d.node("docker", 210, 456, 240, 64, "infra", T("Docker on this PC", "这台电脑上的 Docker"), "/var/run/docker.sock")
d.edge("runner", "docker", "b", "t", label=T("jobs start here", "作业在这里启动"), label_at=(380, 434))
d.edge("docker", "vmd", "r", "b", via=[(880, None)], label=T("the jobs create them", "作业创建它们"),
       label_at=(660, 482))

d.note(20, 552, T("Networks: applab_default joins GitLab, MinIO and MySQL. app-s3 (alias s3) joins MinIO, app-db (alias mysql)",
                  "网络：applab_default 连接 GitLab、MinIO 和 MySQL。app-s3（别名 s3）连接 MinIO，app-db（别名 mysql）连接 MySQL，"),
       italic=True)
d.note(20, 572, T("joins MySQL, each with the backs of staging, of each lab and of the dev stack: s3:9000, mysql:3306.",
                  "两者都连接预发布环境、每个实验室和开发环境的 back：s3:9000、mysql:3306。"), italic=True)
d.note(20, 592, T("Every port listens on 127.0.0.1 only. The sites have no database of their own: their data is in applab-mysql.",
                  "所有端口都只监听 127.0.0.1。网站没有自己的数据库：它们的数据在 applab-mysql 中。"), italic=True)


# =====================================================================================================================
# COMPOSE.md — start, stop, remove: what each command keeps
# =====================================================================================================================

d = diagram("compose-02-lifecycle", 960, 400,
            T("Start, stop, remove: what each command keeps", "启动、停止、删除：每条命令会保留什么"))
d.note(20, 30, T("Command", "命令"), bold=True)
d.note(340, 30, T("Result", "结果"), bold=True)
rows = [
    ("up", "docker compose up -d", "env",
     T("creates what is missing, starts everything", "创建缺少的部分，启动全部"), T("safe to run again", "可以重复运行")),
    ("stop", "docker compose stop", "store",
     T("containers stopped · data kept", "容器停止 · 数据保留"), T("frees the RAM", "释放内存")),
    ("start", "docker compose start", "store",
     T("the same containers start again", "同样的容器重新启动"), T("nothing recreated", "不重新创建")),
    ("down", "docker compose down", "store",
     T("containers and applab_default removed", "删除容器和 applab_default"), T("volumes kept", "卷保留")),
    ("downv", "docker compose down -v", "danger",
     T("volumes deleted too: everything is gone", "卷也被删除：一切都没了"),
     T("repos · registry · buckets · databases", "仓库 · 镜像仓库 · 存储桶 · 数据库")),
]
y = 48
for nid, cmd, kind, result, sub in rows:
    d.node(nid, 20, y, 280, 56, "person", cmd)
    d.node(nid + "_r", 340, y, 600, 56, kind, result, sub)
    d.edge(nid, nid + "_r", color="red" if kind == "danger" else "default")
    y += 68


# =====================================================================================================================
# COMPOSE.md — step 1: the five words
# =====================================================================================================================

d = diagram("compose-03-five-words", 1000, 320, T("Image, container, volume, network: how they fit", "镜像、容器、卷、网络：它们怎样配合"))
d.node("img", 20, 50, 220, 80, "infra", T("image", "镜像"), T("gitlab/gitlab-ce:19.6.2\nread-only, downloaded once", "gitlab/gitlab-ce:19.6.2\n只读，只下载一次"))
d.node("ctr", 330, 50, 220, 80, "env", T("container", "容器"), T("applab-gitlab\nfrom the service gitlab", "applab-gitlab\n来自服务 gitlab"))
d.node("vol", 640, 50, 220, 80, "store", T("volume", "卷"), T("applab_gitlab_data\nkept outside the container", "applab_gitlab_data\n保存在容器之外"))
d.node("net", 330, 186, 220, 64, "infra", T("network", "网络"), T("applab_default: containers\nreach each other by name", "applab_default：容器之间\n用名字互相访问"))
d.edge("img", "ctr", label="up -d", label_at=(285, 80))
d.edge("ctr", "vol", label=T("writes its data", "写入数据"), label_at=(595, 80))
d.edge("ctr", "net", "b", "t", dashed=True, label=T("joins", "加入"), label_at=(470, 166))
d.note(640, 196, T("down: the container goes, the volume stays.", "down：容器没了，卷还在。"), italic=True)
d.note(640, 216, T("up -d: a new container finds the same data.", "up -d：新容器找到同样的数据。"), italic=True)
d.note(20, 300, T("A container is disposable, a volume is not.", "容器可以随时丢弃，卷不行。"), bold=True, color="#2E8B57")

# =====================================================================================================================
# COMPOSE.md — step 4: reading a port line and a volume line
# =====================================================================================================================

d = diagram("compose-04-ports-volumes", 1000, 420, T("Reading a port line and a volume line", "怎样读端口行和卷行"))
d.lane(16, 16, 968, 190, T('A PORT LINE   "127.0.0.1:8929:8929"', '端口行 "127.0.0.1:8929:8929"'))
d.node("br", 36, 56, 180, 60, "person", T("your browser", "你的浏览器"), "localhost:8929")
d.node("pc", 266, 56, 230, 60, "infra", "127.0.0.1 : 8929", T("address : port of this PC", "这台电脑的地址 : 端口"))
d.node("cp", 546, 56, 200, 60, "env", "8929", T("port in the container", "容器内的端口"))
d.node("gl", 796, 56, 170, 60, "infra", "applab-gitlab", None)
d.node("other", 36, 132, 180, 56, "danger", T("another computer", "另一台电脑"), T("on your network", "在你的网络上"))
d.edge("br", "pc")
d.edge("pc", "cp")
d.edge("cp", "gl")
d.edge("other", "pc", "r", ("b", 0.3), via=[(335, None)], color="red", dashed=True,
       label=T("refused: 127.0.0.1 = this PC only", "被拒绝：127.0.0.1 = 只有这台电脑"), label_at=(470, 172))
d.lane(16, 222, 968, 160, T("A VOLUME LINE   gitlab_data:/var/opt/gitlab", "卷行 gitlab_data:/var/opt/gitlab"))
d.node("c2", 36, 266, 230, 76, "env", "applab-gitlab", T("writes in the folder\n/var/opt/gitlab", "写入文件夹\n/var/opt/gitlab"))
d.node("v2", 346, 266, 250, 76, "store", "applab_gitlab_data", T("repos, database,\nregistry images", "仓库、数据库、\n镜像仓库中的镜像"))
d.edge("c2", "v2", color="green", label=T("really goes to", "实际写入"), label_at=(306, 296))
d.note(626, 286, T("Left of the colon: the volume (or a file of the PC).", "冒号左边：卷（或电脑上的一个文件）。"), italic=True)
d.note(626, 306, T("Right of the colon: the folder in the container.", "冒号右边：容器内的文件夹。"), italic=True)
d.note(626, 330, "/var/run/docker.sock:/var/run/docker.sock", italic=True)
d.note(626, 348, T("= a file of the PC, handed to the runner", "= 交给 runner 的一个电脑文件"), italic=True)
d.note(16, 408, T("Read a port line left to right: address of this PC : port of this PC : port in the container.",
                  "从左往右读端口行：这台电脑的地址 : 这台电脑的端口 : 容器内的端口。"), bold=True, color="#333")

# =====================================================================================================================
# COMPOSE.md — step 4: the root password, from .env to GitLab
# =====================================================================================================================

d = diagram("compose-05-env-password", 1000, 290, T("The root password: from .env to GitLab, once", "root 密码：从 .env 到 GitLab，只用一次"))
d.row(50, 80, 20, 30, [
    ("env", 220, "store", ".env", T("GITLAB_ROOT_PASSWORD=…\nnot in git (.gitignore)", "GITLAB_ROOT_PASSWORD=…\n不在 git 中（.gitignore）")),
    ("yml", 210, "store", "compose.yml", "${GITLAB_ROOT_PASSWORD}"),
    ("ctr", 220, "env", T("container environment", "容器的环境变量"), "GITLAB_ROOT_PASSWORD"),
    ("gl", 230, "infra", T("GitLab, first start only", "GitLab，仅首次启动"), T("creates the user root", "创建用户 root")),
])
d.edge("env", "yml", label=T("filled in", "填入"), label_at=(255, 44))
d.edge("yml", "ctr")
d.edge("ctr", "gl")
d.node("later", 730, 176, 250, 64, "danger", T("later changes to .env", "之后修改 .env"),
       T("change nothing", "什么都不会改变"))
d.edge("later", "gl", "t", ("b", 0.413), color="red", dashed=True)
d.note(20, 196, T("To change the password later: in GitLab, User settings ▸ Password.", "之后要改密码：在 GitLab 中，User settings ▸ Password。"),
       italic=True)
d.note(20, 218, T("docker compose config prints the file with .env filled in: never paste its output.",
                  "docker compose config 会打印填入了 .env 值的文件：绝不要粘贴它的输出。"), italic=True, color="#B42318")
d.note(20, 270, T("The password stays out of compose.yml and out of git.", "密码不在 compose.yml 中，也不在 git 中。"), bold=True,
       color="#2E8B57")

# =====================================================================================================================
# COMPOSE.md — step 5: the runner and the Docker socket
# =====================================================================================================================

d = diagram("compose-06-runner-socket", 1000, 420, T("The runner and the Docker socket: how a job reaches Docker",
                                                    "runner 和 Docker socket：作业怎样用到 Docker"))
d.node("gl", 20, 50, 230, 76, "infra", "applab-gitlab", "localhost:8929\nregistry localhost:5050")
d.node("rn", 340, 50, 230, 76, "infra", "applab-runner", "network_mode: host\nexecutor = \"docker\"")
d.edge("rn", "gl", "l", "r", label=T("asks for jobs", "领取作业"), label_at=(295, 80), step=1)
d.node("dk", 340, 186, 230, 76, "infra", T("Docker on this PC", "这台电脑上的 Docker"), "/var/run/docker.sock")
d.edge("rn", "dk", "b", "t", label=T("starts a job container", "启动一个作业容器"), label_at=(500, 162), step=2)
d.node("job", 650, 186, 330, 76, "app", T("job container", "作业容器"),
       T("the job's image · network host\ngets docker.sock too", "作业的镜像 · network host\n也拿到 docker.sock"))
d.edge("dk", "job", step=3)
d.node("img", 650, 320, 150, 64, "store", T("image pushed", "推送镜像"), "localhost:5050")
d.node("stk", 830, 320, 150, 64, "env", T("stacks started", "启动服务栈"), T("staging, lab,\nVM, gateway", "预发布、实验室、\n虚拟机、网关"))
d.edge("job", "img", ("b", 0.23), "t", color="green", label="docker build / push", label_at=(700, 298), step=4)
d.edge("job", "stk", ("b", 0.77), "t", color="green", step=4)
d.node("warn", 20, 300, 340, 84, "danger", T("docker.sock = all of Docker", "docker.sock = 整个 Docker"),
       T("fine in a lab with one user;\na real project uses separate,\nprotected runners", "在只有一个用户的实验环境中没问题；\n真实项目使用独立的、\n受保护的 runner"))
d.note(380, 330, T("network: host → localhost:8929", "network: host → localhost:8929"), italic=True)
d.note(380, 350, T("is GitLab for the runner and its jobs,", "对 runner 和它的作业来说就是 GitLab，"), italic=True)
d.note(380, 370, T("as for your browser.", "和你的浏览器一样。"), italic=True)

# =====================================================================================================================
# COMPOSE.md — step 8: the networks
# =====================================================================================================================

d = diagram("compose-07-networks", 1000, 600, T("The networks: who can reach whom, and by which name", "网络：谁能访问谁，用什么名字"))
d.lane(16, 16, 470, 316, T("applab_default  ·  made by Compose", "applab_default · 由 Compose 创建"))
d.node("gl", 36, 64, 200, 70, "infra", "applab-gitlab", T("reached by name\non this network", "在这个网络上\n用名字访问"))
d.node("mn", 266, 64, 200, 70, "store", "applab-minio", T("on two networks", "在两个网络上"))
d.node("my", 266, 228, 200, 70, "store", "applab-mysql", T("on two networks", "在两个网络上"))
d.lane(16, 348, 470, 150, T("the host's network  ·  network_mode: host", "主机网络 · network_mode: host"))
d.node("rn", 36, 394, 200, 70, "infra", "applab-runner", None)
d.node("jb", 266, 394, 200, 70, "app", T("job containers", "作业容器"), T("localhost:8929 = GitLab", "localhost:8929 = GitLab"))
d.lane(516, 16, 468, 150, T("app-s3  ·  name: app-s3", "app-s3 · name: app-s3"))
d.node("m2", 536, 64, 190, 70, "store", "applab-minio", T("alias: s3", "别名：s3"))
d.lane(516, 182, 468, 150, T("app-db  ·  name: app-db", "app-db · name: app-db"))
d.node("y2", 536, 228, 190, 70, "store", "applab-mysql", T("alias: mysql", "别名：mysql"))
d.node("bk", 770, 52, 194, 258, "app", T("the backs", "各个 back"),
       T("app-staging-back-1\napp-prod-demo-back-1\napp-prod-demo-back-2\napp-dev-back-1\n\non both networks\nexternal: true",
         "app-staging-back-1\napp-prod-demo-back-1\napp-prod-demo-back-2\napp-dev-back-1\n\n在两个网络上\nexternal: true"))
d.edge("bk", "m2", ("l", 0.182), "r", color="green")
d.edge("bk", "y2", ("l", 0.818), "r", color="green")
d.note(631, 152, "http://s3:9000", anchor="middle", italic=True, color="#1A8F4C")
d.note(631, 316, "mysql:3306", anchor="middle", italic=True, color="#1A8F4C")
d.edge("mn", "m2", dashed=True, color="purple", label=T("the same container", "同一个容器"), label_at=(501, 56))
d.edge("my", "y2", dashed=True, color="purple", label=T("the same container", "同一个容器"), label_at=(501, 220))
d.note(16, 528, T("Containers on the same network reach each other by name (or alias): http://s3:9000, mysql:3306.",
                  "同一个网络上的容器用名字（或别名）互相访问：http://s3:9000、mysql:3306。"), italic=True)
d.note(16, 550, T("name: app-s3 and name: app-db give fixed names without the applab_ prefix, so the deploy repo's stacks and",
                  "name: app-s3 和 name: app-db 给出不带 applab_ 前缀的固定名字，所以 deploy 仓库的服务栈和开发环境"), italic=True)
d.note(16, 570, T("the dev stack can join them with external: true: they use them, they never create or delete them.",
                  "可以用 external: true 加入它们：它们使用这两个网络，但从不创建或删除它们。"), italic=True)
d.note(16, 590, T("No front and no gateway is on app-s3 or app-db: only the backs reach the storage and the database.",
                  "app-s3 和 app-db 上没有 front，也没有网关：只有 back 能访问存储和数据库。"), italic=True)


# =====================================================================================================================
# COMPOSE.md — step 7: one MySQL server, one database and one user per environment
# =====================================================================================================================

d = diagram("compose-08-one-mysql", 1000, 430,
            T("One MySQL server, one database and one user per environment", "一台 MySQL 服务器，每个环境一个数据库和一个用户"))
d.node("bd", 20, 64, 230, 70, "app", "app-dev-back-1", T("user app_dev", "用户 app_dev"))
d.node("bs", 20, 164, 230, 70, "app", "app-staging-back-1", T("user app_staging", "用户 app_staging"))
d.node("bp", 20, 264, 230, 70, "app", "app-prod-demo-back-1, -2", T("user app_demo", "用户 app_demo"))
d.lane(300, 16, 390, 340, T("applab-mysql  ·  mysql:3306 on app-db", "applab-mysql · 在 app-db 上是 mysql:3306"))
d.node("dd", 330, 64, 330, 70, "store", T("database app_dev", "数据库 app_dev"),
       T("created by bootstrap.py dev", "由 bootstrap.py dev 创建"))
d.node("ds", 330, 164, 330, 70, "store", T("database app_staging", "数据库 app_staging"),
       T("Terraform · job storage:staging", "Terraform · 作业 storage:staging"))
d.node("dp", 330, 264, 330, 70, "store", T("database app_demo", "数据库 app_demo"),
       T("Terraform · job demo:infra", "Terraform · 作业 demo:infra"))
d.edge("bd", "dd", color="green")
d.edge("bs", "ds", color="green")
d.edge("bp", "dp", color="green")
d.node("root", 730, 64, 250, 110, "infra", "root",
       T("MYSQL_ROOT_PASSWORD (.env)\ncreates databases + users:\nTerraform via 127.0.0.1:3307,\nbootstrap.py for app_dev",
         "MYSQL_ROOT_PASSWORD（.env）\n创建数据库和用户：\nTerraform 经 127.0.0.1:3307，\nbootstrap.py 创建 app_dev"))
d.node("no", 730, 224, 250, 110, "danger", T("another env's database", "别的环境的数据库"),
       T("app_staging → app_demo:\nrefused (no GRANT)\nproved by storage:staging", "app_staging → app_demo：\n被拒绝（没有 GRANT）\n由 storage:staging 证明"))
d.note(20, 386, T("Each user has GRANT ALL on its own database only. A new lab <lab> gets the database and the user app_<lab>.",
                  "每个用户只对自己的数据库有 GRANT ALL。新实验室 <lab> 会得到数据库和用户 app_<lab>。"), italic=True)
d.note(20, 408, T("One server, one volume (applab_mysql_data): docker compose down -v in devops-lab deletes every database.",
                  "一台服务器，一个卷（applab_mysql_data）：在 devops-lab 中运行 docker compose down -v 会删除所有数据库。"),
       italic=True, color="#B42318")


if __name__ == "__main__":
    build.main()
