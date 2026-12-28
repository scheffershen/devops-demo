# front 仓库：导览

[English](FRONT.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

`repos/front`（项目 `app-lab/front`）是实验环境的**网站**：你在 https://staging.localhost 和 https://demo.localhost 打开的那些页面。它是一个很小的 **Node 24** 服务器，没有框架，也不需要安装任何软件包：两个代码文件，大约 300 行，再加上它们的测试。它自己不保存任何数据：它显示的一切，都是向 back 要来的。本指南是这个仓库的地图：每个文件做什么，一个页面和一个表单是怎么走的，为什么这个网站能避开常见的错误，如何测试，以及一次修改如何到达预发布环境。你不需要任何 JavaScript 基础。

| 文件或文件夹 | 存放什么 |
| --- | --- |
| `server.js` | 服务器：每条路由、对 back 的调用、表单、下载 |
| `lib/render.js` | 每一个 HTML 页面，写成返回文本的函数 |
| `tests/render.test.js`、`tests/documents.test.js` | 测试：单独测试页面，以及让真实的服务器对接一个假的 back |
| `package.json` | 命令：`npm start`、`npm test`、`npm run lint`。没有依赖 |
| `Dockerfile` | 镜像 |
| `.gitlab-ci.yml`、`scripts/staging-bump.sh` | 流水线（[流水线指南](GITLAB-CI.zh.md)第 3 步）以及它通往 deploy 仓库的桥 |
| `.claude/`、`CLAUDE_AGENTS_TUTORIAL.md`、`docs/diagrams/` | 给 Claude Code 用的助手，以及它们自己的教程（第 10 步） |
| `README.md`、`README-zh.md` | 一页纸的总结：路由、设置、检查、Claude Code 助手 |

![front 在哪里](../diagrams/front-01-where.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你或浏览器，蓝色：front 和 back，灰色：网关，绿色：数据，红色：失败）。截图展示 front 生成的页面：上方有一行 **📍 地址**，图片的深色横条里画着同样的地址，带编号的红框标出要点击的地方。每一步都以一个**速查**框结束；第 13 步和第 14 步汇总全部内容。每条命令都不需要安装 Node：由一个容器来运行。

---

## 第 1 步 — front 做什么

浏览器询问网关，网关把请求交给 3000 端口上的 front，front 生成一个 HTML 页面。每当页面需要数据时，front 就通过这组容器的私有网络，在地址 `API_BASE`（在预发布环境和实验室中是 `http://back/api/v1/`）询问 back。浏览器永远访问不到 back。

| 路由 | front 做什么 |
| --- | --- |
| `GET /` | 首页：环境、两个版本号、数据库。每次浏览都会记录一次访问（向 back 发送 `POST visits`） |
| `GET /health` | `{"status":"ok","version":"sha-…"}`：front 在响应。供 Docker 健康检查使用 |
| `GET /versions` | `{"front":…,"back":…,"database":…,"environment":…}`。部署作业读取它，检查上线的是正确的那一对 |
| `GET /documents` | 文档列表和上传表单 |
| `POST /documents` | 把上传表单交给 back，然后重定向 |
| `GET /documents/<id>/edit` | 修改一个文档的表单 |
| `POST /documents/<id>` | 把修改交给 back，然后重定向 |
| `POST /documents/<id>/delete` | 请 back 删除，然后重定向 |
| `GET /documents/<id>/file` | 把 back 的下载转交给浏览器 |

删除用的是 `POST`，而不是 `DELETE`：HTML 表单只能发送 `GET` 或 `POST`。front 再把它变成发给 back 的 `DELETE`。

预发布环境的首页（`GET /`）：front 的版本、back 的版本和数据库，每一项都是向 back 询问得来的。

📍 **https://staging.localhost**

![预发布环境的首页，由 front 生成](../img/21-staging-site.png)

> **速查 — 第 1 步**
> - 🖥️ **front**：页面和表单；自己不保存数据
> - 🔌 **back**：在私有网络上通过 `API_BASE` 访问；浏览器从不访问它
> - ✅ **记住**：每次发布之后，部署检查的就是 `/versions`

---

## 第 2 步 — 地图

```
repos/front/
├── server.js                 服务器：路由、对 back 的调用、表单、下载
├── lib/render.js             HTML 页面
├── tests/
│   ├── render.test.js        单独测试页面（5 个测试）
│   └── documents.test.js     先测试页面，再让真实的服务器对接假的 back（18 个测试）
├── package.json              npm start · npm test · npm run lint
├── Dockerfile
├── .gitlab-ci.yml
├── scripts/staging-bump.sh   把新标签写进 deploy 仓库
├── .claude/                  Claude Code：CLAUDE.md、5 个代理和 5 个命令，英文和中文
├── CLAUDE_AGENTS_TUTORIAL.md 怎么使用它们（以及 .zh.md）
├── docs/diagrams/            那份教程的流程图
├── .gitattributes            LF 换行符
└── README.md、README-zh.md
```

在生产环境中运行的只有 `server.js` 和 `lib/render.js`。其他都是测试、工具或文档。

> **速查 — 第 2 步**
> - ⚙️ **运行的：**`server.js` + `lib/render.js`，没有别的
> - 🧪 **检查的：**`tests/`、`npm run lint`
> - ✅ **记住**：没有依赖：`package.json` 里只列了命令

---

## 第 3 步 — 启动时读取的设置

`server.js` 的最后几行只在你启动这个文件时（`node server.js`）才会运行，测试加载它时不会运行：

```js
if (require.main === module) {
  const config = {
    version: process.env.APP_VERSION || 'dev',
    apiBase: process.env.API_BASE || 'http://localhost:8000/api/v1/',
    environment: process.env.APP_ENV || 'local',
    brand: process.env.BRAND_NAME || 'App Lab',
  };
  const port = Number(process.env.PORT || 3000);
  const server = createServer(config);
  server.listen(port, '0.0.0.0', ...);
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}
```

- `process.env` 存放**环境变量**。`A || B` 的意思是“如果设置了 A 就用 A，否则用 B”：没有任何设置时，front 在你的电脑上运行，并期望在 `localhost:8000` 上有一个 back。
- 在预发布环境和实验室中，deploy 仓库的 Compose 文件提供 `API_BASE`、`APP_ENV` 和 `BRAND_NAME`（[deploy 仓库指南](DEPLOY.zh.md)第 5 步）。`APP_VERSION` 在构建时写进镜像。所以**一个镜像**就能为预发布环境和每个实验室服务。
- `createServer(config)` 只用这四个值来构建服务器，别的都不用。`module.exports` 把它提供给测试，测试会用自己的设置启动它（第 8 步）。
- `SIGTERM` 是 Docker 停止容器时发出的信号：服务器先处理完正在进行的请求，然后退出。

![一个镜像，不同的设置：启动时读取一次](../diagrams/front-04-one-image.zh.svg)

同样的代码在实验室 `demo` 中：不同的 `BRAND_NAME`、不同的 `APP_ENV`、不同的版本。和第 1 步中预发布环境的首页比较一下。

📍 **https://demo.localhost**

![demo 实验室的首页：同一个 front，不同的设置](../img/22-prod-site.png)

> **速查 — 第 3 步**
> - 🌍 **设置：**`APP_VERSION`、`API_BASE`、`APP_ENV`、`BRAND_NAME`、`PORT`，启动时读取
> - 🏭 **createServer(config)**：整个 front 由四个值构建而成；测试也调用它
> - ✅ **记住**：一个镜像用于所有环境；只有环境变量不同

---

## 第 4 步 — 询问 back

`server.js` 有两个调用 back 的小辅助函数：

```js
async function callBack(path, method = 'GET') {
  try {
    const res = await fetch(new URL(path, apiBase), { method, signal: AbortSignal.timeout(2000) });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}
```

- `fetch` 发送一个 HTTP 请求；`new URL('hello', apiBase)` 拼出 `http://back/api/v1/hello`。
- `await` 等待回答，但不会阻塞其他访客。
- `AbortSignal.timeout(2000)`：**2 秒**后放弃。
- 任何失败都返回 `null`。这时首页会显示“Back: not reachable”，而不是崩溃：一个部分坏了，绝不会拖垮整个页面。

`backJson()` 为文档做同样的事，超时时间是 30 秒（上传可能需要时间），并返回 back 的**状态码和内容**，这样 front 就能把 back 的错误代码传下去。如果 back 完全没有回应，状态码是 `0`，front 就使用自己的代码 `back_down`。

![back 不回应时，页面照样显示](../diagrams/front-05-back-down.zh.svg)

> **速查 — 第 4 步**
> - 📡 **callBack**：2 秒，任何失败都返回 `null` → 页面照样显示
> - 📦 **backJson**：30 秒，返回 `{status, body}`；`status: 0` = back 停了
> - ✅ **记住**：front 从不因为 back 停了而崩溃；它会如实说明

---

## 第 5 步 — 表单：提交、重定向、获取

![提交一个表单：提交、重定向、获取](../diagrams/front-02-form.zh.svg)

当你上传一个文档时：

1. 浏览器发送 `POST /documents`，带着标题和文件（`multipart/form-data`）。
2. front 把请求**原样**转给 back，既不读取也不保存文件：
   ```js
   body: Readable.toWeb(req),
   duplex: 'half',
   ```
   `Readable.toWeb(req)` 把收到的请求变成一个 `fetch` 能发送的流；`duplex: 'half'` 让它可以一边接收一边发送。文件像水流过管道一样流过 front：一个 5 MB 的上传从不会停留在 front 的内存中。
3. back 检查一切（标题、大小、类型：[back 仓库指南](BACK.zh.md)第 4 步），回答 `201`，或者一个带**代码**的错误，例如 `title_required`。
4. front 用一个**重定向**（`303`）回答浏览器，指向 `/documents?ok=created` 或 `/documents?error=title_required`。
5. 浏览器用 `GET` 加载这个地址，页面把代码变成一句话。

这种模式叫作**提交/重定向/获取（post/redirect/get）**。因为浏览器最后停在一个 `GET` 上，刷新页面不会再次提交表单。

有两个细节让它更安全：

- **地址中只传代码**，从不传句子。句子保存在 `lib/render.js` 中（`MESSAGES`）；未知的代码显示 “Something went wrong.”。没有人能发一个链接，让网站显示他们自己写的文字。
- **太大的请求在门口就被拒绝。** front 读取请求的 `Content-Length`。超过 `MAX_UPLOAD_BYTES`（5 MB 再加上给表单字段的 64 KB）时，它自己回答 `file_too_large`，不去打扰 back。它仍然会把上传的剩余部分读完并丢掉（`req.resume()`），因为上传到一半被切断的浏览器会显示网络错误，而不是回答。

![一次上传：在门口拒绝，或原样转发](../diagrams/front-06-upload-door.zh.svg)

这些步骤开始时的表单，带 **Upload** 按钮：

📍 **https://staging.localhost/documents**

![文档页面：上传表单和列表](../img/25-documents.png)

> **速查 — 第 5 步**
> - 🔁 **POST → 303 → GET**：刷新页面永远不会重复提交表单
> - 🚰 **流式转发**：文件原样交给 back，front 从不保存它
> - 🏷️ **地址中的代码：**`?ok=created`、`?error=title_required`；句子保存在 `render.js` 中
> - ✅ **记住**：什么是有效的由 back 决定；front 只拒绝远远超过大小的请求

---

## 第 6 步 — 下载

`GET /documents/<id>/file` 向 back 要文件，然后转交出去：

- 它从 back 复制四个响应头：`content-type`、`content-length`、`content-disposition`（`attachment`：浏览器保存文件，而不是打开它）和 `x-content-type-options`（`nosniff`：浏览器不去猜类型）。上传的文件绝不会作为本网站的页面运行。
- 它以流的方式转发内容（`Readable.fromWeb(back.body).pipe(res)`），逐字节传递，不保存它。
- 如果文件已经不在存储中，back 回答 `404`，front 显示 “The file is no longer in the storage.”，而不是一个空的下载。

![一次下载：原样转交 back 的响应头和字节](../diagrams/front-07-download.zh.svg)

> **速查 — 第 6 步**
> - 📥 **原样转交**：back 的响应头和字节，不做任何修改
> - 🛡️ **attachment + nosniff**：文件被保存，绝不被运行
> - ✅ **记住**：缺失的文件是一条提示，而不是一个空的下载

---

## 第 7 步 — 页面：`lib/render.js`

每个页面都是一个**返回文本的函数**：`renderPage()`（首页）、`renderDocuments()`（列表和上传表单）、`renderEditDocument()`。它们使用**模板字符串（template literal）**，也就是反引号之间的文本，`${…}` 在其中插入一个值：

```js
`<td class="title">${escapeHtml(d.title)}</td>`
```

### `escapeHtml`：front 最重要的函数

每一个来自外部的值（用户输入的标题、文件名，甚至品牌名）都要经过 `escapeHtml()`，它把 `<` 变成 `&lt;`，把 `"` 变成 `&quot;`，等等。没有它，一个标题为 `<script>…</script>` 的文档就会在每个访客的浏览器中**运行**。这种攻击叫作**跨站脚本（XSS）**。有了它，标题会被当作文字显示。测试会检查这一点。

![escapeHtml：标题被显示，而不是被执行](../diagrams/front-08-escape.zh.svg)

### 给测试用的钩子

元素带有稳定的名字：`id="front-version"`、`id="back-down"`、`<tr data-id="7">`、`class="delete"`。测试通过这些名字找到元素，从不依靠它们的措辞或外观，所以修改文字或样式不会让测试失败。

### 是提示，不是规则

`required`、`maxlength="200"` 和 `accept=".png,.jpg,…"` 帮助访客在提交之前发现错误。它们**不是**保护：任何人都可以不用浏览器发送请求。back 会把一切再检查一遍。

编辑页面，由 `renderEditDocument()` 生成：标题和文件上有同样的提示。

📍 **https://staging.localhost/documents/2/edit**

![文档的编辑页面：新标题，以及可选的新文件](../img/26-document-edit.png)

> **速查 — 第 7 步**
> - 📝 **页面 = 函数**：数据进，HTML 文本出
> - 🛡️ **对外部来的一切都做 escapeHtml**：没有 XSS
> - 🎯 **稳定的钩子**：给测试用的 `id`、`data-id`、`class`
> - ✅ **记住**：浏览器的检查只是一种礼貌；back 的检查才是规则

---

## 第 8 步 — 测试

![测试：真实的服务器，假的 back](../diagrams/front-03-tests.zh.svg)

`npm test` 运行 `node --test tests/*.test.js`：Node 自带的测试运行器，不需要安装任何东西。23 个测试，大约半秒钟：

- **单独测试页面**（`render.test.js`，以及 `documents.test.js` 的开头部分）：用一些数据调用一个渲染函数，然后检查 HTML，例如标题中的 `<script>` 是否被转义了。
- **让真实的服务器对接一个假的 back**（`documents.test.js` 的其余部分）。`startFakeBack(reply)` 启动一个很小的 HTTP 服务器，它记录每一次调用，并按测试的要求回答。`createServer()` 启动真实的 front，并让 `API_BASE` 指向它。然后测试向 front 发送一个请求，检查两件事：front 回答了什么，以及 **back 收到了什么**。例如：
  - 一次上传原样到达 back，包括 multipart 分隔符，然后带着一条提示重定向；
  - 太大的请求体被 front 拒绝，假的 back 什么都没收到；
  - 下载逐字节原样输出，并带有 `attachment`；
  - back 停了的时候，页面会如实说明。

`npm run lint` 对两个代码文件运行 `node --check`：它只检查**语法**。一个文件可能通过 lint，却仍然有错，这正是测试存在的意义。

> **速查 — 第 8 步**
> - 🧪 **npm test**：23 个测试，半秒钟，不需要浏览器，不需要数据库
> - 🎭 **假的 back**：记录它收到的东西；测试检查两边
> - 🔎 **npm run lint**：只检查语法
> - ✅ **记住**：每次修改 `server.js` 或 `render.js`，都加一个测试

---

## 第 9 步 — 镜像和流水线

```dockerfile
FROM node:24.24.0-alpine
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} NODE_ENV=production
WORKDIR /app
COPY package.json server.js ./
COPY lib lib
USER node
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1:3000/health || exit 1
CMD ["node", "server.js"]
```

| 行 | 含义 |
| --- | --- |
| `FROM node:24.24.0-alpine` | 官方的 Node 24 镜像，精简的 Alpine 版，一个确切的版本（[为什么](UPDATES.zh.md)） |
| `ARG` / `ENV APP_VERSION` | 版本号，在构建时给出；`/health` 和 `/versions` 会报告它。这是唯一写进镜像的东西 |
| `NODE_ENV=production` | 告诉 Node 程序这里不是开发者电脑的常用信号 |
| `COPY package.json server.js ./`、`COPY lib lib` | 只复制要运行的东西：没有测试，没有 `.claude/`，没有文档 |
| `USER node` | 以普通用户 `node` 而不是 `root` 运行：代码中的漏洞能拿到的权限更少 |
| `HEALTHCHECK` | Docker 每 10 秒请求一次 `/health` |
| `CMD ["node", "server.js"]` | 启动服务器 |

[流水线指南](GITLAB-CI.zh.md)第 3 步逐行讲解了流水线：`lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`。`image:build` 用一个哪里都不通的 `API_BASE` 启动一次镜像，检查 `/health` 仍然有回应：front 绝不能依赖 back 才能启动。`scripts/staging-bump.sh` 就是 back 的那个脚本，只是把 `back:` 换成了 `front:`（[back 仓库指南](BACK.zh.md)第 9 步）。

> **速查 — 第 9 步**
> - 📦 **镜像**：两个文件和 `lib/`，以用户 `node` 运行
> - 🚦 **流水线**：lint → test:unit → image:build → image:scan → staging:bump（只在 dev 上）
> - ✅ **记住**：即使访问不到 back，镜像也必须能启动

---

## 第 10 步 — Claude Code 助手：`.claude/`

front 仓库中还带着给 **Claude Code**（在终端中使用的 AI 助手）用的助手。当 Claude Code 会话在 `repos/front` 中启动时，它们就会加载：

- `.claude/CLAUDE.md`：这个仓库的简短指南，每个会话开始时都会读取。
- 五个**代理（agent）**，每个都有英文版和中文版（`-zh`）：`security-auditor`、`devops-cicd`、`e2e-test-writer`、`design-extractor`、`urs-tracker`，每个都有一条**命令**来调用它（`/security-audit`、`/e2e-test`……）。

怎么一步一步地使用它们，见这个仓库自己的教程：`repos/front/CLAUDE_AGENTS_TUTORIAL.zh.md`（[打开它](../../repos/front/CLAUDE_AGENTS_TUTORIAL.zh.md)；英文版：`CLAUDE_AGENTS_TUTORIAL.md`）。

> **速查 — 第 10 步**
> - 🤖 **.claude/**：一份指南、5 个代理和 5 条命令，英文和中文
> - ✅ **记住**：只有在 `repos/front` 中启动的 Claude Code 会话才会加载它们

---

## 第 11 步 — 日常任务

### 修改一个页面上的文字

1. 在 `lib/render.js` 中修改它。
2. 如果某个测试检查了这段文字，就在同一次提交中更新它。尽量检查 `id`，而不是一句话。
3. 运行测试（第 12 步练习 1），提交，推送到 `dev`，用 `python status.py --wait` 跟踪。

### 显示一条新的提示

把代码和它的句子加到 `lib/render.js` 的 `MESSAGES` 中。如果 back 在 front 认识某个代码之前就开始发送它，这段时间会显示 “Something went wrong.”：什么都不会坏。

### 新增一个页面

在 `server.js` 中加上路由，在 `lib/render.js` 中加上页面，再加一个让服务器对接假 back 的测试（照着 `documents.test.js` 中的某一个复制）。如果页面需要新的数据，back 需要先加一条新路由。

### 在你的电脑上运行 front

见练习 2 和 3：一条 `docker run` 命令，单独运行，或者连接到预发布环境的 back。

> **速查 — 第 11 步**
> - ✏️ **文字：**`render.js` + 它的测试 → 推送到 `dev`
> - 💬 **提示**：在 `MESSAGES` 中加一个代码和一句话
> - ➕ **页面：**`server.js` 中的路由 + `render.js` 中的页面 + 一个带假 back 的测试
> - ✅ **记住**：加到页面上的每个值都要转义

---

## 第 12 步 — 自己动手试试

在 `repos/front` 中的 PowerShell 里运行。

1. **运行 lint 和测试**，在一个 Node 容器中：
   ```powershell
   docker run --rm -v "${PWD}:/app" -w /app node:24.24.0-alpine sh -c "npm run lint && npm test"
   ```
   汇总的结尾是 `# pass 23` 和 `# fail 0`。
2. **单独运行 front**，地址 http://127.0.0.1:3000 ：
   ```powershell
   docker run -d --rm --name front-try -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
   ```
   http://127.0.0.1:3000/ 显示 “Back: **not reachable**”，http://127.0.0.1:3000/versions 回答 `{"front":"dev","back":null,"database":null,"environment":"local"}`。http://127.0.0.1:3000/documents 显示 “The back does not answer”。什么都没有崩溃。用 `docker stop front-try` 停止它。
3. **把它连接到预发布环境的 back。** 在预发布环境的私有网络上启动它，使用和预发布环境相同的 `API_BASE`：
   ```powershell
   docker run -d --rm --name front-try --network app-staging_internal -e API_BASE=http://back/api/v1/ -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
   ```
   现在 http://127.0.0.1:3000/versions 显示预发布环境的 back 版本和 `"database":"ok"`。注意：这是预发布环境真实的 back。浏览一次首页会记录一次访问，上传的文件会进入预发布环境的存储桶。用 `docker stop front-try` 停止它。
4. **看看页面底下是什么。** 打开 https://staging.localhost/documents ，按 Ctrl+U 查看 HTML，找到 `id="document-form"` 和 `data-id` 这些钩子。
5. **看着 back 的规则生效。** 做一个 ZIP 文件（在 Windows 资源管理器中：右键点击任意文件 › **发送到 › 压缩(zipped)文件夹**），把它的扩展名从 `.zip` 改成 `.png`。在 https://staging.localhost/documents 中带上一个标题上传它。浏览器会放行（`accept` 只看名字），back 读取真实的类型，页面显示 “Only PNG, JPEG, GIF, PDF and text files are accepted.”。看看地址栏：`?error=type_not_allowed`。

---

## 第 13 步 — 术语

| 术语 | 含义 | 在这个仓库中 |
| --- | --- | --- |
| 路由（route） | 服务器回答的一个地址 + 一个方法 | `GET /documents` |
| 环境变量 | 程序启动时交给它的设置 | `API_BASE`、`APP_ENV` |
| `async` / `await` | 等待回答，但不阻塞其他访客 | `await fetch(…)` |
| 超时（timeout） | 放弃之前等待多久 | 2 秒、30 秒 |
| 流（stream） | 一块一块传递的数据，从不整个保存 | 上传、下载 |
| 提交/重定向/获取 | 用一个指向页面的重定向来回答表单 | `303` → `/documents?ok=created` |
| 转义（escaping） | 把 `<`、`"`……变成无害的文字 | `escapeHtml()` |
| XSS | 通过数据注入到页面中的脚本 | 转义所防止的问题 |
| 替身（fake） | 测试中代替 back 的对象 | `startFakeBack()` |
| Lint | 只检查语法的快速检查 | `node --check` |

---

## 第 14 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| 无法识别 `node` 或 `npm` | 电脑上没有安装 Node | 使用第 12 步中的容器命令 |
| 在你的电脑上显示 “Back: not reachable” | `localhost:8000` 上没有 back：front 单独运行时这是正常的 | 做练习 3，或者不用管它 |
| 在你的电脑上 `/documents` 返回 `502` | 同上：没有 back | 同上 |
| 修改一句话之后某个测试失败 | 测试检查了措辞 | 更新测试；尽量检查 `id` |
| lint 通过了，页面还是不对 | `node --check` 只检查语法 | 运行 `npm test` |
| 输入为 `<b>Hi</b>` 的标题显示出了标签，而不是粗体文字 | 没有问题：标题被当作文字显示 | 这正是转义在起作用 |
| “The file is too large (5 MB at most).” | front 或 back 拒绝了它 | 换一个小一点的文件 |
| “Only PNG, JPEG, GIF, PDF and text files are accepted.” | back 读取了文件的真实类型 | 发送一个真正属于允许类型的文件 |
| 浏览器提示证书有问题 | 实验环境自己的证书颁发机构 | [教程](TUTORIAL.zh.md)第 10 课 |
| “Something went wrong.” | back 发送了一个 front 不认识的代码 | 把这个代码加到 `MESSAGES` 中 |

---

## 在真实项目中

真实的 front 用框架（Vue、React、Nuxt……）、组件和构建步骤来开发，并在真实的浏览器中测试（例如用 Playwright）。这个仓库中的思路可以原样带过去：启动时读取设置，让一个镜像为所有环境服务；转义每一个外部来的值；用重定向回答表单；文件以流的方式传递，从不信任；把 API 自己的检查当作规则；测试让真实的代码对接一个假的 API。
