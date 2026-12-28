# 知道你交付的是什么：固定、扫描、更新

[English](UPDATES.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

> **2026 年 12 月实际运行过的。** front 的流水线和机器人在一个临时的小 GitLab 上运行过：扫描在 Node 20 上是红色，在 Node 24.24.0
> 上是绿色，机器人打开了三个合并请求。12 月 28 日，back 和 front 的流水线在本实验环境自己的 GitLab 上、先在一个分支上、再在
> `dev` 上运行过：扫描都是绿色，在这之后预发布环境才得到新镜像。同一天，机器人也在那里运行过，
> 是从每周的定时计划里用 ▶ 启动的：七个合并请求。五个是绿色；back 的 PHP 8.6 在单元测试处变红；机器人自己的新版本没有流水线来试它。
> **还没有看到的：** 定时计划自己启动。

你的镜像里远不止你的代码：还有一个小小的 Linux、一门语言，以及它们的软件包。这些不是你写的，却是你交付的。本指南给实验环境
加上三个习惯：

| 习惯 | 它回答的问题 | 在实验环境的哪里 |
| --- | --- | --- |
| **固定** | 我到底是从什么构建的？ | `front` 和 `back` 的 `FROM` 行与 `image:` 行 |
| **扫描** | 我的镜像里有没有已经公开的漏洞？ | 作业 `image:scan`，两条流水线里都有 |
| **更新** | 有没有更新的版本？它和我的代码合得来吗？ | 项目 `updates`，每周一次 |

三者互相需要。只固定，版本会变旧。只扫描，你知道有漏洞，却没有修好它。只有机器人，它提议的改动就没有人检查。

---

## 第 1 步 — 固定：写出完整的版本

```dockerfile
FROM node:20-alpine         # 会变：“最新的 Node 20”，下个月就是另一个
FROM node:24.24.0-alpine    # 不变：就是这个版本
```

短标签是一张标贴，它的主人会把它移到新版本上。同一个提交，相隔一个月构建两次，可能得到两个不同的镜像。写完整版本，每次都从
同一个版本构建；而更换版本就成了一次提交：你可以阅读它、试用它、撤销它。

凡是用到这个版本的地方，都要写同一个。对 front 来说，是两个文件：

| 文件 | 行 |
| --- | --- |
| `repos/front/Dockerfile` | `FROM node:24.24.0-alpine` |
| `repos/front/.gitlab-ci.yml` | `image: node:24.24.0-alpine`，在 `lint` 和 `test:unit` 里 |

如果测试用一个版本，镜像用另一个版本，那么绿色的流水线就证明不了镜像的任何事。

**为什么是 Node 24。** Node 20 不再得到修复：它的最后一个版本是 `20.20.2`。以后在它里面发现漏洞，不会再有新的 `20` 来修。
Node 24 对测试有一处不同：`node --test` 后面要写文件，不能写文件夹。所以 `package.json` 里写的是
`node --test tests/*.test.js`。

**再进一步：摘要（digest）。** 标签，哪怕是完整的，仍然可以被镜像的主人移动。**摘要**不能：它是由内容计算出来的。

```yaml
name: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
```

Docker 使用的是摘要；标签是写给你看的。实验环境对扫描器和机器人都这样写：它们是别人的程序，却在你的流水线里运行。

> **速查 — 第 1 步**
> - 📌 **固定：** 三个数字，`24.24.0-alpine`，不是 `24-alpine`，更不是 `latest`
> - 🔁 **同一个版本：** `Dockerfile` 里和运行测试的作业里都一样
> - 🔒 **摘要：** 在流水线里运行的工具写 `名字:标签@sha256:…`

---

## 第 2 步 — 扫描：作业 `image:scan`

```yaml
stages: [quality, test, image, scan, staging]

image:scan:
  stage: scan
  image:
    name: aquasec/trivy:0.77.0@sha256:…
    entrypoint: [""]
  variables:
    TRIVY_USERNAME: $CI_REGISTRY_USER
    TRIVY_PASSWORD: $CI_REGISTRY_PASSWORD
    TRIVY_CACHE_DIR: /cache/trivy
    TRIVY_NO_PROGRESS: "true"
    TRIVY_TIMEOUT: 30m
  script:
    - trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "$CI_REGISTRY_IMAGE:sha-$CI_COMMIT_SHORT_SHA"
```

[Trivy](https://trivy.dev/) 列出镜像里的软件包，再和一份公开的已知漏洞清单比较。每个漏洞都有一个名字：`CVE-` 加两个数字。

- `entrypoint: [""]`：这个镜像平时会自己启动 Trivy。清空之后，GitLab 才能运行 `script`。
- `TRIVY_USERNAME`、`TRIVY_PASSWORD`：读取镜像仓库用的账号。GitLab 为每个作业生成这两个值。
- `--exit-code 1`：没有它，Trivy 只打印结果，作业仍然是绿色。
- `--severity CRITICAL`：只看最严重的漏洞。从这里开始；等它安静了，再加上 `HIGH`。
- `--ignore-unfixed`：只看已经有修复的漏洞。其他的，你今天什么也做不了。
- `TRIVY_CACHE_DIR`：漏洞清单放在哪里。runner 会把 `/cache` 文件夹从一个作业保留到下一个作业，所以只有第一次扫描要等下载。
  它为每个项目保留一个文件夹，受保护的分支又另有一个：每一个都有自己的第一次扫描和自己的清单。一份清单大约 2 GB：用 GitLab
  自己的 `cache:` 就太大了，它会在每个作业里压缩一次、解压一次。在本实验环境的那次运行中，网络较慢，每个项目的第一次下载用了大约九分钟，扫描本身只要几秒。
- `TRIVY_TIMEOUT`：Trivy 默认 5 分钟后就放弃，下载时间也算在内。网络慢的时候，作业会变红，却没有发现任何漏洞。

### 闸门：`needs`

```yaml
staging:bump:
  needs: ["image:scan"]
```

扫描到底有没有保护作用，就看这一行。它以前写的是 `image:build`。`needs` 让作业不必等它那一列就开始：用原来的写法，扫描还在
运行，甚至已经失败时，staging 就已经收到镜像了。

### 红色的扫描挡住什么，不挡住什么

| 扫描变红之后 | |
| --- | --- |
| 镜像 | 已经在镜像仓库里：`image:build` 在扫描之前就推送了它 |
| staging | 不动：保留现有的版本 |
| 生产环境 | 也不动：它只接收由人选定的版本 |

### 变红了怎么办

1. 阅读报告：哪个软件包，你现在的版本，修复它的版本。
2. 多数时候，这个软件包属于基础镜像。换一个更新的基础镜像，`Dockerfile` **和**各个作业里都要改。
3. 推送。测试告诉你代码能不能接受它，扫描告诉你漏洞是否消失了。

如果必须在修好之前交付，在仓库根目录放一个 `.trivyignore` 文件，可以让某一个漏洞在你选定的日期之前不再报警：

```text
# 原因，以及由谁决定
CVE-0000-0000 exp:2027-01-31
```

### 两个真实的结果

| 镜像 | 扫描日期 | 作业 | 它说了什么 |
| --- | --- | --- | --- |
| 基于 `node:20.20.2-alpine` 的 front | 2026 年 12 月 26 日 | 🔴 红色 | `Total: 2 (CRITICAL: 2)`：`tar` 6.2.1，在 7.5.19 中修复；`cross-spawn` 7.0.3，在 7.1.0 中修复。两个都在 `npm` 里面，也就是在基础镜像里 |
| 基于 `php:8.3.38-cli-alpine` 的 back | 2026 年 12 月 28 日 | 🟢 绿色 | 41 个软件包，没有严重的漏洞。有 12 个较轻的，其中 3 个是 `HIGH`，全部在基础镜像里 |

**绿色不等于“安全”。** 它的意思是：*今天*，没有*已知的*、*严重的*、并且*已有修复的*漏洞。清单每天都在变长，所以一个没有
改动过的镜像，可能周一是绿色，周五就变红。

**扫描器看不到 PHP 和 Node 本身。** 它读的是软件包清单：Alpine 的，以及 `npm` 的。在这两个镜像里，`php` 和 `node` 这两个程序
不在任何一份清单中。如果漏洞在 PHP 自己身上，扫描仍然是绿色。对它们起作用的，是固定版本和第 3 步的机器人；而
[PHP](https://www.php.net/) 和 [Node](https://nodejs.org/en/blog/vulnerability) 的消息会告诉你什么时候要赶快更新。

> **速查 — 第 2 步**
> - 🔎 **作业：** 在 `image` 之后、`staging` 之前；红色 = 有一个严重且已有修复的漏洞
> - 🚦 **闸门：** `staging:bump` 需要的是 `image:scan`，不是 `image:build`
> - 🩹 **修复：** 几乎总是换一个更新的基础镜像
> - 🙈 **看不到的：** PHP 和 Node 本身；要关注它们的新版本

---

## 第 3 步 — 更新：项目 `updates`

[Renovate](https://docs.renovatebot.com/) 读取文件里的版本，向镜像仓库查询有没有更新的，并为每个新版本打开一个合并请求。它有
自己的小项目 `App Lab › updates`：一个作业，没有代码。

| 文件 | 内容 |
| --- | --- |
| `repos/updates/.gitlab-ci.yml` | 由定时计划或手动运行 Renovate，处理这三个仓库 |
| 三个仓库各自的 `renovate.json` | 在这个仓库里读哪些文件，向哪个分支提议 |

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:recommended"],
  "baseBranchPatterns": ["dev"],
  "enabledManagers": ["dockerfile", "gitlabci"],
  "minimumReleaseAge": "3 days",
  "prHourlyLimit": 0
}
```

- `baseBranchPatterns`：向 `dev` 提议，也就是 staging 的分支。生产环境仍然是另外一个决定。
- `enabledManagers`：只读 `Dockerfile` 和 `.gitlab-ci.yml`。
- `minimumReleaseAge`：新版本先放三天。有问题的或被盗发的版本，往往在头几天就会被发现并撤回。
- `prHourlyLimit`：默认每小时最多打开两个合并请求。`0` 取消这个限制：每周运行一次，你希望一次看到全部。

Renovate 从仓库的**默认**分支 `main` 读取 `renovate.json`。只存在于 `dev` 上的文件，它看不到。

### 只需做一次的设置

机器人需要一把自己的钥匙。**由你来创建它**，不是由脚本；它绝不能写进文件，也不能发到聊天里。

1. 📍 **App Lab › Settings › Access tokens › Add new token。** 名字 `updates`，角色 **Developer**，范围 **api**，并设一个
   到期日。复制它：GitLab 只显示一次。Developer 角色可以打开合并请求，但不能推送到 `main`。
2. 📍 **App Lab › updates › Settings › CI/CD › Variables › Add variable。** 键名 `RENOVATE_TOKEN`，值就是这个令牌。在
   **Visibility** 里选 **Masked and hidden**，并勾选 **Protect variable**。
3. 📍 **App Lab › updates › Build › Pipeline schedules › New schedule。** 每周一 6:00，即 `0 6 * * 1`，在 `main` 上。
4. 马上试一次：在定时计划那一行按 ▶。

**作业是绿色，不等于已经打开了合并请求。** Docker Hub 没有回应时，机器人读不到版本的发布日期，就什么也不提议，而它的作业仍然
以绿色结束。要看合并请求，不要只看颜色。

到了计划的时间，实验环境的电脑必须开着，GitLab 和 runner 也要已经启动。

### 阅读一个提议

合并请求写明哪个版本离开、哪个版本进来、在哪些文件里。它的分支和其他分支一样，有自己的流水线：检查、镜像、扫描。里面没有
`staging:bump`：那个作业只在 `dev` 上运行。所以绿色的流水线不能说明 `alpine` 镜像没问题，因为只有那个作业用它：合并之后，
请看 `dev` 上的 `staging:bump`。`updates` 里机器人自己的镜像也没有被试过：合并之后，用 ▶ 启动一次定时计划。

| 流水线 | 你要做的 |
| --- | --- |
| 🟢 绿色 | 阅读改动，然后合并到 `dev`：staging 就会收到它 |
| 🔴 红色 | 什么也没有坏：`dev` 没有动。阅读红色的作业，在那个分支上修改代码，或者关闭请求 |

关闭的请求，不会为同一个版本再次打开。

**它看不到的。** 写在 `script` 里面的镜像，例如 back 的 `image:build` 里的 `mysql:8.4.13`；还有实验环境的 `compose.yml` 里的
镜像，因为它不在这些仓库里。这些要手动更新。

> **速查 — 第 3 步**
> - 🤖 **机器人提议，测试评判，你来决定**
> - 🔑 **它的钥匙：** 一个群组令牌，角色 Developer，范围 `api`，放在 masked 且 protected 的变量里
> - 📅 **时间：** Build › Pipeline schedules；手动运行按 ▶

---

## 第 4 步 — 在 GitHub 上也一样

扫描是同一个作业，换一种写法。更新不需要项目：GitHub 有自己的机器人 Dependabot。

`.github/workflows/front.yml`，镜像和 staging 之间的一个作业：

```yaml
  image-scan:
    needs: image-build
    runs-on: ubuntu-latest
    permissions:
      packages: read
    container:
      image: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
    env:
      TRIVY_USERNAME: ${{ github.actor }}
      TRIVY_PASSWORD: ${{ secrets.GITHUB_TOKEN }}
    steps:
      - run: |      # 用 sh，不用 bash：扫描器的镜像里没有 bash
          name="$(echo "$GITHUB_REPOSITORY" | tr 'A-Z' 'a-z')"
          tag="sha-$(echo "$GITHUB_SHA" | cut -c1-8)"
          trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "ghcr.io/$name:$tag"
```

`.github/dependabot.yml`：

```yaml
version: 2
updates:
  - package-ecosystem: docker
    directory: /
    schedule:
      interval: weekly
```

---

## 第 5 步 — 自己试试

1. **看看你交付了什么。** `docker history node:24.24.0-alpine`：哪一行最重？
2. **故意把闸门打开。** 在一个分支上，把 `staging:bump` 改回 `needs: ["image:build"]`。现在哪个作业可以在扫描结束之前开始？
   不要合并它。
3. **让机器人干活。** 在 `dev` 上，把 front 的 `Dockerfile` 和两个作业里的版本改成最新版本的前一个。在定时计划上按 ▶。
   合并请求改了哪些文件？

## 在真实项目中

团队往往每天夜里还会扫描已经在生产环境里的镜像：镜像没有变，但清单会变。他们会加上 `HIGH`，保存每个镜像的内容清单
（**SBOM**），并在测试足够可靠之后，让机器人自动合并最小的更新。
