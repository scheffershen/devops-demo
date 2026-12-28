# 速查表：一页看懂实验环境

[English](CHEATSHEET.md) · **中文** · 返回[教程](TUTORIAL.zh.md) · [GitLab 逐页导览](GITLAB.zh.md) · [读懂流水线](GITLAB-CI.zh.md) · [实验环境的引擎](COMPOSE.zh.md) · [搭建 GitLab](BOOTSTRAP.zh.md) · [在终端里查看流水线](STATUS.zh.md) · [deploy 仓库](DEPLOY.zh.md) · [部署之前先检查](VALIDATE.zh.md) · [发布一个实验室](PROD-CHAINE.zh.md) · [back 仓库](BACK.zh.md) · [front 仓库](FRONT.zh.md) · [网关](GATEWAY.zh.md) · [写出网关的配置](GATEWAY-RENDER.zh.md) · [让网关保持最新](GATEWAY-APPLY.zh.md) · [开发环境](DEV.zh.md) · [扩缩容](SCALING.zh.md) · [自动扩缩容程序](AUTOSCALE.zh.md) · [负载测试](LOADTEST.zh.md) · [在 vSphere 上搭建公司的 GitLab](../cloud/GITLAB-VSPHERE.zh.md) · [把实验环境的站点装到 vSphere](../cloud/CLOUD.zh.md)

把这一页放在 GitLab 旁边。每张表回答一个问题：*在哪里*、*输入什么*、*这个作业做什么*、*这个词是什么意思*、*哪里出错了*。

![完整的交付链](../diagrams/00-whole-chain.zh.svg)

**图中的颜色。** 黄色：由人做的事。蓝色：back 或 front 流水线的作业。紫色：deploy 流水线的作业。绿色：被保存或正在运行的东西（git 中的文件、镜像、网站）。灰色：网关、runner、GitLab 本身。红色：失败或拒绝。

**截图中的标记。** 顶部深色横条给出到达该页面的路径（📍 App Lab › back › Build › Pipelines）。红框标出要点击的地方，按编号顺序点击。GitLab 界面是英文的，所以路径保持英文。

**本页内容。** 1 地址 · 2 在 GitLab 的哪里 · 3 命令 · 4 各个作业 · 5 术语 · 6 出问题时 · 7 三条规则。第 1 到 4 节和第 6 节都以一个**记住**框结束：如果别的都不读，就记住这三行。

---

## 1. 地址

| 是什么 | 地址 | 登录 |
| --- | --- | --- |
| GitLab | http://localhost:8929 | `root` / `.env` 中的 `GITLAB_ROOT_PASSWORD` |
| 容器镜像仓库 | `localhost:5050` | 与 GitLab 相同 |
| 预发布环境 | https://staging.localhost | 无 |
| 实验室 `demo`（生产环境） | https://demo.localhost | 无 |
| 网关状态页 | http://localhost:8404 | 无，只读 |
| MinIO 文件（S3），没有网页控制台 | `docker exec applab-minio mc ls --recursive local/app-staging-media` | 无，`mc` 在容器里运行 |
| SSH 登录实验室的服务器 | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1` | 密钥文件 |
| 共享 MySQL：`app_dev`、`app_staging`、`app_demo` | `127.0.0.1:3307`，或 `docker exec -it applab-mysql mysql -uroot -p` | `root` / `.env` 中的 `MYSQL_ROOT_PASSWORD` |
| 开发环境：网站，来自 `repos/front` | http://localhost:3000 | 无（[DEV.zh.md](DEV.zh.md)） |
| 开发环境：直接访问 back | http://localhost:8000/api/v1/health?db=1&storage=1 | 无 |

第一次访问时，浏览器会对 `*.localhost` 的证书给出警告：选择 **高级 ▸ 继续前往**，或者一次性信任实验环境的证书颁发机构（见第 3 节）。

![哪扇门做什么：实验环境的所有地址](../diagrams/cheat-01-doors.zh.svg)

网关的状态页：每个站点一块，每个有响应的副本一行绿色，每个空位一行棕色（`MAINT`）。

📍 **http://localhost:8404**

![网关的状态页](../img/24-gateway-status.png)

> **记住 — 地址**
> - 🚪 **站点只有一扇门**：`*.localhost` 和 SSH 都经过 `app-gateway`；GitLab 在 `:8929`
> - 💻 **先在你的电脑上**：开发环境在 http://localhost:3000 ，在 `repos/` 中启动
> - ✅ **记住**：所有端口只监听 `127.0.0.1`；从别的机器访问不到任何东西

## 2. 在 GitLab 的哪里

所有路径都从群组 **App Lab**（http://localhost:8929/app-lab ）开始。每个页面及其带标记的截图：[GitLab：逐页导览](GITLAB.zh.md)。

![在 GitLab 的哪里：把左侧菜单画成地图](../diagrams/cheat-02-gitlab-map.zh.svg)

| 我想看… | 路径 | 课 |
| --- | --- | --- |
| 三个仓库 | 📍 App Lab | — |
| 某个仓库的流水线 | 📍 App Lab › *仓库* › Build › Pipelines | 1 |
| 一条流水线的作业 | 📍 … › Build › Pipelines › *#编号*（点击编号） | 1 |
| 一个作业的日志 | 在流水线中点击作业名称，或 📍 … › Build › Jobs › *作业* | 2 |
| 构建出的镜像 | 📍 App Lab › *仓库* › Deploy › Container registry | 2 |
| 机器人写了什么 | 📍 App Lab › deploy › Code › Commits | 3 |
| e2e 报告 | 📍 … › Build › Pipelines › *#编号* › Tests | 4 |
| 哪里运行什么、由谁部署 | 📍 App Lab › deploy › Operate › Environments | 4 |
| 发布到生产环境的 ▸ 按钮 | 📍 App Lab › deploy › Build › Pipelines › *#编号*（`prod` 列） | 5 |
| 带选项启动（`PLAN_SEULEMENT=1`） | 点击名称 `demo:lancer`（不是 ▸）› Variables；只看过计划之后，开一条新的流水线来应用 | 5 |
| 手动启动一条流水线 | 📍 App Lab › deploy › Build › Pipelines › **New pipeline** | 5 |
| Terraform 的记忆 | 📍 App Lab › deploy › Operate › Terraform states | 6 |
| 密钥 | 📍 App Lab › deploy › Settings › CI/CD › Variables | 8 |
| 运行作业的机器 | 📍 Admin › CI/CD › Runners（右上角 **Admin** 按钮） | 8 |

最常打开的四个页面，以及到达它们要点击的地方：

📍 **App Lab › back › Build › Pipelines**

![某个仓库的流水线](../img/03-back-pipelines.png)

📍 **App Lab › deploy › Build › Pipelines › #32**：`demo:lancer` 的 ▸ 把版本发布到生产环境

![手动按钮 demo:lancer](../img/13-pipeline-manual-button.png)

📍 **App Lab › deploy › Operate › Environments**

![哪里运行什么：staging 和 prod-demo](../img/12-environments.png)

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![deploy 项目的 CI/CD 变量](../img/19-variables.png)

> **记住 — GitLab**
> - 🧭 **Build** 看流水线和日志 · **Operate** 看哪里运行什么 · **Settings › CI/CD** 看密钥
> - 🔢 **点击流水线的编号**看它的作业；点击作业名称看它的日志
> - ✅ **记住**：`demo:lancer` 的 ▸ 是唯一会改变生产环境的按钮

## 3. 命令

![一次修改，从编辑器到生产环境：每一步一条命令](../diagrams/cheat-04-everyday.zh.svg)

**启动和停止实验环境**（在 `devops-lab` 文件夹中）：

```powershell
docker compose up -d        # 启动；GitLab 需要 3 到 5 分钟
docker compose stop         # 停止；不会丢失任何东西
python status.py            # 在终端中查看最近的流水线及其作业
python status.py --wait     # 同上，一直等到没有任何作业在运行
```

**先在你的电脑上试一次变更**（在 `repos/` 中，[DEV.zh.md](DEV.zh.md) 的开发环境）：

```powershell
docker compose up -d mysql minio                      # 先在 devops-lab/ 中：共享的 MySQL 和 MinIO
python bootstrap.py dev                               # 然后在 devops-lab/ 中：app_dev 和 app-dev-media（可以重复运行）
cd repos
docker compose up -d                                  # front 和 back，数据库 app_dev，存储桶 app-dev-media；http://localhost:3000
docker compose exec back php tests/run.php            # back 的测试，在它的容器里运行
docker compose exec front node --test tests/*.test.js # front 的测试
docker compose logs -f front back                     # 持续查看日志；Ctrl+C 停止查看
docker compose down                                   # 停止；开发数据留在共享的 MySQL 和 MinIO 中
```

**把一次变更发到预发布环境**（back 或 front）：

```powershell
cd repos/front
git checkout dev
git pull
# 编辑，然后：
git commit -am "feat: what changed"
git push                    # 第一次：用户 root，密码在 .env 中
```

**把一个发布版本发到生产环境**（deploy 仓库）：

```powershell
cd repos/deploy
git checkout main
git pull
Get-Content staging.yml                     # 预发布环境当前运行的两个标签
# 编写 releases/1.2.0.yml，并在 clients/demo/instance.yml 中设置 "release: 1.2.0"
git checkout -b release-1.2.0
git add -A
git commit -m "release: 1.2.0 for the demo lab"
git push -u origin release-1.2.0            # 打开打印出的链接，等 validate 完成，然后合并
python status.py --play deploy demo:lancer  # 等同于点击 ▸（加上 PLAN_SEULEMENT=1 则只做计划）
```

**查看各环境内部**：

```powershell
docker ps                                            # 正在运行什么
docker logs --tail 20 app-gateway                    # 网关看到了什么，每个请求一行
docker exec -it applab-mysql mysql -uroot -p        # 共享 MySQL 的 SQL 命令行（root 密码在 .env 中）
docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM schema_migrations"'
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1   # 实验室的服务器
python status.py --log deploy demo:infra             # 作业日志的末尾
```

**修复电脑这一侧的问题**：

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt            # 信任实验环境的 HTTPS
certutil -delstore -user Root "App Lab local CA"                # 撤销
ssh-keygen -R "[127.0.0.1]:2222"                                # 服务器被替换过：忘掉旧的主机密钥
icacls secrets\lab_ssh_key /inheritance:r /grant:r "$($env:USERNAME):F"   # 密钥提示 "bad permissions"
```

**观察实验环境在负载下扩容**（在 `devops-lab/` 中，开两个终端；见[扩缩容](SCALING.zh.md)）：

```powershell
python autoscale.py --once                   # 实验室每秒的请求数、在线的副本数、它会怎么做；不做任何改动
python autoscale.py                          # 增减 demo 实验室 front 和 back 的副本；Ctrl+C 停止
python loadtest.py --workers 4 --seconds 60  # 经由网关向 https://demo.localhost/documents 施加负载
```

> **记住 — 命令**
> - 📁 **你在哪个文件夹很重要**：`devops-lab/` = 实验环境 · `repos/` = 开发环境 · `repos/<仓库>` = git
> - 🚀 **预发布环境**：推送到 `dev` · **生产环境**：一个发布文件、一个合并请求，然后点 ▸
> - ✅ **记住**：`docker compose down -v` 会删除数据：在 `devops-lab/` 中，那就是整个 GitLab，以及共享 MySQL 中每个环境的数据库

## 4. 各个作业，以及日志里要读什么

**back 和 front**（`repos/back` 和 `repos/front` 的 `.gitlab-ci.yml`；每次推送都会运行，`staging:bump` 只在 `dev` 上运行）：

| 作业 | 阶段 | 做什么 | 日志里读什么 | 如果变红 |
| --- | --- | --- | --- | --- |
| `lint` | quality | 检查语法 | 它指出的文件和行号 | 修好那一行，再推送 |
| `test:unit` | test | 运行单元测试 | 失败的那个测试 | 后面的作业都不运行：没有镜像 |
| `image:build` | image | 构建镜像，带一次性数据库启动它、执行迁移、调用它，然后推送 `sha-<提交>` | `applied …`、`{"status":"ok","version":"sha-…"}`、`docker push` | 镜像不会被推送；预发布环境保持旧版本 |
| `image:scan` | scan | 在这个镜像里查找已知的漏洞（[指南](UPDATES.zh.md)） | 漏洞表：软件包、版本、修复它的版本 | 预发布环境保留旧版本；换一个更新的基础镜像 |
| `staging:bump` | staging | 以 `pipeline-bot` 身份把新标签写进 `deploy` 的 `staging.yml` | 它做的那次提交 | deploy 仓库没有拿到标签；重新运行该作业 |

![back 和 front 流水线的五个阶段](../diagrams/01-app-pipeline.zh.svg)

一个绿色的 `image:build` 日志是什么样子：

📍 **App Lab › back › Build › Jobs › image:build**

![image:build 的日志：迁移已执行、健康检查通过、镜像已推送](../img/05-back-job-image-build.png)

**deploy**（`repos/deploy` 的 `.gitlab-ci.yml`；`validate` 在每个分支和合并请求上运行，其他作业只在 `main` 上运行）：

| 作业 | 做什么 | 日志里读什么 | 如果变红 |
| --- | --- | --- | --- |
| `validate` | 检查仓库，不接触任何服务器 | 它指出的文件和规则 | 修好文件；其他作业都没有运行 |
| `prepare` | 等待 `staging.yml` 中的两个镜像都存在 | 两个标签 | 缺少某个镜像：去看应用的 `image:build` |
| `gateway:apply` | 让网关与仓库保持一致 | `certificate: kept`、`configuration: unchanged` | HAProxy 拒绝了新文件；旧配置仍在服务 |
| `storage:staging` | 让预发布环境的存储桶和数据库（各有自己的用户）与 Terraform 一致 | `200 (allowed)`、`403 (refused)`，然后 `database app_staging : allowed`、`database app_demo : refused` | 读计划；隔离证明失败了 |
| `deploy:staging` | 拉取、迁移、重启、检查 | 4 个带标题步骤中的最后一个 | 就是那一步出错了；预发布环境可能只更新了一半 |
| `e2e:staging` | 像用户一样经由网关访问站点 | Tests 标签页 | 读报告；预发布环境**不会**回滚 |
| `demo:lancer` | 手动：表示“现在开始”的 ▸ | 启动时带的变量 | — |
| `demo:infra` | Terraform：实验室的服务器、存储桶和数据库 | `Plan: x to add, y to change, z to destroy` | 它想销毁某些东西：只有确实需要时，才开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 `demo:lancer` |
| `demo:socle` | Ansible：准备服务器 | `PLAY RECAP … changed=` | 错误上方指出的那个任务 |
| `demo:deployer` | Ansible：备份、迁移、启动、检查 | `Back up the database…`、`applied …` | 在“启动”这一步之前，旧版本一直在服务 |

![deploy 流水线更新并测试预发布环境](../diagrams/04-deploy-staging.zh.svg)

> **记住 — 作业**
> - 🔴 **红色作业会停止它后面的阶段**：没有构建完的东西不会继续往前走
> - 📜 **先读日志的结尾**：它会写出出错的文件、测试或步骤
> - ✅ **记住**：已经在运行的东西继续运行；红色作业本身从不会弄坏预发布环境或生产环境

## 5. 术语

| 术语 | 在这里的意思 |
| --- | --- |
| **流水线（pipeline）** | GitLab 针对一次提交运行的一组作业，由 `.gitlab-ci.yml` 描述 |
| **阶段（stage）** | 流水线中的一列。阶段按顺序运行；某个作业变红，后面的阶段就停止 |
| **作业（job）** | 一个步骤（`lint`、`image:build`…）。出问题时要读的就是它的日志 |
| **Runner** | 执行作业的机器。作业通过标签选择它（`tags: [deploy-runner]`） |
| **镜像（image）** | 打包好的应用（Docker）。只构建一次，然后到处运行同一个镜像 |
| **（镜像的）标签（tag）** | 它的名字 `sha-<提交>`。绝不用 `latest` |
| **镜像仓库（registry）** | 存放镜像的地方，`localhost:5050` |
| **Bump** | 把新标签写进 `staging.yml` 的那次提交 |
| **预发布环境（staging）** | 网站的测试副本，自动更新 |
| **发布（release）** | 一个 `releases/x.y.z.yml` 文件，固定一对 front + back。写好之后不再修改 |
| **实验室 / 实例（lab / instance）** | 某个客户的一个生产站点，由 `clients/<lab>/instance.yml` 描述 |
| **合并请求（MR）** | 把一个分支合入 `main` 的请求，合并之前先被审查 |
| **Masked / Protected** | 在日志中隐藏的变量 / 只交给 `main` 流水线的变量 |
| **Terraform plan / apply / state** | 它将要做什么 / 实际去做 / 它对已存在之物的记忆 |
| **Ansible playbook / task** | 一份任务清单 / 一个要达到的结果（`ok` = 已经正确，`changed` = 已修正） |
| **幂等（idempotent）** | 运行两次，第二次不会改变任何东西 |
| **网关（gateway）** | 所有站点和服务器前面的唯一入口（`app-gateway` 中的 HAProxy） |
| **存储桶 / 对象 / 键（bucket / object / key）** | S3 中的一个存储空间 / 其中的一个文件 / 它的名字，或打开存储桶的密钥 |
| **迁移（migration）** | 修改数据库的 SQL 文件，在每个环境中执行一次，绝不修改 |
| **开发环境（dev stack）** | 在你的电脑上直接从 `repos/back` 和 `repos/front` 运行的应用，在共享的 MySQL 和 MinIO 中有自己的数据库和存储桶 |
| **共享 MySQL（shared MySQL）** | 一台 MySQL 服务器 `applab-mysql`，每个环境一个数据库和一个用户；一个用户只能打开自己的数据库 |
| **副本（replica）** | 同一个 front 或 back 再多运行的一个容器。网关把请求分给各个副本 |
| **绑定挂载（bind mount）** | 在容器里看到你电脑上的一个文件夹，不做复制：这就是修改能立刻生效的原因 |

## 6. 出问题时

![出问题了：按顺序问四个问题](../diagrams/cheat-03-what-broke.zh.svg)

| 你看到的现象 | 可能的原因 | 怎么办 |
| --- | --- | --- |
| http://localhost:8929 没有响应 | GitLab 还在启动 | `docker compose up -d` 之后等 3 到 5 分钟 |
| `git push` 要求输入密码 | 从这个文件夹第一次推送 | 用户 `root`，密码是 `.env` 中的 `GITLAB_ROOT_PASSWORD` |
| 流水线一直处于 "pending" | runner 没有运行 | 📍 Admin › CI/CD › Runners：它在线吗？ |
| `test:unit` 变红，后面什么都没运行 | 有测试失败 | 在日志中找到测试名称，修好，再推送 |
| deploy 中没有新的 `chore(staging)` 提交 | `staging:bump` 没有运行或失败了 | 打开应用的流水线，看它的最后一个作业 |
| `e2e:staging` 显示橙色 "passed with warnings" | 较新的流水线在检查之前替换了这一对版本 | 阅读较新那条流水线的检查结果 |
| 预发布站点返回 503 | 它的 front 或 back 停止了 | http://localhost:8404 会显示哪一行变红；`docker start …` |
| 浏览器对证书发出警告 | 没有信任实验环境的证书颁发机构 | **高级 ▸ 继续前往**，或用 `certutil`（第 3 节） |
| `demo:infra` 变红，计划中有 "destroy" | 这次改动会替换服务器 | 读计划；只有确实需要时，才开一条新的流水线，带 `PROD_REPLACE_VM=1` 启动 `demo:lancer` |
| ssh 提示 "host key changed" | 实验室的服务器被替换过 | `ssh-keygen -R "[127.0.0.1]:2222"` |
| ssh 提示 "bad permissions" | 其他账户也能读取密钥文件 | 第 3 节的 `icacls` 那一行 |
| 合并之后生产环境没有变化 | 合并只说明“运行什么”，不表示“现在” | 点击 `demo:lancer` 的 ▸ |
| http://localhost:3000 没有响应 | 开发环境没有启动，共享的 MySQL 或 MinIO 停止了，`app_dev` 从未创建，或者 `migrate` 失败了 | 在 `devops-lab/` 中：`docker compose up -d mysql minio` 和 `python bootstrap.py dev`；在 `repos/` 中：`docker compose ps -a`，然后 `docker compose logs migrate` |
| 修改在 http://localhost:3000 上看不到 | front 在保存后大约 1 秒才重启 | 等一秒再刷新；`docker compose logs front` 会显示 `change seen` |

> **记住 — 出问题时**
> - ❓ **按顺序问四个问题**：GitLab 在吗？有作业红了吗？站点有响应吗？版本对吗？
> - 🔎 **先看再动手**：作业日志、http://localhost:8404 、`docker ps`
> - ✅ **记住**：失败的步骤会让旧版本继续服务；修好之后再推送或再点击

## 7. 三条规则

1. **git 中绝不放密钥。** 密码和密钥是 CI/CD 变量（📍 App Lab › deploy › Settings › CI/CD › Variables）。
2. **只构建一次。** `image:build` 测试过的镜像，就是预发布环境和生产环境运行的镜像。发布或回滚都不需要重新构建任何东西。
3. **哪里运行什么，由 Git 说了算。** 预发布环境看 `staging.yml`，生产环境看 `releases/` 和 `clients/<lab>/instance.yml`。要改变一个环境，就改一个文件。
