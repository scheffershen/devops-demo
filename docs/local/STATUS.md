# Watching the pipelines from the terminal: `status.py` step by step

**English** · [中文](STATUS.zh.md) · Back to [the tutorial](TUTORIAL.md)

GitLab's web pages show every pipeline, but you do not always want to leave your terminal to look. `status.py` is a
small script, under 100 lines, that asks GitLab the same questions from PowerShell: what ran, did it pass, what does
the log say, and, for the production button, "go". This guide shows each command with its real output, then reads
the code. You need no Python background.

| Command | What it does | Changes anything? |
| --- | --- | --- |
| `python status.py` | The last two pipelines of `back`, `front` and `deploy`, with their jobs | No, it only reads |
| `python status.py --wait` | The same, again every 20 seconds, until nothing runs (15 minutes at most) | No, it only reads |
| `python status.py --log <repo> <job> [lines]` | The end of one job's log | No, it only reads |
| `python status.py --play <repo> <job> [KEY=VALUE …]` | Starts a manual job, like its ▸ button | **Yes**: it starts a job |

![status.py: four commands, and what each asks GitLab](../diagrams/status-01-four-commands.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, grey: GitLab, purple: an action
that changes something, green: done, red: a failure). Screenshots show the same thing in GitLab's web pages, with a
**📍 path** above them, the same path in their dark banner, and numbered red boxes on what to click. Each step ends
with a **cheatsheet** box; Steps 8 and 9 gather everything. Run every command in PowerShell, in `devops-lab`, with the
lab started.

---

## Step 1 — What the script talks to

`status.py` uses the same door as [`bootstrap.py`](BOOTSTRAP.md): GitLab's **API**, at
`http://127.0.0.1:8929/api/v4`, with the admin token `LAB_ROOT_TOKEN` read from `.env`. The difference is what it
asks: `bootstrap.py` builds things, `status.py` mostly **reads** them.

What it reads is what [the pipeline guide](GITLAB-CI.md) explains: a **pipeline** is one run for one commit, made of
**jobs** grouped in **stages**. Each pipeline and each job has a **status**:

| Status | Meaning |
| --- | --- |
| `success` | Finished, and passed |
| `failed` | Finished, and failed. A job allowed to fail (like `e2e:staging` with exit code 3) shows `failed` here, while GitLab shows an orange warning and the pipeline still passes |
| `running` | Running now |
| `pending` | Waiting for a runner to pick it up |
| `created` | Waiting for the jobs before it |
| `waiting_for_resource` | Waiting for its `resource_group`: another pipeline is using staging or the lab |
| `preparing` | The runner is starting its container |
| `manual` | Waiting for a person to click ▸ |
| `skipped` | Will not run in this pipeline, because a job it depends on failed or never ran |
| `canceled` | Stopped by a person |

![The statuses of a job, and which ones count as busy](../diagrams/status-03-statuses.svg)

> **Cheatsheet — step 1**
> - 🚪 **Same door as bootstrap.py:** the GitLab API, as root, with `LAB_ROOT_TOKEN` from `.env`
> - 🚦 **Statuses:** `success` · `failed` · `running` · `pending` · `created` · `manual` · `skipped` …
> - ✅ **Remember:** three commands only read; `--play` acts

---

## Step 2 — The first command: `python status.py`

```powershell
python status.py
```

Real output on the finished lab (shortened):

```
back      #44   dev    4627c4cb  success
            quality    lint             success
            test       test:unit        success
            image      image:build      success
            staging    staging:bump     success
back      #35   dev    ba667a92  success
            ...
deploy    #49   main   bb65eba5  success
            validate   validate         success
            prepare    prepare          success
            gateway    gateway:apply    success
            storage    storage:staging  success
            deploy     deploy:staging   success
            e2e        e2e:staging      success
            prod       demo:lancer      success
            prod:demo  demo:infra       success
            prod:demo  demo:socle       success
            prod:demo  demo:deployer    success
deploy    #48   main   56899d9a  success
            ...
            prod       demo:lancer      manual
            prod:demo  demo:infra       skipped
            prod:demo  demo:socle       skipped
            prod:demo  demo:deployer    skipped
```

Each block is one pipeline. Its first line gives five things:

| Column | Example | Meaning |
| --- | --- | --- |
| project | `deploy` | Which repo |
| pipeline number | `#49` | The same number as in **Build ▸ Pipelines** |
| branch | `main` | Where the commit was pushed |
| commit | `bb65eba5` | The first 8 characters of the commit's hash; `git log --oneline` shows the same |
| status | `success` | The status of the whole pipeline |

Then one line per job: its **stage**, its **name**, its **status**, in the order they were created.

![Reading one block of python status.py](../diagrams/status-04-reading-a-block.svg)

How to read the example: in pipeline `#48`, nobody clicked `demo:lancer` (`manual`), so the production chain behind
it never ran (`skipped`). In `#49`, someone clicked it, and the whole chain passed. The same pipeline `#49` in GitLab,
one column per stage:

📍 **App Lab › deploy › Build › Pipelines › #49**

![Pipeline #49 of deploy in GitLab: the same jobs as in the terminal](../img/09-deploy-pipeline.png)

The script shows the **last two** pipelines of each project, so you can compare the newest with the one before.
(Its own docstring still says "latest pipeline": the code asks for two.)

> **Cheatsheet — step 2**
> - 📋 **`python status.py`:** last 2 pipelines × 3 projects, with their jobs
> - 🔢 **First line:** project · `#number` · branch · commit · status
> - ✅ **Remember:** `manual` + `skipped` behind it = the production button was not clicked

---

## Step 3 — Waiting for the end: `--wait`

![How --wait decides to stop](../diagrams/status-02-wait-loop.svg)

```powershell
git push            # in repos/front, for example
cd ../..            # back to devops-lab
python status.py --wait
```

`--wait` prints the time, then the same list as Step 2, and does it again every **20 seconds**:

```
--- 09:36:04
back      #44   dev    4627c4cb  success
...
--- 09:36:24
...
```

It stops by itself when **nothing is running any more**, or after **15 minutes**, whichever comes first. Press
Ctrl+C to stop it earlier; that stops only the watching, not the pipelines.

"Running" means a job is `created`, `waiting_for_resource`, `preparing`, `pending` or `running`. One exception: a
pipeline that waits for the ▸ button keeps its production chain `created` until someone clicks. The script does not
count that as running, so `--wait` does not wait forever for a click that may never come.

> **Cheatsheet — step 3**
> - ⏱️ **`--wait`:** the list every 20 s, until nothing runs or 15 min have passed
> - ⌨️ **Ctrl+C:** stops the watching, not the pipeline
> - ✅ **Remember:** a pipeline waiting for ▸ counts as finished

---

## Step 4 — Reading a log: `--log`

```powershell
python status.py --log back test:unit 12
```

- `back`: the project.
- `test:unit`: the job's name, exactly as in the list.
- `12`: how many lines from the end. Leave it out for the last 60.

Real output (a few lines left out):

```
--- back test:unit #277 (success)
2026-11-30T16:22:09.529929Z 01O ok   the signing key matches the AWS example
2026-11-30T16:22:09.529930Z 01O ok   storage is configured with all four settings
2026-11-30T16:22:09.652108Z 00O section_end:1796055729:step_script
2026-11-30T16:22:09.655507Z 00O+[0K[36;1mCleaning up project directory and file based variables[0;m[0;m
2026-11-30T16:22:10.288639Z 00O [32;1mJob succeeded[0;m
```

The first line names the job, its number and its status. Then the log is shown **raw**, as the runner sent it. The
web page cleans it up; here you see what is underneath:

| Part | Example | Meaning |
| --- | --- | --- |
| Time | `2026-11-30T16:22:09.529929Z` | When the line was written, in UTC (`Z`) |
| Stream code | `01O`, `00O+` | Which output the line came from: `O` normal output, `E` errors; `+` continues the line before |
| Section markers | `section_start:…` / `section_end:…` | Where a part of the job begins and ends; the web page uses them to fold the log |
| Colour codes | `[32;1m` … `[0;m` | Green, bold, back to normal. Windows Terminal shows them as colours |

The same kind of log in GitLab, cleaned up: no time stamps, colours applied, sections folded.

📍 **App Lab › back › Build › Jobs › image:build**

![A job log in GitLab: what --log shows raw](../img/05-back-job-image-build.png)

The script looks for the job in the **last 5 pipelines** of that project and takes the newest one it finds:

![How --log and --play find their job](../diagrams/status-05-find-job.svg)

To read a long log in part, filter it with PowerShell:

```powershell
python status.py --log back image:build 300 | Select-String "ok |FAIL|health"
```

> **Cheatsheet — step 4**
> - 📜 **`--log <repo> <job> [lines]`:** the end of the log, 60 lines by default
> - 🔍 **Which job:** the newest with that name, in the last 5 pipelines
> - 🧹 **Raw log:** time · stream code · text; colour codes and section markers included
> - ✅ **Remember:** `| Select-String "…"` keeps only the lines you want

---

## Step 5 — Clicking ▸ from the terminal: `--play`

```powershell
python status.py --play deploy demo:lancer PLAN_SEULEMENT=1
```

This is the only command that **changes something**. It does what the ▸ button of a manual job does, and what
**Run job with variables** does when you add `KEY=VALUE` pairs:

- `deploy demo:lancer`: the project and the manual job.
- `PLAN_SEULEMENT=1`: a variable given to that run only. Here it asks the lab's chain to show the Terraform plan and
  apply nothing ([the pipeline guide](GITLAB-CI.md), Step 6.3). Without it, the chain **deploys production**.

The answer is one line:

```
played demo:lancer (job #<number>) with 1 variable(s)
```

Then follow the chain with `python status.py --wait`.

Before you press Enter, check two things:

1. **Which pipeline.** Like `--log`, the script takes the **newest** `demo:lancer` it finds in the last 5
   pipelines. Run `python status.py` first and look at that pipeline's commit.
2. **That the job is still waiting.** Only a job in the state `manual` can be started. A job that already ran
   answers `HTTP 400 … Unplayable Job`; to run it again, use **Retry** in GitLab. For `demo:lancer`, start a **New
   pipeline** on `main` instead: Retry runs the button alone, not the jobs behind it that have passed or failed.

![What --play does: check before you press Enter](../diagrams/status-06-play.svg)

The button `--play` clicks for you, in the column `prod`:

📍 **App Lab › deploy › Build › Pipelines › #32**

![The ▸ button of demo:lancer: what --play clicks](../img/13-pipeline-manual-button.png)

And what `KEY=VALUE` does: the same as the **Variables** of the job's page, filled in before **Run job**.

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![Run job with variables: what --play does with KEY=VALUE](../img/14-lancer-run-with-variables.png)

> **Cheatsheet — step 5**
> - ▶️ **`--play <repo> <job> [K=V …]`:** the ▸ button, with optional variables
> - 🧪 **Safe try:** `PLAN_SEULEMENT=1` shows the plan and applies nothing
> - ⚠️ **Without it,** `demo:lancer` deploys production
> - ✅ **Remember:** look with `python status.py` before you play

---

## Step 6 — Reading the code

Open `status.py` next to this page.

```python
"""Shows the latest pipelines of the three lab projects and their jobs.

  python status.py              latest pipeline of each project
  python status.py --wait       same, repeated until nothing is running any more (max 15 min)
  ...
"""
```

The **docstring** is the script's manual: the four ways to call it. Lines 9–22 are the same as in
`bootstrap.py` ([its guide](BOOTSTRAP.md), Step 3): standard library only, and `.env` read into the dictionary `ENV`.

```python
API = "http://127.0.0.1:8929/api/v4"
GROUP = "app-lab"
PROJECTS = ["back", "front", "deploy"]
BUSY = {"created", "waiting_for_resource", "preparing", "pending", "running"}
```

`BUSY` is a **set**: a list where only membership matters. `j["status"] in BUSY` asks "is this job still busy?".

```python
def api(path, method="GET", data=None, raw=False):
    ...
    except urllib.error.HTTPError as err:
        raise SystemExit(f"{method} {path}: HTTP {err.code} {err.read().decode(errors='replace')[:300]}")
    return content.decode(errors="replace") if raw else json.loads(content or b"null")
```

The same idea as `api()` in `bootstrap.py`, with two differences. An HTTP error **stops the script** at once, with
the status and the first 300 characters of GitLab's answer. And `raw=True` returns plain text instead of JSON: a job
log is text.

```python
def pid(name):
    return urllib.parse.quote(f"{GROUP}/{name}", safe="")

def latest(name, count=1):
    return api(f"/projects/{pid(name)}/pipelines?per_page={count}")

def jobs(name, pipeline_id):
    return sorted(api(f"/projects/{pid(name)}/pipelines/{pipeline_id}/jobs?per_page=100"), key=lambda j: j["id"])
```

Three one-line helpers. `pid("back")` gives `app-lab%2Fback`. `latest` asks for the newest pipelines, newest first.
`jobs` lists a pipeline's jobs and **sorts them by number**, which is the order GitLab created them in: stage by
stage.

```python
def show():
    busy = False
    for name in PROJECTS:
        for p in latest(name, 2):
            print(f"{name:9} #{p['id']:<4} {p['ref']:6} {p['sha'][:8]}  {p['status']}")
            for j in jobs(name, p["id"]):
                waiting_click = j["status"] in ("manual", "skipped", "created") and p["status"] not in BUSY
                if j["status"] in BUSY and not waiting_click:
                    busy = True
                print(f"            {j['stage']:10} {j['name']:16} {j['status']}")
    return busy
```

`show` prints the list of Step 2 and **returns** whether something is still busy; `--wait` uses that answer.

- `{name:9}`: write `name` in a column 9 characters wide, so the columns line up. `{p['sha'][:8]}`: the first 8
  characters.
- `waiting_click` is the exception of Step 3: a job that is `created` in a pipeline that is itself no longer busy is
  waiting for a click, not running.

```python
def find_job(project, job_name):
    for p in latest(project, 5):
        for j in jobs(project, p["id"]):
            if j["name"] == job_name:
                return j
    raise SystemExit(f"no job {job_name} in the last pipelines of {project}")
```

Used by `--log` and `--play`: look through the last 5 pipelines, newest first, and return the **first** job with that
name. `return` leaves the function at once. If no pipeline has it, the script stops with a clear message.

```python
args = sys.argv[1:]
if args[:1] == ["--log"]:
    ...
elif args[:1] == ["--play"]:
    ...
elif args[:1] == ["--wait"]:
    deadline = time.time() + 15 * 60
    while True:
        print(time.strftime("--- %H:%M:%S"))
        if not show() or time.time() > deadline:
            break
        time.sleep(20)
else:
    show()
```

`sys.argv` is the list of words typed after `python`: `sys.argv[1:]` drops the script's own name. The first word
chooses the branch:

- `--log`: find the job, fetch `…/jobs/<id>/trace` as text, print its last lines (`args[3]` if given, else 60).
- `--play`: find the job, turn each `KEY=VALUE` into `{"key": …, "value": …}`, and `POST` to `…/jobs/<id>/play`.
- `--wait`: a `while True` loop that `break`s when `show()` says nothing is busy, or when the deadline has passed.
  `time.sleep(20)` waits 20 seconds.
- anything else, or nothing: `show()` once.

> **Cheatsheet — step 6**
> - 🧩 **Helpers:** `api` (stops on an HTTP error) · `pid` · `latest` · `jobs` (sorted by number)
> - 📋 **`show`:** prints the list, returns "still busy?"
> - 🔎 **`find_job`:** newest job with that name in the last 5 pipelines
> - ✅ **Remember:** `sys.argv` = the words you typed; the first one picks the branch

---

## Step 7 — Try it yourself

1. **Read the list.** Run `python status.py`. Which pipeline of `deploy` ran the production chain? Check its commit
   with `git -C repos/deploy log --oneline -3`, then find the same number in 📍 App Lab › deploy › Build › Pipelines.
2. **Watch a push.** Change a word in `repos/front/lib/render.js`, commit, push on `dev`, then run
   `python status.py --wait` from `devops-lab`. Watch `lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`, then
   the deploy pipeline appear.
3. **Read a log.** `python status.py --log front image:build 150`. Find the line where the image answers `/health`:
   `{"status":"ok","version":"sha-…"}`.
4. **Filter a log.** `python status.py --log deploy e2e:staging 200 | Select-String "ok |FAIL"`.
5. **Make a mistake on purpose.** `python status.py --log back nothing`: read the message. Then
   `python status.py --log back` (the job name is missing) and read the end of the error.
6. **(Optional, it acts.)** On a `main` pipeline of deploy where `demo:lancer` still shows `manual`, run
   `python status.py --play deploy demo:lancer PLAN_SEULEMENT=1`, then `--wait`, then
   `python status.py --log deploy demo:infra` to read the plan. Nothing is applied.

---

## Step 8 — Command cheat sheet

| Command | Reads or acts | Example |
| --- | --- | --- |
| `python status.py` | Reads | What happened recently? |
| `python status.py --wait` | Reads, every 20 s | Right after a `git push` |
| `python status.py --log <repo> <job>` | Reads | `--log deploy deploy:staging` |
| `python status.py --log <repo> <job> <lines>` | Reads | `--log back image:build 200` |
| `python status.py --play <repo> <job>` | **Acts** | `--play deploy demo:lancer` (deploys production) |
| `python status.py --play <repo> <job> K=V …` | **Acts** | `--play deploy demo:lancer PLAN_SEULEMENT=1` |

---

## Step 9 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `IndexError: list index out of range` | An argument is missing, for example `--log back` without the job | Give the project **and** the job |
| `no job … in the last pipelines of …` | A typo in the name, the job is older than 5 pipelines, or a rule left it out (for example `staging:bump` on a branch other than `dev`) | Copy the name from `python status.py` |
| `HTTP 400 … Unplayable Job` | `--play` on a job that is not `manual` (it already ran, or is not a manual job) | Use **Retry** in GitLab to run a finished job again (📍 the job's page › **Retry**, top right) |
| `HTTP 401` | The admin token is wrong or has expired | Renew it: [Setting up GitLab](BOOTSTRAP.md), Step 2, item 5 |
| `URLError: … refused` or a timeout | GitLab is stopped or still starting | `docker compose up -d`, then wait for `(healthy)` |
| Strange characters such as `[32;1m` | The log is raw; an old console does not understand colour codes | Use Windows Terminal, or read the log in GitLab |
| A job shows `failed` but the pipeline `success` | The job is allowed to fail (`allow_failure`), such as `e2e:staging` with exit code 3 | Read its log: GitLab shows it as an orange warning |
| A new repo does not appear | The script knows three projects only | Add its name to `PROJECTS` |

---

## In a real project

Teams use GitLab's official command-line tool, **`glab`**, for the same jobs: `glab ci status` lists the jobs of
the current branch, `glab ci trace` follows a job's log as it runs, and `glab ci view` opens an interactive view. A
real GitLab (for example `https://gitlab.example.com`) also sends e-mails or chat messages when a pipeline fails, so
nobody has to watch. `status.py` stays useful as a lesson: it shows that all of these tools are a few calls to the
same API.
