# 在终端里查看流水线：一步一步看 `status.py`

[English](STATUS.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

GitLab 的网页能显示每一条流水线，但你并不总想离开终端去看。`status.py` 是一个不到 100 行的小脚本，它在 PowerShell 中向 GitLab 问同样的问题：运行了什么，通过了没有，日志里写了什么，以及对于生产按钮，“开始”。本指南先用真实输出展示每条命令，然后阅读代码。你不需要任何 Python 基础。

| 命令 | 它做什么 | 会改变什么吗？ |
| --- | --- | --- |
| `python status.py` | `back`、`front` 和 `deploy` 最近两条流水线及其作业 | 不会，只读取 |
| `python status.py --wait` | 同上，每 20 秒重复一次，直到没有任何东西在运行（最多 15 分钟） | 不会，只读取 |
| `python status.py --log <仓库> <作业> [行数]` | 某个作业日志的结尾 | 不会，只读取 |
| `python status.py --play <仓库> <作业> [KEY=VALUE …]` | 启动一个手动作业，就像点击它的 ▸ 按钮 | **会**：它会启动一个作业 |

![status.py：四条命令，以及每条命令向 GitLab 询问什么](../diagrams/status-01-four-commands.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，灰色：GitLab，紫色：会改变东西的操作，绿色：完成，红色：失败）。截图展示 GitLab 网页中的同样内容：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 8 步和第 9 步汇总全部内容。所有命令都在 `devops-lab` 中的 PowerShell 里运行，并且实验环境要处于启动状态。

---

## 第 1 步 — 脚本和谁通信

`status.py` 使用和 [`bootstrap.py`](BOOTSTRAP.zh.md) 同一扇门：GitLab 的 **API**，地址 `http://127.0.0.1:8929/api/v4`，使用从 `.env` 读取的管理员令牌 `LAB_ROOT_TOKEN`。区别在于它问什么：`bootstrap.py` 创建东西，`status.py` 主要是**读取**。

它读取的内容正是[流水线指南](GITLAB-CI.zh.md)讲解的：一条**流水线**是针对一个提交的一次运行，由按**阶段**分组的**作业**组成。每条流水线和每个作业都有一个**状态**：

| 状态 | 含义 |
| --- | --- |
| `success` | 已结束，并且通过 |
| `failed` | 已结束，并且失败。允许失败的作业（例如以退出码 3 结束的 `e2e:staging`）在这里显示为 `failed`，而 GitLab 显示橙色警告，流水线仍然通过 |
| `running` | 正在运行 |
| `pending` | 等待某个 runner 来领取 |
| `created` | 等待它前面的作业 |
| `waiting_for_resource` | 等待它的 `resource_group`：另一条流水线正在使用预发布环境或实验室 |
| `preparing` | runner 正在启动它的容器 |
| `manual` | 等待一个人点击 ▸ |
| `skipped` | 在这条流水线中不会运行，因为它依赖的作业失败了或从未运行 |
| `canceled` | 被人停止了 |

![作业的状态，以及哪些算作“忙”](../diagrams/status-03-statuses.zh.svg)

> **速查 — 第 1 步**
> - 🚪 **和 bootstrap.py 同一扇门**：GitLab API，以 root 身份，使用 `.env` 中的 `LAB_ROOT_TOKEN`
> - 🚦 **状态：**`success` · `failed` · `running` · `pending` · `created` · `manual` · `skipped` ……
> - ✅ **记住**：三条命令只读取；`--play` 会执行操作

---

## 第 2 步 — 第一条命令：`python status.py`

```powershell
python status.py
```

在搭好的实验环境上的真实输出（有删节）：

```
back      #44   dev    4627c4cb  success
            quality    lint             success
            test       test:unit        success
            image      image:build      success
            staging    staging:bump     success
back      #35   dev    ba667a92  success
            ...
deploy    #49   main   bb65eba5  success
            validate   validate         success
            prepare    prepare          success
            gateway    gateway:apply    success
            storage    storage:staging  success
            deploy     deploy:staging   success
            e2e        e2e:staging      success
            prod       demo:lancer      success
            prod:demo  demo:infra       success
            prod:demo  demo:socle       success
            prod:demo  demo:deployer    success
deploy    #48   main   56899d9a  success
            ...
            prod       demo:lancer      manual
            prod:demo  demo:infra       skipped
            prod:demo  demo:socle       skipped
            prod:demo  demo:deployer    skipped
```

每一块是一条流水线。它的第一行给出五样东西：

| 列 | 例子 | 含义 |
| --- | --- | --- |
| 项目 | `deploy` | 哪个仓库 |
| 流水线编号 | `#49` | 和 **Build ▸ Pipelines** 中的编号相同 |
| 分支 | `main` | 提交被推送到哪里 |
| 提交 | `bb65eba5` | 提交哈希的前 8 个字符；`git log --oneline` 显示的也是它 |
| 状态 | `success` | 整条流水线的状态 |

接下来每个作业一行：它的**阶段**、它的**名字**、它的**状态**，按创建的顺序排列。

![怎样读 python status.py 输出中的一块](../diagrams/status-04-reading-a-block.zh.svg)

怎么读这个例子：在流水线 `#48` 中，没有人点击 `demo:lancer`（`manual`），所以它后面的生产链从未运行（`skipped`）。在 `#49` 中，有人点击了它，整条链都通过了。同一条流水线 `#49` 在 GitLab 中的样子，每个阶段一列：

📍 **App Lab › deploy › Build › Pipelines › #49**

![GitLab 中 deploy 的流水线 #49：和终端里的作业相同](../img/09-deploy-pipeline.png)

脚本显示每个项目的**最近两条**流水线，这样你可以把最新的和前一条对比。（它自己的文档字符串里仍然写着“latest pipeline”：而代码请求的是两条。）

> **速查 — 第 2 步**
> - 📋 **`python status.py`**：3 个项目 × 最近 2 条流水线，以及它们的作业
> - 🔢 **第一行**：项目 · `#编号` · 分支 · 提交 · 状态
> - ✅ **记住：**`manual` 后面跟着 `skipped` = 生产按钮没有被点击

---

## 第 3 步 — 等到结束：`--wait`

![--wait 如何决定停止](../diagrams/status-02-wait-loop.zh.svg)

```powershell
git push            # 例如在 repos/front 中
cd ../..            # 回到 devops-lab
python status.py --wait
```

`--wait` 先打印时间，再打印和第 2 步一样的列表，每 **20 秒**重复一次：

```
--- 09:36:04
back      #44   dev    4627c4cb  success
...
--- 09:36:24
...
```

当**没有任何东西在运行**时，或者过了 **15 分钟**之后，它会自己停下来，以先到者为准。按 Ctrl+C 可以提前停止；这只会停止查看，不会停止流水线。

“正在运行”指作业处于 `created`、`waiting_for_resource`、`preparing`、`pending` 或 `running` 状态。有一个例外：等待 ▸ 按钮的流水线，在有人点击之前，它的生产链一直是 `created`。脚本不把这算作正在运行，所以 `--wait` 不会为了一次可能永远不会来的点击而一直等下去。

> **速查 — 第 3 步**
> - ⏱️ **`--wait`**：每 20 秒显示一次列表，直到没有东西在运行或已过 15 分钟
> - ⌨️ **Ctrl+C**：停止查看，不会停止流水线
> - ✅ **记住**：等待 ▸ 的流水线算作已结束

---

## 第 4 步 — 读日志：`--log`

```powershell
python status.py --log back test:unit 12
```

- `back`：项目。
- `test:unit`：作业的名字，和列表中写的完全一样。
- `12`：从结尾往前取多少行。不写就是最后 60 行。

真实输出（省略了几行）：

```
--- back test:unit #277 (success)
2026-11-30T16:22:09.529929Z 01O ok   the signing key matches the AWS example
2026-11-30T16:22:09.529930Z 01O ok   storage is configured with all four settings
2026-11-30T16:22:09.652108Z 00O section_end:1796055729:step_script
2026-11-30T16:22:09.655507Z 00O+[0K[36;1mCleaning up project directory and file based variables[0;m[0;m
2026-11-30T16:22:10.288639Z 00O [32;1mJob succeeded[0;m
```

第一行给出作业名、作业编号和状态。之后的日志是**原始的**，和 runner 发送的一模一样。网页会把它整理干净；在这里你看到的是底下的样子：

| 部分 | 例子 | 含义 |
| --- | --- | --- |
| 时间 | `2026-11-30T16:22:09.529929Z` | 这一行写入的时间，UTC 时间（`Z`） |
| 输出流代码 | `01O`、`00O+` | 这一行来自哪个输出：`O` 普通输出，`E` 错误；`+` 表示接着上一行 |
| 分段标记 | `section_start:…` / `section_end:…` | 作业中某一部分的开始和结束；网页用它们来折叠日志 |
| 颜色代码 | `[32;1m` … `[0;m` | 绿色、粗体、恢复正常。Windows Terminal 会把它们显示成颜色 |

GitLab 中同类日志清理之后的样子：没有时间戳，颜色已经应用，分段已经折叠。

📍 **App Lab › back › Build › Jobs › image:build**

![GitLab 中的作业日志：--log 显示的是它的原始内容](../img/05-back-job-image-build.png)

脚本在该项目的**最近 5 条流水线**中查找这个作业，并取找到的最新的那一个：

![--log 和 --play 怎样找到作业](../diagrams/status-05-find-job.zh.svg)

要分段阅读一份很长的日志，可以用 PowerShell 过滤：

```powershell
python status.py --log back image:build 300 | Select-String "ok |FAIL|health"
```

> **速查 — 第 4 步**
> - 📜 **`--log <仓库> <作业> [行数]`**：日志的结尾，默认 60 行
> - 🔍 **哪个作业**：最近 5 条流水线中同名的最新作业
> - 🧹 **原始日志**：时间 · 输出流代码 · 文本；包括颜色代码和分段标记
> - ✅ **记住：**`| Select-String "…"` 只保留你想看的行

---

## 第 5 步 — 在终端里点击 ▸：`--play`

```powershell
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
```

这是唯一一条**会改变东西**的命令。它做的事和手动作业的 ▸ 按钮一样；加上 `KEY=VALUE` 时，和 **Run job with variables** 一样：

- `deploy demo:lancer`：项目和手动作业。
- `PLAN_SEULEMENT=1`：只交给这一次运行的变量。这里它让实验室的链只显示 Terraform 计划、什么都不应用（[流水线指南](GITLAB-CI.zh.md)第 6.3 步）。不加它，这条链就会**部署生产环境**。

回应只有一行：

```
played demo:lancer (job #<编号>) with 1 variable(s)
```

然后用 `python status.py --wait` 跟踪这条链。

按回车之前，先检查两件事：

1. **哪一条流水线。** 和 `--log` 一样，脚本取的是它在最近 5 条流水线中找到的**最新的** `demo:lancer`。先运行 `python status.py`，看看那条流水线的提交。
2. **作业还在等待。** 只有处于 `manual` 状态的作业才能被启动。已经运行过的作业会回应 `HTTP 400 … Unplayable Job`；要再运行一次，请在 GitLab 中使用 **Retry**。对 `demo:lancer`，则要在 `main` 上开一条新的流水线（**New pipeline**）：Retry 只运行这个按钮，不会运行它后面已经通过或失败的作业。

![--play 做什么：按回车之前先检查](../diagrams/status-06-play.zh.svg)

`--play` 替你点击的按钮，在 `prod` 列中：

📍 **App Lab › deploy › Build › Pipelines › #32**

![demo:lancer 的 ▸ 按钮：--play 点击的就是它](../img/13-pipeline-manual-button.png)

`KEY=VALUE` 的作用：等同于在作业页面的 **Variables** 中填好值，再点 **Run job**。

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![带变量运行作业：--play 用 KEY=VALUE 做的事](../img/14-lancer-run-with-variables.png)

> **速查 — 第 5 步**
> - ▶️ **`--play <仓库> <作业> [K=V …]`：**▸ 按钮，可以附带变量
> - 🧪 **安全的尝试：**`PLAN_SEULEMENT=1` 只显示计划，什么都不应用
> - ⚠️ **不加它，**`demo:lancer` 会部署生产环境
> - ✅ **记住**：执行 play 之前先用 `python status.py` 看一眼

---

## 第 6 步 — 阅读代码

在本页旁边打开 `status.py`。

```python
"""Shows the latest pipelines of the three lab projects and their jobs.

  python status.py              latest pipeline of each project
  python status.py --wait       same, repeated until nothing is running any more (max 15 min)
  ...
"""
```

**文档字符串**就是这个脚本的说明书：四种调用方式。第 9–22 行和 `bootstrap.py` 中的一样（[它的指南](BOOTSTRAP.zh.md)第 3 步）：只用标准库，并把 `.env` 读进字典 `ENV`。

```python
API = "http://127.0.0.1:8929/api/v4"
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy"]
BUSY = {"created", "waiting_for_resource", "preparing", "pending", "running"}
```

`BUSY` 是一个**集合（set）**：一种只关心“在不在里面”的列表。`j["status"] in BUSY` 问的是“这个作业还在忙吗？”。

```python
def api(path, method="GET", data=None, raw=False):
    ...
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{method} {path}: HTTP {err.code} {err.read().decode(errors='replace')[:300]}")
    return content.decode(errors="replace") if raw else json.loads(content or b"null")
```

思路和 `bootstrap.py` 中的 `api()` 相同，有两点区别。HTTP 错误会让脚本**立即停止**，并给出状态码和 GitLab 回应的前 300 个字符。`raw=True` 返回的是纯文本而不是 JSON：作业日志是文本。

```python
def pid(name):
    return urllib.parse.quote(f"{GROUP}/{name}", safe="")

def latest(name, count=1):
    return api(f"/projects/{pid(name)}/pipelines?per_page={count}")

def jobs(name, pipeline_id):
    return sorted(api(f"/projects/{pid(name)}/pipelines/{pipeline_id}/jobs?per_page=100"), key=lambda j: j["id"])
```

三个一行的辅助函数。`pid("back")` 得到 `app-lab%2Fback`。`latest` 请求最新的几条流水线，最新的在前。`jobs` 列出一条流水线的作业，并**按编号排序**，也就是 GitLab 创建它们的顺序：一个阶段接一个阶段。

```python
def show():
    busy = False
    for name in PROJECTS:
        for p in latest(name, 2):
            print(f"{name:9} #{p['id']:<4} {p['ref']:6} {p['sha'][:8]}  {p['status']}")
            for j in jobs(name, p["id"]):
                waiting_click = j["status"] in ("manual", "skipped", "created") and p["status"] not in BUSY
                if j["status"] in BUSY and not waiting_click:
                    busy = True
                print(f"            {j['stage']:10} {j['name']:16} {j['status']}")
    return busy
```

`show` 打印第 2 步的列表，并**返回**是否还有东西在忙；`--wait` 用的就是这个答案。

- `{name:9}`：把 `name` 写在 9 个字符宽的一列中，让各列对齐。`{p['sha'][:8]}`：前 8 个字符。
- `waiting_click` 就是第 3 步的那个例外：在一条本身已经不忙的流水线中处于 `created` 的作业，是在等待点击，而不是正在运行。

```python
def find_job(project, job_name):
    for p in latest(project, 5):
        for j in jobs(project, p["id"]):
            if j["name"] == job_name:
                return j
    raise SystemExit(f"no job {job_name} in the last pipelines of {project}")
```

`--log` 和 `--play` 都用它：从最新的开始查看最近 5 条流水线，返回**第一个**同名的作业。`return` 会立即离开函数。如果哪条流水线都没有，脚本就以一条清楚的提示停止。

```python
args = sys.argv[1:]
if args[:1] == ["--log"]:
    ...
elif args[:1] == ["--play"]:
    ...
elif args[:1] == ["--wait"]:
    deadline = time.time() + 15 * 60
    while True:
        print(time.strftime("--- %H:%M:%S"))
        if not show() or time.time() > deadline:
            break
        time.sleep(20)
else:
    show()
```

`sys.argv` 是在 `python` 之后输入的词的列表：`sys.argv[1:]` 去掉了脚本自己的名字。第一个词决定走哪个分支：

- `--log`：找到作业，以文本形式获取 `…/jobs/<id>/trace`，打印它的最后几行（给了 `args[3]` 就用它，否则 60 行）。
- `--play`：找到作业，把每个 `KEY=VALUE` 变成 `{"key": …, "value": …}`，然后 `POST` 到 `…/jobs/<id>/play`。
- `--wait`：一个 `while True` 循环，当 `show()` 说没有东西在忙、或者已经超过截止时间时，就 `break` 跳出。`time.sleep(20)` 等待 20 秒。
- 其他任何词，或者什么都不写：执行一次 `show()`。

> **速查 — 第 6 步**
> - 🧩 **辅助函数：**`api`（遇到 HTTP 错误就停止）· `pid` · `latest` · `jobs`（按编号排序）
> - 📋 **`show`**：打印列表，返回“还在忙吗？”
> - 🔎 **`find_job`**：最近 5 条流水线中同名的最新作业
> - ✅ **记住：**`sys.argv` = 你输入的词；第一个词决定分支

---

## 第 7 步 — 自己动手试试

1. **读列表。** 运行 `python status.py`。deploy 的哪条流水线运行了生产链？用 `git -C repos/deploy log --oneline -3` 查看它的提交，再在 📍 App Lab › deploy › Build › Pipelines 中找到同一个编号。
2. **观察一次推送。** 在 `repos/front/lib/render.js` 中改一个词，提交，推送到 `dev`，然后在 `devops-lab` 中运行 `python status.py --wait`。观察 `lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`，然后 deploy 流水线出现。
3. **读日志。** `python status.py --log front image:build 150`。找到镜像回应 `/health` 的那一行：`{"status":"ok","version":"sha-…"}`。
4. **过滤日志。** `python status.py --log deploy e2e:staging 200 | Select-String "ok |FAIL"`。
5. **故意犯个错。** `python status.py --log back nothing`：读一读提示信息。然后运行 `python status.py --log back`（缺少作业名），读一读错误的最后几行。
6. **（可选，会执行操作。）** 在 deploy 的一条 `main` 流水线上，如果 `demo:lancer` 仍然显示 `manual`，运行 `python status.py --play deploy demo:lancer PLAN_SEULEMENT=1`，然后 `--wait`，再用 `python status.py --log deploy demo:infra` 读一读计划。什么都不会被应用。

---

## 第 8 步 — 命令速查表

| 命令 | 读取还是执行操作 | 例子 |
| --- | --- | --- |
| `python status.py` | 读取 | 最近发生了什么？ |
| `python status.py --wait` | 读取，每 20 秒一次 | 刚执行完 `git push` 之后 |
| `python status.py --log <仓库> <作业>` | 读取 | `--log deploy deploy:staging` |
| `python status.py --log <仓库> <作业> <行数>` | 读取 | `--log back image:build 200` |
| `python status.py --play <仓库> <作业>` | **执行操作** | `--play deploy demo:lancer`（部署生产环境） |
| `python status.py --play <仓库> <作业> K=V …` | **执行操作** | `--play deploy demo:lancer PLAN_SEULEMENT=1` |

---

## 第 9 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `IndexError: list index out of range` | 缺少一个参数，例如 `--log back` 没有写作业名 | 同时写上项目**和**作业 |
| `no job … in the last pipelines of …` | 名字拼错了，作业比最近 5 条流水线还早，或者某条规则把它排除了（例如 `staging:bump` 在 `dev` 以外的分支上） | 从 `python status.py` 的输出中复制名字 |
| `HTTP 400 … Unplayable Job` | 对一个不是 `manual` 的作业执行了 `--play`（它已经运行过，或者不是手动作业） | 要再次运行一个已结束的作业，请在 GitLab 中使用 **Retry**（📍 作业页面 › 右上角的 **Retry**） |
| `HTTP 401` | 管理员令牌错误或已过期 | 更新它：[搭建 GitLab](BOOTSTRAP.zh.md)第 2 步第 5 项 |
| `URLError: … refused` 或超时 | GitLab 停止了，或者还在启动 | `docker compose up -d`，然后等待 `(healthy)` |
| 出现 `[32;1m` 这样的奇怪字符 | 日志是原始的；旧的控制台不认识颜色代码 | 使用 Windows Terminal，或者在 GitLab 中阅读日志 |
| 某个作业显示 `failed`，但流水线是 `success` | 这个作业被允许失败（`allow_failure`），例如以退出码 3 结束的 `e2e:staging` | 读一读它的日志：GitLab 把它显示为橙色警告 |
| 新仓库没有出现 | 脚本只认识三个项目 | 把它的名字加到 `PROJECTS` 中 |

---

## 在真实项目中

团队使用 GitLab 官方的命令行工具 **`glab`** 来做同样的事：`glab ci status` 列出当前分支的作业，`glab ci trace` 在作业运行时跟踪它的日志，`glab ci view` 打开一个交互式视图。真实的 GitLab（例如 `https://gitlab.example.com`）还会在流水线失败时发送邮件或聊天消息，所以没有人需要一直盯着。`status.py` 作为一堂课依然有用：它说明所有这些工具，都只是对同一个 API 的几次调用。
