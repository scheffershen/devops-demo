# 搭建 GitLab：一步一步看 `bootstrap.py`

[English](BOOTSTRAP.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

`compose.yml` 启动的是一个**空的** GitLab：没有群组，没有项目，没有给流水线用的密码，也没有 runner。填充它的是一个脚本：`devops-lab/bootstrap.py`。它大约 260 行，是普通的 Python，像程序一样通过 API 和 GitLab 打交道。最后，它还在共享的 MySQL 和 MinIO 上为开发环境创建数据库和存储桶。本指南一块一块地阅读它，说明它在第一次搭建中处于哪一步，并解释为什么你随时可以再运行它。你不需要任何 Python 基础。

| 脚本中的块 | 行 | 一句话说明它做什么 |
| --- | --- | --- |
| 读取 `.env` | 1–35 | 加载实验环境的密码和管理员令牌，需要时补上缺少的密码 |
| 和 GitLab 通信 | 38–84 | 五个小的辅助函数：发送请求、出错时停止、创建或更新变量 |
| 开发环境 | 87–144 | 共享服务上的数据库 `app_dev` 和存储桶 `app-dev-media`；`python bootstrap.py dev` 只运行这一块 |
| 设置、群组、项目 | 146–171 | 关闭公开注册，创建群组 `app-lab` 及 `back`、`front`、`deploy` 和 `updates`，并让 `deploy` 只合并绿色的合并请求 |
| 两个令牌 | 173–196 | 一个可以在 deploy 仓库中提交的机器人，以及一把只读的拉取镜像的钥匙 |
| 生产环境变量 | 198–205 | 实验室服务器的 SSH 密钥和 MinIO 登录信息，供 deploy 流水线使用 |
| 数据库和 S3 | 207–229 | 共享 MySQL 的 root 密码，然后是每个数据库一个密码、每个存储桶一把密钥，只创建一次，永不修改 |
| 网关 | 231–244 | 实验环境的证书颁发机构，用来签发 HTTPS 证书 |
| Runner | 246–263 | 在 GitLab 中创建 runner，并把它的令牌写入 `secrets/runner_token`，然后调用开发环境那一块 |

![bootstrap.py 读取什么、创建什么](../diagrams/bootstrap-02-what-it-does.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（绿色：被保存的东西，灰色：GitLab 和 runner，紫色：这个脚本，黄色：你，红色：危险）。当指南让你去 GitLab 的某个页面时，会附上一张截图，展示脚本在那里创建了什么：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 13 步和第 14 步汇总全部内容，[compose 指南](COMPOSE.zh.md)讲解了这个脚本所操作的容器。

---

## 第 1 步 — 为什么用脚本，以及三个词

这个脚本做的每件事，你都可以在 GitLab 里点鼠标完成：创建一个群组、四个项目、两个令牌、十四个带正确选项的变量、一个 runner。大约要点四十下，而只要漏掉一个选项（某个变量没有设为 **protected**，某个令牌权限过大），交付链就会以一种很难排查的方式坏掉。脚本每次都做同样的事，说明它在做什么，而且下一个人可以读懂它。

三个词就够你读懂它：

| 词 | 含义 | 在这个脚本中 |
| --- | --- | --- |
| **API** | GitLab 提供给程序的门：网页上的每个操作，也都是一个程序可以调用的网址 | `http://127.0.0.1:8929/api/v4/groups`、`/projects`、`/variables`…… |
| **令牌（token）** | 给程序而不是给人用的长密码。它有**权限范围（scope）**（可以做什么）和过期日期 | 管理员令牌 `LAB_ROOT_TOKEN`，以及脚本创建的两个令牌 |
| **幂等（idempotent）** | 运行两次和运行一次结果相同 | 每一块都先问“它存在吗？”，只创建缺少的部分 |

> **速查 — 第 1 步**
> - 🤖 **脚本**：以 root 身份、用 `LAB_ROOT_TOKEN` 通过 API 填充一个空的 GitLab
> - 🔁 **幂等**：先查看，只创建缺少的部分；可以放心地再次运行
> - ✅ **记住**：脚本可以重复、可以阅读；点四十下鼠标两样都做不到

---

## 第 2 步 — 它在哪一步：按顺序的第一次搭建

![实验环境的第一次搭建，按顺序](../diagrams/bootstrap-01-first-setup.zh.svg)

`bootstrap.py` 是 8 步中的第 6 步。其他几步你平时永远不用做：实验环境已经搭好了。把它们写在这里，是为了让你知道脚本期望找到什么，也为了有一天你要从零重建实验环境（README 的 **从零开始重建** 一节）。第 1 到 5 步和第 7 步使用 **Git Bash**（随 Git for Windows 一起安装），在 `devops-lab` 中运行。

**1. `.env`：实验环境自己的密钥。** 随机值，只写一次：

```bash
r() { openssl rand -hex "$1"; }
cat > .env <<EOF
# Local lab secrets. Generated once; never commit, never reuse elsewhere.
GITLAB_ROOT_PASSWORD=Lab-$(r 12)
LAB_ROOT_TOKEN=glpat-$(r 10)
MINIO_ROOT_USER=applab
MINIO_ROOT_PASSWORD=$(r 16)
EOF
```

`LAB_ROOT_TOKEN` 是在这里、在 GitLab 知道它之前选定的：第 5 步会让 GitLab 接受它。共享 MySQL 的 root 密码、数据库密码和 S3 密钥不在这个列表里：`bootstrap.py` 会自己补上（第 8 步）。

**2. 实验室服务器的 SSH 密钥。** deploy 流水线用它登录 `app-demo-vm`：

```bash
ssh-keygen -q -t ed25519 -N "" -C "applab-deploy" -f secrets/lab_ssh_key
```

**3. 网关的证书颁发机构。** 命令就写在脚本里，在网关那一块上方的注释中（第 233–235 行）。把它的三行合成一行。

**4. 启动 GitLab 和 MinIO**，然后等到 `docker compose ps` 显示 `(healthy)`：

```bash
docker compose up -d gitlab minio
```

**5. 把管理员令牌交给 GitLab。** 对于它的第一个令牌，GitLab 还没有 API 可用，所以这个令牌通过 `gitlab-rails runner` 创建，它在 GitLab 内部运行一行 Ruby 代码：

```bash
set -a; . ./.env; set +a
MSYS_NO_PATHCONV=1 docker exec -e T="$LAB_ROOT_TOKEN" applab-gitlab gitlab-rails runner "u = User.find_by_username('root'); t = u.personal_access_tokens.find_by(name: 'lab-setup') || u.personal_access_tokens.build(name: 'lab-setup', scopes: [:api, :read_repository, :write_repository, :create_runner], expires_at: 300.days.from_now); t.set_token(ENV['T']); t.save!; puts 'token saved, scopes: ' + t.scopes.join(',')"
```

令牌通过变量 `T` 传入，绝不出现在命令行上，所以不会出现在任何进程列表中。`MSYS_NO_PATHCONV=1` 阻止 Git Bash 把参数改写成 Windows 路径。这个令牌有效期为 300 天。

#### `gitlab-rails runner` 是什么

这个名字容易让人混淆：它和 **GitLab Runner**（运行流水线作业的程序）毫无关系。

GitLab 是一个用 **Ruby** 编写、基于 **Ruby on Rails** 框架的 web 应用。在 GitLab 容器里，命令 `gitlab-rails` 可以从命令行访问这个应用，它的子命令 `runner` 的意思是：**启动 GitLab 应用，在里面运行这段 Ruby 代码，然后停止。** 这段代码*以 GitLab 自身的身份*运行：它直接操作 GitLab 的用户、令牌和项目，以及它的数据库，不经过网页，不经过 API，也不需要登录。

第 5 步需要的正是这一点。`bootstrap.py` 通过 API 和 GitLab 通信，而 API 需要一个令牌。令牌通常是在网页上（**User settings › Access tokens**）点击创建的。在 GitLab 内部运行的代码不需要令牌，所以它可以创建第一个令牌；之后的每一步都用这个令牌调用 API。

逐段看这条命令：

| 部分 | 含义 |
| --- | --- |
| `set -a; . ./.env; set +a` | 把 `.env` 中的各行加载为变量，这样 `$LAB_ROOT_TOKEN` 就是第 1 步选定的值 |
| `docker exec … applab-gitlab` | 在 GitLab 容器里运行一条命令 |
| `-e T="$LAB_ROOT_TOKEN"` | 把令牌作为变量 `T` 交给容器，绝不作为命令中的文字 |
| `u = User.find_by_username('root')` | 找到用户 `root` |
| `t = u.personal_access_tokens.find_by(name: 'lab-setup') \|\| u.personal_access_tokens.build(…)` | 如果 root 已有名为 `lab-setup` 的令牌就用它；否则准备一个新的（`\|\|` 表示“否则”） |
| `scopes: [:api, :read_repository, :write_repository, :create_runner]` | 令牌可以做什么：使用 API、读取和推送仓库、创建 runner |
| `expires_at: 300.days.from_now` | 300 天后过期 |
| `t.set_token(ENV['T'])` | 让它的值**正好**是 `.env` 中的值，而不是由 GitLab 自己生成一个 |
| `t.save!` | 把它保存到 GitLab 的数据库中（`!` = 保存不了就明确报错） |
| `puts 'token saved, scopes: ' + …` | 打印一条确认信息，绝不打印令牌本身 |

正是因为有 `set_token`，令牌才能在 GitLab 存在*之前*就选定：第 1 步把一个随机值写进 `.env`，第 5 步让 GitLab 接受这个确切的值，所以密钥从来不需要从网页上手工复制。而且代码会先查找已有的 `lab-setup` 令牌，所以再次执行第 5 步会更新同一个令牌，而不是再创建一个：过期的管理员令牌就是这样修复的（`HTTP 401`，第 14 步）。

要记住三件事：

- **它的权力很大。** 用这种方式运行的代码可以修改 GitLab 中的任何东西，不做任何权限检查。只有能在 GitLab 容器里运行命令的人才能使用它：在实验环境中，就是你。
- **它很慢。** 它每次都要启动整个 GitLab 应用：要等 30 秒到 1 分钟才会有输出。
- **也可以手工完成。** 以 `root` 登录，打开 **User settings › Access tokens**，创建一个带同样四项权限范围的令牌，把它作为 `LAB_ROOT_TOKEN` 粘贴到 `.env` 中。

在真实项目中，管理员用 `gitlab-rails runner`（或者它的交互式版本 `gitlab-rails console`）做少见的修复和初次搭建；日常用的令牌在网页上或通过 API 创建。

| 名字 | 它是什么 |
| --- | --- |
| `gitlab-rails runner` | 在 GitLab 应用内部运行 Ruby 代码的命令（第 5 步） |
| GitLab Runner（`gitlab-runner`） | 运行流水线作业的程序：容器 `applab-runner`（第 7 步） |

**6. 运行脚本**（PowerShell 或 Git Bash 都可以），**然后启动共享的 MySQL**，再运行脚本的开发环境部分：

```powershell
python bootstrap.py
docker compose up -d mysql
python bootstrap.py dev     # once docker compose ps shows applab-mysql (healthy)
```

MySQL 在脚本之后启动，而不是在第 4 项和 GitLab 一起启动：它的 root 密码 `MYSQL_ROOT_PASSWORD` 由脚本写进 `.env`，`compose.yml` 从那里读取它。MySQL 只在第一次启动时读取一次这个密码。这也是为什么第一次运行时开发环境那一块会显示 `skipped`：MySQL 还没有运行。最后一行在 MySQL 启动之后创建开发环境的数据库和存储桶（第 8 步）。

**7. 注册 runner**，使用脚本写下的令牌，然后让它同时运行两个作业：

```bash
MSYS_NO_PATHCONV=1 docker compose run --rm runner register --non-interactive --url http://localhost:8929 --token "$(cat secrets/runner_token)" --name applab-runner --executor docker --docker-image alpine:3.20 --docker-network-mode host --docker-volumes /var/run/docker.sock:/var/run/docker.sock --docker-pull-policy if-not-present
MSYS_NO_PATHCONV=1 docker compose run --rm --entrypoint sh runner -c "sed -i 's/^concurrent = .*/concurrent = 2/' /etc/gitlab-runner/config.toml"
docker compose up -d runner
```

这些选项就是 [compose 指南](COMPOSE.zh.md)第 5 步中讲到的 `config.toml`。

**8. 推送四个仓库**，分别从 `repos/back`、`repos/front`、`repos/deploy` 和 `repos/updates` 推送。前三个的第一条流水线会启动；推送 `updates` 不会启动任何东西（[更新机器人](UPDATES.zh.md)第 3 步，先要有一个令牌）。

> **速查 — 第 2 步**
> - 🧭 **顺序：**`.env` → SSH 密钥 → 网关 CA → 启动 GitLab → 管理员令牌 → **bootstrap.py** + 启动 MySQL + **bootstrap.py dev** → runner → 推送
> - 🔑 **管理员令牌**：在 `.env` 中选定，用 `gitlab-rails runner` 交给 GitLab，有效期 300 天
> - ✅ **记住**：只有第 6 步是用来重复运行的；其他几步只做一次

---

## 第 3 步 — 脚本开头：读取 `.env`

```python
#!/usr/bin/env python3
"""One-time setup of the lab's GitLab: group, projects, tokens, CI/CD variables and the runner token; then the dev
environment's database and bucket on the shared MySQL and MinIO.

Safe to run again: everything that already exists is kept.
...
    python bootstrap.py        everything
    python bootstrap.py dev    the dev environment's database and bucket only (GitLab may be stopped)
"""
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
```

- 第一行（`#!`）告诉 Linux 和 macOS 用哪个程序运行这个文件。Windows 会忽略它。
- `"""` 之间的文字是**文档字符串（docstring）**：说明这个脚本的用途。“Safe to run again”（可以放心地再次运行）是它最重要的承诺。最后两行是运行它的两种方式。
- `import` 这几行加载 Python **标准库**中的七个模块（`subprocess` 用来运行 `docker`，`sys` 读取脚本名后面的 `dev`）。不需要用 `pip` 安装任何东西：任何 Python 3 都能运行它。

```python
LAB = pathlib.Path(__file__).resolve().parent
ENV = dict(
    line.split("=", 1)
    for line in (LAB / ".env").read_text(encoding="utf-8").splitlines()
    if "=" in line and not line.startswith("#")
)
```

- `LAB` 是脚本所在的文件夹（`devops-lab`），无论你在哪里运行它。
- `ENV` 逐行读取 `.env`，跳过注释和没有 `=` 的行，并在**第一个 `=` 处**切开每一行：`MINIO_ROOT_USER=applab` 变成一对 `MINIO_ROOT_USER` → `applab`。结果是一个**字典（dictionary）**：一张表，`ENV["MINIO_ROOT_USER"]` 得到 `applab`。

```python
def ensure_secret(key):
    """Generates a password once and keeps it in .env, so a re-run never changes the password of a live database."""
    if not ENV.get(key):
        import secrets

        ENV[key] = secrets.token_hex(16)
        with (LAB / ".env").open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{key}={ENV[key]}\n")
    return ENV[key]
```

**函数**（`def`）是一段有名字、可以反复调用的代码。这个函数从 `.env` 返回 `key` 的值。如果没有，它就生成一个（`secrets.token_hex(16)`：32 个随机的十六进制字符），并**追加到 `.env` 末尾**（`"a"` = 追加）。下次就能找到这个值，什么都不会改变。

> **速查 — 第 3 步**
> - 📚 **无需安装**：只用 Python 标准库
> - 📄 **`.env` → `ENV`**：每一行 `KEY=value` 变成 `ENV["KEY"]`
> - 🎲 **`ensure_secret`**：从 `.env` 读取密码，没有就创建一次并追加到那里
> - ✅ **记住：**`.env` 是实验环境密钥在你电脑上的唯一副本；绝不要提交它

---

## 第 4 步 — 和 GitLab 通信：五个辅助函数

```python
API = "http://127.0.0.1:8929/api/v4"  # 127.0.0.1, not localhost: on Windows the IPv6 try (::1) stalls before falling back
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy", "updates"]
```

三个**常量**，习惯上用大写字母书写。在 Windows 上用 `127.0.0.1` 代替 `localhost`，每个请求能省下一分钟：`localhost` 会先被当作 IPv6 地址 `::1` 尝试，而实验环境不响应这个地址。

```python
def api(method, path, data=None, ok=(200, 201, 204)):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("PRIVATE-TOKEN", ENV["LAB_ROOT_TOKEN"])
    ...
    return res.status, (json.loads(raw) if raw else None)
```

`api` 向 GitLab 发送一个请求，返回两样东西：**HTTP 状态码**和回应内容。

- `method`：`GET`（读取）、`POST`（创建）、`PUT`（修改）。
- `data`：要发送的内容，被转换成 **JSON**，也就是 API 使用的文本格式。
- 请求头 `PRIVATE-TOKEN` 带着管理员令牌：GitLab 就是这样知道请求来自 root 的。
- 它遇到错误时从不崩溃：不存在的群组会得到状态码 `404`，由调用 `api` 的代码来决定怎么办。

你会遇到的 HTTP 状态码：`200` 成功，`201` 已创建，`204` 已完成、没有内容返回，`401` 令牌被拒绝，`404` 找不到，`400` 请求有误（回应中会说明原因）。

```python
def must(result, what):
    status, body = result
    if status not in (200, 201, 204):
        raise SystemExit(f"{what}: HTTP {status} {body}")
    return body
```

`must` 包裹一个**必须**成功的调用。如果失败，脚本就停下来，并给出类似 `create group: HTTP 401 {...}` 的信息。在第一个失败处停止，可以避免得到一个只搭了一半的 GitLab。

```python
def quote(path):
    return urllib.parse.quote(path, safe="")
```

API 用路径来指明项目，但 `app-lab/back` 中有一个 `/`，会把网址弄坏。`quote` 把它变成 `app-lab%2Fback`。

```python
def set_variable(scope, key, value, **options):
    payload = {"key": key, "value": value, **options}
    status, _ = api("GET", f"{scope}/variables/{key}")
    if status == 200:
        must(api("PUT", ...), ...)      # 已存在：更新它
    else:
        must(api("POST", ...), ...)     # 不存在：创建它

def has_variable(scope, key):
    return api("GET", f"{scope}/variables/{key}")[0] == 200
```

- `set_variable` **创建或更新**一个 CI/CD 变量。`scope` 是 `/groups/<id>` 或 `/projects/<id>`。`**options` 把选项原样传下去：`masked=True`、`protected=True`、`variable_type="file"`。
- `has_variable` 只问“它存在吗？”。脚本用它来**不去动某些变量**（第 8 步）。

> **速查 — 第 4 步**
> - 📮 **`api`**：一个请求（`GET` 读取 · `POST` 创建 · `PUT` 修改），带请求头 `PRIVATE-TOKEN`
> - 🛑 **`must`**：在第一个失败处停止，给出状态码和 GitLab 的回应
> - 🔤 **`quote`：**`app-lab/back` → `app-lab%2Fback`
> - ✅ **记住：**`set_variable` 创建或更新；`has_variable` 只是看看

---

## 第 5 步 — 设置、群组和项目：先查看，再创建

```python
print("Instance settings")
must(api("PUT", "/application/settings", {"signup_enabled": False, "auto_devops_enabled": False}), "settings")
```

整个 GitLab 的两项设置，每次都会应用：

- `signup_enabled: False`：谁都不能在登录页面上创建账号。实验环境只有一个用户 `root`。
- `auto_devops_enabled: False`：GitLab 的 **Auto DevOps** 会在任何没有 `.gitlab-ci.yml` 的项目中启动它自己的流水线。实验环境只要它自己的流水线。

```python
print(f"Group {GROUP}")
status, group = api("GET", f"/groups/{GROUP}")
if status != 200:
    group = must(api("POST", "/groups", {"name": "App Lab", "path": GROUP, "visibility": "private"}), "create group")
gid = group["id"]
```

这就是**整个脚本的模式**：先问（`GET`）；如果回应不是 `200`，就创建（`POST`）。无论哪种情况，脚本最后都会拿到这个群组，并把它的编号保存在 `gid` 中，供后面的请求使用。

![整个脚本的套路：先看，再创建](../diagrams/bootstrap-04-look-then-create.zh.svg)

```python
for name in PROJECTS:
    status, project = api("GET", f"/projects/{quote(GROUP + '/' + name)}")
    if status != 200:
        project = must(api("POST", "/projects", {"name": name, "path": name, "namespace_id": gid,
                                                 "visibility": "private", "initialize_with_readme": False,
                                                 "container_registry_access_level": "enabled"}), ...)
```

一个 `for` 循环对四个项目做同样的事。有三个选项值得注意：

- `visibility: private`：只有成员能看到这个项目。
- `initialize_with_readme: False`：项目一开始是**空的**，所以第一次 `git push` 本地历史时会被原样接受。
- `container_registry_access_level: enabled`：项目拥有自己的镜像仓库，`image:build` 会推送到这里。

然后是只针对 `deploy` 的一项设置，每次运行都会发送：

```python
must(api("PUT", f"/projects/{ids['deploy']}", {"only_allow_merge_if_pipeline_succeeds": True}), "merge check of deploy")
```

这就是 GitLab 的 **Pipelines must succeed**（流水线必须成功）：deploy 仓库的合并请求只有在它的流水线（作业 `validate`）是绿色时才能合并。没有它，GitLab 只会显示红色标记，却仍然提供 **Merge** 按钮（[部署之前先检查](VALIDATE.zh.md)，第 10 步）。

这一块创建的东西在 GitLab 中是这样的（这里是推送仓库之后的样子）：

📍 **App Lab**

![由脚本创建的群组 App Lab 和它的项目](../img/01-group.png)

这张图早于项目 `updates`，它存放[更新机器人](UPDATES.zh.md)。

> **速查 — 第 5 步**
> - 🔒 **设置**：禁止注册、关闭 Auto DevOps，每次运行都会应用
> - 🔍 **模式：**`GET` → 不是 `200`？→ `POST`
> - 📦 **项目**：私有、空的、带镜像仓库
> - 🔒 **deploy**：只有流水线是绿色时才合并
> - ✅ **记住：**`gid` 和 `ids` 保存 GitLab 给出的编号，供后面的请求使用

---

## 第 6 步 — 两个令牌，各自只有最小的权限

### 流水线机器人：`DEPLOY_REPO_TOKEN`

```python
token = must(api("POST", f"/projects/{ids['deploy']}/access_tokens",
                 {"name": "pipeline-bot", "scopes": ["api"], "access_level": 40,
                  "expires_at": ENV.get("TOKEN_EXPIRY", "2027-09-01")}), "create project access token")
set_variable(f"/groups/{gid}", "DEPLOY_REPO_TOKEN", token["token"], masked=True, protected=False)
```

back 和 front 的作业 `staging:bump` 必须**在另一个仓库**（deploy 仓库）中提交 `staging.yml`。它自己的作业令牌做不到这一点，所以脚本创建了一个**项目访问令牌（project access token）**：一个只属于 deploy 项目的机器人成员。

- `access_level: 40` = `deploy` 的 Maintainer，除此之外什么都不是。
- `expires_at`：`2027-09-01`，除非 `.env` 中有一行 `TOKEN_EXPIRY=…`。
- 它被保存为**群组**变量，所以 `back` 和 `front` 都能拿到。
- `masked=True`：在作业日志中被隐藏。`protected=False`：`staging:bump` 运行在 `dev` 分支上，而这个分支不受保护。受保护的变量永远到不了它那里。

### 只读的镜像仓库钥匙：`REGISTRY_PULL_USER` / `REGISTRY_PULL_TOKEN`

```python
pull_token = must(api("POST", f"/groups/{gid}/deploy_tokens",
                      {"name": "registry-pull", "scopes": ["read_registry"]}), "create deploy token")
set_variable(deploy_project, "REGISTRY_PULL_USER", pull_token["username"], masked=False, protected=True)
set_variable(deploy_project, "REGISTRY_PULL_TOKEN", pull_token["token"], masked=True, protected=True)
```

预发布环境和实验室必须**下载**镜像，绝不推送镜像。一个只有 `read_registry` 这一项权限的**部署令牌**（deploy token）正好能做到这一点，对群组中的每个项目都有效。deploy 的脚本用它登录（`repos/deploy/scripts/lib.sh` 中的 `registry_login`）。它是 `protected` 的：只有 `main` 的流水线能拿到它。

这两块都以 `has_variable(...)` 开始：如果变量已经存在，脚本就打印 `already set`，不会再创建第二个令牌。

![三个令牌：放在哪里、谁使用、可以做什么](../diagrams/bootstrap-05-tokens.zh.svg)

机器人在工作：deploy 仓库中每个 `chore(staging)` 提交都是 `pipeline-bot` 用这一块创建的令牌写的。

📍 **App Lab › deploy › Code › Commits**

![deploy 仓库的提交，由 pipeline-bot 写入](../img/07-deploy-commits.png)

> **速查 — 第 6 步**
> - 🤖 **pipeline-bot**：项目访问令牌，只是 `deploy` 的 Maintainer → 群组变量 `DEPLOY_REPO_TOKEN`，masked，不 protected（它在 `dev` 上运行）
> - 📥 **registry-pull**：部署令牌，只有 `read_registry` → `deploy` 中的 `REGISTRY_PULL_*`，protected
> - ✅ **记住**：每个程序都有自己的令牌，权限是能用的最小权限

---

## 第 7 步 — 生产环境变量

```python
private_key = (LAB / "secrets" / "lab_ssh_key").read_text(encoding="utf-8").replace("\r\n", "\n")
public_key = (LAB / "secrets" / "lab_ssh_key.pub").read_text(encoding="utf-8").strip()
set_variable(deploy_project, "PROD_DEPLOY_SSH_KEY", private_key, variable_type="file", protected=True)
set_variable(deploy_project, "PROD_DEPLOY_SSH_PUBLIC_KEY", public_key, protected=True)
set_variable(deploy_project, "MINIO_ROOT_USER", ENV["MINIO_ROOT_USER"], protected=True)
set_variable(deploy_project, "MINIO_ROOT_PASSWORD", ENV["MINIO_ROOT_PASSWORD"], masked=True, protected=True)
```

- `.replace("\r\n", "\n")`：Windows 可能用 `\r\n` 作为换行符保存文件；带有这种换行符的 SSH 密钥会被拒绝。这里只保留 `\n`。
- `variable_type="file"`：一个 **File** 类型的变量。GitLab 把值写进一个临时文件，交给作业的是这个文件的**路径**。`ssh -i` 需要的正是一个文件。
- File 变量不能被 masked：GitLab 无法在日志中隐藏多行的值。但它仍然是 `protected` 的。
- MinIO 登录信息让 Terraform 能创建存储桶、用户和策略（作业 `storage:staging` 和 `demo:infra`）。

这四行直接用 `set_variable`，前面没有 `has_variable`，所以**每次运行都会从你的文件重新发送这些值**。如果你替换了 `secrets/` 中的 SSH 密钥，运行一次脚本就会更新 GitLab。

GitLab 中显示的变量及其标签：`PROD_DEPLOY_SSH_KEY` 是 **File** 和 **Protected**，密码和令牌还是 **Masked**。

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![deploy 项目的 CI/CD 变量及其标签](../img/19-variables.png)

> **速查 — 第 7 步**
> - 📁 **File 变量**：作业拿到的是一个文件路径；用于 SSH 密钥（以及网关 CA）
> - ↩️ **`\r\n` → `\n`**：Windows 换行符会弄坏密钥
> - 🔄 **每次运行都重新发送**：对这四个变量来说，你电脑上的文件才是准的
> - ✅ **记住：**`protected=True` = 只有 `main` 的流水线能拿到它们

---

## 第 8 步 — 数据库密码和 S3 密钥：只创建一次，永不修改

实验环境有**一个共享的 MySQL**，也就是 `compose.yml` 中的容器 `applab-mysql`，每个环境一个数据库和一个用户（`app_staging`、`app_demo`）。这一块先处理服务器自己的密码：

```python
print("Shared MySQL root password")
set_variable(deploy_project, "MYSQL_ROOT_PASSWORD", ensure_secret("MYSQL_ROOT_PASSWORD"), masked=True, protected=True)
```

- `ensure_secret` 只创建一次 `MYSQL_ROOT_PASSWORD`，并把它保存在 `.env` 中，`compose.yml` 启动 MySQL 时从那里读取它（第 2 步第 6 项）。
- `set_variable` 前面没有 `has_variable`：和 MinIO 登录信息一样，它**每次运行都会重新发送**。Terraform 在作业 `storage:staging` 和 `<lab>:infra` 中用它创建每个环境的数据库和用户。

然后是每个环境的数据库用户各一个密码：

```python
print("Database passwords")
for key in ("STAGING_DB_PASSWORD", "PROD_DEMO_DB_PASSWORD"):
    if has_variable(deploy_project, key):
        print(f"  variable {key}: already set")
    else:
        set_variable(deploy_project, key, ensure_secret(key), masked=True, protected=True)
```

两个密码：用户 `app_staging` 和 `app_demo`。这一块上方的注释说明了这里为什么要用 `has_variable`：

> The user's password is created once and never updated: the back and the user created by Terraform must always agree.
>
> （用户的密码只创建一次，从不更新：back 和 Terraform 创建的用户必须始终一致。）

这个密码存在于两个地方：Terraform 把它交给数据库用户，部署把它交给 back。如果脚本之后修改了这个变量，back 可能拿到一个 MySQL 中的用户还没有的新密码，MySQL 就会拒绝它。

每个环境不再有自己的 `root` 密码：预发布环境和实验室以前各有一个 MySQL，对应 `STAGING_DB_ROOT_PASSWORD` 和 `PROD_DEMO_DB_ROOT_PASSWORD`。脚本不再创建它们，它们也已经从 GitLab 中删除。

两把 S3 密钥（`STAGING_S3_SECRET`、`PROD_DEMO_S3_SECRET`）遵循同样的规则。Terraform 把每把密钥交给该环境的 MinIO 用户，部署又把同一把密钥交给 back，所以两边总是一致的。

`ensure_secret(key)`（第 3 步）生成每个值并把它保存在 `.env` 中：如果你哪天需要，可以在那里找到它。

![为什么数据库密码只创建一次、从不修改](../diagrams/bootstrap-06-db-password-once.zh.svg)

### 开发环境：它自己的数据库和存储桶

预发布环境和各个实验室的数据库和存储桶由 Terraform 在它们的流水线中创建。开发环境（[开发环境](DEV.zh.md)）没有流水线，所以由脚本创建：每次运行的最后创建，或者用 `python bootstrap.py dev` 单独创建：

```python
def dev_setup():
    print("Dev environment (database app_dev, bucket app-dev-media)")
    if not (ready("applab-mysql", "healthy") and ready("applab-minio", "running")):
        print("  skipped: the shared MySQL and MinIO are not running yet; in devops-lab/:")
        ...
        return
    ok, out = docker("exec", "-i", "applab-mysql", "sh", "-c", 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot',
                     stdin=DEV_DB_SQL)
    ...
    ok, out = docker("exec", "-i", "applab-minio", "sh", "-c", script, stdin=DEV_S3_POLICY)
```

- `ready(...)` 向 Docker 询问每个容器的状态。在 MySQL 变成 `healthy` 之前，这一块打印 `skipped`，脚本继续运行：第一次运行时就是这样（第 2 步第 6 项）。
- `docker exec -i applab-mysql …` 在 MySQL 容器**里面**以 `root` 身份运行 `mysql` 客户端，使用容器自己的 `MYSQL_ROOT_PASSWORD`。从输入送进去的 `DEV_DB_SQL` 是三条语句：`CREATE DATABASE IF NOT EXISTS app_dev`，用密码 `dev-password` 执行 `CREATE USER IF NOT EXISTS 'app_dev'`，以及只针对这个数据库的 `GRANT ALL ON app_dev.*`。
- `docker exec -i applab-minio …` 在 MinIO 容器里面运行 `mc`，使用它现成的别名 `local`（root 登录）：创建存储桶 `app-dev-media`、一个只开放这个存储桶的策略、密钥为 `dev-secret-key` 的用户 `app-dev`，并把策略绑定到这个用户。
- 没有任何密码经过这个脚本：每个容器使用自己的 root 登录。开发用户和密钥是假的值，以明文写在开发环境的文件里，因为开发环境只在本机运行，不保存真实数据。
- 每条语句都写着“不存在时才做”（或者把同样的事再做一遍），所以第二次运行什么都不会改变。重置开发数据（删除 `app_dev`、清空存储桶）之后，`python bootstrap.py dev` 会重新创建它们。它不需要 GitLab：`dev` 让脚本在第一次调用 API 之前就停下。

> **速查 — 第 8 步**
> - 🐬 **MYSQL_ROOT_PASSWORD**：共享 MySQL 的 root 密码，保存在 `.env` 中，每次运行都重新发送
> - 🗄️ **2 个数据库密码**和 🪣 **2 把 S3 密钥**，masked 且 protected
> - 🧪 **开发环境**：用 `docker exec` 创建 `app_dev` 和 `app-dev-media`；可以单独运行 `python bootstrap.py dev`，GitLab 关着也行
> - 🧊 **只创建一次：**`has_variable` → `already set`；新的值会让 back 无法登录
> - ✅ **记住**：要修改其中一个，必须在数据库或 MinIO 中**和**在 GitLab 中同时修改

---

## 第 9 步 — 网关的证书颁发机构

```python
ca_key, ca_cert = LAB / "secrets" / "gateway_ca.key", LAB / "secrets" / "gateway_ca.crt"
if ca_key.exists() and ca_cert.exists():
    for key, path in (("GATEWAY_CA_KEY", ca_key), ("GATEWAY_CA_CERT", ca_cert)):
        pem = "\n".join(path.read_text(encoding="utf-8").splitlines()) + "\n"  # LF only, whatever the checkout did
        set_variable(deploy_project, key, pem, variable_type="file", protected=True)
else:
    print("  secrets/gateway_ca.key or .crt missing: create them with the openssl command above, then run again")
```

作业 `gateway:apply` 用实验环境自己的**证书颁发机构**（CA）为 `staging.localhost` 和 `demo.localhost` 签发一张 HTTPS 证书。脚本把 CA 的私钥和证书作为两个 File 变量发送过去。

- 换行符再次被统一成 `\n`，原因和 SSH 密钥一样。
- 如果这两个文件不存在，脚本**不会停止**：它说明如何创建它们，然后继续。文件准备好后再运行一次即可。

> **速查 — 第 9 步**
> - 🔏 **GATEWAY_CA_KEY / GATEWAY_CA_CERT**：File 变量，protected，每次运行都重新发送
> - ⚠️ **文件缺失**：只是一条提示，不是失败；创建它们，再运行一次
> - ✅ **记住**：openssl 命令在脚本的注释中，第 233–235 行

---

## 第 10 步 — runner 的令牌

```python
token_file = LAB / "secrets" / "runner_token"
if token_file.exists():
    print("  token already created (secrets/runner_token)")
else:
    runner = must(api("POST", "/user/runners",
                      {"runner_type": "instance_type", "description": "applab-runner (local PC)",
                       "tag_list": "back-runner,front-runner,staging-runner,deploy-runner", "run_untagged": False}),
                  "create runner")
    token_file.write_text(runner["token"], encoding="utf-8")
```

一个 runner 分两半创建：先在 **GitLab** 中为它建一个条目（这一块），然后用这个条目的令牌注册 **runner 程序**（第 2 步第 7 项）。

- `instance_type`：一个为这个 GitLab 中所有项目服务的 runner。
- `tag_list`：四个标签。只有当 runner 拥有作业要求的全部标签时，作业才会在这个 runner 上运行。
- `run_untagged: False`：没有标签的作业永远不会被领取。实验环境中的每个作业都指明了自己的 runner。
- 令牌被写入 `secrets/runner_token`，git 会忽略这个文件。这里检查的是**文件**，而不是 GitLab：如果你删掉这个文件，下次运行会创建**第二个** runner，而旧的那个会一直留在 **Admin ▸ CI/CD ▸ Runners** 中，直到你删除它。

![一个 runner 由两半组成](../diagrams/bootstrap-07-runner-halves.zh.svg)

两半都存在之后，GitLab 会显示这个 runner 在线，带着 `tag_list` 中的四个标签：

📍 **Admin › CI/CD › Runners**

![实验环境的 runner：在线，带四个标签](../img/20-runner.png)

> **速查 — 第 10 步**
> - 🏃 **两半**：在 GitLab 中建一个条目（这一块），然后用它的令牌执行 `gitlab-runner register`
> - 🏷️ **标签：**`back-runner`、`front-runner`、`staging-runner`、`deploy-runner`；没有标签的作业永远不会运行
> - ✅ **记住**：只有当你想要一个新 runner 时，才删除 `secrets/runner_token`

---

## 第 11 步 — 再次运行

![再次运行 bootstrap.py：每样东西会怎样](../diagrams/bootstrap-03-run-again.zh.svg)

这是在搭好的实验环境上第二次运行的真实输出：

```
Instance settings
Group app-lab
Project back: exists
Project front: exists
Project deploy: exists
Merge check of deploy: Pipelines must succeed
Token of the pipeline bot (DEPLOY_REPO_TOKEN)
  already set
Read-only registry token (REGISTRY_PULL_USER / REGISTRY_PULL_TOKEN)
  already set
Production variables
  variable PROD_DEPLOY_SSH_KEY: updated
  variable PROD_DEPLOY_SSH_PUBLIC_KEY: updated
  variable MINIO_ROOT_USER: updated
  variable MINIO_ROOT_PASSWORD: updated
Shared MySQL root password
  variable MYSQL_ROOT_PASSWORD: updated
Database passwords
  variable STAGING_DB_PASSWORD: already set
  variable PROD_DEMO_DB_PASSWORD: already set
S3 secret keys
  variable STAGING_S3_SECRET: already set
  variable PROD_DEMO_S3_SECRET: already set
Gateway certificate authority
  variable GATEWAY_CA_KEY: updated
  variable GATEWAY_CA_CERT: updated
Runner
  token already created (secrets/runner_token)
Dev environment (database app_dev, bucket app-dev-media)
  database app_dev and user app_dev: ready
  bucket app-dev-media and user app-dev: ready
Done.
```

- `exists` / `already set` / `token already created`：原样保留。
- `Merge check of deploy`：第 5 步的那项设置，再发送一次；如果它已经打开，就什么都不会改变。
- `ready`：开发环境的数据库和存储桶已经存在，可能是这次创建的，也可能是以前就有（第 8 步）。
- `updated`：从你的文件重新发送。如果文件没有变化，GitLab 中的值也不会变。
- 输出中**只有名字**。脚本从不打印任何密码或令牌。

所以，只要你不确定搭建是否完整，就可以运行它：它只会补上缺少的部分。

> **速查 — 第 11 步**
> - ✅ **already set / exists**：保留 · 🔄 **updated**：从你的文件重新发送
> - 🙈 **输出**：只有名字，绝不打印值
> - ✅ **记住**：拿不准的时候，就再运行一次

---

## 第 12 步 — 自己动手试试

在 `devops-lab` 中的 PowerShell 里运行。它们都不会弄坏任何东西。

1. **运行它。** `python bootstrap.py`。和第 11 步对比：哪些行显示 `updated`，为什么？
2. **看看它创建了什么。** 在 GitLab 中打开 📍 **App Lab › deploy › Settings › CI/CD › Variables**：13 个变量，全部由脚本创建（第 8 步提到的两个旧变量 `*_DB_ROOT_PASSWORD` 已经删除）。看看哪些是 **Masked**，哪些是 **Protected**，哪些是 **File** 类型。然后打开群组的 📍 **App Lab › Settings › CI/CD › Variables**：只有一个，`DEPLOY_REPO_TOKEN`。
3. **找到机器人。** 📍 **App Lab › deploy › Settings › Access tokens** 列出了 `pipeline-bot` 和它的过期日期。然后打开 📍 **App Lab › deploy › Code › Commits**：对 `staging.yml` 的提交都是这个机器人做的。
4. **自己调用 API**，就像 `api()` 那样：
   ```powershell
   $token = (Select-String '^LAB_ROOT_TOKEN=' .env).Line.Split('=', 2)[1]
   Invoke-RestMethod -Headers @{ 'PRIVATE-TOKEN' = $token } http://127.0.0.1:8929/api/v4/groups/app-lab/projects | Select-Object name, web_url
   ```
   令牌一直留在变量 `$token` 中：它从不会被打印出来。
5. **添加你自己的变量。** 在“Production variables”那一块中加上一行：
   ```python
   set_variable(deploy_project, "LAB_GREETING", "hello", protected=False)
   ```
   运行脚本：`variable LAB_GREETING: created`。再运行一次：`updated`。在 GitLab 中找到它，然后在那里删除它，并从脚本中删掉这一行。

---

## 第 13 步 — 关键概念

| 概念 | 含义 | 在实验环境中 |
| --- | --- | --- |
| API | 程序调用的网址，代替点鼠标 | `http://127.0.0.1:8929/api/v4` |
| `gitlab-rails runner` | 在 GitLab 应用内部运行 Ruby 代码，不需要 API，也不需要令牌 | 第 5 步：第一个令牌 |
| 个人访问令牌（personal access token） | 代表某个用户行事的令牌 | `LAB_ROOT_TOKEN`（`lab-setup`，以 root 身份） |
| 项目访问令牌（project access token） | 某个项目的机器人成员 | `pipeline-bot` → `DEPLOY_REPO_TOKEN` |
| 部署令牌（deploy token） | 对镜像仓库（或代码仓库）的只读访问 | `registry-pull` → `REGISTRY_PULL_*` |
| Runner 认证令牌 | 把 runner 程序和它在 GitLab 中的条目连接起来 | `secrets/runner_token` |
| 权限范围（scope） | 令牌可以做什么 | `api`、`read_registry` |
| 群组变量 / 项目变量 | 交给群组中每个项目的作业 / 交给一个项目的作业 | `DEPLOY_REPO_TOKEN` / `deploy` 的变量 |
| Masked | 在作业日志中被隐藏 | 密码、令牌、S3 密钥 |
| Protected | 只交给受保护分支（`main`）的流水线 | `deploy` 的每一个变量 |
| File 变量 | 作业拿到的是文件路径，而不是值 | SSH 密钥、网关 CA |
| 幂等 | 再次运行不会改变任何已经正确的东西 | 整个脚本 |

---

## 第 14 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `FileNotFoundError: ... .env` | 脚本找不到 `.env` | 创建它（第 2 步第 1 项）；它必须和 `bootstrap.py` 放在一起 |
| `KeyError: 'LAB_ROOT_TOKEN'` | `.env` 中没有这一行 | 加上它，然后把它交给 GitLab（第 2 步第 5 项） |
| `URLError: ... refused` 或超时 | GitLab 停止了，或者还在启动 | `docker compose up -d`，等待 `(healthy)` |
| `settings: HTTP 401` | GitLab 拒绝管理员令牌：令牌错误，或者 300 天后已过期 | 再执行一次第 2 步第 5 项：它会更新这个令牌 |
| 第 2 步第 5 项有一分钟什么都不打印 | `gitlab-rails runner` 要先启动整个 GitLab 应用 | 等待；它会打印 `token saved, scopes: …` |
| `FileNotFoundError: ... lab_ssh_key` | SSH 密钥从未创建 | 第 2 步第 2 项 |
| `create variable …: HTTP 400 … masked` | masked 的值必须是一行、至少 8 个字符、不含特殊字符 | 使用十六进制的值，就像 `ensure_secret` 那样 |
| `.env` 中新的数据库密码没有任何效果 | 这个变量是 `already set`，这是有意的 | 在 MySQL 和 GitLab 中同时修改，或者重建这个环境 |
| `docker compose up -d` 警告 `The "MYSQL_ROOT_PASSWORD" variable is not set`，并且 `applab-mysql` 不停地重启 | MySQL 在脚本创建它的 root 密码之前就启动了 | 运行 `python bootstrap.py`，然后 `docker compose up -d mysql`（第 2 步第 6 项） |
| `Dev environment …` 后面是 `skipped: the shared MySQL and MinIO are not running yet` | `applab-mysql` 停止了或还在启动，或者 `applab-minio` 停止了 | `docker compose up -d mysql minio`，等到 `(healthy)`，然后 `python bootstrap.py dev` |
| 2027 年 9 月之后 `staging:bump` 报 401 失败 | `pipeline-bot` 已过期 | 在群组变量中删除 `DEPLOY_REPO_TOKEN`（📍 App Lab › Settings › CI/CD › Variables），运行脚本：会创建一个新的机器人 |
| 📍 Admin › CI/CD › Runners 中有两个 runner | `secrets/runner_token` 被删除了，脚本又创建了一个 | 在 GitLab 中删除旧的那个 |

---

## 在真实项目中

真实的 GitLab 由管理员搭建一次，之后变化很慢，所以同样的工作通常用 **Terraform** 完成（它的 GitLab provider 用代码描述群组、项目、变量和 runner），或者保存在一个像这样经过审阅的脚本中。密钥不是来自笔记本电脑上的某个文件，而是来自一个密钥库（例如 `https://vault.example.com`），令牌会在过期前按计划更新。思路是一样的：每个程序一个令牌、权限最小，生产环境使用 protected 变量，密钥使用 File 变量，以及一个可以放心重复运行的搭建过程。
