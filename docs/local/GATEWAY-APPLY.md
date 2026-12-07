# Bringing the gateway up to date: `gateway-apply.sh` step by step

**English** · [中文](GATEWAY-APPLY.zh.md) · Back to [the tutorial](TUTORIAL.md)

The gateway is the only door of the lab: every site and every lab VM is reached through it. On every pipeline of the
deploy repo's `main`, the job `gateway:apply` runs `repos/deploy/scripts/gateway-apply.sh`, which makes the gateway
match the repo: its network, its HTTPS certificate, its configuration, its container. It does that in five steps,
and each step does **only what is missing**, so most runs end with `Nothing changed.` This guide walks through the
five steps with the real logs of three runs: one that changed nothing, one that reloaded the gateway, and one that
had to create it again. You need no shell background.

| Where | What you see |
| --- | --- |
| The deploy pipeline on `main` | The job `gateway:apply`, after `prepare` and before staging is deployed |
| `python status.py --log deploy gateway:apply` (in `devops-lab`) | The end of its log ([Watching the pipelines](STATUS.md)) |
| http://localhost:8404 | The gateway's status page, once it runs |

![gateway:apply: five steps, each one does only what is missing](../diagrams/gwa-01-five-steps.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (purple: the job's steps, green: nothing to do
or a running site, blue: something done, grey: questions and the current state). Each step ends with a
**cheatsheet** box; Step 13 gathers every command. The gateway's configuration itself is explained in
[the gateway guide](GATEWAY.md), and the script that writes it in
[Writing the gateway's configuration](GATEWAY-RENDER.md).

---

## Step 1 — Describe the result, not the actions

There are two ways to write a script that sets up a server:

| A list of actions | A description of the result |
| --- | --- |
| "Create the network. Make a certificate. Start the gateway." | "There must be a network, a valid certificate for these names, this configuration, and a gateway with these ports." |
| The second run fails: the network already exists | The second run finds everything in place and does nothing |
| A half-finished run leaves a mess | A half-finished run is completed by the next one |

`gateway-apply.sh` is written the second way. Each step **looks first**, then acts only if something is missing or
out of date. Running it again is always safe. Such a script is called **idempotent**: once or ten times, the result
is the same.

That is why the usual end of the log is:

```
Nothing changed.
Status page: http://localhost:8404
```

and when something was done, the last line names it, for example `Changed: configuration container`.

> **Cheatsheet — step 1**
> - 🎯 **Describe the result:** look first, act only when needed
> - 🔁 **Idempotent:** run it once or ten times, same result
> - ✅ **Remember:** `Nothing changed.` is the normal end

---

## Step 2 — Where it runs, and what it needs

The job, in `repos/deploy/.gitlab-ci.yml`:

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

- **Only on `main`** (`.on-main`): a branch or a merge request never touches the gateway.
- **`resource_group: gateway`**: if two pipelines of `main` run at the same moment, the second `gateway:apply` waits
  for the first. Two jobs editing the same gateway at once could mix their files.
- **`environment: gateway`**: GitLab lists the gateway in **Operate ▸ Environments**, with a link to its status page
  and the history of every run.
- **`curl` and `openssl`** are added to the job's image: `curl` for the checks of step 5, `openssl` for the
  certificate.

The script needs two CI/CD variables of type **File**, created by `bootstrap.py`: `GATEWAY_CA_KEY` and
`GATEWAY_CA_CERT`, the lab's certificate authority. They are **protected**: only pipelines of `main` receive them,
which is one more reason the job runs on `main` only. Its first lines make sure they are there:

```sh
: "${GATEWAY_CA_KEY:?File variable GATEWAY_CA_KEY missing}" "${GATEWAY_CA_CERT:?File variable GATEWAY_CA_CERT missing}"
```

`${NAME:?message}` stops the script with the message when the variable is empty; the `:` in front is a command that
does nothing else. Then a private work folder, deleted whatever happens:

```sh
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
```

`trap '…' EXIT` runs the command when the script ends, even after an error: the site's private key, made in this
folder, never stays on the runner.

> **Cheatsheet — step 2**
> - 🌿 **main only**, one at a time (`resource_group: gateway`)
> - 🧭 **Operate ▸ Environments ▸ gateway:** every run, and the status page
> - 🔐 **Needs:** the File variables `GATEWAY_CA_KEY` and `GATEWAY_CA_CERT`
> - ✅ **Remember:** the work folder is deleted at the end, even after an error

---

## Step 3 — Reaching the gateway's files: `vol`

The gateway keeps its files on a Docker **volume**, `app-gateway-conf`, mounted at `/usr/local/etc/haproxy`. The
job's container cannot open that volume directly: it talks to Docker, but the volume belongs to Docker, not to the
job. So every read or write goes through a tiny helper:

```sh
vol() { docker run --rm -i -u 0 -v "$GATEWAY_VOLUME:$GATEWAY_CONF" --entrypoint sh "$GATEWAY_IMAGE" -c "$1"; }
```

`vol "cat … "` starts a throw-away container of the gateway's own image with the volume mounted, runs one shell
command in it, and deletes it. With `-i`, whatever the job pipes in goes to that command: that is how files are
written onto the volume.

You can look at the volume the same way, read-only. In PowerShell:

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

| File | What it is | Written by |
| --- | --- | --- |
| `haproxy.cfg` | The configuration | Step 3/5 |
| `site.pem` | The certificate and its private key, readable by HAProxy's user only (`99`) | Step 2/5 |
| `site.sans` | The list of names the certificate was made for | Step 2/5 |

> **Cheatsheet — step 3**
> - 📦 **Volume:** `app-gateway-conf` → `/usr/local/etc/haproxy`
> - 🧰 **vol "…":** a throw-away container with the volume, one command
> - ✅ **Remember:** three files: `haproxy.cfg`, `site.pem`, `site.sans`

---

## Step 4 — What the repo asks for

Before the five steps, the script collects two lists from the repo:

```sh
hosts="$STAGING_HOST"
ports="80 443 $GATEWAY_STATS_PORT"
for lab in $(labs); do
  hosts="$hosts $(yaml_get "clients/$lab/instance.yml" host)"
  ports="$ports $(yaml_get "clients/$lab/instance.yml" ssh_port)"
done
```

In the lab today: hosts `staging.localhost demo.localhost`, ports `80 443 8404 2222`.

From the hosts it builds the list of names the certificate must cover, called **SANs** (Subject Alternative Names),
with `localhost` and `127.0.0.1` added for the checks made by address:

```
DNS:staging.localhost,DNS:demo.localhost,DNS:localhost,IP:127.0.0.1
```

These two lists are "what the repo asks for". Every step compares them with what the gateway has.

> **Cheatsheet — step 4**
> - 🏷️ **hosts:** STAGING_HOST + every lab's `host` → the certificate's names
> - 🔌 **ports:** 80, 443, 8404 + every lab's `ssh_port` → the container's ports
> - ✅ **Remember:** each step compares these with what exists

---

## Step 5 — 1/5 network

```
===== 1/5 network =====
network app-edge: already there
```

`docker network inspect app-edge` answers whether the network exists; if not, `docker network create app-edge`
makes it, and the log says `created`. The gateway and every site's front share this network, so the gateway can
reach them by name.

> **Cheatsheet — step 5**
> - 🌐 **app-edge:** inspect, create only if missing
> - ✅ **Remember:** the gateway and the fronts meet on this network

---

## Step 6 — 2/5 certificate

![Step 2: four questions decide if the certificate is renewed](../diagrams/gwa-02-certificate.svg)

One HTTPS certificate covers every site name. The script makes a new one only when one of four questions gets a
"no", and the log says which:

| Question | Log line when the answer is no |
| --- | --- |
| Is there a certificate on the volume? | `new certificate: there is none yet` |
| Is `site.sans` the same list of names as the repo asks for? | `new certificate: the list of host names changed` |
| Was it signed by this authority (`openssl verify`)? | `new certificate: the current one is not signed by this authority` |
| Is it valid for 30 more days (`openssl x509 -checkend 2592000`, in seconds)? | `new certificate: the current one expires in less than 30 days` |

Otherwise: `certificate: kept`. In every case, the log then shows the certificate in use (real output):

```
===== 2/5 certificate =====
certificate: kept
subject=CN=staging.localhost
issuer=CN=App Lab local CA
notAfter=Nov 30 15:34:32 2027 GMT
X509v3 Subject Alternative Name: 
    DNS:staging.localhost, DNS:demo.localhost, DNS:localhost, IP Address:127.0.0.1
```

`issuer` is the lab's authority, `notAfter` the end of validity (one year), and the last line the names it covers.

You can ask the two quickest questions yourself, read-only:

```powershell
docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "cat /usr/local/etc/haproxy/site.sans"
docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p' /usr/local/etc/haproxy/site.pem" | docker run --rm -i docker:29.9.3-cli sh -c "apk add --no-cache openssl >/dev/null; openssl x509 -noout -checkend 2592000"
```

```
DNS:staging.localhost,DNS:demo.localhost,DNS:localhost,IP:127.0.0.1
Certificate will not expire
```

**How a new certificate is made**, when needed:

1. A new **private key** for the site is made inside the job's work folder, with a **request** (CSR) naming
   `staging.localhost`.
2. The lab's authority (`GATEWAY_CA_KEY`, `GATEWAY_CA_CERT`) **signs** it for 365 days, with the SANs of Step 4.
3. `openssl verify` checks the result against the authority.
4. Certificate and key are written as one file, `site.pem`, readable only by HAProxy's user, and the list of names
   to `site.sans`.

The authority's own key only signs; it never goes to the gateway. And because the names come from the labs' files,
**adding a lab with a new host name renews the certificate by itself**. Changing a lab's SSH port does not: ports are
not in a certificate.

> **Cheatsheet — step 6**
> - ❓ **Four questions:** exists? same names? our authority? 30 more days?
> - 🆕 **New:** site key made in the job, signed by the lab's authority, `site.pem` + `site.sans`
> - ✅ **Remember:** a new host renews the certificate; a new port does not

---

## Step 7 — 3/5 configuration

The configuration is printed by `gateway-render.sh`, then goes through three gates:

```sh
sh scripts/gateway-render.sh > "$work/haproxy.cfg"
vol "cat > $GATEWAY_CONF/haproxy.cfg.new" < "$work/haproxy.cfg"
# HAProxy reads the new file without starting. If it refuses it, the gateway keeps its current configuration.
if ! docker run --rm -v "$GATEWAY_VOLUME:$GATEWAY_CONF:ro" "$GATEWAY_IMAGE" haproxy -c -f "$GATEWAY_CONF/haproxy.cfg.new"; then
```

1. The new file is written **next to** the current one, as `haproxy.cfg.new`.
2. HAProxy checks it (`haproxy -c`). If it refuses it, the `.new` file is deleted, the job fails with
   `HAProxy refuses this configuration: the gateway keeps the one it has.`, and the gateway goes on with its current
   file. A bad configuration never reaches the running gateway.
3. `cmp -s` compares the two files byte by byte. Identical: the `.new` file is deleted, `configuration: unchanged`.
   Different: it replaces the current one, `configuration: replaced`.

Real lines from two runs:

```
===== 3/5 configuration =====
configuration: unchanged
```

```
===== 3/5 configuration =====
configuration: replaced
```

The second one was the run after the gateway learned to retry a failed request on another copy (commit `c2db3c3`
of the deploy repo): the template changed, so the file changed.

> **Cheatsheet — step 7**
> - 📝 **Write beside:** `haproxy.cfg.new`
> - 🛡️ **haproxy -c:** refused → the current file stays, the job fails
> - ⚖️ **cmp:** same → unchanged · different → replaced
> - ✅ **Remember:** a refused file never reaches the running gateway

---

## Step 8 — 4/5 container: reload or create again

![Step 4: reload the gateway, or create it again](../diagrams/gwa-03-reload-or-recreate.svg)

The script reads three facts about the running gateway in one line:

```sh
state="$(docker inspect -f '{{.State.Running}}|{{.Config.Image}}|{{index .Config.Labels "app.gateway.ports"}}' "$GATEWAY_NAME" 2>/dev/null)" || state=missing
```

Is it running, with which image, and which ports does it publish. The ports are kept in a **label** of the container,
`app.gateway.ports`, written when it was created. You can read the same line:

```powershell
docker inspect -f '{{.State.Running}}|{{.Config.Image}}|{{index .Config.Labels "app.gateway.ports"}}' app-gateway
```

```
true|haproxy:3.0-alpine|80 443 8404 2222
```

Then it compares with what the repo asks for, `true|haproxy:3.0-alpine|<ports of Step 4>`:

- **The same, and steps 1–3 changed nothing:** `app-gateway: running, nothing to reload`.
- **The same, and something changed** (a new certificate or a new configuration): `docker kill -s HUP app-gateway`,
  then `app-gateway: reloaded`. `HUP` is a signal that asks HAProxy to read its files again. It is a **reload**, not
  a restart: connections already open, such as the SSH session of a deployment, are not cut.
- **Different** (missing, stopped, another image, other ports): the container is removed and created again, with
  `-p 127.0.0.1:<port>:<port>` for every port. Docker fixes a container's ports when it is created, so a new port
  needs a new container. The log says `replacing app-gateway (was: …)`, then `created, ports …`.

> **Cheatsheet — step 8**
> - 🔎 **State:** `running|image|ports label`
> - 🔄 **Same + changes:** reload with `HUP`, open connections kept
> - 🆕 **Different:** remove, `docker run` with every port on `127.0.0.1`
> - ✅ **Remember:** new ports always mean a new container

---

## Step 9 — 5/5 check: ask like a visitor

Last, the script asks the gateway the way a visitor would:

| Question | Expected | On failure |
| --- | --- | --- |
| `https://127.0.0.1/`, certificate checked with the lab's authority | `404`: no site has that name, so the gateway's own answer, over valid HTTPS | `the gateway does not answer over HTTPS after 30s`, with the gateway's last 20 log lines |
| `http://staging.localhost/` | `301` to `https://staging.localhost/` | `plain HTTP is not redirected to HTTPS (got: …)` |
| `https://<every host>/versions` | `200` (site up) or `503` (route exists, site not deployed yet) | `https://<host> : no route (status …)` |

It asks again for a while before giving up (15 times 2 seconds for the first, 10 times for each host): a gateway
that was just created or reloaded needs a moment. Real lines:

```
===== 5/5 check =====
HTTPS answers, certificate accepted with the lab's authority
plain HTTP is redirected to HTTPS
https://staging.localhost : routed, site up
https://demo.localhost : routed, site up
```

`503` is accepted on purpose: on the first pipeline of a new lab, the gateway is set up **before** the lab's site is
deployed, and the check only proves that the route exists.

> **Cheatsheet — step 9**
> - 🔐 **By address:** 404 over valid HTTPS
> - ↪️ **HTTP:** 301 to HTTPS
> - 🛣️ **Every host:** 200, or 503 for a site not deployed yet
> - ✅ **Remember:** the job is green only if the gateway answers like this

---

## Step 10 — Three real runs

GitLab keeps every job's log. Three runs of `gateway:apply` from the lab, side by side:

| Job | Why it ran | 1/5 | 2/5 | 3/5 | 4/5 | Last line |
| --- | --- | --- | --- | --- | --- | --- |
| 402 | A change of `validate.sh`, nothing about the gateway | already there | kept | unchanged | nothing to reload | `Nothing changed.` |
| 382 | The gateway's retry rules changed in `gateway-render.sh` | already there | kept | replaced | reloaded | `Changed: configuration` |
| 260 | A test: the demo lab's `ssh_port` set to `2223` | already there | kept | replaced | replaced, then created | `Changed: configuration container` |

The container part of job 260, real:

```
===== 4/5 container =====
replacing app-gateway (was: true|haproxy:3.0-alpine|80 443 8404 2222)
app-gateway: created, ports 80 443 8404 2223
```

The test was undone by the next commit, and the next run did the opposite: `was: …2223`, `created, ports
80 443 8404 2222`. Notice that both runs kept the certificate: a port is not a name.

> **Cheatsheet — step 10**
> - 😴 **Nothing new:** `Nothing changed.`
> - 📝 **Template changed:** `replaced` + `reloaded`
> - 🔌 **Port changed:** `replaced` + a new container, certificate kept
> - ✅ **Remember:** the last line says what the run did

---

## Step 11 — Reading the code

Three habits of the script are worth borrowing:

**One word per change.** A variable collects what was done, and the end prints it:

```sh
changed=""
```

```sh
  changed="$changed certificate"
```

```sh
if [ -n "$changed" ]; then echo "Changed:$changed"; else echo "Nothing changed."; fi
```

**A `case` on one line of facts.** Instead of three separate tests, the state is one string and the expected state
is one pattern:

```sh
case "$state" in
  "true|$GATEWAY_IMAGE|$ports")
```

**Ask again before failing.** The checks use `until … do … done` with a counter, so a gateway that needs two seconds
to start does not fail the job:

```sh
until code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 --cacert "$GATEWAY_CA_CERT" https://127.0.0.1/)" && [ "$code" = 404 ]; do
```

> **Cheatsheet — step 11**
> - 🧾 **changed:** one word per thing done
> - 🧩 **case:** one string of facts, one pattern
> - ⏳ **until:** ask again, then fail with a clear message
> - ✅ **Remember:** say what you did, and why you failed

---

## Step 12 — Try it yourself

All of these only read; nothing changes the gateway.

1. **Read the last run.** In `devops-lab`: `python status.py --log deploy gateway:apply 40`. Find the five titles and
   the last line.
2. **Open the environment.** In GitLab, open the deploy project, then **Operate ▸ Environments ▸ gateway**: every run
   of `gateway:apply` is listed.
3. **Look at the volume.** `docker run --rm -v app-gateway-conf:/c:ro alpine:3.20 ls -l /c`. Which file only HAProxy's
   user can read?
4. **Ask the certificate questions.** Run the two commands of Step 6. What would `site.sans` become with a lab named
   `acme` at `acme.localhost`?
5. **Read the container's facts.** Run the `docker inspect` command of Step 8. Which part would change if a lab got
   `ssh_port: 2223`, and what would the next run do?

To run the job again for real, use GitLab: open the last pipeline of `main` and retry `gateway:apply`. With nothing
new in the repo, it ends with `Nothing changed.`

---

## Step 13 — Command cheat sheet

| I want to… | Command |
| --- | --- |
| Read the last run's log | `python status.py --log deploy gateway:apply 40` (in `devops-lab`) |
| List the gateway's files | `docker run --rm -v app-gateway-conf:/c:ro alpine:3.20 ls -l /c` |
| See the certificate's names | `docker run --rm -v app-gateway-conf:/usr/local/etc/haproxy:ro --entrypoint sh haproxy:3.0-alpine -c "cat /usr/local/etc/haproxy/site.sans"` |
| See the running gateway's facts | `docker inspect -f '{{.State.Running}}\|{{.Config.Image}}\|{{index .Config.Labels "app.gateway.ports"}}' app-gateway` |
| See the configuration in use | `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` |
| See the gateway's own log | `docker logs --tail 20 app-gateway` |
| Open the status page | http://localhost:8404 |
| Run the job again | GitLab: last pipeline of `main` ▸ `gateway:apply` ▸ retry |

---

## Step 14 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Idempotent | Running it again gives the same result | `Nothing changed.` |
| Volume | Storage kept by Docker, outside any container | `app-gateway-conf` |
| Certificate authority | The key that signs certificates a browser should trust | `GATEWAY_CA_KEY`, `GATEWAY_CA_CERT` |
| SAN | A name a certificate is valid for | `DNS:demo.localhost` |
| CSR | A request for a certificate, sent to the authority | `site.csr` in the work folder |
| Reload | Reading the configuration again without stopping | `docker kill -s HUP` |
| Label | A note attached to a container | `app.gateway.ports` |
| Resource group | GitLab's way to run one job at a time | `resource_group: gateway` |
| Environment | What GitLab knows a job deploys to | **Operate ▸ Environments ▸ gateway** |

---

## Step 15 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `File variable GATEWAY_CA_KEY missing` | The CI/CD variables of the authority are absent, or not of type File | Run `python bootstrap.py` again ([Setting up GitLab](BOOTSTRAP.md)) |
| `HAProxy refuses this configuration: the gateway keeps the one it has.` | A mistake in `gateway-render.sh` | Read the `[ALERT]` lines above it; `validate` shows the same before merging ([Checking before deploying](VALIDATE.md)) |
| `the gateway does not answer over HTTPS after 30s` | The gateway did not start, or its certificate was refused | Read the 20 log lines printed under it; `docker logs app-gateway` |
| `plain HTTP is not redirected to HTTPS` | Port 80 answers with something else | Is another program using port 80 on the PC? |
| `https://<host> : no route (status 404)` | The gateway does not know that name | Its lab has no `instance.yml` or no `host`; or the reload has not happened |
| `port is already allocated` when the gateway is created | Another program, or container, uses one of the ports | Free that port, or choose another `ssh_port` |
| A change made inside the gateway disappeared | The next run wrote the files again | Change the repo instead |
| The browser warns about the certificate after a new lab | The lab's authority is not trusted by this browser | Trust `secrets/gateway_ca.crt` once ([the gateway guide](GATEWAY.md), Step 5) |

---

## In a real project

The same ideas, with dedicated tools. **Ansible** tasks work like these steps: each one reports `ok` (nothing to do)
or `changed`, and a "handler" reloads a service only when something changed. Certificates usually come from a public
authority through **ACME**, for example Let's Encrypt with **certbot** or Kubernetes' **cert-manager**, which renew
them automatically about 30 days before they expire, for names like `www.example.com`. On **Kubernetes**, a
controller runs a loop much like this script, all the time: compare what is asked with what exists, and fix the
difference. HAProxy and NGINX both reload without cutting open connections, as here. Whatever the tools: look before
acting, check a configuration before using it, reload rather than restart, and say clearly what changed.
