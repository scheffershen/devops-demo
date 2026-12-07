# 网关：导览

[English](GATEWAY.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

实验环境的每个网站，以及实验室的服务器，都要通过**一扇门**访问：容器 `app-gateway`，里面运行着 **HAProxy**。[教程第 10 课](TUTORIAL.zh.md)从外部展示了它：打开一个页面、看状态页、停掉一个站点。本指南把它打开来看：逐行阅读配置，一个名字如何通往一个站点，HTTPS 和它的证书如何工作，SSH 如何穿过它，以及作业 `gateway:apply` 的五个步骤做了什么。你不需要任何网络基础。

| 什么 | 在哪里 |
| --- | --- |
| 容器 | `app-gateway`，镜像 `haproxy:3.0-alpine`，随 Docker 自动重启 |
| 它的配置和证书 | Docker 卷 `app-gateway-conf`（`haproxy.cfg`、`site.pem`） |
| 它和各站点共用的网络 | `app-edge` |
| 谁写配置 | `repos/deploy/scripts/gateway-render.sh` |
| 谁应用配置 | `repos/deploy/scripts/gateway-apply.sh`，由作业 `gateway:apply` 在 `main` 的每条流水线上运行 |
| 实验环境的证书颁发机构 | `devops-lab/secrets/gateway_ca.crt`（和 `.key`），CI/CD 变量 `GATEWAY_CA_CERT` / `GATEWAY_CA_KEY` |
| 状态页 | http://localhost:8404 |

![一个网关，四扇门](../diagrams/gateway-01-routes.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，灰色：网关，蓝色：站点，绿色：服务器或受信任的东西，红色：拒绝）。每一步都以一个**速查**框结束；第 12 步和第 13 步汇总全部内容。

---

## 第 1 步 — 为什么只要一扇门？

如果没有网关，每个站点都要在你的电脑上发布自己的端口：预发布环境用 8081，实验室用 8082，实验室的服务器用 2222，以此类推。每个新站点都意味着要记住一个新端口，而且每个站点都得自己处理 HTTPS。

有了网关：

- **一个入口。** 只有网关为各个站点发布端口。站点和实验室的服务器**一个端口都不**发布：它们在私有的 Docker 网络上，除了通过网关，你的电脑访问不到它们。
- **用名字代替端口。** `https://staging.localhost` 和 `https://demo.localhost` 都用 443 端口；你输入的**名字**决定请求去哪里。
- **HTTPS 集中在一处。** 只有网关持有证书和它的私钥。网关后面的站点在私有网络上使用普通 HTTP。
- **一个地方就能看清。** 每个请求都经过网关，所以它的日志和状态页能显示整个实验环境。

接收请求、再把它们交给正确服务器的程序叫作**反向代理（reverse proxy）**。HAProxy 是很常见的一种；真实项目经常把它运行在防火墙上。

> **速查 — 第 1 步**
> - 🚪 **一扇门**：只有 `app-gateway` 发布端口；站点一个都不发布
> - 🏷️ **按名字**：你输入的主机名决定去哪个站点
> - 🔐 **HTTPS**：在网关结束，只有网关持有证书
> - ✅ **记住**：网关是一个反向代理：先接收，再转交

---

## 第 2 步 — 四扇门

网关发布四个端口，全都在 `127.0.0.1` 上（只有你的电脑能访问）：

| 端口 | 配置中的名字 | 它做什么 |
| --- | --- | --- |
| 80 | `frontend http` | 对每个请求都回答一个重定向，指向同一地址的 HTTPS 版本（`301`） |
| 443 | `frontend https` | 结束 HTTPS，读取主机名，把请求交给对应的站点 |
| 2222 | `listen ssh-demo` | 把原始 TCP 转发给实验室虚拟机的 SSH 服务 `app-demo-vm:22` |
| 8404 | `frontend stats` | 状态页，只读 |

从网关网络上的一个容器发出请求，得到的真实回答：

```
https://staging.localhost/versions → {"front":"sha-ce78123c","back":"sha-d07c2d11","database":"ok","environment":"staging"}
https://localhost/                 → 404 "No site is published under this name."
http://staging.localhost/          → 301 https://staging.localhost/
```

> **速查 — 第 2 步**
> - 🌐 **80** → 重定向 · **443** → 各个站点 · **2222** → 实验室的 SSH · **8404** → 状态页
> - ✅ **记住**：每个端口都只监听 `127.0.0.1`：你网络中的其他人访问不到实验环境

---

## 第 3 步 — 阅读 `haproxy.cfg`

网关的全部配置大约 90 行，由 `gateway-render.sh` 生成。你可以在 Git Bash 中、在 `repos/deploy` 里自己打印出来：`sh scripts/gateway-render.sh`（[写出网关的配置](GATEWAY-RENDER.zh.md)讲解这个脚本本身）。HAProxy 的文件由若干**段**（section）组成：行首一个关键字，后面跟着缩进的设置。

### `global` 和 `defaults`

```
global
    log stdout format raw local0 info
defaults
    log global
    timeout connect 2s
    timeout client 60s
    timeout server 60s
    default-server inter 1s fall 2 rise 2
    option redispatch
    retries 2
```

- `log stdout`：每个请求都写到容器的输出中，所以 `docker logs app-gateway` 能显示它。
- 三个超时：连接站点最多 2 秒，任何一边沉默 60 秒后关闭连接。一个卡住的站点不会永远占着访客，一个刚刚停掉的副本也会很快被放弃。
- `default-server inter 1s fall 2 rise 2`：每个服务器（站点的每个副本）**每秒**检查一次；连续 **2** 次检查失败就算下线，连续 2 次成功又算上线。
- `option redispatch` + `retries 2`：如果某个请求连接一个副本失败，就改送给**另一个**副本，最多两次。

### `resolvers docker`：按名字找到站点

```
resolvers docker
    nameserver dns 127.0.0.11:53
    hold valid 5s
```

站点是其他容器。每次部署重新创建它们时，它们的**地址**都会变；它们的**名字**不会变。`127.0.0.11` 是 Docker 在网络内部自己的域名服务器。有了这一段，HAProxy 会一次又一次地问它（`hold valid 5s`）：重新创建的容器几秒钟内就能被找到，网关不需要任何改动。

### 两扇网页之门

```
frontend http
    mode http
    bind :80
    http-request redirect scheme https code 301

frontend https
    mode http
    bind :443 ssl crt /usr/local/etc/haproxy/site.pem alpn h2,http/1.1
    option forwardfor
    http-request set-header X-Forwarded-Proto https
    use_backend staging if { req.hdr(host),host_only -i staging.localhost }
    use_backend lab-demo if { req.hdr(host),host_only -i demo.localhost }
    default_backend no-site
```

- **frontend** 是一扇负责接收的门。`bind :80` = 监听 80 端口。
- 80 端口只做重定向（`301` = “永久移动”）：浏览器会通过 HTTPS 重新访问。
- `bind :443 ssl crt …/site.pem`：在 443 端口上，用 `site.pem` 中保存的证书和私钥进行 TLS 通信。HTTPS 就在这里**结束**。`alpn h2,http/1.1` 允许使用浏览器更喜欢的 HTTP/2。
- `option forwardfor` 和 `X-Forwarded-Proto https` 告诉站点是谁发起的请求、请求是通过 HTTPS 来的，因为站点本身只看到来自网关的普通 HTTP。
- `use_backend staging if { req.hdr(host),host_only -i staging.localhost }`：读取请求的 `Host` 头（访客输入的名字），去掉端口（`host_only`），不区分大小写地比较（`-i`）。如果是 `staging.localhost`，就把请求交给 backend `staging`。
- `default_backend no-site`：其他任何名字都交给 `no-site`。

### backend：请求被送到哪里

```
backend no-site
    http-request return status 404 content-type "text/plain" string "No site is published under this name.\n"

backend staging
    mode http
    balance roundrobin
    retry-on conn-failure empty-response
    http-request disable-l7-retry unless METH_GET
    server-template front 8 app-staging-front:3000 check resolvers docker init-addr none
```

`backend lab-demo` 也一样，只是换成 `app-prod-demo-front:3000`。

- **backend** 是请求被送去的地方。`no-site` 哪里都不送：它自己回答 `404`，所以不会意外地提供任何内容。
- `server-template front 8 app-staging-front:3000`：最多 **8 个服务器** `front1` … `front8`，由 Docker 的 DNS 为 `app-edge` 上的名字 `app-staging-front` 返回的每个副本填充，端口 3000。一个站点可以运行多个 front 副本，网关不需要新加一行就能跟上。后面没有副本的位置在状态页上显示为 `MAINT (resolution)`。
- `balance roundrobin`：请求轮流分给各个副本。
- `check`：网关每秒敲一次每个副本的门。不回应的副本不会收到请求；一个副本都不回应的站点，访客会很快得到 `503`，而不是一直等。
- `retry-on conn-failure empty-response`：当某个副本拒绝连接，或者没有回答就关闭了连接，网关会尝试另一个副本。`http-request disable-l7-retry unless METH_GET` 把这第二次尝试限制在 `GET` 和 `HEAD` 上，它们发送两次也是安全的：表单（`POST`）永远不会被发送两次。
- `init-addr none`：即使站点还不存在也照样启动，第一次时正是这种情况。

**这些规则带来的变化，实测结果。** 在负载测试运行时停掉实验室 front 的一个副本。加这些规则之前：966 个请求中有 6 个失败，并且有大约 10 秒的低谷。加了之后：1427 个请求中 0 个失败，没有低谷。[扩缩容指南](SCALING.zh.md)会运行这些副本和负载测试。

### SSH 和状态页

```
listen ssh-demo
    mode tcp
    bind :2222
    timeout client 1h
    timeout server 1h
    server vm app-demo-vm:22 resolvers docker init-addr none

frontend stats
    bind :8404
    stats enable
    stats uri /
    stats refresh 5s
```

- `listen` 是把 frontend 和 backend 合在一起的一段。`mode tcp`：HAProxy 不读取经过的内容；它只把字节从 2222 端口搬到虚拟机的 22 端口（第 8 步）。
- 超时是一小时：Ansible 的某个任务可能让它的 SSH 连接沉默很久。
- `stats`：8404 端口上的状态页，每 5 秒刷新一次。

> **速查 — 第 3 步**
> - 📄 **段：**`global`、`defaults`、`resolvers`、`frontend`（接收）、`backend`（送往）、`listen`（两者合一）
> - 🏷️ **路由：**`use_backend <站点> if { req.hdr(host),host_only -i <名字> }`
> - 🧩 **server-template front 8**：每个站点最多 8 个副本，轮流分配（`roundrobin`）
> - 🩺 **check** 每秒一次：不回应的副本不会收到请求；失败的 `GET` 会在另一个副本上重试
> - ✅ **记住**：绝不在网关上修改这个文件；下一条流水线会覆盖它

---

## 第 4 步 — 一个名字如何通往网关

1. **名字变成地址。** 对浏览器来说，每个以 `.localhost` 结尾的名字都表示“这台电脑”（`127.0.0.1`）。所以 `staging.localhost` 和 `demo.localhost` 不需要任何 DNS 记录。
2. **地址通往网关。** `127.0.0.1` 的 443 端口由 `app-gateway` 发布。
3. **TLS 检查名字。** 在任何页面之前，浏览器和网关先商定加密方式。浏览器发送它想要的名字（这叫作 **SNI**），并检查证书是否对这个名字有效（第 5 步）。
4. **名字选择站点。** TLS 建立之后，请求在它的 `Host` 头中再次带上这个名字，`use_backend` 据此选择站点。

不是浏览器的程序不知道 `.localhost` 的规则，所以流水线的作业要说明网关在哪里：`scripts/lib.sh` 中的 `curl --resolve staging.localhost:443:127.0.0.1`，以及在实验室最后检查之前加到 `/etc/hosts` 中的一行 `127.0.0.1 demo.localhost`。在真实项目中，这件事由 DNS 记录来完成。

> **速查 — 第 4 步**
> - 🧭 **.localhost** → 在浏览器中就是 `127.0.0.1`，不需要 DNS
> - 🔎 **SNI**（在 TLS 中）和 **Host**（在 HTTP 中）都带着你输入的名字
> - ✅ **记住**：在浏览器之外，要告诉程序这个名字在哪里（`--resolve`、`/etc/hosts`）

---

## 第 5 步 — HTTPS 和证书

![实验环境中的 HTTPS：谁签发，谁检查](../diagrams/gateway-03-certificate.zh.svg)

当一个 HTTPS 站点的**证书**是由浏览器已经信任的**颁发机构**签发的，浏览器才会信任这个站点。公开的网站使用公开的颁发机构。实验环境做不到这一点（`.localhost` 名字不属于任何人），所以它有**自己的颁发机构**，只为这个实验环境而建：

| | 实验环境的颁发机构 | 站点证书 |
| --- | --- | --- |
| 名字 | `CN=App Lab local CA` | `CN=staging.localhost` |
| 有效期 | 10 年（到 2036 年） | 1 年，剩余不到 30 天时由作业更新 |
| 覆盖的名字 | （用来签发别的证书） | `staging.localhost`、`demo.localhost`、`localhost`、`127.0.0.1` |
| 公开部分 | `secrets/gateway_ca.crt` | 在网关上的 `site.pem` 中 |
| 私钥 | `secrets/gateway_ca.key` 和受保护的 CI/CD 变量 `GATEWAY_CA_KEY` | 由作业生成，**只**保存在网关上 |

从网关网络上的一个容器读取真实的证书：

```
subject=CN=staging.localhost
issuer=CN=App Lab local CA
notAfter=Nov 30 15:34:32 2027 GMT
X509v3 Subject Alternative Name:
    DNS:staging.localhost, DNS:demo.localhost, DNS:localhost, IP Address:127.0.0.1
```

**为什么浏览器会警告。** 你的浏览器不认识 “App Lab local CA”，所以第一次会显示警告；点 **高级 › 继续** 即可访问。要让你的 Windows 账户（Chrome 和 Edge）信任实验环境的颁发机构，只需执行一次：

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

用 `certutil -delstore -user Root "App Lab local CA"` 撤销。实验环境中没有任何地方要求你这么做。

**为什么未知的名字在 404 之前就失败了。** 证书只列出了四个名字。对于任何其他名字，例如 `nothing.localhost`，TLS 检查在网关能回答之前就失败了，`curl` 以退出码 60 停止。`https://localhost/` 在名单中，所以它能到达网关自己的 `404`。

> **速查 — 第 5 步**
> - 🏛️ **颁发机构：**`App Lab local CA`，10 年；它的私钥只在 `gateway:apply` 中用于签名
> - 📜 **站点证书**：4 个名字，1 年，剩余不到 30 天时自动更新
> - ⚠️ **浏览器警告**：是预期的；`certutil -addstore -user Root secrets\gateway_ca.crt` 可以消除它
> - ✅ **记住**：证书中没有的名字会在 TLS 阶段失败，到不了任何路由

---

## 第 6 步 — `gateway:apply` 的五个步骤

![gateway:apply 的五个步骤](../diagrams/gateway-02-apply.zh.svg)

这个作业在 `main` 的每条流水线上、在部署预发布环境之前运行 `scripts/gateway-apply.sh`（[让网关保持最新](GATEWAY-APPLY.zh.md)用真实日志跟随它）。它描述的是一个**结果**，而不是一串操作，所以再运行一次什么都不会改变：

1. **网络**：如果 `app-edge` 不存在，就创建它。
2. **证书**：只有在以下情况才生成新证书：还没有证书、名字列表变了、由别的颁发机构签发、或者 30 天内到期。否则显示 `certificate: kept`。
3. **配置**：用 `gateway-render.sh` 写出文件，然后让 HAProxy 在不启动的情况下**检查**它（`haproxy -c`）。被 HAProxy 拒绝的文件永远不会替换当前的配置，作业以 `HAProxy refuses this configuration: the gateway keeps the one it has.` 失败。内容相同的文件显示 `configuration: unchanged`。
4. **容器**：如果它在用同样的镜像和同样的端口运行，就**重新加载**它（`docker kill -s HUP`）：HAProxy 读取新文件，但不切断已经打开的连接，例如某次部署的 SSH 会话。如果端口变了（新实验室、另一个 `ssh_port`），就**重新创建**它：容器发布的端口在创建时就固定了。正在使用的端口保存在容器的一个标签 `app.gateway.ports` 中。
5. **检查**：请求 `https://127.0.0.1/`（必须是网关自己的 `404`，且证书有效），请求 `http://staging.localhost/`（必须是指向 HTTPS 的 `301`），并请求每个主机名（必须有路由：`200`，或者站点还没部署时的 `503`）。

这个作业使用 `resource_group: gateway`（[流水线指南](GITLAB-CI.zh.md)第 5.6 步）：两条流水线永远不会同时修改网关。

> **速查 — 第 6 步**
> - 🪜 **5 步**：网络 → 证书 → 配置（经过检查）→ 容器（重新加载或重新创建）→ 检查
> - 🛡️ **被拒绝的文件**：网关保留它当前的配置
> - 🔄 **重新加载**：已打开的连接不受影响；**重新创建**：只在端口变化时
> - ✅ **记住：**“Nothing changed.” 是一次运行的正常结尾

---

## 第 7 步 — 配置从哪里来

`gateway-render.sh` 只读取两样东西：

- deploy 仓库 `.gitlab-ci.yml` 中的 `STAGING_HOST`（`staging.localhost`）：一条通往 `app-staging-front` 的路由。
- 每个 `clients/<lab>/instance.yml`：它的 `host` 生成一条通往 `app-prod-<lab>-front` 的网页路由，它的 `ssh_port` 生成一条通往 `app-<lab>-vm` 的 SSH 路由。

不管有多少个副本，每条网页路由都有同样的 8 个位置（`server-template front 8`，`scripts/lib.sh` 中的 `GATEWAY_SLOTS=8`）：副本是在网关运行时按名字找到的，所以启动或停掉一个副本从来不会改变配置。这也是 `validate` 拒绝大于 8 的 `max_replicas` 的原因。

所以**新增一个实验室会自动加上它的两条路由**，证书也会同时加上它的新名字。没有人需要为它写一行 HAProxy 配置。

`validate` 在任何东西到达网关之前，就用 HAProxy 检查生成的文件，并拒绝主机名或端口相同的两个实验室（[deploy 仓库指南](DEPLOY.zh.md)第 3 步）。

> **速查 — 第 7 步**
> - 🧾 **输入：**`STAGING_HOST` + 每个 `instance.yml`（`host`、`ssh_port`）
> - ➕ **新实验室**：新的网页路由、新的 SSH 端口、证书中的新名字，全部来自一个文件
> - ✅ **记住**：要修改一条路由，就修改 `instance.yml`，而不是网关

---

## 第 8 步 — 通过网关的 SSH

实验室的虚拟机不发布任何端口。要访问它的 SSH 服务，你和流水线都连接**网关的 2222 端口**，网关把字节搬到 `app-demo-vm:22`：

```powershell
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1
```

- `mode tcp`：网关读不懂 SSH 会话；它只是转发。登录仍然发生在你的密钥和服务器之间。
- Ansible 也走这扇门：`prod-chaine.sh` 写出的清单是 `ansible_host=127.0.0.1 ansible_port=2222`。
- 虚拟机被重新创建后，它的**主机密钥**会变，`ssh` 会警告你。用 `ssh-keygen -R "[127.0.0.1]:2222"` 忘掉旧的密钥。

> **速查 — 第 8 步**
> - 🔑 **SSH：**`127.0.0.1:2222` → 网关 → `app-demo-vm:22`
> - 📦 **mode tcp**：只转发字节；网关读不懂会话
> - ✅ **记住**：每台实验室虚拟机对应网关的一个端口（`instance.yml` 中的 `ssh_port`）

---

## 第 9 步 — 观察网关

### 状态页

打开 http://localhost:8404 。每一块是一个 frontend 或一个 backend；backend 中的每一行是一个服务器。绿色表示 `UP`。同一个页面的表格形式：`http://localhost:8404/;csv`。真实的状态，预发布环境的 front 有一个副本，实验室的有两个：

```
staging,front1,UP
staging,front2,MAINT (resolution)
…                                     (front3 到 front8：一样)
lab-demo,front1,UP
lab-demo,front2,UP
lab-demo,front3,MAINT (resolution)
…                                     (front4 到 front8：一样)
ssh-demo,vm,no check
```

`MAINT (resolution)` 是一个空位置：后面没有副本，没有任何问题。SSH 显示 `no check` 是正常的：TCP 路由没有健康检查。

### 日志

`docker logs --tail 20 app-gateway` 每个请求打印一行。一行真实的日志：

```
172.27.0.1:43698 [01/Dec/2026:09:45:37.940] https~ staging/front1 0/0/0/17/17 303 157 … "POST https://staging.localhost/documents HTTP/2.0"
```

| 部分 | 含义 |
| --- | --- |
| `172.27.0.1:43698` | 谁发起的请求：Docker 给来自你电脑的连接分配的地址 |
| `[01/Dec/2026:09:45:37.940]` | 什么时候 |
| `https~` | frontend；`~` 表示连接是 HTTPS |
| `staging/front1` | 选中的 backend 和服务器：预发布环境 front 的第一个副本 |
| `0/0/0/17/17` | 以毫秒计的时间；最后一个是总时间：17 毫秒 |
| `303` | 回答的状态码（这里是提交表单后的重定向） |
| `157` | 返回的字节数 |
| `"POST … HTTP/2.0"` | 请求本身 |

> **速查 — 第 9 步**
> - 📊 **状态**：http://localhost:8404 （绿色 = 在线），`/;csv` 是表格形式
> - 📜 **日志：**`docker logs --tail 20 app-gateway`：谁、何时、哪个站点、多久、什么状态码
> - ✅ **记住**：frontend 名字后面的 `~` = HTTPS

---

## 第 10 步 — 日常任务

- **发布一个新实验室**：加上它的 `instance.yml`，用一个新的 `host` 和 `ssh_port`（见 [deploy 仓库指南](DEPLOY.zh.md)第 8 步）。网关会在 `main` 的下一条流水线上跟上。
- **修改实验室的 SSH 端口**：修改 `ssh_port`，推送到 `main`。网关会被重新创建（大约一秒没有 SSH）；虚拟机本身不受影响。
- **查明某个站点为什么回答 503**：看状态页。如果这个站点没有一行是绿色的，说明它所有的副本都停了或者没有回应：`docker ps`，再看站点自己的日志。
- **让实验室的 front 运行更多副本**：在它的 `instance.yml` 中设置 `replicas`；网关什么都不用改，它会自己找到新的副本（[扩缩容指南](SCALING.zh.md)）。
- **更新证书**：什么都不用做。剩余不到 30 天时，`gateway:apply` 会更新它。
- **修改 HAProxy 的行为**（某个超时、某个响应头）：修改 `scripts/gateway-render.sh`，推送到 `main`。`validate` 检查它，然后 `gateway:apply` 应用它。

> **速查 — 第 10 步**
> - ➕ **新实验室** / 🔌 **新端口：**`instance.yml` → 推送到 main
> - 🩺 **503**：先看状态页，再 `docker ps`
> - ✅ **记住**：每次修改都要经过仓库和 `validate`

---

## 第 11 步 — 自己动手试试

在 `devops-lab` 中的 PowerShell 里运行。

1. **看着一个站点下线。** 保持 http://localhost:8404 打开，运行 `docker stop app-staging-front-1`，几秒钟内 `staging` 的 `front1` 那一行就不再是绿色。https://staging.localhost 回答 `503`；https://demo.localhost 仍然正常。然后运行 `docker start app-staging-front-1`。再对实验室两个副本中的一个做同样的事，`docker stop app-prod-demo-front-1`：`lab-demo` 只有一行不再是绿色，https://demo.localhost 通过另一个副本继续回答。然后运行 `docker start app-prod-demo-front-1`。
2. **读一读**你刚才这些操作的**日志**：`docker logs --tail 20 app-gateway`。
3. **像流水线那样询问网关**，从它网络上的一个容器出发，用实验环境的颁发机构检查证书：
   ```powershell
   docker run --rm --network app-edge -v "${PWD}/secrets/gateway_ca.crt:/ca.crt:ro" alpine:3.20 sh -c "apk add -q --no-cache curl >/dev/null && curl -s --cacert /ca.crt --connect-to staging.localhost:443:app-gateway:443 https://staging.localhost/versions"
   ```
   它会打印预发布环境的版本。把两个 `staging.localhost` 都换成 `nothing.localhost`，看 `curl` 在 TLS 阶段失败（没有输出，退出码 60）：这个名字不在证书中。
4. **读取证书：**
   ```powershell
   docker run --rm --network app-edge alpine:3.20 sh -c "apk add -q --no-cache openssl >/dev/null && echo | openssl s_client -connect app-gateway:443 -servername demo.localhost 2>/dev/null | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName"
   ```
5. **打印仓库描述的配置**，在 Git Bash 中，在 `repos/deploy` 里：`sh scripts/gateway-render.sh`。找到那两行 `use_backend`、那两行 `server-template front 8`，以及 `listen ssh-demo` 那一段。
6. **走一走 SSH 这扇门：**`ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` 打印 `app-demo`。

---

## 第 12 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 反向代理（reverse proxy） | 接收请求、再交给正确服务器的程序 | `app-gateway` 中的 HAProxy |
| frontend / backend | 负责接收的门 / 请求被送去的地方 | `frontend https` / `backend staging` |
| 路由（route） | 一条“这个名字去那个站点”的规则 | `use_backend … if { … }` |
| Host 头 | 访客输入的名字，随每个请求发送 | `staging.localhost` |
| SNI | 同一个名字，在 TLS 开始时发送 | `openssl s_client` 中的 `-servername` |
| TLS / HTTPS | 连接的加密 / 在它之上的 HTTP | 443 端口 |
| 证书（certificate） | 证明某把密钥属于某个名字，由颁发机构签发 | `site.pem` |
| 证书颁发机构 | 签发证书的一方；被浏览器信任 | `App Lab local CA` |
| 健康检查（health check） | 定期敲站点的门，看它是否回应 | `check`，每秒一次（`inter 1s`） |
| 服务器模板（server template） | 用一行代表多个服务器，由 DNS 返回的结果填充 | `server-template front 8` |
| 重试 / 重新分派（retry / redispatch） | 把失败的请求再发一次，发给另一个副本 | `retry-on`、`option redispatch`、`retries 2` |
| 重新加载（reload） | 读取新配置，而不断开已打开的连接 | `docker kill -s HUP app-gateway` |
| TCP 透传（passthrough） | 只搬运字节，不读取它们 | `listen ssh-demo` |

---

## 第 13 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| 浏览器提示证书有问题 | 它不认识实验环境的颁发机构 | 点 **高级 › 继续**，或者信任它一次（第 5 步） |
| `No site is published under this name.` | 名字拼错了，或者没有任何实验室使用这个名字 | 检查 `clients/<lab>/instance.yml` 中的 `host` |
| `503 Service Unavailable` | 路由后面站点的所有副本都停了 | 先看状态页，再 `docker ps`；启动站点的容器 |
| 状态页上有 `MAINT (resolution)` 的行 | 空位置：站点运行的副本少于 8 个 | 什么都不用做：这是正常的 |
| `curl` 以退出码 60 结束 | 名字不在证书中，或者没有提供 CA 文件 | 使用一个已知的名字，并用 `--cacert` 带上实验环境的颁发机构 |
| Windows 的 `curl` 不接受 `--cacert` | Windows 自带的 `curl` 用不了这个文件 | 在 Linux 容器中运行 `curl`（第 11 步练习 3） |
| `gateway:apply`：`port is already allocated` | 你电脑上的另一个程序占用了 80、443、8404 或那个 SSH 端口 | 停掉那个程序，或者换一个 `ssh_port` |
| `ssh`：`REMOTE HOST IDENTIFICATION HAS CHANGED` | 虚拟机被重新创建了，主机密钥变了 | `ssh-keygen -R "[127.0.0.1]:2222"` |
| `deploy:staging` 中出现 `Docker network app-edge missing` | 网关从未被应用过 | 让 `gateway:apply` 运行（`main` 的每条流水线都会运行它） |
| 在网关里做的修改消失了 | 下一条流水线重写了文件 | 改为修改 `gateway-render.sh` |

---

## 在真实项目中

这扇门通常是服务器前面的防火墙，上面常常运行着 HAProxy。名字是真实的 DNS 记录，例如 `https://demo.example.com`，证书来自公开的颁发机构，并自动更新。实验环境中的思路可以原样带过去：一个入口，服务器自己不发布任何东西，HTTPS 在唯一持有密钥的地方结束，健康检查回答 `503` 而不是一直挂着，配置根据仓库生成并在应用前经过检查，而不是在网页界面里手工输入。
