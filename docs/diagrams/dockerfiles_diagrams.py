"""Draw the eight diagrams of docs/local/DOCKERFILES(.zh).md and of its cheatsheet, with the style and helpers of
build.py.

    python docs/diagrams/dockerfiles_diagrams.py

Kept apart from build.py so the two can be edited at the same time. Writes df-*.svg and df-*.zh.svg next to this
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
# Step 1 — from a Dockerfile to a running container
# =====================================================================================================================

d = diagram("df-01-build-run", 1000, 380, T("From a Dockerfile to a running container",
                                            "从一个 Dockerfile 到一个运行中的容器"))
d.node("df", 20, 40, 200, 64, "deploy", "Dockerfile", T("the recipe", "配方"))
d.node("ctx", 20, 180, 200, 64, "env", T("the build context", "构建上下文"), T("a folder − .dockerignore",
                                                                              "文件夹 − .dockerignore"))
d.node("build", 280, 110, 180, 64, "app", "docker build", "-t name:tag")
d.node("img", 520, 110, 170, 64, "store", T("an image", "一个镜像"), T("layers, read-only", "层，只读"))
d.node("reg", 520, 260, 170, 56, "infra", T("a registry", "镜像仓库"), "push · pull")
d.node("run", 750, 40, 230, 64, "app", "docker run", T("+ env · ports · volumes", "+ 环境变量 · 端口 · 卷"))
d.node("ctr", 750, 180, 230, 64, "env", T("a container", "一个容器"), T("a running copy of the image", "镜像的一个运行副本"))
d.edge("df", "build", "r", ("l", 0.3), via=[(245, None), (None, 129)], step=1)
d.edge("ctx", "build", "r", ("l", 0.7), via=[(245, None), (None, 155)], label=T("sent to Docker", "发给 Docker"),
       label_at=(305, 205), step=1)
d.edge("build", "img", color="green", step=2)
d.edge("img", "run", ("r", 0.3), "l", via=[(720, None), (None, 72)], step=3)
d.edge("img", "reg", "b", "t", dashed=True, label="docker push", label_at=(650, 220), step=3)
d.edge("run", "ctr", "b", "t", color="green", step=4)
d.note(20, 350, T("One image, many containers: staging and production run the same image with other environment variables.",
                  "一个镜像，多个容器：预发布和生产运行同一个镜像，只是环境变量不同。"), italic=True)


# =====================================================================================================================
# Step 4 — layers and the cache
# =====================================================================================================================

d = diagram("df-02-layers", 1000, 470, T("Each step is kept in the cache; a change rebuilds that step and every step after it",
                                         "每一步都存在缓存里；一处改动会重建这一步和它之后的每一步"))
d.lane(16, 14, 470, 400, T("FIRST BUILD", "第一次构建"))
d.lane(514, 14, 470, 400, T("AFTER A CHANGE IN src/", "改了 src/ 之后"))
layers = [
    ("FROM php:8.3.38-cli-alpine", None),
    ("RUN docker-php-ext-install …", None),
    ("COPY public public", None),
    ("COPY src src", T("changed", "改动了")),
    ("COPY bin bin", None),
    ("CMD [\"php\", …]", None),
]
for i, (text, why) in enumerate(layers):
    y = 50 + i * 60
    d.node(f"a{i}", 40, y, 420, 44, "app", text)
    changed = i >= 3
    d.node(f"b{i}", 538, y, 420, 44, "danger" if changed else "skip", text,
           (why or T("built again", "重新构建")) if changed else T("CACHED", "使用缓存"))
for i in range(len(layers) - 1):
    d.edge(f"a{i}", f"a{i + 1}", "b", "t", step=i + 1)
    d.edge(f"b{i}", f"b{i + 1}", "b", "t", color="red" if i >= 2 else "default", dashed=i < 2, step=i + 1)
d.note(20, 440, T("So put what changes least at the top (system packages, dependencies) and your code at the bottom.",
                  "所以把最少变化的放在上面（系统软件包、依赖），把你的代码放在下面。"), italic=True)


# =====================================================================================================================
# Step 8 — the four stages of the real back
# =====================================================================================================================

d = diagram("df-03-back-stages", 1000, 400, T("The real back: four stages, only the last one is the image",
                                              "真实的后端：四个阶段，只有最后一个是镜像"))
d.node("cmp", 20, 60, 200, 64, "skip", "composer-bin", "composer:2.11.1")
d.node("fp", 20, 180, 200, 64, "infra", "dunglas/frankenphp", "1.13.5 · PHP 8.3")
d.node("base", 290, 180, 190, 64, "app", "base", T("apt · PHP extensions", "apt · PHP 扩展"))
d.node("build", 550, 60, 190, 72, "skip", "build", T("composer install\ncache:warmup", "composer install\ncache:warmup"))
d.node("rt", 550, 260, 190, 72, "store", "runtime", T("user app · supercronic\nCaddyfile · php.ini",
                                                      "用户 app · supercronic\nCaddyfile · php.ini"))
d.node("img", 810, 260, 170, 72, "env", "euroacademy-back", T("the image", "镜像"))
d.edge("fp", "base", label="FROM", label_at=(255, 202), step=1)
d.edge("base", "build", ("t", 0.5), "l", via=[(None, 96)], label="FROM base", label_at=(450, 86), step=2)
d.edge("cmp", "build", "t", "t", via=[(None, 44), (645, None)], dashed=True,
       label=T("COPY --from: composer", "COPY --from：composer"), label_at=(380, 36), step=2)
d.edge("base", "rt", ("b", 0.5), "l", via=[(None, 296)], label="FROM base", label_at=(430, 286), step=3)
d.edge("build", "rt", "b", "t", color="green", label=T("COPY --from: /app", "COPY --from：/app"), label_at=(690, 190), step=4)
d.edge("rt", "img", color="green", step=5)
d.note(20, 366, T("Grey: built, used, then left behind. Composer, the dummy values and the build tools never reach the image.",
                  "灰色：构建、使用，然后丢下。Composer、假值和构建工具都不会进入镜像。"), italic=True)


# =====================================================================================================================
# Steps 10 to 12 — one front folder, three images
# =====================================================================================================================

d = diagram("df-04-front-images", 1000, 420, T("One front folder, three Dockerfiles, three images",
                                               "一个前端文件夹，三个 Dockerfile，三个镜像"))
d.node("src", 20, 160, 170, 72, "env", "front/", T("the sources", "源代码"))
d.lane(230, 14, 754, 108, "Dockerfile")
d.lane(230, 140, 754, 108, "Dockerfile.dev")
d.lane(230, 266, 754, 108, "Dockerfile.e2e")
d.node("b1", 250, 46, 220, 64, "skip", "builder", T("pnpm install · pnpm build", "pnpm install · pnpm build"))
d.node("r1", 545, 46, 200, 64, "app", "runner", T("only .output · USER node", "只有 .output · USER node"))
d.node("o1", 780, 46, 190, 64, "store", T("production", "生产"), "node server/index.mjs")
d.node("b2", 250, 172, 220, 64, "app", T("one stage", "一个阶段"), T("pnpm install", "pnpm install"))
d.node("o2", 780, 172, 190, 64, "person", T("your PC", "你的电脑"), "nuxt dev · .app/ mounted")
d.node("b3", 250, 298, 220, 64, "app", "playwright:v1.54.1", T("the tests, no app", "测试，没有应用"))
d.node("o3", 780, 298, 190, 64, "danger", T("any site", "任何站点"), "E2E_BASE_URL")
d.edge("src", "b1", ("r", 0.2), "l", via=[(210, None), (None, 78)], step=1)
d.edge("src", "b2", "r", "l", step=1)
d.edge("src", "b3", ("r", 0.8), "l", via=[(210, None), (None, 330)], step=1)
d.edge("b1", "r1", color="green", label=".output", label_at=(507, 64), step=2)
d.edge("r1", "o1", color="green", step=3)
d.edge("b2", "o2", step=2)
d.edge("b3", "o3", color="red", dashed=True, label=T("tests it", "测试它"), label_at=(625, 320), step=2)
d.note(20, 404, T("Grey: a stage thrown away. Production ships the built app only; development and the tests ship tools.",
                  "灰色：被丢掉的阶段。生产只带构建好的应用；开发和测试则带着工具。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 3 — build time or run time
# =====================================================================================================================

d = diagram("df-05-build-or-run", 1000, 390, T("Build time or run time: when each instruction acts",
                                               "构建时还是运行时：每条指令在什么时候起作用"))
d.lane(16, 14, 370, 330, T("BUILD TIME · ONCE", "构建时 · 一次"))
d.lane(614, 14, 240, 330, T("RUN TIME · EACH START", "运行时 · 每次启动"))
d.node("b1", 36, 56, 330, 60, "app", "FROM · ARG", T("the base · --build-arg values", "基础镜像 · --build-arg 的值"))
d.node("b2", 36, 146, 330, 60, "app", "COPY · RUN", T("files and commands → layers", "文件和命令 → 层"))
d.node("b3", 36, 236, 330, 60, "app", "ENV · USER · WORKDIR", T("kept in the image", "保存在镜像里"))
d.node("img", 420, 146, 160, 60, "store", T("the image", "镜像"), T("built once", "构建一次"))
d.node("r1", 634, 56, 200, 60, "env", "ENTRYPOINT", T("always runs", "总是运行"))
d.node("r2", 634, 146, 200, 60, "env", "CMD", T("default, replaceable", "默认，可替换"))
d.node("r3", 634, 236, 200, 60, "env", "HEALTHCHECK", T("every 30 s: healthy?", "每 30 秒：健康吗？"))
d.node("who", 870, 40, 114, 64, "person", "docker run", T("image words", "镜像 词…"))
d.edge("b1", "b2", "b", "t", step=1)
d.edge("b2", "b3", "b", "t", step=2)
d.edge("b3", "img", "r", "l", via=[(393, None), (None, 176)], color="green", step=3)
d.edge("img", "r1", "r", "l", via=[(607, None), (None, 86)], step=4)
d.edge("img", "r3", "r", "l", via=[(607, None), (None, 266)], step=4)
d.edge("r2", "r1", "t", "b", label=T("its arguments", "它的参数"), label_at=(790, 136), step=5)
d.edge("who", "r2", "b", "r", via=[(None, 176)], color="red", label=T("replace it", "替换它"), label_at=(912, 198),
       step=5)
d.note(20, 372, T("EXPOSE and LABEL act at neither time: they are notes on the image, they open and run nothing.",
                  "EXPOSE 和 LABEL 两个时候都不起作用：它们只是镜像上的说明，什么也不打开，什么也不运行。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 5 — a start script, then the program as process 1
# =====================================================================================================================

d = diagram("df-06-entrypoint", 1000, 340, T("docker run: the start script checks, then hands over to the program",
                                             "docker run：启动脚本先检查，再把位置交给程序"))
d.node("run", 20, 60, 200, 64, "person", "docker run", T("image [words]", "镜像 [词…]"))
d.node("ep", 280, 60, 210, 64, "app", "ENTRYPOINT", "/entrypoint.sh")
d.node("cmd", 280, 210, 210, 60, "infra", "CMD", T("used when no words", "没有词时使用"))
d.node("chk", 550, 40, 180, 104, "infra", T("settings\ngiven?", "设置\n给了吗？"), shape="diamond")
d.node("stop", 550, 210, 180, 60, "danger", T("stops at once", "立刻停止"), T("and names it", "并说出缺什么"))
d.node("prog", 790, 60, 190, 64, "env", "exec program", T("becomes process 1", "成为 1 号进程"))
d.node("sig", 790, 210, 190, 60, "infra", "docker stop", "SIGTERM")
d.edge("run", "ep", step=1)
d.edge("cmd", "ep", "t", "b", dashed=True, label=T("or its arguments", "或它的参数"), label_at=(385, 172), step=1)
d.edge("ep", "chk", step=2)
d.edge("chk", "prog", color="green", label=T("yes", "是"), label_at=(760, 84), step=3)
d.edge("chk", "stop", "b", "t", color="red", label=T("no", "否"), label_at=(660, 182), step=3)
d.edge("sig", "prog", "t", "b", label=T("reaches it", "到达它"), label_at=(885, 172), step=4)
d.note(20, 322, T("Exec form in the Dockerfile and exec in the script: no shell is left in between to swallow the stop signal.",
                  "Dockerfile 里用 exec 形式，脚本里用 exec：中间不留下一个会吞掉停止信号的 shell。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 6 — .dockerignore
# =====================================================================================================================

d = diagram("df-07-dockerignore", 1000, 390, T("What the build sees: your folder minus .dockerignore",
                                               "构建能看到什么：你的文件夹减去 .dockerignore"))
d.lane(16, 14, 300, 330, T("YOUR FOLDER", "你的文件夹"))
d.node("i1", 36, 50, 260, 52, "app", "src · package.json · lock", T("the code", "代码"))
d.node("i2", 36, 118, 260, 52, "danger", ".env · *.pem · *.key", T("secrets", "密钥"))
d.node("i3", 36, 186, 260, 52, "danger", "node_modules · vendor", T("built for Windows", "为 Windows 安装的"))
d.node("i4", 36, 254, 260, 52, "skip", ".git · tests · logs", T("not needed to run", "运行时不需要"))
d.node("ign", 360, 50, 140, 256, "infra", ".dockerignore", T("what stays out", "留在外面的"))
d.node("ctx", 540, 50, 200, 52, "store", T("the build context", "构建上下文"), T("sent to Docker", "发给 Docker"))
d.node("img", 790, 50, 190, 52, "store", T("the image", "镜像"), "COPY . .")
d.node("bad", 540, 200, 440, 80, "danger", T("without a .dockerignore", "没有 .dockerignore 时"),
       T("COPY . . puts .env, keys and node_modules\nin the image, for anyone who pulls it",
         "COPY . . 把 .env、密钥和 node_modules\n放进镜像，谁拉取都能看到"))
for i, color in (("i1", "green"), ("i2", "red"), ("i3", "red"), ("i4", "default")):
    y = {"i1": 76, "i2": 144, "i3": 212, "i4": 280}[i]
    d.edge(i, "ign", "r", ("l", (y - 50) / 256), color=color, dashed=(i == "i4"), step=1)
d.edge("ign", "ctx", ("r", 26 / 256), "l", color="green", step=2)
d.edge("ctx", "img", color="green", step=3)
d.note(20, 372, T("Same patterns as .gitignore; !pattern lets one back in. Every Dockerfile built from the folder uses it.",
                  "写法和 .gitignore 相同；!pattern 把某一项放回来。从这个文件夹构建的每个 Dockerfile 都用它。"), italic=True)


# =====================================================================================================================
# Cheatsheet, section 8 — where a setting ends up
# =====================================================================================================================

d = diagram("df-08-settings", 1000, 430, T("Where a setting ends up", "一项设置最后在哪里"))
d.node("s1", 30, 40, 300, 54, "app", "ARG · --build-arg", "APP_VERSION")
d.node("s2", 30, 110, 300, 54, "app", "ENV", "APP_ENV=prod")
d.node("s3", 30, 180, 300, 54, "app", "RUN NAME=value command", T("cache:warmup's dummies", "cache:warmup 的假值"))
d.node("s4", 30, 250, 300, 54, "person", "docker run -e · --env-file", "API_BASE")
d.node("s5", 30, 320, 300, 54, "person", T("a mounted file", "挂载的文件"), "/run/secrets/jwt/…")
d.node("t1", 640, 60, 340, 90, "store", T("in the image", "在镜像里"),
       T("docker history and inspect show it\nversions, harmless settings", "docker history 和 inspect 能看到\n版本号、无害的设置"))
d.node("t2", 640, 180, 340, 54, "skip", T("nowhere", "哪里都没有"), T("that command only", "只对那一条命令"))
d.node("t3", 640, 270, 340, 90, "env", T("in one container", "只在一个容器里"),
       T("addresses, passwords, keys\none environment's settings", "地址、密码、密钥\n某一个环境的设置"))
d.edge("s1", "t1", "r", ("l", 0.3), via=[(480, None), (None, 87)], step=1)
d.edge("s2", "t1", "r", ("l", 0.7), via=[(500, None), (None, 123)], step=1)
d.edge("s3", "t2", dashed=True, label=T("gone after the step", "这一步之后就没了"), step=2)
d.edge("s4", "t3", "r", ("l", 0.3), via=[(480, None), (None, 297)], color="green", step=3)
d.edge("s5", "t3", "r", ("l", 0.7), via=[(500, None), (None, 333)], color="green", step=3)
d.note(20, 414, T("Never a password in ARG or ENV: anyone who pulls the image can read it.",
                  "密码绝不放进 ARG 或 ENV：任何拉取镜像的人都能读到它。"), italic=True)


if __name__ == "__main__":
    build.main()
