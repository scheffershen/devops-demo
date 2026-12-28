# GitLab：逐页导览

[English](GITLAB.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

GitLab 位于 http://localhost:8929 ，是实验环境的三个仓库所在的地方。它运行它们的流水线、保存它们的镜像、记住哪里运行什么，并保管密钥。本指南按新手遇到它们的顺序，逐个参观 GitLab 的页面：每个页面做什么用、怎么到达、要看哪里，以及**不要**点什么。每张截图都来自这个实验环境。你不需要任何 GitLab 基础。流水线本身做什么，请看[读懂流水线](GITLAB-CI.zh.md)；本指南讲的是界面。

| 部分 | 页面 |
| --- | --- |
| 进入 | 1 登录 · 2 首页 · 3 顶栏 |
| 代码 | 4 群组 · 5 一个项目 · 6 文件 · 7 提交 · 8 分支 · 9 合并请求 |
| 流水线 | 10 流水线 · 11 一个作业和它的日志 · 12 手动运行 · 13 流水线编辑器 · 14 测试报告 |
| 交付了什么 | 15 容器镜像仓库 · 16 环境 · 17 Terraform 状态 |
| 设置和人员 | 18 CI/CD 变量 · 19 受保护分支 · 20 成员 · 21 Admin 区域和 runner |
| 一页汇总 | 22 速查表 · 23 术语 · 24 每个初学者都会犯的错误 |

![在 GitLab 里的头十分钟：一条路线，十个页面](../diagrams/gl-01-first-tour.zh.svg)

**怎么读这份指南。** 每张截图都有一条深色横条，上面是 **📍 路径**：从左侧菜单或前一个页面到达这里要点击的地方。带编号的红框标出要点击的地方，按顺序点击。在只需要看的页面上，编号是图例，在图片下方解释。每一页都以一个**速查**框结束。GitLab 的菜单是英文的，所以页面名称保持英文。流程图使用教程的配色（黄色：你，灰色：GitLab 本身，蓝色：代码和流水线，紫色：deploy 仓库，绿色：正在运行的东西）。

---

## 进入

### 第 1 页 — 登录

http://localhost:8929 打开的是登录页面。

📍 **http://localhost:8929**

![GitLab 登录页面](../img/30-gitlab-sign-in.png)

1. **Username**：`root`，实验环境的管理员。
2. **Password**：`devops-lab` 中 `.env` 文件里 `GITLAB_ROOT_PASSWORD` 的值。永远不要把它粘贴到别的地方。
3. **Sign in**。

GitLab 第一次启动需要 3 到 5 分钟：在此之前，这个地址没有响应，或者显示 502 页面。

> **速查 — 第 1 页**
> - 🔑 **root** + `.env` 中的 `GITLAB_ROOT_PASSWORD`
> - ⏳ **没有响应，或 502**：GitLab 还在启动
> - ✅ **记住**：密码只留在 `.env` 里；永远不进 git、聊天或截图

### 第 2 页 — 首页

登录之后，GitLab 显示 **Your work › Home**：需要你处理的事项，以及最近的动态。

📍 **Your work › Home**

![首页：你的工作](../img/31-gitlab-home.png)

1. **Projects** 列出你能打开的所有项目。实验环境有三个，都在群组 **App Lab** 中。

底部的 **Follow the latest updates** 显示最近的推送：这里是 `deploy` 的一次推送到 `main`。顶部的黄色横幅是给管理员看的、关于某个 GitLab 设置的消息：不用管它，它和实验环境的工作无关。左上角的 GitLab 图标总能把你带回这里。

> **速查 — 第 2 页**
> - 🏠 **首页**：你的待办事项、你的合并请求、最近的推送
> - 📂 **Projects**：通往三个仓库的路
> - ✅ **记住**：在任何页面，左上角的图标都能带你回家

### 第 3 页 — 顶栏

每个页面的顶部都是同一条栏。这里是在群组 **App Lab** 上：

📍 **App Lab**

![顶栏和群组页面](../img/32-gitlab-top-bar.png)

1. **Search or go to…**：输入项目、页面或文件名的几个字母。快捷键是 `/`。
2. **+**：新建东西（一个项目、一个合并请求、一个代码片段）。
3. **你的计数**：分配给你的工作项、合并请求和待办事项。
4. **Admin**：Admin 区域，针对整个 GitLab（第 21 页）。只有管理员能看到它。
5. **你的头像**：你的个人资料、偏好设置、**Sign out**（退出登录）。
6. 群组中的一个项目：点击它的名字打开它。

![每个 GitLab 页面都有同样的四个部分](../diagrams/gl-02-page-anatomy.zh.svg)

在顶栏下面，每个页面的布局都一样：**左侧菜单**、**面包屑**（`App Lab / front / Pipelines`：点击任意一段就能往上返回），以及页面本身。页面上的深色按钮是它的主要操作；⋮ 按钮里是其余的操作。

> **速查 — 第 3 页**
> - 🔎 **/** 在任何地方都能打开搜索
> - 🧭 **面包屑**带你往上返回：页面 → 项目 → 群组
> - ✅ **记住**：深色按钮是页面的主要操作；点之前先读一读它

---

## 代码

### 第 4 页 — 群组 App Lab

**群组**把项目和在这些项目上工作的人聚在一起。实验环境有一个群组 **App Lab**（http://localhost:8929/app-lab ），里面有三个项目。

📍 **App Lab**

![群组 App Lab 和它的三个项目](../img/01-group.png)

1. 左侧菜单中的 **App Lab**：群组自己的页面。

![GitLab 装着什么：一个实例、一个群组、三个项目](../diagrams/gl-03-what-it-holds.zh.svg)

| 项目 | 存放什么 |
| --- | --- |
| `back` | API，用 PHP 写成（[back 仓库指南](BACK.zh.md)） |
| `front` | 网站，用 Node 写成（[front 仓库指南](FRONT.zh.md)） |
| `deploy` | 哪里运行什么，以及让它发生的作业（[deploy 仓库指南](DEPLOY.zh.md)） |

第四个项目 `updates` 比这些图来得晚：它存放提议新版本的机器人（[知道你交付的是什么](UPDATES.zh.md)）。

群组设置的东西适用于它的三个项目：它的**成员**（第 20 页）和它的 **CI/CD 变量**，比如 `DEPLOY_REPO_TOKEN`，back 和 front 用它往 deploy 仓库里写东西（第 18 页）。

> **速查 — 第 4 页**
> - 👥 **群组 App Lab**：三个项目，每个仓库一个
> - 🔗 **http://localhost:8929/app-lab** 是实验环境各指南中所有路径的起点
> - ✅ **记住**：在群组上设置的东西（成员、变量）适用于其中的每个项目

### 第 5 页 — 项目的首页

点击一个项目的名字。它的首页显示它的文件、最近一次提交和一份摘要。

📍 **App Lab › front**

![项目 front 的首页](../img/33-gitlab-project.png)

1. **分支**：你正在看的分支（这里是 `main`）。点击它可以看别的分支，比如 `dev`。
2. **Code**：用 `git clone` 克隆仓库的地址。实验环境的仓库已经克隆在 `repos/` 中了。
3. **History**：改动过你所看内容的提交（第 7 页）。
4. **Create merge request**：GitLab 注意到最近有一次推送到 `dev`，提议把它合并（第 9 页）。

最近一次提交旁边的绿色勾号是它的流水线结果：绿色通过，红色失败，蓝色运行中。点击它打开流水线（第 10 页）。左侧菜单现在显示的是项目的各个部分；顶部固定的条目（Members、Branches、Merge requests、Pipelines）是快捷方式。

back 的项目看起来一样：

📍 **App Lab › back**

![项目 back 的首页](../img/02-back-repo.png)

1. 群组页面或搜索中的 **back**。

> **速查 — 第 5 页**
> - 🌿 **分支按钮**切换你看到的内容：`main`、`dev`……
> - ✅/❌ **提交旁边的勾号**是它的流水线；点击它
> - ✅ **记住**：左侧菜单里固定的条目就是你每天用的快捷方式

### 第 6 页 — 文件，以及 Edit 按钮

点击文件夹打开它，点击文件阅读它。

📍 **App Lab › front › Code › Repository › server.js**

![项目 front 的一个文件](../img/34-gitlab-file.png)

1. 左侧菜单中的 **Code** 打开代码部分。
2. **Repository**：文件，以树的形式显示在左边。
3. **server.js**：文件本身，带行号。点击行号可以得到指向这一行的链接。
4. **Edit**：在浏览器里修改文件并**提交**它。在实验环境中，请改为用你的编辑器修改 `repos/` 中的文件：你在那里推送之前先测试（[开发环境](DEV.zh.md)）。

文件上方的 **Blame** 显示每一行最后是谁改的，在哪次提交中。

> **速查 — 第 6 页**
> - 📄 **Code › Repository**：文件，在顶部选择的分支上
> - 🔗 **点击行号**得到一个可以分享的链接
> - ✅ **记住**：**Edit** 会真的提交；在实验环境中，请在 `repos/` 中编辑并推送

### 第 7 页 — 提交

**提交**（commit）是保存下来的一次修改，带着它的作者、说明和差异。

📍 **App Lab › deploy › Code › Commits**

![项目 deploy 的提交](../img/07-deploy-commits.png)

1. **Code**。
2. **Commits**：最新的在前面。在 `deploy` 中，名为 `chore(staging): …` 的提交是由 `pipeline-bot` 写的，它是 `staging:bump` 的机器人（[教程第 3 课](TUTORIAL.zh.md)）。

点击一个提交，逐行查看它改了什么：红色的行被删除，绿色的行被添加。

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![一次提交：新的镜像标签被写进 staging.yml](../img/08-bump-commit.png)

1. **Code**。
2. **Commits**。
3. **这次提交**：这里，机器人改了 `staging.yml` 的一行，即预发布环境必须运行的镜像标签。

> **速查 — 第 7 页**
> - 📜 **Code › Commits**：每一次修改，最新的在前，带作者
> - 🤖 **pipeline-bot** 写下 `deploy` 中的 `chore(staging)` 提交
> - ✅ **记住**：红色 = 删除，绿色 = 添加；短哈希（`4683e69f`）在任何地方都代表一次提交

### 第 8 页 — 分支

**分支**是一条工作线。back 和 front 有 `main` 和 `dev`；推送到 `dev` 会更新预发布环境。

📍 **App Lab › front › Branches**

![项目 front 的分支](../img/35-gitlab-branches.png)

1. **Branches**，左侧菜单中固定的条目（也在 **Code** 下面）。
2. 分支 `dev` 上的 **New**：从它开始一个合并请求（第 9 页）。
3. **protected**：`main` 是受保护的（第 19 页）。**default** 表示克隆时默认所在的分支。

每一行上的 ✅ 是这个分支最近一次提交的流水线。`0 | 10` 表示 `dev` 落后 `main` 0 个提交，领先 10 个。

> **速查 — 第 8 页**
> - 🌿 **分支**：`main`（受保护、默认）和 `dev`（推送到预发布环境）
> - 🔢 **落后 | 领先**：一个分支离 `main` 有多远
> - ✅ **记住**：在 `repos/` 中用 git 创建分支；这个页面是用来看的

### 第 9 页 — 合并请求

**合并请求**（MR）请求把一个分支合入另一个分支，通常是合入 `main`。其他人可以阅读修改、发表评论，并在有人点击 **Merge** 之前看到流水线。

![合并请求：从一个分支到 main](../diagrams/gl-04-merge-request.zh.svg)

**Code › Merge requests** 列出所有合并请求；实验环境现在没有打开的合并请求。**New merge request**（或第 5 页的 **Create merge request** 按钮）打开表单：

📍 **App Lab › front › Merge requests › New merge request**

![新合并请求的表单](../img/36-gitlab-new-mr.png)

1. **From `dev` into `main`**：两个分支。**Change branches** 可以选别的分支。
2. **Title**：GitLab 建议使用最近一次提交的说明。写下这次修改做了什么。
3. **Assignee**：谁负责它。紧挨着下面的 **Reviewer** 是应该阅读它的人。

底部的 **Create merge request** 创建它（此时还没有合并任何东西）。合并请求随后有几个标签页：**Overview**（讨论和流水线）、**Commits**、**Pipelines**、**Changes**（差异）。只有在流水线变绿之后才点击 **Merge**：只有当项目开启了 **Pipelines must succeed**（Settings › Merge requests）时，GitLab 才会在流水线变红时禁用这个按钮，所以这条规则要靠你自己遵守。

在实验环境中，deploy 仓库的发布要经过一个合并请求：`validate` 作业在它上面运行，然后你再合并（[deploy 仓库指南](DEPLOY.zh.md)）。合并说明的是*运行什么*；`demo:lancer` 的 ▸ 说明的是*现在*（第 12 页）。

> **速查 — 第 9 页**
> - 🔀 **合并请求**：从一个分支合入 `main`，带着它的差异、流水线和讨论
> - 🟢 **流水线变绿之后**才点 **Merge**
> - ✅ **记住**：创建合并请求不会改变任何东西；**Merge** 才会

---

## 流水线

### 第 10 页 — 流水线

**流水线**是 GitLab 针对一次提交运行的一组作业。每个项目都有自己的流水线。

📍 **App Lab › back › Build › Pipelines**

![项目 back 的流水线](../img/03-back-pipelines.png)

1. 左侧菜单中的 **Build**。
2. **Pipelines**：最新的在前，每条都有它的状态（**passed**、**failed**、**running**、**canceled**、**skipped**）、编号、分支和提交，以及每个阶段一个小圆圈。

点击一条流水线的编号，查看它的作业：

📍 **App Lab › back › Build › Pipelines › #20**

![back 的一条流水线：它的阶段和作业](../img/04-back-pipeline.png)

1. **Build**。
2. **Pipelines**。
3. **#20**：这条流水线。它的列是**阶段**，从左到右运行；每个方框是一个**作业**。

deploy 的流水线更宽，手动作业在最后：

📍 **App Lab › deploy › Build › Pipelines › #49**

![deploy 仓库的一条流水线](../img/09-deploy-pipeline.png)

1. **Build**。
2. 面包屑中的 **Pipelines**。
3. **#49**。

> **速查 — 第 10 页**
> - 🚦 **Build › Pipelines**：每次提交一行；✅ 通过，❌ 失败，🔵 运行中
> - 🔢 **点击编号**查看阶段和作业
> - ✅ **记住**：红色的作业会停止它后面的阶段；没有构建完的东西不会继续往前走

### 第 11 页 — 一个作业和它的日志

在流水线中或在 **Build › Jobs** 中点击一个作业，阅读它的**日志**：它运行的每条命令以及打印的内容。

📍 **App Lab › back › Build › Jobs › image:build**

![image:build 的日志](../img/05-back-job-image-build.png)

1. **Build**。
2. **Jobs**：项目的每个作业，最新的在前。
3. **image:build**：这个作业。它的日志占满页面；右侧面板给出它的耗时、它的 runner、它的提交和它的流水线。

**从末尾开始**读日志：最后几行说明它是否通过，如果没有，是哪条命令失败了。日志上方的按钮可以 **Retry**（重新运行）或 **Cancel**（取消）这个作业。在测试作业上 Retry 没有坏处，但在部署作业上，它会再部署一次。

对比一下，一个部署作业的日志：

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![deploy:staging 的日志](../img/10-deploy-staging-log.png)

1. **Build**。
2. **Jobs**。
3. **deploy:staging**：它的四个带标题的步骤；显示的最后一个就是它停下的地方。

> **速查 — 第 11 页**
> - 📜 **作业日志**：先读最后几行
> - 🔁 **Retry** 重新运行它：对测试无害，对部署作业来说就是一次新的部署
> - ✅ **记住**：`python status.py --log <仓库> <作业>` 在终端里显示同样的日志（[STATUS.zh.md](STATUS.zh.md)）

### 第 12 页 — 手动运行流水线或作业

**New pipeline** 在一个分支上运行项目的流水线，不需要推送：

📍 **App Lab › deploy › Build › Pipelines › New pipeline**

![运行新流水线的表单](../img/37-gitlab-new-pipeline.png)

1. **分支**。
2. **Variable key** 和 3. **Variable value**：只用于这次运行的可选设置。
4. **New pipeline**：启动它。在 `deploy` 上，`main` 上的一条流水线会更新网关和预发布环境：只有你确实想这样做时才点击它。

**手动作业**等待一次点击。在 deploy 流水线中，`demo:lancer` 就是发布到生产环境的按钮：

📍 **App Lab › deploy › Build › Pipelines › #32**

![demo:lancer 的手动按钮](../img/13-pipeline-manual-button.png)

1. **Build**。
2. **Pipelines**。
3. **#32**。
4. `demo:lancer` 的 **▸**：立即运行它，不带选项。

要带选项运行，请点击它的**名字**，而不是 ▸：

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![带变量运行 demo:lancer](../img/14-lancer-run-with-variables.png)

1. **Build**。
2. **Jobs**。
3. **demo:lancer**。
4. **Variables**：比如 `PLAN_SEULEMENT` = `1`，只做计划，不改变任何东西（[教程第 5 课](TUTORIAL.zh.md)）。

> **速查 — 第 12 页**
> - ▶️ **New pipeline**：一个分支、可选的变量，然后点按钮
> - 🚀 **demo:lancer 的 ▸** 发布到生产环境；点它的名字打开带变量的表单
> - ✅ **记住**：这些就是会改变东西的按钮；点之前读两遍

### 第 13 页 — 流水线编辑器

流水线由 `.gitlab-ci.yml` 文件描述。**流水线编辑器**显示它、检查它，并把它画出来。

📍 **App Lab › front › Build › Pipeline editor**

![front 的流水线编辑器](../img/38-gitlab-ci-editor.png)

1. **Build**。
2. **Pipeline editor**。
3. **Pipeline syntax is correct**：GitLab 读了这个文件，没有发现错误。如果有错，会在这里用红色显示，并指出行号。
4. **Validate**：模拟一条流水线而不运行它。**Visualize** 画出阶段和作业。

**Edit** 在浏览器里修改这个文件，底部的 **Commit changes** 会把它提交到分支，从而启动一条流水线。在实验环境中，用编辑器来阅读和检查；在 `repos/` 中修改 `.gitlab-ci.yml` 并推送。每一行的含义见[读懂流水线](GITLAB-CI.zh.md)。

> **速查 — 第 13 页**
> - 🧩 **Build › Pipeline editor**：`.gitlab-ci.yml`，边读边检查
> - 🔍 **Validate / Visualize**：模拟或画图，不运行任何东西
> - ✅ **记住**：**Commit changes** 会真的提交并启动一条流水线

### 第 14 页 — 测试报告

作业可以发布它们的测试结果。GitLab 把它们汇总在流水线的 **Tests** 标签页中。

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![deploy 流水线的测试报告](../img/11-tests-report.png)

1. **Build**。
2. **Pipelines**。
3. **#49**。
4. **Tests**：每个测试套件一行。点击一个套件可以看到每个测试，以及失败测试的消息。

在实验环境中，这份报告来自 `e2e:staging`，它像用户一样经由网关访问预发布环境（[教程第 4 课](TUTORIAL.zh.md)）。

> **速查 — 第 14 页**
> - 🧪 **流水线 › Tests**：按套件列出通过、失败和跳过的测试
> - ✅ **记住**：失败的测试会在这里写出自己的名字；细节在作业日志里

---

## 交付了什么

### 第 15 页 — 容器镜像仓库

**镜像仓库**（registry）保存流水线构建出的镜像。每个镜像都标记为 `sha-<提交>`。

📍 **App Lab › back › Deploy › Container registry › back**

![back 的镜像](../img/06-registry.png)

1. 左侧菜单中的 **Deploy**。
2. **Container registry**。
3. **back**：镜像仓库。打开它查看它的标签。

一个镜像只由 `image:build` 构建一次，然后同一个标签在预发布环境和生产环境中运行。镜像仓库也在 `localhost:5050` 上响应 `docker pull`（[教程第 2 课](TUTORIAL.zh.md)）。

> **速查 — 第 15 页**
> - 📦 **Deploy › Container registry**：镜像，标记为 `sha-<提交>`
> - ✅ **记住**：绝不用 `latest`；删除一个标签可能会弄坏仍在运行它的环境

### 第 16 页 — 环境

**环境**是应用运行的地方：`staging`、`prod-demo`。GitLab 记得部署到那里的是哪次提交、什么时候、由哪个作业部署的。

📍 **App Lab › deploy › Operate › Environments**

![deploy 仓库的环境](../img/12-environments.png)

1. **Operate**。
2. **Environments**：每个环境一行，带着它最近的一次部署和指向站点的链接。

> **速查 — 第 16 页**
> - 🌍 **Operate › Environments**：哪里运行什么、从什么时候开始、由哪个作业部署
> - ✅ **记住**：这个页面只是显示；做决定的是 deploy 仓库的文件（[DEPLOY.zh.md](DEPLOY.zh.md)）

### 第 17 页 — Terraform 状态

Terraform 保存一份**状态**（state）：它对自己创建过的东西（实验室的服务器、它的存储桶）的记忆。GitLab 存放这份状态。

📍 **App Lab › deploy › Operate › Terraform states**

![deploy 仓库的 Terraform 状态](../img/18-terraform-states.png)

1. **Operate**。
2. **Terraform states**：每个实验室一份状态，带着最后修改它的作业。

一份状态的 ⋮ 菜单可以锁定它或删除它。这两件事都不要手动做：删除的状态会让 Terraform 忘记已经存在的东西（[教程第 6 课](TUTORIAL.zh.md)）。

> **速查 — 第 17 页**
> - 🗂️ **Operate › Terraform states**：Terraform 的记忆，每个实验室一份
> - ✅ **记住**：永远不要手动删除一份状态

---

## 设置和人员

### 第 18 页 — CI/CD 变量

密码、密钥和令牌永远不放在 git 中：它们是 **CI/CD 变量**，在作业运行时交给作业。

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![deploy 项目的 CI/CD 变量](../img/19-variables.png)

1. **Settings**。
2. **CI/CD**，然后展开 **Variables**。

每个变量都有几个标志：**Masked**（在作业日志中隐藏）、**Protected**（只交给受保护分支的流水线，比如 `main`）、**Expanded**。页面下方的 **Group variables (inherited)** 来自群组 App Lab，比如 `DEPLOY_REPO_TOKEN`（[搭建 GitLab](BOOTSTRAP.zh.md)）。这些值一直是隐藏的，直到有人点击 **Reveal values**：永远不要在共享的屏幕上这样做。

> **速查 — 第 18 页**
> - 🔐 **Settings › CI/CD › Variables**：作业的密钥；群组变量适用于三个项目
> - 🙈 **Masked**：在日志中隐藏 · **Protected**：只给 `main`
> - ✅ **记住**：永远不要在共享屏幕上显示变量值；永远不要把它复制进 git

### 第 19 页 — 受保护分支

**受保护分支**不是任何人都能推送、合并或删除的。

📍 **App Lab › front › Settings › Repository › Protected branches**

![front 的受保护分支](../img/40-gitlab-protected-branches.png)

1. **Settings**，然后 **Repository**。
2. **Protected branches**：点击标题展开它。
3. 默认分支 **main** 是受保护的。
4. **Allowed to merge**（允许合并）：Maintainers。
5. **Allowed to push and merge**（允许推送和合并）：Maintainers。它下面的开关 **Allowed to force push**（允许强制推送）是关闭的：没有人能改写 `main` 的历史。

这就是为什么受保护的 CI/CD 变量（第 18 页）只交给 `main` 的流水线：只有 Maintainer 能把代码放到那里。

> **速查 — 第 19 页**
> - 🛡️ **Settings › Repository › Protected branches**：谁可以合并、推送、强制推送
> - ✅ **记住**：每个项目的 `main` 都是受保护的；**Unprotect**（取消保护）不是解决办法

### 第 20 页 — 成员

**Members** 列出谁能打开一个项目，以及他们的**角色**。

📍 **App Lab › front › Manage › Members**

![front 的成员](../img/39-gitlab-members.png)

1. **Members**，一个固定的条目（也在 **Manage** 下面）。
2. **Role**：`root` 是 **Owner**，继承自群组 App Lab。
3. **Invite members**：添加一个人，带角色和截止日期。

| 角色 | 简单地说，能做什么 |
| --- | --- |
| Guest、Reporter | 阅读，以及评论 |
| Developer | 推送到不受保护的分支，运行流水线 |
| Maintainer | 还能推送和合并到受保护分支，修改大部分设置 |
| Owner | 一切，包括删除项目 |

> **速查 — 第 20 页**
> - 👤 **Manage › Members**：谁、什么角色、到什么时候
> - ✅ **记住**：给能完成工作的最小角色

### 第 21 页 — Admin 区域和 runner

顶栏中的 **Admin** 打开整个 GitLab 的设置，超出任何群组或项目。只有管理员能看到它。

📍 **Admin › Dashboard**

![Admin 区域](../img/41-gitlab-admin.png)

1. **Users**：所有账户。实验环境有 `root`（Administrator）、`pipeline-bot`，以及两个 GitLab 自己创建的账户。
2. **CI/CD**：runner，在 **CI/CD › Runners** 下面。

**runner** 是执行作业的机器，这里就是容器 `applab-runner`：

📍 **Admin › CI/CD › Runners**

![实验环境的 runner](../img/20-runner.png)

1. **Admin**。
2. **CI/CD**。
3. **Runners**：实验环境的 runner、它的标签，以及它是否 **online**（在线）。流水线一直停在 **pending** 通常意味着 runner 离线了（[教程第 8 课](TUTORIAL.zh.md)）。

> **速查 — 第 21 页**
> - 🛠️ **Admin**：整个 GitLab 的用户、runner 和设置
> - 🏃 **Admin › CI/CD › Runners**：在线吗？流水线 pending = 来这里看
> - ✅ **记住**：只有指南要求时才修改 Admin 设置

---

## 第 22 页 — 速查表：一张表列出所有页面

| 我想…… | 页 | 📍 路径 |
| --- | --- | --- |
| 登录 | 1 | http://localhost:8929 ，`root` |
| 找一个项目或页面 | 3 | `/`，然后输入 |
| 打开三个仓库 | 4 | App Lab |
| 阅读一个文件 | 6 | *项目* › Code › Repository |
| 看谁改了什么 | 7 | *项目* › Code › Commits |
| 看分支 | 8 | *项目* › Branches |
| 提议一次合入 `main` 的修改 | 9 | *项目* › Merge requests › New merge request |
| 看流水线 | 10 | *项目* › Build › Pipelines |
| 读一个作业的日志 | 11 | *项目* › Build › Jobs › *作业* |
| 不推送就运行一条流水线 | 12 | *项目* › Build › Pipelines › New pipeline |
| 发布到生产环境 | 12 | deploy › Build › Pipelines › *#编号* › `demo:lancer` 的 ▸ |
| 检查 `.gitlab-ci.yml` | 13 | *项目* › Build › Pipeline editor › Validate |
| 读测试报告 | 14 | *流水线* › Tests |
| 看镜像 | 15 | *项目* › Deploy › Container registry |
| 看哪里运行什么 | 16 | deploy › Operate › Environments |
| 看 Terraform 的记忆 | 17 | deploy › Operate › Terraform states |
| 看密钥的名字 | 18 | *项目* › Settings › CI/CD › Variables |
| 看谁可以推送到 `main` | 19 | *项目* › Settings › Repository › Protected branches |
| 看谁有访问权限 | 20 | *项目* › Manage › Members |
| 检查 runner | 21 | Admin › CI/CD › Runners |

**会改变东西的按钮**：Edit（6、13）、Create merge request 和 Merge（9）、Retry（11）、New pipeline 和 ▸（12）、Reveal values（18）、Unprotect（19）、Invite members（20）。其他的都只是显示。

---

## 第 23 页 — 术语

| 术语 | 含义 | 页 |
| --- | --- | --- |
| 实例（instance） | 一套 GitLab 安装：这里就是容器 `applab-gitlab` | 21 |
| 群组（group） | 项目和人员放在一起：App Lab | 4 |
| 项目（project） | 一个 git 仓库，带着它的流水线、镜像仓库和设置 | 5 |
| 分支（branch） | 一条工作线：`main`、`dev` | 8 |
| 提交（commit） | 保存下来的一次修改，用一个短哈希命名 | 7 |
| 合并请求（MR） | 请求把一个分支合入另一个分支 | 9 |
| 流水线（pipeline） | 针对一次提交运行的作业，分阶段进行 | 10 |
| 作业（job） | 流水线中的一个步骤，带着它的日志 | 11 |
| 手动作业 | 等待一次点击的作业：`demo:lancer` | 12 |
| 镜像仓库（registry） | 存放镜像的地方 | 15 |
| 环境（environment） | 应用运行的地方：`staging`、`prod-demo` | 16 |
| CI/CD 变量 | 交给作业的设置或密钥 | 18 |
| 受保护分支 | 只有某些角色才能修改的分支 | 19 |
| 角色（role） | 成员可以做什么：从 Guest 到 Owner | 20 |
| Runner | 执行作业的机器 | 21 |

---

## 第 24 页 — 每个初学者都会犯的错误

| 你看到的现象 | 原因 | 怎么办 |
| --- | --- | --- |
| http://localhost:8929 没有响应，或显示 502 | GitLab 还在启动 | `docker compose up -d` 之后等 3 到 5 分钟 |
| 指向一个项目的链接显示 "404" 或登录页面 | 你没有登录；私有项目是隐藏的 | 登录（第 1 页） |
| 菜单条目不在指南说的地方 | 它所在的部分是折叠的 | 点击部分的名字（**Build**、**Code**……）展开它 |
| 左侧菜单不见了 | 窗口太窄，或菜单被收起了 | 把窗口拉宽，或再点一次左下角的 **Collapse sidebar** |
| 流水线一直处于 **pending** | runner 离线了 | Admin › CI/CD › Runners（第 21 页） |
| 推送到 `main` 被拒绝 | `main` 是受保护的 | 推送到一个分支，然后打开一个合并请求（第 9 页） |
| **Merge** 是灰色的 | 合并请求是草稿、它的流水线还在运行，或者项目要求流水线变绿 | 标记为就绪、等待，或修好红色的作业（第 11 页） |
| 一次 Retry 又部署了一次 | Retry 会重新运行作业，部署作业也一样 | 正常：只有在有意时才对部署作业点 Retry |
| 用 **Edit** 做的修改启动了一条流水线 | Edit 会提交到分支 | 正常；在实验环境中，请改为在 `repos/` 中编辑 |
| 首页或 Admin 区域里的黄色横幅 | 给管理员看的、关于某个 GitLab 设置的消息 | 不用管它；它和实验环境的工作无关 |

---

## 在真实项目中

真实的 GitLab 有很多群组和子群组，人们用公司账户（SSO）登录，而不是一个共享的 `root`。合并请求在 **Merge** 之前需要审批，受保护的分支和环境决定谁可以部署到哪里，runner 是共享的机器，有自己的标签。页面还是这些页面：Code 看历史，Build 看流水线，Deploy 和 Operate 看交付了什么，Settings 看密钥和规则。一旦你知道每个页面在哪里，任何一个 GitLab 都会让你觉得熟悉。
