# Autoscaling on vSphere: VMs that come and go with the load

**English** · [中文](AUTOSCALE-VMS.zh.md) · Back to [Scaling on vSphere](SCALE-VMS.md)

[Scaling on vSphere](SCALE-VMS.md) gave the site `demo` three VMs, and a number in a file that only a person changes.
This guide hands that number to a program. Every ten minutes a scheduled pipeline asks Prometheus how busy the VMs
are, and decides: keep, one more, one less. It then starts the same three jobs as your click on ▸ `demo:lancer`. It is
the big sister of the lab's [`autoscale.py`](../local/AUTOSCALE.md), with VMs in place of copies.

> **⚠️ Not yet run on a real vSphere.** This guide and its code were written first, on 25 December 2026, and checked
> only on a PC, by offline tests and on a vSphere simulator (the list is in [What was tested](#what-was-tested-and-what-was-not)). No scheduled
> pipeline ran, no VM was drained or removed, and **no time below was measured**. The logs shown are what the code
> prints, with example numbers; Terraform's, pfSense's and GitLab's own words come from their documentation.

| | Before this guide | After it |
| --- | --- | --- |
| Who changes the number of VMs | you: `vms` in `instance.yml`, then ▸ `demo:lancer` | the job `demo:autoscale`, every ten minutes, between `min_vms` and `max_vms` |
| What `vms` means | how many VMs run | where the number starts; afterwards the number is the one Terraform's state holds |
| Removing a VM | blocked by the plan guard | the newest VM only, one at a time, emptied of its visitors first |
| Who launches a release | you | still you, always |

**What was decided:**

| Choice | Here |
| --- | --- |
| The measure is the CPU of the VMs, averaged over 10 minutes; one VM should carry 60 % | Steps 1, 2 |
| More VMs at once; one VM less after 30 calm minutes | Step 1 |
| The number of VMs is read in Terraform's state; Prometheus only says how busy they are and which ones serve | Steps 2, 5 |
| A decision is good for ten minutes, then it is refused | Step 7 |
| The autoscaler changes the number, never the release; it repairs a chain that stopped half way | Step 8 |
| pfSense does not change: the VM that leaves closes its own door | Step 7 |

**What you need.** [Scaling on vSphere](SCALE-VMS.md) done: three VMs behind six places. The monitoring of
[The lab's sites](CLOUD.md), Step 13: every VM sends its numbers to `applab`. The Maintainer role in the project
`app-lab/deploy`: only a Maintainer may lock Terraform's state.

**Words used on every page.** As in [The lab's sites](CLOUD.md): `gitlab.example.com`, `demo.example.com`,
`10.10.0.0/24` with pfSense at `10.10.0.1` and `applab` at `10.10.0.10`. Replace them with yours.

---

## Step 1 — The rule, by hand

Three lines decide everything:

1. **VMs wanted = VMs up × busy ÷ 60**, rounded up, never below `min_vms`, never above `max_vms`.
2. **More wanted?** At once: visitors wait now.
3. **Fewer wanted?** One VM only, and only when the load was low for 30 minutes **and** the VMs were the same ones
   during those 30 minutes.

| VMs up | Busy | The sum | Decision |
| --- | --- | --- | --- |
| 3 | 45 % | 3 × 45 ÷ 60 = 2.25 → 3 | keep 3 |
| 3 | 26 % | 3 × 26 ÷ 60 = 1.3 → 2 | one less, after 30 calm minutes |
| 2 | 80 % | 2 × 80 ÷ 60 = 2.67 → 3 | one more, now |
| 3 | 86 % | 3 × 86 ÷ 60 = 4.3 → 5 | keep 3: the ceiling |
| 2 | 5 % | 1 | keep 2: the floor |

**Why 60 and not 90?** A new VM takes minutes. The free 40 % carries the visitors who arrive meanwhile. **Why 30
minutes?** A short pause in the load is not the end of the rush. Without the wait, the same VM would leave and come
back all day: this is called **flapping**.

The four numbers live in `scripts/autoscale-vms.py`: `TARGET = 60`, `WINDOW = 10`, `COOLDOWN = 30`, `STEP = 60`. The
job gives the first and the third again, in `ci/labo.yml`: `--target 60 --cooldown 30`. Change them there.

> **Cheatsheet — step 1**
> - 🧮 **Wanted** = up × busy ÷ 60, rounded up, between `min_vms` and `max_vms`
> - ⬆️ **Up:** at once · ⬇️ **Down:** one VM, after 30 calm minutes
> - ✅ **Remember:** late on the way up costs visitors; late on the way down costs only a little electricity

---

## Step 2 — See the numbers yourself

Nothing changes in this step: you ask Prometheus what the program will ask. **On the PC**, open a tunnel, and keep the
window open:

```powershell
ssh -L 9090:127.0.0.1:9090 applab
```

Open `http://localhost:9090`, page **Query**, paste, **Execute**.

**How busy is each VM?**

```text
100 * (1 - avg by (host) (rate(node_cpu_seconds_total{job="node", mode="idle", host=~"app-demo(-[0-9]+)?"}[10m])))
```

**What you should see:** one line per production VM, with a number from 0 to 100.

| Piece | What it means |
| --- | --- |
| `node_cpu_seconds_total{mode="idle"}` | seconds each processor spent doing nothing, since the VM started |
| `rate(…[10m])` | how fast that number grew, over the last 10 minutes: 1 = always idle |
| `avg by (host)` | one number per VM, not per processor |
| `100 * (1 - …)` | from "idle" to "busy", in % |
| `host=~"app-demo(-[0-9]+)?"` | `app-demo`, `app-demo-2`, `app-demo-3`; not `app-staging`. The program writes the exact names |

**Which VMs serve?**

```text
sum by (host) (app_replica_ready{job="node", project="app-prod-demo", service="front"})
```

**What you should see:** `2` for each VM: its two fronts are ready. The program calls a VM "up" when at least one is.

**Where does the number of VMs come from?** Not from here. An agent that stops makes a VM disappear from Prometheus
while the VM still works. If the program counted there, it would think two VMs exist when there are three. So it
reads **Terraform's state** in GitLab (📍 **deploy › Operate › Terraform states**, `demo`): the list of the VMs that
were really made.

**If it fails:** no line at all: the agents do not reach `applab`; see [`applab`, Step 6](APPLAB.md#step-6--alloy-the-agent-of-every-vm).
The autoscaler would decide nothing, and say so.

> **Cheatsheet — step 2**
> - 🚇 **Tunnel:** `ssh -L 9090:127.0.0.1:9090 applab` → `http://localhost:9090` › Query
> - 🌡️ **Busy:** Prometheus · 🔢 **How many VMs:** Terraform's state
> - ✅ **Remember:** no number is not a low number: with a gap, nothing is decided

---

## Step 3 — Turn it on: one line, two buttons

**On the PC**, in `repos\deploy-cloud`:

```powershell
git checkout main
git pull
git checkout -b demo-autoscale
```

In `clients/demo/instance.yml`, below `vm_ips`, add this line (the file holds it as a comment at its end):

```yaml
autoscale: on
```

```powershell
git commit -am "demo: autoscale on"
git push -u origin demo-autoscale
```

Open the merge request. `validate` now says `demo ok (release 1.2.0, 3 VMs (2 to 3), autoscale on)`. Merge it.

**Nothing scales yet**: no schedule exists. In the pipeline that starts on `main`, click two buttons, once:

| Button | Why |
| --- | --- |
| ▸ `ops:apply` | the alert `HostSilent` learns to leave alone a VM that was removed on purpose. Without it, every removal would raise "app-demo-3: no number received" |
| ▸ `demo:lancer` | your launch leaves two notes on `app-demo`: which VMs must be there, and a fingerprint of what you launched. The autoscaler starts the chain only while the repo still matches that fingerprint |

**What you should see:** `demo:infra` says `No changes for app-demo.`; `demo:socle` and `demo:deployer` are green. One
minute later, on the Query page, `app_lab_launched` gives one line, and `app_vm_expected` gives three lines with
the value `1`.

**Without the line** `autoscale: on`, a lab works exactly as before: `vms` is the number, and a scheduled run decides
nothing. A lab with one VM cannot have it: `validate` answers `autoscale: on needs vms, min_vms, max_vms and vm_ips`.

> **Cheatsheet — step 3**
> - ✏️ **`autoscale: on`** in `instance.yml`, by merge request
> - 🔘 **Once:** ▸ `ops:apply`, then ▸ `demo:lancer`
> - ✅ **Remember:** from now on `vms` is only where the number starts

---

## Step 4 — The schedule, first as a rehearsal

📍 **deploy › Build › Pipeline schedules › New schedule**:

| Field | Value |
| --- | --- |
| Description | `autoscale demo` |
| Interval pattern | **Custom**, `*/10 * * * *`: every ten minutes |
| Cron timezone | `UTC` |
| Target branch | `main` |
| Variables | `AUTOSCALE` = `demo`, and for the rehearsal `PLAN_SEULEMENT` = `1` |
| Activated | ticked |

Save. **You are the owner**: its pipelines run with your rights. If your account is blocked or loses the role, they stop
working. GitLab looks for schedules a few minutes after each round ten, so expect about :03, :13, :23…, not :00.

**What you should see:** a pipeline with the label **Scheduled**, and four jobs only: `demo:autoscale`, `demo:infra`,
`demo:socle`, `demo:deployer`. No staging, no other lab. In `demo:autoscale`:

```text
lab demo: between 2 and 3 VMs, 60 % busy per VM, measure over 10 min, remove a VM after 30 min of low load
  Terraform's state: 3 VMs: app-demo, app-demo-2, app-demo-3
  Prometheus 10.10.0.10:9090: 3 VMs up, 45.0 % busy over 10 min
14:03:41    45.0 % busy  3 VMs up  -> keep 3
  lancer.env: APP_LAB=demo · APP_MODE=plan · APP_VMS=3 · APP_DATE=1767362621
```

**With `PLAN_SEULEMENT=1`** the mode is always `plan`: the job decides and says it, `demo:infra` shows the plan, and
nothing is applied. Leave it a day or two. Read the decisions: would you have taken the same?

**Then for real:** the pencil of `autoscale demo`, delete the variable `PLAN_SEULEMENT`, save.

> **Cheatsheet — step 4**
> - ⏰ **Schedule:** `*/10 * * * *`, `main`, `AUTOSCALE=demo`
> - 👀 **Rehearsal:** `PLAN_SEULEMENT=1`: decides, applies nothing
> - ✅ **Remember:** the pipelines run with the rights of the schedule's owner

---

## Step 5 — One run, line by line

| Job | What it does in a scheduled run |
| --- | --- |
| `demo:autoscale` | measures, decides, writes the decision in the file `lancer.env` |
| `demo:infra` | reads the file; Terraform makes or removes a VM, or only shows a plan |
| `demo:socle` | reads Terraform's state again and prepares the VMs that exist; nothing in mode `plan` |
| `demo:deployer` | puts the **same** release on them and checks each front; nothing in mode `plan` |

The file is what `demo:lancer` writes, with more lines:

| Line | What it means |
| --- | --- |
| `APP_MODE=plan` or `appliquer` | look only, or act ("appliquer" is French for "apply") |
| `APP_VMS=2` | how many VMs to have |
| `APP_RETIRER_VM=1` | one VM may be removed ("retirer" = "take away") |
| `APP_DATE=…` | when it was decided, in seconds: after ten minutes the decision is refused |

**A run that keeps** ends there: mode `plan`, and nothing moves. Most runs are like that.

**A doubt decides nothing.** Prometheus is silent, one VM has no number, GitLab does not give the state, the site does
not answer: the job prints `NOTHING IS DECIDED: …` with the reason, turns red and leaves no file. The three other jobs
do not start. The next run, ten minutes later, tries again.

> **Cheatsheet — step 5**
> - 📄 **`lancer.env`:** the decision, from one job to the next
> - 🔴 **Red `demo:autoscale`:** nothing changed; read its last line
> - ✅ **Remember:** no answer is never read as "no load"

---

## Step 6 — One more VM

Two VMs, and the load rises:

```text
  Prometheus 10.10.0.10:9090: 2 VMs up, 80.0 % busy over 10 min
15:23:40    80.0 % busy  2 VMs up  -> scale up to 3
  lancer.env: APP_LAB=demo · APP_MODE=appliquer · APP_VMS=3 · APP_DATE=1767367420
```

Then the chain is the one of [Step 6 of the other guide](SCALE-VMS.md#step-6---demolancer-the-vms-are-born-then-filled):
the VM is cloned, prepared, filled; pfSense sees its two places answer, and sends visitors. Nobody touches pfSense.

**Count the time.** Up to 10 minutes of measure, up to 10 minutes until the next run, then the minutes a VM takes: a
sudden rush is not caught by this. For a rush you know (a sale, an exam), do not wait for the load: raise `min_vms`
to `3` the day before and merge: the next run brings the third VM. Put it back afterwards.

**The ceiling.** With three VMs up and more wanted, the log says `keep 3 (5 wanted: the ceiling)`. Nothing else warns
you. Seen often, it means: more room is needed ([Step 8 of the other guide](SCALE-VMS.md#step-8--change-the-number-later)).

**A new VM has a new identity.** The next time you type `ssh prod-3` on `applab`, SSH says
`REMOTE HOST IDENTIFICATION HAS CHANGED`. It is right: the address is the same, the machine is another. Only when you
know the autoscaler made that VM again: `ssh-keygen -R 10.10.0.33`, then connect again.

> **Cheatsheet — step 6**
> - ⬆️ **`scale up to 3`** → infra → socle → deployer → places UP
> - 🧱 **`… wanted: the ceiling`**: ask for more room
> - ✅ **Remember:** a known rush is prepared by a person: `min_vms: 3` the day before

---

## Step 7 — One VM less: allowed, emptied, removed

```text
  Prometheus 10.10.0.10:9090: 3 VMs up, 26.0 % busy over 10 min
  last 30 min: low load for 30 min · 3 VMs, unchanged for 30 min
21:43:40    26.0 % busy  3 VMs up  -> scale down to 2
  lancer.env: APP_LAB=demo · APP_MODE=appliquer · APP_VMS=2 · APP_RETIRER_VM=1 · APP_DATE=1767390220
```

Before the 30 minutes are over, the line says how far it is: `low load for 20 min of 30 min: keep 3`.

**1. The plan guard lets one delete pass.** `scripts/tf-plan-guard.py` reads the plan. For an autoscaler's launch it
accepts one thing: a plain delete of the newest VM, `module.instance[2]` when two must stay. Everything else needs a
person: `app-demo` (number 0, the database), two VMs at once, a VM destroyed to be made again, a change of size.

```text
module.instance[2].vsphere_virtual_machine.vm: delete, the newest VM: allowed (APP_RETIRER_VM)
```

In **your** launches the guard is as strict as before: every delete stops the job.

**2. The VM is drained**: emptied of its visitors. `ansible/drain.yml` runs on `app-demo-3` only:

| Moment | What happens |
| --- | --- |
| at once | its firewall refuses every **new** connection to its fronts. Requests already open go on |
| a few seconds later | pfSense has knocked three times without an answer: the two places are DOWN, no new visitor comes |
| 10 to 60 seconds | the job waits until no visitor's connection is left, 60 seconds at most |

```text
===== Ansible: drain app-demo-3 =====
app-demo-3 drained: pfSense sends it no visitor; 0 open connections after 14 s
```

**Its limit, plainly.** The door closes to pfSense's health check and to visitors at the same moment. During the few
seconds before pfSense gives up on the VM, it still sends it a share of the **new** visitors. Those knock on a closed
door: they wait, some perhaps for many seconds, and a few may end with an error. It is short, and it comes at a calm
hour, but it is not zero. A drain without that gap needs the front to say "I am leaving" while it still serves, or
pfSense to be told first; this lab changes neither.

**3. Terraform removes the VM**: it shuts the VM down, then deletes it. `app-demo-3` kept nothing, so nothing is lost.

**If something fails on the way**, the VM stays and serves. The drain fails: `app-demo-3 is not drained: nothing is
removed.` The apply fails: the door opens again. The job is cancelled half way: a timer on the VM opens the door after
15 minutes.

**An old decision is refused.** Someone clicks **Retry** in the morning on yesterday evening's `demo:infra`:

```text
MODE INCONNU : RIEN N'EST APPLIQUÉ (the autoscaler's decision is 612 minutes old, 10 at most: the next run decides again)
```

("mode unknown: nothing is applied".) Without this, last night's calm would remove a VM in the morning rush.

**No alarm.** `HostSilent` shouts when a VM stops sending. A removal is not a silence: `app-demo` says that
`app-demo-3` must not be there (`app_vm_expected` is `0`), and the alert leaves it alone. If `app-demo-2` falls
silent, it still shouts. Why not a "silence" in Alertmanager? Someone would have to end it when the VM comes back;
forgotten, it would hide a real failure.

> **Cheatsheet — step 7**
> - ✂️ **Removed:** the newest VM, one, never `app-demo`
> - 🚪 **Drain:** no new visitor, the open requests finish, 60 s at most
> - ⌛ **Older than ten minutes:** refused
> - ✅ **Remember:** first the visitors leave, then the VM

---

## Step 8 — What it repairs, and what waits for you

**It repairs a chain that stopped half way.** The VM was made, then the socle failed: Terraform has three VMs, two
serve. The next run sees it and starts the chain again, with the same number:

```text
15:33:41  2 of 3 VMs up  -> keep 3, again: app-demo-3 not ready
```

If the cause is still there, it fails again every ten minutes. That is your sign to look.

**It never launches a release.** You merged `release: 1.3.0` and did not click ▸ `demo:lancer` yet. The chain would
deploy 1.3.0, at night, with nobody watching. So the program compares first: what the site serves (its page
`/versions`), and the fingerprint of your last launch.

```text
15:43:41    80.0 % busy  2 VMs up  -> keep 2: a release waits for a person: 1.3.0 (not done: scale up to 3)
```

The same for any other change merged and not launched (`replicas`, a playbook, a compose file):
`a change of the lab's settings waits for a person`. **So launch soon after you merge**: until then nothing scales.
One gap: a change of `site.env` is not in the fingerprint.

**Your own launch keeps the number.** ▸ `demo:lancer` deploys on the VMs that exist at that moment. If the
autoscaler has gone down to two, your release does not bring back the third.

**What stops it until a person acts** (`demo:autoscale` is red, every ten minutes):

| The last line says | Do |
| --- | --- |
| `Terraform will destroy app-demo-3 and make it again: …` | a creation stopped half way, and Terraform marked that VM. Untick **Activated** in the schedule. In a new pipeline ▸ `demo:lancer` with `PLAN_SEULEMENT=1`: read the plan. If it touches only that VM, and **never `app-demo`**, a new pipeline and ▸ `demo:lancer` with `PROD_REPLACE_VM=1`. Tick **Activated** again |
| `4 VMs exist, more than max_vms (3): a person looks` | someone lowered `max_vms`: put it back, let the autoscaler go down, then lower it |
| `Prometheus knows no VM that serves: …` | the monitoring or the whole site is down |

> **Cheatsheet — step 8**
> - 🔧 **Repairs:** a VM that exists and does not serve gets the chain again
> - ✋ **Waits for you:** a release, a setting, a VM to be made again
> - ✅ **Remember:** merge, then launch soon: between the two, nothing scales

---

## Step 9 — Stop it, change it

| You want | Do |
| --- | --- |
| Stop it now | 📍 **Build › Pipeline schedules**, the pencil, untick **Activated**, save. A pipeline that already runs goes on: 📍 **Build › Pipelines**, **Cancel** it if you must |
| Stop it for good | delete the schedule; set `vms` to the number of VMs that run now, delete the line `autoscale: on`, merge, then ▸ `demo:lancer` |
| Never fewer than three | `min_vms: 3`, merge. The next run obeys, no launch needed |
| Another target or calm | `--target`, `--cooldown` in `ci/labo.yml`, merge. No launch needed |
| See it act without a rush | lower `--target` to just under today's load, merge, wait for a run. Put it back afterwards |
| A higher ceiling | [Step 8 of the other guide](SCALE-VMS.md#step-8--change-the-number-later), then ▸ `demo:lancer` |

⚠️ **Set `vms` before you delete `autoscale: on`.** Without the line, `vms` is again the number wanted. With `vms: 3`
and two VMs, your next launch makes one. With `vms: 2` and three VMs, the guard stops the launch.

> **Cheatsheet — step 9**
> - ⏸️ **Stop:** untick **Activated**
> - 🎚️ **Tune:** `--target`, `--cooldown` in `ci/labo.yml`
> - ✅ **Remember:** before going back by hand, write the real number in `vms`

---

## Step 10 — Everything on one page

**The order**

1. [Scaling on vSphere](SCALE-VMS.md) done: three VMs, six places.
2. The two questions on the Query page answer for every VM (Step 2).
3. `autoscale: on`, merge; once ▸ `ops:apply`, once ▸ `demo:lancer` (Step 3).
4. The schedule `*/10 * * * *`, `AUTOSCALE=demo`, `PLAN_SEULEMENT=1`; read its decisions for a day (Step 4).
5. Delete `PLAN_SEULEMENT` (Step 4).

**What the last lines mean**

| `demo:autoscale` says | It means |
| --- | --- |
| `keep 3` | nothing to do |
| `keep 3 (5 wanted: the ceiling)` | more would help, no room |
| `low load for 20 min of 30 min: keep 3` | one VM less, soon |
| `3 VMs for 20 min of 30 min: keep 3` | the load is low, but the VMs changed 20 minutes ago |
| `scale up to 3`, `scale down to 2` | the chain acts now |
| `keep 3, again: app-demo-3 not ready` | the chain repairs |
| `keep 2: … waits for a person …` | click ▸ `demo:lancer` |
| `NOTHING IS DECIDED: …` | a doubt; nothing changed |

> **Cheatsheet — the three rules of VMs that come and go**
> - 📏 **Measure, then decide:** up fast, down slowly, between a floor and a ceiling
> - 🛑 **A doubt decides nothing**
> - 👤 **The number is the program's; the release is a person's**

---

## Words

| Word | Meaning |
| --- | --- |
| Autoscaler | A program that changes the number of machines from a measure |
| Schedule (cron) | GitLab starts a pipeline at fixed times. `*/10 * * * *`: at every minute that 10 divides |
| Target | How busy one VM should be: 60 % |
| Calm, cooldown | The 30 minutes of low load before a VM leaves |
| Flapping | A VM that leaves and comes back again and again |
| Drain | To empty a machine of its visitors before stopping it |
| Plan guard | `scripts/tf-plan-guard.py`: reads Terraform's plan and stops what a person must decide |
| Fingerprint | A short code computed from files: one letter changes, and the code is another |
| Tainted | Terraform's mark on an object it will destroy and make again |

---

## Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| The hour passes and no scheduled pipeline appears, or it has no job | the variable is missing or misspelt | `AUTOSCALE` = `demo`, the folder's name in `clients/` |
| ``no line `autoscale: on` …: nothing to decide`` | the line was not merged on `main` | Step 3 |
| `keep 2: no launch is known yet: a person clicks demo:lancer once` | nobody launched since `autoscale: on` | ▸ `demo:lancer`, once |
| `keep 2: a release waits for a person` for hours | merged, never launched | ▸ `demo:lancer`, or put the old release back |
| `demo:autoscale` works, `demo:infra` fails on the state's lock | the schedule's owner is not a Maintainer | a Maintainer edits the schedule and takes ownership |
| `HostSilent` for `app-demo-3` after a removal | ▸ `ops:apply` was not clicked after the merge; or `autoscale: on` was deleted less than a day after the removal | click it once; or wait: it ends by itself 24 hours after the removal |
| Terraform: no permission to delete the VM | the role lacks **Remove** | [The lab's sites](CLOUD.md), Step 6: the role `terraform-lab` |
| An e-mail every ten minutes | a red run tells the schedule's owner each time | Step 8's table; untick **Activated** while you repair |
| The chain takes longer than ten minutes | the next run waits its turn, measured during the change | nothing: a decision of the same number changes nothing, and an old one is refused |
| **Retry** on an old `demo:deployer` is refused | GitLab does not let an older deployment replace a newer one | a new pipeline, ▸ `demo:lancer` |
| `ssh prod-3`: `HOST IDENTIFICATION HAS CHANGED` | the VM was made again | Step 6 |
| The clock in the log is not yours | the job's container works in UTC | expected |

---

## What was tested, and what was not

On the PC, on 25 December 2026: offline tests, and Terraform on **a vSphere simulator** (`vcsim`). No real vSphere, no
pfSense, no GitLab, no Prometheus, and no playbook run on a VM.

- `scripts/test-autoscale-vms.py` (54 tests): the rule and its edges; the answers of GitLab, Prometheus and the site,
  good, partial, late or false, from a small server on the PC itself; the file `lancer.env` and what is refused in it; the age of a
  decision; the plan guard, in both directions; the order drain, then apply, and what happens when one fails; which jobs
  a scheduled pipeline has, read in the pipeline's files; the drain's firewall and its wait, on an invented list of connections.
- The lab's older tests, still passing. The rendered firewall rules, also a leaving VM's, passed `nft --check`.
- On the simulator, eleven plans of Terraform read by the plan guard, each with the answer this guide gives: two VMs, then
  three; one VM less refused to a person, allowed to the autoscaler, once drained; two VMs less at once refused; a damaged VM
  left to a person. `autoscale-vms.py demo --count` read the right number in Terraform's state, before a removal, after
  it, and with a damaged VM. In the
  scratch copy, three settings that the simulator does not know were changed; it says nothing of a VM's start or of any time.
- Ansible's `--syntax-check` of the four playbooks, `drain.yml` included.
- The alerts, `tests/autoscale-vms/rules.test.yml`, with Prometheus' own tool, `promtool`: a VM removed on purpose raises
  none, a VM that falls silent raises its own. With the rules of before this guide, the same test fails. The job
  `replicas:validate` runs it.

Not tested, for a real run: a real schedule and its owner's rights; the job's token on the state; Prometheus' real
numbers; one VM really drained, how many visitors wait and for how long; the VM really deleted; every time.

---

## In a real project

| In this guide | In a real project | Why |
| --- | --- | --- |
| A pipeline every ten minutes | A service that watches all the time (a cloud's autoscaling group, Kubernetes) | It reacts in a minute, not in twenty |
| One measure, the CPU | Several: requests per second, waiting time, a queue | A site may be slow with an idle CPU |
| A VM installs itself in minutes | An image that is ready to serve | One minute less is a visitor kept |
| The leaving VM closes its door, pfSense notices | The load balancer is told first, then the machine stops | No visitor waits |
| The database on `app-demo` counts in the average | The database on a machine of its own | The average then speaks of the copies only |
| A person prepares a known rush | The same, with a planned rule ("three VMs on Monday at 8") | The load does not warn |

The rules stay: a floor and a ceiling, up fast and down slowly, a doubt decides nothing, and a person launches the
releases.
