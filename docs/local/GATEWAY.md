# The gateway: a guided tour

**English** · [中文](GATEWAY.zh.md) · Back to [the tutorial](TUTORIAL.md)

Every site of the lab, and the lab's server, is reached through **one door**: the container `app-gateway`, which
runs **HAProxy**. [Lesson 10 of the tutorial](TUTORIAL.md) shows it from the outside: open a page, read the status
page, stop a site. This guide opens it up: the configuration line by line, how a name leads to a site, how HTTPS and
its certificate work, how SSH passes through, and what the job `gateway:apply` does in its five steps. You need no
networking background.

| What | Where |
| --- | --- |
| The container | `app-gateway`, image `haproxy:3.0-alpine`, restarted with Docker |
| Its configuration and certificate | The Docker volume `app-gateway-conf` (`haproxy.cfg`, `site.pem`) |
| Its network, shared with the sites | `app-edge` |
| What writes the configuration | `repos/deploy/scripts/gateway-render.sh` |
| What applies it | `repos/deploy/scripts/gateway-apply.sh`, run by the job `gateway:apply` on every pipeline of `main` |
| The lab's certificate authority | `devops-lab/secrets/gateway_ca.crt` (and `.key`), CI/CD variables `GATEWAY_CA_CERT` / `GATEWAY_CA_KEY` |
| The status page | http://localhost:8404 |

![One gateway, four doors](../diagrams/gateway-01-routes.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, grey: the gateway, blue: a site,
green: a server or something trusted, red: a refusal). Each step ends with a **cheatsheet** box; Steps 12 and 13
gather everything.

---

## Step 1 — Why one door?

Without a gateway, each site would publish its own port on your PC: staging on 8081, the lab on 8082, the lab's
server on 2222, and so on. Every new site would mean a new port to remember, and every site would have to handle
HTTPS by itself.

With a gateway:

- **One entrance.** Only the gateway publishes ports for the sites. The sites and the lab's server publish
  **none**: they are on private Docker networks, out of reach from your PC except through the gateway.
- **Names instead of ports.** `https://staging.localhost` and `https://demo.localhost` both use port 443; the
  **name** you typed decides where the request goes.
- **HTTPS in one place.** Only the gateway holds the certificate and its key. The sites behind it speak plain HTTP on
  the private network.
- **One place to look.** Every request passes the gateway, so its log and its status page show the whole lab.

A program that receives requests and passes them on to the right server is called a **reverse proxy**. HAProxy is a
common one; real projects often run it on their firewall.

> **Cheatsheet — step 1**
> - 🚪 **One door:** only `app-gateway` publishes ports; the sites publish none
> - 🏷️ **By name:** the host name you type chooses the site
> - 🔐 **HTTPS:** ends at the gateway, which alone holds the certificate
> - ✅ **Remember:** the gateway is a reverse proxy: it receives, then passes on

---

## Step 2 — The four doors

The gateway publishes four ports, all on `127.0.0.1` (your PC only):

| Port | Name in the configuration | What it does |
| --- | --- | --- |
| 80 | `frontend http` | Answers every request with a redirect to the same address over HTTPS (`301`) |
| 443 | `frontend https` | Ends HTTPS, reads the host name, passes the request to the matching site |
| 2222 | `listen ssh-demo` | Passes raw TCP to the SSH server of the lab's VM, `app-demo-vm:22` |
| 8404 | `frontend stats` | The status page, read-only |

The real answers, asked from a container on the gateway's network:

```
https://staging.localhost/versions → {"front":"sha-ce78123c","back":"sha-d07c2d11","database":"ok","environment":"staging"}
https://localhost/                 → 404 "No site is published under this name."
http://staging.localhost/          → 301 https://staging.localhost/
```

> **Cheatsheet — step 2**
> - 🌐 **80** → redirect · **443** → the sites · **2222** → the lab's SSH · **8404** → status
> - ✅ **Remember:** every port listens on `127.0.0.1`: nobody else on your network can reach the lab

---

## Step 3 — Reading `haproxy.cfg`

The gateway's whole configuration is about 90 lines, written by `gateway-render.sh`. Print it yourself from
`repos/deploy`, in Git Bash: `sh scripts/gateway-render.sh` ([Writing the gateway's configuration](GATEWAY-RENDER.md)
explains the script itself). An HAProxy file is made of **sections**: a keyword at the start of a line, then
indented settings.

### `global` and `defaults`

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

- `log stdout`: every request is written to the container's output, so `docker logs app-gateway` shows it.
- The three timeouts: 2 seconds to connect to a site, 60 seconds of silence on either side before the connection is
  closed. A site that hangs cannot hold a visitor forever, and a copy that has just stopped is given up quickly.
- `default-server inter 1s fall 2 rise 2`: every server (every copy of a site) is checked **every second**; it counts
  as down after **2** failed checks, and up again after 2 good ones.
- `option redispatch` + `retries 2`: a request whose connection to a copy fails is sent to **another** copy
  instead, up to twice.

### `resolvers docker`: finding the sites by name

```
resolvers docker
    nameserver dns 127.0.0.11:53
    hold valid 5s
```

The sites are other containers. Their **address** changes every time a deployment recreates them; their **name**
does not. `127.0.0.11` is Docker's own name server inside a network. With this section, HAProxy asks it again and
again (`hold valid 5s`): a recreated container is found within seconds, with no change to the gateway.

### The two web doors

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

- A **frontend** is a door that receives. `bind :80` = listen on port 80.
- Port 80 only redirects (`301` = "moved for good"): the browser comes back on HTTPS.
- `bind :443 ssl crt …/site.pem`: on port 443, speak TLS with the certificate and key stored in `site.pem`. That is
  where HTTPS **ends**. `alpn h2,http/1.1` allows HTTP/2, which browsers prefer.
- `option forwardfor` and `X-Forwarded-Proto https` tell the site who asked and that it was over HTTPS, since the
  site itself only sees plain HTTP coming from the gateway.
- `use_backend staging if { req.hdr(host),host_only -i staging.localhost }`: read the request's `Host` header (the
  name the visitor typed), drop the port if any (`host_only`), compare without case (`-i`). If it is
  `staging.localhost`, send the request to the backend `staging`.
- `default_backend no-site`: any other name goes to `no-site`.

### The backends: where requests go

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

`backend lab-demo` is the same, with `app-prod-demo-front:3000`.

- A **backend** is where a request is sent. `no-site` sends nowhere: it answers `404` itself, so nothing is served
  by accident.
- `server-template front 8 app-staging-front:3000`: up to **8 servers**, `front1` … `front8`, filled with every copy
  of the staging front that Docker's DNS returns for the name `app-staging-front` on `app-edge`, port 3000. A site
  can run several copies of its front, and the gateway follows without a new line. A slot with no copy behind it
  shows `MAINT (resolution)` on the status page.
- `balance roundrobin`: requests are spread over the copies in turn.
- `check`: the gateway knocks on each copy every second. A copy that does not answer gets no request; a site with
  no copy that answers gets a quick `503` instead of a hang.
- `retry-on conn-failure empty-response`: when a copy refuses the connection or closes it without answering, the
  gateway tries another copy. `http-request disable-l7-retry unless METH_GET` keeps that second try to `GET` and
  `HEAD`, which are safe to send twice: a form (`POST`) is never sent twice.
- `init-addr none`: start even when the site does not exist yet, which is the case the very first time.

**What these rules changed, measured.** One copy of the lab's front was stopped while a load test ran. Before the
rules: 6 failed requests out of 966, and a dip of about 10 seconds. After them: 0 failed out of 1427, and no dip.
[The scaling guide](SCALING.md) runs the copies and the load test.

### SSH, and the status page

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

- `listen` is a frontend and a backend in one block. `mode tcp`: HAProxy does not read what passes; it carries the
  bytes from port 2222 to the VM's port 22 (Step 8).
- The timeouts are one hour: an Ansible task can keep its SSH connection silent for a long time.
- `stats`: the status page on port 8404, refreshed every 5 seconds.

> **Cheatsheet — step 3**
> - 📄 **Sections:** `global`, `defaults`, `resolvers`, `frontend` (receives), `backend` (sends to), `listen` (both)
> - 🏷️ **Routing:** `use_backend <site> if { req.hdr(host),host_only -i <name> }`
> - 🧩 **server-template front 8:** up to 8 copies per site, spread in turn (`roundrobin`)
> - 🩺 **check** every second: a copy that does not answer gets no request; a failed `GET` is retried on another copy
> - ✅ **Remember:** never edit this file on the gateway; the next pipeline overwrites it

---

## Step 4 — How a name leads to the gateway

1. **The name becomes an address.** Every name that ends in `.localhost` means "this PC" (`127.0.0.1`) to a
   browser. So `staging.localhost` and `demo.localhost` need no DNS record.
2. **The address leads to the gateway.** Port 443 of `127.0.0.1` is published by `app-gateway`.
3. **TLS checks the name.** Before any page, the browser and the gateway agree on encryption. The browser sends the
   name it wants (this is called **SNI**), and checks that the certificate is valid for that name (Step 5).
4. **The name picks the site.** Once TLS is set up, the request carries the name again, in its `Host` header, and
   `use_backend` picks the site.

Programs that are not browsers do not know about `.localhost`, so the jobs of the pipeline say where the gateway is:
`curl --resolve staging.localhost:443:127.0.0.1` in `scripts/lib.sh`, and a line `127.0.0.1 demo.localhost` added to
`/etc/hosts` before the lab's final check. In a real project, a DNS record does that.

> **Cheatsheet — step 4**
> - 🧭 **.localhost** → `127.0.0.1` in a browser, no DNS needed
> - 🔎 **SNI** (in TLS) and **Host** (in HTTP) both carry the name you typed
> - ✅ **Remember:** outside a browser, tell the program where the name lives (`--resolve`, `/etc/hosts`)

---

## Step 5 — HTTPS and the certificate

![HTTPS in the lab: who signs, who checks](../diagrams/gateway-03-certificate.svg)

A browser trusts an HTTPS site when its **certificate** is signed by an **authority** the browser already trusts.
Public sites use public authorities. The lab cannot (`.localhost` names belong to nobody), so it has **its own
authority**, made for this lab only:

| | The lab's authority | The site certificate |
| --- | --- | --- |
| Name | `CN=App Lab local CA` | `CN=staging.localhost` |
| Valid for | 10 years (until 2036) | 1 year, renewed by the job when less than 30 days are left |
| Names it covers | (signs others) | `staging.localhost`, `demo.localhost`, `localhost`, `127.0.0.1` |
| Its public part | `secrets/gateway_ca.crt` | inside `site.pem` on the gateway |
| Its private key | `secrets/gateway_ca.key` and the protected CI/CD variable `GATEWAY_CA_KEY` | made by the job, kept **only** on the gateway |

Read the real certificate from a container on the gateway's network:

```
subject=CN=staging.localhost
issuer=CN=App Lab local CA
notAfter=Nov 30 15:34:32 2027 GMT
X509v3 Subject Alternative Name:
    DNS:staging.localhost, DNS:demo.localhost, DNS:localhost, IP Address:127.0.0.1
```

**Why the browser warns.** Your browser does not know "App Lab local CA", so it shows a warning the first time;
**Advanced › Continue** goes on. To trust the lab's authority for your Windows account (Chrome and Edge), once:

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

Undo it with `certutil -delstore -user Root "App Lab local CA"`. Nothing in the lab requires it.

**Why an unknown name fails before the 404.** The certificate lists four names only. For any other name, for
example `nothing.localhost`, the TLS check fails **before** the gateway can answer, and `curl` stops with exit code
60. `https://localhost/` is in the list, which is why it reaches the gateway's own `404`.

> **Cheatsheet — step 5**
> - 🏛️ **Authority:** `App Lab local CA`, 10 years; its key only signs, in `gateway:apply`
> - 📜 **Site certificate:** 4 names, 1 year, renewed automatically below 30 days
> - ⚠️ **Browser warning:** expected; `certutil -addstore -user Root secrets\gateway_ca.crt` removes it
> - ✅ **Remember:** a name missing from the certificate fails at TLS, before any routing

---

## Step 6 — `gateway:apply` in five steps

![gateway:apply in five steps](../diagrams/gateway-02-apply.svg)

The job runs `scripts/gateway-apply.sh` on every pipeline of `main`, before staging is deployed
([Bringing the gateway up to date](GATEWAY-APPLY.md) follows it with real logs). It describes a
**result**, not a list of actions, so a second run changes nothing:

1. **network**: create `app-edge` if it is missing.
2. **certificate**: make a new one only if there is none, the list of names changed, it was signed by another
   authority, or it expires in less than 30 days. Otherwise `certificate: kept`.
3. **configuration**: write the file with `gateway-render.sh`, then let HAProxy **check** it without starting
   (`haproxy -c`). A file HAProxy refuses never replaces the current one, and the job fails with
   `HAProxy refuses this configuration: the gateway keeps the one it has.` An identical file gives
   `configuration: unchanged`.
4. **container**: if it runs with the same image and the same ports, **reload** it (`docker kill -s HUP`): HAProxy
   reads the new file without cutting the connections already open, such as an SSH session of a deployment. If the
   ports changed (a new lab, another `ssh_port`), **recreate** it: the ports a container publishes are fixed when it
   is created. The ports in use are kept in a label of the container, `app.gateway.ports`.
5. **check**: ask `https://127.0.0.1/` (must be the gateway's `404`, with a valid certificate), ask
   `http://staging.localhost/` (must be a `301` to HTTPS), and ask every host name (must be routed: `200`, or `503`
   when its site is not deployed yet).

The job uses `resource_group: gateway` ([the pipeline guide](GITLAB-CI.md), Step 5.6): two pipelines never change the
gateway at the same moment.

> **Cheatsheet — step 6**
> - 🪜 **5 steps:** network → certificate → configuration (checked) → container (reload or recreate) → check
> - 🛡️ **Refused file:** the gateway keeps its current configuration
> - 🔄 **Reload:** open connections survive; **recreate:** only when the ports change
> - ✅ **Remember:** "Nothing changed." is the normal end of a run

---

## Step 7 — Where the configuration comes from

`gateway-render.sh` reads only two things:

- `STAGING_HOST` in the deploy repo's `.gitlab-ci.yml` (`staging.localhost`): one route to `app-staging-front`.
- For each `clients/<lab>/instance.yml`: its `host` gives a web route to `app-prod-<lab>-front`, and its `ssh_port`
  gives an SSH route to `app-<lab>-vm`.

Every web route gets the same 8 slots (`server-template front 8`, `GATEWAY_SLOTS=8` in `scripts/lib.sh`), whatever
the number of copies: the copies are found by name while the gateway runs, so starting or stopping a copy never
changes the configuration. That is also why `validate` refuses `max_replicas` above 8.

So **adding a lab adds its two routes by itself**, and the certificate gets its new name at the same time. Nobody
writes a line of HAProxy for it.

`validate` checks the rendered file with HAProxy before anything reaches the gateway, and refuses two labs with the
same host or the same port ([the deploy repo guide](DEPLOY.md), Step 3).

> **Cheatsheet — step 7**
> - 🧾 **Inputs:** `STAGING_HOST` + every `instance.yml` (`host`, `ssh_port`)
> - ➕ **New lab:** new web route, new SSH port, new name in the certificate, all from one file
> - ✅ **Remember:** to change a route, change `instance.yml`, not the gateway

---

## Step 8 — SSH through the gateway

The lab's VM publishes no port. To reach its SSH server, you and the pipeline connect to port **2222 of the
gateway**, which carries the bytes to `app-demo-vm:22`:

```powershell
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1
```

- `mode tcp`: the gateway cannot read an SSH session; it only forwards it. The login still happens between your
  key and the server.
- Ansible uses the same door: the inventory written by `prod-chaine.sh` says `ansible_host=127.0.0.1
  ansible_port=2222`.
- When the VM is recreated, its **host key** changes and `ssh` warns you. Forget the old key with
  `ssh-keygen -R "[127.0.0.1]:2222"`.

> **Cheatsheet — step 8**
> - 🔑 **SSH:** `127.0.0.1:2222` → gateway → `app-demo-vm:22`
> - 📦 **mode tcp:** bytes only; the gateway cannot read the session
> - ✅ **Remember:** one gateway port per lab VM (`ssh_port` in `instance.yml`)

---

## Step 9 — Watching the gateway

### The status page

Open http://localhost:8404. Each block is a frontend or a backend; each line of a backend is a server. Green means
`UP`. The same page as a table: `http://localhost:8404/;csv`. Real state, with one copy of staging's front and two
of the lab's:

```
staging,front1,UP
staging,front2,MAINT (resolution)
…                                     (front3 to front8: the same)
lab-demo,front1,UP
lab-demo,front2,UP
lab-demo,front3,MAINT (resolution)
…                                     (front4 to front8: the same)
ssh-demo,vm,no check
```

`MAINT (resolution)` is an empty slot: no copy behind it, nothing wrong. `no check` for SSH is expected: the TCP
route has no health check.

### The log

`docker logs --tail 20 app-gateway` prints one line per request. A real one:

```
172.27.0.1:43698 [01/Dec/2026:09:45:37.940] https~ staging/front1 0/0/0/17/17 303 157 … "POST https://staging.localhost/documents HTTP/2.0"
```

| Part | Meaning |
| --- | --- |
| `172.27.0.1:43698` | Who asked: the address Docker gives to connections coming from your PC |
| `[01/Dec/2026:09:45:37.940]` | When |
| `https~` | The frontend; `~` means the connection was HTTPS |
| `staging/front1` | The backend and server chosen: the first copy of staging's front |
| `0/0/0/17/17` | Times in milliseconds; the last one is the total: 17 ms |
| `303` | The status answered (here: a redirect after a form) |
| `157` | Bytes sent back |
| `"POST … HTTP/2.0"` | The request itself |

> **Cheatsheet — step 9**
> - 📊 **Status:** http://localhost:8404 (green = up), `/;csv` for a table
> - 📜 **Log:** `docker logs --tail 20 app-gateway`: who, when, which site, how long, which status
> - ✅ **Remember:** `~` after the frontend name = HTTPS

---

## Step 10 — Everyday tasks

- **Publish a new lab:** add its `instance.yml` with a new `host` and `ssh_port` (see [the deploy repo guide](DEPLOY.md),
  Step 8). The gateway follows on the next pipeline of `main`.
- **Change a lab's SSH port:** change `ssh_port`, push on `main`. The gateway is recreated (a second without SSH);
  the VM itself is not touched.
- **Find why a site answers 503:** look at the status page. If none of the site's lines is green, all its copies are
  stopped or do not answer: `docker ps` and the site's own log.
- **Run more copies of a lab's front:** set `replicas` in its `instance.yml`; nothing to change on the gateway, which
  finds the new copies by itself ([the scaling guide](SCALING.md)).
- **Renew the certificate:** nothing to do. `gateway:apply` renews it when less than 30 days are left.
- **Change how HAProxy behaves** (a timeout, a header): change `scripts/gateway-render.sh`, push on `main`.
  `validate` checks it, then `gateway:apply` applies it.

> **Cheatsheet — step 10**
> - ➕ **New lab** / 🔌 **new port:** `instance.yml` → push on main
> - 🩺 **503:** status page, then `docker ps`
> - ✅ **Remember:** every change goes through the repo and `validate`

---

## Step 11 — Try it yourself

Run these in PowerShell, in `devops-lab`.

1. **Watch a site go down.** Keep http://localhost:8404 open, run `docker stop app-staging-front-1`, and watch the
   line `staging` `front1` stop being green within seconds. https://staging.localhost answers `503`; https://demo.localhost still
   works. Then `docker start app-staging-front-1`. Now do the same with one of the lab's two copies,
   `docker stop app-prod-demo-front-1`: only one line of `lab-demo` stops being green, and https://demo.localhost keeps
   answering through the other copy. Then `docker start app-prod-demo-front-1`.
2. **Read the log** of what you just did: `docker logs --tail 20 app-gateway`.
3. **Ask the gateway like the pipeline does**, from a container on its network, checking the certificate against
   the lab's authority:
   ```powershell
   docker run --rm --network app-edge -v "${PWD}/secrets/gateway_ca.crt:/ca.crt:ro" alpine:3.20 sh -c "apk add -q --no-cache curl >/dev/null && curl -s --cacert /ca.crt --connect-to staging.localhost:443:app-gateway:443 https://staging.localhost/versions"
   ```
   It prints staging's versions. Replace both `staging.localhost` with `nothing.localhost` and see `curl` fail at
   TLS (no output, exit code 60): the name is not in the certificate.
4. **Read the certificate:**
   ```powershell
   docker run --rm --network app-edge alpine:3.20 sh -c "apk add -q --no-cache openssl >/dev/null && echo | openssl s_client -connect app-gateway:443 -servername demo.localhost 2>/dev/null | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName"
   ```
5. **Print the configuration the repo describes**, in Git Bash, from `repos/deploy`: `sh scripts/gateway-render.sh`.
   Find the two `use_backend` lines, the two `server-template front 8` lines and the `listen ssh-demo` block.
6. **Go through the SSH door:** `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1 hostname` prints `app-demo`.

---

## Step 12 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Reverse proxy | A program that receives requests and passes them to the right server | HAProxy in `app-gateway` |
| Frontend / backend | A door that receives / where requests are sent | `frontend https` / `backend staging` |
| Route | A rule "this name goes to that site" | `use_backend … if { … }` |
| Host header | The name the visitor typed, sent with each request | `staging.localhost` |
| SNI | The same name, sent at the start of TLS | `-servername` in `openssl s_client` |
| TLS / HTTPS | Encryption of the connection / HTTP over it | port 443 |
| Certificate | Proof that a key belongs to a name, signed by an authority | `site.pem` |
| Certificate authority | Who signs certificates; trusted by browsers | `App Lab local CA` |
| Health check | Knocking on a site regularly to know if it answers | `check`, every second (`inter 1s`) |
| Server template | One line that stands for several servers, filled with what the DNS returns | `server-template front 8` |
| Retry / redispatch | Sending a failed request again, to another copy | `retry-on`, `option redispatch`, `retries 2` |
| Reload | Read a new configuration without dropping open connections | `docker kill -s HUP app-gateway` |
| TCP passthrough | Carrying bytes without reading them | `listen ssh-demo` |

---

## Step 13 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The browser warns about the certificate | It does not know the lab's authority | **Advanced › Continue**, or trust it once (Step 5) |
| `No site is published under this name.` | A typo in the name, or a name no lab uses | Check `host` in `clients/<lab>/instance.yml` |
| `503 Service Unavailable` | Every copy of the site behind the route is down | Status page, then `docker ps`; start the site's container |
| The status page shows `MAINT (resolution)` lines | Empty slots: the site runs fewer copies than 8 | Nothing: this is normal |
| `curl` exits with code 60 | The name is not in the certificate, or the CA file is not given | Use a known name, and `--cacert` with the lab's authority |
| Windows `curl` refuses `--cacert` | Windows' own `curl` cannot use that file | Run `curl` in a Linux container (Step 11, exercise 3) |
| `gateway:apply`: `port is already allocated` | Another program on your PC uses 80, 443, 8404 or the SSH port | Stop that program, or choose another `ssh_port` |
| `ssh`: `REMOTE HOST IDENTIFICATION HAS CHANGED` | The VM was recreated, with a new host key | `ssh-keygen -R "[127.0.0.1]:2222"` |
| `Docker network app-edge missing` in `deploy:staging` | The gateway was never applied | Let `gateway:apply` run (every pipeline of `main`) |
| A change made inside the gateway disappeared | The next pipeline rewrote the file | Change `gateway-render.sh` instead |

---

## In a real project

The door is usually a firewall in front of the servers, often with HAProxy on it. The names are real DNS records,
for example `https://demo.example.com`, and the certificates come from a public authority, renewed automatically.
The ideas of this lab carry over unchanged: one entrance, servers that publish nothing themselves, HTTPS ended in
one place that alone holds the keys, health checks that answer `503` instead of hanging, and a configuration written
from the repo and checked before it is applied, rather than typed into a web interface.
