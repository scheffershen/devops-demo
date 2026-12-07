# 自动扩缩容程序：一步一步看 `autoscale.py`

[English](AUTOSCALE.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

**自动扩缩容程序**（autoscaler）是一个观察网站有多忙、并自己改变运行副本数量的程序：访客涌入时增加副本，访客离开时减少副本。实验环境里有一个小小的自动扩缩容程序 `devops-lab/autoscale.py`，大约 130 行 Python。本指南解释它做什么、每条规则为什么存在，并用两次真实运行的输出让你看着它工作。你不需要任何 Python 基础，也不需要扩缩容的经验。

| 命令 | 它做什么 | 会改变什么吗？ |
| --- | --- | --- |
| `python autoscale.py --once` | 测量一次，打印它会做出的决定，然后停止 | 不会，它只读取 |
| `python autoscale.py` | 每 10 秒测量一次，为 `demo` 实验室增加或删除副本，直到按 Ctrl+C | **会**：front 和 back 的副本 |
| `python autoscale.py --target 10 --cooldown 30` | 同上，但用别的规则（第 2 步） | **会** |
| `python loadtest.py` | 向实验室发送大量请求，让自动扩缩容程序有东西可以响应（[负载测试](LOADTEST.zh.md)） | 不会：它只读取页面 |

![autoscale.py：一个循环，四个步骤，周而复始](../diagrams/autoscale-01-loop.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，灰色：网关和等待，紫色：自动扩缩容程序自己的步骤，绿色：文件和运行中的站点）。每一步都以一个**速查**框结束；第 11 步汇总所有命令。[实验室的扩缩容](SCALING.zh.md)指南解释副本本身，以及网关如何把访客分配给它们；这里我们看自动扩缩容程序的内部。

---

## 第 1 步 — 思路：一个恒温器

恒温器一遍又一遍地做三件事：**测量**温度，把它和你要求的温度**比较**，然后**行动**（打开或关闭暖气）。它还有一个余量：不会围绕那个精确值每隔几秒就开关一次暖气。

`autoscale.py` 就是副本的恒温器：

| 恒温器 | `autoscale.py` |
| --- | --- |
| 温度 | 实验室每秒收到的请求数 |
| 你要求的温度 | `--target`：**一个**副本每秒应该处理多少个请求 |
| 打开 / 关闭暖气 | 增加 / 删除 front 和 back 的副本 |
| 最低和最高档 | 实验室 `instance.yml` 中的 `replicas` 和 `max_replicas` |
| 余量 | `--cooldown`：负载必须低一段时间，才删除一个副本 |

这种模式，测量 → 比较 → 行动 → 重新开始，叫作**控制循环**（control loop）。Kubernetes、云服务商以及每一个真实的自动扩缩容程序都是这样构建的。

> **速查 — 第 1 步**
> - 🌡️ **副本的恒温器：** 测量、比较、行动，周而复始
> - 🎯 **目标：** 一个副本每秒应该处理的请求数
> - ✅ **记住：** 这种模式叫作控制循环

---

## 第 2 步 — 启动前它读取什么

启动时，脚本读取两样东西，只读一次。

**1. 实验室的文件 `repos/deploy/clients/demo/instance.yml`：**

```yaml
ssh_port: 2222       # 如何到达实验室的 VM：经过网关的 2222 端口
replicas: 2          # 副本永远不少于这个数
max_replicas: 4      # 副本永远不多于这个数
```

**2. 你的选项**，全部可选：

| 选项 | 默认值 | 含义 |
| --- | --- | --- |
| `--lab` | `demo` | 哪个实验室：`clients/` 下的文件夹名 |
| `--target` | `20` | 一个副本每秒应该处理的请求数 |
| `--interval` | `10` | 两次测量之间的秒数 |
| `--cooldown` | `60` | 负载低多少秒之后才删除**一个**副本 |
| `--once` | | 测量一次并给出决定，不改变任何东西 |

它打印的第一行复述它理解到的规则，所以在任何事情发生之前你都可以检查：

```
lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 60s of low load
```

（意思是：demo 实验室，2 到 4 个副本，每个副本每秒 20 个请求，每 10 秒测量一次，负载低 60 秒后删除一个副本。）

> **速查 — 第 2 步**
> - 📄 **instance.yml：** `replicas`（下限）、`max_replicas`（上限）、`ssh_port`
> - 🎛️ **选项：** `--target`、`--interval`、`--cooldown`、`--once`、`--lab`
> - ✅ **记住：** 打印的第一行显示它将使用的规则

---

## 第 3 步 — 测量：把计数器变成速率

自动扩缩容程序自己不统计访客。**网关**已经统计了它转发的每一个请求，并在 `http://localhost:8404/;csv` 以表格形式显示这些计数器。你可以在 PowerShell 中读到同样的数字：

```powershell
$csv = curl.exe -s "http://localhost:8404/;csv"; $csv[0] = $csv[0].TrimStart('# ')
$csv | ConvertFrom-Csv | Where-Object pxname -eq 'lab-demo' | Where-Object { $_.svname -eq 'BACKEND' -or $_.status -like 'UP*' } | Select-Object svname, status, req_tot
```

```
svname  status req_tot
------  ------ -------
front1  UP     6278
front2  UP     5290
BACKEND UP     12814
```

有两个数字最重要：

- **`BACKEND` 这一行的 `req_tot`**：网关启动以来实验室收到的全部请求。它只会增长，就像汽车的里程表。（它比两个 front 的和还多，因为之前存在过的副本 `front3` 和 `front4` 也处理过请求。）
- **状态为 `UP` 的 front**：现在有多少个副本在回应。这里是 **2** 个。

只看里程表看不出你的速度；两次读数加一个时钟才能看出来。脚本每隔 `--interval` 秒读一次计数器，然后计算：

```
每秒请求数 = （现在的计数 − 之前的计数）÷ 两次读数之间的秒数
```

一次真实运行中的例子：计数器在 10 秒内增长了大约 476，所以是**每秒 47.6 个请求**。

如果网关重启（比如在 `gateway:apply` 之后），它的计数器会从 0 重新开始，差值就会是负数。这时脚本用 0 代替：一次错误的读数无害，下一次又会正确。

> **速查 — 第 3 步**
> - 🧮 **计数器：** `BACKEND` 的 `req_tot`，只会增长
> - ⏱️ **速率：** 两次读数之差 ÷ 秒数
> - 🟢 **现在的副本：** 状态为 `UP` 的 front
> - ✅ **记住：** 统计由网关完成；脚本只是读取

---

## 第 4 步 — 决定：要几个副本？

规则只有一行：

```
想要的副本数 = 每秒请求数 ÷ 目标，向上取整，再限制在 replicas 和 max_replicas 之间
```

**向上取整**，因为不存在 2.4 个副本，而 2.4 的负载只用 2 个副本就太少了。**限制在两者之间**，因为没人访问时 `replicas` 保证网站安全（一个副本可能出故障，另一个继续服务），而 `max_replicas` 保护机器不被无穷多的副本占满。

本指南几次运行中的真实读数：

| 每秒请求数 | 目标 | 速率 ÷ 目标 | 向上取整 | 限制在 2 和 4 之间 | 想要的副本数 |
| --- | --- | --- | --- | --- | --- |
| 0.0 | 20 | 0 | 0 | 提高到下限 | **2** |
| 39.2 | 20 | 1.96 | 2 | | **2** |
| 47.6 | 20 | 2.38 | 3 | | **3** |
| 36.7 | 10 | 3.67 | 4 | | **4** |
| 47.7 | 10 | 4.77 | 5 | 降低到上限 | **4** |

看第二行：每秒 39.2 个请求已经接近 2 个副本的极限（2 × 20 = 40），但还在它之下，所以什么都不变。到 47.6 就超过了，于是想要第三个副本。

**轮到你了。** 在 `--target 20`、`replicas: 2`、`max_replicas: 4` 的情况下，每秒 65 个请求想要几个副本？130 个呢？（答案：65 ÷ 20 = 3.25 → **4**；130 ÷ 20 = 6.5 → 7 → 上限 **4**。）

> **速查 — 第 4 步**
> - ➗ **想要：** ⌈速率 ÷ 目标⌉
> - 🧱 **下限和上限：** `replicas` ≤ 想要 ≤ `max_replicas`
> - ✅ **记住：** 总是向上取整：半个副本也是一个完整的副本

---

## 第 5 步 — 立即扩容，慢慢缩容

![决定：立即扩容，慢慢缩容](../diagrams/autoscale-02-decide.zh.svg)

脚本把**想要的**副本数和**现在的**副本数比较：

| 情况 | 它做什么 | 为什么 |
| --- | --- | --- |
| 想要更多 | **一次性全部**加上 | 访客在等：现在页面变慢的代价比多一个副本更大 |
| 相同 | 保持 | |
| 想要更少 | 启动一个**低负载计时器**。只有当负载持续低了 `--cooldown` 秒，它才删除**一个**副本，然后计时器重新开始 | 短暂的低谷不应该杀掉一个十秒后又会需要的副本 |

一旦负载回来（想要的副本更多或相同），计时器就停止。如果没有这段冷却，一个在极限附近徘徊的负载会让每次测量都增加又删除一个副本；这叫作**抖动**（flapping），它浪费副本启动所需的时间。

下面是一次 `--cooldown 30` 的真实运行中计时器的工作情况：

```
14:09:04    10.3 requests/s  4 copies up  -> low load for 0s of 30s: keep 4
14:09:14     0.0 requests/s  4 copies up  -> low load for 10s of 30s: keep 4
14:09:24     0.0 requests/s  4 copies up  -> low load for 20s of 30s: keep 4
14:09:35     0.0 requests/s  4 copies up  -> scale down to 3
14:09:46     0.0 requests/s  3 copies up  -> low load for 12s of 30s: keep 3
14:09:56     0.0 requests/s  3 copies up  -> low load for 22s of 30s: keep 3
14:10:06     0.0 requests/s  3 copies up  -> scale down to 2
```

（`low load for 10s of 30s` 的意思是：负载已经低了 10 秒，要等 30 秒。）删除第四个副本之后，它再等 30 秒才删除第三个。它永远不会低于 2，即实验室的 `replicas`。

> **速查 — 第 5 步**
> - ⬆️ **扩容：** 缺多少副本，一次全部加上
> - ⬇️ **缩容：** 负载低了 `--cooldown` 秒后删除一个副本，然后再等
> - 🔁 **抖动：** 副本过于频繁地来来去去；冷却可以防止它
> - ✅ **记住：** 加得晚比删得晚更糟

---

## 第 6 步 — 执行：通过 SSH 发出一条命令

为了改变副本数，脚本用 SSH 连接到实验室的“VM”，和部署时的 Ansible 完全一样：经过网关的 `2222` 端口，以用户 `deploy` 的身份，使用密钥 `secrets/lab_ssh_key`。然后在那里运行：

```
cd /opt/app && sudo -n docker compose up -d --no-recreate --scale front=3 --scale back=3
```

| 部分 | 含义 |
| --- | --- |
| `cd /opt/app` | 实验室的文件夹，部署把 `compose.yml` 和 `.env` 放在这里 |
| `sudo -n` | 以管理员身份运行，并且**永远不**等待密码（`-n`）：而是立即失败 |
| `up -d` | 让运行中的容器与文件一致，在后台运行 |
| `--no-recreate` | 不动正在运行的副本：只改变数量，没有任何人的请求被中断 |
| `--scale front=3 --scale back=3` | 每种各这么多个副本。front 和 back 一起变化：每个页面都要询问 back |

脚本里的 SSH 选项是为了让它永远不会卡在等人回答上：`BatchMode=yes`（永不询问密码）、`StrictHostKeyChecking=accept-new`（第一次时接受 VM 的身份），以及 3 分钟的时限。

有三点值得了解：

- **同一条命令可以发两次。** 已经有 3 个副本时要求 3 个副本，什么都不会改变。这样的命令叫作**幂等**（idempotent），它让循环很安全：如果一次测量发生在新副本变成 `UP` 之前，再要求一次也没有害处。
- **启动副本需要时间。** 在这些运行中，`scale up` 之后的那一行出现在大约 20 秒后，而不是 10 秒：脚本要等命令完成才再次测量。
- **如果命令失败**，脚本打印 `scaling failed: …` 然后继续。下一次测量仍然看到旧的副本数，所以它会简单地再试一次。

其他什么都不需要改：网关自己会发现新副本，也会停止向被删除的副本发送请求（见[实验室的扩缩容第 3 步](SCALING.zh.md#第-3-步--网关把访客分配给各个-front)）。

> **速查 — 第 6 步**
> - 🔐 **SSH：** `deploy@127.0.0.1 -p 2222`，密钥 `secrets/lab_ssh_key`，从不询问任何东西
> - 🐳 **命令：** `docker compose up -d --no-recreate --scale front=N --scale back=N`
> - ♻️ **幂等：** 发两次也无害
> - ✅ **记住：** 失败会被打印出来，并在下一次测量时重试

---

## 第 7 步 — 动手试试：`--once`

**它在哪里运行。** `autoscale.py` 运行在你自己的电脑上，就在你启动它的那个 PowerShell 窗口里：不在 VM 里，不在 GitLab runner 里，也不是由 cron 启动的。它从那里读取网关的计数器（`127.0.0.1:8404`），并通过 SSH 到达实验室的 VM（`127.0.0.1:2222`）。两次测量之间，它把上一次读数和低负载计时器保存在内存里，所以它必须一直运行：关掉窗口，自动扩缩容就停止了。

最安全的第一次接触：测量一次，给出决定，什么都不改变。在 `devops-lab` 中打开 PowerShell：

```powershell
python autoscale.py --once
```

它先等待一个间隔（10 秒：计算速率需要两次读数），然后打印：

```
lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 60s of low load
14:03:24     0.0 requests/s  2 copies up  -> keep 2
```

从左到右读这一行：时间、测得的速率、现在回应的副本数，以及决定。没有人访问实验室，所以它保持 2 个，也就是下限。

现在在浏览器中打开 https://demo.localhost/documents ，在 `--once` 等待的时候快速按很多次 F5：速率不再是 0.0，但离 40 还很远，所以决定仍然是 `keep 2`。

> **速查 — 第 7 步**
> - 👀 **`--once`：** 一次测量，一个决定，不做改变
> - ⏳ **10 秒：** 计算速率需要两次读数
> - ✅ **记住：** 每个实验都先从 `--once` 开始

---

## 第 8 步 — 动手试试：扩到上限再回来

![--target 10 的真实运行：扩到上限，然后一次删一个副本](../diagrams/autoscale-03-ceiling-run.zh.svg)

这次运行使用 `--target 10`，这样实验室的负载足以达到 4 个副本的上限；再用 `--cooldown 30`，让回落只需一分钟而不是两分钟。在浏览器中保持打开 http://localhost:8404 来观察各个 front。

1. **窗口 1，自动扩缩容程序：**
   ```powershell
   python autoscale.py --target 10 --interval 10 --cooldown 30
   ```
2. **窗口 2，负载**，等窗口 1 出现第一行之后：
   ```powershell
   python loadtest.py --workers 4 --seconds 50
   ```
3. **观察窗口 1。** 真实输出：
   ```
   lab demo: between 2 and 4 copies, 10 requests/s per copy, measure every 10s, remove a copy after 30s of low load
   14:08:04     0.0 requests/s  2 copies up  -> keep 2
   14:08:14    36.7 requests/s  2 copies up  -> scale up to 4
   14:08:34    43.9 requests/s  4 copies up  -> keep 4
   14:08:44    47.7 requests/s  4 copies up  -> keep 4
   14:08:54    47.3 requests/s  4 copies up  -> keep 4
   14:09:04    10.3 requests/s  4 copies up  -> low load for 0s of 30s: keep 4
   …
   14:09:35     0.0 requests/s  4 copies up  -> scale down to 3
   …
   14:10:06     0.0 requests/s  3 copies up  -> scale down to 2
   14:10:18     0.0 requests/s  2 copies up  -> keep 2
   ```
   - 14:08:14 它从 2 **直接跳到 4**：36.7 ÷ 10 = 3.67，向上取整为 4。它不是一次加一个。
   - 14:08:44，47.7 ÷ 10 想要 5 个，但上限是 4：`keep 4`。
   - 回落时一次删一个副本，间隔 30 秒（第 5 步）。
4. **在状态页面上**，`front3` 和 `front4` 变绿，然后回到 `MAINT (resolution)`，这是网关对空槽位的说法。它们存在期间确实在工作：网关统计到连向它们的连接分别有 877 和 381 个。
5. **窗口 2 结束时显示** `done: 2297 requests in 60s`，它的每一行都只有 `200`：没有访客察觉到副本的来来去去。
6. **用 Ctrl+C 停止自动扩缩容程序。** 它打印 `stopped: the lab keeps the copies it has now`（停止：实验室保留它现在的副本）。

使用默认的 `--target 20` 时，同样的负载只多加一个副本，而不是两个（那次运行见[实验室的扩缩容第 8 步](SCALING.zh.md#第-8-步--演示一步一步来)）。

> **速查 — 第 8 步**
> - 🪟 **窗口 1：** `python autoscale.py --target 10 --interval 10 --cooldown 30`
> - 🪟 **窗口 2：** `python loadtest.py --workers 4 --seconds 50`
> - 📈 **扩容：** 一步从 2 到 4 · **上限：** 想要 5，保留 4 · **缩容：** 4 → 3 → 2
> - ✅ **记住：** Ctrl+C 停止的是循环，不是副本

---

## 第 9 步 — 数字告诉我们的事：更多副本并不总是更快

准备本指南时，负载测试用越来越多的 worker 运行。结果：

| 发送请求的 worker | front 副本数 | 每秒请求数 |
| --- | --- | --- |
| 1 | 2 | 47.8 |
| 2 | 2 | 47.2 |
| 4 | 2 | 47.9 |
| 10 | 2 | 48.1 |
| 10 | 3 | 约 45 |
| 4 | 4 | 约 47 |

无论 worker 或副本有多少，实验室都是每秒回应大约 **48 个请求**。负载期间，每个 front 和 back 副本只用了一个 CPU 的 7% 到 11%，数据库 5%，网关 3%。在这台电脑上，限制速度的**不是**副本：而是路径上的别的东西，增加副本只是把同样的工作分摊到更多容器上。

这是关于自动扩缩容最重要的一课，真实的团队也要学这一课：

- **先找到瓶颈。** 只有当副本本身满了（它们的 CPU、内存）时，增加副本才有帮助。如果限制在数据库、网络或它们共享的机器上，再多副本也不会改变什么。
- **根据测量选择目标。** 给**一个**副本加负载，直到它的回应变慢，记下这个速率，然后把 `--target` 设得低一点，让新副本在其他副本满之前到来。
- **副本需要自己的资源。** 在实验环境中，每个副本都运行在你这一台电脑上。在真实项目中，副本运行在多台机器上，所以每个副本确实增加了处理能力。

实验室的自动扩缩容程序仍然正确地完成了它的工作：它用合适数量的副本响应负载，没有丢失任何请求。它只是无法让你的电脑变快。

> **速查 — 第 9 步**
> - 🔍 **先找瓶颈：** 只扩展已经满了的部分
> - 🎯 **目标：** 在一个副本上测出来，留出余量
> - 🖥️ **一台电脑：** 在实验环境中，副本共享同一台机器
> - ✅ **记住：** 自动扩缩容程序增加的是副本，不是速度

---

## 第 10 步 — 阅读代码

整个脚本在 `devops-lab/autoscale.py` 中。它有四个部分：

**`instance(lab)`** 把实验室的文件当作 `key: value` 行来读，忽略注释：

```python
for line in path.read_text(encoding="utf-8").splitlines():
    if ":" in line and not line.lstrip().startswith("#"):
        key, value = line.split(":", 1)
        values[key.strip()] = value.split("#", 1)[0].strip()
```

**`measure(lab)`** 下载网关的表格，返回第 3 步的两个数字：

```python
total = next(int(r["req_tot"] or 0) for r in rows if r["pxname"] == backend and r["svname"] == "BACKEND")
up = sum(1 for r in rows if r["pxname"] == backend and r["svname"] not in ("BACKEND", "FRONTEND")
         and r["status"].startswith("UP"))
```

**`scale(ssh_port, copies)`** 用 `ssh` 运行第 6 步的命令，失败时打印 `scaling failed`。

**`main()`** 就是那个循环。它的核心只有几行：

```python
rate = max(0, total - last_total) / (now - last_time)         # 第 3 步：永不为负
wanted = min(high, max(low, math.ceil(rate / args.target)))    # 第 4 步：向上取整、下限、上限

if wanted > copies:                                            # 第 5 步：立即扩容
    decision, new = f"scale up to {wanted}", wanted
    low_since = None
elif wanted < copies:                                          # 第 5 步：冷却之后缩容
    low_since = low_since or now
    waited = now - low_since
    if waited >= args.cooldown:
        decision, new = f"scale down to {copies - 1}", copies - 1
        low_since = now  # one copy at a time, then wait again
    ...
```

`low_since` 就是低负载计时器：停止时为 `None`，否则是负载变低的那一刻。`math.ceil` 向上取整；`min(high, max(low, …))` 把结果限制在下限和上限之间。

> **速查 — 第 10 步**
> - 📄 **instance()：** 读取 `instance.yml` · 📏 **measure()：** `req_tot` 和 UP 的 front
> - 🛠️ **scale()：** SSH + `docker compose --scale` · 🔁 **main()：** 循环
> - ✅ **记住：** `low_since` 就是冷却计时器

---

## 第 11 步 — 命令速查表

| 我想要…… | 命令 |
| --- | --- |
| 只看决定，不改变任何东西 | `python autoscale.py --once` |
| 用默认规则运行自动扩缩容程序 | `python autoscale.py` |
| 更早响应（每个副本处理更少请求） | `python autoscale.py --target 10` |
| 负载过后更早删除副本 | `python autoscale.py --cooldown 30` |
| 发送一分钟的负载 | `python loadtest.py --workers 4 --seconds 60` |
| 在网关中观察副本 | http://localhost:8404 |
| 读取网关的计数器 | `curl.exe -s "http://localhost:8404/;csv"` |
| 查看运行中的副本 | `docker ps --filter name=app-prod-demo-` |
| 停止自动扩缩容程序 | Ctrl+C（副本保留） |
| 回到 `replicas` 个副本 | 运行实验室的部署 `demo:lancer` |

---

## 第 12 步 — 术语

| 术语 | 含义 | 在实验环境中 |
| --- | --- | --- |
| 自动扩缩容程序（autoscaler） | 根据测量改变副本数量的程序 | `autoscale.py` |
| 控制循环（control loop） | 测量、与目标比较、行动、重新开始 | `while True` 循环 |
| 目标（target） | 一个副本应该处理的负载 | `--target 20` |
| 下限 / 上限 | 允许的最少和最多副本数 | `replicas`、`max_replicas` |
| 计数器（counter） | 只会增长的数字 | `req_tot` |
| 速率（rate） | 计数器每秒增长了多少 | 每秒请求数 |
| 冷却（cooldown） | 删除副本前负载必须保持低的时间 | `--cooldown 60` |
| 抖动（flapping） | 副本过于频繁地增加和删除 | 冷却所防止的事 |
| 幂等（idempotent） | 做两次和做一次结果相同 | `docker compose up --scale` |
| 瓶颈（bottleneck） | 限制整条链的那一部分 | 第 9 步 |

---

## 第 13 步 — 每个初学者都会犯的错误

| 症状 | 原因 | 解决办法 |
| --- | --- | --- |
| `--once` 10 秒内什么都不打印 | 它需要两次读数才能计算速率 | 等一个 `--interval` |
| 有负载时一直是 `keep 2` | 负载低于 `目标 × 副本数` | 降低 `--target`，或者发送更多负载 |
| 副本每分钟来来去去 | 负载在某个极限附近徘徊，而冷却时间太短 | 提高 `--cooldown` |
| `scaling failed: … Permission denied (publickey)` | `secrets/lab_ssh_key` 错误或缺失 | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` 必须打印 `app-demo` |
| `scaling failed: sudo: a password is required` | 用户 `deploy` 不能免密码使用 `sudo` | 重新创建实验室的 VM：它的模板（`images/vm-template/Dockerfile`）允许这样做 |
| `FileNotFoundError: … clients\nope\instance.yml` | `--lab` 指定了一个不存在的实验室 | 使用 `repos/deploy/clients/` 下的文件夹名 |
| 以 `URLError` 结尾的 Python 错误 | 网关没有运行：没有状态页面 | `docker ps` 必须显示 `app-gateway`；见[网关指南](GATEWAY.zh.md) |
| 副本数自己回到了 2 | 实验室的一次部署运行了 | 正常：部署写入 `instance.yml` 中的 `replicas` |
| 副本更多了，但每秒请求数没有增加 | 副本不是瓶颈 | 第 9 步 |

---

## 在真实项目中

思路相同，工具更结实。在 **Kubernetes** 上，*HorizontalPodAutoscaler* 使用同样的公式（想要的副本数 = 当前副本数 × 测量值 ÷ 目标，向上取整，限制在 `minReplicas` 和 `maxReplicas` 之间），它运行在集群内部，所以不会因为有人关掉一个窗口就停止；默认情况下它立即扩容，但缩容前要等 **5 分钟**，相当于 `--cooldown 300`。**云服务商**用负载均衡器后面的自动扩缩容组为虚拟机做同样的事，比如为 `www.example.com`。它们通常测量 CPU 使用率而不是请求数，并且把副本放在不同的机器上，所以每个副本确实增加了处理能力。无论用什么工具，本指南的规则都不变：测量，向上取整，保留下限和上限，扩容要快、缩容要慢，在增加副本之前先找到瓶颈。
