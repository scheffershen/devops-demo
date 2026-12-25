# Scaling the lab: several copies, and an autoscaler

**English** · [中文](SCALING.zh.md) · Back to [the tutorial](TUTORIAL.md)

When a site gets more visitors than one copy of its program can serve, you can run **several copies** side by side
and spread the visitors over them. When the load changes during the day, a program can add and remove copies by
itself: an **autoscaler**. The lab `demo` does both. This guide shows how, with the real numbers of a run, and lets
you repeat it. You need no background in scaling.

| What | Where |
| --- | --- |
| How many copies a deployment starts, and the most allowed | `replicas: 2` and `max_replicas: 4` in `repos/deploy/clients/demo/instance.yml` |
| The copies themselves | `deploy: replicas:` in `repos/deploy/compose/prod/compose.yml` |
| Who spreads visitors over the fronts | The gateway: `server-template` in `scripts/gateway-render.sh` |
| Who spreads the fronts' calls over the backs | Docker's DNS: the name `back` leads to every back |
| The one database of the lab | `app_demo` on the shared MySQL `applab-mysql` |
| The autoscaler | `devops-lab/autoscale.py` |
| A load to test it with | `devops-lab/loadtest.py` |

![Several copies, and who spreads the work](../diagrams/scaling-01-copies.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: visitors, grey: the gateway, blue:
the copies, dashed: a copy added under load, purple: the autoscaler, green: data). Each step ends with a
**cheatsheet** box; Steps 10 and 11 gather everything.

---

## Step 1 — More copies, or a bigger machine?

There are two ways to serve more visitors:

| | Bigger machine (vertical) | More copies (horizontal) |
| --- | --- | --- |
| What you do | More CPU and memory for the one copy | Run 2, 3, 10 copies side by side |
| Limit | The biggest machine you can get | Almost none, if the program allows it |
| A copy fails | The site is down | The other copies keep serving |
| Needs | Nothing special | A **load balancer** in front, and a program that keeps nothing in its own memory |

The last line is the key. The lab's front and back keep **nothing** inside their container: the front has no data at
all, and the back keeps its rows in MySQL and its files in S3. Any copy can answer any request, so they can be
multiplied freely. Such programs are called **stateless**.

A database is the opposite: it **is** the state. Two MySQL copies accepting writes on their own would soon disagree.
So the lab keeps **one** database server, `applab-mysql`, shared by every environment with one database and one user
each (`app_dev`, `app_staging`, `app_demo`). Growing a database is a different job: a bigger server first, then read
replicas, a cluster or a managed service, planned ahead and never started per request.

> **Cheatsheet — step 1**
> - ↕️ **Vertical:** a bigger machine · ↔️ **horizontal:** more copies
> - 🧳 **Stateless:** keeps nothing in the container → can be copied (front, back)
> - 🗄️ **The database:** one server, scaled by other means, never per request
> - ✅ **Remember:** copies need a load balancer in front of them

---

## Step 2 — Running several copies

Three files work together:

1. **`clients/demo/instance.yml`** says how many:
   ```yaml
   replicas: 2
   max_replicas: 4
   ```
   `replicas` is what a deployment starts; `max_replicas` is the ceiling for the autoscaler. Both are optional (1
   and 1). `validate` refuses anything outside `1 <= replicas <= max_replicas <= 8`.
2. **`ansible/templates/env.j2`** writes them into the lab's `/opt/app/.env` as `FRONT_REPLICAS` and `BACK_REPLICAS`.
3. **`compose/prod/compose.yml`** uses them:
   ```yaml
   back:
     deploy:
       replicas: ${BACK_REPLICAS:-1}
   front:
     deploy:
       replicas: ${FRONT_REPLICAS:-1}
   ```

Docker Compose then starts `app-prod-demo-front-1`, `-front-2`, `-back-1` and `-back-2`. Every copy of the front
carries the same name on the gateway's network (`app-prod-demo-front`), and every copy of the back the same name on
the lab's network (`back`). That shared name is what makes spreading possible.

> **Cheatsheet — step 2**
> - 🔢 **instance.yml:** `replicas` (started) and `max_replicas` (ceiling), at most 8
> - 🧾 **env.j2 → .env:** `FRONT_REPLICAS`, `BACK_REPLICAS`
> - 🐳 **compose:** `deploy: replicas:`; copies share one name on their network
> - ✅ **Remember:** the next deployment sets the count back to `replicas`

---

## Step 3 — The gateway spreads visitors over the fronts

The lab's route in the gateway's configuration:

```
backend lab-demo
    mode http
    balance roundrobin
    retry-on conn-failure empty-response
    http-request disable-l7-retry unless METH_GET
    server-template front 8 app-prod-demo-front:3000 check resolvers docker init-addr none
```

- `server-template front 8 …` prepares **8 server slots**, `front1` to `front8`. HAProxy asks Docker's DNS for
  `app-prod-demo-front` again and again, and fills one slot per address it gets back. A new copy fills a slot within
  seconds; a removed one empties it.
- `balance roundrobin`: each new request goes to the next copy in turn.
- On the status page (http://localhost:8404) the lab shows `front1` and `front2` **UP**, and the six empty slots as
  `MAINT (resolution)`: nothing is wrong with them, they wait for a copy.

In the demo run below, the gateway's counters read **1334** requests for `front1`, **1333** for `front2`, and **570**
for `front3` while it existed: an even spread.

> **Cheatsheet — step 3**
> - 🎰 **server-template:** 8 slots filled from Docker's DNS
> - 🔁 **roundrobin:** one request each, in turn
> - 🟦 **MAINT (resolution):** an empty slot, not a fault
> - ✅ **Remember:** no change to the gateway when copies come and go

---

## Step 4 — The fronts spread their calls over the backs

The fronts call the backs at `http://back/api/v1/`. On the lab's network, Docker's DNS answers the name `back` with
the address of **every** back, in a changing order, so new connections land on different backs.

It is a rougher spread than the gateway's: a front keeps a connection open and reuses it, so one front tends to stay
with one back for a while. Under the load test, the two backs used about **3 %** and **6 %** of a CPU: both work,
unevenly. Real projects put a second load balancer between the tiers when an even spread matters. For this lab, the
DNS is enough.

> **Cheatsheet — step 4**
> - 🧭 **The name `back`:** every back's address, from Docker's DNS
> - ⚖️ **Spread:** rough (connections are reused), but every back works
> - ✅ **Remember:** an even spread between tiers needs its own load balancer

---

## Step 5 — When a copy disappears

A copy can vanish at any moment: the autoscaler removes it, it crashes, someone stops it. The visitors should not
notice. The test: stop one front in the middle of a load, and count the failed requests.

| | Gateway rules | Failed requests | Dip |
| --- | --- | --- | --- |
| Before | checks every 2 s, down after 3 failures; connect timeout 5 s | **6** of 966 | 10 seconds at about 5 requests/s |
| After | checks every 1 s, down after 2; connect timeout 2 s; retries | **0** of 1427 | none |

The rules that made the difference, in the gateway's `defaults` and each web route:

```
timeout connect 2s
default-server inter 1s fall 2 rise 2
option redispatch
retries 2
retry-on conn-failure empty-response
http-request disable-l7-retry unless METH_GET
```

- `inter 1s fall 2 rise 2`: knock on each copy every second; 2 failures = down, 2 successes = up again.
- `option redispatch` and `retries 2`: a request whose connection fails goes to **another** copy.
- `retry-on … empty-response` with `disable-l7-retry unless METH_GET`: a copy that closes without answering also gets
  the request sent elsewhere, but only for `GET` (and `HEAD`). A form (`POST`) is never sent twice: that would
  upload a document twice.

> **Cheatsheet — step 5**
> - 🩺 **Detect fast:** a check each second, down after 2 failures
> - 🔀 **Retry elsewhere:** failed connections always; empty answers for GET only
> - ✅ **Remember:** never retry a form: it would act twice

---

## Step 6 — The autoscaler: measure, decide, act

`devops-lab/autoscale.py` repeats three things every 10 seconds:

1. **Measure.** It reads the gateway's status page as a table (`http://127.0.0.1:8404/;csv`): the total number of
   requests the lab has received (`req_tot`) and how many fronts are `UP`. The difference with the previous reading,
   divided by the time, gives **requests per second**.
2. **Decide.** Copies wanted = requests per second ÷ `--target` (20 by default), rounded up, kept between `replicas`
   and `max_replicas`. Then:
   - more copies wanted → add them **at once**;
   - fewer wanted → wait until the load has stayed low for `--cooldown` seconds (60 by default), then remove **one**
     copy, and wait again. Short dips never create and kill copies every few seconds.
3. **Act.** Over SSH, through the gateway, as the user `deploy` (like Ansible):
   ```
   cd /opt/app && sudo -n docker compose up -d --no-recreate --scale front=N --scale back=N
   ```
   `--no-recreate` leaves the running copies alone: only the count changes. The gateway notices by itself (Step 3).

Fronts and backs are scaled together: simple, and right for this app, where each page asks the back. The guide
[The autoscaler](AUTOSCALE.md) explains it step by step, with more real runs.

| Option | Default | Meaning |
| --- | --- | --- |
| `--lab` | `demo` | Which lab (its `clients/<lab>/instance.yml`) |
| `--target` | `20` | Requests per second one copy should handle |
| `--interval` | `10` | Seconds between two measures |
| `--cooldown` | `60` | Seconds of low load before a copy is removed |
| `--once` | | One measure and the decision, without changing anything |

> **Cheatsheet — step 6**
> - 📏 **Measure:** `req_tot` and fronts UP, from the gateway
> - 🧮 **Decide:** ⌈rate ÷ target⌉ between replicas and max_replicas; up at once, down one by one after the cooldown
> - 🛠️ **Act:** SSH → `docker compose up -d --no-recreate --scale …`
> - ✅ **Remember:** `--once` shows the decision without acting

---

## Step 7 — The load: `loadtest.py`

`devops-lab/loadtest.py` starts `--workers` threads (20 by default) that send one request after another for
`--seconds` (90), and prints the rate every 10 seconds ([Load testing](LOADTEST.md) explains it step by step):

```powershell
python loadtest.py --workers 4 --seconds 60
```

```
4 workers on https://demo.localhost/documents for 60s
12:06:33    47.5 requests/s   (so far 200: 475)
12:06:43    47.1 requests/s   (so far 200: 946)
…
```

- It talks HTTPS to the gateway at `127.0.0.1:443` with the lab's name, and checks the certificate against the lab's
  own authority (`secrets/gateway_ca.crt`), as a browser that trusts it would.
- The default page, `/documents`, makes each front ask a back, which reads the database: the whole chain works. It
  **writes nothing**. The home page `/` would record one visit per request in the lab's database.
- Four workers give about **48 requests per second** on a PC: enough to make the autoscaler act with `--target 20`.

> **Cheatsheet — step 7**
> - 🏋️ **loadtest.py:** `--workers`, `--seconds`, `--path` (default `/documents`, read-only)
> - 🔐 **HTTPS:** to the gateway, certificate checked with the lab's authority
> - ✅ **Remember:** do not load `/`: it writes a visit per request

---

## Step 8 — The demo run, step by step

![The real demo run: load, scale up, calm down, scale down](../diagrams/scaling-02-demo-run.svg)

Open two PowerShell windows in `devops-lab`, and keep http://localhost:8404 open in the browser.

1. **Window 1, the autoscaler** (a short calm-down, so the demo takes three minutes):
   ```powershell
   python autoscale.py --interval 10 --cooldown 40
   ```
2. **Window 2, the load**, once the autoscaler has printed its first line:
   ```powershell
   python loadtest.py --workers 4 --seconds 60
   ```
3. **Watch.** The real run:
   ```
   lab demo: between 2 and 4 copies, 20 requests/s per copy, measure every 10s, remove a copy after 40s of low load
   12:06:21     0.0 requests/s  2 copies up  -> keep 2
   12:06:41    47.8 requests/s  2 copies up  -> scale up to 3
   12:07:17    47.9 requests/s  3 copies up  -> keep 3
   12:07:37     0.0 requests/s  3 copies up  -> low load for 10s of 40s: keep 3
   12:08:07     0.0 requests/s  3 copies up  -> scale down to 2
   12:08:18     0.0 requests/s  2 copies up  -> keep 2
   ```
   48 requests per second ÷ 20 = 2.4, rounded up to **3**. On the status page, `front3` turns green. When the load
   stops, the autoscaler waits 40 seconds, then goes back to **2**, the `replicas` of `instance.yml`.
4. **Check nobody noticed:** the load test ends with `done: 2783 requests`, every one answered `200`, while a copy
   was added and removed.
5. **Stop the autoscaler** with Ctrl+C: `stopped: the lab keeps the copies it has now`.

> **Cheatsheet — step 8**
> - 🪟 **Window 1:** `python autoscale.py --interval 10 --cooldown 40`
> - 🪟 **Window 2:** `python loadtest.py --workers 4 --seconds 60`
> - 👀 **Watch:** http://localhost:8404, `front3` comes and goes
> - ✅ **Remember:** every request answered while copies change

---

## Step 9 — Limits of this demo

This autoscaler teaches the idea; it is not built for a real production:

- **It runs on your PC.** Close the window and nothing scales. An orchestrator runs it as a service that restarts.
- **One lab, one rule.** It watches one number (requests per second). Real autoscalers also look at CPU, memory or
  response time, and can follow several services.
- **The next deployment resets it** to `replicas`: Ansible writes the count it knows.
- **Stopping gently.** A front receives `SIGTERM` and finishes its requests before stopping. The back runs on PHP's
  built-in web server, which stops at once; a real back runs behind a real web server that stops gently.
- **The database does not grow.** All copies share one MySQL (`--max-connections=300` in the lab). Under a bigger
  load, the database is usually the first limit, and it is a single point of failure.

> **Cheatsheet — step 9**
> - 🖥️ **Runs in your terminal**, one lab, one measure
> - 🔁 **Reset** by each deployment
> - 🗄️ **The database** is one server: the next limit
> - ✅ **Remember:** a real project leaves this to an orchestrator

---

## Step 10 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Copy (replica) | One running container of a program, among several | `app-prod-demo-front-2` |
| Horizontal / vertical scaling | More copies / a bigger machine | `replicas` |
| Stateless | Keeps nothing in its container, so any copy can answer | the front and the back |
| Load balancer | Spreads requests over copies | the gateway |
| Round robin | One request each, in turn | `balance roundrobin` |
| Health check | Asking each copy regularly if it answers | `check`, `inter 1s fall 2` |
| Autoscaler | A program that changes the number of copies from a measure | `autoscale.py` |
| Cooldown | How long the load must stay low before removing a copy | `--cooldown 60` |
| Load test | Sending many requests on purpose to see how a system behaves | `loadtest.py` |

---

## Step 11 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `autoscale.py`: `scaling failed: … Permission denied` | The SSH key or the gateway's SSH port does not answer | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` must print `app-demo` |
| `autoscale.py` always says `keep 2` under load | The load is below `--target` × copies | Lower `--target`, or add workers to the load test |
| A new copy never gets requests | More copies than the gateway's 8 slots | Keep `max_replicas` at 8 or below (`validate` checks it) |
| `loadtest.py`: `CERTIFICATE_VERIFY_FAILED` | `secrets/gateway_ca.crt` is missing or another authority | Use the lab's own `secrets/gateway_ca.crt` |
| The lab's visit counter jumps | The load test hit `/` | Use the default `--path /documents` |
| The count went back to 2 by itself | A deployment (`demo:lancer`) ran | Expected: it writes `replicas` from `instance.yml` |
| `503` for every request | No copy of the front answers | Status page, then `docker ps`; a deployment restarts the copies |

---

## On vSphere: the same copies, no autoscaler

[The lab's sites on vSphere](../cloud/CLOUD.md) give production a VM of its own, `prod`, behind a pfSense firewall
that runs HAProxy. The copies work as in this guide: `replicas` in `clients/demo/instance.yml` of `deploy-cloud`
says how many fronts and backs `demo:deployer` starts, the fronts reach the backs by the name `back`, and HAProxy
spreads the visitors over the fronts that pass their health check. Three things change:

| In the lab on your PC | On vSphere |
| --- | --- |
| The gateway knows 8 places per lab: `max_replicas` up to 8 | pfSense's backend `demo` knows 4 servers, the ports `3000` to `3003` of the VM: `validate` refuses more than 4 |
| `autoscale.py` adds and removes copies under load | **The number of copies per VM never changes by itself.** What can follow the load is the number of VMs: [Autoscaling on vSphere](../cloud/AUTOSCALE-VMS.md) (written, not yet run on a real vSphere) |
| Status page: http://localhost:8404 | pfSense, 📍 **Services › HAProxy › Stats** |

`autoscale.py` was not carried over: it reads the lab gateway's status page and reaches the VM through that
gateway's port `2222`, and neither exists there. To change the count, edit `replicas`, send it through a merge
request, then click ▸ `demo:lancer`. All the copies share the CPU and memory of the one VM `prod`, so Step 1's
choice still holds: real capacity there comes from more VMs, not more copies: by hand with
[Scaling on vSphere](../cloud/SCALE-VMS.md), then by a program with the guide named above. The whole picture is in
[Scaling](../cloud/CLOUD.md#scaling-who-decides-the-number-of-copies) of that guide.

> **Cheatsheet — on vSphere**
> - 🔢 **Same copies:** `replicas` in `instance.yml`, set by `demo:deployer`
> - 🧱 **Ceiling:** 4, the ports `3000` to `3003` pfSense knows
> - 🚫 **No autoscaler of copies:** change the count by hand, then ▸ `demo:lancer`; VMs can have one
> - ✅ **Remember:** copies share one VM; more power means more VMs

---

## In a real project

The same ideas, with sturdier tools. **Kubernetes** runs copies as *pods* behind a *Service*, and its
*HorizontalPodAutoscaler* adds or removes pods from CPU or request rates, with a minimum, a maximum and a
stabilisation window like `--cooldown`. **Cloud providers** offer the same for virtual machines (autoscaling groups
behind a load balancer) and for containers. The database grows apart: a bigger server, read replicas or a managed
cluster, for example at `db.example.com`, planned from measurements. Whatever the tools, the rules of this guide
remain: stateless copies, a load balancer with health checks, a minimum and a maximum, a calm-down before removing,
and never sending a form twice.
