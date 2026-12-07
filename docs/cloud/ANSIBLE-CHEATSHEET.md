# Ansible cheatsheet

**English** · [中文](ANSIBLE-CHEATSHEET.zh.md) · The tutorial: [Ansible for beginners](ANSIBLE.md) · Also: [Terraform cheatsheet](TERRAFORM-CHEATSHEET.md) · Back to [The lab's sites on vSphere](CLOUD.md)

Everything of [the tutorial](ANSIBLE.md), on one page you can print. Each section points to the step that explains it.

![What ansible-playbook does, from your command to the PLAY RECAP](../diagrams/ans-02-run.svg)

## 1. Commands ([Step 5](ANSIBLE.md#step-5--run-it-look-check-run-run-again))

| Command | What it does | Changes a machine? |
| --- | --- | --- |
| `ansible --version` | the version, and **which `ansible.cfg` is read** | no |
| `ansible-config dump --only-changed` | the settings that differ from the defaults | no |
| `ansible-inventory --graph` · `--list` | the machines and groups · with their variables | no |
| `ansible all -m ansible.builtin.ping` | log in and check Python on every machine | no |
| `ansible <group> -m <module> -a "<args>" [-b]` | an **ad hoc** command: one module, no playbook | depends on the module |
| `ansible-playbook x.yml --syntax-check` | check the YAML and the names | no |
| `ansible-playbook x.yml --list-tasks` · `--list-hosts` | the tasks · the machines, in order | no |
| `ansible-playbook x.yml --check --diff` | what would change, line by line (commands are skipped) | no |
| `ansible-playbook x.yml` | run it | **yes** |
| `ansible-doc -l` · `ansible-doc ansible.builtin.file` | every module · one module's page, with examples | no |
| `ansible-galaxy collection install community.docker` | add a collection of modules | no |

## 2. Options of `ansible-playbook`

| Option | Meaning |
| --- | --- |
| `-i inventory.ini` | which inventory (else `inventory =` of `ansible.cfg`) |
| `-e name=value` · `-e @vars.yml` | an extra variable: **wins over everything** · a file of them |
| `--limit app-demo` | only these machines of the play |
| `--tags x` · `--skip-tags x` | only, or all but, the tasks tagged `x` |
| `--start-at-task "Name"` · `--step` | start at one task · ask before each task |
| `-v` · `-vv` · `-vvv` | more and more detail (`-vvv` shows SSH) |
| `-b` · `-K` | become (sudo) · ask the sudo password |
| `-u deploy` · `--private-key ~/.ssh/key` | the SSH user · the key |
| `-f 10` | how many machines at a time (default 5) |

Environment: `ANSIBLE_CONFIG=path/ansible.cfg` (a folder shared from Windows is "world writable": its `ansible.cfg` is ignored).

## 3. A playbook, piece by piece ([Step 4](ANSIBLE.md#step-4--your-first-playbook-line-by-line))

```yaml
- name: Socle of a VM               # a play: an item of the list "playbook"
  hosts: all                        # which machines of the inventory
  become: true                      # every task with sudo
  gather_facts: false               # do not read the facts first
  vars:
    app_dir: /opt/app               # a variable of the play
  tasks:
    - name: Install Docker          # a task: a sentence, printed in the run
      ansible.builtin.apt:          # the module, by its full name
        name: [docker.io, docker-compose-v2]
        state: present              # a state, not a command
      register: docker_apt          # keep the result
      when: app_dir != ""           # a condition (no {{ }} here)
```

**YAML:** two spaces per level, **never a tab**; `- ` starts a list item; quote a value with `{{`, `:` or a leading
zero: `mode: "0644"`.

![Reading a playbook, piece by piece](../diagrams/ans-03-anatomy.svg)

## 4. Keywords

**Of a play:** `name` · `hosts` · `become` · `gather_facts` · `vars` · `vars_files` · `tasks` · `handlers` · `roles` ·
`pre_tasks` / `post_tasks` · `serial` (machines per batch).

**Of a task:**

| Keyword | Meaning |
| --- | --- |
| `register: x` | keep the result: `x.stdout`, `x.stdout_lines`, `x.rc`, `x.changed`, `x.failed` |
| `when: cond` | run only if true; a list = all must be true |
| `loop: "{{ list }}"` | once per item; the item is `{{ item }}` (a dictionary: `item.path`) |
| `changed_when: …` · `failed_when: …` | decide yourself what counts as changed · as failed |
| `no_log: true` | never print arguments or result |
| `become: true` · `become_user: x` | this task as root · as another user |
| `delegate_to: localhost` | run this task on the control node |
| `run_once: true` | once, not once per machine |
| `until: cond` + `retries: 30` + `delay: 2` | try again until true |
| `ignore_errors: true` | go on after a failure (counted in `ignored=`) |
| `tags: [x]` | for `--tags` / `--skip-tags` |
| `notify: Name` | run the handler `Name` at the end, only if this task changed |
| `import_tasks: f.yml` · `include_tasks: f.yml` | insert a file of tasks when the playbook is read · while it runs |
| `block:` / `rescue:` / `always:` | a group of tasks · run if one failed · run in any case |

## 5. Modules you meet every day ([Step 7](ANSIBLE.md#step-7--idempotence-why-a-second-run-changes-nothing))

| Module (`ansible.builtin.`) | For | Example |
| --- | --- | --- |
| `file` | folder, owner, mode, link, delete | `path: /opt/app` `state: directory` `mode: "0750"` |
| `copy` | a file from the repo, or a `content:` | `src: ../compose/x.yml` `dest: /opt/app/compose.yml` |
| `template` | a `.j2` file filled with variables | `src: templates/env.j2` `dest: /opt/app/.env` |
| `lineinfile` · `replace` | one line · a pattern, in an existing file | `regexp: 'http://'` `replace: 'https://'` |
| `apt` · `package` | packages | `name: [curl]` `state: present` `update_cache: true` |
| `user` · `group` | accounts | `name: deploy` `groups: docker` `append: true` |
| `systemd_service` · `service` | services and timers | `name: x.timer` `enabled: true` `state: started` |
| `command` · `shell` | a command (shell: with pipes, `>`, `&&`) | add `changed_when` |
| `uri` · `get_url` | an HTTP request · download a file | `url: https://…/versions` `return_content: true` |
| `wait_for_connection` · `wait_for` | wait for SSH · for a port or a file | `timeout: 300` |
| `setup` | read the facts now | `gather_subset: [min]` |
| `debug` · `set_fact` · `assert` | print · make a variable · check and stop | `msg: "{{ x }}"` |

**Prefer a module to a command**: modules look first and say `ok`; `command` and `shell` always say `changed`.

## 6. Inventory and connection ([Step 9](ANSIBLE.md#step-9--inventory-ssh-and-become-reaching-real-machines))

```ini
[sites]
app-staging ansible_host=10.10.0.20
app-demo    ansible_host=10.10.0.30

[sites:vars]
ansible_user=deploy
ansible_ssh_private_key_file=~/devops-lab/secrets/lab_ssh_key
```

| Variable | Meaning |
| --- | --- |
| `ansible_host` · `ansible_port` | address · SSH port (22) |
| `ansible_user` · `ansible_ssh_private_key_file` | SSH user · private key |
| `ansible_connection=local` | no SSH: run on the control node |
| `ansible_python_interpreter` | which Python on the machine |
| `ansible_become_password` | the sudo password (better: `-K`, or sudo without password) |

## 7. Variables, Jinja2, filters ([Step 8](ANSIBLE.md#step-8--variables-facts-templates-loops-conditions-secrets))

| Write | Gives |
| --- | --- |
| `"{{ name }}"` | a value (quote it at the start of a YAML value) |
| `{% for x in list %}…{% endfor %}` · `{% if c %}…{% endif %}` | a statement, in a template |
| `{{ a if cond else b }}` | an inline if |
| `x \| default('none')` | `none` when `x` is undefined |
| `x \| int` · `x \| bool` · `x \| string` | convert |
| `list \| join(',')` · `list \| length` · `s \| lower` | lists and texts |
| `x \| to_nice_yaml` · `x \| to_json` | write a value as YAML · JSON |
| `lookup('env', 'NAME')` | an environment variable **of the control node** |
| `lookup('file', 'path')` | the content of a file of the control node |
| `inventory_hostname` · `playbook_dir` | the machine's name · the playbook's folder |
| `ansible_distribution` · `ansible_distribution_version` | facts: `Ubuntu`, `24.04` |

**Who wins, strongest first (the five the lab uses):** `-e` on the command line · `register:` / `set_fact:` · `vars:`
of the play · facts · the inventory. **Never a password with `-e`**: use the environment and `no_log: true`.

![How a secret travels: the database password, from GitLab to MySQL](../diagrams/ans-05-values.svg)

## 8. Reading a run ([Step 6](ANSIBLE.md#step-6--reading-a-run-and-its-errors))

| Word | Means | Worry? |
| --- | --- | --- |
| `ok` | already as written | no |
| `changed` | Ansible changed something | no, if expected; at every run = a command without `changed_when` |
| `skipping` | `when:` was false, or a command in `--check` | no |
| `failed` | the module refused; the play stops for this host | **yes**: read `msg:` under it |
| `unreachable` | no SSH login | **yes**: address, user, key, VM up? |

`PLAY RECAP` — read `failed=` and `unreachable=` first. A run fails (exit code ≠ 0) when either is above 0.

## 9. `ansible.cfg`

| Key | Meaning |
| --- | --- |
| `[defaults] inventory = inventory.ini` | the default inventory |
| `interpreter_python = auto_silent` | find Python, no warning |
| `callback_result_format = yaml` | readable results |
| `retry_files_enabled = False` | no `.retry` files |
| `host_key_checking = False` | accept unknown host keys: **lab only** |
| `[ssh_connection] pipelining = True` | faster: fewer SSH round trips |

## 10. In the lab ([Steps 10–13](ANSIBLE.md#step-13--how-a-pipeline-job-runs-ansible))

| What | Where |
| --- | --- |
| The playbooks | `repos/deploy-cloud/ansible/`: `socle.yml`, `deployer.yml`, `ops.yml`, `tasks/`, `templates/`, `ansible.cfg` |
| Where Ansible runs | on `applab`, in the job's container `hashicorp/terraform:1.9` + `apk add ansible-core` |
| The inventory | one line, written by `ansible_setup` (`scripts/lib.sh`): `<vm> ansible_host=<ip> ansible_user=deploy …` |
| The key | the File variable `PROD_DEPLOY_SSH_KEY` → `~/.ssh/lab_key` in the job |
| Names | `-e db_name=… -e ops_ip=…` (socle) · thirteen `-e` (deployer) |
| Secrets | `export` in the script → `lookup('env', …)` in a template → `no_log: true` |
| `infra:staging` | Terraform, then `socle.yml` on `app-staging` (`10.10.0.20`), at every push on `main` |
| `<lab>:socle` · `<lab>:deployer` | `socle.yml` · `deployer.yml` on `app-<lab>` (`app-demo`: `10.10.0.30`), after ▶ `<lab>:lancer` |
| `ops:apply` | `ops.yml` on `applab` itself (`10.10.0.10`), ▶ by hand |
| Check only | `<lab>:lancer` runs `--syntax-check`; `PLAN_SEULEMENT=1` runs no playbook |

![Where Ansible runs: on applab, in the job, then over SSH to the VM](../diagrams/ans-08-pipeline.svg)

## 11. When it goes wrong ([Step 14](ANSIBLE.md#step-14--mistakes-every-beginner-makes))

| Message | First thing to do |
| --- | --- |
| `world writable directory … ignoring it as an ansible.cfg source` | `ANSIBLE_CONFIG=<path>/ansible.cfg` |
| `mapping values are not allowed here` · `conflicting action statements` | indentation: two spaces, no tab |
| `'x' is undefined` | give it with `-e`, or fix the spelling |
| `couldn't resolve module/action` | check the name with `ansible-doc -l`; install the collection |
| `UNREACHABLE … Permission denied (publickey)` | user and key; in the lab, `PROD_DEPLOY_SSH_KEY` as a File variable |
| `UNREACHABLE … Connection timed out` | address, VM started, route |
| `Missing sudo password` | `-K`, or sudo without password for that user |
| `Could not get lock /var/lib/dpkg/lock-frontend` | another apt runs (cloud-init): run again |
| `changed` at every run | `changed_when` on the command |
| a password in a log | `no_log: true`; secrets through the environment; change the password |

## 12. Five rules

1. 👀 **`--check --diff` before a run** on a machine that matters, and `--syntax-check` in the pipeline.
2. 🔁 **A second run must say `changed=0`**: prefer modules; give every command a `changed_when`.
3. 🔐 **No secret in git, in `-e` or in a log**: CI/CD variables → environment → `lookup('env')` → `no_log: true`.
4. ✋ **No change by hand** on a VM Ansible manages: write it in the playbook, run it again.
5. 📌 **Full module names** (`ansible.builtin.copy`) and a pinned Ansible version (the job's image).
