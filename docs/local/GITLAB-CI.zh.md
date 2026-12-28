# 读懂流水线：一步一步看 `.gitlab-ci.yml`

[English](GITLAB-CI.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

三个仓库的根目录下各有一个名为 `.gitlab-ci.yml` 的文件。本指南先解释这个文件是什么，然后从最短的一个开始，逐行阅读这三个文件。你不需要任何 DevOps 基础。如果你已经做完了[教程](TUTORIAL.zh.md)，本指南就是它的配套读物：教程展示 GitLab 里发生了什么，本指南展示让这些事情发生的那个文件。

| 文件 | 仓库 | 行数 | 一句话说明它做什么 |
| --- | --- | --- | --- |
| `repos/front/.gitlab-ci.yml` | front | 80 | 检查代码，构建 front 镜像，并把它告诉 deploy 仓库 |
| `repos/back/.gitlab-ci.yml` | back | 101 | 同上，另外还要让镜像连上真实的数据库和真实的 S3 存储进行测试 |
| `repos/deploy/.gitlab-ci.yml` | deploy | 120 | 什么都不构建：它更新网关、部署预发布环境并测试它 |
| `repos/deploy/ci/labo.yml` | deploy | 70 | 一个实验室的生产按钮，被上面那个文件引入（include） |

**怎么读这份指南。** 流程图展示一段 YAML 做了什么，颜色与教程相同（黄色：人，蓝色：back 或 front，紫色：deploy，绿色：被保存或正在运行，灰色：GitLab 和 runner，红色：失败）。当指南让你去 GitLab 的某个页面时，会附上一张截图：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 9 步和第 10 步汇总了全部内容，命令则在[速查表](CHEATSHEET.zh.md)中。

---

## 第 1 步 — `.gitlab-ci.yml` 是什么？

它是一份**菜谱**。每次你推送一个提交，GitLab 就读取这个提交里的这个文件并照着执行：“先检查代码，再运行测试，再构建镜像……”。这样执行一次就叫一条**流水线（pipeline）**。在本实验环境中，除了生产按钮之外，你从不需要手动启动流水线：`git push` 就够了。

阅读之前要知道三件事：

1. **这个文件跟着代码走。** 它和其他文件一样被提交。一个提交的流水线使用的是*这个提交中的* `.gitlab-ci.yml`，所以在某个分支上可以试验流水线的修改，而不影响 `main`。
2. **文件名是固定的。** GitLab 只认仓库根目录下名为 `.gitlab-ci.yml` 的文件。开头的点表示它是隐藏文件：在 Windows 资源管理器里能看到，但用 `ls` 时需要 `ls -a`。
3. **它是 YAML 格式。** YAML 是一种文本格式，**缩进表示层级**。用两个空格，绝不用 Tab。缩进错误是最常见的流水线错误。

十秒钟 YAML 入门：

```yaml
name: value            # 一个键和它的值
list: [a, b, c]        # 写在一行里的列表
other_list:            # 同样的列表，每行一项
  - a
  - b
group:                 # 一个键，它的值是更多的键（缩进）
  inner: 1
script:
  - |                  # "|" = 下面几行原样保留：一小段 shell 脚本
    echo one
    echo two
# 注释：GitLab 忽略 "#" 之后的所有内容
```

> **速查 — 第 1 步**
> - 📄 **文件：** 名字必须是 `.gitlab-ci.yml`，放在仓库根目录，和代码一起提交
> - ↹ **缩进：** 两个空格，绝不用 Tab
> - ✅ **记住：** 一个提交的流水线使用的是*这个提交中的*文件

---

## 第 2 步 — 你需要知道的六个词

| 词 | 含义 | 在 GitLab 中哪里能看到 |
| --- | --- | --- |
| **流水线（pipeline）** | 菜谱针对一个提交的一次执行 | **Build ▸ Pipelines** |
| **作业（job）** | 菜谱中的一项任务，例如 `lint`。它有一个名字和一段 `script` | 流水线中的一个方框 |
| **阶段（stage）** | 一列作业。各列从左到右依次运行；同一列中的作业并排同时运行 | 流水线中的各列 |
| **Runner** | 真正运行作业的程序。这里是你电脑上的容器 `applab-runner` | **Admin ▸ CI/CD ▸ Runners** |
| **镜像（image）** | 作业运行所用的 Docker 镜像：每个作业都会得到一个全新、干净的容器 | 作业日志的开头几行 |
| **变量（variable）** | 交给作业的一个值，例如 `$CI_COMMIT_SHORT_SHA`（提交的短哈希） | **Settings ▸ CI/CD ▸ Variables** |

📍 **App Lab › back › Build › Pipelines › #20**

![一条流水线：每一列是一个阶段，每个方框是一个作业](../img/04-back-pipeline.png)

一个作业的运行顺序：

1. runner 问 GitLab“有我的活吗？”，然后领到作业。
2. 它用作业的 `image` 启动一个新容器。
3. 它把仓库在流水线那个提交时的内容复制进容器。
4. 它逐行运行 `script` 中的命令。**第一条失败的命令会让作业停止，作业变红。**
5. 它运行 `after_script`（如果有的话），即使作业失败了也会运行。
6. 它扔掉这个容器。什么都不会留下，除了作业推送到别处的东西（一个镜像、一个提交），或作为**制品**（artifact）保存的文件（GitLab 会保留的文件，见第 5 步）。

![一个作业从开始到结束是怎样运行的](../diagrams/ci-01-job-run.zh.svg)

实验环境的一个细节：runner 把你电脑上的 Docker 共享给它的作业。所以作业可以运行 `docker build` 或启动容器：它用的就是你在用的那个 Docker。

> **速查 — 第 2 步**
> - 📍 **在哪里看：** App Lab › *仓库* › Build › Pipelines › *#编号*；runner 在 Admin › CI/CD › Runners
> - 🔁 **一个作业：** 用 `image` 新建容器 → 复制仓库 → `script` → `after_script` → 删除容器
> - ✅ **记住：** 第一条失败的命令会让作业停止。只有推送的镜像、提交和制品会留下来。

---

## 第 3 步 — 从头到尾读 front 的文件

在本页旁边打开 `repos/front/.gitlab-ci.yml`。它是三个文件中最短的。我们一块一块地读。

![从文件到流水线：每一块做什么](../diagrams/ci-03-file-to-pipeline.zh.svg)

### 3.1 `workflow`：到底要不要有流水线？

```yaml
workflow:
  rules:
    - if: $CI_COMMIT_TAG =~ /^v/
    - if: $CI_COMMIT_BRANCH
```

`workflow` 管的是**整条**流水线，在任何作业之前。GitLab 从上往下检查规则，遇到第一条匹配的就停下。没有一条匹配 = 没有流水线。

- `$CI_COMMIT_TAG =~ /^v/`：这次推送的是一个以 `v` 开头的标签（例如 `v1.2.0`）。`=~` 表示“符合这个模式”。
- `$CI_COMMIT_BRANCH`：这次推送是在某个分支上，任何分支都行。单独写一个变量表示“它已设置且不为空”。

所以：每个分支和每个 `v…` 标签都有流水线，其他情况（例如别的标签）都没有。

### 3.2 `stages`：各列

```yaml
stages: [quality, test, image, scan, staging]
```

五列，按这个顺序。作业用 `stage:` 说明自己属于哪一列。一列只有在它前面那一列全部变绿后才开始。如果 `lint`（`quality` 列）失败，测试根本不会运行：不会浪费时间去测试连语法都不对的代码。

### 3.3 `default`：所有作业共用的设置

```yaml
default:
  tags: [front-runner]
```

`default` 下的所有内容都会复制到每个作业里。`tags` 用来选择 runner：只有带 `front-runner` 标签的 runner 才会接这些作业。在实验环境中，一个 runner 带着全部四个标签（`back-runner`、`front-runner`、`staging-runner`、`deploy-runner`）。在真实项目中它们是四台机器，这样 front 的构建永远不用排在一次部署后面等待。

📍 **Admin › CI/CD › Runners**

![实验环境的 runner 和它的四个标签](../img/20-runner.png)

### 3.4 两个最小的作业

```yaml
lint:
  stage: quality
  image: node:24.24.0-alpine
  script:
    - npm run lint

test:unit:
  stage: test
  image: node:24.24.0-alpine
  script:
    - npm test
```

这就是一个完整的作业：一个**名字**（`lint`）、一个**列**（`stage`）、一个**容器**（`image`）和若干**命令**（`script`）。`node:24.24.0-alpine` 是官方的 Node 24 镜像（精简版）。三个数字指明一个确切的版本：[为什么](UPDATES.zh.md#第-1-步--固定写出完整的版本)。`npm run lint` 和 `npm test` 运行的是 `package.json` 中定义的内容，和在你电脑上一模一样。

> `test:unit` 中的冒号只是名字的一部分。GitLab 不会赋予它任何含义；这只是一种给名字分组的习惯（`test:unit`、`test:e2e`……）。

### 3.5 `image:build`：只构建一次，证明它能用，再推送

这个作业产出交付物：一个 Docker 镜像。

```yaml
image:build:
  stage: image
  image: docker:29.9.3-cli
  variables:
    IMAGE_SHA_TAG: "sha-${CI_COMMIT_SHORT_SHA}"
    PROBE_NAME: "front-ci-${CI_JOB_ID}"
```

- `image: docker:29.9.3-cli`：一个只带 `docker` 命令的容器。它和你电脑上的 Docker 通信。
- `variables`：只对这个作业设置的值。`IMAGE_SHA_TAG` 会变成例如 `sha-206e9b28`：**镜像以提交命名**，所以你总能知道里面是哪份代码。`CI_JOB_ID` 每个作业都不同，所以两个作业永远不会用到同一个容器名。

然后是 `script`，逐行来看：

```yaml
    - export APP_VERSION="${CI_COMMIT_TAG:-$IMAGE_SHA_TAG}"
```
页面上将显示的版本号。`${A:-B}` 表示“如果 A 已设置就用 A，否则用 B”：在标签 `v1.2.0` 上，版本就是 `v1.2.0`；在分支上，就是 `sha-…`。

```yaml
    - echo "$CI_REGISTRY_PASSWORD" | docker login -u "$CI_REGISTRY_USER" --password-stdin "$CI_REGISTRY"
```
登录镜像仓库（`localhost:5050`）。这三个变量由 GitLab 提供给每个作业；没有人在文件里写过密码。`--password-stdin` 让密码不出现在命令行中，因此它永远不会出现在日志里。

```yaml
    - docker build --build-arg APP_VERSION="$APP_VERSION" -t "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG" .
```
根据 `Dockerfile` 构建镜像，并命名为 `localhost:5050/app-lab/front:sha-…`。版本号是唯一被写进镜像的东西；各种地址（`API_BASE`……）在容器启动时才读取。

```yaml
    - docker run -d --name "$PROBE_NAME" -e API_BASE=http://127.0.0.1:9/ "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG"
```
把镜像启动一次，故意给它一个不通的 API 地址。front 仍然必须能回应 `/health`。

```yaml
    - |
      ok=0
      for i in $(seq 1 30); do
        if body=$(docker exec "$PROBE_NAME" wget -qO- http://127.0.0.1:3000/health 2>/dev/null); then ok=1; break; fi
        sleep 1
      done
      ...
```
一小段 shell 脚本（这正是 `|` 的用处）：每秒请求一次 `/health`，最多 30 秒。如果始终没有回应，就打印容器的日志并 `exit 1`，作业因此变红。接着检查 `/health` 报告的是不是刚刚构建的版本。**一个启动不了的镜像永远不会被推送。**

```yaml
    - docker push "$CI_REGISTRY_IMAGE:$IMAGE_SHA_TAG"
    - |
      if [ -n "${CI_COMMIT_TAG:-}" ]; then
        docker tag ... "$CI_REGISTRY_IMAGE:$CI_COMMIT_TAG"
        docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_TAG"
      fi
```
把镜像推送到镜像仓库（GitLab 中的 **Deploy ▸ Container Registry**）。在 `v…` 标签上，同一个镜像会多一个名字 `v1.2.0`。它是同一个镜像，不是重新构建的。

📍 **App Lab › back › Deploy › Container registry › back**

![镜像仓库：每次构建过的提交一个标签](../img/06-registry.png)

```yaml
  after_script:
    - docker rm -f "front-ci-${CI_JOB_ID}" >/dev/null 2>&1 || true
```
收尾清理：无论作业成功还是失败，都删除测试容器。`|| true` 表示“这里永远不要失败”。注意 `after_script` 运行在一个新的 shell 中：`script` 里 `export` 的值已经没有了，但 `variables:` 中的值还在。

### 3.6 `image:scan`：里面有没有已知的漏洞？

```yaml
image:scan:
  stage: scan
  image:
    name: aquasec/trivy:0.77.0@sha256:…
    entrypoint: [""]
  variables: …
  script:
    - trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "$CI_REGISTRY_IMAGE:sha-$CI_COMMIT_SHORT_SHA"
```

[Trivy](https://trivy.dev/) 列出刚刚推送的镜像里的软件包，再和一份公开的已知漏洞清单比较。一个**严重的**、并且**已有修复的**漏洞会让作业变红，`staging:bump` 就不会开始。修复几乎总是换一个更新的基础镜像。[知道你交付的是什么](UPDATES.zh.md)讲解每个选项、变红时怎么办，以及提议新版本的机器人。

### 3.7 `staging:bump`：通往 deploy 仓库的桥

```yaml
staging:bump:
  stage: staging
  image: alpine:3.20.10
  rules:
    - if: $CI_COMMIT_BRANCH == "dev"
  needs: ["image:scan"]
  script:
    - apk add --no-cache curl jq >/dev/null
    - sh scripts/staging-bump.sh
```

- 作业上的 `rules`：**只有**某条规则匹配时，这个作业才会被加入流水线。这里是：只在 `dev` 分支上。在其他分支上，流水线在 `image:scan` 之后就结束了。
- `needs: ["image:scan"]`：`image:scan` 一变绿就开始，不用等它那一列的其他作业。如果写成 `image:build`，扫描还没有结果，预发布环境就已经收到镜像了。名字加了引号，因为它含有冒号；加引号是稳妥的习惯。
- `apk add`：Alpine 的软件包安装器。作业容器是全新的，所以每次运行都要安装工具。
- `scripts/staging-bump.sh` 使用群组变量 `DEPLOY_REPO_TOKEN` 调用 GitLab API，把新标签写到 **deploy 仓库**中 `staging.yml` 的 `front:` 那一行。这次提交会启动 deploy 流水线（第 5 步）。

把长的逻辑放在 `scripts/` 里是一种选择：YAML 说明*什么时候*、*在哪里*，脚本说明*怎么做*，而且 shell 脚本可以单独阅读和测试。

**一行概括 front 流水线：**
`lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`（仅在 `dev` 上）。

> **速查 — 第 3 步**
> - 🧱 **一个作业** = 一个名字 + `stage` + `image` + `script`
> - 🏷️ **镜像名：** `sha-${CI_COMMIT_SHORT_SHA}`，在标签上再加一个 `v1.2.0`（同一个镜像，不是重新构建）
> - 🚦 **只在 dev 上：** `rules: - if: $CI_COMMIT_BRANCH == "dev"` · **等扫描：** `needs: ["image:scan"]`
> - ✅ **记住：** YAML 说明*什么时候*、*在哪里*，`scripts/` 说明*怎么做*

---

## 第 4 步 — back 的文件：形状相同，测试更大

打开 `repos/back/.gitlab-ci.yml`。第 1 到 22 行就是换了工具的 front 文件：

| | front | back |
| --- | --- | --- |
| runner 标签 | `front-runner` | `back-runner` |
| `lint` 和 `test:unit` 的镜像 | `node:24.24.0-alpine` | `php:8.3.38-cli-alpine` |
| `lint` | `npm run lint` | 对每个 PHP 文件执行 `php -l`（遍历 `public/`、`src/`、`bin/`、`tests/` 的循环） |
| `test:unit` | `npm test` | `php tests/run.php` |
| `staging:bump` | 写 `front:` | 写 `back:` |

区别在于 `image:build`。back 掌管数据，所以“镜像能启动”还不足以证明它没问题：它还必须**连得上数据库和存储**。这个作业为自己搭建一个小世界，在里面测试镜像，然后把它拆掉：

1. **一个私有网络**，只给这个作业用：`docker network create "$NETWORK"`（`back-ci-net-<作业 id>`）。
2. **一个临时的 MySQL**，在这个网络上，使用 `docker/ci.env` 中的假值。它们不是密钥：这个数据库只存在几分钟，谁也访问不到。
3. **一个临时的 MinIO**（S3 存储），在同一个网络上。它在启动时创建自己的存储桶。
4. **由镜像自己运行数据库迁移**，运行两次：
   ```yaml
   - docker run --rm --network "$NETWORK" -e DATABASE_URL "$BUILT" php bin/migrate.php
   - docker run --rm --network "$NETWORK" -e DATABASE_URL "$BUILT" php bin/migrate.php | grep "Nothing to migrate"
   ```
   第二次运行必须发现无事可做。这证明同一个迁移永远不会执行两次，这在真实数据库上很重要。
5. **启动 back 本身**，然后做三项检查：`/api/v1/health?db=1&storage=1` 回应了正确的版本；记录一次访问确实写入了 `{"visits":1}`；`php bin/smoke.php` 在数据库**和**存储桶中创建、读取、替换并删除一个文档。
6. 只有到这时，才执行 `docker push`。
7. `after_script` 删除三个容器和网络，即使前面失败了也会删除。

![back 的 image:build：搭起一个小世界，用完拆掉](../diagrams/ci-04-back-image-build.zh.svg)

这和 front 是同一个思路，只是走得更远：**绝不发布一个你没亲眼看到能正常工作的镜像**。

📍 **App Lab › back › Build › Jobs › image:build**

![back 的 image:build 日志：迁移、健康检查、推送](../img/05-back-job-image-build.png)

**一行概括 back 流水线：**
`lint` → `test:unit` → `image:build`（带 MySQL + MinIO）→ `image:scan` → `staging:bump`（仅在 `dev` 上）。

> **速查 — 第 4 步**
> - 📍 **在哪里看：** back 流水线中 `image:build` 的日志
> - 🔎 **找什么：** `applied …`，然后 `Nothing to migrate`，然后 `{"status":"ok",…}`，然后 `docker push`
> - ✅ **记住：** 绝不发布一个你没亲眼看到能正常工作的镜像

---

## 第 5 步 — deploy 的文件：只部署，不构建

打开 `repos/deploy/.gitlab-ci.yml`。这个仓库没有应用代码。它的文件说明**什么在哪里运行**：`staging.yml`（预发布环境上的那一对镜像）、`releases/*.yml`、`clients/<lab>/instance.yml`，以及 Terraform 和 Ansible。它的流水线把这些文件变成正在运行的网站。这里会出现很多新关键字；一次看一个。先看全景图：

![deploy 流水线：哪些作业存在，它们传递什么](../diagrams/ci-05-deploy-jobs.zh.svg)

### 5.1 带合并请求的 `workflow`

```yaml
workflow:
  rules:
    - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
    - if: '$CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS'
      when: never
    - if: '$CI_COMMIT_BRANCH'
```

按顺序阅读这些规则：
1. 打开或更新了一个合并请求 → 有流水线。
2. 推送到一个**已经有**打开的合并请求的分支 → `when: never`，没有流水线。没有这条规则，一次推送会得到两条一样的流水线（一条给分支，一条给合并请求）。
3. 其他任何分支上的推送 → 有流水线。

这些规则加了引号，因为里面有 `"` 和 `&&`：给整行加引号可以避免 YAML 误读。

![workflow: rules，从上往下检查](../diagrams/ci-02-workflow-rules.zh.svg)

### 5.2 Stages、`include`、`variables`、`default`

```yaml
stages: [validate, prepare, gateway, storage, deploy, e2e, prod, prod:demo]

include:
  - local: ci/labo.yml
    inputs:
      lab: demo

variables:
  STAGING_HOST: staging.localhost

default:
  image: docker:29.9.3-cli
```

- 八列。最后两列是生产；`prod:demo` 是实验室 `demo` 的那一列。
- `include` 在创建流水线时把另一个文件粘贴进来。`ci/labo.yml` 存放**一个**实验室的作业；`inputs: lab: demo` 填好它的空白（第 6 步）。新增一个实验室 = 再加一个 `include` 和一个阶段。
- 顶层的 `variables` 会提供给每个作业。
- `default: image`：除非另有说明，每个作业都在 Docker CLI 镜像中运行。

### 5.3 隐藏作业和 `!reference`：规则只写一次

```yaml
.on-main:
  rules:
    - if: '$CI_COMMIT_BRANCH == "main" && $CI_PIPELINE_SOURCE != "merge_request_event"'
```

以点开头的名字是一个**隐藏作业**：GitLab 永远不会运行它。它是一段可以复用的配置。后面的作业这样写：

```yaml
  rules: !reference [.on-main, rules]
```

意思是“把 `.on-main` 的 `rules` 放在这里”。五个作业共用一条规则：**它们只在 `main` 上存在**。在合并请求或其他分支上，流水线只有 `validate`。

### 5.4 `validate`：不需要任何服务器的检查

```yaml
validate:
  stage: validate
  tags: [staging-runner]
  before_script:
    - apk add --no-cache openssl >/dev/null
  script:
    - sh scripts/validate.sh
```

没有 `rules`，所以它在每条流水线上都会运行，包括合并请求。它读取仓库中的文件，在拼写错误到达服务器之前就把它挡下来。`before_script` 在 `script` 之前、在同一个 shell 中运行；它通常是安装工具的地方。[部署之前先检查](VALIDATE.zh.md)讲解它的每一项检查。

### 5.5 `prepare`：把值传给后面的作业

```yaml
prepare:
  stage: prepare
  tags: [staging-runner]
  rules: !reference [.on-main, rules]
  timeout: 20m
  script:
    - sh scripts/staging-wait-images.sh
  after_script:
    - rm -rf "$CI_PROJECT_DIR/.docker-config"
  artifacts:
    reports:
      dotenv: tags.env
    expire_in: 1 day
```

- 脚本读取 `staging.yml`，然后等待两个镜像都出现在镜像仓库中。为什么要等？back 和 front 是分别推送到 `dev` 的；先完成的那个的 `staging:bump` 提交到这里时，另一个镜像可能还没准备好。
- `timeout: 20m`：20 分钟后 GitLab 会终止这个作业（默认是一小时）。
- `artifacts`：容器被扔掉之后 GitLab 仍会保留的文件。`dotenv` 报告比较特殊：GitLab 读取 `tags.env`（`FRONT_TAG=sha-…`、`BACK_TAG=sha-…`），并**把每一行变成一个变量**，交给 `needs: [prepare]` 的作业。一个作业就是这样把值交给下一个作业的。
- `expire_in: 1 day`：制品一天后删除。
- `after_script` 删除脚本写在磁盘上的镜像仓库登录信息。

### 5.6 `gateway:apply`：一次只运行一个，以及环境（environment）

```yaml
gateway:apply:
  stage: gateway
  tags: [deploy-runner]
  rules: !reference [.on-main, rules]
  resource_group: gateway
  environment:
    name: gateway
    url: http://localhost:8404
```

- `resource_group: gateway`：在所有流水线中，这个组同一时间只运行一个作业。如果两次推送同时到达，第二个 `gateway:apply` 会等第一个结束。两个程序同时改写同一份 HAProxy 配置会把它弄坏。
- `environment`：GitLab 把这个作业记录为一次对 “gateway” 的部署，并在 **Operate ▸ Environments** 中显示，附带一个指向 `url`（HAProxy 状态页）的链接。

📍 **App Lab › deploy › Operate › Environments**

![环境：每个环境最近一次部署了什么、由谁部署](../img/12-environments.png)

### 5.7 `storage:staging`：一个换了启动命令的镜像

```yaml
storage:staging:
  stage: storage
  tags: [staging-runner]
  rules: !reference [.on-main, rules]
  needs: ["gateway:apply"]
  resource_group: storage-staging
  image:
    name: hashicorp/terraform:1.9
    entrypoint: [""]
```

- `image` 的完整写法，带 `name` 和 `entrypoint`。Terraform 镜像被设计成一启动就运行 `terraform`。而 runner 想运行它自己的 shell 脚本，所以用 `entrypoint: [""]` 取消这个启动命令。任何“工具型”镜像（Terraform 以及许多其他镜像）都需要这个技巧。
- 脚本用 Terraform 创建**预发布环境的数据存储**：它在 MinIO 中的存储桶、用户和策略，以及它在共享 MySQL 上的数据库、用户和授权。然后证明预发布环境的密钥和用户能访问预发布环境的存储桶和数据库，而且只能访问它们。它的 `before_script` 会加上 `docker-cli`：数据库检查要运行一个临时的 MySQL 客户端容器。

### 5.8 `deploy:staging` 和 `e2e:staging`

```yaml
deploy:staging:
  needs: [prepare, "gateway:apply", "storage:staging"]
  resource_group: staging
  environment:
    name: staging
    url: https://staging.localhost
  ...

e2e:staging:
  needs: [prepare, "deploy:staging"]
  resource_group: staging
  allow_failure:
    exit_codes: [3]
  artifacts:
    when: always
    expire_in: 7 days
    paths: [e2e-results/]
    reports:
      junit: e2e-results/junit.xml
```

- `deploy:staging` 需要三个作业：来自 `prepare` 的标签、一个认识预发布环境的网关，以及已经存在的存储桶和数据库。它拉取这一对镜像，迁移数据库，并重启有变化的部分。它不启动任何数据库：预发布环境的数据库在共享的 MySQL 上，一直在运行。
- 两者共用 `resource_group: staging`：对预发布环境的部署和测试永远不会同时进行。
- `allow_failure: exit_codes: [3]`：如果脚本以退出码 3 结束，作业显示橙色警告而不是红色，流水线仍然通过。退出码 3 表示“更新的流水线已经把另一对镜像放到了预发布环境上，现在测试会评判错误的版本”。其他任何失败仍然是红色。
- `artifacts: when: always`：**即使作业失败**也保留结果。那恰恰是你最想看它们的时候。
- `reports: junit`：GitLab 读取这个 XML 文件，并在流水线的 **Tests** 标签页中显示每一项检查。

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![Tests 标签页：e2e:staging 的 junit 报告](../img/11-tests-report.png)

**`main` 上的 deploy 流水线：**
`validate` → `prepare` → `gateway:apply` → `storage:staging` → `deploy:staging` → `e2e:staging`，然后是每个实验室的生产按钮（第 6 步），它会等一个人来点。

> **速查 — 第 5 步**
> - 📍 **在哪里看：** App Lab › deploy › Build › Pipelines › *#编号*（作业和 Tests 标签页），以及 App Lab › deploy › Operate › Environments
> - 🔑 **关键字：** `!reference` 复用规则 · `dotenv` 传递值 · `resource_group` 一次只运行一个 · `entrypoint: [""]` 用于工具型镜像 · `environment` 记录一次部署
> - ✅ **记住：** 在合并请求或其他分支上，只运行 `validate`

---

## 第 6 步 — `ci/labo.yml`：一个文件，每个实验室一组按钮

这个文件被 `.gitlab-ci.yml` 为每个实验室引入一次。它是一个**带空白的模板**。

![ci/labo.yml：一个模板，每个实验室一组作业](../diagrams/ci-06-labo-template.zh.svg)

### 6.1 空白：`spec: inputs`

```yaml
spec:
  inputs:
    lab:
      description: Lab identifier (folder name under clients/)
      regex: ^[a-z][a-z0-9]*(-[a-z0-9]+)*$
---
```

- `---` 上面的部分声明空白。这里只有一个：`lab`。`regex` 会在创建流水线时拒绝不合规的名字（例如含有大写字母或空格）。
- `---` 下面，每个 `$[[ inputs.lab ]]` 都会被替换成 `include` 中给出的值（`demo`）。所以 `$[[ inputs.lab ]]:lancer` 就变成了作业 `demo:lancer`。

> 不要把 `$[[ inputs.lab ]]` 和 `$LAB` 弄混。前者在**创建流水线时**填入，只填一次。后者是普通变量，在**作业运行时**读取。

### 6.2 共用的基础，然后 `extends`

```yaml
.labo-$[[ inputs.lab ]]:
  tags: [deploy-runner]
  image:
    name: hashicorp/terraform:1.9
    entrypoint: [""]
  resource_group: prod-$[[ inputs.lab ]]
  environment:
    name: prod-$[[ inputs.lab ]]
    action: prepare
  variables:
    LAB: $[[ inputs.lab ]]
  before_script:
    - apk add --no-cache python3 ansible-core openssh-client jq openssl >/dev/null
```

又是一个隐藏作业：这个实验室所有作业的基础。作业中写 `extends: .labo-demo` 就会把它全部复制过来，作业再添加或覆盖自己需要的部分。注意三点：

- `resource_group: prod-demo`：实验室 `demo` 永远不会同时运行两次；另一个实验室有它自己的组，所以两个实验室可以并行运行。
- `environment` 带 `action: prepare`：作业属于环境 `prod-demo`，但**不算作一次部署**。只有最后一个作业写的是 `action: start`。
- 一个镜像包含三种工具：Terraform（镜像自带），加上 Python 和 Ansible（由 `before_script` 安装）。

### 6.3 按钮：`when: manual`

```yaml
$[[ inputs.lab ]]:lancer:
  extends: .labo-$[[ inputs.lab ]]
  stage: prod
  rules:
    - if: '$CI_COMMIT_BRANCH == "main" && $CI_PIPELINE_SOURCE != "merge_request_event"'
      when: manual
      allow_failure: true
  script:
    - ...
    - sh scripts/lancer-mode.sh "$LAB"
  artifacts:
    paths: [lancer.env]
    expire_in: 7 days
```

- `when: manual`：作业会被创建，但要等一个人点击 ▶。**它是整条交付链中唯一的手动作业。** 生产环境永远不会自己改变。
- `allow_failure: true`：没有它，等待中的按钮会让流水线处于 “blocked”（阻塞）状态。有了它，流水线显示为绿色，按钮只是在等待它的时机。
- 脚本把所有检查再做一遍（文件、Terraform 格式、Ansible 语法），然后把这次启动的**模式**写入 `lancer.env`。通过 **Run job with variables**，你可以传入 `PLAN_SEULEMENT=1`（显示 Terraform 计划，什么都不应用）或 `PROD_REPLACE_VM=1`（接受一个会替换虚拟机的计划）。
- 为什么用文件而不用变量？在作业之间传递的变量，会输给同名的项目变量或群组变量。放在 `artifacts` 中的文件不会被这样覆盖。

📍 **App Lab › deploy › Build › Pipelines › #32**

![prod 列中 demo:lancer 的手动按钮](../img/13-pipeline-manual-button.png)

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![带变量运行作业：PLAN_SEULEMENT=1](../img/14-lancer-run-with-variables.png)

### 6.4 自动接着运行的链条：`needs`

```yaml
$[[ inputs.lab ]]:infra:
  needs: ["$[[ inputs.lab ]]:lancer"]
$[[ inputs.lab ]]:socle:
  needs: ["$[[ inputs.lab ]]:infra", "$[[ inputs.lab ]]:lancer"]
$[[ inputs.lab ]]:deployer:
  needs: ["$[[ inputs.lab ]]:socle", "$[[ inputs.lab ]]:lancer"]
  environment:
    name: prod-$[[ inputs.lab ]]
    action: start
```

这三个作业没有 `when: manual`，却也在等待。`needs` 让每个作业在前一个变绿时开始，所以点击 `demo:lancer` 就会启动整条链：

1. `demo:infra` — Terraform 创建或更新实验室的虚拟机、它的 S3 存储桶，以及它在共享 MySQL 上的数据库。
2. `demo:socle` — Ansible 准备虚拟机。
3. `demo:deployer` — Ansible 安装 `clients/demo/instance.yml` 中指定的发布版本并检查它。它的 `action: start` 会在 **Operate ▸ Environments** 中记录一次真正的部署。

每个作业还都 `needs` 了 `demo:lancer`。在 GitLab 中，`needs` 还意味着“下载那个作业的制品”，所以每个作业都能拿到 `lancer.env`。

> **速查 — 第 6 步**
> - 📍 **在哪里看：** App Lab › deploy › Build › Pipelines › *#编号*，`prod` 列（`demo:lancer` 的 ▸）
> - 🧩 **模板：** `include` + `inputs: lab: demo` 在创建流水线时把每个 `$[[ inputs.lab ]]` 填好，只填一次
> - 🖱️ **唯一的手动作业：** `when: manual` + `allow_failure: true`；其余作业通过 `needs` 自动接着运行
> - ✅ **记住：** `$[[ inputs.lab ]]` = 创建流水线时，`$LAB` = 作业运行时

---

## 第 7 步 — 四个文件如何协同工作

![完整的交付链](../diagrams/00-whole-chain.zh.svg)

front 和 back 的文件从不部署。deploy 的文件从不构建。**它们之间唯一的联系，是对 `staging.yml` 的一行提交。** 这种分工正是整个设计的要点：构建和部署由不同的部分负责，也分别受到检查。

---

## 第 8 步 — 自己动手试试

每个练习只需几分钟。在 `devops-lab/` 中运行 `python status.py --wait` 观察结果，或者查看 **Build ▸ Pipelines**。

1. **添加你的第一个作业。** 在 `repos/front` 中新建一个分支，并在 `.gitlab-ci.yml` 末尾加上：
   ```yaml
   hello:
     stage: quality
     image: alpine:3.20
     script:
       - echo "Hello from commit $CI_COMMIT_SHORT_SHA on branch $CI_COMMIT_BRANCH"
   ```
   ```powershell
   cd repos/front
   git switch dev
   git switch -c try-ci
   # 加上这个作业，然后：
   git commit -am "ci: try a hello job"
   git push -u origin try-ci
   ```
   `hello` 和 `lint` 在同一列中并排运行。没有 `staging:bump` 方框：因为分支不是 `dev`。之后用 `git switch dev`、`git branch -D try-ci` 和 `git push origin --delete try-ci` 删除这个分支。
2. **故意弄坏它。** 在同一个分支上，把 `hello` 的 `script:` 用 Tab 而不是空格缩进，然后推送。GitLab 会拒绝这个文件，并显示一条标着 “yaml invalid”、没有任何作业的流水线：YAML 错误就是这个样子。
3. **看一列停下来。** 让 `lint` 失败（在 `script` 第一行加上 `exit 1`）并推送。`test:unit` 和 `image:build` 保持灰色：一列只有在前一列变绿后才会开始。
4. **读一读 GitLab 真正使用的文件。** 在 deploy 项目中打开 **Build ▸ Pipeline editor** 的 **Full configuration** 标签页（📍 App Lab › deploy › Build › Pipeline editor）。你会看到已经粘贴进 `ci/labo.yml`、并且每个 `$[[ inputs.lab ]]` 都被替换成 `demo` 的 `.gitlab-ci.yml`。
5. **只看计划，不应用。** 在 deploy 的一条 `main` 流水线上（其中 `demo:lancer` 还没运行过），点击这个作业的名字（不是 ▶）。它的页面可以添加变量：添加 `PLAN_SEULEMENT` = `1` 并运行。`demo:infra` 会显示 Terraform 计划，什么都不会改变（教程第 5 课有这个页面的截图）。

---

## 第 9 步 — 关键字速查表

| 关键字 | 含义 | 实验环境中的例子 |
| --- | --- | --- |
| `workflow: rules` | 这次推送到底要不要有流水线？ | 三个文件都有 |
| `stages` | 各列，按顺序 | `[quality, test, image, scan, staging]` |
| `default` | 复制到每个作业中的设置 | `tags: [front-runner]` |
| `stage` | 作业所在的列 | `stage: test` |
| `image` | 作业运行所在的容器 | `node:24.24.0-alpine` |
| `image: entrypoint: [""]` | 取消镜像自带的启动命令 | Terraform 作业 |
| `tags` | 哪个 runner 可以接这个作业 | `deploy-runner` |
| `variables` | 交给作业的值 | `IMAGE_SHA_TAG` |
| `before_script` / `script` / `after_script` | 安装工具 / 做事 / 收尾清理（失败后也会运行） | `apk add` / `sh scripts/…` / `docker rm` |
| `rules`（作业上） | 只有条件成立时才加入这个作业 | `dev` 上的 `staging:bump` |
| `when: manual` | 作业等待一次点击 | `demo:lancer` |
| `when: never` | 明确地说“不” | deploy 的 `workflow` |
| `needs` | 这些作业一通过就开始，并接收它们的制品 | `deploy:staging` |
| `allow_failure` | 失败不会让流水线失败（或者只对某些退出码如此） | `e2e:staging`、`demo:lancer` |
| `timeout` | 超过这个时长就终止作业 | `prepare: 20m` |
| `artifacts: paths` | 作业结束后 GitLab 保留的文件 | `lancer.env`、`e2e-results/` |
| `artifacts: reports: dotenv` | `KEY=value` 形式的行变成后续作业的变量 | `tags.env` |
| `artifacts: reports: junit` | 显示在 **Tests** 标签页中的测试结果 | `e2e-results/junit.xml` |
| `resource_group` | 这个组同一时间只运行一个作业 | `staging`、`gateway`、`prod-demo` |
| `environment` | 记录一次部署，显示在 **Operate ▸ Environments** 中 | `staging`、`prod-demo` |
| `include` + `spec: inputs` | 粘贴一个模板文件并填好它的空白 | 带 `lab: demo` 的 `ci/labo.yml` |
| `.隐藏作业` + `extends` | 一个自己永远不会运行的可复用基础 | `.labo-demo` |
| `!reference [作业, 键]` | 复用另一个作业的某个键 | `!reference [.on-main, rules]` |

GitLab 提供给每个作业、本实验环境用到的变量：`CI_COMMIT_BRANCH`、`CI_COMMIT_TAG`、`CI_COMMIT_SHORT_SHA`、`CI_JOB_ID`、`CI_PIPELINE_SOURCE`、`CI_OPEN_MERGE_REQUESTS`、`CI_PROJECT_DIR`、`CI_REGISTRY`、`CI_REGISTRY_IMAGE`、`CI_REGISTRY_USER`、`CI_REGISTRY_PASSWORD`、`CI_API_V4_URL`。绝不要自己定义它们。

**在 GitLab 中哪里能看到每个关键字的效果：**

| 你想检查… | 📍 在哪里 |
| --- | --- |
| 流水线、它的各列和作业 | App Lab › *仓库* › Build › Pipelines |
| 边输入边检查 YAML 是否有效 | App Lab › *仓库* › Build › Pipeline editor |
| GitLab 真正运行的文件（已粘贴进 include 的内容） | App Lab › *仓库* › Build › Pipeline editor › Full configuration |
| runner 和它的标签 | Admin › CI/CD › Runners |
| 作业拿到的变量 | App Lab › deploy › Settings › CI/CD › Variables |
| 作业推送的镜像 | App Lab › *仓库* › Deploy › Container registry |
| junit 结果 | App Lab › deploy › Build › Pipelines › *#编号* › Tests |
| 环境和部署记录 | App Lab › deploy › Operate › Environments |
| 某个作业的制品 | 作业页面右侧的 **Job artifacts** |

启动实验环境、推送以及在终端中跟踪流水线的命令，都在[速查表](CHEATSHEET.zh.md)中。

---

## 第 10 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| 流水线显示 “yaml invalid”，而且没有作业 | 用了 Tab，或者缩进错误 | 用两个空格；在 **Build ▸ Pipeline editor** 中检查，它会边输入边校验 |
| 推送之后完全没有流水线 | 没有一条 `workflow` 规则匹配（例如一个不以 `v` 开头的标签） | 从上往下阅读 `workflow` 规则 |
| 报错说某个作业需要另一个不在流水线中的作业 | `needs` 指向了一个被 `rules` 从这条流水线中移除的作业 | 给这两个作业相同的 `rules`，就像 `.on-main` 那样 |
| 作业里什么工具都没装 | 每个作业都从一个全新的容器开始 | 在 `before_script` 中安装，或者选一个自带该工具的镜像 |
| 用 `export` 设置的值在 `after_script` 中是空的 | `after_script` 运行在一个新的 shell 中 | 把这个值放到 `variables:` 中 |
| Terraform 作业立刻结束，并打印一段奇怪的用法说明 | 运行的是镜像自带的启动命令，而不是脚本 | 加上 `entrypoint: [""]` |
| 密码出现在日志里 | 它被写在了文件里，或者被 `echo` 打印了出来 | 把它存到 **Settings ▸ CI/CD ▸ Variables** 中并设为 masked；绝不要 `echo` 它 |
| 预发布环境在运行“某个东西”，但没人知道是哪个版本 | 镜像名叫 `latest` | 像实验环境那样，用提交来命名镜像（`sha-…`） |

---

## 在真实项目中

真实的文件遵循同样的结构，只是每样东西都更多。front 和 back 的流水线增加了代码质量和安全扫描，以及在浏览器中运行的测试。deploy 仓库为每个客户实例写一个 `include`，网站地址类似 `https://<client>.example.com`。四个独立的 runner 取代了实验环境中唯一的那个，生产作业运行在一个只有 `main` 才能使用的受保护 runner 上。如果你能读懂实验环境的这四个文件，你就能读懂那些文件：关键字是一样的。
