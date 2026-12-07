# Load testing: `loadtest.py` step by step

**English** · [中文](LOADTEST.zh.md) · Back to [the tutorial](TUTORIAL.md)

A **load test** sends many requests to a site on purpose, to see how it behaves when it is busy: how many requests
it answers per second, how long each one takes, and what breaks first. The lab has a small load tester,
`devops-lab/loadtest.py`, under 90 lines of Python. This guide shows how to run it, how to read its output, and what
its numbers taught us about the lab, with the real output of every run. You need no Python background.

| Command | What it does | Changes anything? |
| --- | --- | --- |
| `python loadtest.py` | 20 workers for 90 seconds on https://demo.localhost/documents | No: `/documents` only reads |
| `python loadtest.py --workers 1 --seconds 30` | One worker for 30 seconds: the gentlest test | No |
| `python loadtest.py --path /health` | Loads the front alone, without the back and the database | No |
| `python loadtest.py --path /` | Loads the home page | **Yes**: every request records a visit in the lab's database |

![loadtest.py: workers, one connection each, and a tally](../diagrams/loadtest-01-how.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: the workers, grey: the gateway, blue:
the copies of the front and the back, green: data and good results, red: a limit). Each step ends with a
**cheatsheet** box; Step 12 gathers every command. Run every command in PowerShell, in `devops-lab`, with the lab
started. Only ever load **your own** lab: sending this to someone else's site would be an attack.

---

## Step 1 — Two numbers: throughput and response time

Think of a supermarket checkout. Two different questions:

- **How many customers per minute** go through? This is the **throughput**. For a site: requests per second.
- **How long does one customer wait?** This is the **response time** (or latency). For a site: milliseconds per
  request.

When more customers arrive than the checkout can handle, the throughput stops growing and the **queue** grows: each
customer waits longer. A load test finds where that happens, so you know the limit before real visitors find it.

`loadtest.py` prints the throughput directly. The response time can be worked out from it (Step 7).

> **Cheatsheet — step 1**
> - 🛒 **Throughput:** requests per second
> - ⏱️ **Response time:** milliseconds per request
> - 🚦 **At the limit:** throughput stops growing, waiting grows
> - ✅ **Remember:** load only your own lab

---

## Step 2 — The options

```powershell
python loadtest.py --help
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--lab` | `demo` | Which lab. The script reads its site name (`host: demo.localhost`) from `repos/deploy/clients/demo/instance.yml` |
| `--path` | `/documents` | Which page to ask for |
| `--workers` | `20` | How many pretend visitors send requests at the same time |
| `--seconds` | `90` | How long the test runs |

A **worker** is a visitor who never stops clicking: it sends a request, waits for the answer, and sends the next one
at once, without any pause. Real visitors read a page for a while between two clicks, so 1 worker is much more load
than 1 real visitor.

> **Cheatsheet — step 2**
> - 🎛️ **Options:** `--lab`, `--path`, `--workers`, `--seconds`
> - 🧍 **A worker:** one request after another, no pause
> - ✅ **Remember:** start small: `--workers 1 --seconds 30`

---

## Step 3 — How it reaches the site

A browser opens https://demo.localhost and gets the lab's page. Python cannot simply do the same:

```powershell
python -c "import socket; socket.getaddrinfo('demo.localhost', 443)"
```

```
socket.gaierror: [Errno 11001] getaddrinfo failed
```

Browsers know that every name ending in `.localhost` means "this computer"; Windows itself does not. So
`loadtest.py` does by hand what the browser does:

1. It opens a connection to **`127.0.0.1:443`**, the gateway's HTTPS port on your PC.
2. It says the site's name, `demo.localhost`, twice: inside the encryption handshake (called **SNI**), so the gateway
   picks the right certificate, and in the `Host` header, so the gateway picks the right lab.
3. It checks the certificate with the lab's own authority, `secrets/gateway_ca.crt`, like a browser that trusts it.
   A wrong certificate is never ignored: every request then counts as an error (Step 8).

Each worker keeps its connection open and sends request after request on it, like a browser does. After an error,
it opens a new one.

> **Cheatsheet — step 3**
> - 🔌 **Connects to:** `127.0.0.1:443`, the gateway
> - 🏷️ **Says the name:** SNI and `Host: demo.localhost`
> - 🔐 **Checks:** the certificate, with `secrets/gateway_ca.crt`
> - ✅ **Remember:** `.localhost` names work in browsers, not in Python

---

## Step 4 — A first run, and how to read it

```powershell
python loadtest.py --workers 1 --seconds 30
```

The real output:

```
1 workers on https://demo.localhost/documents for 30s
14:36:00    47.1 requests/s   (so far 200: 471)
14:36:10    44.0 requests/s   (so far 200: 911)
14:36:20    47.6 requests/s   (so far 200: 1387)
14:36:30     0.1 requests/s   (so far 200: 1388)
done: 1388 requests in 40s
```

- **The first line** repeats what it will do.
- **Every 10 seconds**, a line: the time, the requests per second during the last 10 seconds, and the **tally** so
  far, grouped by answer. `200: 1387` means 1387 requests got the answer `200 OK`.
- **The last line before `done`** shows almost 0: the test was already over, and the script only prints every 10
  seconds. For the same reason, `done … in 40s` includes that last wait. To compute the average, divide by
  `--seconds`: 1388 ÷ 30 ≈ **46 requests per second**.

One worker alone already sends about 47 requests per second: each request takes about 21 milliseconds from the
moment it leaves to the moment the answer arrives (1 ÷ 47 s).

> **Cheatsheet — step 4**
> - 📈 **Each line:** time · requests/s of the last 10 s · tally so far
> - ✅ **200:** the count of good answers
> - ➗ **Average:** total ÷ `--seconds`, not ÷ the time in `done`
> - ✅ **Remember:** the last line before `done` is always near 0

---

## Step 5 — Which page to load

The page decides what you are testing:

| `--path` | What answers | Writes? | Real result |
| --- | --- | --- | --- |
| `/documents` (default) | gateway → front → back → MySQL | No | about 47 requests/s, all `200` |
| `/health` | gateway → front, which answers by itself | No | 300 (1 worker) to 520 (10 workers) requests/s, all `200` |
| `/` | gateway → front → back → MySQL | **Yes**: one visit recorded per request | not used: it would fill the lab's visit counter |
| `/nope` | gateway → front, which answers `404 Not Found` | No | 1908 requests/s, **all `404`** |

The last line is a trap worth seeing once:

```powershell
python loadtest.py --workers 2 --seconds 10 --path /nope
```

```
2 workers on https://demo.localhost/nope for 10s
14:36:53  1908.5 requests/s   (so far 404: 19085)
done: 19085 requests in 10s
```

1908 requests per second looks impressive, but every answer is an error. Errors are cheap: the front answers "not
found" without asking anyone. **Always look at the tally**: a fast test full of `404`, `503` or Python errors
measures nothing useful.

> **Cheatsheet — step 5**
> - 📄 **`/documents`:** the whole chain, read-only (the default)
> - 💓 **`/health`:** the front alone
> - ⚠️ **`/`:** writes a visit per request: avoid
> - ✅ **Remember:** a fast test full of errors means nothing

---

## Step 6 — Where the time goes

![Where the time goes: the same gateway and fronts, two pages](../diagrams/loadtest-02-where-time-goes.svg)

Compare the two read-only pages from Step 5. Both pass through the same gateway and the same fronts:

- `/health` reaches **300 to 520** requests per second, and the gateway measures **2 to 5 ms** per answer.
- `/documents` stays at about **47**, whatever you do.

So the gateway and the fronts can handle ten times more: the limit is **behind** the front, where `/documents` asks
the back, which asks MySQL.

A second clue comes from `docker stats` during a `/documents` load:

```powershell
docker stats --no-stream app-prod-demo-front-1 app-prod-demo-back-1 applab-mysql
```

Every copy used only **3 to 13 %** of a CPU, and MySQL **4 to 8 %**. Nothing is busy computing: the chain spends its
time **waiting** (for connections, for answers between containers). That is why more copies of the front and back did
not help in [the autoscaler guide](AUTOSCALE.md#step-9--what-the-numbers-taught-us-more-copies-is-not-always-more-speed).

A load test tells you **where to look**; finding the exact cause takes other tools, like timing each step inside the
back. That is the normal order of work: measure first, then dig.

> **Cheatsheet — step 6**
> - 🔀 **Compare pages:** the fast one shows what is not the limit
> - 📊 **`docker stats`:** low CPU everywhere = waiting, not computing
> - ✅ **Remember:** a load test points where to look, it does not explain why

---

## Step 7 — More workers: the same rate, a longer wait

![More workers on /documents: the same rate, a longer wait](../diagrams/loadtest-03-queue.svg)

The same page, `/documents`, with more and more workers (real runs):

| Workers | Requests per second | Time per request |
| --- | --- | --- |
| 1 | 47 | ≈ 21 ms |
| 4 | 48 | ≈ 83 ms |
| 10 | 47 | ≈ 210 ms |

The throughput does not move; the **queue** grows. Each worker always has exactly one request on its way, so with
10 workers, 10 requests wait at the same time, and each one waits about ten times longer. The rule behind the third
column holds for any queue (it is called **Little's law**):

```
requests waiting at the same time = requests per second × time per request
                10                =          47         ×      0.21 s
```

So the time per request is `workers ÷ requests per second`. The gateway confirms it: during the 10-worker run, its
status page showed an average answer time of **192 ms** for the lab.

This is what visitors feel when a site is overloaded: pages do not fail, they get slow. And it is why the autoscaler
adds copies **before** the queue becomes long.

> **Cheatsheet — step 7**
> - 🚶 **More workers past the limit:** same throughput, longer waits
> - 🧮 **Little's law:** waiting = rate × time · time per request = workers ÷ rate
> - ✅ **Remember:** overload shows as slowness first, errors later

---

## Step 8 — Errors in the tally

Every answer goes into the tally under its **status code**: `200` (OK), `404` (not found), `503` (no copy of the front
answers), and so on. When there is no answer at all, the worker counts the **name of the Python error** instead,
such as `ConnectionRefusedError` (nothing listens on port 443: is the gateway started?) or `RemoteDisconnected` (the
other side closed the connection without answering), then opens a new connection and goes on.

The script never stops because of errors: it counts them. That is what makes it useful for watching a failure. In
[the gateway guide](GATEWAY.md), stopping one front during a load test lost **6 of 966** requests before the gateway
learned to retry, and **0 of 1427** after.

It also means a mistake in your command can count millions of errors very quickly. If the rate looks absurd, read the
tally.

> **Cheatsheet — step 8**
> - 🧾 **Tally keys:** a status code, or the name of a Python error
> - 🔁 **After an error:** a new connection, the test goes on
> - ✅ **Remember:** absurd rate → read the tally

---

## Step 9 — Load test and autoscaler together

`loadtest.py` is the other half of the autoscaler demo: it creates the load that
[`autoscale.py`](AUTOSCALE.md) reacts to. Two windows:

```powershell
python autoscale.py --target 10 --interval 10 --cooldown 30
```

```powershell
python loadtest.py --workers 4 --seconds 50
```

The autoscaler reads the gateway's request counter, which counts **every** request, errors included. A load on
`/nope` would make it add copies for nothing but `404` answers. Load a real page.

> **Cheatsheet — step 9**
> - 🪟 **Window 1:** the autoscaler · **window 2:** the load test
> - ⚠️ **The autoscaler counts errors too:** load a real page
> - ✅ **Remember:** the full demo is in [the autoscaler guide](AUTOSCALE.md), Step 8

---

## Step 10 — Reading the code

The whole script is in `devops-lab/loadtest.py`. Its four parts:

**`instance_host(lab)`** finds the site's name in the lab's file:

```python
for line in path.read_text(encoding="utf-8").splitlines():
    if line.startswith("host:"):
        return line.split(":", 1)[1].split("#", 1)[0].strip()
```

**`GatewayConnection`** is an ordinary HTTPS connection with one change: it always connects to the gateway, and gives
the site's name for the encryption (Step 3):

```python
def connect(self):
    sock = socket.create_connection(("127.0.0.1", 443), timeout=self.timeout)
    self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
```

**`worker(…)`** is one pretend visitor:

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

`counts` is the tally, shared by every worker. The `lock` makes sure two workers never update it at the same moment.

**`main()`** starts the workers as **threads** (several pieces of the same program running side by side), then
prints a line every 10 seconds until they are done:

```python
while any(thread.is_alive() for thread in threads):
    time.sleep(10)
```

This loop is why the last line comes after the end of the test (Step 4).

> **Cheatsheet — step 10**
> - 🏷️ **instance_host():** the site's name · 🔌 **GatewayConnection:** 127.0.0.1:443 + the name
> - 🧍 **worker():** request, answer, tally, again · 🖨️ **main():** threads + a line every 10 s
> - ✅ **Remember:** a lock protects the shared tally

---

## Step 11 — Try it yourself

1. **The gentlest test.** `python loadtest.py --workers 1 --seconds 30`. Compute the time per request: 1 ÷ your rate.
2. **The front alone.** `python loadtest.py --workers 1 --seconds 30 --path /health`. How many times faster than
   `/documents`?
3. **The queue.** `python loadtest.py --workers 10 --seconds 30`. Did the rate change? Compute 10 ÷ rate: that is how
   long each request waited.
4. **Watch it live.** During a run, open http://localhost:8404 and find the line `lab-demo`: the counters of `front1`
   and `front2` grow at the same speed (the gateway gives one request to each, in turn).
5. **Watch the containers.** In a second window, during a run: `docker stats app-prod-demo-front-1
   app-prod-demo-back-1 applab-mysql` (Ctrl+C to stop). Which one is busy?

---

## Step 12 — Command cheat sheet

| I want to… | Command |
| --- | --- |
| A gentle test of the whole chain | `python loadtest.py --workers 1 --seconds 30` |
| The default test (20 workers, 90 s) | `python loadtest.py` |
| Test the front alone | `python loadtest.py --path /health` |
| Test another lab | `python loadtest.py --lab <lab>` (a folder under `repos/deploy/clients/`) |
| See all options | `python loadtest.py --help` |
| Watch the gateway during the test | http://localhost:8404 |
| Watch CPU use during the test | `docker stats` |
| Stop a test early | Ctrl+C |
| Make the autoscaler react | `python loadtest.py --workers 4 --seconds 50` next to `python autoscale.py --target 10` |

---

## Step 13 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Load test | Sending many requests on purpose to see how a system behaves | `loadtest.py` |
| Worker | One pretend visitor that sends requests without pause | `--workers` |
| Throughput | Requests answered per second | the rate in each line |
| Response time (latency) | How long one request takes | 1 ÷ rate × workers |
| Queue | Requests waiting their turn | grows with more workers |
| Little's law | waiting = rate × time per request | Step 7 |
| Bottleneck | The part that limits the whole chain | behind the front |
| SNI | The site's name, given inside the HTTPS handshake | `server_hostname=` |
| Status code | The number that says how a request went | `200`, `404`, `503` |
| Thread | One of several parts of a program running at the same time | one per worker |

---

## Step 14 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| Thousands of requests per second, all `404` | A page that does not exist | Check `--path`; read the tally |
| A huge rate of an error such as `InvalidURL` | The path was mangled before reaching Python (for example by Git Bash, which turns `/health` into a Windows path) | Run it in PowerShell |
| `ConnectionRefusedError` in the tally | The gateway is not running | `docker ps` must show `app-gateway` |
| `SSLCertVerificationError` / `CERTIFICATE_VERIFY_FAILED` | `secrets/gateway_ca.crt` is missing, or belongs to another lab | Use the lab's own `secrets/gateway_ca.crt` |
| `503` in the tally | No copy of the front answers | Status page http://localhost:8404; a deployment restarts the copies |
| The lab's visit counter jumped | The test loaded `/` | Use the default `--path /documents` |
| `FileNotFoundError: … clients\nope\instance.yml` | `--lab` names a lab that does not exist | Use a folder name under `repos/deploy/clients/` |
| More workers, same rate | The chain is at its limit: the queue grows instead | Expected (Step 7) |
| The average looks too low | It was divided by the time in `done` | Divide by `--seconds` |

---

## In a real project

Teams use dedicated load testers such as **k6**, **Locust**, **JMeter** or **Gatling**. They work like `loadtest.py`
(workers, a tally, a rate), and add what this script leaves out: a **ramp-up** that raises the load step by step,
**think time** between clicks so workers behave like people, scenarios that log in and fill forms, and response
times as **percentiles**: "95 % of requests answered within 300 ms" says more than an average, which hides the slow
ones. The load is sent from separate machines, so the tester itself is never the limit, and against a **staging**
copy such as `staging.example.com`, never against production without everyone's agreement. The lessons of this
guide stay true everywhere: read the tally before the rate, compare pages to find the limit, and remember that past
the limit, more load means longer waits, not more answers.
