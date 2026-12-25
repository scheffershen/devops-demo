# 实验环境的扩缩容：多个副本，以及一个自动扩缩容程序

[English](SCALING.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

当一个站点的访客多到一个程序副本服务不过来时，你可以并排运行**多个副本**，把访客分配给它们。当负载在一天中变化时，可以让一个程序自己增加和删除副本：这就是**自动扩缩容程序（autoscaler**）。实验室 `demo` 两样都做到了。本指南用一次真实运行的数据说明是怎么做的，并让你自己重复一遍。你不需要任何扩缩容的基础。

| 什么 | 在哪里 |
| --- | --- |
| 一次部署启动多少副本，以及最多允许多少 | `repos/deploy/clients/demo/instance.yml` 中的 `replicas: 2` 和 `max_replicas: 4` |
| 副本本身 | `repos/deploy/compose/prod/compose.yml` 中的 `deploy: replicas:` |
| 谁把访客分配给各个 front | 网关：`scripts/gateway-render.sh` 中的 `server-template` |
| 谁把 front 的调用分配给各个 back | Docker 的 DNS：名字 `back` 通向每一个 back |
| 实验室唯一的数据库 | 共享 MySQL `applab-mysql` 上的 `app_demo` |
| 自动扩缩容程序 | `devops-lab/autoscale.py` |
| 用来测试它的负载 | `devops-lab/loadtest.py` |

![多个副本，以及谁来分配工作](../diagrams/scaling-01-copies.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：访客，灰色：网关，蓝色：副本，虚线：负载高时加上的副本，紫色：自动扩缩容程序，绿色：数据）。每一步都以一个**速查**框结束；第 10 步和第 11 步汇总全部内容。

---

## 第 1 步 — 更多副本，还是更大的机器？

要服务更多访客，有两种方式：

| | 更大的机器（纵向） | 更多副本（横向） |
| --- | --- | --- |
| 你做什么 | 给这一个副本更多 CPU 和内存 | 并排运行 2 个、3 个、10 个副本 |
| 上限 | 你能拿到的最大机器 | 几乎没有，只要程序允许 |
| 某个副本出故障 | 站点就停了 | 其他副本继续服务 |
| 需要什么 | 没什么特别的 | 前面有一个**负载均衡器**，而且程序不在自己的内存里保存任何东西 |

最后一行是关键。实验室的 front 和 back 在容器里**什么都不**保存：front 根本没有数据，back 把记录放在 MySQL 中、把文件放在 S3 中。任何副本都能回答任何请求，所以可以随意复制它们。这样的程序叫作**无状态（stateless**）程序。

数据库正好相反：它**就是**状态本身。两个各自接受写入的 MySQL 副本很快就会不一致。所以实验环境只保留**一台**数据库服务器 `applab-mysql`，由所有环境共用，每个环境一个数据库和一个用户（`app_dev`、`app_staging`、`app_demo`）。让数据库变强是另一件事：先换更大的服务器，再考虑只读副本、集群或托管服务，而且要提前规划，绝不按请求临时启动。

> **速查 — 第 1 步**
> - ↕️ **纵向**：更大的机器 · ↔️ **横向**：更多副本
> - 🧳 **无状态**：容器里不保存任何东西 → 可以复制（front、back）
> - 🗄️ **数据库**：一台服务器，用其他方式扩展，绝不按请求扩展
> - ✅ **记住**：副本前面需要一个负载均衡器

---

## 第 2 步 — 运行多个副本

三个文件一起工作：

1. **`clients/demo/instance.yml`** 说明要多少个：
   ```yaml
   replicas: 2
   max_replicas: 4
   ```
   `replicas` 是一次部署启动的数量；`max_replicas` 是自动扩缩容程序的上限。两者都是可选的（默认 1 和 1）。`validate` 会拒绝不满足 `1 <= replicas <= max_replicas <= 8` 的值。
2. **`ansible/templates/env.j2`** 把它们作为 `FRONT_REPLICAS` 和 `BACK_REPLICAS` 写进实验室的 `/opt/app/.env`。
3. **`compose/prod/compose.yml`** 使用它们：
   ```yaml
   back:
     deploy:
       replicas: ${BACK_REPLICAS:-1}
   front:
     deploy:
       replicas: ${FRONT_REPLICAS:-1}
   ```

然后 Docker Compose 启动 `app-prod-demo-front-1`、`-front-2`、`-back-1` 和 `-back-2`。front 的每个副本在网关的网络上都用同一个名字（`app-prod-demo-front`），back 的每个副本在实验室的网络上也都用同一个名字（`back`）。正是这个共用的名字让分配成为可能。

> **速查 — 第 2 步**
> - 🔢 **instance.yml：**`replicas`（启动的数量）和 `max_replicas`（上限），最多 8
> - 🧾 **env.j2 → .env：**`FRONT_REPLICAS`、`BACK_REPLICAS`
> - 🐳 **compose：**`deploy: replicas:`；各副本在网络上共用一个名字
> - ✅ **记住**：下一次部署会把数量设回 `replicas`

---

## 第 3 步 — 网关把访客分配给各个 front

网关配置中实验室的那条路由：

```
backend lab-demo
    mode http
    balance roundrobin
    retry-on conn-failure empty-response
    http-request disable-l7-retry unless METH_GET
    server-template front 8 app-prod-demo-front:3000 check resolvers docker init-addr none
```

- `server-template front 8 …` 准备了 **8 个服务器位置**，从 `front1` 到 `front8`。HAProxy 一次又一次地向 Docker 的 DNS 询问 `app-prod-demo-front`，每得到一个地址就填满一个位置。新的副本几秒钟内就会填进一个位置；被删除的副本会让位置空出来。
- `balance roundrobin`：每个新请求依次交给下一个副本。
- 在状态页（http://localhost:8404 ）上，实验室显示 `front1` 和 `front2` 为 **UP**，六个空位置显示为 `MAINT (resolution)`：它们没有问题，只是在等副本。

在下面的演示中，网关的计数器显示 `front1` 收到 **1334** 个请求，`front2` 收到 **1333** 个，`front3` 在它存在期间收到 **570** 个：分配得很均匀。

> **速查 — 第 3 步**
> - 🎰 **server-template**：8 个位置，根据 Docker 的 DNS 填充
> - 🔁 **roundrobin**：每个副本轮流一个请求
> - 🟦 **MAINT (resolution)**：一个空位置，不是故障
> - ✅ **记住**：副本来来去去时，网关不需要任何修改

---

## 第 4 步 — front 把调用分配给各个 back

front 通过 `http://back/api/v1/` 调用 back。在实验室的网络上，Docker 的 DNS 用**每一个** back 的地址来回答名字 `back`，而且顺序不断变化，所以新的连接会落到不同的 back 上。

这比网关的分配要粗略：front 会保持一个连接并重复使用它，所以一个 front 往往会在一段时间里一直使用同一个 back。在负载测试中，两个 back 分别使用了大约 **3 %** 和 **6 %** 的 CPU：两个都在工作，只是不均匀。当层与层之间需要均匀分配时，真实项目会在中间再放一个负载均衡器。对这个实验环境来说，DNS 就够了。

> **速查 — 第 4 步**
> - 🧭 **名字 `back`**：Docker 的 DNS 返回每一个 back 的地址
> - ⚖️ **分配**：粗略（连接会被重复使用），但每个 back 都在工作
> - ✅ **记住**：层与层之间要均匀分配，就需要它自己的负载均衡器

---

## 第 5 步 — 当一个副本消失时

一个副本随时可能消失：被自动扩缩容程序删除、崩溃、或者被人停掉。访客不应该察觉到。测试方法：在负载进行中停掉一个 front，统计失败的请求数。

| | 网关规则 | 失败的请求 | 下降 |
| --- | --- | --- | --- |
| 之前 | 每 2 秒检查一次，失败 3 次才算下线；连接超时 5 秒 | 966 个中有 **6** 个 | 10 秒内只有大约 5 个请求/秒 |
| 之后 | 每秒检查一次，失败 2 次就算下线；连接超时 2 秒；重试 | 1427 个中 **0** 个 | 没有 |

起作用的规则，在网关的 `defaults` 和每条网页路由中：

```
timeout connect 2s
default-server inter 1s fall 2 rise 2
option redispatch
retries 2
retry-on conn-failure empty-response
http-request disable-l7-retry unless METH_GET
```

- `inter 1s fall 2 rise 2`：每秒敲一次每个副本的门；失败 2 次 = 下线，成功 2 次 = 重新上线。
- `option redispatch` 和 `retries 2`：连接失败的请求会被交给**另一个**副本。
- `retry-on … empty-response` 加上 `disable-l7-retry unless METH_GET`：一个副本没有回答就关闭连接时，请求也会被交给别的副本，但只限于 `GET`（和 `HEAD`）。表单（`POST`）绝不会被发送两次：那样会把一个文档上传两次。

> **速查 — 第 5 步**
> - 🩺 **快速发现**：每秒检查一次，失败 2 次就下线
> - 🔀 **换一个副本重试**：连接失败总会重试；空回答只对 GET 重试
> - ✅ **记住**：绝不重试表单：它会执行两次

---

## 第 6 步 — 自动扩缩容程序：测量、决定、执行

`devops-lab/autoscale.py` 每 10 秒重复三件事：

1. **测量。** 它以表格形式读取网关的状态页（`http://127.0.0.1:8404/;csv`）：实验室到目前为止收到的请求总数（`req_tot`），以及有多少个 front 是 `UP`。和上一次读数的差，除以时间，就得到**每秒请求数**。
2. **决定。** 需要的副本数 = 每秒请求数 ÷ `--target`（默认 20），向上取整，并限制在 `replicas` 和 `max_replicas` 之间。然后：
   - 需要更多副本 → **立即**加上；
   - 需要更少副本 → 等到负载持续低于目标 `--cooldown` 秒（默认 60），再删除**一个**副本，然后再等。短暂的下降绝不会让副本每隔几秒就被创建又删除。
3. **执行。** 通过 SSH、经过网关，以用户 `deploy` 的身份（和 Ansible 一样）：
   ```
   cd /opt/app && sudo -n docker compose up -d --no-recreate --scale front=N --scale back=N
   ```
   `--no-recreate` 不动正在运行的副本：只改变数量。网关会自己发现变化（第 3 步）。

front 和 back 一起扩缩容：简单，而且对这个应用是合适的，因为每个页面都会询问 back。[自动扩缩容程序](AUTOSCALE.zh.md)指南一步一步地讲解它，并附有更多真实运行的输出。

| 选项 | 默认值 | 含义 |
| --- | --- | --- |
| `--lab` | `demo` | 哪个实验室（它的 `clients/<lab>/instance.yml`） |
| `--target` | `20` | 一个副本应该处理的每秒请求数 |
| `--interval` | `10` | 两次测量之间的秒数 |
| `--cooldown` | `60` | 删除一个副本之前，负载需要持续低多少秒 |
| `--once` | | 只测量和决定一次，不做任何修改 |

> **速查 — 第 6 步**
> - 📏 **测量**：从网关读取 `req_tot` 和在线的 front 数量
> - 🧮 **决定**：⌈速率 ÷ 目标⌉，限制在 replicas 和 max_replicas 之间；立即扩容，冷却之后逐个缩容
> - 🛠️ **执行**：SSH → `docker compose up -d --no-recreate --scale …`
> - ✅ **记住：**`--once` 只显示决定，不执行

---

## 第 7 步 — 负载：`loadtest.py`

`devops-lab/loadtest.py` 启动 `--workers` 个线程（默认 20），在 `--seconds` 秒（默认 90）内一个接一个地发送请求，并每 10 秒打印一次速率（[负载测试](LOADTEST.zh.md)一步一步地讲解它）：

```powershell
python loadtest.py --workers 4 --seconds 60
```

```
4 workers on https://demo.localhost/documents for 60s
12:06:33    47.5 requests/s   (so far 200: 475)
12:06:43    47.1 requests/s   (so far 200: 946)
…
```

- 它用实验室的名字，通过 HTTPS 访问 `127.0.0.1:443` 上的网关，并用实验环境自己的颁发机构（`secrets/gateway_ca.crt`）检查证书，就像一个信任它的浏览器那样。
- 默认页面 `/documents` 让每个 front 询问一个 back，而 back 会读取数据库：整条链都在工作。它**什么都不写入**。首页 `/` 会为每个请求在实验室的数据库中记录一次访问。
- 在一台电脑上，四个线程大约产生**每秒 48 个请求**：足以让使用 `--target 20` 的自动扩缩容程序采取行动。

> **速查 — 第 7 步**
> - 🏋️ **loadtest.py：**`--workers`、`--seconds`、`--path`（默认 `/documents`，只读）
> - 🔐 **HTTPS**：访问网关，用实验环境的颁发机构检查证书
> - ✅ **记住**：不要对 `/` 施加负载：每个请求都会写入一次访问

---

## 第 8 步 — 演示，一步一步来

![真实的演示：负载、扩容、冷却、缩容](../diagrams/scaling-02-demo-run.zh.svg)

在 `devops-lab` 中打开两个 PowerShell 窗口，并在浏览器中保持 http://localhost:8404 打开。

1. **窗口 1，自动扩缩容程序**（冷却时间短一些，这样演示只需三分钟）：
   ```powershell
   python autoscale.py --interval 10 --cooldown 40
   ```
2. **窗口 2，负载**，在自动扩缩容程序打印出第一行之后：
   ```powershell
   python loadtest.py --workers 4 --seconds 60
   ```
3. **观察。** 真实的运行结果：
   ```
   lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 40s of low load
   12:06:21     0.0 requests/s  2 copies up  -> keep 2
   12:06:41    47.8 requests/s  2 copies up  -> scale up to 3
   12:07:17    47.9 requests/s  3 copies up  -> keep 3
   12:07:37     0.0 requests/s  3 copies up  -> low load for 10s of 40s: keep 3
   12:08:07     0.0 requests/s  3 copies up  -> scale down to 2
   12:08:18     0.0 requests/s  2 copies up  -> keep 2
   ```
   每秒 48 个请求 ÷ 20 = 2.4，向上取整为 **3**。在状态页上，`front3` 变绿。负载停止后，自动扩缩容程序等待 40 秒，然后回到 **2**，也就是 `instance.yml` 中的 `replicas`。
4. **确认没有人察觉**：负载测试以 `done: 2783 requests` 结束，在增加和删除副本期间，每一个请求都得到了 `200` 回应。
5. 用 Ctrl+C **停止自动扩缩容程序**：`stopped: the lab keeps the copies it has now`。

> **速查 — 第 8 步**
> - 🪟 **窗口 1：**`python autoscale.py --interval 10 --cooldown 40`
> - 🪟 **窗口 2：**`python loadtest.py --workers 4 --seconds 60`
> - 👀 **观察**：http://localhost:8404 ，`front3` 出现又消失
> - ✅ **记住**：副本变化期间，每个请求都得到了回答

---

## 第 9 步 — 这个演示的局限

这个自动扩缩容程序用来讲解思路，不是为真实的生产环境打造的：

- **它运行在你的电脑上。** 关掉窗口，就没有任何扩缩容了。编排工具会把它作为一个会自动重启的服务来运行。
- **一个实验室，一条规则。** 它只看一个数字（每秒请求数）。真实的自动扩缩容程序还会看 CPU、内存或响应时间，并能同时管理多个服务。
- **下一次部署会把它重置**为 `replicas`：Ansible 写入的是它知道的数量。
- **平稳地停止。** front 收到 `SIGTERM` 后，会先处理完手上的请求再停止。back 运行在 PHP 内置的 web 服务器上，它会立刻停止；真实的 back 运行在一个能平稳停止的真正 web 服务器后面。
- **数据库不会变大。** 所有副本共用一个 MySQL（实验环境中 `--max-connections=300`）。在更大的负载下，数据库通常是第一个瓶颈，而且它是一个单点故障。

> **速查 — 第 9 步**
> - 🖥️ **运行在你的终端里**，一个实验室，一个测量指标
> - 🔁 **每次部署都会重置**
> - 🗄️ **数据库**只有一台服务器：下一个瓶颈
> - ✅ **记住**：真实项目把这件事交给编排工具

---

## 第 10 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 副本（replica） | 一个程序的多个运行容器之一 | `app-prod-demo-front-2` |
| 横向 / 纵向扩展 | 更多副本 / 更大的机器 | `replicas` |
| 无状态（stateless） | 容器里不保存任何东西，所以任何副本都能回答 | front 和 back |
| 负载均衡器 | 把请求分配给各个副本 | 网关 |
| 轮询（round robin） | 每个副本轮流一个请求 | `balance roundrobin` |
| 健康检查 | 定期询问每个副本是否有回应 | `check`、`inter 1s fall 2` |
| 自动扩缩容程序（autoscaler） | 根据测量结果改变副本数量的程序 | `autoscale.py` |
| 冷却时间（cooldown） | 删除一个副本之前，负载需要持续低多久 | `--cooldown 60` |
| 负载测试 | 故意发送大量请求，看系统如何表现 | `loadtest.py` |

---

## 第 11 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `autoscale.py`：`scaling failed: … Permission denied` | SSH 密钥或网关的 SSH 端口没有回应 | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` 必须打印 `app-demo` |
| 有负载时 `autoscale.py` 一直显示 `keep 2` | 负载低于 `--target` × 副本数 | 调低 `--target`，或者给负载测试加线程 |
| 一个新副本始终收不到请求 | 副本数超过了网关的 8 个位置 | 让 `max_replicas` 保持在 8 或以下（`validate` 会检查） |
| `loadtest.py`：`CERTIFICATE_VERIFY_FAILED` | `secrets/gateway_ca.crt` 不存在或是别的颁发机构 | 使用实验环境自己的 `secrets/gateway_ca.crt` |
| 实验室的访问计数暴涨 | 负载测试访问的是 `/` | 使用默认的 `--path /documents` |
| 数量自己回到了 2 | 运行了一次部署（`demo:lancer`） | 这是预期的：它写入 `instance.yml` 中的 `replicas` |
| 每个请求都得到 `503` | 没有任何 front 副本回应 | 先看状态页，再 `docker ps`；一次部署会重新启动这些副本 |

---

## 在 vSphere 上：同样的副本，没有自动扩缩容程序

[vSphere 上的实验环境站点](../cloud/CLOUD.zh.md)给生产环境一台自己的 VM `prod`，它位于一个运行 HAProxy 的 pfSense 防火墙后面。副本的工作方式和本指南一样：`deploy-cloud` 的 `clients/demo/instance.yml` 中的 `replicas` 决定 `demo:deployer` 启动多少个 front 和 back，front 用名称 `back` 找到 back，HAProxy 把访客分配给通过健康检查的 front。有三点不同：

| 在你 PC 上的实验环境中 | 在 vSphere 上 |
| --- | --- |
| 网关为每个实验室准备了 8 个位置：`max_replicas` 最多为 8 | pfSense 的后端 `demo` 认识 4 台服务器，即 VM 的端口 `3000` 到 `3003`：`validate` 拒绝超过 4 |
| `autoscale.py` 在有负载时增加和删除副本 | **每台 VM 上的副本数从不自动改变。** 能跟随负载变化的是 VM 的数量：[在 vSphere 上自动扩缩容](../cloud/AUTOSCALE-VMS.zh.md)（已写好，尚未在真实的 vSphere 上运行过） |
| 状态页：http://localhost:8404 | pfSense，📍 **Services › HAProxy › Stats** |

`autoscale.py` 没有搬过去：它读取实验环境网关的状态页，并经过这个网关的 `2222` 端口到达 VM，而在那里这两样都不存在。要改变副本数，编辑 `replicas`，通过一个合并请求提交，然后点击 ▸ `demo:lancer`。所有副本共享唯一一台 VM `prod` 的 CPU 和内存，所以第 1 步的选择仍然成立：在那里，真正的处理能力来自更多的 VM，而不是更多的副本：先用[在 vSphere 上扩容](../cloud/SCALE-VMS.zh.md)手动增加，再按上面提到的指南交给程序。完整的说明见该指南的[扩缩容](../cloud/CLOUD.zh.md#扩缩容副本数由谁决定)。

> **速查 — 在 vSphere 上**
> - 🔢 **同样的副本**：`instance.yml` 中的 `replicas`，由 `demo:deployer` 设置
> - 🧱 **上限**：4，即 pfSense 认识的端口 `3000` 到 `3003`
> - 🚫 **没有增减副本的自动扩缩容程序**：手动改变副本数，然后 ▸ `demo:lancer`；VM 的数量可以有
> - ✅ **记住**：副本共享一台 VM；更强的处理能力意味着更多的 VM

---

## 在真实项目中

思路相同，工具更结实。**Kubernetes** 把副本作为 *pod* 运行在一个 *Service* 后面，它的 *HorizontalPodAutoscaler* 根据 CPU 或请求速率增加或删除 pod，也有最小值、最大值，以及类似 `--cooldown` 的稳定窗口。**云服务商**为虚拟机（负载均衡器后面的自动扩缩容组）和容器提供同样的功能。数据库则另外扩展：更大的服务器、只读副本或托管集群，例如 `db.example.com`，并根据测量结果提前规划。无论用什么工具，本指南的规则都不变：无状态的副本，带健康检查的负载均衡器，最小值和最大值，删除之前先冷却，以及绝不把表单发送两次。
