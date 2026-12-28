# 教程：通过实验环境学习交付链

[English](TUTORIAL.md) · **中文** · [速查表](CHEATSHEET.zh.md) · [GitLab 逐页导览](GITLAB.zh.md) · [读懂流水线](GITLAB-CI.zh.md) · [实验环境的引擎](COMPOSE.zh.md) · [搭建 GitLab](BOOTSTRAP.zh.md) · [在终端里查看流水线](STATUS.zh.md) · [deploy 仓库](DEPLOY.zh.md) · [部署之前先检查](VALIDATE.zh.md) · [发布一个实验室](PROD-CHAINE.zh.md) · [back 仓库](BACK.zh.md) · [front 仓库](FRONT.zh.md) · [网关](GATEWAY.zh.md) · [写出网关的配置](GATEWAY-RENDER.zh.md) · [让网关保持最新](GATEWAY-APPLY.zh.md) · [开发环境](DEV.zh.md) · [扩缩容](SCALING.zh.md) · [自动扩缩容程序](AUTOSCALE.zh.md) · [负载测试](LOADTEST.zh.md) · [在 vSphere 上搭建公司的 GitLab](../cloud/GITLAB-VSPHERE.zh.md) · [把实验环境的站点装到 vSphere](../cloud/CLOUD.zh.md)

本教程跟随一次变更，从你的键盘一路走到生产环境，每一课讲一个步骤。每一课都会说明要做什么、要看哪里，以及同样的东西在真实项目中是什么样子。

截图于 2026 年 11 月 30 日在本实验环境中截取，界面为英文。你的流水线编号、提交哈希和时间会与截图不同。

**怎么读这份教程**

- 每一课都以一张**动态流程图**开始。沿着箭头看移动的圆点，就能跟着流程走一遍。黄色：由你做的事。蓝色：back 或 front 流水线的作业。紫色：deploy 流水线的作业。绿色：被保存或正在运行的东西。灰色：网关、runner、GitLab 本身。红色：失败。
- 每张截图上方有一行 **📍 路径**，说明如何到达该页面。图片顶部的深色横条里画着同样的路径，**带编号的红框**按顺序标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。像 `#20` 这样的编号或提交哈希是截图里的，请换成你自己的。
- 每一课都以一个**速查**框结束。所有速查内容，加上命令、作业列表、术语和出问题时的处理方法，都汇总在一页上：[速查表](CHEATSHEET.zh.md)。

下面所有内容的全景图：

![完整的交付链](../diagrams/00-whole-chain.zh.svg)

**开始之前**

1. 在 `devops-lab` 文件夹中启动实验环境，然后等待三到五分钟：
   ```powershell
   docker compose up -d
   ```
2. 打开 http://localhost:8929 ，以 `root` 登录。密码是 `.env` 文件中的 `GITLAB_ROOT_PASSWORD`。
3. 打开群组 **App Lab**。交付链的三个仓库都在里面。

📍 **App Lab**

![群组及其三个项目](../img/01-group.png)

| 仓库 | 作用 | 在真实项目中 |
| --- | --- | --- |
| `back` | API（PHP）及其数据库迁移 | `app/back` |
| `front` | 网站（Node） | `app/front` |
| `deploy` | 只负责部署：不构建任何东西 | `app/deploy` |

你的工作副本在 `repos/back`、`repos/front` 和 `repos/deploy` 中。第一次 `git push` 时会要求登录：用户 `root`，密码同上。

---

## 第 1 课 — 仓库和它的流水线

**要点。** 流水线（pipeline）是 GitLab 针对一次提交运行的一组作业（job）。它由仓库根目录下的 `.gitlab-ci.yml` 文件描述，所以流水线和它所检查的代码一起受版本控制。想逐行读懂这个文件，请看[读懂流水线](GITLAB-CI.zh.md)。

![back 和 front 流水线的五个阶段](../diagrams/01-app-pipeline.zh.svg)

**看。** 打开 `back` 项目。`.gitlab-ci.yml` 和 `Dockerfile` 都在根目录，和代码放在一起。

📍 **App Lab › back**

![back 仓库](../img/02-back-repo.png)

然后打开 **Build ▸ Pipelines**。每一行是一次提交，每个圆圈是一个阶段（stage）。

📍 **App Lab › back › Build › Pipelines**

![back 的流水线列表](../img/03-back-pipelines.png)

点击某个流水线编号。back 有五个按顺序运行的阶段：`quality` → `test` → `image` → `scan` → `staging`。某个作业变红后，它后面的阶段都不会运行。

📍 **App Lab › back › Build › Pipelines › #20**

![back 的流水线，那时还没有扫描](../img/04-back-pipeline.png)

这张图早于阶段 `scan`，它现在位于 `image` 和 `staging` 之间：[知道你交付的是什么](UPDATES.zh.md)。

**动手。** 在 front 中改一处看得见的地方，并推送到 `dev`：

```powershell
cd repos/front
git checkout dev
# 编辑 lib/render.js：例如把 "Front version:" 改成 "Front build:"
git commit -am "feat: my first change"
git push
```

打开 `front` 项目 ▸ **Build ▸ Pipelines**，看四个作业依次变绿。保留这个标签页，后面的课还要用。

**在真实项目中。** 阶段的思路相同（`quality` → `test` → `image` → `staging`）；真实的 front 通常检查更多（翻译、lint、类型检查、单元测试）。

> **速查 — 第 1 课**
> - 📍 **去哪里：** App Lab › *仓库* › Build › Pipelines › *#编号*
> - ⌨️ **输入：** `git checkout dev` → `git commit -am "…"` → `git push`
> - ✅ **记住：** 一次提交，一条流水线。某个作业变红，它后面的所有阶段都会停止。

---

## 第 2 课 — 镜像：只构建一次，先测试，再推送

**要点。** `image:build` 作业把这次提交变成一个 Docker 镜像，标签为 `sha-<提交>`。在预发布环境运行、之后在生产环境运行的，就是这同一个镜像，它不会被重新构建。推送之前，作业会先证明这个镜像能正常工作。

![image:build 在推送之前做了什么](../diagrams/02-image-build.zh.svg)

**看。** 打开某个 `back` 流水线的 `image:build` 作业，从上到下读日志：它构建根目录的 `Dockerfile`，启动一个一次性的 MySQL，用新镜像执行迁移，启动 back，调用它，然后才推送。

📍 **App Lab › back › Build › Jobs › image:build**

![image:build 的日志：迁移已执行、健康检查通过、镜像已推送](../img/05-back-job-image-build.png)

`{"status":"ok","version":"sha-097ac4b3","database":{…}}` 这一行是镜像在报告它自己的版本：镜像的标签和它报告的版本是同一个东西。

然后打开 `back` 项目的 **Deploy ▸ Container registry**。每次构建过的提交都有一个标签。

📍 **App Lab › back › Deploy › Container registry › back**

![容器镜像仓库：每次提交一个标签](../img/06-registry.png)

**动手。** 在第 1 课那次变更的流水线中，打开 front 的 `image:build`，找到 `docker push` 那一行。然后在 front 的容器镜像仓库中找到你的新标签。

**试一试。** 在 `repos/back/tests/run.php` 中故意弄坏一个检查，推送到 `dev`。`test:unit` 变红，`image:build` 不会启动，也不会推送任何镜像。修好后再推送一次。

**在真实项目中。** 作业和标签格式都一样。镜像仓库是公司 GitLab 自带的那个，例如 `gitlab.example.com:5050`。

> **速查 — 第 2 课**
> - 📍 **去哪里：** App Lab › *仓库* › Build › Pipelines › *#编号* › `image:build`，然后 App Lab › *仓库* › Deploy › Container registry
> - 🔎 **找什么：** `applied …` → `{"status":"ok","version":"sha-…"}` → `docker push`
> - ✅ **记住：** 标签 `sha-<提交>` 就是版本。预发布环境和生产环境运行的是同一个镜像，绝不重新构建。

---

## 第 3 课 — 仓库之间的桥梁：`staging:bump`

**要点。** back 和 front 自己不部署任何东西。它们的最后一个作业 `staging:bump` `暂存区：提交` 把新的镜像标签写进 `deploy` 仓库的 `staging.yml` 文件。正是这次提交触发了部署。“哪里运行什么”只由 Git 说了算。

![staging:bump 把新标签写进 deploy 仓库](../diagrams/03-staging-bump.zh.svg)

**看。** 打开 `deploy` 项目 ▸ **Code ▸ Commits**。名为 `chore(staging): …` `例行任务（预发布环境）` 的提交是由一个叫 `pipeline-bot` 的机器人写的，不是人写的。

📍 **App Lab › deploy › Code › Commits**

![deploy 仓库的提交：机器人写入标签](../img/07-deploy-commits.png)

打开其中一个。整个改动只是 `staging.yml` 中的一行。

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![一次 bump 提交：staging.yml 中改了一行](../img/08-bump-commit.png)

**动手。** 第 1 课的流水线变绿后，刷新 `deploy` 的提交列表：会多出一个带有你的标签的 `chore(staging): front sha-…` 提交。

**为什么要用机器人和令牌。** `staging:bump` 使用一个属于 deploy 项目的令牌（`DEPLOY_REPO_TOKEN`）调用 GitLab API。脚本是 back 和 front 中的 `scripts/staging-bump.sh`。如果另一个仓库恰好在同一时刻也写入，它会重试。

**在真实项目中。** 同样的模式：每个应用仓库通过机器人把自己的新标签写进部署仓库。

> **速查 — 第 3 课**
> - 📍 **去哪里：** App Lab › deploy › Code › Commits
> - 🔎 **找什么：** 由 `pipeline-bot` 写的 `chore(staging): back|front sha-…` 提交，每个只改 `staging.yml` 的一行
> - ✅ **记住：** 应用仓库从不部署。它们只把标签写进 deploy 仓库，“哪里运行什么”由 Git 说了算。

---

## 第 4 课 — 预发布环境自动部署

**要点。** `deploy` 的 `main` 分支上出现一次提交，就会启动 deploy 的流水线。它的前六个阶段会更新网关和预发布环境的存储、部署预发布环境（staging）并进行测试，不需要任何人点击。

![deploy 流水线更新并测试预发布环境](../diagrams/04-deploy-staging.zh.svg)

**看。** 打开 `deploy` 项目 ▸ **Build ▸ Pipelines**，点击最新的一个。

📍 **App Lab › deploy › Build › Pipelines › #49**

![deploy 流水线：左边是预发布，右边是生产](../img/09-deploy-pipeline.png)

| 作业 | 做什么 |
| --- | --- |
| `validate` | 对仓库做不接触任何服务器的检查：标签格式正确、绝不使用 `latest`、Compose 文件有效、每个实验室的配置完整、网关配置被 HAProxy 接受 |
| `prepare` | 读取 `staging.yml`，等待两个镜像都出现在镜像仓库中 |
| `gateway:apply` | 让网关与仓库保持一致：主机名、证书、SSH 端口（[第 10 课](#第-10-课--网关所有站点的唯一入口)） |
| `storage:staging` | 让预发布环境的数据存储与 `terraform/staging` 保持一致：S3 存储桶、用户、策略，以及 MySQL 数据库、用户、授权（[第 11 课](#第-11-课--s3-中的文件每个环境一个存储桶)） |
| `deploy:staging` | 拉取镜像、迁移数据库、重启有变化的容器、检查版本 |
| `e2e:staging` | 像用户一样访问已部署的网站：经由网关，使用 HTTPS |

打开 `deploy:staging`。日志分成四个带标题的步骤；作业失败时，最后一个标题就是出错的那一步。

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![deploy:staging 的日志](../img/10-deploy-staging-log.png)

流水线的 **Tests** 标签页显示 `e2e:staging` 的结果。

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![Tests 标签页：预发布环境的冒烟测试](../img/11-tests-report.png)

**Operate ▸ Environments** 显示每个环境上最近一次部署的内容和操作者。

📍 **App Lab › deploy › Operate › Environments**

![环境：staging 和 prod-demo](../img/12-environments.png)

**动手。** 你那次变更对应的 deploy 流水线变绿后，打开 https://staging.localhost ，会看到新的 front 版本。再打开 https://demo.localhost ：生产环境没有变化。第一次打开时浏览器会对证书给出警告：选择 **高级 ▸ 继续前往**（第 10 课会解释原因以及如何去掉警告）。

📍 **https://staging.localhost**

![预发布网站](../img/21-staging-site.png)

**需要知道。**

- `e2e:staging` 变红不会让预发布环境回滚：部署已经完成，你要做的是去读报告。
- 两次推送间隔很近时会产生两条 deploy 流水线，第二条可能在第一条运行检查之前就替换了这一对版本。这时第一条的 `e2e:staging` 会以橙色警告结束（“passed with warnings”），而不是失败：它的那对版本已经不在预发布环境上，没有可判断的东西。请阅读较新那条流水线的检查结果。
- 预发布环境的数据库是实验环境共享 MySQL 上的 `app_staging`。back 通过私有网络 `app-db` 以 `mysql:3306` 访问它，
  使用的用户只能打开这个数据库。

**在真实项目中。** 同样的四个作业。预发布环境是一台有自己地址的真实服务器，例如 `https://staging.example.com`，e2e 作业运行的是一整套浏览器测试（例如 Playwright）。

> **速查 — 第 4 课**
> - 📍 **去哪里：** App Lab › deploy › Build › Pipelines › *#编号*（作业和 Tests 标签页），以及 App Lab › deploy › Operate › Environments
> - 🌐 **检查：** https://staging.localhost 变了，https://demo.localhost 没变
> - ✅ **记住：** `e2e:staging` 变红不会回滚，去读报告。橙色的 "passed with warnings" 表示较新的流水线接手了。

---

## 第 5 课 — 生产环境等人来决定

**要点。** 生产环境绝不会因为一次提交而改变。先由人在 Git 中写明某个实验室*要运行什么*，再点一个按钮表示*现在开始*。

![生产环境只通过发布和一次点击来改变](../diagrams/05-release.zh.svg)

**版本由什么决定。** `deploy` 中的两个文件：

- `releases/1.0.0.yml` 固定了一对在预发布环境验证过的 front + back。一个发布（release）写好之后就不再修改。
- `clients/demo/instance.yml` 中有一行 `release: 1.0.0`。这一行决定了该实验室运行什么。

**看。** 在 `main` 分支的 deploy 流水线中，`prod` 列有一个带 ▸ 按钮的作业 `demo:lancer`。`prod:demo` 列是点击之后会运行的三个作业。

📍 **App Lab › deploy › Build › Pipelines › #32**

![手动按钮 demo:lancer](../img/13-pipeline-manual-button.png)

点击作业名称（不是 ▸）打开它。在 **Variables** 下可以为这一次启动传入选项。`PLAN_SEULEMENT=1` 的意思是：只显示 Terraform 将要做什么，不实际执行。

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![使用 PLAN_SEULEMENT=1 运行 demo:lancer](../img/14-lancer-run-with-variables.png)

**动手：把你的变更发布到生产环境。**

1. 查看预发布环境当前运行的标签：
   ```powershell
   cd repos/deploy
   git checkout main
   git pull
   Get-Content staging.yml
   ```
2. 用这两个标签创建 `releases/1.2.0.yml`（照抄 `releases/1.0.0.yml` 的格式），并在 `clients/demo/instance.yml` 中设置 `release: 1.2.0`。
3. 像真实项目一样，通过合并请求（merge request）提交：
   ```powershell
   git checkout -b release-1.2.0
   git add -A
   git commit -m "release: 1.2.0 for the demo lab"
   git push -u origin release-1.2.0
   ```
   GitLab 会打印一个创建合并请求的链接。打开它，等 `validate` 作业完成，然后合并。
4. 在 `main` 上启动的流水线中，先用 `PLAN_SEULEMENT=1` 运行 `demo:lancer`，并阅读 `demo:infra` 的日志。然后启动一个新的流水线（**Build ▸ Pipelines ▸ New pipeline**），这次真正点击 `demo:lancer` 的 ▸。
5. 打开 https://demo.localhost ：实验室现在显示新的版本。

**回滚。** 重新设置 `release: 1.0.0`，合并，点击 ▸。不需要重新构建任何东西：旧镜像仍在镜像仓库中。

**在真实项目中。** 同样的文件和同样的按钮，每个客户实验室一个：`<lab>:lancer`（例如 `acme:lancer`）。

> **速查 — 第 5 课**
> - 📍 **去哪里：** App Lab › deploy › Build › Pipelines › *#编号* › `demo:lancer` 的 ▸（`prod` 列）
> - 📝 **写什么：** `releases/x.y.z.yml`，以及 `clients/demo/instance.yml` 中的 `release: x.y.z`，通过合并请求提交
> - 🧪 **先安全地试：** `PLAN_SEULEMENT=1`（点击作业名称 › Variables）
> - ↩️ **回滚：** 重新设置上一个发布版本，合并，点击 ▸

---

## 第 6 课 — 基础设施即代码：Terraform

**要点。** 实验室的服务器、存储桶和数据库不是手工创建的。它们在 `terraform/instances/labo/main.tf` 中被描述，Terraform 负责让现实与描述一致。它先给出一个**计划（plan）**，然后**应用（apply）**。

![Terraform：计划、检查、应用、记住](../diagrams/06-terraform.zh.svg)

**看。** 打开一个计划里有东西要添加的 `demo:infra` 作业。计划列出将要新增的内容，应用则把它们创建出来。

📍 **App Lab › deploy › Build › Jobs › demo:infra**

![demo:infra 的日志：先 plan，后 apply](../img/15-infra-log.png)

`Plan: 3 to add, 0 to change, 0 to destroy` 是最先要读的一行。脚本随后会用通俗的话再说一遍；如果计划要销毁某些东西，除非启动时带上 `PROD_REPLACE_VM=1`，否则它拒绝应用。

这一次运行时实验室已经存在，它得到了自己的数据库：这 3 样是数据库、它的用户和用户的权限。从零创建一个实验室有 **9** 样：镜像和服务器，存储桶及其用户、策略和两者之间的绑定，再加上这 3 样。大多数运行没有东西要添加，显示 `No changes`。

Terraform 把它创建过的东西记在**状态**（state）里。这里的状态保存在 GitLab 中：**Operate ▸ Terraform states**。

📍 **App Lab › deploy › Operate › Terraform states**

![demo 实验室的 Terraform 状态，保存在 GitLab 中](../img/18-terraform-states.png)

**动手。** 不做任何改动，在 `main` 上开一条新的流水线，在那里点击 `demo:lancer` 的 ▸，然后打开 `demo:infra`：它会显示 `No changes. Your infrastructure matches the configuration.`。运行两次是安全的。

**试一试。** 用一个新名称构建服务器的模板：`docker build -t applab/vm-template:24.04-r2 --label rev=2 images/vm-template`。把 `clients/demo/instance.yml` 中的 `vm_template` 改成这个名称，合并，点击 ▸。计划想要替换服务器（`2 to add, 2 to destroy`），于是 `demo:infra` 变红并停止。要接受它，就开一条新的流水线，在那里带上 `PROD_REPLACE_VM=1` 运行 `demo:lancer`：在同一条流水线里点击，不会重新启动已经失败的作业。

**在真实项目中。** Terraform 在虚拟化平台（例如 VMware vSphere）上创建真正的虚拟机，并在云服务商那里创建存储桶和 DNS 记录。在这里，它创建的是一个行为像服务器的容器、MinIO 中的一个存储桶，以及共享 MySQL 中的一个数据库。plan / apply / state 的逻辑是一样的。

> **速查 — 第 6 课**
> - 📍 **去哪里：** 作业 `demo:infra`，然后 App Lab › deploy › Operate › Terraform states
> - 🔎 **先读：** `Plan: x to add, y to change, z to destroy`
> - 🛑 **要销毁东西的计划**会让作业停止。只有确实需要时，才在一条新的流水线里带 `PROD_REPLACE_VM=1` 启动。
> - ✅ **记住：** 第二次运行会显示 `No changes.`

---

## 第 7 课 — 配置即代码：Ansible

**要点。** Terraform 创建出一台空服务器。接着 Ansible 通过 SSH 登录，按照一份称为 playbook 的任务清单来配置它。每个任务描述的是一个结果（“这个软件包已安装”），所以第二次运行不会改变任何东西。

![点击之后：创建、准备、部署](../diagrams/07-ansible.zh.svg)

**看。** `demo:socle` 负责准备服务器（`ansible/socle.yml`）。每个任务以 `ok`（已经正确）或 `changed`（Ansible 做了修正）结束。最后一行 `PLAY RECAP` 是汇总。

📍 **App Lab › deploy › Build › Jobs › demo:socle**

![demo:socle 的日志：服务器已准备好](../img/16-socle-log.png)

`demo:deployer` 把发布版本放到服务器上（`ansible/deployer.yml`）：配置、镜像、备份、迁移、启动、检查。启动时，
front 和 back 各运行 `clients/demo/instance.yml` 中 `replicas` 所写数量的副本：`demo` 实验室是两个。

📍 **App Lab › deploy › Build › Jobs › demo:deployer**

![demo:deployer 的日志：备份、迁移、启动、检查](../img/17-deployer-log.png)

注意任务的顺序：数据库在迁移**之前**先备份，网站要等迁移成功之后才重启。在此之前，旧版本一直在提供服务。（这一次运行没有待执行的迁移，所以备份和迁移这两个任务显示 `skipping`。）

📍 **https://demo.localhost**

![demo 实验室的生产网站](../img/22-prod-site.png)

**动手。** 登录服务器，看看 Ansible 在上面留下了什么：

```powershell
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1
```
```bash
cat /etc/motd
sudo ls -la /opt/app /opt/app/backups
```

端口 `2222` 属于网关，由网关转发给服务器（第 10 课）。如果 ssh 提示主机密钥已变化，说明服务器在你上次登录之后被替换过：用 `ssh-keygen -R "[127.0.0.1]:2222"` 忘掉旧密钥。

如果 Windows 对密钥提示 `bad permissions`，说明这台电脑上的其他账户也能读取密钥文件。把它设为只有你能访问，然后重试：`icacls secrets\lab_ssh_key /inheritance:r /grant:r "$($env:USERNAME):F"`。

**试一试。** 运行两次 `demo:lancer`，比较 `demo:socle` 的 `PLAY RECAP`：第二次显示 `changed=0`。

**在真实项目中。** 点击之后同样是这三个作业：`<lab>:infra` → `<lab>:socle` → `<lab>:deployer`。真实项目的 socle 还会配置防火墙、日志轮转、备份和监控。

> **速查 — 第 7 课**
> - 📍 **去哪里：** 作业 `demo:socle` 和 `demo:deployer`
> - 🔎 **找什么：** 每个任务的 `ok` 或 `changed`、最后的 `PLAY RECAP`，以及 deployer 中迁移之前的备份
> - ⌨️ **输入：** `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1`
> - ✅ **记住：** 第二次运行显示 `changed=0`

---

## 第 8 课 — 密钥和 Runner

**要点。** 密码和密钥绝不放在仓库里。它们是保存在 GitLab 中的 CI/CD 变量，在作业运行时才交给作业。另外，作业并不是“在 GitLab 里”运行的：它们运行在一台称为 runner 的机器上。

![密钥来自 GitLab，作业运行在 runner 上](../diagrams/08-secrets-runners.zh.svg)

**看。** `deploy` 项目 ▸ **Settings ▸ CI/CD ▸ Variables**。

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![deploy 项目的 CI/CD 变量](../img/19-variables.png)

| 标签 | 含义 |
| --- | --- |
| **Masked** | 如果这个值出现在作业日志中，会被替换成 `[MASKED]` |
| **Protected** | 只有受保护分支（这里是 `main`）的流水线才能拿到它；功能分支读不到 |
| **File** | 作业拿到的是一个文件路径，文件里存着这个值（用于 SSH 密钥） |

每个环境都有自己的数据库密码：预发布环境用 `STAGING_DB_PASSWORD`，demo 实验室用 `PROD_DEMO_DB_PASSWORD`。
`MYSQL_ROOT_PASSWORD` 是共享 MySQL 的 root 密码：只有 Terraform 用它来创建每个环境的数据库和用户。

**Admin ▸ CI/CD ▸ Runners** 显示执行作业的机器。作业通过标签（`.gitlab-ci.yml` 中的 `tags: [back-runner]`）选择 runner。

📍 **Admin › CI/CD › Runners**

![实验环境的 runner 和它的四个标签](../img/20-runner.png)

**在真实项目中。** 通常是多台机器上的多个 runner：每个应用仓库一个（`back-runner`、`front-runner`），预发布服务器上一个（`staging-runner`），还有一个受保护的用于生产（`deploy-runner`），只有它被允许操作生产环境。实验环境只有一个 runner，同时带着这四个标签。

> **速查 — 第 8 课**
> - 📍 **去哪里：** App Lab › deploy › Settings › CI/CD › Variables，以及 Admin › CI/CD › Runners
> - 🔐 **标签：** Masked = 日志中隐藏 · Protected = 只给 `main` · File = 作业拿到一个路径
> - ✅ **记住：** git 中绝不放密钥。作业通过 `tags:` 选择 runner。

---

## 第 9 课 — 一次数据库变更，从头到尾

**要点。** 表结构变更也是代码。它是 `repos/back/migrations/` 中的一个新 SQL 文件，由流水线在每个环境中按相同的顺序执行，而且只执行一次。

![一个迁移文件，在每个环境中各执行一次](../diagrams/09-migration.zh.svg)

**一台服务器，每个环境一个数据库和一个用户。** 实验环境只有一台 MySQL 服务器 `applab-mysql`，就像托管的数据库服务。
每个环境在上面有自己的数据库（`app_dev`、`app_staging`、`app_demo`），以及一个同名的用户，它只能打开这个数据库：
预发布环境的 back 永远读不到实验室的记录。back 通过私有网络 `app-db` 以 `mysql:3306` 访问它。`demo:deployer`
在迁移之前做的备份，是在该网络上的一个临时 MySQL 客户端容器中运行 `mysqldump`，使用实验室自己的用户，密码放在环境变量中
（绝不出现在命令行上）；备份文件保存在实验室服务器的 `/opt/app/backups/` 中。

**动手。**

1. 创建 `repos/back/migrations/003_add_visit_source.sql`：
   ```sql
   ALTER TABLE visits ADD COLUMN source VARCHAR(50) NULL;
   ```
2. 提交到 `dev` 并推送。
3. 沿着交付链跟踪这次迁移：

| 位置 | 要找什么 |
| --- | --- |
| back 的 `image:build` | 在作业的一次性数据库上，依次出现 `applied 001_create_visits`、`applied 002_create_documents`，然后是 `applied 003_add_visit_source` |
| deploy 仓库的 `deploy:staging` | 步骤 `2/4 migrations`：只有 `applied 003_add_visit_source` |
| 新建发布并点击之后的 `demo:deployer` | 先是 `Back up the database before migrating`，然后是 `applied 003_add_visit_source` |

4. 在预发布环境的数据库中检查结果：
   ```powershell
   docker exec -it applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "DESCRIBE visits; SELECT * FROM schema_migrations"'
   ```

**试一试。** 推送一个带 SQL 错误的迁移。`image:build` 变红，不会推送任何镜像，预发布环境永远看不到它。

**要记住的规则。** 已经合并的迁移绝不修改：新增一个文件。迁移必须在旧版本代码仍在运行时也能正常工作，因为迁移期间提供服务的是旧版本。

**在真实项目中。** 这项工作由框架自带的迁移工具完成（例如 Symfony 的 Doctrine 迁移），迁移前做的备份通常叫做 `pre-migrate`。

> **速查 — 第 9 课**
> - 📝 **写什么：** 新文件 `repos/back/migrations/00N_….sql`，提交到 `dev`，推送
> - 🔎 **找什么：** `image:build` 执行全部迁移，`deploy:staging` 只执行新的那个，`demo:deployer` 先备份再执行新的那个
> - ✅ **记住：** 已合并的迁移绝不修改。它必须在旧代码仍在运行时也能工作。

---

## 第 10 课 — 网关：所有站点的唯一入口

**要点。** 服务器不会被直接访问。它们前面有一台机器接收所有请求，并决定请求去往哪里：防火墙或反向代理。
在实验环境中，这就是运行 HAProxy 的容器 `app-gateway`。预发布环境、实验室站点和实验室的服务器自己都不对外发布任何端口。想逐行读懂它的配置，请看[网关：导览](GATEWAY.zh.md)。

![网关：所有站点和服务器的唯一入口](../diagrams/10-gateway.zh.svg)

| 你访问 | 网关的处理 |
| --- | --- |
| `https://staging.localhost` | 在这里终结 HTTPS，把请求转给预发布环境的 front |
| `https://demo.localhost` | 同样处理，把请求分给实验室 `demo` 的 front 的各个副本 |
| 用 `http://` 访问上述名称 | 重定向到 HTTPS |
| 其他任何名称 | 返回 404 |
| 端口 `2222` | 把 SSH 转发给实验室的服务器，网关无法读取其内容 |

**看。** 网关的配置和其他东西一样，也是代码。`scripts/gateway-render.sh` 根据两样东西生成它：`.gitlab-ci.yml` 中的变量
`STAGING_HOST`，以及每个 `clients/<lab>/instance.yml` 中的 `host` 和 `ssh_port` 两行。作业 `gateway:apply` 分五个带标题的步骤应用它。

📍 **App Lab › deploy › Build › Jobs › gateway:apply**

![gateway:apply 的日志：没有需要改变的内容](../img/23-gateway-log.png)

注意 `certificate: kept`、`configuration: unchanged` 和 `Nothing changed.`：和 Terraform、Ansible 一样，这个作业描述的是结果，
所以第二次运行不会改变任何东西。确实有变化时，HAProxy 会先检查新文件；被它拒绝的文件永远不会替换当前配置。

打开 http://localhost:8404 ，这是网关的状态页。每一块是一条路由。绿色的行是站点的一个有响应的副本；棕色的行（`MAINT`）是空位，留给下一个副本。

📍 **http://localhost:8404**

![网关的状态页](../img/24-gateway-status.png)

**浏览器为什么警告你。** HTTPS 需要证书，而证书只有在由已知机构签发时才被信任。实验环境有自己的证书颁发机构，只为本实验环境创建：
它的证书是 `secrets/gateway_ca.crt`，流水线把它的私钥保存在受保护的 CI/CD 变量中，用来给网关的证书签名。你的浏览器不认识这个机构。
想让 Chrome 和 Edge 在你的 Windows 账户下信任它：

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

撤销：`certutil -delstore -user Root "App Lab local CA"`。

**动手。**

1. 保持状态页打开，停掉预发布环境的 front：`docker stop app-staging-front-1`。几秒内 `staging` 一行变红，
   https://staging.localhost 返回 503。https://demo.localhost 仍然正常：一个站点宕掉不会拖垮另一个。
   重新启动它：`docker start app-staging-front-1`。
2. 看看网关看到了什么：`docker logs --tail 20 app-gateway`。每个请求一行，包含所走的路由和返回的状态码。
3. 访问一个网关不认识的名称：打开 https://localhost 。它回答 `No site is published under this name.`

**试一试。** 把 `clients/demo/instance.yml` 中的 `ssh_port` 改成 `2223` 并合并。`gateway:apply` 会替换网关容器，
因为容器发布的端口在创建时就固定了。服务器不受影响：`ssh -p 2223` 连到的还是同一台机器。之后请改回 `2222`。

**值得知道。**

- 网关后面的站点在私有网络（`app-edge`）上使用明文 HTTP。HTTPS 在网关处终结，只有网关持有证书及其私钥。
- 对于 SSH，网关只负责传送字节。登录仍然发生在你的密钥和服务器之间。
- 一个站点的 front 可以运行多个副本。每个站点是一行 `server-template front 8 …`：最多八个位置，用 Docker 的 DNS
  知道的每个副本来填，请求轮流交给它们。`demo` 实验室运行两个副本，所以状态页显示 `front1` 和 `front2` 在线，空位置显示为
  `MAINT (resolution)`。详见[扩缩容](SCALING.zh.md)。
- 以 `.localhost` 结尾的名称在浏览器中总是指向你自己的电脑，所以实验环境不需要 DNS。

**在真实项目中。** 这扇门是服务器前面的防火墙，上面常常运行着 HAProxy（例如 pfSense）。名称是真实的 DNS 记录，
证书来自公共机构并自动续期；防火墙的规则常常仍然是在它的网页界面里手工修改的：像这里一样由流水线来应用，是比较少见、也更安全的做法。

> **速查 — 第 10 课**
> - 🌐 **打开：** http://localhost:8404 （状态页），以及 `docker logs --tail 20 app-gateway`
> - 🔎 **找什么：** `gateway:apply` 中的 `certificate: kept`、`configuration: unchanged`、`Nothing changed.`
> - 🔐 **一次性信任 HTTPS：** `certutil -addstore -user Root secrets\gateway_ca.crt`
> - ✅ **记住：** 只有一扇门。站点和服务器自己都不对外发布任何端口。

---

## 第 11 课 — S3 中的文件：每个环境一个存储桶

**要点。** 文件不存放在数据库中。数据库只保存关于它的一行记录（标题、文件名、类型、大小以及对象的键），文件本身存放在
**对象存储** S3 中。每个环境都有自己的存储桶和自己的密钥，而这把密钥只能打开这个存储桶：预发布环境永远无法读取或删除实验室的文件。

![上传文档：文件进 S3，记录进 MySQL](../diagrams/11-upload.zh.svg)

**看。** 打开 https://staging.localhost ，点击 **Documents**。上传一个带标题的文件：它会出现在列表中，你可以下载、编辑（改标题或换文件）和删除它。

📍 **https://staging.localhost/documents**

![文档页面：上传表单和列表](../img/25-documents.png)

📍 **https://staging.localhost/documents/2/edit**

![编辑文档：新标题，以及可选的新文件](../img/26-document-edit.png)

点击 **Upload** 时发生了什么，就是本课开头的那张流程图。存储桶是 MinIO，在私有网络 `app-s3` 上以 `s3:9000` 访问；共享的 MySQL 在另一个私有网络 `app-db` 上以 `mysql:3306` 访问。

顺序很重要。文件先写入：记录永远不会指向一个不存在的文件。如果记录写不进去，back 会再把文件删掉。换新文件时，
先用新的键写入新文件，再删除旧文件，所以中途出错时文档仍然可以读取。

**在哪里构建。** 一个 Terraform 模块 `terraform/modules/storage` 描述一个环境的存储：一个存储桶、一个用户，以及一条策略，
允许该用户对这个存储桶执行 `s3:GetObject`、`s3:PutObject`、`s3:DeleteObject` 和 `s3:ListBucket`，除此之外什么都不行。两个地方使用它：

| 环境 | 作业 | Terraform 根目录 | GitLab 中的 state |
| --- | --- | --- | --- |
| 预发布环境 | `storage:staging`，在 `main` 的每条流水线中 | `terraform/staging` | `staging` |
| 实验室 `demo` | `demo:infra`，在点击之后 | `terraform/instances/labo` | `demo` |

实验室的存储桶在模块出现之前就已存在。`terraform/instances/labo/main.tf` 中的 `moved` 块告诉 Terraform，这是同一个存储桶，
只是换了地址，所以计划显示的是 `has moved` 和 `3 to add, 0 to destroy`，而不是“销毁存储桶再创建一个新的”。

同样这两个作业还用第二个模块 `terraform/modules/database` 创建该环境的数据库：一个 MySQL 数据库、一个用户，以及只针对这个数据库的授权。

**密钥。** 它的 secret 是 deploy 项目的一个 CI/CD 变量（`STAGING_S3_SECRET`、`PROD_DEMO_S3_SECRET`）。Terraform 把它交给用户；
`deploy:staging` 和 `demo:deployer` 把它作为 `S3_SECRET_KEY` 交给 back。back 用它给每个请求签名（AWS Signature V4，
在 `repos/back/src/S3Client.php` 中手写，大约四十行，没有使用 SDK）。

**动手。**

1. 在 https://staging.localhost/documents 上传一个文件。
2. 列出存储桶：`docker exec applab-minio mc ls --recursive local/app-staging-media`（这个 MinIO 版本没有网页控制台，`mc` 是它在容器里的命令行工具）。文件位于 `documents/` 下，
   名字是随机的：原始文件名保存在数据库中。
3. 查看那一行记录：`docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM documents"'`。
4. 打开 `storage:staging` 的日志。最后一步用密钥本身证明了隔离：
   `app-staging -> app-staging-media : 200 (allowed)` 以及 `app-staging -> app-demo-media : 403 (refused)`，然后对数据库做同样的证明：
   `app_staging -> database app_staging : allowed` 以及 `app_staging -> database app_demo : refused`。

   📍 **App Lab › deploy › Build › Jobs › storage:staging**

   ![storage:staging 的日志：没有需要改变的内容，然后是隔离证明](../img/27-storage-log.png)

**试一试。** 用 `docker exec applab-minio mc rm local/app-staging-media/documents/<文件名>` 删除那个对象，再点击 **Download**：网站会说明文件已不在存储中。把一个 `.php` 文件改名为 `.txt`
再上传：它会被拒绝，因为类型是根据内容判断的。

**值得知道。**

- back 的 `image:build` 会在镜像旁边启动一个一次性的 MinIO，并在推送镜像之前用 `bin/smoke.php` 把整个 API 走一遍。
  `e2e:staging` 在预发布环境上经由网关再走一遍，并检查对象确实在预发布环境的存储桶中，删除之后又确实消失了。
- 下载总是以附件形式进行，并带有 `X-Content-Type-Options: nosniff`：上传的文件永远不会作为本站的页面运行。
- 实验环境没有病毒扫描、没有按用户的配额，也没有登录：任何能访问网站的人都可以上传。

**在真实项目中。** 存储桶位于云服务商（S3 或兼容 S3 的服务），每个环境有自己的访问密钥，并且密钥会定期轮换。back 使用服务商的 SDK
而不是手写的客户端，常常让浏览器通过短时有效的签名 URL 直接上传到存储桶，并对存储桶做备份或开启版本控制。

> **速查 — 第 11 课**
> - 🌐 **打开：** https://staging.localhost/documents ，然后用 `docker exec applab-minio mc ls --recursive local/app-staging-media` 列出存储桶
> - 🔎 **找什么：** `storage:staging` 中，对自己的存储桶是 `200 (allowed)`，对实验室的存储桶是 `403 (refused)`
> - ✅ **记住：** 文件先进存储桶，记录再进 MySQL。每个环境一把密钥。

---

## 一页看完整条交付链

![完整的交付链](../diagrams/00-whole-chain.zh.svg)

练习时需要随手查的内容（地址、每个页面在哪里、命令、作业、术语、出问题时怎么办）都在[速查表](CHEATSHEET.zh.md)中。

## 从实验环境到真实项目

| 在实验环境中 | 在真实项目中 |
| --- | --- |
| http://localhost:8929 | 公司的 GitLab，例如 `gitlab.example.com` |
| `localhost:5050` | 它自带的容器镜像仓库，例如 `gitlab.example.com:5050` |
| 预发布环境 https://staging.localhost | 一台预发布服务器，例如 `https://staging.example.com` |
| 实验室 `demo`，https://demo.localhost | 每个客户实验室一台服务器，例如 `https://acme.example.com` |
| 容器 `app-gateway`，由 `gateway:apply` 配置 | 服务器前面带反向代理的防火墙 |
| 专为实验环境创建的证书颁发机构 | 公共证书颁发机构 |
| `demo:lancer` | `<lab>:lancer`，每个实验室一个按钮 |
| Docker provider 创建的容器 | 虚拟化平台的 provider 创建的虚拟机（例如 VMware vSphere） |
| 每个环境一个 MinIO 存储桶和用户 | 云服务商处每个环境一个存储桶和访问密钥 |
| 一个共享的 MySQL，每个环境一个数据库和一个用户 | 托管的数据库服务，或者每个环境一台数据库服务器 |
| `autoscale.py` 增减实验室的副本 | 编排系统（Kubernetes、云服务商的自动扩缩容） |
| `bin/migrate.php` | 框架自带的迁移工具 |
| 一个 runner 带四个标签 | 分布在不同机器上的多个 runner |

更多可以尝试的内容见[实验环境 README](../../README.md) 中的练习。
