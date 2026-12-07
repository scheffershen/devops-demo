"""Draw the diagrams of docs/local/DEV(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/dev_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes dev-*.svg and dev-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# DEV.md — what runs, and what you reach from your PC
# =====================================================================================================================

d = diagram("dev-01-what-runs", 1000, 550, T("The dev stack: your folders, run in containers", "开发环境：你的文件夹，在容器里运行"))
d.lane(240, 20, 740, 320, T("app-dev — docker compose up -d, in repos/", "app-dev — 在 repos/ 中运行 docker compose up -d"), align="right")
d.node("you", 20, 30, 200, 84, "person", T("you, in your editor", "你，在编辑器里"), "repos/front\nrepos/back")
d.node("browser", 20, 150, 200, 80, "person", T("browser", "浏览器"), "localhost:3000\nlocalhost:8000")
d.node("front", 270, 150, 170, 80, "app", "front", "node server.js\n:3000")
d.node("back", 600, 150, 170, 80, "app", "back", "php -S :80\n→ 127.0.0.1:8000")
d.node("migrate", 350, 250, 160, 70, "app", "migrate", T("tables, once", "建表，一次"))
d.node("boot", 20, 376, 200, 68, "deploy", "bootstrap.py dev",
       T("in devops-lab/, once:\napp_dev, app-dev-media", "在 devops-lab/ 中，一次：\napp_dev、app-dev-media"))
d.lane(240, 360, 740, 130)
d.note(254, 474, T("the lab's shared services — devops-lab/compose.yml", "实验环境的共用服务 — devops-lab/compose.yml"),
       size=12.5, color="#5A5A6A", bold=True)
d.node("mysql", 270, 380, 300, 60, "store", "applab-mysql", T("database app_dev · 127.0.0.1:3307", "数据库 app_dev · 127.0.0.1:3307"))
d.node("minio", 690, 380, 260, 60, "store", "applab-minio", T("bucket app-dev-media · :9000", "存储桶 app-dev-media · :9000"))
d.edge("you", "back", ("r", 0.3), "t", via=[(685, None)], color="purple", dashed=True,
       label="./back → /app", label_at=(685, 120))
d.edge("you", "front", ("r", 0.7), "t", via=[(355, None)], color="purple", dashed=True,
       label="./front → /app", label_at=(355, 130))
d.edge("browser", "front")
d.edge("front", "back")
d.edge("back", "mysql", ("b", 0.3), "r", via=[(None, 410)], label="mysql:3306", label_at=(618, 346))
d.edge("back", "minio", ("b", 0.7), ("t", 0.1115), label="s3:9000", label_at=(752, 346))
d.edge("migrate", "mysql", "b", ("t", 0.5), dashed=True)
d.edge("boot", "mysql", color="green", dashed=True)
d.edge("boot", "minio", "b", "b", via=[(None, 458), (820, None)], color="green", dashed=True)
d.note(20, 518, T("Your edits reach the containers at once: the folders are mounted, not copied. The stack publishes only 3000 and 8000.",
                  "你的修改立刻到达容器：文件夹是挂载的，不是复制的。这组容器只发布 3000 和 8000。"), italic=True)
d.note(20, 538, T("Its data is on the shared services, with a user that opens app_dev and a key that opens app-dev-media, nothing else.",
                  "它的数据在共用服务上，用户只能打开 app_dev，key 只能打开 app-dev-media，别的都打不开。"), italic=True)


# =====================================================================================================================
# DEV.md — the start order
# =====================================================================================================================

d = diagram("dev-02-start-order", 1000, 230, T("docker compose up: each service waits for the one before", "docker compose up：每个服务都等前一个"))
d.note(20, 36, T("Before, in devops-lab/: docker compose up -d mysql minio, then python bootstrap.py dev (app_dev, app-dev-media).",
                 "之前，在 devops-lab/ 中：docker compose up -d mysql minio，然后 python bootstrap.py dev（app_dev、app-dev-media）。"), italic=True)
d.node("migrate", 20, 60, 260, 80, "app", "migrate", T("php bin/migrate.php\nexits with 0", "php bin/migrate.php\n以 0 退出"))
d.node("back", 380, 60, 240, 80, "app", "back", T("healthy:\n/api/v1/health", "健康：\n/api/v1/health"))
d.node("front", 720, 60, 260, 80, "env", "front", T("starts\nlocalhost:3000", "启动\nlocalhost:3000"))
d.edge("migrate", "back", label="exit 0", label_at=(330, 90))
d.edge("back", "front", label="healthy", label_at=(670, 90))
d.note(20, 190, T("If migrate fails (exit 1 or 2), back and front do not start: docker compose logs migrate tells why.",
                  "如果 migrate 失败（退出码 1 或 2），back 和 front 都不会启动：docker compose logs migrate 会说明原因。"),
       bold=True, color="#D0342C")
d.note(20, 212, T("depends_on + condition: service_completed_successfully, service_healthy. The image is built once, for migrate and back.",
                  "depends_on + condition：service_completed_successfully、service_healthy。镜像只构建一次，migrate 和 back 共用。"),
       italic=True)


# =====================================================================================================================
# DEV.md — the back: your folder over the image
# =====================================================================================================================

d = diagram("dev-03-back-mount", 1000, 330, T("The back: your folder, mounted over the image", "back：你的文件夹，挂载在镜像之上"))
d.node("img", 20, 40, 290, 90, "infra", T("image app-dev-back", "镜像 app-dev-back"),
       T("built from back/Dockerfile\nPHP 8.3 + pdo_mysql, the CMD\n/app = a copy, made at build", "由 back/Dockerfile 构建\nPHP 8.3 + pdo_mysql，CMD\n/app = 构建时做的副本"))
d.node("dir", 20, 190, 290, 90, "person", T("repos/back on your PC", "你电脑上的 repos/back"),
       T("the files you edit", "你编辑的文件"))
d.node("ctr", 450, 110, 240, 100, "app", T("container back", "容器 back"),
       T("/app = your folder\n(the copy is hidden)", "/app = 你的文件夹\n（副本被遮住）"))
d.node("php", 740, 110, 240, 100, "env", T("every request", "每个请求"),
       T("php reads src/*.php\nagain → live", "php 重新读取 src/*.php\n→ 立即生效"))
d.edge("img", "ctr", "r", ("l", 0.3), via=[(370, None), (None, 140)], label=T("PHP, CMD", "PHP、CMD"), label_at=(410, 133))
d.edge("dir", "ctr", "r", ("l", 0.7), via=[(370, None), (None, 180)], color="purple", dashed=True,
       label="./back:/app", label_at=(410, 198))
d.edge("ctr", "php", color="green")
d.note(20, 310, T("A code change needs nothing. A Dockerfile change (a new PHP extension) needs docker compose up -d --build.",
                  "改代码什么都不用做。改 Dockerfile（比如新的 PHP 扩展）需要 docker compose up -d --build。"), italic=True)


# =====================================================================================================================
# DEV.md — the front: why the loop, and how it works
# =====================================================================================================================

d = diagram("dev-04-front-watch", 1000, 440, T("The front restarts by itself: a loop that compares file times", "front 自己重启：一个比较文件时间的循环"))
d.lane(20, 20, 960, 120, T("node --watch (not used): waits for a file event", "node --watch（未使用）：等待文件事件"))
d.node("save", 40, 60, 190, 60, "person", T("you save render.js", "你保存 render.js"), None)
d.node("win", 280, 60, 200, 60, "infra", T("Windows folder", "Windows 文件夹"), "D:\\…\\repos\\front")
d.node("dd", 530, 60, 190, 60, "infra", "Docker Desktop", "bind mount")
d.node("noev", 770, 60, 190, 60, "danger", T("no event arrives", "没有事件到达"), T("node never restarts", "node 从不重启"))
d.edge("save", "win", step=1)
d.edge("win", "dd", step=2)
d.edge("dd", "noev", color="red", dashed=True, step=3)
d.lane(20, 160, 960, 225, T("the loop of the compose file: runs every second", "compose 文件里的循环：每秒运行一次"))
d.node("snap", 40, 215, 220, 80, "app", "snap()", T("names + times of *.js\n→ md5sum", "*.js 的名字 + 时间\n→ md5sum"))
d.node("q", 310, 195, 180, 120, "infra", T("changed?", "变了？"), None, shape="diamond")
d.node("restart", 560, 200, 210, 70, "env", T("restart node", "重启 node"), "kill $pid\nnode server.js &")
d.node("sleep", 560, 300, 210, 60, "infra", "sleep 1", None)
d.edge("snap", "q", step=4)
d.edge("q", "restart", "r", "l", via=[(525, None), (None, 235)], color="green", label=T("yes", "是"), label_at=(537, 228), step=5)
d.edge("q", "sleep", "b", "l", via=[(None, 330)], label=T("no", "否"), label_at=(480, 323), step=5)
d.edge("restart", "sleep", "b", "t", step=6)
d.edge("sleep", "snap", "b", "b", via=[(None, 375), (150, None)], step=7)
d.note(800, 230, T("about 1 s after", "保存后"), italic=True)
d.note(800, 248, T("you save", "大约 1 秒"), italic=True)
d.note(20, 410, T("Docker Desktop does not pass the file events of a Windows folder into a Linux container; reading the times always works.",
                  "Docker Desktop 不会把 Windows 文件夹的文件事件传进 Linux 容器；读取文件时间则总是可行。"), italic=True)
d.note(20, 430, T("init: true puts a tiny init in front of the loop: docker compose stop ends the loop and node at once.",
                  "init: true 在循环前面放一个很小的 init：docker compose stop 会立刻结束循环和 node。"), italic=True)


# =====================================================================================================================
# DEV.md — what each command keeps
# =====================================================================================================================

d = diagram("dev-05-lifecycle", 1000, 440, T("What each command keeps", "每个命令保留什么"))
rows = [
    ("up", "env", "docker compose up -d", None, T("creates what is missing, starts it", "创建缺少的部分，并启动"),
     T("runs migrate again: nothing to do when the database is up to date",
       "再次运行 migrate：数据库已是最新时什么都不做")),
    ("stop", "infra", "docker compose stop", None, T("stops the containers", "停止容器"),
     T("containers, data, image: all kept", "容器、数据、镜像：全部保留")),
    ("down", "infra", "docker compose down", None, T("removes the containers and the network", "删除容器和网络"),
     T("the data (app_dev, app-dev-media) is kept, on the shared services", "数据（app_dev、app-dev-media）保留，在共用服务上")),
    ("reset", "danger", T("reset (Step 9)", "重置（第 9 步）"), "DROP DATABASE · mc rm\nbootstrap.py dev",
     T("deletes the dev data", "删除开发数据"),
     T("empty database, empty bucket at the next up", "下次 up 时：空数据库、空存储桶")),
    ("build", "app", "docker compose up -d --build", None, T("builds the back image again", "重新构建 back 镜像"),
     T("only after a change of back/Dockerfile", "只在 back/Dockerfile 改动之后")),
]
for i, (nid, kind, cmd, cmd_sub, what, keeps) in enumerate(rows):
    y = 30 + i * 72
    d.node(nid + "c", 20, y, 320, 56, "person", cmd, cmd_sub)
    d.node(nid + "r", 400, y, 580, 56, kind, what, keeps)
    d.edge(nid + "c", nid + "r", color="red" if kind == "danger" else "default")
d.note(20, 402, T("Your code is never in a volume: it stays in repos/, whatever you run.",
                  "你的代码从不在卷里：无论运行什么命令，它都留在 repos/ 中。"), italic=True, bold=True, color="#2E8B57")
d.note(20, 424, T("down -v here deletes nothing more: the stack has no volume. Never run down -v in devops-lab/: it deletes the shared data.",
                  "在这里 down -v 不会多删除任何东西：这组容器没有卷。永远不要在 devops-lab/ 中运行 down -v：它会删除共用的数据。"),
       italic=True, color="#B42318")


# =====================================================================================================================
# DEV.md — step 4: one user, one database; one key, one bucket
# =====================================================================================================================

d = diagram("dev-06-own-door", 1000, 400, T("Shared services, separate doors: the dev stack opens its own data only",
                                             "共用服务，各自的门：开发环境只能打开自己的数据"))
d.node("back", 20, 135, 210, 100, "app", T("the dev stack's back", "开发环境的 back"), T("user app_dev\nkey app-dev", "用户 app_dev\nkey app-dev"))
d.lane(300, 20, 680, 150, T("applab-mysql — one database per environment, one user each", "applab-mysql — 每个环境一个数据库，各有一个用户"))
d.node("db_dev", 320, 62, 200, 76, "env", "app_dev", T("user app_dev: all", "用户 app_dev：全部"))
d.node("db_stg", 540, 62, 200, 76, "skip", "app_staging", T("app_dev: ERROR 1044\naccess denied", "app_dev：ERROR 1044\n拒绝访问"))
d.node("db_demo", 760, 62, 200, 76, "skip", "app_demo", T("app_dev: ERROR 1044\naccess denied", "app_dev：ERROR 1044\n拒绝访问"))
d.lane(300, 196, 680, 150, T("applab-minio — one bucket per environment, one key each", "applab-minio — 每个环境一个存储桶，各有一个 key"))
d.node("b_dev", 320, 238, 200, 76, "env", "app-dev-media", T("key app-dev: all", "key app-dev：全部"))
d.node("b_stg", 540, 238, 200, 76, "skip", "app-staging-media", T("app-dev:\naccess denied", "app-dev：\n拒绝访问"))
d.node("b_demo", 760, 238, 200, 76, "skip", "app-demo-media", T("app-dev:\naccess denied", "app-dev：\n拒绝访问"))
d.edge("back", "db_dev", ("r", 0.25), "l", via=[(270, None), (None, 100)], color="green", label="mysql:3306", label_at=(270, 128))
d.edge("back", "b_dev", ("r", 0.75), "l", via=[(270, None), (None, 276)], color="green", label="s3:9000", label_at=(270, 250))
d.note(20, 372, T("The back and the front hold the dev user and key only: even a bug in your code cannot touch staging's or the lab's data.",
                  "back 和 front 只持有开发用户和 key：即使你的代码有 bug，也碰不到预发布环境或实验室的数据。"), italic=True)
d.note(20, 392, T("The root logins stay inside applab-mysql and applab-minio: bootstrap.py dev uses them there, to create app_dev and app-dev-media.",
                  "root 登录只留在 applab-mysql 和 applab-minio 里面：bootstrap.py dev 在那里用它们创建 app_dev 和 app-dev-media。"), italic=True)


# =====================================================================================================================
# DEV.md — step 8: I changed a file; what now?
# =====================================================================================================================

d = diagram("dev-07-after-a-change", 1000, 430, T("I changed a file: what do I do to see it?", "我改了一个文件：怎样才能看到效果？"))
rows = [
    ("php", "env", "repos/back/src/*.php", T("nothing: reload the page", "什么都不用做：刷新页面"),
     T("PHP reads the files at every request", "PHP 每个请求都读取文件")),
    ("js", "env", "repos/front/*.js, lib/*.js", T("wait about 1 s, then reload", "等大约 1 秒，再刷新"),
     T("the loop restarts Node: logs say change seen", "循环会重启 Node：日志显示 change seen")),
    ("sql", "app", "repos/back/migrations/*.sql", "docker compose up -d",
     T("migrate runs again and applies the new file", "migrate 再次运行，应用新文件")),
    ("dock", "app", "repos/back/Dockerfile", "docker compose up -d --build",
     T("the image app-dev-back is built again", "重新构建镜像 app-dev-back")),
    ("yml", "app", "repos/docker-compose.yml", "docker compose up -d",
     T("Compose recreates only the services that changed", "Compose 只重建改动过的服务")),
]
for i, (nid, kind, what, todo, why) in enumerate(rows):
    y = 30 + i * 72
    d.node(nid + "c", 20, y, 320, 56, "person", what, None)
    d.node(nid + "r", 400, y, 580, 56, kind, todo, why)
    d.edge(nid + "c", nid + "r")
d.note(20, 412, T("Green: nothing to type. Blue: one command, in repos/. Then run the tests (Step 8) before you commit.",
                  "绿色：什么都不用输入。蓝色：一条命令，在 repos/ 中运行。提交之前再运行测试（第 8 步）。"), italic=True, bold=True, color="#2E8B57")


if __name__ == "__main__":
    build.main()
