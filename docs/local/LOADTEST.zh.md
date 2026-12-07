# 负载测试：一步一步看 `loadtest.py`

[English](LOADTEST.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

**负载测试**（load test）是故意向一个网站发送大量请求，看它忙起来时表现如何：每秒能回答多少个请求，每个请求要多久，以及什么最先出问题。实验环境里有一个小小的负载测试程序 `devops-lab/loadtest.py`，不到 90 行 Python。本指南展示如何运行它、如何读懂它的输出，以及它的数字让我们了解到实验环境的哪些事，每次运行都附有真实输出。你不需要任何 Python 基础。

| 命令 | 它做什么 | 会改变什么吗？ |
| --- | --- | --- |
| `python loadtest.py` | 20 个 worker 访问 https://demo.localhost/documents ，持续 90 秒 | 不会：`/documents` 只读取 |
| `python loadtest.py --workers 1 --seconds 30` | 一个 worker，持续 30 秒：最温和的测试 | 不会 |
| `python loadtest.py --path /health` | 只给 front 加负载，不经过 back 和数据库 | 不会 |
| `python loadtest.py --path /` | 给首页加负载 | **会**：每个请求都会在实验室的数据库中记录一次访问 |

![loadtest.py：多个 worker，每个一条连接，再加一张计数表](../diagrams/loadtest-01-how.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：worker，灰色：网关，蓝色：front 和 back 的副本，绿色：数据和好的结果，红色：限制）。每一步都以一个**速查**框结束；第 12 步汇总所有命令。所有命令都在 `devops-lab` 中的 PowerShell 里运行，并且实验环境要处于启动状态。只对**你自己的**实验环境做负载测试：把它发给别人的网站就是攻击。

---

## 第 1 步 — 两个数字：吞吐量和响应时间

想象一下超市的收银台。有两个不同的问题：

- **每分钟有多少顾客**通过？这是**吞吐量**（throughput）。对网站来说：每秒请求数。
- **一位顾客要等多久？** 这是**响应时间**（response time，也叫延迟 latency）。对网站来说：每个请求多少毫秒。

当来的顾客多于收银台能处理的数量时，吞吐量就不再增长，而**队伍**变长：每位顾客等得更久。负载测试找出这一点发生在哪里，让你在真实访客发现之前就知道极限。

`loadtest.py` 直接打印吞吐量。响应时间可以从中推算出来（第 7 步）。

> **速查 — 第 1 步**
> - 🛒 **吞吐量：** 每秒请求数
> - ⏱️ **响应时间：** 每个请求多少毫秒
> - 🚦 **到达极限时：** 吞吐量不再增长，等待变长
> - ✅ **记住：** 只对你自己的实验环境加负载

---

## 第 2 步 — 选项

```powershell
python loadtest.py --help
```

| 选项 | 默认值 | 含义 |
| --- | --- | --- |
| `--lab` | `demo` | 哪个实验室。脚本从 `repos/deploy/clients/demo/instance.yml` 读取它的站点名（`host: demo.localhost`） |
| `--path` | `/documents` | 请求哪个页面 |
| `--workers` | `20` | 同时有多少个假装的访客在发请求 |
| `--seconds` | `90` | 测试持续多久 |

**worker** 是一个从不停止点击的访客：它发出一个请求，等待回答，然后立即发出下一个，没有任何停顿。真实的访客在两次点击之间会阅读一会儿页面，所以 1 个 worker 带来的负载比 1 个真实访客大得多。

> **速查 — 第 2 步**
> - 🎛️ **选项：** `--lab`、`--path`、`--workers`、`--seconds`
> - 🧍 **一个 worker：** 一个请求接一个请求，没有停顿
> - ✅ **记住：** 从小开始：`--workers 1 --seconds 30`

---

## 第 3 步 — 它如何到达网站

浏览器打开 https://demo.localhost 就能得到实验室的页面。Python 却不能简单地照做：

```powershell
python -c "import socket; socket.getaddrinfo('demo.localhost', 443)"
```

```
socket.gaierror: [Errno 11001] getaddrinfo failed
```

浏览器知道每个以 `.localhost` 结尾的名字都表示“这台电脑”；Windows 本身却不知道。所以 `loadtest.py` 手动完成浏览器做的事：

1. 它打开一条到 **`127.0.0.1:443`** 的连接，也就是你电脑上网关的 HTTPS 端口。
2. 它把站点的名字 `demo.localhost` 说两次：一次在加密握手中（叫作 **SNI**），让网关选对证书；一次在 `Host` 请求头中，让网关选对实验室。
3. 它用实验室自己的证书颁发机构 `secrets/gateway_ca.crt` 检查证书，就像一个信任它的浏览器。错误的证书永远不会被忽略：那样的话每个请求都会被记为错误（第 8 步）。

每个 worker 都保持自己的连接打开，在上面一个接一个地发请求，就像浏览器那样。出错之后，它会打开一条新连接。

> **速查 — 第 3 步**
> - 🔌 **连接到：** `127.0.0.1:443`，也就是网关
> - 🏷️ **说出名字：** SNI 和 `Host: demo.localhost`
> - 🔐 **检查：** 证书，用 `secrets/gateway_ca.crt`
> - ✅ **记住：** `.localhost` 名字在浏览器中有效，在 Python 中无效

---

## 第 4 步 — 第一次运行，以及如何读懂它

```powershell
python loadtest.py --workers 1 --seconds 30
```

真实输出：

```
1 workers on https://demo.localhost/documents for 30s
14:36:00    47.1 requests/s   (so far 200: 471)
14:36:10    44.0 requests/s   (so far 200: 911)
14:36:20    47.6 requests/s   (so far 200: 1387)
14:36:30     0.1 requests/s   (so far 200: 1388)
done: 1388 requests in 40s
```

- **第一行**复述它要做的事。
- **每 10 秒**一行：时间、最近 10 秒的每秒请求数，以及到目前为止的**计数表**（so far），按回答分组。`200: 1387` 表示有 1387 个请求得到了 `200 OK` 的回答。
- **`done` 之前的最后一行**几乎是 0：测试已经结束了，而脚本只每 10 秒打印一次。同样的原因，`done … in 40s` 包含了最后那段等待。要计算平均值，请除以 `--seconds`：1388 ÷ 30 ≈ **每秒 46 个请求**。

单单一个 worker 就已经每秒发送大约 47 个请求：每个请求从发出到收到回答大约需要 21 毫秒（1 ÷ 47 秒）。

> **速查 — 第 4 步**
> - 📈 **每一行：** 时间 · 最近 10 秒的每秒请求数 · 到目前为止的计数表
> - ✅ **200：** 好的回答的数量
> - ➗ **平均值：** 总数 ÷ `--seconds`，而不是 ÷ `done` 里的时间
> - ✅ **记住：** `done` 之前的最后一行总是接近 0

---

## 第 5 步 — 给哪个页面加负载

页面决定了你在测试什么：

| `--path` | 谁来回答 | 会写入吗？ | 真实结果 |
| --- | --- | --- | --- |
| `/documents`（默认） | 网关 → front → back → MySQL | 不会 | 每秒约 47 个请求，全部是 `200` |
| `/health` | 网关 → front，由 front 自己回答 | 不会 | 每秒 300（1 个 worker）到 520（10 个 worker）个请求，全部是 `200` |
| `/` | 网关 → front → back → MySQL | **会**：每个请求记录一次访问 | 没有使用：它会把实验室的访问计数撑大 |
| `/nope` | 网关 → front，由 front 回答 `404 Not Found` | 不会 | 每秒 1908 个请求，**全部是 `404`** |

最后一行是一个值得亲眼看一次的陷阱：

```powershell
python loadtest.py --workers 2 --seconds 10 --path /nope
```

```
2 workers on https://demo.localhost/nope for 10s
14:36:53  1908.5 requests/s   (so far 404: 19085)
done: 19085 requests in 10s
```

每秒 1908 个请求看起来很厉害，但每一个回答都是错误。错误很便宜：front 不问任何人就回答“找不到”。**一定要看计数表**：一个充满 `404`、`503` 或 Python 错误的快速测试，测不出任何有用的东西。

> **速查 — 第 5 步**
> - 📄 **`/documents`：** 整条链，只读（默认）
> - 💓 **`/health`：** 只有 front
> - ⚠️ **`/`：** 每个请求写入一次访问：避免使用
> - ✅ **记住：** 充满错误的快速测试毫无意义

---

## 第 6 步 — 时间花在哪里

![时间花在哪里：同样的网关和 front，两个页面](../diagrams/loadtest-02-where-time-goes.zh.svg)

比较第 5 步中的两个只读页面。它们经过同一个网关和同样的 front：

- `/health` 能达到每秒 **300 到 520** 个请求，网关测得每个回答 **2 到 5 毫秒**。
- `/documents` 无论你怎么做，都停在大约 **47**。

所以网关和 front 能处理十倍的量：限制在 front **后面**，也就是 `/documents` 去询问 back、back 再询问 MySQL 的地方。

第二条线索来自 `/documents` 负载期间的 `docker stats`：

```powershell
docker stats --no-stream app-prod-demo-front-1 app-prod-demo-back-1 applab-mysql
```

每个副本只用了一个 CPU 的 **3% 到 13%**，MySQL 用了 **4% 到 8%**。没有谁在忙着计算：这条链把时间花在**等待**上（等待连接，等待容器之间的回答）。这就是为什么在[自动扩缩容程序指南](AUTOSCALE.zh.md#第-9-步--数字告诉我们的事更多副本并不总是更快)中，更多的 front 和 back 副本没有帮助。

负载测试告诉你**该往哪里看**；找出确切原因需要别的工具，比如在 back 内部给每一步计时。这是正常的工作顺序：先测量，再深挖。

> **速查 — 第 6 步**
> - 🔀 **比较页面：** 快的那个告诉你什么不是限制
> - 📊 **`docker stats`：** 到处 CPU 都很低 = 在等待，不是在计算
> - ✅ **记住：** 负载测试指出该看哪里，但不解释原因

---

## 第 7 步 — 更多 worker：速率不变，等待更长

![给 /documents 更多 worker：速率不变，等待更长](../diagrams/loadtest-03-queue.zh.svg)

同一个页面 `/documents`，worker 越来越多（真实运行）：

| worker 数 | 每秒请求数 | 每个请求的时间 |
| --- | --- | --- |
| 1 | 47 | ≈ 21 毫秒 |
| 4 | 48 | ≈ 83 毫秒 |
| 10 | 47 | ≈ 210 毫秒 |

吞吐量不动；**队伍**变长了。每个 worker 总是恰好有一个请求在路上，所以 10 个 worker 就有 10 个请求同时在等，每个请求大约多等十倍的时间。第三列背后的规则适用于任何队伍（它叫作**利特尔法则**，Little's law）：

```
同时在等的请求数 = 每秒请求数 × 每个请求的时间
       10       =     47     ×    0.21 秒
```

所以每个请求的时间 = `worker 数 ÷ 每秒请求数`。网关证实了这一点：在 10 个 worker 的运行期间，它的状态页面显示该实验室的平均回答时间为 **192 毫秒**。

这就是网站过载时访客的感受：页面不会失败，而是变慢。这也是为什么自动扩缩容程序要在队伍变长**之前**加上副本。

> **速查 — 第 7 步**
> - 🚶 **超过极限后再加 worker：** 吞吐量不变，等待更长
> - 🧮 **利特尔法则：** 在等的数量 = 速率 × 时间 · 每个请求的时间 = worker 数 ÷ 速率
> - ✅ **记住：** 过载先表现为变慢，然后才是错误

---

## 第 8 步 — 计数表中的错误

每个回答都按它的**状态码**记进计数表：`200`（OK）、`404`（找不到）、`503`（没有 front 副本回应）等等。如果根本没有回答，worker 就记下 **Python 错误的名字**，例如 `ConnectionRefusedError`（443 端口上没有任何程序在监听：网关启动了吗？）或 `RemoteDisconnected`（对方没有回答就关闭了连接），然后打开一条新连接继续。

脚本永远不会因为错误而停止：它只是计数。这正是它适合用来观察故障的原因。在[网关指南](GATEWAY.zh.md)中，负载测试期间停掉一个 front，在网关学会重试之前丢失了 **966 个中的 6 个**请求，之后是 **1427 个中的 0 个**。

这也意味着你命令中的一个错误可能会非常快地记下数百万个错误。如果速率看起来很离谱，请读计数表。

> **速查 — 第 8 步**
> - 🧾 **计数表的键：** 一个状态码，或者一个 Python 错误的名字
> - 🔁 **出错之后：** 一条新连接，测试继续
> - ✅ **记住：** 速率离谱 → 读计数表

---

## 第 9 步 — 负载测试和自动扩缩容程序一起用

`loadtest.py` 是自动扩缩容演示的另一半：它产生 [`autoscale.py`](AUTOSCALE.zh.md) 要响应的负载。两个窗口：

```powershell
python autoscale.py --target 10 --interval 10 --cooldown 30
```

```powershell
python loadtest.py --workers 4 --seconds 50
```

自动扩缩容程序读取网关的请求计数器，而这个计数器统计**每一个**请求，包括错误。对 `/nope` 加负载会让它为一堆 `404` 回答增加副本。请对真实页面加负载。

> **速查 — 第 9 步**
> - 🪟 **窗口 1：** 自动扩缩容程序 · **窗口 2：** 负载测试
> - ⚠️ **自动扩缩容程序也统计错误：** 请对真实页面加负载
> - ✅ **记住：** 完整的演示在[自动扩缩容程序指南](AUTOSCALE.zh.md)第 8 步

---

## 第 10 步 — 阅读代码

整个脚本在 `devops-lab/loadtest.py` 中。它有四个部分：

**`instance_host(lab)`** 在实验室的文件中找到站点的名字：

```python
for line in path.read_text(encoding="utf-8").splitlines():
    if line.startswith("host:"):
        return line.split(":", 1)[1].split("#", 1)[0].strip()
```

**`GatewayConnection`** 是一个普通的 HTTPS 连接，只改了一处：它总是连接到网关，并为加密给出站点的名字（第 3 步）：

```python
def connect(self):
    sock = socket.create_connection(("127.0.0.1", 443), timeout=self.timeout)
    self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
```

**`worker(…)`** 是一个假装的访客：

```python
while time.time() < deadline:
    try:
        if conn is None:
            conn = GatewayConnection(host, context=context, timeout=10)
        conn.request("GET", path, headers={"Host": host})
        response = conn.getresponse()
        response.read()
        key = response.status
    except Exception as error:  # a refused or cut connection counts as an error, then a new connection is made
        key = type(error).__name__
        conn = None
    with lock:
        counts[key] = counts.get(key, 0) + 1
```

`counts` 就是计数表，由所有 worker 共享。`lock`（锁）确保两个 worker 永远不会在同一时刻更新它。

**`main()`** 把 worker 作为**线程**（同一个程序中并排运行的几个部分）启动，然后每 10 秒打印一行，直到它们都结束：

```python
while any(thread.is_alive() for thread in threads):
    time.sleep(10)
```

这个循环就是最后一行出现在测试结束之后的原因（第 4 步）。

> **速查 — 第 10 步**
> - 🏷️ **instance_host()：** 站点的名字 · 🔌 **GatewayConnection：** 127.0.0.1:443 + 名字
> - 🧍 **worker()：** 请求、回答、计数，再来 · 🖨️ **main()：** 线程 + 每 10 秒一行
> - ✅ **记住：** 一把锁保护共享的计数表

---

## 第 11 步 — 动手试试

1. **最温和的测试。** `python loadtest.py --workers 1 --seconds 30`。计算每个请求的时间：1 ÷ 你的速率。
2. **只有 front。** `python loadtest.py --workers 1 --seconds 30 --path /health`。它比 `/documents` 快多少倍？
3. **队伍。** `python loadtest.py --workers 10 --seconds 30`。速率变了吗？算一下 10 ÷ 速率：这就是每个请求等待的时间。
4. **实时观察。** 运行期间打开 http://localhost:8404 ，找到 `lab-demo` 这一行：`front1` 和 `front2` 的计数器以同样的速度增长（网关轮流给每个副本一个请求）。
5. **观察容器。** 运行期间在第二个窗口中执行：`docker stats app-prod-demo-front-1 app-prod-demo-back-1 applab-mysql`（按 Ctrl+C 停止）。哪一个在忙？

---

## 第 12 步 — 命令速查表

| 我想要…… | 命令 |
| --- | --- |
| 对整条链做一次温和的测试 | `python loadtest.py --workers 1 --seconds 30` |
| 默认的测试（20 个 worker，90 秒） | `python loadtest.py` |
| 只测试 front | `python loadtest.py --path /health` |
| 测试另一个实验室 | `python loadtest.py --lab <lab>`（`repos/deploy/clients/` 下的一个文件夹） |
| 查看所有选项 | `python loadtest.py --help` |
| 测试期间观察网关 | http://localhost:8404 |
| 测试期间观察 CPU 使用 | `docker stats` |
| 提前停止测试 | Ctrl+C |
| 让自动扩缩容程序响应 | 在 `python autoscale.py --target 10` 旁边运行 `python loadtest.py --workers 4 --seconds 50` |

---

## 第 13 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 负载测试（load test） | 故意发送大量请求，看系统如何表现 | `loadtest.py` |
| worker | 一个不停顿地发请求的假装访客 | `--workers` |
| 吞吐量（throughput） | 每秒回答的请求数 | 每一行中的速率 |
| 响应时间（延迟） | 一个请求花多长时间 | 1 ÷ 速率 × worker 数 |
| 队伍（queue） | 排队等候的请求 | worker 越多越长 |
| 利特尔法则（Little's law） | 在等的数量 = 速率 × 每个请求的时间 | 第 7 步 |
| 瓶颈（bottleneck） | 限制整条链的那一部分 | 在 front 后面 |
| SNI | 在 HTTPS 握手中给出的站点名字 | `server_hostname=` |
| 状态码（status code） | 说明请求结果的数字 | `200`、`404`、`503` |
| 线程（thread） | 程序中同时运行的几个部分之一 | 每个 worker 一个 |

---

## 第 14 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| 每秒几千个请求，全部是 `404` | 页面不存在 | 检查 `--path`；读计数表 |
| 大量 `InvalidURL` 之类的错误 | 路径在到达 Python 之前就被改坏了（比如 Git Bash 会把 `/health` 变成一个 Windows 路径） | 在 PowerShell 中运行 |
| 计数表中有 `ConnectionRefusedError` | 网关没有运行 | `docker ps` 必须显示 `app-gateway` |
| `SSLCertVerificationError` / `CERTIFICATE_VERIFY_FAILED` | `secrets/gateway_ca.crt` 缺失，或者属于另一个实验环境 | 使用这个实验环境自己的 `secrets/gateway_ca.crt` |
| 计数表中有 `503` | 没有 front 副本回应 | 状态页面 http://localhost:8404 ；一次部署会重启副本 |
| 实验室的访问计数突然增加 | 测试加载的是 `/` | 使用默认的 `--path /documents` |
| `FileNotFoundError: … clients\nope\instance.yml` | `--lab` 指定了一个不存在的实验室 | 使用 `repos/deploy/clients/` 下的文件夹名 |
| worker 更多了，速率却一样 | 这条链已到极限：变长的是队伍 | 正常（第 7 步） |
| 平均值看起来太低 | 除以的是 `done` 里的时间 | 除以 `--seconds` |

---

## 在真实项目中

团队使用专门的负载测试工具，比如 **k6**、**Locust**、**JMeter** 或 **Gatling**。它们的工作方式和 `loadtest.py` 一样（worker、计数表、速率），并补上了这个脚本没有的东西：一步一步提高负载的**逐步加压**（ramp-up），让 worker 像人一样在点击之间停顿的**思考时间**（think time），登录和填写表单的场景，以及用**百分位数**表示的响应时间：“95% 的请求在 300 毫秒内得到回答”比平均值更能说明问题，因为平均值会掩盖慢的请求。负载从单独的机器发出，这样测试程序本身永远不会成为限制；而且是对**预发布**副本（比如 `staging.example.com`）发出，未经所有人同意绝不对生产环境发出。本指南的经验在任何地方都成立：先读计数表再看速率，比较页面来找到极限，并且记住：超过极限之后，更多的负载意味着更长的等待，而不是更多的回答。
