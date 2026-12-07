# Ansible 速查表

[English](ANSIBLE-CHEATSHEET.md) · **中文** · 教程：[Ansible 入门](ANSIBLE.zh.md) · 另见：[Terraform 速查表](TERRAFORM-CHEATSHEET.zh.md) · 返回[把实验环境的站点装到 vSphere](CLOUD.zh.md)

[教程](ANSIBLE.zh.md)里的全部内容，放在一页可以打印的纸上。每一节都指向讲解它的那一步。

![ansible-playbook 做了什么：从你的命令到 PLAY RECAP](../diagrams/ans-02-run.zh.svg)

## 1. 命令（[第 5 步](ANSIBLE.zh.md#第-5-步--运行它查看检查运行再运行一次)）

| 命令 | 做什么 | 会改动机器吗？ |
| --- | --- | --- |
| `ansible --version` | 版本，以及**读取的是哪个 `ansible.cfg`** | 否 |
| `ansible-config dump --only-changed` | 和默认值不同的设置 | 否 |
| `ansible-inventory --graph` · `--list` | 机器和组 · 连同它们的变量 | 否 |
| `ansible all -m ansible.builtin.ping` | 登录每台机器并检查 Python | 否 |
| `ansible <组> -m <模块> -a "<参数>" [-b]` | **临时**命令：一个模块，不用 playbook | 取决于模块 |
| `ansible-playbook x.yml --syntax-check` | 检查 YAML 和名称 | 否 |
| `ansible-playbook x.yml --list-tasks` · `--list-hosts` | 按顺序列出任务 · 机器 | 否 |
| `ansible-playbook x.yml --check --diff` | 会改什么，逐行显示（命令会被跳过） | 否 |
| `ansible-playbook x.yml` | 运行它 | **是** |
| `ansible-doc -l` · `ansible-doc ansible.builtin.file` | 所有模块 · 一个模块的说明页，带例子 | 否 |
| `ansible-galaxy collection install community.docker` | 添加一个模块集合 | 否 |

## 2. `ansible-playbook` 的选项

| 选项 | 意思 |
| --- | --- |
| `-i inventory.ini` | 用哪个清单（否则用 `ansible.cfg` 的 `inventory =`） |
| `-e name=value` · `-e @vars.yml` | 额外变量：**优先于一切** · 一个装着它们的文件 |
| `--limit app-demo` | 只处理 play 中的这些机器 |
| `--tags x` · `--skip-tags x` | 只运行、或跳过带标签 `x` 的任务 |
| `--start-at-task "名称"` · `--step` | 从某个任务开始 · 每个任务之前询问 |
| `-v` · `-vv` · `-vvv` | 越来越详细（`-vvv` 显示 SSH） |
| `-b` · `-K` | become（sudo）· 询问 sudo 密码 |
| `-u deploy` · `--private-key ~/.ssh/key` | SSH 用户 · 密钥 |
| `-f 10` | 同时处理多少台机器（默认 5） |

环境变量：`ANSIBLE_CONFIG=路径/ansible.cfg`（从 Windows 共享出来的文件夹是“所有人可写”的：其中的 `ansible.cfg` 会被忽略）。

## 3. 一个 playbook，逐个部分（[第 4 步](ANSIBLE.zh.md#第-4-步--你的第一个-playbook逐行讲解)）

```yaml
- name: Socle of a VM               # 一个 play：“playbook”这个列表中的一项
  hosts: all                        # 清单中的哪些机器
  become: true                      # 每个任务都用 sudo
  gather_facts: false               # 不先读取 facts
  vars:
    app_dir: /opt/app               # play 的一个变量
  tasks:
    - name: Install Docker          # 一个任务：一句话，运行时打印出来
      ansible.builtin.apt:          # 模块，用完整名称
        name: [docker.io, docker-compose-v2]
        state: present              # 一个状态，不是一条命令
      register: docker_apt          # 保存结果
      when: app_dir != ""           # 一个条件（这里不写 {{ }}）
```

**YAML：** 每层两个空格，**绝不用制表符**；`- ` 开始列表中的一项；含有 `{{`、`:` 或以零开头的值要加引号：`mode: "0644"`。

![逐个部分读懂一个 playbook](../diagrams/ans-03-anatomy.zh.svg)

## 4. 关键字

**play 的：** `name` · `hosts` · `become` · `gather_facts` · `vars` · `vars_files` · `tasks` · `handlers` · `roles` ·
`pre_tasks` / `post_tasks` · `serial`（每批几台机器）。

**任务的：**

| 关键字 | 意思 |
| --- | --- |
| `register: x` | 保存结果：`x.stdout`、`x.stdout_lines`、`x.rc`、`x.changed`、`x.failed` |
| `when: 条件` | 只在为真时运行；写成列表 = 全部都要为真 |
| `loop: "{{ 列表 }}"` | 每一项运行一次；当前项是 `{{ item }}`（字典：`item.path`） |
| `changed_when: …` · `failed_when: …` | 自己决定什么算 changed · 什么算 failed |
| `no_log: true` | 绝不打印参数和结果 |
| `become: true` · `become_user: x` | 这个任务以 root 运行 · 以另一个用户运行 |
| `delegate_to: localhost` | 让这个任务在控制节点上运行 |
| `run_once: true` | 只运行一次，而不是每台机器一次 |
| `until: 条件` + `retries: 30` + `delay: 2` | 重试直到为真 |
| `ignore_errors: true` | 失败后继续（计入 `ignored=`） |
| `tags: [x]` | 给 `--tags` / `--skip-tags` 用 |
| `notify: 名称` | 只在这个任务 changed 时，在最后运行 handler `名称` |
| `import_tasks: f.yml` · `include_tasks: f.yml` | 在读取 playbook 时 · 在运行时，插入一个任务文件 |
| `block:` / `rescue:` / `always:` | 一组任务 · 其中一个失败时运行 · 无论如何都运行 |

## 5. 天天用到的模块（[第 7 步](ANSIBLE.zh.md#第-7-步--幂等为什么第二次运行什么都不改)）

| 模块（`ansible.builtin.`） | 用于 | 例子 |
| --- | --- | --- |
| `file` | 文件夹、属主、权限、链接、删除 | `path: /opt/app` `state: directory` `mode: "0750"` |
| `copy` | 仓库里的一个文件，或一段 `content:` | `src: ../compose/x.yml` `dest: /opt/app/compose.yml` |
| `template` | 用变量填好的 `.j2` 文件 | `src: templates/env.j2` `dest: /opt/app/.env` |
| `lineinfile` · `replace` | 已有文件中的一行 · 一个模式 | `regexp: 'http://'` `replace: 'https://'` |
| `apt` · `package` | 软件包 | `name: [curl]` `state: present` `update_cache: true` |
| `user` · `group` | 账号 | `name: deploy` `groups: docker` `append: true` |
| `systemd_service` · `service` | 服务和 timer | `name: x.timer` `enabled: true` `state: started` |
| `command` · `shell` | 一条命令（shell：可用管道、`>`、`&&`） | 加上 `changed_when` |
| `uri` · `get_url` | 一个 HTTP 请求 · 下载一个文件 | `url: https://…/versions` `return_content: true` |
| `wait_for_connection` · `wait_for` | 等 SSH · 等一个端口或文件 | `timeout: 300` |
| `setup` | 现在读取 facts | `gather_subset: [min]` |
| `debug` · `set_fact` · `assert` | 打印 · 生成一个变量 · 检查并停下 | `msg: "{{ x }}"` |

**能用模块就别用命令**：模块先看再做，会说 `ok`；`command` 和 `shell` 总是说 `changed`。

## 6. 清单和连接（[第 9 步](ANSIBLE.zh.md#第-9-步--清单ssh-和-become连接真实的机器)）

```ini
[sites]
app-staging ansible_host=10.10.0.20
app-demo    ansible_host=10.10.0.30

[sites:vars]
ansible_user=deploy
ansible_ssh_private_key_file=~/devops-lab/secrets/lab_ssh_key
```

| 变量 | 意思 |
| --- | --- |
| `ansible_host` · `ansible_port` | 地址 · SSH 端口（22） |
| `ansible_user` · `ansible_ssh_private_key_file` | SSH 用户 · 私钥 |
| `ansible_connection=local` | 不用 SSH：在控制节点上运行 |
| `ansible_python_interpreter` | 机器上用哪个 Python |
| `ansible_become_password` | sudo 密码（更好的做法：`-K`，或免密码 sudo） |

## 7. 变量、Jinja2、过滤器（[第 8 步](ANSIBLE.zh.md#第-8-步--变量facts模板循环条件机密)）

| 写法 | 得到 |
| --- | --- |
| `"{{ name }}"` | 一个值（放在 YAML 值的开头时要加引号） |
| `{% for x in list %}…{% endfor %}` · `{% if c %}…{% endif %}` | 模板里的语句 |
| `{{ a if cond else b }}` | 行内 if |
| `x \| default('none')` | `x` 未定义时为 `none` |
| `x \| int` · `x \| bool` · `x \| string` | 转换类型 |
| `list \| join(',')` · `list \| length` · `s \| lower` | 列表和文本 |
| `x \| to_nice_yaml` · `x \| to_json` | 把一个值写成 YAML · JSON |
| `lookup('env', 'NAME')` | **控制节点**上的一个环境变量 |
| `lookup('file', 'path')` | 控制节点上一个文件的内容 |
| `inventory_hostname` · `playbook_dir` | 机器的名称 · playbook 所在的文件夹 |
| `ansible_distribution` · `ansible_distribution_version` | facts：`Ubuntu`、`24.04` |

**谁说了算，从强到弱（实验环境用到的五个）：** 命令行上的 `-e` · `register:` / `set_fact:` · play 的 `vars:` · facts · 清单。
**绝不用 `-e` 传密码**：用环境变量和 `no_log: true`。

![一个机密怎样传递：数据库密码，从 GitLab 到 MySQL](../diagrams/ans-05-values.zh.svg)

## 8. 读懂一次运行（[第 6 步](ANSIBLE.zh.md#第-6-步--读懂一次运行以及它的错误)）

| 词 | 意思 | 要担心吗？ |
| --- | --- | --- |
| `ok` | 已经和写的一样 | 不用 |
| `changed` | Ansible 改了东西 | 预期之内就不用；每次都出现 = 某个命令缺了 `changed_when` |
| `skipping` | `when:` 为 false，或 `--check` 下的命令 | 不用 |
| `failed` | 模块拒绝了；这台主机的 play 停下 | **要**：读它下面的 `msg:` |
| `unreachable` | SSH 登录不了 | **要**：地址、用户、密钥、虚拟机起来了吗？ |

`PLAY RECAP` — 先看 `failed=` 和 `unreachable=`。任何一个大于 0，运行就失败（退出码 ≠ 0）。

## 9. `ansible.cfg`

| 键 | 意思 |
| --- | --- |
| `[defaults] inventory = inventory.ini` | 默认清单 |
| `interpreter_python = auto_silent` | 找 Python，不给警告 |
| `callback_result_format = yaml` | 好读的结果 |
| `retry_files_enabled = False` | 不写 `.retry` 文件 |
| `host_key_checking = False` | 接受未知的主机密钥：**仅限实验环境** |
| `[ssh_connection] pipelining = True` | 更快：SSH 来回更少 |

## 10. 在实验环境里（[第 10–13 步](ANSIBLE.zh.md#第-13-步--流水线作业怎样运行-ansible)）

| 什么 | 在哪里 |
| --- | --- |
| playbook | `repos/deploy-cloud/ansible/`：`socle.yml`、`deployer.yml`、`ops.yml`、`tasks/`、`templates/`、`ansible.cfg` |
| Ansible 在哪里运行 | 在 `applab` 上，在作业的容器 `hashicorp/terraform:1.9` + `apk add ansible-core` 里 |
| 清单 | 一行，由 `ansible_setup`（`scripts/lib.sh`）写入：`<虚拟机> ansible_host=<ip> ansible_user=deploy …` |
| 密钥 | File 变量 `PROD_DEPLOY_SSH_KEY` → 作业里的 `~/.ssh/lab_key` |
| 名称 | `-e db_name=… -e ops_ip=…`（socle）· 十三个 `-e`（deployer） |
| 机密 | 脚本里 `export` → 模板里 `lookup('env', …)` → `no_log: true` |
| `infra:staging` | 先 Terraform，再在 `app-staging`（`10.10.0.20`）上运行 `socle.yml`，每次推送到 `main` 时 |
| `<lab>:socle` · `<lab>:deployer` | 在 `app-<lab>`（`app-demo`：`10.10.0.30`）上运行 `socle.yml` · `deployer.yml`，在 ▶ `<lab>:lancer` 之后 |
| `ops:apply` | 在 `applab` 自己（`10.10.0.10`）上运行 `ops.yml`，▶ 手动 |
| 只检查 | `<lab>:lancer` 运行 `--syntax-check`；`PLAN_SEULEMENT=1` 不运行任何 playbook |

![Ansible 在哪里运行：在 applab 上的作业里，再通过 SSH 到虚拟机](../diagrams/ans-08-pipeline.zh.svg)

## 11. 出错时（[第 14 步](ANSIBLE.zh.md#第-14-步--每个初学者都会犯的错误)）

| 信息 | 先做什么 |
| --- | --- |
| `world writable directory … ignoring it as an ansible.cfg source` | `ANSIBLE_CONFIG=<路径>/ansible.cfg` |
| `mapping values are not allowed here` · `conflicting action statements` | 缩进：两个空格，不用制表符 |
| `'x' is undefined` | 用 `-e` 给出它，或改正拼写 |
| `couldn't resolve module/action` | 用 `ansible-doc -l` 核对名称；安装那个集合 |
| `UNREACHABLE … Permission denied (publickey)` | 用户和密钥；在实验环境里，`PROD_DEPLOY_SSH_KEY` 要是 File 变量 |
| `UNREACHABLE … Connection timed out` | 地址、虚拟机是否已启动、路由 |
| `Missing sudo password` | `-K`，或让这个用户免密码 sudo |
| `Could not get lock /var/lib/dpkg/lock-frontend` | 另一个 apt 在运行（cloud-init）：再运行一次 |
| 每次运行都 `changed` | 给命令加上 `changed_when` |
| 日志里有密码 | `no_log: true`；用环境变量传机密；更换密码 |

## 12. 五条规则

1. 👀 **对重要的机器，运行前先 `--check --diff`**，流水线里用 `--syntax-check`。
2. 🔁 **第二次运行必须显示 `changed=0`**：优先用模块；每条命令都加 `changed_when`。
3. 🔐 **机密不进 git、不进 `-e`、不进日志**：CI/CD 变量 → 环境变量 → `lookup('env')` → `no_log: true`。
4. ✋ **不手动修改** Ansible 管理的虚拟机：写进 playbook，再运行一次。
5. 📌 **用完整的模块名**（`ansible.builtin.copy`），并固定 Ansible 的版本（作业的镜像）。
