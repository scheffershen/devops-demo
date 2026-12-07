"""Draw the diagrams of the series docs/project/ (PROJECT, SYMFONY, NUXT, FIRST-CHANGE, in English and Chinese) and of
their cheatsheets, with the style and helpers of build.py.

    python docs/diagrams/project_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes ea-*.svg and ea-*.zh.svg next to this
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
# PROJECT, Step 3 — the four folders and what each one makes
# =====================================================================================================================

d = diagram("ea-01-four-folders", 1000, 420, T("Three repos and the quality documents: two build images, one deploys them",
                                               "三个仓库和质量文件：两个构建镜像，一个部署镜像"))
d.lane(16, 14, 560, 370, "prod\\")
d.node("back", 40, 50, 230, 64, "app", "back", T("the API · Symfony", "API · Symfony"))
d.node("front", 40, 160, 230, 64, "app", "front", T("the web site · Nuxt", "网站 · Nuxt"))
d.node("platform", 40, 280, 230, 64, "deploy", "platform", T("versions · labs · machines", "版本 · 实验室 · 机器"))
d.node("qualios", 320, 105, 230, 64, "skip", "qualios", "URS · FSPEC · TSPEC · RISKA")
d.node("reg", 640, 50, 340, 64, "store", T("GitLab registry", "GitLab 镜像仓库"), "back:sha-… · front:sha-… · e2e:sha-…")
d.node("staging", 640, 190, 340, 56, "env", "staging", T("every new pair, then the e2e tests", "每对新镜像，然后跑 e2e 测试"))
d.node("labs", 640, 300, 340, 56, "env", T("one VM per laboratory", "每个实验室一台 VM"), "cytokinetics · umg")
d.edge("back", "reg", "r", ("l", 0.3), via=[(300, None), (None, 69)], label=T("image", "镜像"), label_at=(590, 60), step=1,
       color="green")
d.edge("front", "reg", "r", ("l", 0.7), via=[(600, None), (None, 95)], step=1, color="green")
d.edge("platform", "staging", "r", "l", via=[(600, None), (None, 218)], label=T("deploys", "部署"), label_at=(590, 265),
       step=2)
d.edge("platform", "labs", "r", "l", via=[(None, 328)], step=3)
d.edge("reg", "staging", "b", "t", dashed=True, label="pull", label_at=(820, 160), step=2)
d.edge("qualios", "back", ("l", 0.3), "r", dashed=True, step=4)
d.edge("qualios", "front", ("l", 0.7), "r", dashed=True, label=T("requirement ids", "需求编号"), label_at=(280, 150), step=4)
d.note(20, 405, T("Green: an image is built and pushed. Dashed: the requirement ids of the URS are written in the code and the tests.",
                  "绿色：构建并推送镜像。虚线：URS 的需求编号写在代码和测试里。"), italic=True)


# =====================================================================================================================
# PROJECT, Step 5 — one click on the teams page
# =====================================================================================================================

d = diagram("ea-02-one-request", 1000, 430, T("One click on the teams page: the browser talks to the front, the front to the back",
                                              "在团队页面点一下：浏览器只和前端说话，前端再和后端说话"))
d.node("browser", 16, 160, 140, 64, "person", T("browser", "浏览器"), "…/compte/equipe")
d.lane(176, 14, 300, 350, T("FRONT · Nuxt", "前端 · Nuxt"))
d.node("page", 196, 50, 260, 64, "app", "equipe/index.vue", "TeamStore → teamsService")
d.node("proxy", 196, 230, 260, 64, "app", "/api-proxy/[...path]", T("+ the token from the cookie", "+ cookie 里的令牌"))
d.lane(500, 14, 300, 350, T("BACK · Symfony", "后端 · Symfony"))
d.node("fw", 520, 50, 260, 64, "infra", T("firewall + access_control", "防火墙 + access_control"), "JWT · ROLE_SECTION_COMPTE")
d.node("ctrl", 520, 150, 260, 56, "app", "TeamController::list()")
d.node("svc", 520, 240, 260, 64, "app", "TeamService::search()", "TeamRepository → SQL")
d.node("db", 830, 240, 150, 64, "store", "MySQL", T("table team", "表 team"))
d.edge("browser", "page", ("r", 0.3), "l", via=[(166, None), (None, 82)], step=1)
d.edge("page", "proxy", "b", "t", label="GET /api-proxy/admin/user/teams", label_at=(326, 172), step=2)
d.edge("proxy", "fw", "r", ("l", 0.7), via=[(488, None), (None, 95)], label="/api/v1/…", label_at=(488, 205), step=3)
d.edge("fw", "ctrl", "b", "t", step=4)
d.edge("ctrl", "svc", "b", "t", step=4)
d.edge("svc", "db", step=5)
d.edge("proxy", "browser", ("b", 0.5), ("b", 0.5), via=[(None, 335), (86, None)], color="green", dashed=True,
       label="{ success, data }", label_at=(240, 352), step=6)
d.note(20, 412, T("Numbers: the order of the trip. Green: the JSON going back. The back has no address the browser can reach.",
                  "数字：路程的顺序。绿色：返回的 JSON。后端没有浏览器能访问的地址。"), italic=True)


# =====================================================================================================================
# PROJECT, Step 6 — one laboratory, one VM, four containers
# =====================================================================================================================

d = diagram("ea-03-one-instance", 1000, 420, T("One laboratory = one VM with four containers, one database and one bucket",
                                               "一个实验室 = 一台 VM：四个容器、一个数据库、一个存储桶"))
d.node("user", 16, 60, 140, 64, "person", T("a user", "一个用户"), "https://<lab>…")
d.node("fw", 190, 60, 170, 64, "infra", "pfSense · HAProxy", T("HTTPS ends here", "HTTPS 在这里结束"))
d.lane(390, 14, 420, 360, T("THE VM OF ONE LABORATORY", "一个实验室的 VM"))
d.node("front", 410, 60, 170, 64, "app", "front", T("port 80 · one door", "80 端口 · 唯一的门"))
d.node("back", 620, 60, 170, 64, "app", "back", "/api/v1")
d.node("cron", 410, 270, 170, 64, "deploy", "cron", T("the back's image", "后端的镜像"))
d.node("db", 620, 270, 170, 64, "store", "db", "mysql:8.4.13")
d.node("s3", 840, 160, 140, 64, "store", "S3", "ea-<lab>-media")
d.edge("user", "fw", step=1)
d.edge("fw", "front", step=1)
d.edge("front", "back", step=2)
d.edge("back", "db", ("b", 0.4), ("t", 0.4), step=3)
d.edge("back", "s3", "r", ("t", 0.5), via=[(910, None)], dashed=True, label=T("files", "文件"), label_at=(905, 120), step=3)
d.edge("cron", "db", step=4, color="purple")
d.edge("cron", "s3", ("b", 0.5), ("b", 0.5), via=[(None, 355), (910, None)], dashed=True, color="purple", step=4)
d.note(20, 405, T("Purple: the scheduled tasks and e-mails, started only when the laboratory's e-mails are on. Dashed: files in S3.",
                  "紫色：定时任务和邮件，只在实验室开启邮件后才启动。虚线：S3 里的文件。"), italic=True)


# =====================================================================================================================
# PROJECT, Step 7 — from a commit to a laboratory
# =====================================================================================================================

d = diagram("ea-04-commit-to-lab", 1000, 440, T("From a commit to a laboratory: automatic up to the staging, a person after it",
                                                "从一次提交到一个实验室：到预发布为止是自动的，之后由人来决定"))
d.lane(16, 14, 968, 150, T("AUTOMATIC", "自动"))
d.node("mr", 36, 56, 170, 64, "person", T("merge request", "合并请求"), T("feat/… → dev", "feat/… → dev"))
d.node("pipe", 236, 56, 200, 64, "app", T("pipeline of back / front", "back / front 的流水线"), T("tests · image sha-…", "测试 · 镜像 sha-…"))
d.node("bump", 466, 56, 200, 64, "deploy", "staging:bump", "platform/staging.yml")
d.node("stg", 696, 56, 268, 64, "env", "staging", T("deploy · end-to-end tests", "部署 · 端到端测试"))
d.lane(16, 190, 968, 200, T("BY A PERSON", "由人来做"))
d.node("rel", 696, 236, 268, 64, "deploy", "releases/x.y.z.yml", T("a tested pair", "一对测试过的镜像"))
d.node("inst", 406, 236, 260, 64, "deploy", "clients/<lab>/instance.yml", "release: x.y.z")
d.node("btn", 196, 236, 180, 64, "person", "<lab>:lancer", T("one click", "点一下"))
d.node("lab", 36, 236, 130, 64, "env", T("the lab's VM", "实验室的 VM"))
d.edge("mr", "pipe", step=1)
d.edge("pipe", "bump", step=2, color="green")
d.edge("bump", "stg", step=3)
d.edge("stg", "rel", "b", "t", label=T("when it is good", "测试通过后"), label_at=(900, 180), step=4)
d.edge("rel", "inst", "l", "r", step=5)
d.edge("inst", "btn", "l", "r", step=6)
d.edge("btn", "lab", "l", "r", step=7, color="green")
d.note(20, 330, T("Terraform makes the VM and the bucket, Ansible prepares it, a job migrates the database and starts the containers.",
                  "Terraform 创建 VM 和存储桶，Ansible 准备它，再由一个作业迁移数据库并启动容器。"))
d.note(20, 425, T("Green: the same image, built once, goes on unchanged. Nothing reaches a laboratory without a person.",
                  "绿色：同一个镜像，只构建一次，原样往下走。没有人点击，任何东西都到不了实验室。"), italic=True)


# =====================================================================================================================
# SYMFONY, Step 1 — the five layers of the back
# =====================================================================================================================

d = diagram("ea-05-back-layers", 1000, 420, T("Every request crosses the same layers: security, controller, service, repository, entity",
                                              "每个请求都穿过同样的几层：安全、控制器、服务、仓库、实体"))
d.node("req", 16, 50, 140, 64, "person", T("a request", "一个请求"), "GET /api/v1/…")
d.node("kernel", 186, 50, 180, 64, "infra", T("kernel", "内核"), "public/index.php")
d.node("sec", 396, 50, 200, 64, "infra", T("security", "安全"), "firewall · access_control")
d.node("ctrl", 626, 50, 180, 64, "app", T("controller", "控制器"), "src/Controller")
d.node("out", 836, 50, 148, 64, "env", "JSON", "{ success, data }")
d.node("no", 396, 150, 200, 50, "danger", "401 · 403", T("no token · wrong role", "没有令牌 · 角色不对"))
d.node("svc", 626, 260, 180, 64, "app", T("service", "服务"), T("src/Service · the rules", "src/Service · 业务规则"))
d.node("repo", 396, 260, 200, 64, "app", T("repository", "仓库"), T("src/Repository · the SQL", "src/Repository · SQL"))
d.node("ent", 186, 260, 180, 64, "store", T("entity", "实体"), T("src/Entity · = a table", "src/Entity · = 一张表"))
d.node("db", 16, 260, 140, 64, "store", "MySQL")
d.edge("req", "kernel", step=1)
d.edge("kernel", "sec", step=2)
d.edge("sec", "no", "b", "t", color="red", dashed=True, step=3)
d.edge("sec", "ctrl", label="ok", label_at=(611, 72), step=3)
d.edge("ctrl", "svc", "b", "t", step=4)
d.edge("svc", "repo", "l", "r", step=5)
d.edge("repo", "ent", "l", "r", step=6)
d.edge("ent", "db", "l", "r", label="Doctrine", label_at=(171, 250), step=6)
d.edge("ctrl", "out", color="green", step=7)
d.note(20, 370, T("A rule broken in the service (EQP 01, a duplicate…) also stops the trip: 422, in the same JSON envelope.",
                  "服务里的规则不满足（EQP 01、重名……）也会中止：返回 422，仍是同样的 JSON 外壳。"))
d.note(20, 405, T("Red: refused before any code of the project runs. Green: the answer the front receives.",
                  "红色：在项目的任何代码运行之前就被拒绝。绿色：前端收到的回答。"), italic=True)


# =====================================================================================================================
# SYMFONY, Step 3 — the back on your PC
# =====================================================================================================================

d = diagram("ea-06-back-on-pc", 1000, 430, T("The back on your PC: a database, the API and throw-away containers on one network",
                                             "你电脑上的后端：一个数据库、API 和用完即删的容器，在同一个网络里"))
d.node("you", 16, 60, 150, 64, "person", T("you", "你"), "PowerShell · curl")
d.node("files", 16, 270, 150, 64, "store", "$HOME\\ea-tut", "tut.env · jwt\\")
d.lane(200, 14, 560, 370, T("DOCKER NETWORK ea-tut", "Docker 网络 ea-tut"))
d.node("back", 230, 60, 240, 64, "app", "ea-tut-back", T("ea-back:tut · 127.0.0.1:8080", "ea-back:tut · 127.0.0.1:8080"))
d.node("cmd", 230, 270, 240, 64, "deploy", "docker run --rm …", "php bin/console <cmd>")
d.node("db", 520, 165, 220, 64, "store", "ea-tut-db", "mysql:8.4.13 · ea/ea/ea")
d.node("img", 800, 60, 184, 64, "infra", T("image ea-back:tut", "镜像 ea-back:tut"), T("built from prod\\back", "由 prod\\back 构建"))
d.edge("you", "back", label=":8080", label_at=(185, 80), step=1)
d.edge("back", "db", "r", ("t", 0.3), via=[(586, None)], label="DATABASE_URL", label_at=(640, 110), step=2)
d.edge("you", "cmd", ("b", 0.3), ("t", 0.3), via=[(None, 200), (302, None)], dashed=True, step=3)
d.edge("cmd", "db", ("r", 0.25), ("b", 0.3), via=[(586, None)], label=T("migrate · init", "迁移 · 初始化"), label_at=(640, 275),
       step=3)
d.edge("files", "cmd", color="purple", dashed=True, label="--env-file · -v", label_at=(185, 260), step=4)
d.edge("img", "back", "l", "r", dashed=True, label=T("runs", "运行"), label_at=(635, 82), step=0)
d.edge("img", "cmd", "b", ("r", 0.75), via=[(None, 318)], dashed=True, step=0)
d.note(20, 405, T("Purple: the settings and keys stay in a folder outside any repo; both containers read them. Every console command is a fresh container.",
                  "紫色：设置和密钥放在任何仓库之外的文件夹里，两种容器都读取它们。每条控制台命令都是一个新容器。"), italic=True)


# =====================================================================================================================
# NUXT, Step 1 — from a page to the back
# =====================================================================================================================

d = diagram("ea-07-front-layers", 1000, 430, T("The front: a page asks a store, the store a service, and the front's own server calls the back",
                                               "前端：页面问 store，store 问 service，最后由前端自己的服务器去调用后端"))
d.lane(16, 14, 640, 180, T("IN THE BROWSER (FIRST ON THE SERVER, SSR)", "在浏览器里（第一次在服务器上，SSR）"))
d.node("page", 36, 56, 180, 64, "app", T("page", "页面"), "pages/…/equipe/index.vue")
d.node("store", 246, 56, 170, 64, "app", "store", "stores/TeamStore.ts")
d.node("svc", 446, 56, 190, 64, "app", "service", "services/teamsService.ts")
d.node("api", 446, 230, 190, 64, "app", "$api", "plugins/api.ts")
d.lane(16, 210, 640, 170, T("FRONT'S SERVER (NITRO)", "前端的服务器（Nitro）"))
d.node("proxy", 36, 270, 300, 64, "app", "server/routes/api-proxy/[...path].ts", T("+ the token from the cookie", "+ cookie 里的令牌"))
d.node("back", 690, 270, 290, 64, "env", "back", "API_BASE = http://…/api/v1/")
d.node("ui", 690, 56, 290, 64, "infra", T("Tairo components", "Tairo 组件"), T("used by every page · layers/tairo", "每个页面都用 · layers/tairo"))
d.edge("page", "store", step=1)
d.edge("store", "svc", step=2)
d.edge("svc", "api", "b", "t", label="apiService", label_at=(590, 175), step=3)
d.edge("api", "proxy", "l", "r", label="/api-proxy/…", label_at=(390, 255), step=4)
d.edge("proxy", "back", "r", "l", via=[(None, 302)], label="Authorization: Bearer …", label_at=(800, 360), step=5)
d.note(20, 415, T("The page shows, the store keeps, the service calls. Only the server, at the bottom, knows the back's address.",
                  "页面负责显示，store 负责保存，service 负责调用。只有下面的服务器知道后端的地址。"), italic=True)


# =====================================================================================================================
# NUXT, Step 4 — signing in
# =====================================================================================================================

d = diagram("ea-08-session-cookie", 1000, 440, T("Signing in: the tokens stop at the front's server and go into HttpOnly cookies",
                                                 "登录：令牌停在前端的服务器上，放进 HttpOnly cookie"))
d.node("browser", 16, 150, 170, 80, "person", T("browser", "浏览器"), T("sees no token", "看不到任何令牌"))
d.node("proxy", 370, 150, 260, 80, "app", T("front's server", "前端的服务器"), "/api-proxy/[...path]")
d.node("back", 814, 150, 170, 80, "env", "back", "/api/v1/login_check")
d.edge("browser", "proxy", ("r", 0.2), ("l", 0.2), label="POST /api-proxy/login_check", label_at=(278, 135), step=1)
d.edge("proxy", "back", ("r", 0.2), ("l", 0.2), label=T("username · password", "用户名 · 密码"), label_at=(722, 135), step=2)
d.edge("back", "proxy", ("l", 0.8), ("r", 0.8), color="green", label="{ token, refresh_token }", label_at=(722, 260), step=3)
d.edge("proxy", "browser", ("l", 0.8), ("r", 0.8), color="green",
       label=T("Set-Cookie: ea_at · ea_rt · ea_rm  —  body {}", "Set-Cookie: ea_at · ea_rt · ea_rm  —  正文 {}"),
       label_at=(278, 260), step=4)
d.node("later", 16, 320, 614, 50, "infra", T("every later call: the cookie goes with it, the server adds Authorization: Bearer …",
                                             "之后每次调用：cookie 自动带上，服务器加上 Authorization: Bearer …"))
d.edge("later", "back", "r", ("b", 0.5), via=[(899, None)], dashed=True, step=5)
d.note(20, 60, T("HttpOnly: no JavaScript can read the cookie. SameSite=Strict: no other site can send it. Secure: HTTPS only (production).",
                 "HttpOnly：任何 JavaScript 都读不到 cookie。SameSite=Strict：其他网站发不出它。Secure：只走 HTTPS（生产环境）。"))
d.note(20, 425, T("Green: the tokens come back from the back and stop at the front's server; the browser gets cookies and an empty body.",
                  "绿色：令牌从后端返回，停在前端的服务器；浏览器只得到 cookie 和空的正文。"), italic=True)


# =====================================================================================================================
# FIRST-CHANGE — one small change, eight files, two repos
# =====================================================================================================================

d = diagram("ea-09-team-code", 1000, 440, T("A first change: a team code crosses eight files in two repos",
                                            "第一次修改：团队代码穿过两个仓库里的八个文件"))
d.lane(16, 14, 470, 340, "front")
d.node("form", 36, 56, 210, 64, "app", "create.vue", T("an input, 20 characters", "一个输入框，最多 20 个字符"))
d.node("types", 266, 56, 200, 64, "app", "types/team.ts", "code?: string | null")
d.node("i18n", 36, 250, 210, 64, "store", "accounts.json", T("3 keys, fr and en", "3 个键，fr 和 en"))
d.node("list", 266, 250, 200, 64, "app", "index.vue", T("a column « Code »", "一列 « Code »"))
d.lane(514, 14, 470, 340, "back")
d.node("ent", 534, 56, 210, 64, "app", "Team.php", "Column · Length · Groups")
d.node("mig", 764, 56, 200, 64, "store", "Version2026…php", "ALTER TABLE team ADD code")
d.node("db", 764, 150, 200, 56, "store", "MySQL", "team.code")
d.node("repo", 534, 250, 210, 64, "app", "TeamRepository", T("sort and filter by code", "按 code 排序和过滤"))
d.node("test", 764, 250, 200, 64, "app", "TeamWriteRoutesTest", "201 · 422")
d.edge("form", "ent", ("b", 0.5), ("b", 0.5), via=[(None, 180), (639, None)], label='POST {"code":"VAL"}', label_at=(390, 172), step=1)
d.edge("ent", "mig", label="diff", label_at=(754, 50), step=2)
d.edge("mig", "db", "b", "t", label="migrate", label_at=(910, 138), step=3)
d.edge("repo", "list", "l", "r", color="green", label="GET · team_list", label_at=(500, 340), step=4)
d.edge("test", "db", "t", "b", dashed=True, color="purple", step=5)
d.edge("types", "form", "l", "r", dashed=True, step=0)
d.edge("i18n", "list", "r", "l", dashed=True, step=0)
d.note(20, 385, T("Ship the back first: a back without the column answers 201 to the new form and silently drops the code.",
                  "先发布后端：没有这一列的后端对新表单回答 201，却悄悄丢掉 code。"))
d.note(20, 425, T("Green: the code comes back in the list. Purple: the functional test checks the column for real, on a test database.",
                  "绿色：code 回到列表里。紫色：功能测试在测试数据库上真正检查这一列。"), italic=True)


if __name__ == "__main__":
    build.main()
