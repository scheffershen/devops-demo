# 写出网关的配置：一步一步看 `gateway-render.sh`

[English](GATEWAY-RENDER.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

挡在每个站点前面的网关只读一个文件：`haproxy.cfg`。没有人手动输入这个文件：一个小脚本 `repos/deploy/scripts/gateway-render.sh` 在每次流水线运行时根据实验环境的文件把它**写出来**。本指南打开这个脚本：它读取什么，一个 shell 脚本怎样打印出一个 91 行的文件，添加一个实验室时会改变什么，以及怎样修改它而不弄坏网关。所有输出都是真实的。你不需要任何 shell 基础。配置中每一行对 HAProxy 意味着什么，在[网关指南](GATEWAY.zh.md)中讲解；这里我们看文本是怎样生成的。

| 命令（PowerShell，在 `repos/deploy` 中） | 它做什么 | 会改变什么吗？ |
| --- | --- | --- |
| `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` | 打印仓库所描述的配置 | 不会，它只打印 |
| `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` | 打印网关现在使用的配置 | 不会 |
| 在 `main` 上 `git push` | 作业 `gateway:apply` 生成这个文件并交给网关 | **会**：网关重新加载 |

![gateway-render.sh：读入文件，写出一份配置](../diagrams/gwr-01-inputs-output.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（绿色：文件和运行中的网关，紫色：脚本和流水线的作业，灰色：固定文本和网关的文件，蓝色：带变量的文本）。每一步都以一个**速查**框结束；第 12 步汇总所有命令。

---

## 第 1 步 — 一个由程序写出的文件

想一想邮件合并：一封带空白的信（`亲爱的 ___`），一份名单，以及一个为名单上每个人打印一封信的程序。`gateway-render.sh` 对网关做的就是同一件事：

| 邮件合并 | `gateway-render.sh` |
| --- | --- |
| 带空白的信 | 配置的固定文本，写在脚本里 |
| 名单 | `STAGING_HOST` 和每个 `clients/<lab>/instance.yml` |
| 打印出来的信 | `haproxy.cfg`，打印在屏幕上 |

为什么不干脆把 `haproxy.cfg` 放在仓库里手动编辑？

- **描述一个实验室只有一个地方。** 实验室的主机名和 SSH 端口只写一次，写在它的 `instance.yml` 中。网关的路由、它的证书和实验室的部署都从那里读取。手写的 `haproxy.cfg` 会是第二份副本，总有人忘记更新它。
- **添加一个实验室会自动加上它的路由**（第 7 步）。
- **网关永远不被手动编辑。** 它的文件始终是脚本针对仓库某一个提交的输出。第一行就是这样说的：

```
# Written by scripts/gateway-render.sh. Do not edit on the gateway: the next pipeline overwrites it.
```

（意思是：由 scripts/gateway-render.sh 写出。不要在网关上编辑：下一条流水线会覆盖它。）这样生成的文件叫作**生成的文件**（generated file），而脚本叫作**模板**（template，或渲染器）。

> **速查 — 第 1 步**
> - ✉️ **邮件合并：** 固定文本 + 一份清单 → 一个文件
> - 📍 **每个实验室一个地方：** `instance.yml`，所有东西都读它
> - ✅ **记住：** 修改脚本或实验室的文件，永远不要修改网关的文件

---

## 第 2 步 — 运行它

脚本只**打印**：它不改变任何东西，不需要秘密，也不需要实验环境在运行。在 PowerShell 中，进入 `repos/deploy`（`docker:29.9.3-cli` 镜像带有 `sh`，而 PowerShell 没有）：

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
```

真实输出的开头几行：

```
# Written by scripts/gateway-render.sh. Do not edit on the gateway: the next pipeline overwrites it.

global
    log stdout format raw local0 info

defaults
    log global
    timeout connect 2s
…
```

一共 91 行。在 Git Bash 中，`sh scripts/gateway-render.sh` 给出同样的文本。

现在来证明网关运行的正是这段文本。把打印出来的文件和网关里的文件比较一下：

```powershell
$rendered = docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
$live = docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg
"rendered: $($rendered.Count) lines, live: $($live.Count) lines"
Compare-Object $rendered $live
```

```
rendered: 91 lines, live: 91 lines
```

`Compare-Object` 什么都没打印：没有一行不同。（如果你的仓库副本有还没推送的修改，两者就会不同，`Compare-Object` 会用 `<=` 标出打印出来的文件中的行，用 `=>` 标出网关的文件中的行。）

> **速查 — 第 2 步**
> - 🖨️ **生成：** `docker run … sh scripts/gateway-render.sh`（或在 Git Bash 中 `sh scripts/gateway-render.sh`）
> - 🔍 **在用的文件：** `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg`
> - ✅ **记住：** `Compare-Object` 没有输出 = 网关运行的正是仓库所说的

---

## 第 3 步 — 它读取什么

脚本读取三类值。其中五个来自 `scripts/lib.sh`，也就是 deploy 脚本共用的辅助文件：

| 变量 | 值 | 在输出中出现在哪里 |
| --- | --- | --- |
| `GATEWAY_CONF` | `/usr/local/etc/haproxy` | 证书的路径：`bind :443 ssl crt /usr/local/etc/haproxy/site.pem` |
| `GATEWAY_SLOTS` | `8` | 每个站点的位置数：`server-template front 8 …` |
| `GATEWAY_STATS_PORT` | `8404` | 状态页面：`bind :8404` |
| `GATEWAY_NETWORK` | `app-edge` | 只出现在一条注释中 |
| `STAGING_HOST` | `staging.localhost`（除非流水线给出别的值） | 预发布环境的路由：`use_backend staging if { … -i staging.localhost }` |

以及每个实验室 `clients/<lab>/instance.yml` 中的两个键：`host`（它的网页路由）和 `ssh_port`（它的 SSH 路由）。没有别的了：不读发布版本，不读存储桶，也不读副本数。

`STAGING_HOST` 可以从外部给出，这正好展示了这种变量是怎样工作的。在 Git Bash 中：

```sh
STAGING_HOST=preview.localhost sh scripts/gateway-render.sh | grep preview
```

```
    use_backend staging if { req.hdr(host),host_only -i preview.localhost }
```

在 `lib.sh` 中，`STAGING_HOST="${STAGING_HOST:-staging.localhost}"` 这一行的意思是“保留从外部给出的值，否则用 `staging.localhost`”。流水线在 `.gitlab-ci.yml` 中设置它，值相同。

> **速查 — 第 3 步**
> - 🧰 **来自 lib.sh：** `GATEWAY_CONF`、`GATEWAY_SLOTS`、`GATEWAY_STATS_PORT`、`GATEWAY_NETWORK`
> - 🏷️ **STAGING_HOST：** 预发布环境的名字，`${…:-默认值}` 保留外部给出的值
> - 📄 **每个实验室：** `host` 和 `ssh_port`，没有别的
> - ✅ **记住：** `instance.yml` 的其他键永远不会改变网关

---

## 第 4 步 — 工具：here-document

几乎整个脚本都由这样的块组成（有删节）：

```sh
cat <<EOF
    default_backend no-site

# Any other name: a plain 404, so nothing is served by accident.
backend no-site
    mode http
    http-request return status 404 content-type "text/plain" string "No site is published under this name.\n"
…
EOF
```

`cat <<EOF … EOF` 是一个 **here-document**（嵌入文档）：两行 `EOF` 之间的所有内容都交给 `cat`，由它打印出来。打印之前，shell 会把每个 `$名字` 替换成变量的值。这就是全部的“模板引擎”：文本，加上由 shell 填写的 `$名字` 空白。

开头的两行定下规则：

```sh
set -eu
. scripts/lib.sh
```

- `set -eu` 在第一个失败的命令处（`-e`）和第一个**不存在的变量**处（`-u`）停止脚本。第二点对模板很重要：拼错的 `$GATEWAY_SLOT` 会让一切停下，而不是打印出一个空白（第 8 步）。
- `. scripts/lib.sh`（一个点，然后一个文件）把 `lib.sh` 读进脚本，这样它的变量和函数在这里也存在。

> **速查 — 第 4 步**
> - 📜 **here-document：** `cat <<EOF` … `EOF` 打印两者之间的文本
> - 🔤 **空白：** 每个 `$名字` 都由 shell 填写
> - 🛑 **set -eu：** 缺少变量就会让脚本停止
> - ✅ **记住：** 模板引擎就是 shell 本身

---

## 第 5 步 — 三个遍历实验室的循环

依赖实验室的部分由三个 `for` 循环写出，每个都遍历同一份清单：

```sh
for lab in $(labs); do
  host="$(yaml_get "clients/$lab/instance.yml" host)"
  echo "    use_backend lab-$lab if { req.hdr(host),host_only -i $host }"
done
```

- `labs`（来自 `lib.sh`）打印 `clients/` 下每个含有 `instance.yml` 的文件夹名，每行一个，按字母顺序。`$( … )` 把这份清单放进 `for`。
- `yaml_get 文件 键`（也来自 `lib.sh`）读取文件中的一行 `key: value`。
- `echo` 为每个实验室打印一行。

第二个循环为每个实验室打印一节 `backend lab-<lab>`，第三个为每个实验室打印一节 `listen ssh-<lab>`：

```sh
for lab in $(labs); do
  port="$(yaml_get "clients/$lab/instance.yml" ssh_port)"
  cat <<EOF
listen ssh-$lab
    mode tcp
    bind :$port
    option tcplog
    timeout client 1h
    timeout server 1h
    server vm app-$lab-vm:22 resolvers docker init-addr none

EOF
done
```

为什么是三个循环而不是一个？因为 HAProxy 要求这些片段放在不同的位置：每一行 `use_backend` 都在 `frontend https` 里面，然后是各个 `backend` 节，然后是 SSH 的各节。脚本从上到下打印文件，所以它要把实验室遍历三遍。

容器名只来自实验室的名字：站点是 `app-prod-<lab>-front`，VM 是 `app-<lab>-vm`。这正是实验室的部署给它的容器起的名字。

> **速查 — 第 5 步**
> - 🔁 **labs：** 每个含有 `instance.yml` 的 `clients/*/`，按字母顺序
> - 📄 **yaml_get：** 文件中的一个 `key: value`
> - 3️⃣ **三个循环：** use_backend 行、backend 节、SSH 节
> - ✅ **记住：** 文件从上到下打印，所以实验室要遍历三遍

---

## 第 6 步 — 91 行，一块一块地看

![91 行，一块一块地看：每一块从哪里来](../diagrams/gwr-02-pieces.zh.svg)

| 输出中的片段 | 由什么生成 |
| --- | --- |
| `global`、`defaults`、`resolvers docker` | 固定文本（注释中提到 `$GATEWAY_NETWORK`） |
| `frontend http`（重定向到 HTTPS） | 固定文本 |
| `frontend https` | 固定文本 + `$GATEWAY_CONF` + `$STAGING_HOST` |
| 每个实验室一行 `use_backend lab-<lab>` | 循环 1（`host`） |
| `default_backend no-site` 和 `backend no-site` | 固定文本 |
| `backend staging` | 固定文本 + `$GATEWAY_SLOTS` |
| 每个实验室一节 `backend lab-<lab>` | 循环 2 |
| 每个实验室一节 `listen ssh-<lab>` | 循环 3（`ssh_port`） |
| `frontend stats` | 固定文本 + `$GATEWAY_STATS_PORT` |

输出中的注释（`# The sites are other containers…`）也是固定文本的一部分：它们写在脚本里，让任何读网关文件的人都能知道每一部分是做什么的。每一节对 HAProxy 意味着什么，在[网关指南第 3 步](GATEWAY.zh.md#第-3-步--阅读-haproxycfg)中讲解。

> **速查 — 第 6 步**
> - ⬜ **固定的：** global、defaults、resolvers、http、no-site
> - 🟦 **带变量的：** https、staging、stats
> - 🟪 **每个实验室一份：** use_backend 行、backend、listen ssh
> - ✅ **记住：** 网关文件中的注释来自脚本

---

## 第 7 步 — 添加一个实验室

![新文件夹 clients/acme/：出现三块，其他什么都不变](../diagrams/gwr-03-add-a-lab.zh.svg)

在仓库的一个副本中，添加了一个文件夹 `clients/acme/`：它是复制的 `clients/demo/`，设置了 `host: acme.localhost`、`ssh_port: 2223` 和它自己的存储桶。再运行一次脚本，比较两次的输出（真实的 `diff`，只保留改变的部分）：

```diff
     use_backend staging if { req.hdr(host),host_only -i staging.localhost }
+    use_backend lab-acme if { req.hdr(host),host_only -i acme.localhost }
     use_backend lab-demo if { req.hdr(host),host_only -i demo.localhost }
…
+backend lab-acme
+    mode http
+    balance roundrobin
+    retry-on conn-failure empty-response
+    http-request disable-l7-retry unless METH_GET
+    server-template front 8 app-prod-acme-front:3000 check resolvers docker init-addr none
+
 backend lab-demo
…
+listen ssh-acme
+    mode tcp
+    bind :2223
+    option tcplog
+    timeout client 1h
+    timeout server 1h
+    server vm app-acme-vm:22 resolvers docker init-addr none
+
 listen ssh-demo
```

从 91 行变成 107 行：一行、一个 7 行的节和一个 8 行的节，各来自一个循环。`acme` 排在 `demo` 前面，因为 `labs` 按字母顺序列出文件夹。没有人为新实验室写一行 HAProxy。

添加实验室的其余工作（它在 `.gitlab-ci.yml` 中的阶段、一个空闲的端口、一个新的存储桶）在 [deploy 仓库指南](DEPLOY.zh.md)中；`validate` 会拒绝主机名或端口已被使用的实验室（[部署之前先检查](VALIDATE.zh.md)，第 6 步）。

> **速查 — 第 7 步**
> - ➕ **新实验室：** +1 行 `use_backend`，+1 节 `backend`，+1 节 `listen ssh`
> - 🔤 **顺序：** 按文件夹名的字母顺序
> - ✅ **记住：** 实验室的路由只来自它自己的文件夹

---

## 第 8 步 — 修改模板：`$` 的陷阱

改变网关的行为（一个超时、一个请求头）意味着修改脚本中的固定文本。那里有一个陷阱在等着你：**shell 会填写 here-document 中的每一个 `$`**，即使你是写给 HAProxy 的。

HAProxy 自己可以读取环境变量，写法是 `${NAME}`。下面是在仓库的一个副本中，把这样一行加进模板后发生的事：

```
    http-request set-header X-Gateway ${HOSTNAME_OF_GATEWAY}
```

shell 试图填写 `${HOSTNAME_OF_GATEWAY}`，找不到这个变量，于是 `set -u` 让脚本停止（真实输出，在 `docker:29.9.3-cli` 镜像中）：

```
scripts/gateway-render.sh: line 8: HOSTNAME_OF_GATEWAY: parameter not set
```

注意行号：**8**，也就是 here-document 开始的地方（`cat <<EOF`），而不是 `$` 所在的地方。当 shell 报出的是一个 here-document 的第一行时，就在整个块里找 `$`。

解决办法是在 `$` 前面加一个反斜杠，它告诉 shell“把这个 `$` 原样打印”：

```
    http-request set-header X-Gateway \${HOSTNAME_OF_GATEWAY}
```

打印出来是

```
    http-request set-header X-Gateway ${HOSTNAME_OF_GATEWAY}
```

这些块的另外两条规则：

- 反斜杠后面跟一个字母会被保留：404 信息末尾的 `\n` 以 `\n` 的形式到达 HAProxy，由 HAProxy 把它变成换行。
- 设置保持四个空格的缩进，节的名字不缩进：输出就是两行 `EOF` 之间的文本，一字不差。

> **速查 — 第 8 步**
> - 💲 在 `cat <<EOF` 中**每个 `$` 都会被填写**
> - ↩️ **`\$`** 为 HAProxy 保留一个 `$`
> - 🔎 **错误报在 `cat <<EOF` 那一行：** 在块里找 `$`
> - ✅ **记住：** 两行 `EOF` 之间的内容会被原样打印

---

## 第 9 步 — 从脚本到网关

打印出的文本通过 deploy 流水线中的两个作业到达网关：

1. **`validate`**（每条流水线）生成文件，并让 HAProxy **检查**它，不启动任何东西：在网关自己的镜像中运行 `haproxy -c`。HAProxy 拒绝的文件会让流水线变红（[部署之前先检查](VALIDATE.zh.md)，第 8 步）。
2. **`gateway:apply`**（在 `main` 上）再生成一次文件，并和网关当前的文件比较：
   - 相同：`configuration: unchanged`（配置：未改变），什么都不发生；
   - 不同：HAProxy 再检查一次，然后网关**重新加载**（读取新文件而不切断已打开的连接），如果端口清单变了（比如添加了新实验室之后）则**重新创建**。

   它的五个步骤在[网关指南第 6 步](GATEWAY.zh.md#第-6-步--gatewayapply-的五个步骤)中讲述，详细内容在[让网关保持最新](GATEWAY-APPLY.zh.md)中。

因为同样的文件总是给出同样的文本，再运行一次流水线不会改变任何东西。也因为网关只接收这段文本，在网关里手动做的修改会在下一条流水线时消失。

> **速查 — 第 9 步**
> - ✅ **validate：** 每条流水线都对生成的文件运行 `haproxy -c`
> - 🔄 **gateway:apply：** 未改变 → 什么都不做 · 改变 → 检查、重新加载（新端口则重新创建）
> - ✅ **记住：** 同样的文件，同样的文本，什么都不用做

---

## 第 10 步 — 一次安全的修改，从头到尾

假设你想让网关等待慢站点 90 秒，而不是 60 秒。在 `repos/deploy` 中：

1. **修改模板。** 在 `scripts/gateway-render.sh` 的 `defaults` 块中：`timeout server 60s` → `timeout server 90s`。
2. **看看结果。** 生成文件并找到那一行：
   ```powershell
   docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh | Select-String "timeout server"
   ```
3. **让 HAProxy 检查它。** 运行 `validate`（命令在[部署之前先检查](VALIDATE.zh.md)第 3 步中）。`Everything is valid.` 表示 HAProxy 接受新文件。
4. **推送一个分支，打开一个合并请求。** 它的流水线运行 `validate`；只有它是绿色时才能合并。
5. **合并。** `main` 的流水线运行 `gateway:apply`，它会让网关重新加载。
6. **检查网关。** `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg | Select-String "timeout server"` 显示 `90s`，而第 2 步的比较又没有输出了。

对模板的任何修改都走同一条路：编辑、生成、检查、合并，然后让流水线把它送达。

> **速查 — 第 10 步**
> - ✏️ **编辑**脚本 · 🖨️ **生成** · ✅ **validate** · 🔀 **合并请求** · 🚀 **main**
> - ✅ **记住：** 只有 `gateway:apply` 会改变网关

---

## 第 11 步 — 动手试试

全部在 `repos/deploy` 中进行；每次修改都用 `git restore` 撤销（或删除你添加的文件夹），最后运行 `git status`。

1. **生成并计数。** 运行第 2 步的命令，并加上 `| Measure-Object -Line`：是 91 吗？
2. **和网关比较。** 运行第 2 步的 `Compare-Object` 那几行。没有输出吗？
3. **添加一个实验室。** `Copy-Item -Recurse clients/demo clients/acme`，然后在 `clients/acme/instance.yml` 中设置 `host: acme.localhost` 和 `ssh_port: 2223`。再生成一次：找到三个新的片段。撤销：`Remove-Item -Recurse clients/acme`。
4. **触发陷阱。** 在某个 `cat <<EOF` 块里一行的末尾加上 `${NOTHING}`，生成，读一读错误和它的行号。然后写成 `\${NOTHING}` 再生成一次。撤销：`git restore scripts/gateway-render.sh`。
5. **临时改变预发布环境的名字。** 在 Git Bash 中：`STAGING_HOST=preview.localhost sh scripts/gateway-render.sh`。哪一行变了？

---

## 第 12 步 — 命令速查表

| 我想要…… | 命令（PowerShell，在 `repos/deploy` 中） |
| --- | --- |
| 打印仓库的配置 | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` |
| 同样的事，在 Git Bash 中 | `sh scripts/gateway-render.sh` |
| 打印网关当前的文件 | `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` |
| 比较两者 | 第 2 步的 `$rendered` / `$live` / `Compare-Object` 那几行 |
| 在输出中找一行 | 加上 `\| Select-String "<文本>"` |
| 让 HAProxy 检查它 | `validate`（[部署之前先检查](VALIDATE.zh.md)，第 3 步） |
| 撤销测试时的修改 | `git restore scripts/gateway-render.sh` |

---

## 第 13 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 生成的文件（generated file） | 由程序写出、从不手写的文件 | `haproxy.cfg` |
| 模板（template） | 带有待填空白的固定文本 | `gateway-render.sh` |
| 渲染 / 生成（render） | 填写模板并打印结果 | 运行这个脚本 |
| here-document（嵌入文档） | 夹在两个标记之间、交给一个命令的一块文本 | `cat <<EOF` … `EOF` |
| 变量展开（variable expansion） | shell 把 `$名字` 替换成它的值 | `$GATEWAY_SLOTS` → `8` |
| 转义（escape） | 让一个字符保持原样的反斜杠 | `\$` |
| 唯一可信来源（single source of truth） | 一件事实只写在一个地方 | 实验室的 `instance.yml` |
| 重新加载（reload） | 程序不停止就重新读取它的配置 | `gateway:apply`、`docker kill -s HUP` |

---

## 第 14 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| 在网关里做的修改消失了 | 下一条流水线重新写出了这个文件 | 修改脚本，然后合并 |
| `line 8: …: parameter not set`（在 Git Bash 中是 `unbound variable`） | `cat <<EOF` 块里有一个本该给 HAProxy 的 `$`，或者变量名拼错了 | 给 HAProxy 的写成 `\$`；脚本自己的变量检查拼写 |
| PowerShell 不认识 `sh` | PowerShell 没有 `sh` | 使用 `docker run … sh scripts/gateway-render.sh` 命令，或者 Git Bash |
| `cat: can't open 'D:/Program Files/Git/usr/local/…'` | Git Bash 把网关里的路径变成了 Windows 路径 | 在 PowerShell 中运行 `docker exec` 命令（或在 Git Bash 中设置 `MSYS_NO_PATHCONV=1`） |
| 新实验室没有路由 | 它的文件夹里没有 `instance.yml`，或者里面没有 `host` | `labs` 只列出含有 `instance.yml` 的文件夹；`validate` 会指出缺少的键 |
| `validate`：`HAProxy refuses the configuration written by scripts/gateway-render.sh` | 模板中有笔误 | 读 `[ALERT]` 行；它们的行号指向打印出来的文件 |
| 打印出来的文件和网关的文件不同 | 你的副本有还没合并的修改，或者 `gateway:apply` 之后还没运行过 | 合并，然后等 `main` 的流水线结束 |

---

## 在真实项目中

生成的配置无处不在。**Ansible** 填写 Jinja2 模板（用 `{{ host }}` 代替 `$host`），实验环境自己的部署就是这样生成 `.env` 的。**Helm** 根据模板和一个值文件生成 Kubernetes 文件。**consul-template** 之类的工具会在服务清单变化时重写代理的配置。在 Kubernetes 上，**入口控制器**（ingress controller）更进一步：你把一条路由描述成一个小对象（“把 `www.example.com` 送到这个服务”），控制器就自己写出并重新加载 HAProxy 或 NGINX 的配置。本指南的思路不变：一个地方描述每个站点，一个程序写出配置，使用之前先检查，没有人手动编辑结果。
