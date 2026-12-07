# 教程：使用本仓库的 Claude Code 代理和命令

[English](CLAUDE_AGENTS_TUTORIAL.md) · **中文**

本仓库在 `.claude/` 文件夹中为 Claude Code 准备了五个现成的助手，每个都有英文版和中文版（见 1.1 节）。本教程说明它们是什么、怎么调用，以及会得到什么结果。即使你从没用过代理（agent）或斜杠命令，也能看懂。

**怎么读这份教程。** 流程图展示每个要点（黄色：由你做的事，蓝色：代理，绿色：文件或结果，灰色：Claude 或工具，红色：会编辑文件的助手）。**📍** 行说明在哪里输入、文件在哪里。每一节都以一个**速查**框结束，[第 9 节](#9-一页速查表)把它们汇总在一页上。

## 1. 先认识两个词

| 词 | 是什么 | 放在哪里 |
| --- | --- | --- |
| **代理（Agent）** | 一位专家，有自己的指令和一套受限的工具。Claude 把一项工作交给它，它独立完成后带着报告回来。 | `.claude/agents/<name>.md` |
| **命令（Command）** | 你输入的快捷方式，以 `/` 开头。这里的每个命令只做一件事：读取你的参数，然后启动对应的代理。 | `.claude/commands/<name>.md` |

所以命令是按钮，代理是按钮背后干活的人。

| 你输入 | 干活的代理 | 做什么 | 会改文件吗？ |
| --- | --- | --- | --- |
| `/security-audit` | `security-auditor` | 在 `server.js`、`lib/render.js`、Dockerfile 和流水线中查找安全问题 | 不会，只读 |
| `/urs-tracker` | `urs-tracker` | 把已完成的开发（front、back 和 deploy 三个仓库）与一份需求清单（CSV）进行对比 | 不会，只读 |
| `/design-extract` | `design-extractor` | 读取页面的外观（`lib/render.js` 中的 CSS 和结构），写出一段提示词，粘贴给 Claude 就能得到风格一致的设计 | 只写一个提示词文件 |
| `/e2e-test` | `e2e-test-writer` | 为某个页面编写端到端测试：真实的服务器加一个假的后端 | 会：测试文件，有时还会在 `lib/render.js` 里加一个 `id` |
| `/devops-cicd` | `devops-cicd` | 协助处理 GitLab 流水线和镜像，并解释每一个选择 | 会：`.gitlab-ci.yml`、`Dockerfile`、`scripts/`、`README.md` |

![五个助手：你输入什么、谁来干活、会改什么](docs/diagrams/agents-01-five-helpers.zh.svg)

> **速查 — 两个词**
> - 🧩 **命令** = `.claude/commands/<name>.md`，你输入的按钮 · **代理** = `.claude/agents/<name>.md`，按钮背后干活的人
> - 🟢 **什么都不改：** `/security-audit`、`/urs-tracker` · 🔴 **会编辑文件：** `/e2e-test`、`/devops-cicd`
> - ✅ **记住：** 在任何命令后面加上 `-zh` 就是中文版

### 1.1 中文版

每个命令和每个代理都有一个中文版，名字后面加 `-zh`。中文版做的事情完全一样，参数也一样，只是指令是中文写的，报告也用中文给你。

| 英文版命令 | 中文版命令 | 中文版代理 |
| --- | --- | --- |
| `/security-audit` | `/security-audit-zh` | `security-auditor-zh` |
| `/urs-tracker` | `/urs-tracker-zh` | `urs-tracker-zh` |
| `/design-extract` | `/design-extract-zh` | `design-extractor-zh` |
| `/e2e-test` | `/e2e-test-zh` | `e2e-test-writer-zh` |
| `/devops-cicd` | `/devops-cicd-zh` | `devops-cicd-zh` |

有几处不会变成中文：

- 代码、文件路径、变量名、`id` 和 `data-*` 属性保持原样。
- `/e2e-test-zh` 写出的测试，标题用英文，和 `tests/` 中已有的测试保持一致。
- `/security-audit-zh` 的报告是中文的；如果你要把它保存成 `SECURITY_AUDIT.md`，就保存中文版本，或者改用英文版命令。
- `/devops-cicd-zh` 修改 `README.md` 时，沿用该文件原来的语言（英文）。

下面各节以英文版的名字为例。换成中文版时，只要在命令后面加上 `-zh`，参数不变，例如 `/security-audit-zh uploads`。

## 2. 开始之前

1. **在本文件夹（`repos/front`）中打开 Claude Code。** Claude 只能看到它被打开的那个项目的 `.claude/` 文件夹。
2. **确认命令已经就位。** 在消息框中输入 `/`：上面五个名字和它们的 `-zh` 版本应该出现在列表里。在终端版本中，`/agents` 还会列出这十个代理。
3. 如果你要使用 `/e2e-test` 或 `/devops-cicd`（或它们的 `-zh` 版本），**请先提交你的工作**。它们会修改文件，干净的 git 状态能让你轻松看清并撤销它们所做的改动（`git diff`、`git restore`）。

关于这份代码，有两点需要知道：

- `.claude/` 文件夹已经提交到仓库里，所以克隆这个仓库的同事也能拿到这些助手（英文版和中文版都有）。
- 这些定义是为本演示仓库编写的：一个没有任何依赖的小型 Node 服务器（`server.js`、`lib/render.js`、`tests/`）。当问题超出前端时，`/urs-tracker` 和 `/devops-cicd` 还会阅读旁边的两个仓库 `../back` 和 `../deploy`。`.claude/CLAUDE.md` 为每个会话提供本仓库的简短指南。

> **速查 — 开始之前**
> - 📍 **打开：** 在 `repos/front` 中打开 Claude Code › 消息框 › 输入 `/`（终端版本中，`/agents` 会列出代理）
> - ⌨️ **使用会编辑文件的助手之前：** `git status` 显示没有需要提交的内容
> - ✅ **记住：** 新增或修改了定义，需要开始一个新会话

## 3. 调用代理的两种方式

**用它的命令。** 输入命令，然后在同一行写上参数：

```
/security-audit auth
```

**用一句普通的话。** 说出代理的名字和你想要什么：

```
Use the security-auditor agent to check how file uploads are handled.
```

当你的请求正好符合命令的参数时，用命令：它更短，而且每次都以同样的方式传递参数。当你要说明的内容超出参数所能表达的范围时，用一句话。

无论哪种方式，发生的事情都一样：

1. Claude 启动代理，并把你的请求交给它。
2. 代理独立工作。你看不到每一步，只能看到它正在运行。
3. 代理返回一份报告。Claude 为你做总结。
4. 如果有东西可以修改或保存，Claude 会**先问你**。不会有任何改动在你不知情的情况下被应用。

![从你输入的内容到报告，以及由谁决定](docs/diagrams/agents-02-call-flow.zh.svg)

> **速查 — 调用代理**
> - ⌨️ **命令：** `/security-audit uploads` · **一句话：** `Use the security-auditor agent to …`
> - 🔁 **接着：** 代理独立工作 → 一份报告 → Claude 做总结 → 任何改动之前 Claude 都会先问你
> - ✅ **记住：** 每一处改动都由你批准

## 4. 五个助手，逐个介绍

### `/security-audit` — 查找安全问题

```
/security-audit [area]
```

| 参数 | 含义 | 如果省略 |
| --- | --- | --- |
| `area` | 要检查的部分，例如 `uploads`、`downloads`、`redirects`、`headers`、`pipeline` | 审计整个仓库 |

示例：

```
/security-audit
/security-audit uploads
```

**你会得到什么。** 一份问题清单，每一项都带有严重程度（🔴 严重、🟠 中等、🟡 轻微）、确切的文件和行号、可能被如何利用，以及修复方法。报告最后有一节更宏观的建议，用于那些正确答案是更换某种做法、而不是改一行代码的情况。它知道实验环境有意保留的限制（没有登录，所以任何人都能上传），只会把它们作为建议说一次，而不是列出一堆问题。

**它会改什么。** 什么都不改。这个代理不能编辑文件，所以它是最适合第一次尝试的那个。

**需要知道。** 报告是英文的；`/security-audit-zh` 给出中文报告。对上传的真正检查（类型、大小）在后端（`../back`）：代理可以读它来确认某一点，但它报告的问题针对的是本仓库。

> **速查 — `/security-audit`**
> - ⌨️ `/security-audit` · `/security-audit uploads` · 中文版：`/security-audit-zh`
> - 📍 **读取：** `server.js`、`lib/render.js`、`Dockerfile`、`.gitlab-ci.yml` · **写入：** 无
> - 🔎 **怎么读：** 先看 🔴 的发现，并打开每个 `file:line`

### `/urs-tracker` — 对照需求衡量进度

“URS” 的意思是 *User Requirement Specifications*（用户需求规格）：应用必须做到的事情的清单。

```
/urs-tracker <csv_path> [since] [until] [scope]
```

| 参数 | 含义 | 如果省略 |
| --- | --- | --- |
| `csv_path` | 列出需求的 CSV 文件的路径。**必填。** | Claude 会向你询问 |
| `since` | 统计周期的开始日期，例如 `2026-06-12` | 7 天前 |
| `until` | 统计周期的结束日期 | 今天 |
| `scope` | 把检查限定在某个主题，例如 `documents` | 全部 |

示例：

```
/urs-tracker scratchpad/urs.csv 2026-06-12 2026-06-19
```

**你会得到什么。** 先是这段时间内完成工作的回顾（来自 git），然后每条需求一行，带有状态（✅ 已完成、🟡 部分完成、⛔ 未完成、❔ 不明确）、证据（某次提交、某个文件和行号、某条路由）以及需要注意的地方。最后是一个百分比和一份关注点清单。关于存储文件或部署的需求会在 `../back` 或 `../deploy` 中判断，证据会写明是哪个仓库。

**它会改什么。** 什么都不改。

**需要知道。**

- 把 CSV 放在**仓库内部**（例如 `scratchpad/` 中），并给出这个路径：这是最简单的做法。Claude 能读取的任何路径也都可以。
- 报告是英文的；`/urs-tracker-zh` 直接用中文书写。
- 某条需求被标为 ✅，意思是代理找到了对应的代码，并不表示有人手工测试过。

> **速查 — `/urs-tracker`**
> - ⌨️ `/urs-tracker scratchpad/urs.csv 2026-06-12 2026-06-19` · 中文版：`/urs-tracker-zh`
> - 📍 **读取：** CSV，以及 `.`、`../back`、`../deploy` 的 git 历史和代码 · **写入：** 无
> - 🔎 **怎么读：** 先看 ⛔ 和 🟡；✅ 表示找到了代码，不表示有人测试过

### `/design-extract` — 把真实的设计变成提示词

```
/design-extract [target] [output_path] [scope]
```

| 参数 | 含义 | 如果省略 |
| --- | --- | --- |
| `target` | 你之后想让 Claude 设计的东西，例如 `"user list page"` | 一段可重复使用的通用提示词 |
| `output_path` | 提示词写到哪里 | `scratchpad/claude-design-prompt.md` |
| `scope` | 限定提取范围：`pages`、`forms`、`tables`、`messages` | 全部 |

示例：

```
/design-extract "user list page" scratchpad/users-prompt.md tables
```

**你会得到什么。** 一个 Markdown 文件，里面是一段完整的提示词：页面宽度、字体、CSS 定义的少数几种颜色、表单、表格和提示信息的构成方式，以及提示信息的措辞。当你请 Claude 做原型图时把它粘贴进去，结果就会遵循应用的真实外观。代理还会在 “Assumptions / to confirm”（假设 / 待确认）一节中列出它在代码里没有找到的内容。

**它会改什么。** 只有输出文件。它从不编辑应用代码。

**需要知道。** 这个代理被禁止猜测：提示词里的每个值都来自它读过的某一行。这个演示几乎没有设计（一个 `<style>` 块，加上浏览器默认的按钮和输入框），所以提示词会很短，并且会如实说明这一点：这是诚实的结果，不是失败。`/design-extract-zh` 写出的提示词是中文的，这一节在里面叫 “假设 / 待确认”。

> **速查 — `/design-extract`**
> - ⌨️ `/design-extract "user list page" scratchpad/users-prompt.md tables` · 中文版：`/design-extract-zh`
> - 📍 **读取：** `lib/render.js` · **写入：** 一个提示词文件（默认 `scratchpad/claude-design-prompt.md`）
> - 🔎 **怎么读：** 使用提示词之前，先读 “假设 / 待确认” 一节

### `/e2e-test` — 为页面编写端到端测试

上传测试在本机的 HTTP 端口上启动**真实的前端**（`server.js`）和一个**模拟后端**。测试向前端提交表单，检查 `303` 响应及其 `Location` 响应头，然后核对模拟后端记录的 multipart 请求。

![上传表单由前端转发给模拟后端，测试检查重定向和后端记录的请求](docs/diagrams/agents-03-e2e-fake-back.zh.svg)

```
/e2e-test <target> [scope]
```

| 参数 | 含义 | 如果省略 |
| --- | --- | --- |
| `target` | 要测试的页面或路由，例如 `/documents` 或 `/documents/:id/edit`。**必填。** | Claude 会向你询问 |
| `scope` | `list`、`create`、`modify`、`delete`、`download`、`errors`，或用逗号分隔的多个 | 页面的所有流程 |

示例：

```
/e2e-test /documents
/e2e-test /documents delete,download
```

**你会得到什么。** 写在 `tests/<page>.test.js` 中的测试，基于 `tests/documents.test.js` 里的辅助函数（`startFakeBack`、`withFront`、`form`），以及一份报告：创建了哪些文件、每个测试覆盖了什么、哪些没有测试及原因，还有 `npm test` 的结果。

**它会改什么。** 它会新增测试文件。它也可能在 `lib/render.js` 中加一个稳定的 `id` 或 `data-*` 属性，因为测试必须通过稳定的标记来定位元素，绝不能靠文字或 CSS。它从不改变服务器的行为。

**需要知道。**

- 代理最后总会运行 `npm test`：这些测试大约一秒就能跑完，不需要启动任何东西。
- 针对已部署的预发布环境（真实的后端、数据库和存储桶）的检查在 `../deploy/scripts/staging-e2e.sh` 中。代理会为它提出要加的几行，但不会修改那个仓库。
- 提交之前先读一读新写的测试。一个因为错误的原因而通过的测试，比没有测试更糟。

> **速查 — `/e2e-test`**
> - ⌨️ `/e2e-test /documents` · `/e2e-test /documents delete,download` · 中文版：`/e2e-test-zh`
> - 📍 **写入：** `tests/<page>.test.js`，可能在 `lib/render.js` 中加一个 `id` · **运行：** `npm test`
> - 🔎 **怎么读：** 提交之前先读新写的测试

### `/devops-cicd` — 流水线和 Docker，附带讲解

```
/devops-cicd [task]
```

| 参数 | 含义 | 如果省略 |
| --- | --- | --- |
| `task` | 你想要什么，用自己的话说 | 代理会审查流水线和 Docker 文件，并提出下一步建议 |

示例：

```
/devops-cicd
/devops-cicd audit the .gitlab-ci.yml
/devops-cicd which values should be CI/CD variables
```

**你会得到什么。** 一份写给初学者的讲解：对每一处改动，都说明原因，以及它引入的每个流水线关键字的含义。当它编辑文件时，会解释这次改动的差异。

**它会改什么。** 它可能编辑 `.gitlab-ci.yml`、`Dockerfile`、`scripts/` 和 `README.md`。它了解整条交付链（本仓库构建镜像；deploy 仓库把镜像部署到预发布环境和各个实验室），对 deploy 仓库只提出修改建议，不会动手修改。

**它绝不会做的事。**

- 它绝不会推送代码、绝不会部署，也绝不会启动流水线作业。它只做准备；推送由人来完成。
- 它绝不会把密钥写进受版本控制的文件。密码和令牌应该放在 GitLab ▸ Settings ▸ CI/CD ▸ Variables 中。

**需要知道。** 一次只提一件事。这个代理被要求一次只改一个阶段，这样流水线出问题时很容易追溯到是哪一处改动。

> **速查 — `/devops-cicd`**
> - ⌨️ `/devops-cicd` · `/devops-cicd audit the .gitlab-ci.yml` · 中文版：`/devops-cicd-zh`
> - 📍 **写入：** `.gitlab-ci.yml`、`Dockerfile`、`scripts/`、`README.md` · **绝不：** 推送、部署、写入密钥
> - 🔐 **密钥放在：** GitLab 中的 📍 App Lab › front › Settings › CI/CD › Variables

## 5. 第一次使用，一步一步来

整个过程大约十五分钟，不会改动仓库里的任何东西。

1. 在 `repos/front` 中打开 Claude Code，输入：
   ```
   /security-audit
   ```
2. 等待报告。完整地读一条发现：打开它给出的文件和行号，确认问题确实存在。
3. Claude 会问你是否要应用某个修复或保存报告。这一次回答**不**。
4. 用普通的话追问，例如：`Explain finding F2 as if I had never heard of XSS.`
5. 现在试一个不带命令的问题：
   ```
   Use the devops-cicd agent to explain what each job of .gitlab-ci.yml does. Do not change any file.
   ```

到这里，你已经用过了调用代理的两种方式，也看到了每一处改动都由你来决定。

![安全的一次使用：每一处改动都由你掌控](docs/diagrams/agents-04-safe-session.zh.svg)

## 6. 好习惯

- **核对证据。** 每条发现都应该指向一个文件和一行。打开它看看。代理可能出错，也可能行号对了、结论却错了。
- **说清楚什么不能发生。** “Do not change any file”（不要改任何文件）或 “only look at `lib/`”（只看 `lib/`）都是有效的指令，会被遵守。
- **一次调用只做一件事。** 范围窄的请求得到精确的回答；“全部检查一遍并修好” 得到的是含糊的回答。
- **提交前先审查。** 任何会编辑文件的代理运行之后，都执行一次 `git diff`。
- **绝不要把密钥**（密码、令牌、私钥）粘贴到请求里。
- **成本。** 所有代理（包括 `-zh` 版本）都设置为能力最强的模型（`model: opus`），它也是最贵的。对一个大型代码库做完整审计并不便宜；能指定范围时就指定。

## 7. 出问题时

| 你看到的现象 | 可能的原因 | 怎么办 |
| --- | --- | --- |
| 命令不在 `/` 列表里 | Claude Code 是在别的文件夹中打开的，或者会话在 `.claude/` 出现之前就已启动 | 在 `repos/front` 中打开它，并开始一个新会话 |
| 代理提到本仓库没有的文件 | 会话在代理更新之前就已启动，或者打开的是另一个项目的副本 | 在 `repos/front` 中开始一个新会话 |
| `/urs-tracker` 读不到 CSV | 路径错误，或者 Claude 不被允许读取该文件 | 把文件复制到仓库里，并给出那个路径 |
| `/e2e-test` 之后 `npm test` 失败 | 某个新测试写错了，或者它发现了一个真实的 bug | 阅读失败的测试和代理的报告；让它修改测试，而不是修改服务器，除非 bug 是真实的 |
| 报告不是你想要的语言 | 英文版代理用英文回答，`-zh` 版本用中文回答 | 改用另一个命令，或者在请求中加上 “answer in …” |
| 中文版和英文版的行为不一样 | 有人只改了其中一个文件 | 对比两个文件，把改动补到另一个里（见第 8 节） |
| 代理做的比你想要的多 | 请求太宽泛 | 用 `git restore` 撤销，然后用范围更窄的请求再试一次 |

## 8. 阅读和修改定义

两种文件都是普通的 Markdown，所以你可以确切地读到代理被要求做什么。

![定义放在哪里，以及命令怎样找到它的代理](docs/diagrams/agents-05-definitions.zh.svg)

**代理文件**以一段头部开始，后面是指令：

```markdown
---
name: security-auditor
description: Claude 应该在什么时候使用这个代理。Claude 靠这一行来判断。
tools: Read, Grep, Glob, Bash
model: opus
---

# ROLE
You are a …
```

- `tools` 是代理可以使用的工具列表。`security-auditor` 和 `urs-tracker` 没有 `Edit` 和 `Write`，它们的指令也禁止修改文件。不过它们有 `Bash`（用来运行 `git log`、`grep` 之类的命令），理论上可以写文件，所以 “只读” 既依靠工具列表，也依靠指令。
- `description` 很重要：Claude 就是靠它自行判断某个请求是否该交给这个代理。

**命令文件**是一条事先写好的消息：

```markdown
---
description: 显示在命令列表中的一行说明
argument-hint: "[area]"
---

Launch the **security-auditor** agent …
Scope: `$ARGUMENTS`
```

`$ARGUMENTS` 会被替换成你在命令后面输入的内容。

**中文版是英文版的翻译，两者不会自动同步。** 修改某个代理或命令时，记得把同样的改动也写进它的另一个版本（例如改了 `agents/security-auditor.md`，就同时改 `agents/security-auditor-zh.md`）。中文版命令必须启动中文版代理：命令文件里写的是 `subagent_type: "security-auditor-zh"`，代理文件头部写的是 `name: security-auditor-zh`，两者要一致。

要添加你自己的，复制一个现有文件，重命名，然后编辑。开始一个新会话，让 Claude 加载它。第一个练习最好是一个完全不涉及代理的命令，例如 `.claude/commands/explain.md`：

```markdown
---
description: 向新人解释一个文件
argument-hint: "<file path>"
---

Read `$ARGUMENTS` and explain, for someone new to the project: what the file is for, what calls it, and the one
thing to be careful with when changing it. Do not change any file.
```

然后输入 `/explain server.js`。

> **速查 — 定义文件**
> - 📍 **文件：** `.claude/agents/<name>.md`、`.claude/commands/<name>.md`、`.claude/CLAUDE.md`
> - 🔗 **连接：** 命令的 `subagent_type` 就是代理的 `name`
> - ✅ **记住：** 改完之后开始一个新会话；同时修改 `-zh` 版本

## 9. 一页速查表

📍 **在哪里：** 在 `repos/front` 中打开 Claude Code 的消息框。在任何命令后面加上 `-zh` 就是中文版。

| 命令 | 参数 | 示例 | 读取 | 会改 |
| --- | --- | --- | --- | --- |
| `/security-audit` | `[area]` | `/security-audit uploads` | `server.js`、`lib/render.js`、`Dockerfile`、流水线 | 什么都不改 |
| `/urs-tracker` | `<csv_path> [since] [until] [scope]` | `/urs-tracker scratchpad/urs.csv 2026-06-12` | CSV，front、back、deploy 的 git 和代码 | 什么都不改 |
| `/design-extract` | `[target] [output_path] [scope]` | `/design-extract "user list page"` | `lib/render.js` | 一个提示词文件 |
| `/e2e-test` | `<target> [scope]` | `/e2e-test /documents delete` | 页面、`tests/documents.test.js` | 测试文件，可能加一个 `id` |
| `/devops-cicd` | `[task]` | `/devops-cicd audit the .gitlab-ci.yml` | 流水线、`Dockerfile`、`scripts/`、`../deploy` | 流水线相关文件、`README.md` |

| 我想… | 这样做 |
| --- | --- |
| 看到所有命令 | 在消息框中输入 `/` |
| 不用命令调用代理 | `Use the <agent> agent to …` |
| 禁止任何改动 | 在请求中加上 “Do not change any file.” |
| 看代理改了什么 | `git diff` |
| 撤销改动 | `git restore <文件>` |
| 加载新增或修改过的定义 | 开始一个新会话 |
| 换一种语言的报告 | 使用带或不带 `-zh` 的命令 |
