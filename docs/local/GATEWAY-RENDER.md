# Writing the gateway's configuration: `gateway-render.sh` step by step

**English** · [中文](GATEWAY-RENDER.zh.md) · Back to [the tutorial](TUTORIAL.md)

The gateway in front of every site reads one file, `haproxy.cfg`. Nobody types that file: a small script,
`repos/deploy/scripts/gateway-render.sh`, **writes** it from the lab's files every time the pipeline runs. This guide
opens that script: what it reads, how a shell script prints a 91-line file, what changes when a lab is added, and
how to edit it without breaking the gateway. Every output is real. You need no shell background. What each line of
the configuration means for HAProxy is explained in [the gateway guide](GATEWAY.md); here we look at how the text is
made.

| Command (PowerShell, in `repos/deploy`) | What it does | Changes anything? |
| --- | --- | --- |
| `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` | Prints the configuration the repo describes | No, it only prints |
| `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` | Prints the configuration the gateway uses now | No |
| `git push` on `main` | The job `gateway:apply` renders the file and gives it to the gateway | **Yes**: the gateway reloads |

![gateway-render.sh: files in, one configuration out](../diagrams/gwr-01-inputs-output.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (green: files and the running gateway, purple:
the script and the pipeline's jobs, grey: fixed text and the gateway's file, blue: text with a variable). Each step
ends with a **cheatsheet** box; Step 12 gathers every command.

---

## Step 1 — A file written by a program

Think of a mail merge: one letter with blanks (`Dear ___`), one list of names, and a program that prints one letter
per name. `gateway-render.sh` is the same thing for the gateway:

| Mail merge | `gateway-render.sh` |
| --- | --- |
| The letter with blanks | The fixed text of the configuration, inside the script |
| The list of names | `STAGING_HOST` and every `clients/<lab>/instance.yml` |
| The printed letters | `haproxy.cfg`, printed on the screen |

Why not simply keep `haproxy.cfg` in the repo and edit it by hand?

- **One place to describe a lab.** A lab's host name and SSH port are written once, in its `instance.yml`. The
  gateway's routes, its certificate and the lab's deployment all read them from there. A hand-written `haproxy.cfg`
  would be a second copy that someone forgets to update.
- **Adding a lab adds its routes by itself** (Step 7).
- **The gateway is never edited by hand.** Its file is always the output of the script for one commit of the repo.
  The first line says so:

```
# Written by scripts/gateway-render.sh. Do not edit on the gateway: the next pipeline overwrites it.
```

A file made this way is called a **generated** file, and the script a **template** (or renderer).

> **Cheatsheet — step 1**
> - ✉️ **Mail merge:** fixed text + a list → one file
> - 📍 **One place per lab:** `instance.yml`, read by everything
> - ✅ **Remember:** change the script or the lab files, never the gateway's file

---

## Step 2 — Run it

The script only **prints**: it changes nothing, needs no secret and no running lab. In PowerShell, in
`repos/deploy` (the `docker:29.9.3-cli` image brings `sh`, which PowerShell does not have):

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
```

The first lines of the real output:

```
# Written by scripts/gateway-render.sh. Do not edit on the gateway: the next pipeline overwrites it.

global
    log stdout format raw local0 info

defaults
    log global
    timeout connect 2s
…
```

91 lines in all. In Git Bash, `sh scripts/gateway-render.sh` gives the same text.

Now the proof that the gateway runs exactly this text. Compare the printed file with the one inside the gateway:

```powershell
$rendered = docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh
$live = docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg
"rendered: $($rendered.Count) lines, live: $($live.Count) lines"
Compare-Object $rendered $live
```

```
rendered: 91 lines, live: 91 lines
```

`Compare-Object` printed nothing: no line differs. (If your copy of the repo has changes not yet pushed, the two
will differ, and `Compare-Object` shows the lines with `<=` for the printed file and `=>` for the gateway's.)

> **Cheatsheet — step 2**
> - 🖨️ **Render:** `docker run … sh scripts/gateway-render.sh` (or `sh scripts/gateway-render.sh` in Git Bash)
> - 🔍 **Live file:** `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg`
> - ✅ **Remember:** `Compare-Object` silent = the gateway runs what the repo says

---

## Step 3 — What it reads

The script reads three kinds of values. Five come from `scripts/lib.sh`, the helpers shared by the deploy scripts:

| Variable | Value | Where it lands in the output |
| --- | --- | --- |
| `GATEWAY_CONF` | `/usr/local/etc/haproxy` | The certificate's path: `bind :443 ssl crt /usr/local/etc/haproxy/site.pem` |
| `GATEWAY_SLOTS` | `8` | The places per site: `server-template front 8 …` |
| `GATEWAY_STATS_PORT` | `8404` | The status page: `bind :8404` |
| `GATEWAY_NETWORK` | `app-edge` | Only in a comment |
| `STAGING_HOST` | `staging.localhost` (unless the pipeline gives another) | Staging's route: `use_backend staging if { … -i staging.localhost }` |

And two keys of every lab's `clients/<lab>/instance.yml`: `host` (its web route) and `ssh_port` (its SSH route).
Nothing else: not the release, not the bucket, not the number of copies.

`STAGING_HOST` can be given from outside, which shows how such a variable works. In Git Bash:

```sh
STAGING_HOST=preview.localhost sh scripts/gateway-render.sh | grep preview
```

```
    use_backend staging if { req.hdr(host),host_only -i preview.localhost }
```

In `lib.sh` the line `STAGING_HOST="${STAGING_HOST:-staging.localhost}"` means "keep the value given from outside,
or else use `staging.localhost`". The pipeline sets it in `.gitlab-ci.yml`, with the same value.

> **Cheatsheet — step 3**
> - 🧰 **From lib.sh:** `GATEWAY_CONF`, `GATEWAY_SLOTS`, `GATEWAY_STATS_PORT`, `GATEWAY_NETWORK`
> - 🏷️ **STAGING_HOST:** staging's name, `${…:-default}` keeps an outside value
> - 📄 **Per lab:** `host` and `ssh_port`, nothing else
> - ✅ **Remember:** another key of `instance.yml` never changes the gateway

---

## Step 4 — The tool: here-documents

Almost the whole script is made of blocks like this one (shortened):

```sh
cat <<EOF
    default_backend no-site

# Any other name: a plain 404, so nothing is served by accident.
backend no-site
    mode http
    http-request return status 404 content-type "text/plain" string "No site is published under this name.\n"
…
EOF
```

`cat <<EOF … EOF` is a **here-document**: everything between the two `EOF` lines is given to `cat`, which prints it.
Before printing, the shell replaces every `$NAME` by the variable's value. That is all the "template engine" there
is: text, and `$NAME` blanks filled by the shell.

Two lines at the top set the rules:

```sh
set -eu
. scripts/lib.sh
```

- `set -eu` stops the script at the first failing command (`-e`) and at the first **variable that does not exist**
  (`-u`). The second one matters for a template: a misspelled `$GATEWAY_SLOT` stops everything instead of printing
  an empty blank (Step 8).
- `. scripts/lib.sh` (a dot, then a file) reads `lib.sh` into the script, so its variables and functions exist here.

> **Cheatsheet — step 4**
> - 📜 **Here-document:** `cat <<EOF` … `EOF` prints the text between
> - 🔤 **Blanks:** every `$NAME` is filled by the shell
> - 🛑 **set -eu:** a missing variable stops the script
> - ✅ **Remember:** the template engine is just the shell

---

## Step 5 — Three loops over the labs

The parts that depend on the labs are written by three `for` loops, each over the same list:

```sh
for lab in $(labs); do
  host="$(yaml_get "clients/$lab/instance.yml" host)"
  echo "    use_backend lab-$lab if { req.hdr(host),host_only -i $host }"
done
```

- `labs` (from `lib.sh`) prints the name of every folder under `clients/` that holds an `instance.yml`, one per
  line, in alphabetical order. `$( … )` puts that list into the `for`.
- `yaml_get FILE KEY` (also from `lib.sh`) reads one `key: value` line of a file.
- `echo` prints one line per lab.

The second loop prints a `backend lab-<lab>` section per lab, the third a `listen ssh-<lab>` section per lab:

```sh
for lab in $(labs); do
  port="$(yaml_get "clients/$lab/instance.yml" ssh_port)"
  cat <<EOF
listen ssh-$lab
    mode tcp
    bind :$port
    option tcplog
    timeout client 1h
    timeout server 1h
    server vm app-$lab-vm:22 resolvers docker init-addr none

EOF
done
```

Why three loops and not one? Because HAProxy wants the pieces in different places: every `use_backend` line inside
`frontend https`, then the `backend` sections, then the SSH sections. The script prints the file from top to bottom,
so it walks through the labs three times.

The container names come from the lab's name alone: `app-prod-<lab>-front` for its site, `app-<lab>-vm` for its VM.
Those are the names the lab's deployment gives its containers.

> **Cheatsheet — step 5**
> - 🔁 **labs:** every `clients/*/` with an `instance.yml`, alphabetical
> - 📄 **yaml_get:** one `key: value` of a file
> - 3️⃣ **Three loops:** use_backend lines, backend sections, SSH sections
> - ✅ **Remember:** the file is printed top to bottom, so the labs are walked three times

---

## Step 6 — The 91 lines, piece by piece

![The 91 lines, piece by piece: where each one comes from](../diagrams/gwr-02-pieces.svg)

| Piece of the output | Made from |
| --- | --- |
| `global`, `defaults`, `resolvers docker` | Fixed text (the comment mentions `$GATEWAY_NETWORK`) |
| `frontend http` (the redirect to HTTPS) | Fixed text |
| `frontend https` | Fixed text + `$GATEWAY_CONF` + `$STAGING_HOST` |
| One `use_backend lab-<lab>` line per lab | Loop 1 (`host`) |
| `default_backend no-site` and `backend no-site` | Fixed text |
| `backend staging` | Fixed text + `$GATEWAY_SLOTS` |
| One `backend lab-<lab>` per lab | Loop 2 |
| One `listen ssh-<lab>` per lab | Loop 3 (`ssh_port`) |
| `frontend stats` | Fixed text + `$GATEWAY_STATS_PORT` |

The comments of the output (`# The sites are other containers…`) are part of the fixed text too: they are written in
the script so that anyone reading the gateway's file learns what each part does. What each section means for HAProxy
is explained in [the gateway guide, Step 3](GATEWAY.md#step-3--reading-haproxycfg).

> **Cheatsheet — step 6**
> - ⬜ **Fixed:** global, defaults, resolvers, http, no-site
> - 🟦 **With a variable:** https, staging, stats
> - 🟪 **Per lab:** use_backend line, backend, listen ssh
> - ✅ **Remember:** the comments in the gateway's file come from the script

---

## Step 7 — Adding a lab

![A new folder clients/acme/: three pieces appear, nothing else changes](../diagrams/gwr-03-add-a-lab.svg)

In a copy of the repo, a folder `clients/acme/` was added: `clients/demo/` copied, with `host: acme.localhost`,
`ssh_port: 2223` and its own bucket. The script was run again, and the two outputs compared (real `diff`, shortened
to the changed parts):

```diff
     use_backend staging if { req.hdr(host),host_only -i staging.localhost }
+    use_backend lab-acme if { req.hdr(host),host_only -i acme.localhost }
     use_backend lab-demo if { req.hdr(host),host_only -i demo.localhost }
…
+backend lab-acme
+    mode http
+    balance roundrobin
+    retry-on conn-failure empty-response
+    http-request disable-l7-retry unless METH_GET
+    server-template front 8 app-prod-acme-front:3000 check resolvers docker init-addr none
+
 backend lab-demo
…
+listen ssh-acme
+    mode tcp
+    bind :2223
+    option tcplog
+    timeout client 1h
+    timeout server 1h
+    server vm app-acme-vm:22 resolvers docker init-addr none
+
 listen ssh-demo
```

From 91 to 107 lines: one line, one 7-line section and one 8-line section, each from one loop. `acme` comes before
`demo` because `labs` lists the folders alphabetically. Nobody wrote a line of HAProxy for the new lab.

The rest of adding a lab (its stage in `.gitlab-ci.yml`, a free port, a new bucket) is in
[the deploy repo guide](DEPLOY.md); `validate` refuses a lab whose host or port is already used
([Checking before deploying](VALIDATE.md), Step 6).

> **Cheatsheet — step 7**
> - ➕ **New lab:** +1 `use_backend` line, +1 `backend`, +1 `listen ssh`
> - 🔤 **Order:** alphabetical, by folder name
> - ✅ **Remember:** a lab's routes come from its folder alone

---

## Step 8 — Editing the template: the `$` trap

Changing how the gateway behaves (a timeout, a header) means changing the fixed text inside the script. One trap
waits there: **the shell fills every `$` inside a here-document**, even when you meant it for HAProxy.

HAProxy can read environment variables itself, written `${NAME}`. Here is what happens when such a line is added to
the template, in a copy of the repo:

```
    http-request set-header X-Gateway ${HOSTNAME_OF_GATEWAY}
```

The shell tries to fill `${HOSTNAME_OF_GATEWAY}`, finds no such variable, and `set -u` stops the script (real
output, in the `docker:29.9.3-cli` image):

```
scripts/gateway-render.sh: line 8: HOSTNAME_OF_GATEWAY: parameter not set
```

Notice the line number: **8**, where the here-document starts (`cat <<EOF`), not where the `$` is. When the shell
names a here-document's first line, look for a `$` anywhere inside the block.

The fix is a backslash before the `$`, which tells the shell "print this `$` as it is":

```
    http-request set-header X-Gateway \${HOSTNAME_OF_GATEWAY}
```

prints

```
    http-request set-header X-Gateway ${HOSTNAME_OF_GATEWAY}
```

Two other rules of these blocks:

- A backslash followed by a letter is kept: the `\n` at the end of the 404 message reaches HAProxy as `\n`, and
  HAProxy turns it into a new line.
- Keep the indentation of four spaces for settings, and none for section names: the output is exactly the text
  between the `EOF` lines.

> **Cheatsheet — step 8**
> - 💲 **Every `$` is filled** inside `cat <<EOF`
> - ↩️ **`\$`** keeps a `$` for HAProxy
> - 🔎 **Error on the line of `cat <<EOF`:** look for a `$` inside the block
> - ✅ **Remember:** what is between the `EOF` lines is printed exactly

---

## Step 9 — From the script to the gateway

The printed text reaches the gateway in two jobs of the deploy pipeline:

1. **`validate`** (every pipeline) renders the file and lets HAProxy **check** it, without starting anything:
   `haproxy -c` inside the gateway's own image. A file HAProxy refuses turns the pipeline red
   ([Checking before deploying](VALIDATE.md), Step 8).
2. **`gateway:apply`** (on `main`) renders the file again and compares it with the gateway's current one:
   - identical: `configuration: unchanged`, nothing happens;
   - different: HAProxy checks it once more, then the gateway **reloads** (it reads the new file without cutting
     open connections), or is **recreated** if the list of ports changed, for example after a new lab.

   Its five steps are told in [the gateway guide, Step 6](GATEWAY.md#step-6--gatewayapply-in-five-steps), and in
   detail in [Bringing the gateway up to date](GATEWAY-APPLY.md).

Because the same files always give the same text, running the pipeline again changes nothing. And because the
gateway only ever receives this text, a change made by hand inside the gateway disappears at the next pipeline.

> **Cheatsheet — step 9**
> - ✅ **validate:** `haproxy -c` on the rendered file, every pipeline
> - 🔄 **gateway:apply:** unchanged → nothing · changed → check, reload (or recreate for new ports)
> - ✅ **Remember:** same files, same text, nothing to do

---

## Step 10 — A safe change, from start to finish

Say you want the gateway to wait 90 seconds for a slow site instead of 60. In `repos/deploy`:

1. **Change the template.** In `scripts/gateway-render.sh`, the `defaults` block: `timeout server 60s` →
   `timeout server 90s`.
2. **Look at the result.** Render it and find the line:
   ```powershell
   docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh | Select-String "timeout server"
   ```
3. **Let HAProxy check it.** Run `validate` (its command is in [Checking before deploying](VALIDATE.md), Step 3).
   `Everything is valid.` means HAProxy accepts the new file.
4. **Push a branch, open a merge request.** Its pipeline runs `validate`; merging is possible only when it is green.
5. **Merge.** The pipeline of `main` runs `gateway:apply`, which reloads the gateway.
6. **Check the gateway.** `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg | Select-String "timeout server"`
   shows `90s`, and the comparison of Step 2 is silent again.

The same path holds for any change of the template: edit, render, check, merge, and let the pipeline deliver.

> **Cheatsheet — step 10**
> - ✏️ **Edit** the script · 🖨️ **render** · ✅ **validate** · 🔀 **merge request** · 🚀 **main**
> - ✅ **Remember:** the gateway is changed only by `gateway:apply`

---

## Step 11 — Try it yourself

All in `repos/deploy`; undo every change with `git restore` (or delete the folder you added) and finish with
`git status`.

1. **Render and count.** Run the command of Step 2 and add `| Measure-Object -Line`: 91?
2. **Compare with the gateway.** Run the `Compare-Object` lines of Step 2. Silent?
3. **Add a lab.** `Copy-Item -Recurse clients/demo clients/acme`, then in `clients/acme/instance.yml` set
   `host: acme.localhost` and `ssh_port: 2223`. Render again: find the three new pieces. Undo:
   `Remove-Item -Recurse clients/acme`.
4. **Spring the trap.** Add `${NOTHING}` at the end of one line inside a `cat <<EOF` block, render, read the error and
   its line number. Then write `\${NOTHING}` and render again. Undo: `git restore scripts/gateway-render.sh`.
5. **Change staging's name for one run.** In Git Bash: `STAGING_HOST=preview.localhost sh scripts/gateway-render.sh`.
   Which line changed?

---

## Step 12 — Command cheat sheet

| I want to… | Command (PowerShell, in `repos/deploy`) |
| --- | --- |
| Print the configuration of the repo | `docker run --rm -v "${PWD}:/repo" -w /repo docker:29.9.3-cli sh scripts/gateway-render.sh` |
| The same, in Git Bash | `sh scripts/gateway-render.sh` |
| Print the gateway's current file | `docker exec app-gateway cat /usr/local/etc/haproxy/haproxy.cfg` |
| Compare the two | the `$rendered` / `$live` / `Compare-Object` lines of Step 2 |
| Find one line of the output | add `\| Select-String "<text>"` |
| Let HAProxy check it | `validate` ([Checking before deploying](VALIDATE.md), Step 3) |
| Undo a test change | `git restore scripts/gateway-render.sh` |

---

## Step 13 — Words

| Word | Meaning | In the lab |
| --- | --- | --- |
| Generated file | A file written by a program, never by hand | `haproxy.cfg` |
| Template | Fixed text with blanks to fill | `gateway-render.sh` |
| Render | Fill a template and print the result | running the script |
| Here-document | A block of text given to a command, between two markers | `cat <<EOF` … `EOF` |
| Variable expansion | The shell replacing `$NAME` by its value | `$GATEWAY_SLOTS` → `8` |
| Escape | A backslash that keeps a character as it is | `\$` |
| Single source of truth | One place where a fact is written | `instance.yml` for a lab |
| Reload | A program reading its configuration again without stopping | `gateway:apply`, `docker kill -s HUP` |

---

## Step 14 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| A change made inside the gateway disappeared | The next pipeline wrote the file again | Change the script, then merge |
| `line 8: …: parameter not set` (or `unbound variable` in Git Bash) | A `$` inside a `cat <<EOF` block, meant for HAProxy, or a misspelled variable | Write `\$` for HAProxy; check the spelling for the script's own variables |
| `sh` is not recognized in PowerShell | PowerShell has no `sh` | Use the `docker run … sh scripts/gateway-render.sh` command, or Git Bash |
| `cat: can't open 'D:/Program Files/Git/usr/local/…'` | Git Bash turned the gateway's path into a Windows path | Run the `docker exec` command in PowerShell (or set `MSYS_NO_PATHCONV=1` in Git Bash) |
| A new lab has no route | Its folder has no `instance.yml`, or no `host` in it | `labs` lists only folders with an `instance.yml`; `validate` names the missing key |
| `validate`: `HAProxy refuses the configuration written by scripts/gateway-render.sh` | A typo in the template | Read the `[ALERT]` lines; their line numbers point into the printed file |
| The printed file and the gateway's differ | Your copy has changes not yet merged, or `gateway:apply` has not run since | Merge, and let the pipeline of `main` finish |

---

## In a real project

Generated configuration is everywhere. **Ansible** fills Jinja2 templates (`{{ host }}` instead of `$host`), as the
lab's own deployment does for `.env`. **Helm** renders Kubernetes files from templates and a values file. Tools like
**consul-template** rewrite a proxy's configuration whenever the list of services changes. On Kubernetes, an
**ingress controller** goes one step further: you describe a route as a small object ("send `www.example.com` to this
service"), and the controller writes and reloads HAProxy's or NGINX's configuration by itself. The ideas of this
guide stay the same: one place describes each site, a program writes the configuration, a check runs before it is
used, and nobody edits the result by hand.
