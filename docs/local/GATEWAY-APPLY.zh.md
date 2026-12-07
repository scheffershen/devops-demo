# 让网关保持最新：一步一步看 `gateway-apply.sh`

[English](GATEWAY-APPLY.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

网关是实验环境唯一的一扇门：每个站点和每台实验室 VM 都通过它到达。在 deploy 仓库 `main` 的每一条流水线上，作业 `gateway:apply` 都会运行 `repos/deploy/scripts/gateway-apply.sh`，让网关和仓库保持一致：它的网络、它的 HTTPS 证书、它的配置、它的容器。它分五步完成，每一步**只做缺少的事**，所以大多数运行都以 `Nothing changed.`（什么都没改变）结束。本指南用三次运行的真实日志走一遍这五个步骤：一次什么都没改变，一次让网关重新加载，一次不得不重新创建网关。你不需要任何 shell 基础。

| 在哪里 | 你看到什么 |
| --- | --- |
| `main` 上的 deploy 流水线 | 作业 `gateway:apply`，在 `prepare` 之后、部署预发布环境之前 |
| `python status.py --log deploy gateway:apply`（在 `devops-lab` 中） | 它日志的末尾（[在终端里查看流水线](STATUS.zh.md)） |
| http://localhost:8404 | 网关运行后的状态页面 |

![gateway:apply：五个步骤，每一步只做缺少的事](../diagrams/gwa-01-five-steps.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（紫色：作业的步骤，绿色：无事可做或运行中的站点，蓝色：做了某件事，灰色：问题和当前状态）。每一步都以一个**速查**框结束；第 13 步汇总所有命令。网关的配置本身在[网关指南](GATEWAY.zh.md)中讲解，写出配置的脚本在[写出网关的配置](GATEWAY-RENDER.zh.md)中讲解。

---

## 第 1 步 — 描述结果，而不是动作

写一个设置服务器的脚本有两种方式：

| 一串动作 | 对结果的描述 |
| --- | --- |
| “创建网络。生成证书。启动网关。” | “必须有一个网络、一张对这些名字有效的证书、这份配置，以及一个带这些端口的网关。” |
| 第二次运行会失败：网络已经存在 | 第二次运行发现一切都在，什么都不做 |
| 运行到一半中断会留下一团糟 | 运行到一半中断，下一次会把它补完 |

`gateway-apply.sh` 是用第二种方式写的。每一步都**先看**，只有缺少了什么或者过时了才动手。再运行一次总是安全的。这样的脚本叫作**幂等的**（idempotent）：运行一次还是十次，结果都一样。

所以日志通常的结尾是：

```
Nothing changed.
Status page: http://localhost:8404
```

而当做了某件事时，最后一行会说出来，例如 `Changed: configuration container`（改变了：配置、容器）。

> **速查 — 第 1 步**
> - 🎯 **描述结果：** 先看，只在需要时动手
> - 🔁 **幂等：** 运行一次还是十次，结果相同
> - ✅ **记住：** `Nothing changed.` 是正常的结尾

---

## 第 2 步 — 它在哪里运行，需要什么

这个作业在 `repos/deploy/.gitlab-ci.yml` 中：

```yaml
gateway:apply:
  stage: gateway
  tags: [deploy-runner]
  rules: !reference [.on-main, rules]
  # Two pipelines never change the gateway at the same time.
  resource_group: gateway
  environment:
    name: gateway
    url: http://localhost:8404
  before_script:
    - apk add --no-cache curl openssl >/dev/null
  script:
    - sh scripts/gateway-apply.sh
```

- **只在 `main` 上**（`.on-main`）：分支或合并请求永远不会碰网关。
- **`resource_group: gateway`**：如果 `main` 的两条流水线同时运行，第二个 `gateway:apply` 会等第一个结束。两个作业同时编辑同一个网关可能会把它们的文件搞混。
- **`environment: gateway`**：GitLab 在 **Operate ▸ Environments** 中列出网关，带有指向状态页面的链接和每次运行的历史。
- 作业的镜像中加上了 **`curl` 和 `openssl`**：`curl` 用于第 5 步的检查，`openssl` 用于证书。

脚本需要两个**文件**（File）类型的 CI/CD 变量，由 `bootstrap.py` 创建：`GATEWAY_CA_KEY` 和 `GATEWAY_CA_CERT`，也就是实验环境的证书颁发机构。它们是**受保护的**：只有 `main` 的流水线能拿到它们，这也是这个作业只在 `main` 上运行的又一个原因。脚本开头的几行确保它们存在：

```sh
: "${GATEWAY_CA_KEY:?File variable GATEWAY_CA_KEY missing}" "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"
```

`${名字:?信息}` 在变量为空时带着这条信息停止脚本；前面的 `:` 是一个什么都不做的命令。然后是一个私有的工作文件夹，无论发生什么都会被删除：

```sh
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
```

`trap '…' EXIT` 在脚本结束时运行这条命令，即使是出错之后：在这个文件夹中生成的站点私钥永远不会留在 runner 上。

> **速查 — 第 2 步**
> - 🌿 **只在 main 上**，一次一个（`resource_group: gateway`）
> - 🧭 **Operate ▸ Environments ▸ gateway：** 每次运行，以及状态页面
> - 🔐 **需要：** 文件变量 `GATEWAY_CA_KEY` 和 `GATEWAY_CA_CERT`
> - ✅ **记住：** 工作文件夹在结束时被删除，即使出错也一样

---

## 第 3 步 — 接触网关的文件：`vol`

网关把它的文件放在一个 Docker **卷**（volume）`app-gateway-conf` 上，挂载在 `/usr/local/etc/haproxy`。作业的容器不能直接打开这个卷：它能和 Docker 对话，但卷属于 Docker，而不属于作业。所以每次读写都要经过一个小小的辅助函数：

```sh
vol() { docker run --rm -i -u 0 -v "$GATEWAY_VOLUME:$GATEWAY_CONF" --entrypoint sh "$GATEWAY_IMAGE" -c "$1"; }
```

`vol "cat … "` 用网关自己的镜像启动一个挂载了这个卷的一次性容器，在里面运行一条 shell 命令，然后删除它。有了 `-i`，作业通过管道送进来的内容会交给这条命令：文件就是这样写到卷上的。

你可以用同样的方式只读地查看这个卷。在 PowerShell 中：

```powershell
docker run --rm -v app-gateway-conf:/c:ro alpine:3.20 ls -l /c
```

```
total 16
drwxr-xr-x    2 root     root          4096 Nov 30 15:34 errors
-rw-r--r--    1 root     root          3983 Dec  1 11:13 haproxy.cfg
-rw-------    1 99       99             980 Nov 30 15:34 site.pem
-rw-r--r--    1 root     root            68 Nov 30 15:34 site.sans
```

| 文件 | 它是什么 | 由谁写入 |
| --- | --- | --- |
| `haproxy.cfg` | 配置 | 第 3/5 步 |
| `site.pem` | 证书和它的私钥，只有 HAProxy 的用户（`99`）能读 | 第 2/5 步 |
| `site.sans` | 生成证书时所用的名字清单 | 第 2/5 步 |

> **速查 — 第 3 步**
> - 📦 **卷：** `app-gateway-conf` → `/usr/local/etc/haproxy`
> - 🧰 **vol "…"：** 一个挂载了卷的一次性容器，一条命令
> - ✅ **记住：** 三个文件：`haproxy.cfg`、`site.pem`、`site.sans`

---

## 第 4 步 — 仓库要求什么

在五个步骤之前，脚本从仓库收集两份清单：

```sh
hosts="$STAGING_HOST"
ports="80 443 $GATEWAY_STATS_PORT"
for lab in $(labs); do
  hosts="$hosts $(yaml_get "clients/$lab/instance.yml" host)"
  ports="$ports $(yaml_get "clients/$lab/instance.yml" ssh_port)"
done
```

在今天的实验环境中：主机名 `staging.localhost demo.localhost`，端口 `80 443 8404 2222`。

它根据主机名构建出证书必须覆盖的名字清单，叫作 **SAN**（Subject Alternative Names，主题备用名称），并为按地址进行的检查加上 `localhost` 和 `127.0.0.1`：

```
DNS:staging.localhost,DNS:demo.localhost,DNS:localhost,IP:127.0.0.1
```

这两份清单就是“仓库要求的东西”。每一步都把它们和网关已有的东西比较。

> **速查 — 第 4 步**
> - 🏷️ **hosts：** STAGING_HOST + 每个实验室的 `host` → 证书的名字
> - 🔌 **ports：** 80、443、8404 + 每个实验室的 `ssh_port` → 容器的端口
> - ✅ **记住：** 每一步都把它们和已有的东西比较

---

## 第 5 步 — 1/5 网络

```
===== 1/5 network =====
network app-edge: already there
```

`docker network inspect app-edge` 回答这个网络是否存在；如果不存在，`docker network create app-edge` 会创建它，日志会说 `created`。网关和每个站点的 front 共享这个网络，所以网关可以按名字找到它们。

> **速查 — 第 5 步**
> - 🌐 **app-edge：** 先查看，只在缺少时创建
> - ✅ **记住：** 网关和 front 在这个网络上相遇

---

## 第 6 步 — 2/5 证书

![第 2 步：四个问题决定是否更新证书](../diagrams/gwa-02-certificate.zh.svg)

一张 HTTPS 证书覆盖所有站点的名字。只有当四个问题之一的回答是“否”时，脚本才会生成一张新的，并且日志会说是哪一个：

| 问题 | 回答为否时的日志行 |
| --- | --- |
| 卷上有证书吗？ | `new certificate: there is none yet`（还没有） |
| `site.sans` 和仓库要求的名字清单相同吗？ | `new certificate: the list of host names changed`（主机名清单变了） |
| 它是由这个机构签发的吗（`openssl verify`）？ | `new certificate: the current one is not signed by this authority`（不是由这个机构签发的） |
| 它还能用 30 天以上吗（`openssl x509 -checkend 2592000`，单位是秒）？ | `new certificate: the current one expires in less than 30 days`（30 天内过期） |

否则：`certificate: kept`（证书：保留）。无论哪种情况，日志随后都会显示正在使用的证书（真实输出）：

```
===== 2/5 certificate =====
certificate: kept
subject=CN=staging.localhost
issuer=CN=App Lab local CA
notAfter=Nov 30 15:34:32 2027 GMT
X509v3 Subject Alternative Name: 
    DNS:staging.localhost, DNS:demo.localhost, DNS:localhost, IP Address:127.0.0.1
```

`issuer` 是实验环境的机构，`notAfter` 是有效期的结束（一年），最后一行是它覆盖的名字。

你可以自己只读地问其中最快的两个问题：

```powershell
docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "cat /usr/local/etc/haproxy/site.sans"
docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' /usr/local/etc/haproxy/site.pem" | docker run --rm -i docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null; openssl x509 -noout -checkend 2592000"
```

```
DNS:staging.localhost,DNS:demo.localhost,DNS:localhost,IP:127.0.0.1
Certificate will not expire
```

**需要时，新证书是这样生成的：**

1. 在作业的工作文件夹中为站点生成一把新的**私钥**，以及一个以 `staging.localhost` 命名的**请求**（CSR）。
2. 实验环境的机构（`GATEWAY_CA_KEY`、`GATEWAY_CA_CERT`）用第 4 步的 SAN 为它**签名**，有效期 365 天。
3. `openssl verify` 用机构检查结果。
4. 证书和私钥写成一个文件 `site.pem`，只有 HAProxy 的用户能读；名字清单写到 `site.sans`。

机构自己的私钥只用来签名，永远不会到网关上。而且因为名字来自实验室的文件，**添加一个有新主机名的实验室会自动更新证书**。修改实验室的 SSH 端口则不会：端口不在证书里。

> **速查 — 第 6 步**
> - ❓ **四个问题：** 存在吗？名字相同吗？是我们的机构吗？还有 30 天以上吗？
> - 🆕 **新证书：** 站点私钥在作业中生成，由实验环境的机构签名，`site.pem` + `site.sans`
> - ✅ **记住：** 新的主机名会更新证书；新的端口不会

---

## 第 7 步 — 3/5 配置

配置由 `gateway-render.sh` 打印出来，然后要过三道关：

```sh
sh scripts/gateway-render.sh > "$work/haproxy.cfg"
vol "cat > $GATEWAY_CONF/haproxy.cfg.new" < "$work/haproxy.cfg"
# HAProxy reads the new file without starting. If it refuses it, the gateway keeps its current configuration.
if ! docker run --rm -v "$GATEWAY_VOLUME:$GATEWAY_CONF:ro" "$GATEWAY_IMAGE" haproxy -c -f "$GATEWAY_CONF/haproxy.cfg.new"; then
```

1. 新文件写在当前文件的**旁边**，名为 `haproxy.cfg.new`。
2. HAProxy 检查它（`haproxy -c`）。如果拒绝，`.new` 文件被删除，作业以 `HAProxy refuses this configuration: the gateway keeps the one it has.`（HAProxy 拒绝这份配置：网关保留它现有的那份）失败，网关继续使用当前的文件。坏的配置永远到不了正在运行的网关。
3. `cmp -s` 逐字节比较两个文件。相同：删除 `.new` 文件，`configuration: unchanged`（配置：未改变）。不同：它取代当前的文件，`configuration: replaced`（配置：已替换）。

两次运行中的真实日志行：

```
===== 3/5 configuration =====
configuration: unchanged
```

```
===== 3/5 configuration =====
configuration: replaced
```

第二次是在网关学会把失败的请求重试到另一个副本之后的那次运行（deploy 仓库的提交 `c2db3c3`）：模板变了，所以文件也变了。

> **速查 — 第 7 步**
> - 📝 **写在旁边：** `haproxy.cfg.new`
> - 🛡️ **haproxy -c：** 拒绝 → 当前文件保留，作业失败
> - ⚖️ **cmp：** 相同 → unchanged · 不同 → replaced
> - ✅ **记住：** 被拒绝的文件永远到不了正在运行的网关

---

## 第 8 步 — 4/5 容器：重新加载还是重新创建

![第 4 步：重新加载网关，还是重新创建它](../diagrams/gwa-03-reload-or-recreate.zh.svg)

脚本用一行读出正在运行的网关的三个事实：

```sh
state="$(docker inspect -f '{{.State.Running}}|{{.Config.Image}}|{{index .Config.Labels "app.gateway.ports"}}' "$GATEWAY_NAME" 2>/dev/null)" || state=missing
```

它是否在运行、用的是哪个镜像、发布了哪些端口。端口保存在容器的一个**标签**（label）`app.gateway.ports` 中，在创建容器时写入。你可以读出同样的一行：

```powershell
docker inspect -f '{{.State.Running}}|{{.Config.Image}}|{{index .Config.Labels "app.gateway.ports"}}' app-gateway
```

```
true|haproxy:3.0-alpine|80 443 8404 2222
```

然后它和仓库要求的 `true|haproxy:3.0-alpine|<第 4 步的端口>` 比较：

- **相同，并且第 1–3 步什么都没改变：** `app-gateway: running, nothing to reload`（正在运行，无需重新加载）。
- **相同，但有东西改变了**（新证书或新配置）：`docker kill -s HUP app-gateway`，然后 `app-gateway: reloaded`（已重新加载）。`HUP` 是一个让 HAProxy 重新读取文件的信号。这是**重新加载**，不是重启：已经打开的连接，比如部署的 SSH 会话，不会被切断。
- **不同**（缺失、已停止、换了镜像、换了端口）：删除容器并重新创建，每个端口都带上 `-p 127.0.0.1:<端口>:<端口>`。Docker 在创建容器时就固定了它的端口，所以新端口需要一个新容器。日志会说 `replacing app-gateway (was: …)`（替换 app-gateway，之前是：…），然后是 `created, ports …`（已创建，端口 …）。

> **速查 — 第 8 步**
> - 🔎 **状态：** `是否运行|镜像|端口标签`
> - 🔄 **相同 + 有改变：** 用 `HUP` 重新加载，已打开的连接保留
> - 🆕 **不同：** 删除，用 `docker run` 带上每个绑定在 `127.0.0.1` 上的端口
> - ✅ **记住：** 新端口总是意味着新容器

---

## 第 9 步 — 5/5 检查：像访客一样提问

最后，脚本像访客那样向网关提问：

| 问题 | 期望 | 失败时 |
| --- | --- | --- |
| `https://127.0.0.1/`，用实验环境的机构检查证书 | `404`：没有站点叫这个名字，所以是网关自己的回答，经由有效的 HTTPS | `the gateway does not answer over HTTPS after 30s`，并附上网关最后 20 行日志 |
| `http://staging.localhost/` | `301` 跳转到 `https://staging.localhost/` | `plain HTTP is not redirected to HTTPS (got: …)` |
| `https://<每个主机名>/versions` | `200`（站点在运行）或 `503`（路由存在，站点还没部署） | `https://<主机名> : no route (status …)` |

放弃之前它会重复询问一段时间（第一个问题 15 次，每次间隔 2 秒；每个主机名 10 次）：刚创建或刚重新加载的网关需要一点时间。真实的日志行：

```
===== 5/5 check =====
HTTPS answers, certificate accepted with the lab's authority
plain HTTP is redirected to HTTPS
https://staging.localhost : routed, site up
https://demo.localhost : routed, site up
```

`503` 是有意接受的：在一个新实验室的第一条流水线上，网关是在实验室的站点部署**之前**设置好的，检查只证明路由存在。

> **速查 — 第 9 步**
> - 🔐 **按地址：** 经由有效 HTTPS 的 404
> - ↪️ **HTTP：** 301 跳转到 HTTPS
> - 🛣️ **每个主机名：** 200，或者站点还没部署时的 503
> - ✅ **记住：** 只有网关这样回答时，作业才是绿色的

---

## 第 10 步 — 三次真实的运行

GitLab 保存每个作业的日志。下面是实验环境中三次 `gateway:apply` 运行的对比：

| 作业 | 运行的原因 | 1/5 | 2/5 | 3/5 | 4/5 | 最后一行 |
| --- | --- | --- | --- | --- | --- | --- |
| 402 | 修改了 `validate.sh`，与网关无关 | already there | kept | unchanged | nothing to reload | `Nothing changed.` |
| 382 | `gateway-render.sh` 中网关的重试规则改变了 | already there | kept | replaced | reloaded | `Changed: configuration` |
| 260 | 一次测试：demo 实验室的 `ssh_port` 设为 `2223` | already there | kept | replaced | 先替换，再创建 | `Changed: configuration container` |

作业 260 中容器的部分，真实输出：

```
===== 4/5 container =====
replacing app-gateway (was: true|haproxy:3.0-alpine|80 443 8404 2222)
app-gateway: created, ports 80 443 8404 2223
```

下一个提交撤销了这次测试，下一次运行做了相反的事：`was: …2223`，`created, ports 80 443 8404 2222`。注意两次运行都保留了证书：端口不是名字。

> **速查 — 第 10 步**
> - 😴 **没有新东西：** `Nothing changed.`
> - 📝 **模板改变了：** `replaced` + `reloaded`
> - 🔌 **端口改变了：** `replaced` + 新容器，证书保留
> - ✅ **记住：** 最后一行说明这次运行做了什么

---

## 第 11 步 — 阅读代码

这个脚本有三个习惯值得借鉴：

**每个改变一个词。** 一个变量收集做过的事，结尾把它打印出来：

```sh
changed=""
```

```sh
  changed="$changed certificate"
```

```sh
if [ -n "$changed" ]; then echo "Changed:$changed"; else echo "Nothing changed."; fi
```

**用一个 `case` 判断一行事实。** 不是三个单独的测试，而是把状态写成一个字符串，把期望的状态写成一个模式：

```sh
case "$state" in
  "true|$GATEWAY_IMAGE|$ports")
```

**失败之前再问一次。** 检查使用带计数器的 `until … do … done`，这样一个需要两秒才能启动的网关不会让作业失败：

```sh
until code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 --cacert "$GATEWAY_CA_CERT" https://127.0.0.1/)" && [ "$code" = 404 ]; do
```

> **速查 — 第 11 步**
> - 🧾 **changed：** 每做一件事记一个词
> - 🧩 **case：** 一个事实字符串，一个模式
> - ⏳ **until：** 再问一次，然后带着清楚的信息失败
> - ✅ **记住：** 说清楚你做了什么，以及为什么失败

---

## 第 12 步 — 动手试试

下面这些都只读；没有任何一个会改变网关。

1. **读最后一次运行。** 在 `devops-lab` 中：`python status.py --log deploy gateway:apply 40`。找到五个标题和最后一行。
2. **打开环境。** 在 GitLab 中打开 deploy 项目，然后 **Operate ▸ Environments ▸ gateway**：`gateway:apply` 的每次运行都列在那里。
3. **查看卷。** `docker run --rm -v app-gateway-conf:/c:ro alpine:3.20 ls -l /c`。哪个文件只有 HAProxy 的用户能读？
4. **问证书的问题。** 运行第 6 步的两条命令。如果有一个名为 `acme`、主机名为 `acme.localhost` 的实验室，`site.sans` 会变成什么？
5. **读容器的事实。** 运行第 8 步的 `docker inspect` 命令。如果一个实验室的 `ssh_port` 变成 `2223`，哪一部分会改变，下一次运行会做什么？

要真正再运行一次这个作业，请用 GitLab：打开 `main` 的最后一条流水线，重试 `gateway:apply`。如果仓库里没有新东西，它会以 `Nothing changed.` 结束。

---

## 第 13 步 — 命令速查表

| 我想要…… | 命令 |
| --- | --- |
| 读最后一次运行的日志 | `python status.py --log deploy gateway:apply 40`（在 `devops-lab` 中） |
| 列出网关的文件 | `docker run --rm -v app-gateway-conf:/c:ro alpine:3.20 ls -l /c` |
| 查看证书的名字 | `docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "cat /usr/local/etc/haproxy/site.sans"` |
| 查看正在运行的网关的事实 | `docker inspect -f '{{.State.Running}}\|{{.Config.Image}}\|{{index .Config.Labels "app.gateway.ports"}}' app-gateway` |
| 查看正在使用的配置 | `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` |
| 查看网关自己的日志 | `docker logs --tail 20 app-gateway` |
| 打开状态页面 | http://localhost:8404 |
| 再运行一次作业 | GitLab：`main` 的最后一条流水线 ▸ `gateway:apply` ▸ 重试 |

---

## 第 14 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 幂等（idempotent） | 再运行一次得到同样的结果 | `Nothing changed.` |
| 卷（volume） | 由 Docker 保存、在任何容器之外的存储 | `app-gateway-conf` |
| 证书颁发机构（certificate authority） | 为浏览器应该信任的证书签名的密钥 | `GATEWAY_CA_KEY`、`GATEWAY_CA_CERT` |
| SAN | 证书对其有效的一个名字 | `DNS:demo.localhost` |
| CSR | 发给机构的证书请求 | 工作文件夹中的 `site.csr` |
| 重新加载（reload） | 不停止就重新读取配置 | `docker kill -s HUP` |
| 标签（label） | 附在容器上的一条注记 | `app.gateway.ports` |
| 资源组（resource group） | GitLab 让作业一次只运行一个的方式 | `resource_group: gateway` |
| 环境（environment） | GitLab 知道某个作业部署到的地方 | **Operate ▸ Environments ▸ gateway** |

---

## 第 15 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| `File variable GATEWAY_CA_KEY missing` | 机构的 CI/CD 变量不存在，或者类型不是 File | 再运行一次 `python bootstrap.py`（[搭建 GitLab](BOOTSTRAP.zh.md)） |
| `HAProxy refuses this configuration: the gateway keeps the one it has.` | `gateway-render.sh` 中有错误 | 读它上面的 `[ALERT]` 行；`validate` 在合并之前就会显示同样的内容（[部署之前先检查](VALIDATE.zh.md)） |
| `the gateway does not answer over HTTPS after 30s` | 网关没有启动，或者它的证书被拒绝了 | 读它下面打印的 20 行日志；`docker logs app-gateway` |
| `plain HTTP is not redirected to HTTPS` | 80 端口上回答的是别的东西 | 电脑上是否有别的程序在用 80 端口？ |
| `https://<主机名> : no route (status 404)` | 网关不认识这个名字 | 它的实验室没有 `instance.yml` 或没有 `host`；或者还没有重新加载 |
| 创建网关时出现 `port is already allocated` | 另一个程序或容器在用其中一个端口 | 释放那个端口，或者另选一个 `ssh_port` |
| 在网关里做的修改消失了 | 下一次运行重新写入了文件 | 改为修改仓库 |
| 添加新实验室后浏览器对证书发出警告 | 这个浏览器不信任实验环境的机构 | 一次性信任 `secrets/gateway_ca.crt`（[网关指南](GATEWAY.zh.md)，第 5 步） |

---

## 在真实项目中

同样的思路，配上专门的工具。**Ansible** 的任务就像这些步骤一样工作：每个任务报告 `ok`（无事可做）或 `changed`（已改变），而一个“处理器”（handler）只在有东西改变时才重新加载服务。证书通常通过 **ACME** 从公共机构获得，例如用 **certbot** 或 Kubernetes 的 **cert-manager** 从 Let's Encrypt 获得，它们会在证书到期前大约 30 天自动续期，用于 `www.example.com` 这样的名字。在 **Kubernetes** 上，一个控制器一直在运行一个和这个脚本很像的循环：比较要求的和已有的，修复两者的差别。HAProxy 和 NGINX 都能在不切断已打开连接的情况下重新加载，就像这里一样。无论用什么工具：先看再动手，使用之前先检查配置，重新加载而不是重启，并且清楚地说出改变了什么。
