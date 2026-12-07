# The autoscaler: `autoscale.py` step by step

**English** · [中文](AUTOSCALE.zh.md) · Back to [the tutorial](TUTORIAL.md)

An **autoscaler** is a program that watches how busy a site is and changes the number of running copies by itself:
more copies when visitors pour in, fewer when they leave. The lab has a small one, `devops-lab/autoscale.py`, about
130 lines of Python. This guide explains what it does, why each rule exists, and lets you watch it work with the real
output of two runs. You need no Python background and no experience with scaling.

| Command | What it does | Changes anything? |
| --- | --- | --- |
| `python autoscale.py --once` | Measures once, prints what it would decide, and stops | No, it only reads |
| `python autoscale.py` | Measures every 10 seconds and adds or removes copies of the lab `demo`, until Ctrl+C | **Yes**: copies of the front and the back |
| `python autoscale.py --target 10 --cooldown 30` | The same, with other rules (Step 2) | **Yes** |
| `python loadtest.py` | Sends many requests to the lab, so the autoscaler has something to react to ([Load testing](LOADTEST.md)) | No: it only reads pages |

![autoscale.py: one loop, four steps, again and again](../diagrams/autoscale-01-loop.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, grey: the gateway and waiting,
purple: the autoscaler's own steps, green: files and running sites). Each step ends with a **cheatsheet** box;
Step 11 gathers every command. The guide [Scaling the lab](SCALING.md) explains the copies themselves and how the
gateway spreads visitors over them; here we look inside the autoscaler.

---

## Step 1 — The idea: a thermostat

A thermostat does three things, again and again: it **measures** the temperature, **compares** it with the
temperature you asked for, and **acts** (heating on or off). It also has a margin: it does not switch the heating on
and off every few seconds around the exact value.

`autoscale.py` is a thermostat for copies:

| Thermostat | `autoscale.py` |
| --- | --- |
| Temperature | Requests per second the lab receives |
| The temperature you ask for | `--target`: how many requests per second **one** copy should handle |
| Heating on / off | Add / remove copies of the front and the back |
| Lowest and highest setting | `replicas` and `max_replicas` in the lab's `instance.yml` |
| The margin | `--cooldown`: the load must stay low for a while before a copy is removed |

This pattern, measure → compare → act → start again, is called a **control loop**. Kubernetes, cloud providers and
every real autoscaler are built the same way.

> **Cheatsheet — step 1**
> - 🌡️ **A thermostat for copies:** measure, compare, act, again
> - 🎯 **The target:** requests per second one copy should handle
> - ✅ **Remember:** this pattern is called a control loop

---

## Step 2 — What it reads before it starts

When it starts, the script reads two things once.

**1. The lab's file, `repos/deploy/clients/demo/instance.yml`:**

```yaml
ssh_port: 2222       # how to reach the lab's VM: through the gateway's port 2222
replicas: 2          # never fewer copies than this
max_replicas: 4      # never more copies than this
```

**2. Your options**, all optional:

| Option | Default | Meaning |
| --- | --- | --- |
| `--lab` | `demo` | Which lab: the folder name under `clients/` |
| `--target` | `20` | Requests per second one copy should handle |
| `--interval` | `10` | Seconds between two measures |
| `--cooldown` | `60` | Seconds of low load before **one** copy is removed |
| `--once` | | One measure and the decision, without changing anything |

Its first line repeats what it understood, so you can check before anything happens:

```
lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 60s of low load
```

> **Cheatsheet — step 2**
> - 📄 **instance.yml:** `replicas` (floor), `max_replicas` (ceiling), `ssh_port`
> - 🎛️ **Options:** `--target`, `--interval`, `--cooldown`, `--once`, `--lab`
> - ✅ **Remember:** the first printed line shows the rules it will use

---

## Step 3 — Measure: a counter, turned into a rate

The autoscaler does not count visitors itself. The **gateway** already counts every request it passes on, and shows
its counters as a table at `http://localhost:8404/;csv`. You can read the same numbers in PowerShell:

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

Two numbers matter:

- **`req_tot` of the line `BACKEND`**: every request the lab has received since the gateway started. It only grows,
  like a car's odometer. (It is more than the sum of the two fronts because copies that existed earlier, `front3` and
  `front4`, also served requests.)
- **The fronts whose status is `UP`**: how many copies answer right now. Here, **2**.

An odometer alone does not tell your speed; two readings and a clock do. The script reads the counter every
`--interval` seconds and computes:

```
requests per second = (counter now − counter before) ÷ seconds between the two readings
```

Example from a real run: the counter grew by about 476 in 10 seconds, so **47.6 requests per second**.

If the gateway restarts (for example after `gateway:apply`), its counters start again at 0 and the difference would
be negative. The script then uses 0 instead: one wrong reading is harmless, the next one is right again.

> **Cheatsheet — step 3**
> - 🧮 **Counter:** `req_tot` of `BACKEND`, only grows
> - ⏱️ **Rate:** difference between two readings ÷ seconds
> - 🟢 **Copies now:** fronts whose status is `UP`
> - ✅ **Remember:** the gateway does the counting; the script only reads

---

## Step 4 — Decide: how many copies?

The rule fits on one line:

```
copies wanted = requests per second ÷ target, rounded UP, then kept between replicas and max_replicas
```

**Rounded up**, because 2.4 copies do not exist, and 2 copies for a load of 2.4 would be too few. **Kept between**,
because `replicas` keeps the site safe when nobody visits (a copy can fail; the other keeps serving), and
`max_replicas` protects the machine from an endless number of copies.

Real readings from this guide's runs:

| Requests/s | Target | Rate ÷ target | Rounded up | Kept between 2 and 4 | Copies wanted |
| --- | --- | --- | --- | --- | --- |
| 0.0 | 20 | 0 | 0 | raised to the floor | **2** |
| 39.2 | 20 | 1.96 | 2 | | **2** |
| 47.6 | 20 | 2.38 | 3 | | **3** |
| 36.7 | 10 | 3.67 | 4 | | **4** |
| 47.7 | 10 | 4.77 | 5 | lowered to the ceiling | **4** |

Look at the second line: 39.2 requests per second is close to the limit of 2 copies (2 × 20 = 40), but under it, so
nothing changes. At 47.6 it is above, and a third copy is wanted.

**Your turn.** With `--target 20`, `replicas: 2` and `max_replicas: 4`, how many copies are wanted at 65 requests per
second? And at 130? (Answers: 65 ÷ 20 = 3.25 → **4**; 130 ÷ 20 = 6.5 → 7 → ceiling **4**.)

> **Cheatsheet — step 4**
> - ➗ **Wanted:** ⌈rate ÷ target⌉
> - 🧱 **Floor and ceiling:** `replicas` ≤ wanted ≤ `max_replicas`
> - ✅ **Remember:** always round up: a part of a copy is a whole copy

---

## Step 5 — Up at once, down slowly

![The decision: up at once, down slowly](../diagrams/autoscale-02-decide.svg)

The script compares the copies **wanted** with the copies **now**:

| Case | What it does | Why |
| --- | --- | --- |
| More wanted | Adds them **all, at once** | Visitors are waiting: slow pages now cost more than an extra copy |
| Same | Keeps them | |
| Fewer wanted | Starts a **low-load timer**. Only when the load has stayed low for `--cooldown` seconds does it remove **one** copy, then the timer starts again | A short dip should not kill a copy that will be needed again ten seconds later |

The timer stops as soon as the load comes back (more or the same copies wanted). Without this calm-down, a load that
hovers around a limit would add and remove a copy at every measure; this is called **flapping**, and it wastes the
time copies need to start.

Here is the timer at work in a real run with `--cooldown 30`:

```
14:09:04    10.3 requests/s  4 copies up  -> low load for 0s of 30s: keep 4
14:09:14     0.0 requests/s  4 copies up  -> low load for 10s of 30s: keep 4
14:09:24     0.0 requests/s  4 copies up  -> low load for 20s of 30s: keep 4
14:09:35     0.0 requests/s  4 copies up  -> scale down to 3
14:09:46     0.0 requests/s  3 copies up  -> low load for 12s of 30s: keep 3
14:09:56     0.0 requests/s  3 copies up  -> low load for 22s of 30s: keep 3
14:10:06     0.0 requests/s  3 copies up  -> scale down to 2
```

After removing the fourth copy, it waits 30 seconds again before removing the third. It never goes below 2, the
`replicas` of the lab.

> **Cheatsheet — step 5**
> - ⬆️ **Up:** all the missing copies, at once
> - ⬇️ **Down:** one copy, after `--cooldown` seconds of low load, then wait again
> - 🔁 **Flapping:** copies coming and going too often; the cooldown prevents it
> - ✅ **Remember:** adding late is worse than removing late

---

## Step 6 — Act: one command over SSH

To change the number of copies, the script connects to the lab's "VM" with SSH, exactly as the deployment's Ansible
does: through the gateway's port `2222`, as the user `deploy`, with the key `secrets/lab_ssh_key`. There it runs:

```
cd /opt/app && sudo -n docker compose up -d --no-recreate --scale front=3 --scale back=3
```

| Part | Meaning |
| --- | --- |
| `cd /opt/app` | The lab's folder, where the deployment put `compose.yml` and `.env` |
| `sudo -n` | Run as administrator, and **never** wait for a password (`-n`): fail at once instead |
| `up -d` | Make the running containers match the file, in the background |
| `--no-recreate` | Leave the running copies alone: only the count changes, nobody's request is cut |
| `--scale front=3 --scale back=3` | This many copies of each. Fronts and backs go together: every page asks a back |

The SSH options in the script are there so it can never hang waiting for a person: `BatchMode=yes` (never ask for a
password), `StrictHostKeyChecking=accept-new` (accept the VM's identity the first time), and a 3-minute limit.

Three things worth knowing:

- **The same command can be sent twice.** Asking for 3 copies when 3 run changes nothing. Such a command is called
  **idempotent**, and it makes the loop safe: if a measure comes before a new copy is `UP`, asking again does no harm.
- **Starting copies takes time.** In the runs, the line after `scale up` came about 20 seconds later instead of 10:
  the script waits for the command before measuring again.
- **If the command fails**, the script prints `scaling failed: …` and goes on. The next measure still sees the old
  number of copies, so it simply tries again.

Nothing else needs to change: the gateway finds new copies by itself and stops sending to removed ones (see
[Scaling the lab, Step 3](SCALING.md#step-3--the-gateway-spreads-visitors-over-the-fronts)).

> **Cheatsheet — step 6**
> - 🔐 **SSH:** `deploy@127.0.0.1 -p 2222`, key `secrets/lab_ssh_key`, never asks anything
> - 🐳 **Command:** `docker compose up -d --no-recreate --scale front=N --scale back=N`
> - ♻️ **Idempotent:** sending it twice is harmless
> - ✅ **Remember:** a failure is printed and retried at the next measure

---

## Step 7 — Try it: `--once`

**Where it runs.** `autoscale.py` runs on your own computer, in the PowerShell window where you start it: not in a VM, not
in the GitLab runner, and not from cron. From there it reads the gateway's counters (`127.0.0.1:8404`) and reaches the
lab VM over SSH (`127.0.0.1:2222`). It keeps its last reading and its low-load timer in memory between measurements, so
it must stay running: close the window and the autoscaling stops.

The safest first contact: one measure, the decision, and nothing changes. Open PowerShell in `devops-lab`:

```powershell
python autoscale.py --once
```

It waits one interval (10 seconds: it needs two readings to compute a rate), then prints:

```
lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 60s of low load
14:03:24     0.0 requests/s  2 copies up  -> keep 2
```

Read the line from left to right: the time, the measured rate, the copies that answer now, and the decision. Nobody
visits the lab, so it keeps 2, the floor.

Now open https://demo.localhost/documents in your browser and press F5 quickly many times while `--once` waits:
the rate is no longer 0.0, but far from 40, so the decision stays `keep 2`.

> **Cheatsheet — step 7**
> - 👀 **`--once`:** one measure, one decision, no change
> - ⏳ **10 seconds:** two readings are needed for a rate
> - ✅ **Remember:** start every experiment with `--once`

---

## Step 8 — Try it: up to the ceiling and back

![A real run with --target 10: up to the ceiling, then down one copy at a time](../diagrams/autoscale-03-ceiling-run.svg)

This run uses `--target 10`, so the lab's load is enough to reach the ceiling of 4 copies, and `--cooldown 30`, so
the way back takes one minute instead of two. Keep http://localhost:8404 open in your browser to watch the fronts.

1. **Window 1, the autoscaler:**
   ```powershell
   python autoscale.py --target 10 --interval 10 --cooldown 30
   ```
2. **Window 2, the load**, once the first line appeared in window 1:
   ```powershell
   python loadtest.py --workers 4 --seconds 50
   ```
3. **Watch window 1.** The real output:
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
   - At 14:08:14 it jumps from 2 **straight to 4**: 36.7 ÷ 10 = 3.67, rounded up to 4. It does not add one at a time.
   - At 14:08:44, 47.7 ÷ 10 asks for 5, but the ceiling is 4: `keep 4`.
   - The way down is one copy at a time, 30 seconds apart (Step 5).
4. **On the status page**, `front3` and `front4` turn green, then go back to `MAINT (resolution)`, the gateway's word
   for an empty slot. While they existed they did real work: the gateway counted 877 and 381 connections to them.
5. **Window 2 ends with** `done: 2297 requests in 60s`, and its lines show only `200`: no visitor noticed copies
   coming and going.
6. **Stop the autoscaler** with Ctrl+C. It prints `stopped: the lab keeps the copies it has now`.

With the default `--target 20`, the same load gives one extra copy instead of two (that run is in
[Scaling the lab, Step 8](SCALING.md#step-8--the-demo-run-step-by-step)).

> **Cheatsheet — step 8**
> - 🪟 **Window 1:** `python autoscale.py --target 10 --interval 10 --cooldown 30`
> - 🪟 **Window 2:** `python loadtest.py --workers 4 --seconds 50`
> - 📈 **Up:** 2 → 4 in one step · **ceiling:** 5 wanted, 4 kept · **down:** 4 → 3 → 2
> - ✅ **Remember:** Ctrl+C stops the loop, not the copies

---

## Step 9 — What the numbers taught us: more copies is not always more speed

While preparing this guide, the load test was run with more and more workers. The results:

| Workers sending | Copies of the front | Requests per second |
| --- | --- | --- |
| 1 | 2 | 47.8 |
| 2 | 2 | 47.2 |
| 4 | 2 | 47.9 |
| 10 | 2 | 48.1 |
| 10 | 3 | about 45 |
| 4 | 4 | about 47 |

Whatever the number of workers or copies, the lab answers about **48 requests per second**. During the load, each
copy of the front and the back used only 7 to 11 % of a CPU, the database 5 % and the gateway 3 %. The copies are
**not** what limits the speed on this PC: something else in the path does, and adding copies only spreads the same
work over more containers.

This is the most important lesson about autoscaling, and real teams learn it too:

- **Find the bottleneck first.** Adding copies helps only when the copies are what is full (their CPU, their
  memory). If the limit is the database, the network or the machine they all share, more copies change nothing.
- **Choose the target from a measure.** Load **one** copy until its answers slow down, note the rate, and set
  `--target` a bit lower, so a new copy arrives before the others are full.
- **Copies need their own resources.** In the lab, every copy runs on your one PC. In a real project, copies run on
  several machines, so each copy really adds capacity.

The lab's autoscaler still does its job correctly: it reacts to the load with the right number of copies, and no
request is lost. It simply cannot make your PC faster.

> **Cheatsheet — step 9**
> - 🔍 **Bottleneck first:** scale what is full, nothing else
> - 🎯 **Target:** measured on one copy, with a margin
> - 🖥️ **One PC:** in the lab, copies share the same machine
> - ✅ **Remember:** an autoscaler adds copies, not speed

---

## Step 10 — Reading the code

The whole script is in `devops-lab/autoscale.py`. Its four parts:

**`instance(lab)`** reads the lab's file as `key: value` lines, ignoring comments:

```python
for line in path.read_text(encoding="utf-8").splitlines():
    if ":" in line and not line.lstrip().startswith("#"):
        key, value = line.split(":", 1)
        values[key.strip()] = value.split("#", 1)[0].strip()
```

**`measure(lab)`** downloads the gateway's table and returns the two numbers of Step 3:

```python
total = next(int(r["req_tot"] or 0) for r in rows if r["pxname"] == backend and r["svname"] == "BACKEND")
up = sum(1 for r in rows if r["pxname"] == backend and r["svname"] not in ("BACKEND", "FRONTEND")
         and r["status"].startswith("UP"))
```

**`scale(ssh_port, copies)`** runs the command of Step 6 with `ssh`, and prints `scaling failed` if it fails.

**`main()`** is the loop. Its heart is a few lines:

```python
rate = max(0, total - last_total) / (now - last_time)         # Step 3: never negative
wanted = min(high, max(low, math.ceil(rate / args.target)))    # Step 4: round up, floor, ceiling

if wanted > copies:                                            # Step 5: up at once
    decision, new = f"scale up to {wanted}", wanted
    low_since = None
elif wanted < copies:                                          # Step 5: down, after the cooldown
    low_since = low_since or now
    waited = now - low_since
    if waited >= args.cooldown:
        decision, new = f"scale down to {copies - 1}", copies - 1
        low_since = now  # one copy at a time, then wait again
    ...
```

`low_since` is the low-load timer: `None` when it is stopped, otherwise the moment the load went low. `math.ceil`
rounds up; `min(high, max(low, …))` keeps the result between the floor and the ceiling.

> **Cheatsheet — step 10**
> - 📄 **instance():** reads `instance.yml` · 📏 **measure():** `req_tot` and fronts UP
> - 🛠️ **scale():** SSH + `docker compose --scale` · 🔁 **main():** the loop
> - ✅ **Remember:** `low_since` is the cooldown timer

---

## Step 11 — Command cheat sheet

| I want to… | Command |
| --- | --- |
| See the decision without changing anything | `python autoscale.py --once` |
| Run the autoscaler with the default rules | `python autoscale.py` |
| React sooner (fewer requests per copy) | `python autoscale.py --target 10` |
| Remove copies sooner after a load | `python autoscale.py --cooldown 30` |
| Send a load for one minute | `python loadtest.py --workers 4 --seconds 60` |
| Watch the copies in the gateway | http://localhost:8404 |
| Read the gateway's counters | `curl.exe -s "http://localhost:8404/;csv"` |
| See the running copies | `docker ps --filter name=app-prod-demo-` |
| Stop the autoscaler | Ctrl+C (the copies stay) |
| Go back to `replicas` copies | Run the lab's deployment, `demo:lancer` |

---

## Step 12 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Autoscaler | A program that changes the number of copies from a measure | `autoscale.py` |
| Control loop | Measure, compare with a target, act, start again | the `while True` loop |
| Target | The load one copy should handle | `--target 20` |
| Floor / ceiling | The fewest and the most copies allowed | `replicas`, `max_replicas` |
| Counter | A number that only grows | `req_tot` |
| Rate | How much a counter grew per second | requests per second |
| Cooldown | How long the load must stay low before removing a copy | `--cooldown 60` |
| Flapping | Copies added and removed too often | what the cooldown prevents |
| Idempotent | Doing it twice gives the same result as once | `docker compose up --scale` |
| Bottleneck | The part that limits the whole chain | Step 9 |

---

## Step 13 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `--once` prints nothing for 10 seconds | It needs two readings to compute a rate | Wait one `--interval` |
| Always `keep 2` under load | The load is below `target × copies` | Lower `--target`, or send more load |
| Copies come and go every minute | The load hovers around a limit and the cooldown is short | Raise `--cooldown` |
| `scaling failed: … Permission denied (publickey)` | Wrong or missing `secrets/lab_ssh_key` | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` must print `app-demo` |
| `scaling failed: sudo: a password is required` | The user `deploy` may not run `sudo` without a password | Recreate the lab's VM: its template (`images/vm-template/Dockerfile`) allows it |
| `FileNotFoundError: … clients\nope\instance.yml` | `--lab` names a lab that does not exist | Use a folder name under `repos/deploy/clients/` |
| A Python error ending in `URLError` | The gateway is not running: no status page | `docker ps` must show `app-gateway`; see the [gateway guide](GATEWAY.md) |
| The count went back to 2 by itself | A deployment of the lab ran | Expected: it writes `replicas` from `instance.yml` |
| More copies, but not more requests per second | The copies are not the bottleneck | Step 9 |

---

## In a real project

The ideas are the same; the tools are sturdier. On **Kubernetes**, a *HorizontalPodAutoscaler* uses the same formula
(copies wanted = current copies × measure ÷ target, rounded up, between `minReplicas` and `maxReplicas`), runs
inside the cluster so it never stops when someone closes a window, and by default goes up at once but waits **5
minutes** before going down, like `--cooldown 300`. **Cloud providers** do the same for virtual machines with
autoscaling groups behind a load balancer, for example for `www.example.com`. They usually measure CPU use rather
than requests, and they place copies on separate machines, so each copy really adds capacity. Whatever the tools,
the rules of this guide remain: measure, round up, keep a floor and a ceiling, go up fast and down slowly, and find
the bottleneck before adding copies.
