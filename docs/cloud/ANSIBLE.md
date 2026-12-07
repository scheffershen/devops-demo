# Ansible for beginners: from zero to the lab's VMs

**English** · [中文](ANSIBLE.zh.md) · Cheatsheet: [ANSIBLE-CHEATSHEET.md](ANSIBLE-CHEATSHEET.md) · Before this: [Terraform for beginners](TERRAFORM.md) · Back to [The lab's sites on vSphere](CLOUD.md)

Terraform creates the lab's VMs empty: an Ubuntu with one user, `deploy`, and nothing else
([Terraform for beginners](TERRAFORM.md)). Then a job runs **Ansible**. It logs in to the VM over SSH, installs
Docker, starts the VM's own MySQL with a backup every night, starts the monitoring agent, and later deploys each
release of the site. Nobody installs anything on those VMs by hand. This page explains Ansible from zero. You learn
what it is, what it is for, how to write a playbook yourself, and what every line means. Then you read, line by line,
the real playbooks of `repos/deploy-cloud/ansible/` that prepare the lab's VMs and deploy the site on them.

To follow Steps 1 to 9 you need no Ansible knowledge, and no VM: you practise on your own PC with a playbook that
writes a few files into one folder, nothing more. Steps 10 to 13 read the lab's files; open the folder
`repos\deploy-cloud\ansible` in your editor and keep it next to this page.

| Step | You learn | You do |
| --- | --- | --- |
| 1 | what Ansible is, what it is for, and where it runs on vSphere | read |
| 2 | the twelve words of Ansible | read |
| 3 | how to get Ansible on your PC | Docker, or WSL / Linux |
| 4 | how a playbook is written, line by line | write your first playbook |
| 5 | how to run it: check, run, run again | run it |
| 6 | how to read a run, and its errors | break it on purpose |
| 7 | idempotence: why a second run changes nothing | find a task that lies |
| 8 | variables, facts, templates, loops, conditions, secrets | add six tasks |
| 9 | inventory, SSH and `become`: reaching real machines | read |
| 10 | the lab's `socle.yml`, line by line | read |
| 11 | the lab's `tasks/` and `templates/`, line by line | read |
| 12 | the lab's `deployer.yml` and `ops.yml`, line by line | read |
| 13 | how a pipeline job runs Ansible | read |
| 14 | the mistakes every beginner makes | keep it for later |
| 15 | everything on one page | the [cheatsheet](ANSIBLE-CHEATSHEET.md) |

**How to read this page.** The pictures move: dots travel along the arrows and replay the story. Each picture says
at its bottom what its colours mean. Tables named **Line** point at the line numbers your editor shows. Each command
block says where it runs. Each step ends with a **cheatsheet** box; Step 15 and the
[cheatsheet page](ANSIBLE-CHEATSHEET.md) gather them.

**What was tested.** Steps 4 to 8 were run for real, with ansible-core 2.17 in the Docker image of Step 3: every
output on this page comes from those runs. The lab's three playbooks pass `ansible-playbook --syntax-check` in the
same image. They did not run against a VM on vSphere (see [The lab's sites](CLOUD.md), "What was tested").

---

## Step 1 — What Ansible is, and what it is for

**Without Ansible**, a new server is a list of commands typed over SSH: `sudo apt install docker.io`, make a folder,
copy a file, write a password into a settings file, start a container. Next month someone must prepare a second
server *exactly the same*, and finds the list half out of date. Nobody can review what was typed, and nobody can tell
whether a server still looks like the list.

**With Ansible**, you write in a text file, a **playbook**, **the state the machine must be in**: "the package
`docker.io` is present", "the folder `/opt/app` exists, belongs to `deploy`, mode `0750`", "the MySQL container is
started". Ansible logs in to the machine over SSH, checks each line, and changes **only what is not true yet**. Like
Terraform, it is **infrastructure as code**: the playbooks live in git, and a change to a server is a commit someone
can read before it happens.

![Ansible in one picture: you describe the state of a machine, it gets there over SSH](../diagrams/ans-01-idea.svg)

Four ideas make Ansible what it is:

| Idea | In plain words | What it gives you |
| --- | --- | --- |
| **Agentless** | nothing to install on the machines but Python, which Ubuntu already has; Ansible talks to them over plain SSH | a VM fresh from Terraform can be prepared at once |
| **Declarative tasks** | most tasks describe a state (`state: present`), not a command | the same playbook works on a new VM and on an old one |
| **Idempotent** | a second run on a machine that is already right changes nothing, and says `changed=0` | a pipeline can run it at every push, safely |
| **In order, top to bottom** | the tasks run one after the other, in the order you wrote them | easy to read: a playbook reads like a checklist |

**Terraform or Ansible?** They answer two different questions, and the lab uses both, one after the other
([The lab's sites, Step 9](CLOUD.md#step-9--how-a-vm-is-born-terraform-cloud-init-ansible)):

| | Terraform | Ansible |
| --- | --- | --- |
| Its question | "which machines must exist?" | "what must be inside each machine?" |
| It talks to | an API: vCenter | each machine, over SSH |
| It remembers | a **state** file, kept in GitLab | nothing: it looks at the machine at every run |
| Its files | `.tf`, in HCL | `.yml` playbooks, in YAML |
| In the lab | clones the VM `app-staging` or `app-demo` | `socle.yml` installs Docker, MySQL, the backup, the agent; `deployer.yml` deploys a release |

**Ansible is a program, not a server.** Like Terraform, it is a command-line program: `ansible-playbook` starts, does
the work, prints a summary, and stops. Nothing of it stays running, on any machine.

**Where Ansible runs on vSphere: on `applab`, and only during a job.** It is installed on **no** VM. The jobs that
need it use the image `hashicorp/terraform:1.9` and add Ansible to it at the start of the job (`apk add ansible-core`).
The lab's runner, on `applab`, starts that container; Ansible, inside it, logs in **over SSH** to the VM it prepares.

| VM on vSphere | Has Ansible? | Its part in a run of Ansible |
| --- | --- | --- |
| `applab` (`10.10.0.10`) | **yes, during a job**, in a container deleted afterwards | runs `ansible-playbook`; logs in to the VMs over SSH as `deploy` |
| `app-staging`, `app-demo` | no | receive SSH; Ansible sends each task there and runs it with `sudo` |
| `applab`, for `ops:apply` | (the same container) | the monitoring VM is `applab` itself: the job logs in to its own VM |
| the company GitLab | no | holds the playbooks (git) and the secrets (CI/CD variables) |
| `pfsense` | no | not on the SSH path (`applab` and the VMs share the private network `10.10.0.0/24`); the last check of `deployer.yml` goes through it, like a visitor |

> **Cheatsheet — step 1**
> - 📜 **Ansible:** you describe the state of a machine in a playbook; it gets there over SSH
> - 🔁 **Idempotent:** a second run on a right machine = `changed=0`
> - 🧩 **Split of work:** Terraform makes the VM; cloud-init names it; Ansible fills it
> - 🖥️ **A program, not a server:** on vSphere it runs on `applab`, in the job's container, and only during the job

---

## Step 2 — The twelve words of Ansible

| Word | Meaning | Example in the lab |
| --- | --- | --- |
| **control node** | the machine Ansible runs on | the job's container on `applab` |
| **managed node** (host) | a machine Ansible prepares | `app-staging`, `app-demo` |
| **inventory** | the list of managed nodes: name, address, user, key | `inventory.ini`, one line, written by the job |
| **playbook** | a YAML file: a list of plays | `ansible/socle.yml` |
| **play** | one block of a playbook: "on these hosts, run these tasks" | `- name: Socle of a VM` |
| **task** | one step of a play: one call of a module | `Install Docker CLI, Compose and tools` |
| **module** | the tool a task uses: `apt`, `copy`, `file`, `template`, `command`… | `ansible.builtin.apt` |
| **become** | run the task as `root`, with `sudo` | `become: true` |
| **facts** | what Ansible reads about a machine: OS, version, addresses | `ansible_distribution` = `Ubuntu` |
| **variable** | a value with a name, used as `{{ name }}` | `db_name`, `ops_ip`, given with `-e` |
| **template** | a file with `{{ }}` holes, filled by Ansible (Jinja2) | `templates/env.j2` |
| **changed / ok** | "this task changed something" / "it was already right" | `PLAY RECAP … changed=0` |

Two more you meet in other projects, not in the lab: a **role** is a folder of tasks, templates and defaults reused
by several playbooks; a **handler** is a task run only when another one reports `changed` (the lab does the same with
`register` and `when`, Step 11).

> **Cheatsheet — step 2**
> - 🖥️ **control node** runs Ansible · **managed node** receives SSH
> - 📋 **inventory** = which machines · **playbook** = list of **plays** · **play** = hosts + **tasks**
> - 🧰 **task** = one **module** call · **become** = `sudo`
> - 🔤 **variables** `{{ x }}` · **facts** = read from the machine · **template** = file with holes

---

## Step 3 — Get Ansible on your PC

**Ansible does not run on Windows itself.** On Windows, use Docker (way A) or WSL (way B). On a Linux PC or VM, way B.

**Way A — with Docker Desktop, the same Alpine and Ansible as the pipeline.** On **your Windows PC**, in PowerShell,
build once a small image with Ansible and an SSH client:

```powershell
"FROM alpine:3.20`nRUN apk add --no-cache ansible-core openssh-client" | docker build -t ansible-lab -
```

Then define a short command `ans`, which runs a command of that image in the current folder:

```powershell
function ans { docker run --rm -it -e ANSIBLE_CONFIG=/work/ansible.cfg -e LAB_SECRET -v "${PWD}:/work" -w /work ansible-lab @args }
```

```powershell
ans ansible --version
```

```text
ansible [core 2.17.0]
  config file = None
  …
  python version = 3.12.…
  jinja version = 3.1.…
```

The function lasts until you close PowerShell. Everywhere below, if you chose way A, type `ans` in front of the
commands (`ans ansible-playbook hello.yml`). `-e ANSIBLE_CONFIG=…` is explained in Step 4, `-e LAB_SECRET` in Step 8.

**Way B — install it, in WSL or on Linux.** In **WSL (Ubuntu)** or on **an Ubuntu machine**:

```bash
sudo apt update && sudo apt install -y ansible-core
ansible --version
```

In a folder under `/mnt/c/…` (your Windows disk, seen from WSL), also type `export ANSIBLE_CONFIG=$PWD/ansible.cfg`
in the folder of the exercise, for the reason of Step 4.

**Your editor.** In VS Code, install the extension **Ansible** (by Red Hat): it colours playbooks, completes module
names and arguments, and underlines mistakes. Set the language of `.yml` files to **Ansible** at the bottom right.

> **Cheatsheet — step 3**
> - 🪟 **Windows:** no Ansible on Windows itself: Docker or WSL
> - 🐳 **Docker:** image `alpine:3.20` + `apk add ansible-core openssh-client`, then `docker run … ansible-lab ansible-playbook …`
> - 🐧 **Ubuntu / WSL:** `sudo apt install ansible-core`
> - ✅ **Check:** `ansible --version` shows `core 2.1x`

---

## Step 4 — Your first playbook, line by line

You write a playbook that prepares **one machine: the computer Ansible runs on** (in way A, the throwaway container).
It creates a folder `out/` in the exercise folder, writes a file in it, and asks the system its name. It touches
nothing outside `out/`, needs no account, and shows every idea you need for the lab's VMs.

On **your PC**, make a folder and open it:

```powershell
mkdir $HOME\ansible-hello; cd $HOME\ansible-hello
```

You create three files in it.

**1. `ansible.cfg`: the settings of Ansible for this folder.**

```ini
[defaults]
inventory = inventory.ini
interpreter_python = auto_silent
callback_result_format = yaml
retry_files_enabled = False
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `[defaults]` | a section of the file, in INI format |
| 2 | `inventory = inventory.ini` | the inventory to use when the command does not give one with `-i` |
| 3 | `interpreter_python = auto_silent` | find Python on the machine by itself, without a warning about it |
| 4 | `callback_result_format = yaml` | print results as YAML, easier to read than JSON |
| 5 | `retry_files_enabled = False` | do not write a `.retry` file after a failure |

**Why `ANSIBLE_CONFIG`?** Ansible reads `ansible.cfg` from the current folder only if that folder is not writable by
everyone. A folder shared from Windows (Docker's `/work`, WSL's `/mnt/c`) is, and Ansible then says
`[WARNING]: Ansible is being run in a world writable directory (/work), ignoring it as an ansible.cfg source` and
uses none of the lines above. The variable `ANSIBLE_CONFIG` names the file directly: then it is always read. The lab's
jobs do the same (Step 13).

**2. `inventory.ini`: which machines.**

```ini
# The machines of this exercise: one, the computer Ansible runs on.
[lab]
localhost ansible_connection=local
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `# The machines …` | a comment |
| 2 | `[lab]` | a **group** named `lab`. A playbook can target a group by its name |
| 3 | `localhost ansible_connection=local` | one machine, named `localhost`. `ansible_connection=local`: do not use SSH, run here. A real machine has `ansible_host=` (its address) instead (Step 9) |

**3. `hello.yml`: the playbook.** YAML is strict about spaces: **two spaces per level, never a tab**.

```yaml
# My first playbook: a folder, a file, a question. Nothing outside the folder out/ is touched.
- name: My first play
  hosts: lab
  gather_facts: true
  vars:
    out_dir: "{{ playbook_dir }}/out"
    greeting: Hello

  tasks:
    - name: Create the folder out
      ansible.builtin.file:
        path: "{{ out_dir }}"
        state: directory
        mode: "0755"

    - name: Write hello.txt
      ansible.builtin.copy:
        dest: "{{ out_dir }}/hello.txt"
        content: "{{ greeting }}, {{ inventory_hostname }}!\n"
        mode: "0644"

    - name: Ask the system its name
      ansible.builtin.command: uname -sr
      register: kernel
      changed_when: false

    - name: Say what we learned
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_distribution }} {{ ansible_distribution_version }}, kernel {{ kernel.stdout }}"
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `# My first playbook…` | a **comment**: Ansible skips everything after `#` |
| 2 | `- name: My first play` | the `-` starts an **item of a list**: a playbook is a list of **plays**. `name` is what the run prints |
| 3 | `hosts: lab` | on which machines: the group `lab` of the inventory. `all` would mean every machine |
| 4 | `gather_facts: true` | first read the **facts** of each machine (OS, version, addresses). They become variables: `ansible_distribution`, … |
| 5 | `vars:` | variables of this play |
| 6 | `out_dir: "{{ playbook_dir }}/out"` | `{{ }}` is **Jinja2**: the expression inside is replaced by its value. `playbook_dir` is the playbook's folder. A value that starts with `{{` must be in quotes |
| 7 | `greeting: Hello` | a plain text value; quotes are optional here |
| 9 | `tasks:` | the list of tasks, run in order, top to bottom |
| 10 | `- name: Create the folder out` | a **task**. Its name is printed: write it as a sentence |
| 11 | `ansible.builtin.file:` | the **module**, by its full name (FQCN: collection `ansible.builtin`, module `file`). `file` manages folders, files' owners and modes, links |
| 12–14 | `path: …`, `state: directory`, `mode: "0755"` | the **arguments** of the module: "this path must be a folder, mode `0755`". A state, not a command. Put modes in quotes: `0755` unquoted is read as a number |
| 16–20 | `ansible.builtin.copy:` … `dest`, `content`, `mode` | "this file must exist with this content". `copy` writes `content` (or copies a file `src`) and reports `changed` only when the content or the mode differs |
| 19 | `"{{ greeting }}, {{ inventory_hostname }}!\n"` | two variables in one text; `inventory_hostname` is the machine's name in the inventory: `localhost` |
| 22–23 | `ansible.builtin.command: uname -sr` | run a command on the machine. Short form: the command right after the module's name |
| 24 | `register: kernel` | keep the result of this task in a variable `kernel`: `kernel.stdout`, `kernel.rc`, `kernel.stdout_lines`… |
| 25 | `changed_when: false` | this command only reads: never report it as `changed` (Step 7 shows why it matters) |
| 27–29 | `ansible.builtin.debug:` + `msg:` | print a message in the run. Here, one fact and the result kept on line 24 |

![Reading a playbook, piece by piece](../diagrams/ans-03-anatomy.svg)

**Three rules of YAML you just used.** A `-` starts an item of a list; `key: value` is a pair, with one space after
the `:`. Indentation decides what belongs to what: the arguments of `file` are two spaces further in than `file:`.
And a value that holds `{{`, a `:`, or a leading zero must be in double quotes.

> **Cheatsheet — step 4**
> - 📁 **Three files:** `ansible.cfg` (settings), `inventory.ini` (machines), `hello.yml` (playbook)
> - 🧱 **Play:** `- name`, `hosts`, `vars`, `tasks` · **Task:** `- name` + one module + its arguments
> - 🔤 **Jinja2:** `"{{ variable }}"`, in quotes · `register:` keeps a result
> - ⚠️ **YAML:** two spaces per level, never a tab; modes in quotes: `"0644"`

---

## Step 5 — Run it: look, check, run, run again

![What ansible-playbook does, from your command to the PLAY RECAP](../diagrams/ans-02-run.svg)

All the commands below run on **your PC**, in the folder `ansible-hello` (with `ans` in front in way A). The outputs
come from ansible-core 2.17.0 in the image of Step 3; your kernel and versions will differ.

**1. Is the configuration read?** The second line must name your file:

```text
$ ansible --version
ansible [core 2.17.0]
  config file = /work/ansible.cfg
```

**2. Which machines?**

```text
$ ansible-inventory --graph
@all:
  |--@ungrouped:
  |--@lab:
  |  |--localhost
```

`all` holds every machine; `ungrouped` holds those of no group.

**3. Can Ansible reach them?** An **ad hoc command** runs one module, without a playbook. The module `ping` logs in
and checks Python answers; it is not the network `ping`.

```text
$ ansible all -m ansible.builtin.ping
localhost | SUCCESS =>
    ansible_facts:
        discovered_interpreter_python: /usr/bin/python3.12
    changed: false
    ping: pong
```

**4. Is the playbook well written?** Two checks that touch no machine:

```text
$ ansible-playbook hello.yml --syntax-check

playbook: hello.yml
```

`ansible-playbook hello.yml --list-tasks` prints the names of the tasks, in order.

**5. What would it do? `--check --diff`.** **Check mode** asks each module "what would you change?" and changes
nothing. `--diff` shows the difference, line by line.

```text
$ ansible-playbook hello.yml --check --diff

PLAY [My first play] ***********************************************************

TASK [Gathering Facts] *********************************************************
ok: [localhost]

TASK [Create the folder out] ***************************************************
--- before
+++ after
@@ -1,3 +1,3 @@
     path: /work/out
-    state: absent
+    state: directory

changed: [localhost]

TASK [Write hello.txt] *********************************************************
--- before
+++ after: /work/out/hello.txt
@@ -0,0 +1 @@
+Hello, localhost!

changed: [localhost]

TASK [Ask the system its name] *************************************************
skipping: [localhost]

TASK [Say what we learned] *****************************************************
ok: [localhost] =>
    msg: 'localhost runs Alpine 3.20.10, kernel '

PLAY RECAP *********************************************************************
localhost                  : ok=4    changed=2    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```

Look at the third task: `skipping`. A `command` cannot say what it *would* do, so check mode does not run it, and
`kernel.stdout` is empty in the last message. Check mode is a good preview, not a proof.

**6. Run it.**

```text
$ ansible-playbook hello.yml
…
TASK [Create the folder out] ***************************************************
changed: [localhost]

TASK [Write hello.txt] *********************************************************
changed: [localhost]

TASK [Ask the system its name] *************************************************
ok: [localhost]

TASK [Say what we learned] *****************************************************
ok: [localhost] =>
    msg: localhost runs Alpine 3.20.10, kernel Linux 6.6.87.2-microsoft-standard-WSL2

PLAY RECAP *********************************************************************
localhost                  : ok=5    changed=2    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

Open `out\hello.txt`: it says `Hello, localhost!`. In way A the machine is the container: Alpine Linux, on the kernel
of Docker Desktop (WSL2).

**7. Run it again.** Same playbook, same machine:

```text
$ ansible-playbook hello.yml
…
PLAY RECAP *********************************************************************
localhost                  : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

`changed=0`: the folder and the file were already right, so nothing was done. That is **idempotence**. The lab's job
`infra:staging` runs `socle.yml` at every push on `main` for that reason: after the first time, it checks everything
and changes nothing.

> **Cheatsheet — step 5**
> - 🔍 **Look:** `ansible --version` (config file) · `ansible-inventory --graph` · `ansible all -m ansible.builtin.ping`
> - 🧪 **Check the text:** `--syntax-check` · `--list-tasks`
> - 👀 **Preview:** `--check --diff`; a `command` is skipped there
> - ▶️ **Run:** `ansible-playbook hello.yml`; again → `changed=0`

---

## Step 6 — Reading a run, and its errors

Each task prints one word per machine. Learn the five words, then the last block, `PLAY RECAP`.

![Reading a run: the word in front of each task](../diagrams/ans-04-recap.svg)

| In `PLAY RECAP` | Counts the tasks that… |
| --- | --- |
| `ok=` | ran, **including** those that changed something |
| `changed=` | changed something |
| `unreachable=` | could not even log in (counted per host: the play stops for it) |
| `failed=` | failed (the play stops for that host) |
| `skipped=` | did not run: a `when:` was false, or a command in check mode |
| `rescued=`, `ignored=` | failed, but a `rescue:` block or `ignore_errors: true` took over (not used in the lab) |

A run **fails** (exit code not 0, so a job fails) when `failed` or `unreachable` is above 0. To see more, add `-v`
(each task's result), `-vv`, or `-vvv` (the SSH connection itself).

**Break it on purpose.** Three mistakes, each tried in a copy of `hello.yml`; read what Ansible says.

*A typo in a variable* (`{{ greting }}` instead of `{{ greeting }}`):

```text
fatal: [localhost]: FAILED! =>
    msg: |-
        The task includes an option with an undefined variable. The error was: 'greting' is undefined

        The error appears to be in '/work/bad.yml': line 16, column 7, but may
…
localhost                  : ok=2    changed=0    unreachable=0    failed=1    skipped=0    rescued=0    ignored=0
```

The tasks before it ran (`ok=2`); this one failed; those after it did not run.

*A typo in a module* (`ansible.builtin.copi`): Ansible stops **before** running anything.

```text
ERROR! couldn't resolve module/action 'ansible.builtin.copi'. This often indicates a misspelling, missing collection, or incorrect module path.

The error appears to be in '/work/bad.yml': line 16, column 7, but may
be elsewhere in the file depending on the exact syntax problem.
```

*Two spaces missing* (`mode:` at the level of `copy:` instead of under it):

```text
ERROR! conflicting action statements: ansible.builtin.copy, mode
```

Ansible read `mode` as a second module in the same task. The line number points at the task: look at the indentation
of its lines.

> **Cheatsheet — step 6**
> - 📖 **Words:** `ok` · `changed` · `skipping` · `failed` · `unreachable`
> - 🧮 **PLAY RECAP:** read `failed=` and `unreachable=` first
> - 🔎 **More detail:** `-v`, `-vv`, `-vvv`
> - 🧭 **Errors:** `is undefined` = a variable · `couldn't resolve module` = a name · `conflicting action statements` = indentation

---

## Step 7 — Idempotence: why a second run changes nothing

Modules like `file`, `copy`, `apt`, `user` **look first, then act**: `apt` with `state: present` installs a package
only if it is missing. That is why the second run of Step 5 said `changed=0`.

`command` and `shell` cannot look: they run what you give them, and Ansible cannot know whether that changed
anything. So, by default, **a command always reports `changed`**. Try it: remove the line `changed_when: false` from
the task `Ask the system its name`, and run twice.

```text
$ ansible-playbook hello.yml
…
TASK [Ask the system its name] *************************************************
changed: [localhost]
…
$ ansible-playbook hello.yml
…
TASK [Ask the system its name] *************************************************
changed: [localhost]
…
localhost                  : ok=5    changed=1    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
```

The task **lies**: `uname` changed nothing, yet every run says `changed=1`, and a real change would be lost in that
noise. Put the line back. Four tools keep a command honest:

| Tool | What it says to Ansible | In the lab |
| --- | --- | --- |
| `changed_when: false` | "this command only reads" | `docker compose version`, `docker compose pull` |
| `changed_when: "'Started' in up.stderr"` | "it changed something only if its output says so" | `docker compose up -d` |
| `failed_when: false` | "never fail, whatever the exit code" | `cloud-init status --wait` |
| `when: …` | "run only if…" | the backup and the migrations, only if migrations are pending |
| `creates: /path` (argument of `command`) | "skip if this file exists" | (not used) |

**Prefer a module to a command.** Before writing `command: mkdir -p /opt/app`, look for the module that does it:
`ansible.builtin.file` with `state: directory`. The list is on
[docs.ansible.com, ansible.builtin](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html),
and `ansible-doc ansible.builtin.file` prints a module's page in the terminal.

> **Cheatsheet — step 7**
> - ✅ **Modules look first:** `file`, `copy`, `template`, `apt`, `user`, `systemd_service`
> - ⚠️ **`command`/`shell` always say `changed`** unless you add `changed_when`
> - 🧰 **Keep them honest:** `changed_when`, `failed_when`, `when`, `creates`
> - 📚 **Find a module:** `ansible-doc -l`, `ansible-doc ansible.builtin.<name>`

---

## Step 8 — Variables, facts, templates, loops, conditions, secrets

The lab's playbooks use six more tools. Add them to the exercise. First, a **template**: create a folder
`templates`, and in it a file `motd.j2`:

```jinja
# Written by Ansible for {{ inventory_hostname }}. Do not edit by hand: the next run overwrites it.
{{ greeting }}, {{ inventory_hostname }}!
Tools on this machine:
{% for tool in tools %}
  - {{ tool }}
{% endfor %}
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `# Written by Ansible…` | plain text, copied as it is: a warning for whoever opens the file on the machine |
| 2 | `{{ greeting }}, {{ inventory_hostname }}!` | holes filled with variables |
| 4 | `{% for tool in tools %}` | `{% %}` is a Jinja2 **statement**, not printed: repeat what follows once per item of `tools` |
| 5 | `  - {{ tool }}` | the line repeated, with the current item |
| 6 | `{% endfor %}` | the end of the repeated part. `{% if … %}` … `{% endif %}` works the same way |

Then, in `hello.yml`, add one variable under `vars:` and five tasks between `Write hello.txt` and `Ask the system its
name`. The whole playbook now reads:

```yaml
# My first playbook: a folder, a file, a question. Nothing outside the folder out/ is touched.
- name: My first play
  hosts: lab
  gather_facts: true
  vars:
    out_dir: "{{ playbook_dir }}/out"
    greeting: Hello
    tools: [docker, mysql, agent]

  tasks:
    - name: Create the folder out
      ansible.builtin.file:
        path: "{{ out_dir }}"
        state: directory
        mode: "0755"

    - name: Write hello.txt
      ansible.builtin.copy:
        dest: "{{ out_dir }}/hello.txt"
        content: "{{ greeting }}, {{ inventory_hostname }}!\n"
        mode: "0644"

    - name: Write motd.txt from a template
      ansible.builtin.template:
        src: templates/motd.j2
        dest: "{{ out_dir }}/motd.txt"
        mode: "0644"

    - name: Create one folder per tool
      ansible.builtin.file:
        path: "{{ out_dir }}/{{ item }}"
        state: directory
        mode: "0755"
      loop: "{{ tools }}"

    - name: Write secret.txt, never shown in the log
      ansible.builtin.copy:
        dest: "{{ out_dir }}/secret.txt"
        content: "token={{ lookup('env', 'LAB_SECRET') }}\n"
        mode: "0600"
      no_log: true

    - name: Only on Ubuntu
      ansible.builtin.debug:
        msg: This machine runs Ubuntu, like the lab's VMs
      when: ansible_distribution == "Ubuntu"

    - name: Ask the system its name
      ansible.builtin.command: uname -sr
      register: kernel
      changed_when: false

    - name: Say what we learned
      ansible.builtin.debug:
        msg: "{{ inventory_hostname }} runs {{ ansible_distribution }} {{ ansible_distribution_version }}, kernel {{ kernel.stdout }}"
```

| Line | Code | What it means |
| --- | --- | --- |
| 8 | `tools: [docker, mysql, agent]` | a **list** variable, written on one line. On several lines: one `- item` per line |
| 23–27 | `ansible.builtin.template:` `src:` `dest:` | fill `templates/motd.j2` with the variables, and write the result on the machine. `src` is read on the control node, next to the playbook; `dest` is on the machine |
| 29–34 | `loop: "{{ tools }}"` | run the task once per item; the current item is `{{ item }}` |
| 39 | `lookup('env', 'LAB_SECRET')` | read an **environment variable of the control node** (not of the machine). This is how the lab hands passwords to Ansible |
| 41 | `no_log: true` | never print this task's arguments or result, even with `-v` |
| 43–46 | `when: ansible_distribution == "Ubuntu"` | run only if the condition is true. No `{{ }}` in a `when:`: it is already an expression |

Run it:

```text
$ ansible-playbook hello.yml
…
TASK [Write motd.txt from a template] ******************************************
changed: [localhost]

TASK [Create one folder per tool] **********************************************
changed: [localhost] => (item=docker)
changed: [localhost] => (item=mysql)
changed: [localhost] => (item=agent)

TASK [Write secret.txt, never shown in the log] ********************************
changed: [localhost]

TASK [Only on Ubuntu] **********************************************************
skipping: [localhost]
…
localhost                  : ok=8    changed=3    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```

`Only on Ubuntu` is skipped in the Docker image (Alpine); on WSL's Ubuntu it runs. `out\motd.txt` holds the filled
template:

```text
# Written by Ansible for localhost. Do not edit by hand: the next run overwrites it.
Hello, localhost!
Tools on this machine:
  - docker
  - mysql
  - agent
```

**Give a value from outside: `-e`.** An **extra variable** wins over every other value. With `--diff`, see what
it changes:

```text
$ ansible-playbook hello.yml -e greeting=Bonjour --diff
…
TASK [Write hello.txt] *********************************************************
--- before: /work/out/hello.txt
+++ after: /work/out/hello.txt
@@ -1 +1 @@
-Hello, localhost!
+Bonjour, localhost!

changed: [localhost]

TASK [Write motd.txt from a template] ******************************************
--- before: /work/out/motd.txt
+++ after: …/motd.j2
@@ -1,5 +1,5 @@
 # Written by Ansible for localhost. Do not edit by hand: the next run overwrites it.
-Hello, localhost!
+Bonjour, localhost!
…
```

**Give a secret: the environment.** In PowerShell, `$env:LAB_SECRET = "s3cr3t"` (in WSL, `export LAB_SECRET=s3cr3t`),
then run again with `-v`, which prints every result:

```text
$ ansible-playbook hello.yml -e greeting=Bonjour -v
…
TASK [Write secret.txt, never shown in the log] ********************************
ok: [localhost] =>
    censored: 'the output has been hidden due to the fact that ''no_log: true'' was specified
        for this result'
```

The secret reached the file (`out\secret.txt` holds `token=s3cr3t`) and never the log. Remove the variable afterwards:
`Remove-Item Env:LAB_SECRET`.

**Where a variable's value comes from.** Ansible has more than twenty places; the lab uses five. From weakest to
strongest:

| # | Where | Example |
| --- | --- | --- |
| 1 | the inventory | `localhost ansible_connection=local`, `ansible_host=10.10.0.30` |
| 2 | the facts of the machine | `ansible_distribution`, read by `gather_facts` or `setup` |
| 3 | `vars:` of the play | `greeting: Hello`, `app_dir: /opt/app` |
| 4 | `register:` and `set_fact:` during the run | `kernel.stdout`, `pending` |
| 5 | `-e` on the command line: **always wins** | `-e greeting=Bonjour`, `-e db_name=app_demo` |

`lookup('env', …)` is not in that list: it reads the environment at the moment the task runs. **Never pass a password
with `-e`**: the command line appears in the list of processes and in job logs. The lab passes names with `-e`, and
passwords through the environment.

![How a secret travels: the database password, from GitLab to MySQL](../diagrams/ans-05-values.svg)

> **Cheatsheet — step 8**
> - 🧩 **template:** `src: x.j2` (control node) → `dest:` (machine); `{{ }}` values, `{% for %}` / `{% if %}` statements
> - 🔁 **loop:** `loop: "{{ list }}"` + `{{ item }}` · **when:** an expression, no `{{ }}`
> - 🏆 **-e wins** over every other value · facts like `ansible_distribution` come from the machine
> - 🔐 **Secrets:** `lookup('env', 'X')` + `no_log: true`; never `-e password=…`

---

## Step 9 — Inventory, SSH and `become`: reaching real machines

Until now the machine was `localhost`. A real machine is reached over SSH, and an inventory line says how:

```ini
[sites]
app-staging ansible_host=10.10.0.20
app-demo    ansible_host=10.10.0.30

[sites:vars]
ansible_user=deploy
ansible_ssh_private_key_file=~/devops-lab/secrets/lab_ssh_key
```

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `[sites]` | a group of two machines |
| 2 | `app-staging ansible_host=10.10.0.20` | its **name** (`inventory_hostname`, used in messages and templates) and its **address** |
| 5 | `[sites:vars]` | variables given to every machine of the group |
| 6 | `ansible_user=deploy` | the SSH user: the only user of the VMs, made by cloud-init |
| 7 | `ansible_ssh_private_key_file=…` | the private key; its public half is on the VMs (Terraform gave it to cloud-init) |

**`become: true`** runs the tasks as `root`, with `sudo`. On the lab's VMs, `deploy` may use `sudo` without a password
(cloud-init wrote `sudo: ALL=(ALL) NOPASSWD:ALL`), so nothing is asked.

**Try it, read-only, from `applab`.** If the VMs exist ([The lab's sites, Steps 11 and 12](CLOUD.md)), ad hoc commands
read them without changing anything. **On `applab`**, with the file above saved as `sites.ini` and Ansible installed
(`sudo apt install ansible-core`):

```bash
ansible sites -i sites.ini -m ansible.builtin.ping
ansible sites -i sites.ini -m ansible.builtin.command -a "docker ps --format '{{.Names}}'" -b
ansible app-demo -i sites.ini -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

`-m` names the module, `-a` gives its arguments, `-b` is `become`. Do not run the lab's playbooks by hand: the jobs do
it, with the right variables and secrets (Step 13).

**The lab's `ansible/ansible.cfg`, line by line.**

| Line | Code | What it means |
| --- | --- | --- |
| 1 | `[defaults]` | the general settings |
| 2–3 | `host_key_checking = False` | do not refuse a machine whose SSH host key is unknown or has changed. The comment says why: the VMs are recreated at will, so their key changes. **On real servers, keep it on** |
| 4 | `interpreter_python = auto_silent` | find Python on the VM without a warning |
| 5 | `callback_result_format = yaml` | YAML results in the job logs |
| 6 | `retry_files_enabled = False` | no `.retry` file in the job's folder |
| 8 | `[ssh_connection]` | the settings of SSH |
| 9 | `pipelining = True` | send each module through the open SSH connection instead of copying a file first: fewer round trips, faster runs. It needs `sudo` without a terminal, which the VMs allow |

> **Cheatsheet — step 9**
> - 📋 **Inventory line:** `name ansible_host=IP ansible_user=deploy ansible_ssh_private_key_file=KEY`
> - 👥 **Groups:** `[group]`, `[group:vars]`; target with `hosts: group` or `ansible group …`
> - 🔑 **become:** `sudo` as root; `-b` for an ad hoc command
> - ⚡ **Lab's ansible.cfg:** no host key check (lab only), YAML output, `pipelining = True`

---

## Step 10 — The lab's `socle.yml`, line by line

Now the real thing. `repos/deploy-cloud/ansible/` holds three playbooks and their pieces:

```text
ansible/
├── ansible.cfg            the settings (Step 9)
├── socle.yml              prepare a VM: Docker, its MySQL, its backup, its agent   (infra:staging, <lab>:socle)
├── deployer.yml           deploy one release on a lab's VM, then check it           (<lab>:deployer)
├── ops.yml                the monitoring, on applab itself                          (ops:apply)
├── tasks/
│   ├── localdb.yml        the VM's MySQL container and its nightly backup  (imported by socle.yml)
│   └── agent.yml          the VM's monitoring agent                         (imported by socle.yml and ops.yml)
└── templates/
    ├── mysql.env.j2       the settings of the VM's MySQL
    └── env.j2             the settings of one release of the site
```

`socle.yml` ("socle" is French for "base") is what every VM of a site needs before anything is deployed on it.

![socle.yml: what every VM gets before a site is deployed on it](../diagrams/ans-06-socle.svg)

| Line | Code | What it means |
| --- | --- | --- |
| 1–4 | `# Socle: …` | comments: what it does, which jobs run it, "safe to run again", the variables (`-e`) and the secrets (environment) it needs |
| 5 | `- name: Socle of a VM` | one play |
| 6 | `hosts: all` | every machine of the inventory. The job writes an inventory of **one** VM, so "all" is that VM |
| 7 | `become: true` | every task with `sudo` |
| 8 | `gather_facts: false` | do **not** read the facts first: Terraform may have just created the VM, and SSH may not answer yet. They are read on line 21, once the VM answers |
| 12–14 | `wait_for_connection: timeout: 300` | try to log in until it works, for up to 5 minutes |
| 16–19 | `command: cloud-init status --wait` · `changed_when: false` · `failed_when: false` | wait until cloud-init has finished the first start (user, network). Only waits: never `changed`, never `failed` |
| 21–23 | `ansible.builtin.setup: gather_subset: [min]` | now read the facts, the minimum set: OS name and version, used on line 77 |
| 27–32 | `replace: path: …/ubuntu.sources regexp: 'http://' replace: 'https://'` · `register: mirror` | in the file of Ubuntu's mirrors, replace `http://` by `https://`. `replace` is a module: a second run finds nothing to replace and says `ok` |
| 34–37 | `apt: update_cache: true` · `when: mirror.changed` | refresh the package lists **only if** the mirrors just changed. This is what a **handler** does in other projects |
| 39–46 | `copy: dest: /etc/apt/apt.conf.d/80lab-timeouts content: \|` | write a file of three lines. `\|` starts a **block of text** kept line by line, until the indentation goes back |
| 48–57 | `apt: name: [docker.io, docker-compose-v2, curl, ca-certificates] state: present update_cache: true cache_valid_time: 3600` | install four packages if missing; refresh the lists first unless they are less than an hour old |
| 60–64 | `user: name: deploy groups: docker append: true` | add `deploy` to the group `docker`, **keeping** its other groups (`append`). The job `deploy:staging` sends Docker commands over SSH as `deploy` |
| 66–72 | `file: path: /opt/app state: directory owner: deploy group: deploy mode: "0750"` | the folder of the site |
| 74–78 | `copy: dest: /etc/motd content: "VM {{ inventory_hostname }} ({{ ansible_distribution }} …)…"` | the message shown at login: what this VM is, and "do not edit by hand" |
| 80–83 | `command: docker compose version --short` · `register` · `changed_when: false` | check Docker Compose answers, keep its version for the report |
| 85–86 | `import_tasks: tasks/localdb.yml` | insert here the tasks of that file (Step 11). `import_tasks` copies them in when the playbook is read: `--list-tasks` shows 23 tasks in all |
| 88–89 | `import_tasks: tasks/agent.yml` | the same, for the agent |
| 91–93 | `debug: msg: "{{ inventory_hostname }} is ready: Docker Compose …, database …, agent pushing to …"` | the last line of the job's log |

> **Cheatsheet — step 10**
> - ⏳ **Wait first:** `gather_facts: false`, then `wait_for_connection`, then `cloud-init status --wait`, then `setup`
> - 📦 **Install:** `apt` with `state: present`, `cache_valid_time`; `user` with `append: true`
> - 🔀 **Handler-like:** `register: mirror` + `when: mirror.changed`
> - 🧩 **Split files:** `import_tasks: tasks/<file>.yml`

---

## Step 11 — The lab's `tasks/` and `templates/`, line by line

### `tasks/localdb.yml`: the VM's own MySQL and its nightly backup

| Line | Code | What it means |
| --- | --- | --- |
| 1–2 | comments | what it makes, who includes it, which variables and secrets it needs |
| 3–16 | `file: path: "{{ item.path }}" … loop: - { path: /opt/app-mysql, owner: deploy, mode: "0750" } …` | five folders in one task: the loop's items are **dictionaries**, read as `item.path`, `item.owner`, `item.mode` |
| 14 | `{ path: /srv/app-mysql/data, owner: "999", … }` | the data folder belongs to the user number `999`: the user `mysql` *inside* the MySQL image |
| 15 | `/srv/app-mysql/backups`, mode `0700` | the backups: only `root` may read them |
| 18–24 | `copy: src: ../compose/mysql/compose.yml dest: /opt/app-mysql/compose.yml` | copy a file of the repo to the VM. `src` is relative to the playbook's folder, so `../compose/…` is the repo's `compose/` |
| 26–33 | `template: src: templates/mysql.env.j2 dest: /opt/app-mysql/.env owner: root group: deploy mode: "0640"` · `no_log: true` | the settings of MySQL, with its passwords: readable by `root` and the group `deploy`, never printed |
| 35–40 | `command: docker compose up -d --wait` · `chdir: /opt/app-mysql` · `changed_when: "'Started' in mysql_up.stderr or …"` | start MySQL and wait until it is healthy. Docker Compose writes `Started`, `Created` or `Recreated` (on stderr) only when it did something: that is the honest `changed` |
| 42–48 | `copy: src: ../scripts/db-backup.sh dest: /usr/local/lib/app-lab/db-backup.sh mode: "0750"` | install the backup script |
| 50–78 | `copy: dest: "/etc/systemd/system/{{ item.name }}" content: "{{ item.content }}" loop: …` · `register: backup_units` | two systemd files from one task: a **service** that runs `db-backup.sh daily`, and a **timer** that starts it every night at 02:30 (up to 15 minutes later, `RandomizedDelaySec`; `Persistent=true` runs a missed night at the next start) |
| 80–85 | `systemd_service: name: app-db-backup.timer enabled: true state: started daemon_reload: "{{ backup_units.changed }}"` | turn the timer on, now and at every boot. Ask systemd to read its files again only if line 50 changed them |

### `tasks/agent.yml`: the monitoring agent

| Line | Code | What it means |
| --- | --- | --- |
| 3–13 | `file:` + `loop:` | two folders: the agent's, and `/var/lib/app-metrics`, where `db-backup.sh` leaves a small file of numbers for the agent |
| 15–23 | `copy: src: "../compose/agent/{{ item }}" … loop: [compose.yml, config.alloy]` · `register: agent_files` | copy the agent's two files; with a loop, `agent_files.changed` is true if **any** item changed |
| 25–35 | `copy: dest: /opt/app-agent/.env content: \| … AGENT_HOST={{ inventory_hostname }} OPS_IP={{ ops_ip }}` · `register: agent_env` | the agent's settings: its name, and where to push (`applab`, `10.10.0.10`) |
| 37–42 | `cmd: "docker compose up -d {{ '--force-recreate' if agent_files.changed or agent_env.changed else '' }}"` | a Jinja2 **inline if**: restart the agent's containers only if a file changed, because a changed file alone restarts nothing |

### `templates/mysql.env.j2` and `templates/env.j2`

| File · Line | Code | What it means |
| --- | --- | --- |
| `mysql.env.j2` 1–2 | `# Written by Ansible for {{ inventory_hostname }}…` | a warning for whoever opens `/opt/app-mysql/.env` on the VM |
| `mysql.env.j2` 3, 5 | `MYSQL_ROOT_PASSWORD={{ lookup('env', 'MYSQL_ROOT_PASSWORD') }}`, `DB_PASSWORD=…` | the two passwords, read from the job's environment |
| `mysql.env.j2` 4, 6 | `DB_NAME={{ db_name }}`, `KEEP_DAILY=7` | the database's name (`-e db_name=…`), and how many nightly backups to keep |
| `env.j2` 1 | `# Written by Ansible for lab {{ lab }}, release {{ release }}…` | which lab and which release wrote it |
| `env.j2` 2–8 | `COMPOSE_PROJECT_NAME`, `REGISTRY`, `FRONT_TAG`, `BACK_TAG`, `FRONT_REPLICAS`, `BACK_REPLICAS`, `BRAND_NAME` | which images, how many copies: all from `-e` |
| `env.j2` 9–12 | `S3_ENDPOINT`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY` | where the files go: from `site.env` and `instance.yml`, through `-e` |
| `env.j2` 13, 15 | `S3_SECRET_KEY=…lookup('env', 'S3_SECRET_KEY')`, `DB_PASSWORD=…` | the two secrets, from the environment |

> **Cheatsheet — step 11**
> - 🔁 **Loop of dictionaries:** `loop: - { path: …, mode: … }` → `item.path`, `item.mode`
> - 📂 **`src:` is relative to the playbook:** `../compose/…`, `../scripts/…`
> - 🟢 **Honest `changed` for Compose:** `'Started' in x.stderr or 'Created' in … or 'Recreated' in …`
> - ⏰ **systemd:** a `.service` + a `.timer`; `daemon_reload` only when the files changed

---

## Step 12 — The lab's `deployer.yml` and `ops.yml`, line by line

`deployer.yml` puts **one release** on one lab's VM, then checks from outside that the site serves exactly that
release. Its order is the whole point: until the stack is started, the old version keeps serving.

![deployer.yml: the old version serves until the stack is started](../diagrams/ans-07-deployer.svg)

| Line | Code | What it means |
| --- | --- | --- |
| 1–8 | comments | the order, the promise "a failure before *Start* changes nothing", the variables and the secrets |
| 9–12 | `- name: Deploy a release on a lab VM` · `hosts: all` · `become: true` · `gather_facts: false` | one play; no facts needed here, which saves a few seconds |
| 13–15 | `vars: app_dir: /opt/app` · `project: "app-prod-{{ lab }}"` | two variables of the play; a variable can use another (`lab` comes from `-e`) |
| 18–24 | `copy: src: ../compose/prod/compose.yml dest: "{{ app_dir }}/compose.yml"` | the Compose file of a lab, from the repo |
| 26–33 | `template: src: templates/env.j2 dest: "{{ app_dir }}/.env" mode: "0600"` · `no_log: true` | this release's settings, with its secrets |
| 35–40 | `command: cmd: "docker login -u … --password-stdin {{ registry }}" stdin: "{{ lookup('env', 'REGISTRY_PULL_TOKEN') }}"` · `no_log` · `changed_when: false` | log in to GitLab's image registry. The token goes through `stdin`, never on the command line |
| 42–46 | `command: docker compose pull` · `chdir` · `changed_when: false` | download the release's images. Nothing is restarted yet |
| 49–56 | `docker compose run --rm --no-deps back sh -c '… php bin/migrate.php --pending …'` · `register: pending_raw` | ask the **new** back image, in a throwaway container, how many database migrations are pending. `>-` folds the lines of `cmd` into one |
| 58–61 | `set_fact: has_migrations: …` · `pending: "{{ 0 if … else pending_raw.stdout_lines[-1] \| int }}"` | keep two facts for the next tasks. `stdout_lines[-1]` is the last line of the output; `\| int` is a **filter** that turns text into a number |
| 66–69 | `command: /usr/local/lib/app-lab/db-backup.sh pre-migrate` · `when: pending \| int > 0` | back up the database **only if** migrations are pending: that file is the way back |
| 71–76 | `docker compose run --rm --no-deps back php bin/migrate.php` · `when: pending \| int > 0` | apply them |
| 78–80 | `debug: msg: "{{ (backup.stdout_lines + migrate.stdout_lines) if … else 'No pending migration…' }}"` | say what was backed up and migrated, or that nothing was |
| 82–87 | `docker compose up -d --remove-orphans` · `changed_when: "'Started' in up.stderr or …"` | **the moment the site changes**: Compose recreates only the containers whose image or settings changed, and removes those no longer in the file |
| 90–102 | `uri: url: "https://{{ host }}/versions"` · `until: … versions.json.front == front_tag and …` · `retries: 30` · `delay: 2` · `delegate_to: localhost` · `become: false` | ask the site, **like a visitor**, until it answers with this release, for up to a minute. `delegate_to: localhost` runs this task in the job's container, not on the VM, so the request goes through the gateway and the public name |
| 106–112 | `docker compose exec -T back wget -qO- 'http://127.0.0.1/api/v1/health?db=1&storage=1'` · `when: has_migrations \| bool` | ask the back itself whether it reaches its database and its bucket |
| 114–119 | `debug: msg: >- Lab {{ lab }} serves release {{ release }} …` | the report. `>-` folds the lines into one sentence |

**`ops.yml`**, run by the manual job `ops:apply`, installs the monitoring on `applab` itself (Prometheus, Grafana,
Alertmanager, in `compose/ops`). It uses the same tools; three lines are new:

| Line | Code | What it means |
| --- | --- | --- |
| 1–6 | comments | the job runs in a container **on `applab`** and logs in to `applab` over SSH: it must never restart Docker or the runner, which would cut the job itself |
| 27–34 | `copy: src: ../compose/ops/ dest: /opt/ops/ mode: "u=rwX,g=rX,o=rX"` | a `src` ending with `/` copies **the content** of the folder. `X` gives "execute" to folders only |
| 56–61 | `docker compose kill -s HUP prometheus` · `when: ops_files.changed` · `changed_when: true` | after a new configuration, ask Prometheus to read its files again, without restarting it |
| 66–75 | `uri: url: "{{ item }}"` · `until: ops_check.status == 200` · `loop: [ …:9090/-/ready, …:3000/api/health ]` | a loop with a retry: wait for each of the two services |

> **Cheatsheet — step 12**
> - 🧭 **Order:** files → pull → backup and migrate (if pending) → `up -d` → checks
> - 🧮 **Filters:** `\| int`, `\| bool`; `stdout_lines[-1]` = the last line
> - 🌍 **`delegate_to: localhost`:** run one task on the control node (the job), not on the VM
> - 🔁 **`until` + `retries` + `delay`:** try again until true

---

## Step 13 — How a pipeline job runs Ansible

Nobody runs these playbooks by hand. Four jobs do, all on `applab`:

| Job | When | Playbook | On which VM |
| --- | --- | --- | --- |
| `infra:staging` | every push on `main`, after Terraform | `socle.yml` | `app-staging` (`10.10.0.20`) |
| `<lab>:socle` | after ▶ `<lab>:lancer` and `<lab>:infra` | `socle.yml` | `app-<lab>` (`app-demo`: `10.10.0.30`) |
| `<lab>:deployer` | after `<lab>:socle` | `deployer.yml` | `app-<lab>` |
| `ops:apply` | ▶ by hand | `ops.yml` | `applab` itself (`10.10.0.10`) |

`<lab>:lancer` only checks the three playbooks (`ansible-playbook --syntax-check`, `ci/labo.yml` line 39) and touches
no VM. `deploy:staging` uses no Ansible: it sends Docker Compose commands to the staging VM over SSH.

![Where Ansible runs: on applab, in the job, then over SSH to the VM](../diagrams/ans-08-pipeline.svg)

**The image.** `.gitlab-ci.yml` lines 27–33 (`.machines`) and `ci/labo.yml` lines 15–26 give these jobs the image
`hashicorp/terraform:1.9` and, in `before_script`, `apk add --no-cache python3 ansible-core openssh-client
openssh-keygen curl jq`: Terraform and Ansible in one container.

**`scripts/lib.sh`, lines 33–50: the inventory and the key.**

| Line | Code | What it means |
| --- | --- | --- |
| 36 | `: "${PROD_DEPLOY_SSH_KEY:?…}"` | stop at once if the File variable holding the private key is missing |
| 39–40 | `… > "$HOME/.ssh/lab_key"` · `chmod 600` | write the key into the container; SSH refuses a key others can read |
| 41 | `printf 'Host *\n  User deploy\n  IdentityFile …\n  StrictHostKeyChecking accept-new\n'` | every SSH connection of the job: user `deploy`, this key, and a host seen for the first time is trusted |
| 46–48 | `ansible_setup NAME IP` · `printf '%s ansible_host=%s ansible_user=deploy ansible_ssh_private_key_file=%s\n' … > inventory.ini` | an inventory of **one line**, written for this job: `app-demo ansible_host=10.10.0.30 ansible_user=deploy …` |
| 49 | `export ANSIBLE_CONFIG="$PWD/ansible/ansible.cfg"` | read the lab's `ansible.cfg`, whatever the folder's permissions (Step 4) |

**`scripts/prod-chaine.sh`, lines 53–78: the call.**

| Line | Code | What it means |
| --- | --- | --- |
| 55, 66 | `if [ "$APP_MODE" = plan ]; then … exit 0` | with `PLAN_SEULEMENT=1` on `<lab>:lancer`, Ansible does not run at all |
| 56–57, 67–69 | `: "${MYSQL_ROOT_PASSWORD:?…}"` … | stop with a clear message if a secret is missing |
| 58–59, 70 | `export MYSQL_ROOT_PASSWORD DB_PASSWORD` · `export DB_PASSWORD S3_SECRET_KEY` | the passwords reach Ansible through the **environment**, read by `lookup('env', …)` |
| 60–61 | `ansible_setup "$VM_NAME" "$VM_IP"` · `ansible-playbook -i inventory.ini ansible/socle.yml -e "db_name=$DB_NAME" -e "ops_ip=$OPS_IP"` | the socle, with two names given by `-e` |
| 72–76 | `ansible-playbook -i inventory.ini ansible/deployer.yml -e "lab=…" -e "release=…" -e "front_tag=…" …` | the release: thirteen `-e`, all names and addresses, no secret |

`scripts/staging-infra.sh`, lines 19–23, does the same for staging, right after Terraform. If the playbook fails, the
job fails: its log ends with the task that failed, and `PLAY RECAP` says `failed=1`.

> **Cheatsheet — step 13**
> - 🖥️ **Where:** in the job's container on `applab` (`hashicorp/terraform:1.9` + `apk add ansible-core`)
> - 📋 **Inventory:** one line, written by `ansible_setup` in `scripts/lib.sh`
> - 🔐 **Secrets:** `export` → `lookup('env', …)` → `no_log: true`; names with `-e`
> - 👀 **`PLAN_SEULEMENT=1`:** no Ansible at all

---

## Step 14 — Mistakes every beginner makes

| What you see | Why | What to do |
| --- | --- | --- |
| `[WARNING]: Ansible is being run in a world writable directory …, ignoring it as an ansible.cfg source` | the folder is shared from Windows, so `ansible.cfg` is skipped | `ANSIBLE_CONFIG=<path>/ansible.cfg`, as in Step 3 |
| `ERROR! … mapping values are not allowed here`, or `conflicting action statements` | YAML indentation: a tab, or a line two spaces off | two spaces per level, no tab; let the VS Code extension show it |
| `'x' is undefined` | a variable not given (`-e` missing) or misspelt | read the name in the message; in the lab, check the `-e` of the script |
| `couldn't resolve module/action` | a misspelt module, or a module of a collection not installed | check the name with `ansible-doc -l`; `ansible-galaxy collection install <name>` for other collections |
| `UNREACHABLE! … Permission denied (publickey)` | the key or the user is wrong | in the lab: `PROD_DEPLOY_SSH_KEY` must be a **File** variable, and its public half must be the one Terraform gave the VM |
| `UNREACHABLE! … Connection timed out` | wrong address, VM not started yet, no route | check the IP in `site.env` or `instance.yml`; `socle.yml` already waits 5 minutes |
| `Missing sudo password` | `become: true`, but the user needs a password for `sudo` | the lab's VMs allow `deploy` without one (cloud-init); on another machine, `-K` asks for it |
| `Could not get lock /var/lib/dpkg/lock-frontend` | another `apt` is running: cloud-init, or automatic updates | run again; `socle.yml` waits for cloud-init first |
| A task says `changed` at every run | a `command` or `shell` without `changed_when` | Step 7 |
| A password appears in a job log | a task without `no_log: true`, or a secret passed with `-e` | add `no_log`; pass secrets through the environment; change that password |
| `Wait until the site serves this release` fails after 30 tries | the gateway, the DNS name or the certificate, not Ansible | open `https://<host>/versions` yourself; see [The lab's sites](CLOUD.md), "Mistakes every beginner makes" |

> **Cheatsheet — step 14**
> - 📄 **Config ignored:** `ANSIBLE_CONFIG`
> - 📐 **YAML errors:** spaces, never tabs
> - 🔑 **UNREACHABLE:** key, user, address, or the VM is not up yet
> - 🤫 **Secret in a log:** `no_log: true`, never `-e`

---

## Step 15 — Everything on one page

![What ansible-playbook does, from your command to the PLAY RECAP](../diagrams/ans-02-run.svg)

| Stage | Command | Remember |
| --- | --- | --- |
| Which machines | `ansible-inventory --graph` | from `-i`, or `inventory =` in `ansible.cfg` |
| Can I reach them | `ansible all -m ansible.builtin.ping` | logs in and checks Python |
| Is it well written | `ansible-playbook x.yml --syntax-check` · `--list-tasks` | touches no machine |
| What would it change | `ansible-playbook x.yml --check --diff` | commands are skipped |
| Do it | `ansible-playbook x.yml -e name=value` | `-e` wins; secrets through the environment |
| Read it | `PLAY RECAP`: `failed=` and `unreachable=` first | `-v` for more |
| Run it again | the same command | a right machine says `changed=0` |
| In the lab | `infra:staging`, `<lab>:socle`, `<lab>:deployer`, `ops:apply` | on `applab`, over SSH as `deploy`; `PLAN_SEULEMENT=1` runs no Ansible |

Every command, keyword, module and error of this page, on two printable pages: the
**[Ansible cheatsheet](ANSIBLE-CHEATSHEET.md)** ([中文](ANSIBLE-CHEATSHEET.zh.md)).

**Clean up the exercise.** Delete the folder `ansible-hello`. In way A, `docker image rm ansible-lab` removes the
image.

**Where to go next.** [Terraform for beginners](TERRAFORM.md) explains the step before Ansible: how the VM is
created. [The VM applab for beginners](APPLAB.md) explains where these jobs run, and the monitoring `ops.yml`
installs. [The deploy-cloud repo: a tour, file by file](DEPLOY.md) shows the rest of the repo around these files;
[The lab's sites on vSphere](CLOUD.md), Steps 11 and 12, runs them for real. The official guide is at
[docs.ansible.com, Getting started](https://docs.ansible.com/ansible/latest/getting_started/index.html), and every
module of `ansible.builtin` has its page in the
[module index](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/index.html).
