# 部署之前先检查：一步一步看 `validate.sh`

[English](VALIDATE.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

deploy 仓库中的文件决定了什么在哪里运行：哪些版本上预发布环境，有哪些实验室，网关如何为访客选路。其中任何一个文件里的一个笔误，都可能让部署在真实服务器上进行到一半就失败。`validate.sh` 会读取所有这些文件，并在任何东西被部署**之前**检查它们，大约 5 秒，不碰任何服务器，也不需要任何秘密。本指南解释它的六项检查，真实地运行它，并故意弄坏仓库的一个副本，让你看到每一条错误信息。你不需要任何 shell 基础。

| 方式 | 命令或操作 | 它做什么 |
| --- | --- | --- |
| 在你的电脑上 | `docker run … sh scripts/validate.sh`（第 3 步） | 在你提交之前检查你的文件 |
| 推送一个分支或打开一个合并请求 | `git push` | 一条只有 `validate` 一个作业的流水线 |
| 推送到 `main` | `git push`（或合并） | 先运行 `validate`；只有它是绿色时部署才开始 |

![validate.sh：六项检查，按顺序进行，不碰任何服务器](../diagrams/validate-01-six-checks.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，紫色：检查和流水线，灰色：网关，绿色：成功，红色：错误）。每一步都以一个**速查**框结束；第 13 步汇总所有命令。脚本是 `repos/deploy/scripts/validate.sh`；[deploy 仓库](DEPLOY.zh.md)指南解释了它检查的那些文件。

---

## 第 1 步 — 为什么部署之前要检查？

假设 `staging.yml` 写着 `front: sha-ce78123`（少了一个字符）。如果没有检查，流水线会开始部署，向镜像仓库要一个不存在的镜像，然后在中途失败，预发布环境只更新了一半。有了 `validate`，同样的错误会让流水线在它的**第一个**作业就变红，那时什么都还没动。

这个思路有一个名字：**快速失败**（fail fast）。便宜的检查先运行，每次修改都运行；又慢又有风险的工作（服务器、数据库、部署）只在它们之后运行。这就像在把一封信印一千份之前先做拼写检查。

`validate.sh` 只能检查文件**写了什么**，而不能检查服务器会不会同意：它不知道一个镜像是否真的存在于镜像仓库中，也不知道某个端口在你的电脑上是否空闲。这些会在之后由真正干活的作业发现。

> **速查 — 第 1 步**
> - 🚦 **快速失败：** 便宜的检查在前，服务器在后
> - 📄 **检查文件：** 检查它们写了什么，而不是服务器会做什么
> - ✅ **记住：** `validate` 变红意味着什么都没被动过

---

## 第 2 步 — 它读取什么，需要什么

| 文件 | 检查什么 |
| --- | --- |
| `staging.yml` | 预发布环境上那一对版本的两个标签（检查 1） |
| `releases/*.yml` | 每个发布版本的标签（检查 2） |
| `clients/<lab>/instance.yml` | 每个实验室的设置（检查 3） |
| `.gitlab-ci.yml` | 每个实验室都有它的作业（检查 3） |
| `compose/staging/compose.yml`、`compose/prod/compose.yml` | 没有 `latest`，并且是有效的 Compose 文件（检查 4 和 5） |
| `scripts/gateway-render.sh` | 它写出的网关配置（检查 6） |

它只需要一个小型 Linux 的工具：`sh`、`grep`、`sed`，再加上 `docker`（向 Docker Compose 和 HAProxy 征求意见）和 `openssl`（用于检查 6）。它**不需要任何秘密**：没有密码、密钥或令牌。这就是为什么它可以在任何分支和任何合并请求上运行，即使提交者没有部署权限。

它还使用 `scripts/lib.sh` 中的两个辅助函数：`yaml_get 文件 键` 读取一行 `key: value`，`title 文本` 打印一个醒目的步骤标题，比如 `===== clients =====`。

> **速查 — 第 2 步**
> - 📄 **读取：** staging.yml、releases/、clients/、compose/、gateway-render.sh、.gitlab-ci.yml
> - 🧰 **需要：** sh、grep、sed、docker、openssl
> - 🔓 **不需要秘密：** 在每个分支上都安全
> - ✅ **记住：** 辅助函数来自 `scripts/lib.sh`

---

## 第 3 步 — 在你的电脑上运行它

在 PowerShell 中，进入 `repos/deploy`：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"
```

| 部分 | 含义 |
| --- | --- |
| `docker run --rm` | 启动一个一次性容器，结束时删除 |
| `-v "${PWD}:/repo" -w /repo` | 把当前文件夹以 `/repo` 的名字给它看，并从那里开始 |
| `-v /var/run/docker.sock:…` | 让它能和你的 Docker 对话，以运行 Compose 和 HAProxy |
| `docker:29.9.3-cli` | 和流水线作业相同的镜像：同样的工具，同样的结果 |
| `apk add --no-cache openssl` | 加上 `openssl`，就像作业在运行脚本之前做的那样 |
| `sh scripts/validate.sh` | 脚本本身 |

为什么用容器而不是 Git Bash？流水线正是在这个镜像中运行脚本的，所以这里是绿色，那里的作业也会是绿色。在 Git Bash 中，检查 6 也会出问题：Windows 上的 `openssl` 看不懂 `/tmp/…` 这样的路径。

在仓库当前状态下的真实输出：

```
===== staging.yml =====
front: sha-ce78123c
back: sha-d07c2d11

===== releases =====
releases/1.0.0.yml ok
releases/1.1.0.yml ok

===== clients =====
demo ok (release 1.1.0)

===== no 'latest' in compose files =====
ok

===== docker compose config =====
compose/staging ok
compose/prod ok

===== gateway configuration =====
backend no-site
backend staging
backend lab-demo
listen ssh-demo

Everything is valid.
```

每个 `=====` 标题就是一项检查。最后一行 `Everything is valid.`（一切有效），以及退出码 `0`（PowerShell 把它放在 `$LASTEXITCODE` 中），就是流水线所看的东西。

> **速查 — 第 3 步**
> - 🐳 **运行：** 在 `repos/deploy` 中执行那行 `docker run … docker:29.9.3-cli … validate.sh`
> - 🧪 **和作业相同的镜像：** 相同的结果
> - ✅ **记住：** `Everything is valid.` + 退出码 0 = 绿色

---

## 第 4 步 — 检查 1 和 2：固定的标签

`staging.yml` 和 `releases/*.yml` 中的每个镜像标签都必须是以下两种形式之一：

| 形式 | 例子 | 含义 |
| --- | --- | --- |
| `sha-` + 8 个十六进制字符 | `sha-ce78123c` | 由那个提交构建的镜像 |
| `vX.Y.Z` | `v1.1.0` | 一个已发布的版本 |

其他任何形式都会被拒绝，尤其是 **`latest`**。`latest` 是一个会移动的标签：今天它指向一个镜像，明天指向另一个。部署 `latest` 无法重复，无法回滚，也没有人能说清楚正在运行的是什么。固定的标签永远指同一个镜像。

下面是 `staging.yml` 中写 `front: latest` 时发生的事（仓库的一个被弄坏的副本，真实输出）：

```
===== staging.yml =====
front: latest
ERROR: staging.yml: front: 'latest' is not sha-<8 hex> or vX.Y.Z (never latest)
back: sha-d07c2d11
```

> **速查 — 第 4 步**
> - 🏷️ **允许：** `sha-xxxxxxxx` 或 `vX.Y.Z`
> - 🚫 **绝不：** 会移动的 `latest`
> - ✅ **记住：** 固定的标签可以重复部署，也可以回滚

---

## 第 5 步 — 检查 3：每个实验室的文件

对 `clients/` 下的每个文件夹，脚本读取 `instance.yml` 并检查：

| 规则 | 为什么 |
| --- | --- |
| 键 `name`、`release`、`vm_template`、`ssh_port`、`host`、`bucket` 都存在 | 每个部署作业都要读取它们 |
| `releases/<release>.yml` 存在 | 否则实验室会部署一个没有人记录过的版本 |
| `host` 是一个主机名：小写字母、数字、短横线、点 | 网关和证书需要一个真正的名字 |
| `ssh_port` 是 1024 到 65535 之间的数字 | 更小的端口保留给系统 |
| `bucket` 是有效的 S3 名称：3 到 63 个小写字母、数字、点、短横线 | MinIO 拒绝其他名称 |
| `1 <= replicas <= max_replicas <= 8`（两者都可选，默认为 1） | 网关每个站点只有 8 个位置 |
| `.gitlab-ci.yml` 中包含 `lab: <lab>` | 没有它，实验室就没有部署按钮 |
| 主机名、端口和存储桶没有被其他任何东西使用 | 第 6 步 |

一个被弄坏的副本，在 `clients/demo/instance.yml` 中有四个错误（`release: 1.2.0`、`host: Demo.Localhost`、`ssh_port: 8404`、`replicas: 9`），真实输出：

```
===== clients =====
ERROR: demo: release '1.2.0' has no file releases/1.2.0.yml
ERROR: demo: host 'Demo.Localhost' is not a host name (lower case letters, digits, dashes, dots)
ERROR: demo: ssh_port 8404 is already used on the gateway
ERROR: demo: replicas '9' and max_replicas '4' must be numbers with 1 <= replicas <= max_replicas <= 8
demo: 4 error(s)
```

有两点要注意：

- **四个错误一次全部报告。** 脚本不会在第一个错误处停下：它把错误计数然后继续，所以你可以一次全部改好。
- **最后一行总结这个实验室：** `demo: 4 error(s)`（4 个错误）。没有错误的实验室则以 `demo ok (release 1.1.0)` 结尾，发布文件也一样（`releases/1.1.0.yml ok`）。

> **速查 — 第 5 步**
> - 📋 **必需的键：** name、release、vm_template、ssh_port、host、bucket
> - 🔢 **范围：** 端口 1024–65535 · replicas 1 到 8
> - 🧾 **发布文件和 CI 的 include** 必须存在
> - ✅ **记住：** 每个实验室都以 `<lab> ok` 或 `<lab>: N error(s)` 结尾

---

## 第 6 步 — 什么都不能用两次

![三张“已被占用”的清单：实验室不能重复使用其中的值](../diagrams/validate-03-already-used.zh.svg)

两个同名的站点，或者两个在同一个网关端口后面的实验室，会互相遮挡。所以脚本维护三张“已被占用”的清单，并在检查完每个实验室之后把它的值加进去：

| 清单 | 一开始就有 | 为什么是这些 |
| --- | --- | --- |
| 主机名 | `staging.localhost` | 预发布环境的站点 |
| 网关端口 | `80`、`443`、`8404` | 网关的网页端口和它的状态页面 |
| 存储桶 | `app-staging-media` | 预发布环境的存储桶 |

这就是第 5 步中 `ssh_port: 8404` 被拒绝的原因：状态页面已经在用它了。

添加实验室时的一个经典错误，是复制一个已有的文件夹却忘了修改它。一个被弄坏的副本，`clients/demo2` 是从 `clients/demo` 复制来的，真实输出：

```
===== clients =====
demo ok (release 1.1.0)
ERROR: demo2: host 'demo.localhost' is already used by another site
ERROR: demo2: ssh_port 2222 is already used on the gateway
ERROR: demo2: bucket 'app-demo-media' is already used by another environment
demo2: 4 error(s)
ERROR: demo2: no include of ci/labo.yml with 'lab: demo2' in .gitlab-ci.yml
```

（第四行 `ERROR` 出现在总结之后，只是因为两个输出流在屏幕上混在了一起：见第 9 步。）

四个错误，每个对应一件要做的事：一个新的主机名，一个新的端口，一个新的存储桶，以及 `.gitlab-ci.yml` 中这个实验室的那一行（[deploy 仓库](DEPLOY.zh.md)列出了添加实验室的每一步）。

> **速查 — 第 6 步**
> - 📒 **三张清单：** 主机名、网关端口、存储桶
> - 🚫 **一开始就被占用：** staging.localhost · 80、443、8404 · app-staging-media
> - ✅ **记住：** 复制来的实验室文件夹需要新的主机名、端口和存储桶

---

## 第 7 步 — 检查 4 和 5：Compose 文件

**检查 4** 在 `compose/` 中搜索任何 `image: …:latest`，原因同第 4 步。

**检查 5** 请 Docker Compose 本身判断每个文件是否有效：

```
docker compose -f compose/staging/compose.yml config -q
```

`config` 读取文件，填入变量并检查它的结构；`-q`（quiet，安静）在一切正常时什么都不打印。真正的值（密码、标签）只在部署期间才存在，所以脚本给出**假的**值，比如 `BACK_TAG=sha-00000000` 和 `DB_PASSWORD=x`：足以检查结构，而不需要任何秘密。

一个被弄坏的副本，`compose/prod/compose.yml` 中有一个镜像固定为 `latest`，`compose/staging/compose.yml` 中 `back:` 前面用了一个**制表符**（Tab）而不是空格，真实输出：

```
===== no 'latest' in compose files =====
compose/prod/compose.yml:12:    image: busybox:latest

ERROR: an image is pinned to latest
===== docker compose config =====
yaml: line 8: found character that cannot start any token
ERROR: compose/staging/compose.yml is invalid
compose/prod ok
```

`found character that cannot start any token`（发现了一个不能作为任何记号开头的字符）是 YAML 说“这里有个制表符”的方式：YAML 只允许用空格缩进。去第 8 行找。

> **速查 — 第 7 步**
> - 🔍 **检查 4：** `compose/` 中没有 `image: …:latest`
> - 🐳 **检查 5：** 用假的值运行 `docker compose config -q`
> - ✅ **记住：** “cannot start any token” = YAML 中有制表符

---

## 第 8 步 — 检查 6：网关的配置

网关的配置并不存放在仓库中：`scripts/gateway-render.sh` 根据实验室的文件把它**写出来**（[写出网关的配置](GATEWAY-RENDER.zh.md)）。检查 6 确保 HAProxy 会接受它写出的东西：

1. 把配置写到一个临时文件中。
2. 用 `openssl` 生成一个一次性证书（如果证书文件不存在，HAProxy 会拒绝读取配置；真正的证书永远不离开网关）。
3. 启动网关自己的镜像 `haproxy:3.0-alpine`，运行 `haproxy -c`（c 表示 check，检查）：它读取配置然后停止，不启动任何东西。
4. 如果 HAProxy 满意，就打印它找到的路由（`backend …`、`listen …`）。

文件是通过 HAProxy 容器的输入传过去的，而不是通过共享文件夹：这个容器是由你的 Docker 在作业容器旁边启动的，看不到作业的文件夹。

**只有当检查 1 到 5 什么都没发现时，检查 6 才会运行**，否则它会打印 `skipped: fix the errors above first`（跳过：先修正上面的错误）：一个坏掉的实验室文件会生成坏掉的配置，而 HAProxy 的信息只会重复第一个错误。

一个被弄坏的副本，`scripts/gateway-render.sh` 中有一个笔误（`balance roundrbin`），真实输出：

```
===== gateway configuration =====
[NOTICE]   (1) : haproxy version is 3.0.31-f286fee
[ALERT]    (1) : config : parsing [/tmp/haproxy.cfg:61] : balance only supports 'roundrobin', 'static-rr', 'leastconn', … options.
[ALERT]    (1) : config : parsing [/tmp/haproxy.cfg:68] : balance only supports 'roundrobin', 'static-rr', 'leastconn', … options.
[ALERT]    (1) : config : Error(s) found in configuration file : /tmp/haproxy.cfg
[ALERT]    (1) : config : Fatal errors found in configuration.
ERROR: HAProxy refuses the configuration written by scripts/gateway-render.sh
```

行号（61、68）是**写出来的**配置的行号，而不是 `gateway-render.sh` 的行号。要看那个文件，把它打印出来：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
```

第 61 行是路由 `staging` 中的 `balance`，第 68 行是 `lab-demo` 中同样的那一行：模板中的一个笔误，坏了两条路由。

> **速查 — 第 8 步**
> - 🧩 用 gateway-render.sh **写出**，然后在网关的镜像中运行 **`haproxy -c`**
> - 🔐 **一次性证书：** 真正的证书留在网关上
> - ⏭️ 检查 1–5 有错误时**跳过**
> - ✅ **记住：** HAProxy 的行号指向写出来的文件

---

## 第 9 步 — 读懂结果

最后，脚本要么打印 `Everything is valid.` 并以退出码 **0** 结束，要么打印 `N error(s).` 并以退出码 **1** 结束。GitLab 只根据这个数字把作业标为绿色或红色。

`ERROR` 行进入错误输出流（`stderr`），其他行进入正常输出流（`stdout`）。终端会显示两者，但不一定按它们被写出的顺序。在一次被弄坏的运行中，计数提前出现了：

```
===== docker compose config =====
compose/staging ok
5 error(s).
compose/prod ok
```

这没有问题：计数仍然是脚本做的最后一件事。当顺序看起来奇怪时，自己数一数 `ERROR` 行。

> **速查 — 第 9 步**
> - ✅ **0：** `Everything is valid.` · ❌ **1：** `N error(s).`
> - 🔀 **两个输出流：** ERROR 行可能不按顺序出现
> - ✅ **记住：** 退出码决定绿色还是红色

---

## 第 10 步 — 在流水线中

![validate.sh 在哪里运行](../diagrams/validate-02-where-it-runs.zh.svg)

这个作业在 `repos/deploy/.gitlab-ci.yml` 中：

```yaml
validate:
  stage: validate
  tags: [staging-runner]
  before_script:
    - apk add --no-cache openssl >/dev/null
  script:
    - sh scripts/validate.sh
```

它没有 `rules:`，所以它在 deploy 仓库的**每一条**流水线中运行：

- **一个分支或一个合并请求：** 其他作业只在 `main` 上运行，所以流水线只有 `validate`。合并请求上会出现一个红色或绿色的标记。
- **`main`：** `validate` 是第一个阶段。如果它是红色，`prepare`、`gateway:apply`、部署和测试都不会开始。

要在终端中读它的日志（见[在终端里查看流水线](STATUS.zh.md)）：

```powershell
python status.py --log deploy validate
```

**红色的 `validate` 会阻止合并。** deploy 项目打开了 GitLab 的设置 **Pipelines must succeed**（流水线必须成功，位于 **Settings ▸ Merge requests ▸ Merge checks**），而且 `bootstrap.py` 每次运行都会再把它打开一次。没有它，GitLab 只会显示红色标记，却仍然提供 **Merge** 按钮。

真实的测试：一个在 `staging.yml` 中写了 `front: latest` 的合并请求。它的流水线只运行了 `validate`，以 `1 error(s).` 失败；随后 GitLab 拒绝合并它。通过 GitLab 的 API 请求合并时，回答是 `405 Method Not Allowed`，合并请求的状态是 `ci_must_pass`：它的流水线必须先通过。唯一的出路是修正文件并再次推送，这会启动一条新的流水线。

> **速查 — 第 10 步**
> - 🌿 **分支 / 合并请求：** 只有 `validate` 的流水线
> - 🚀 **main：** `validate` 在最前面；它变红会让后面的一切都停下
> - 🔒 **真正阻止合并：** Settings ▸ Merge requests ▸ Pipelines must succeed（已打开，由 `bootstrap.py` 设置）
> - ✅ **记住：** `python status.py --log deploy validate`

---

## 第 11 步 — 阅读代码

最开始几行定下了游戏规则：

```sh
set -eu
. scripts/lib.sh

errors=0
fail() { echo "ERROR: $1" >&2; errors=$((errors + 1)); }
tag_ok() { printf '%s' "$1" | grep -Eq '^(sha-[0-9a-f]{8}|v[0-9]+\.[0-9]+\.[0-9]+)$'; }
```

- `set -eu`：遇到意外的失败（`-e`）或不存在的变量（`-u`）就停止。检查本身从不让脚本停下：它们调用 `fail`。
- `fail` 把 `ERROR: …` 打印到错误输出流，并让 `errors` 加 1。一个小辅助函数 `result` 比较一个实验室或发布文件检查前后的计数器，然后打印 `<名字> ok` 或 `<名字>: N error(s)`。
- `tag_ok` 用一个**正则表达式**（描述文本模式的写法）回答是或否：`sha-` 加上恰好 8 个 `0-9a-f` 中的字符，或者 `v`、数字、点、数字、点、数字。

第 6 步的“已被占用”清单只是用空格隔开每个值的普通文本，用一个 `case` 在里面查找这个值：

```sh
case "$seen_hosts" in *" $host "*) fail "$lab: host '$host' is already used by another site" ;; esac
seen_hosts="$seen_hosts$host "
```

而结尾把计数器变成退出码：

```sh
if [ "$errors" -gt 0 ]; then
  echo "$errors error(s)." >&2
  exit 1
fi
```

> **速查 — 第 11 步**
> - 🛑 **set -eu：** 遇到意外就停 · **fail：** 计数然后继续
> - 🔤 **正则表达式：** 标签、主机名、存储桶的形状
> - ✅ **记住：** 计数器变成退出码

---

## 第 12 步 — 动手试试

弄坏一个文件，运行检查，然后用 git 撤销。在 PowerShell 中，进入 `repos/deploy`：

1. **会移动的标签。** 在 `staging.yml` 中，把 `front:` 这一行改成 `front: latest`。运行第 3 步的命令：一行 `ERROR`，检查 6 被跳过。撤销：`git restore staging.yml`。
2. **副本太多。** 在 `clients/demo/instance.yml` 中设置 `max_replicas: 12`。哪条规则失败了？用 `git restore clients/demo/instance.yml` 撤销。
3. **一个制表符。** 在 `compose/prod/compose.yml` 中，把某个键前面的两个空格换成一个制表符。读一读 YAML 的信息和行号。用 `git restore compose/prod/compose.yml` 撤销。
4. **复制来的实验室。** 把 `clients/demo` 复制成 `clients/demo2`（`Copy-Item -Recurse clients/demo clients/demo2`）。数一数错误，并说出每个错误要求你改什么。撤销：`Remove-Item -Recurse clients/demo2`。

最后总是运行 `git status`：它应该显示什么都没改。

---

## 第 13 步 — 命令速查表

| 我想要…… | 命令（PowerShell，在 `repos/deploy` 中） |
| --- | --- |
| 运行所有检查 | `docker run --rm -v "${PWD}:/repo" -w /repo -v /var/run/docker.sock:/var/run/docker.sock docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null && sh scripts/validate.sh"` |
| 看它是否通过 | `$LASTEXITCODE`（0 = 绿色） |
| 查看它检查的网关配置 | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` |
| 读流水线中作业的日志 | `python status.py --log deploy validate`（在 `devops-lab` 中） |
| 撤销测试时的修改 | `git restore <文件>` |

---

## 第 14 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 验证（validation） | 在使用文件之前先检查它们 | `validate.sh` |
| 快速失败（fail fast） | 先运行便宜的检查，让错误尽早停下 | 第一个阶段 |
| 固定的标签（pinned tag） | 永远指同一个镜像的镜像名 | `sha-ce78123c`、`v1.1.0` |
| `latest` | 在镜像之间移动的标签 | 到处都被拒绝 |
| 正则表达式（regular expression） | 描述文本形状的模式 | `tag_ok`、`host_ok` |
| 退出码（exit code） | 程序结束时给出的数字：0 = 成功 | 有错误后 `exit 1` |
| stdout / stderr | 正常输出流和错误输出流 | `ERROR` 行进入 stderr |
| 空跑检查（dry check） | 让一个工具只读文件而不执行 | `compose config -q`、`haproxy -c` |
| 合并检查（merge check） | 合并请求在合并之前必须通过的规则 | “Pipelines must succeed” |

---

## 第 15 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| `'latest' is not sha-<8 hex> or vX.Y.Z (never latest)` | 一个会移动的标签 | 使用镜像的 `sha-…` 标签 |
| `release '1.2.0' has no file releases/1.2.0.yml` | 实验室指定了一个不存在的发布版本 | 在同一个提交中创建发布文件 |
| `host 'Demo.Localhost' is not a host name` | 名字中有大写字母、空格或 `_` | 只用小写字母、数字、短横线和点 |
| `ssh_port 8404 is already used on the gateway` | 这个端口属于状态页面，或者另一个实验室 | 在 1024 到 65535 之间选一个空闲的端口 |
| `… is already used by another site / environment` | 复制了实验室文件夹却没有修改 | 新的主机名、端口和存储桶 |
| `no include of ci/labo.yml with 'lab: <lab>'` | 实验室没有它的作业 | 在 `.gitlab-ci.yml` 中加上它的阶段和 include |
| `yaml: line 8: found character that cannot start any token` | YAML 文件中有制表符 | 只用空格 |
| `HAProxy refuses the configuration written by scripts/gateway-render.sh` | 模板中有错误 | 读 `[ALERT]` 行；把写出的文件打印出来（第 8 步） |
| `skipped: fix the errors above first` | 前面的检查失败了 | 修正它们；下次就会运行检查 6 |
| 在 Git Bash 中运行时出现关于 `/tmp` 或 `openssl` 的错误 | Windows 程序看不懂 Linux 路径 | 使用第 3 步的 `docker run` 命令 |
| 合并请求无法合并 | `validate` 是红色的，而且“Pipelines must succeed”已打开 | 修正文件并再次推送：会运行一条新的流水线 |

---

## 在真实项目中

每个严肃的仓库都有一个像这样的第一个作业，而且里面通常有好几个工具：检查 YAML 文件的 **yamllint**，检查 shell 脚本的 **shellcheck**，检查 Terraform 的 `terraform validate` 和 `terraform fmt -check`，像这里一样的 `docker compose config` 和 `haproxy -c`，或者检查 Kubernetes 文件的 `helm lint` 和结构校验。团队会用 Conftest 之类的工具加上**策略检查**（“镜像必须有固定的标签”、“不允许公开的存储桶”），并且在推送之前就在开发者的电脑上用 **pre-commit 钩子**运行最快的检查。主分支是**受保护的**：没有人直接推送到它，而一个发往 `gitlab.example.com` 上某个仓库 `main` 的合并请求，要等它的流水线变绿才能合并。原则和本指南一样：在任何服务器读取一个文件之前，先让机器把它读一遍。
