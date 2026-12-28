# back 仓库：导览

[English](BACK.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

`repos/back`（项目 `app-lab/back`）是实验环境的 **API**：一个用 JSON 回应 HTTP 请求的小程序。它掌管数据：MySQL 中的记录和 S3 存储桶中的文件。它用 **PHP 8.3** 编写，没有框架，也不需要安装任何软件包：16 个文件，大约 1300 行。本指南是这个仓库的地图：每个文件做什么，一个请求如何穿过代码，数据如何保持一致，如何测试，以及一次修改如何到达预发布环境。你不需要任何 PHP 基础。

| 文件或文件夹 | 存放什么 |
| --- | --- |
| `public/index.php` | 入口：把一个 HTTP 请求变成对 `handle()` 的一次调用，再把它的回答变回 HTTP |
| `src/app.php` | 整个 API：路由、检查、决定 |
| `src/Store.php`、`src/db.php` | 对 MySQL 说的每一句话，以及如何连接 |
| `src/S3Client.php` | 对 S3 存储桶说的每一句话 |
| `migrations/` | 数据库结构，每次修改一个 SQL 文件 |
| `bin/migrate.php` | 执行待执行的迁移 |
| `bin/smoke.php` | 对一个正在运行的 back 走一遍文档 API |
| `tests/run.php` | 单元测试 |
| `Dockerfile`、`docker/ci.env` | 镜像，以及流水线中测试它时用的假值 |
| `.gitlab-ci.yml`、`scripts/staging-bump.sh` | 流水线（[流水线指南](GITLAB-CI.zh.md)第 4 步）以及它通往 deploy 仓库的桥 |
| `README.md`、`README-zh.md` | 一页纸的总结：路由、设置、迁移、检查 |

![一个请求在 back 中走过的路](../diagrams/back-01-request.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（蓝色：back/front，灰色：入口，紫色：决定，绿色：数据，红色：失败）。截图展示 back 的工作在 GitLab 和网站上的样子：上方有一行 **📍 路径**，图片的深色横条里画着同样的路径，带编号的红框标出要点击的地方。GitLab 界面是英文的，所以路径保持英文。每一步都以一个**速查**框结束；第 12 步和第 13 步汇总全部内容。每条命令都不需要安装 PHP：由一个容器来运行。

---

## 第 1 步 — back 做什么

浏览器从不和 back 通信。它和 front 通信，front 再通过这组容器的私有网络，在 `http://back/api/v1/` 询问 back。back 的回答是 **JSON**，下载除外，下载时回答的就是文件本身。

| 路由 | 它回答什么 |
| --- | --- |
| `GET /api/v1/health` | `{"status":"ok","version":"sha-…"}`：进程在响应 |
| `GET /api/v1/health?db=1&storage=1` | 同上，另外还说明它是否能访问它的数据库和存储桶。不能则返回 `503` |
| `GET /api/v1/hello` | 一条消息、环境、品牌名、版本、数据库的状态 |
| `POST /api/v1/visits` | 记录一次访问，返回总数 |
| `GET /api/v1/documents` | 文档列表，最新的在前 |
| `POST /api/v1/documents` | 创建一个文档：一个标题和一个文件（一个表单，`multipart/form-data`） |
| `GET /api/v1/documents/<id>` | 一个文档 |
| `POST` 或 `PUT /api/v1/documents/<id>` | 修改它的标题、文件，或两者 |
| `DELETE /api/v1/documents/<id>` | 删除它，连同文件 |
| `GET /api/v1/documents/<id>/file` | 下载它的文件 |

错误总是同一个形式：`{"status":"error","code":"title_required","message":"The title is required"}`。`code` 是稳定的，给程序读；front 把它变成一句话。`message` 是给人看的。

访客看到的是 front 的页面；页面上的每个操作（上传、列出、下载、改名、删除）都是对上面某条路由的一次调用。

📍 **https://staging.localhost/documents**

![预发布环境的文档页面：每个操作都是对 back 的一次调用](../img/25-documents.png)

> **速查 — 第 1 步**
> - 🔌 **谁调用它**：front，地址 `http://back/api/v1/`；从来不是浏览器
> - 📦 **回答**：JSON，下载时是文件本身
> - ⚠️ **错误：**`{status, code, message}`；程序读 `code`
> - ✅ **记住：**`/health?db=1&storage=1` 说明 back 是否能访问它的数据

---

## 第 2 步 — 地图

```
repos/back/
├── public/index.php            入口：HTTP 进，HTTP 出
├── src/
│   ├── app.php                 API：handle() 和文档相关的函数
│   ├── Store.php               所有 SQL 查询
│   ├── db.php                  根据 DATABASE_URL 打开 MySQL 连接
│   └── S3Client.php            一个手写的小型 S3 客户端
├── migrations/
│   ├── 001_create_visits.sql
│   └── 002_create_documents.sql
├── bin/
│   ├── migrate.php             执行待执行的迁移
│   └── smoke.php               对一个正在运行的 back 走一遍文档 API
├── tests/run.php               单元测试（没有数据库，没有存储）
├── docker/ci.env               image:build 测试用的假值
├── scripts/staging-bump.sh     把新标签写进 deploy 仓库
├── Dockerfile
├── .gitlab-ci.yml
├── .gitattributes              LF 换行符
└── README.md、README-zh.md
```

代码按**它和谁通信**来划分：`index.php` 说 HTTP，`app.php` 做决定，`Store.php` 和 MySQL 通信，`S3Client.php` 和存储桶通信。正是这种划分让单元测试成为可能（第 7 步）。

> **速查 — 第 2 步**
> - 🧭 **src/**：应用本身 · **bin/**：给部署用的命令 · **tests/**：测试
> - ✅ **记住**：和谁通信，就一个文件：HTTP、MySQL、S3

---

## 第 3 步 — 一个请求，从头到尾：`public/index.php`

`php -S`（PHP 内置的 web 服务器，由 Dockerfile 启动）把每个请求都交给 `public/index.php`。这个文件做四件事：

```php
$env = getenv();
$connect = ($env['DATABASE_URL'] ?? '') !== '' ? static fn (): Store => new Store(db_connect($env)) : null;
$s3 = S3Client::fromEnv($env);
$storage = $s3 !== null ? static fn (): S3Client => $s3 : null;
```

1. **读取环境变量。** `getenv()` 返回环境变量：`DATABASE_URL`、`S3_*`、`APP_ENV`、`APP_VERSION`……一个镜像就是这样为预发布环境和每个实验室服务的：代码里没有任何关于某个环境的东西。
2. **准备好连接，但先不打开。** `static fn (): Store => …` 是一个**留到以后再用的小函数**：只有需要数据库的路由才会去连接它。`/health` 从不等待 MySQL。如果 `DATABASE_URL` 为空，`$connect` 就是 `null`，API 会说 `not_configured`，而不是出错。
3. **读取请求。** 表单字段来自 `$_POST`，JSON 内容会被解码，上传的文件来自 `$_FILES['file']`。有一个特殊情况 `too_large`：当请求体超过 PHP 的 `post_max_size` 时，PHP 会把它**整个丢掉**，API 只会看到标题缺失。脚本识别出这种情况，这样回答才能是“文件太大”。
4. **调用 `handle()` 并发送它的回答。** 一般是 JSON。对于下载，响应头让它**永远是一次下载**（`Content-Disposition: attachment`），并阻止浏览器猜测类型（`X-Content-Type-Options: nosniff`）：上传的文件绝不能作为本网站的页面运行。

> **速查 — 第 3 步**
> - 🌍 **环境变量变，代码不变：**`getenv()` → 一个镜像用于所有环境
> - 💤 **连接留到以后**：只有需要数据库的路由才会打开它
> - 📏 **too_large**：PHP 会把超大的请求体整个丢掉；脚本能识别出来
> - ✅ **记住**：下载总是 `attachment` + `nosniff`

---

## 第 4 步 — API：`src/app.php`

```php
function handle(string $method, string $path, array $query, array $env, ?callable $connect = null,
                ?callable $storage = null, array $request = []): array
```

`handle()` 通过**参数**拿到它需要的一切，并返回 `[HTTP 状态码, 内容]`。它不读取任何全局变量，自己也不打开任何连接。所以测试可以直接调用它，并传入假的对象（第 7 步）。

它依次把路径和每条路由比较；`/api/v1/documents…` 交给 `handle_documents()`，后者用一个 `match` 从六个动作中选一个（列表、创建、读取、更新、删除、下载），然后执行它。

### 在存任何东西之前的检查

| 检查 | 规则 | 错误代码 |
| --- | --- | --- |
| 标题 | 创建时必填，去掉首尾空格后 1 到 200 个字符 | `title_required`、`title_too_long`、`title_invalid`（损坏的文本） |
| 有没有文件 | 创建时必填，更新时可选 | `file_required` |
| 大小 | 1 字节到 5 MB（`MAX_FILE_BYTES`） | `file_empty`、`file_too_large` |
| 类型 | PNG、JPEG、GIF、PDF 或纯文本（`ALLOWED_TYPES`），用 `finfo` **从文件内容中读取** | `type_not_allowed` |
| 文件名 | 去掉路径和控制字符，最多 255 个字符 | （清理，从不拒绝） |

类型从不取自文件名，也不取自浏览器的说法：一个其实是脚本的 `.png` 会被拒绝。

![上传时的检查，在存入任何东西之前](../diagrams/back-04-checks.zh.svg)

### 操作的顺序

![上传一个文档：先存文件，再写记录](../diagrams/back-02-upload-order.zh.svg)

一个文档存在于两个地方：它在 MySQL 中的记录，和它在存储桶中的文件。两者无法在同一步中修改，所以代码选择了一种顺序，让失败时留下的总是**可以读取**的东西：

- **创建**：先存文件，使用一个新的随机键（`documents/` 加 32 个十六进制字符），再写记录。如果记录写入失败，就把文件再删掉：记录永远不会指向一个不存在的文件。
- **替换文件**：新文件使用一个**新的**键，然后把记录切换过去，再删除旧文件。在切换之前，文档仍然有它的旧文件。
- **删除**：先删文件，再删记录。如果存储桶拒绝，记录会保留，用户可以再试一次。

![替换和删除：始终留下可读内容的顺序](../diagrams/back-05-replace-delete.zh.svg)

### API 从不显示的东西

- `public_document()` 构建 API 为一个文档返回的内容：id、标题、文件名、类型、大小、日期。**存储键**被排除在外：没有人能猜到某个键，也不能绕过 API 去取文件。
- `database_report()` 回答 `{"status":"error"}`，但不带错误的文字：驱动程序的错误信息可能包含主机名、用户名或数据库名。

> **速查 — 第 4 步**
> - 🧪 **handle()**：参数进，`[状态码, 内容]` 出；没有隐藏的东西，所以可以测试
> - 🔍 **类型**：从内容中读取（`finfo`），从不看文件名
> - 🔁 **顺序**：先文件，后记录；替换 = 新键、切换、删除旧的
> - ✅ **记住**：存储键和数据库的错误信息从不离开 back

---

## 第 5 步 — 数据库：`db.php`、`Store.php`、`migrations/`

### 连接

`src/db.php` 把 `DATABASE_URL`（例如 `mysql://app_staging:secret@mysql:3306/app_staging`）变成一个连接，超时时间为 3 秒。如果地址格式不对，它会说明正确的格式应该是什么样子。

### 查询

`src/Store.php` 存放 back 的**每一条** SQL 查询，每条一个方法：`visits()`、`addDocument()`、`updateDocument()`……值从不直接写进 SQL 文本：

```php
$statement = $this->pdo->prepare('SELECT * FROM documents WHERE id = ?');
$statement->execute([$id]);
```

`?` 由数据库驱动程序填入，和 SQL 分开发送。这就是**预处理语句（prepared statement）**：无论用户输入什么样的标题，它都永远不会变成 SQL。（相反的错误有个名字：SQL 注入。）

### 修改数据库结构：迁移

**迁移**（migration）是一个修改数据库结构的 SQL 文件。它们按文件名的顺序执行：

```
migrations/001_create_visits.sql
migrations/002_create_documents.sql
```

`bin/migrate.php`：

1. 等待数据库，最多 90 秒（它可能还在启动）。
2. 读取表 `schema_migrations`，其中列出了已经执行过的迁移。
3. 按顺序执行每个缺少的文件，并记录下来。
4. `php bin/migrate.php --pending` 只打印缺少几个，什么都不改变。实验室的部署用它来决定是否要先备份（[deploy 仓库指南](DEPLOY.zh.md)第 6 步）。

退出码：`0` 完成，`1` 某个迁移失败，`2` 没有数据库。只要不是 `0`，部署就会停下。

**规则：迁移一旦合并，就永远不要修改。** 这个表记住的是文件**名**：修改过的 `002` 在它之前执行过的每个地方都会被当作已执行而跳过，于是各个数据库就不一致了。要再次修改数据库结构，就新增 `003_….sql`。

![bin/migrate.php：每个文件执行一次，按名字顺序](../diagrams/back-06-migrations.zh.svg)

> **速查 — 第 5 步**
> - 🔗 **DATABASE_URL：**`mysql://用户:密码@主机:3306/数据库名`
> - 🛡️ **预处理语句**：SQL 中用 `?`，值分开发送 → 没有 SQL 注入
> - 🪜 **迁移**：按文件名顺序执行，记录在 `schema_migrations` 中
> - ✅ **记住**：绝不修改已合并的迁移；新增下一个编号

---

## 第 6 步 — 存储：`src/S3Client.php`

back 用一个手写的、160 行的客户端和存储桶通信，而不是用一个几千行的库。它做四件事：`put`（存一个文件）、`get`（读取它）、`delete`，以及 `ping`（这把密钥能访问它的存储桶吗？）。

- `S3Client::fromEnv()` 读取四个变量：`S3_ENDPOINT`（例如 `http://s3:9000`）、`S3_BUCKET`、`S3_ACCESS_KEY`、`S3_SECRET_KEY`。缺少任何一个，就没有客户端，API 会说 `no_storage`。
- 每个请求都经过**签名**：用密钥、日期和请求内容算出的一个值（AWS **Signature V4**），这样存储就知道是谁在问，也知道请求在途中没有被修改。密钥本身从不发送。
- 这个客户端可以和**任何兼容 S3 的存储**通信：实验环境中是 MinIO，真实项目中是云服务商。
- 它的错误信息从不包含地址或密钥。API 把它们变成 `502 storage_unavailable`。

![签名的 S3 请求：密钥本身从不传输](../diagrams/back-07-signature.zh.svg)

每个环境都有自己的存储桶和自己的密钥，而这把密钥只能打开这一个存储桶（[deploy 仓库指南](DEPLOY.zh.md)第 7 步）。

> **速查 — 第 6 步**
> - 🪣 **四个动作**：put · get · delete · ping
> - ✍️ **签名的请求**：Signature V4；密钥从不在网络上传输
> - ✅ **记住**：没有 `S3_*` 变量 → `no_storage`，而不是崩溃

---

## 第 7 步 — 三个层次的测试

![三个层次的检查，从快到真实](../diagrams/back-03-three-levels.zh.svg)

1. **`tests/run.php`：单元测试**（作业 `test:unit`）。一个没有任何依赖的小运行器：每项检查打印 `ok` 或 `FAIL`，只要有一个 `FAIL`，退出码就是 1。数据库被换成 `FakeStore`，一个放在内存中的替身，还可以让它故意失败（`failOnAdd`）；存储也被换成了一个替身。所以测试可以检查第 4 步中的**失败路径**：如果文件已经存好、记录却写不进去，会发生什么？60 项检查，大约一秒。
2. **`bin/smoke.php`：构建好的镜像**（作业 `image:build`）。作业把镜像和一个临时的 MySQL、一个临时的 MinIO 一起启动，执行两次迁移（第二次必须发现无事可做），然后 `smoke.php` 走一遍文档 API：创建、列表、读取、下载、改标题、替换文件、删除。它不会留下任何东西。
3. **预发布环境**（deploy 流水线）。`deploy:staging` 检查 back 能访问它真实的数据库和存储桶；`e2e:staging` 像访客一样经过网关上传一个文档。

每一层都能发现前一层看不到的问题。单元测试发现不了镜像中缺少的 PHP 扩展；冒烟测试发现不了预发布环境中错误的密码。

GitLab 中的第 2 层：`image:build` 的日志，包含迁移、健康检查和推送。

📍 **App Lab › back › Build › Jobs › image:build**

![image:build 的日志：检查的第 2 层](../img/05-back-job-image-build.png)

> **速查 — 第 7 步**
> - ⚡ **tests/run.php**：替身，大约一秒，每条规则和每条失败路径
> - 🧪 **smoke.php**：真实的镜像、真实的 MySQL 和 MinIO、整个 API
> - 🌐 **预发布环境**：真实的环境，从外部检查
> - ✅ **记住**：每次修改 `app.php`，都在 `tests/run.php` 中加一项检查

---

## 第 8 步 — 镜像：`Dockerfile`

```dockerfile
FROM php:8.3.38-cli-alpine
RUN docker-php-ext-install pdo_mysql
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
WORKDIR /app
COPY public public
COPY src src
COPY bin bin
COPY migrations migrations
ENV PHP_CLI_SERVER_WORKERS=4
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health || exit 1
CMD ["php", "-d", "upload_max_filesize=6M", "-d", "post_max_size=7M", "-d", "display_errors=0", "-d", "log_errors=1", "-S", "0.0.0.0:80", "public/index.php"]
```

| 行 | 含义 |
| --- | --- |
| `FROM php:8.3.38-cli-alpine` | 从官方的 PHP 8.3 镜像开始，精简的 Alpine 版 |
| `RUN docker-php-ext-install pdo_mysql` | 加上 MySQL 驱动 |
| `ARG` / `ENV APP_VERSION` | 版本号，在构建时给出（`sha-…`）；`/health` 会报告它。这是**唯一**写进镜像的东西 |
| `COPY …` | 只复制四个文件夹：`tests/`、`scripts/` 和 `docker/` 留在镜像之外 |
| `PHP_CLI_SERVER_WORKERS=4` | 同时处理四个请求：一次很长的上传不会阻塞 `/health` |
| `HEALTHCHECK` | Docker 每 10 秒请求一次 `/health`，把容器标记为 `healthy` 或不健康 |
| `CMD … -d upload_max_filesize=6M -d post_max_size=7M` | PHP 自己的限制，略高于 API 的 5 MB，这样回答“太大”的是 API |
| `-d display_errors=0 -d log_errors=1` | PHP 的警告写进日志，绝不会出现在回答中 |

同一个镜像还会运行 `php bin/migrate.php` 和 `php bin/smoke.php`：部署使用的就是镜像本身，所以执行的迁移永远是正在部署的那个版本的迁移。

`docker/ci.env` 存放的是 `image:build` 中临时 MySQL 和 MinIO 用的**假值**（`ci-password`、`ci-secret-key`……）。它们不是密钥：那些容器只存在几分钟，而且在一个私有网络上。

检查通过之后，镜像以标签 `sha-<提交>` 推送，每个提交一个：

📍 **App Lab › back › Deploy › Container registry › back**

![back 的镜像仓库：每次构建过的提交一个标签](../img/06-registry.png)

> **速查 — 第 8 步**
> - 🏷️ **写进镜像的**：只有版本号；其他一切都来自环境变量
> - 🚪 **留在外面的：**`tests/`、`scripts/`、`docker/`
> - 📏 **限制**：PHP 6–7 MB，API 5 MB → 回答“太大”的是 API
> - ✅ **记住**：同一个镜像负责服务、迁移和自我测试

---

## 第 9 步 — 从一次推送到预发布环境：流水线和 `staging-bump.sh`

[流水线指南](GITLAB-CI.zh.md)第 4 步逐行讲解了流水线：`lint` → `test:unit` → `image:build` → `image:scan` → `staging:bump`，最后一个只在 `dev` 上运行。

📍 **App Lab › back › Build › Pipelines › #20**

![back 在 dev 上的一条流水线，那时还没有扫描](../img/04-back-pipeline.png)

这张图早于 `image:scan`：现在 `image` 和 `staging` 之间多了一个方框 `scan`（[知道你交付的是什么](UPDATES.zh.md)）。

`scripts/staging-bump.sh` 是通往 deploy 仓库的桥。它：

1. 使用令牌 `DEPLOY_REPO_TOKEN`，通过 GitLab API 读取 deploy 仓库中的 `staging.yml`。
2. 把 `back:` 这一行换成新的标签。如果这一行已经是对的，它就停下：无事可做。
3. 把文件写回去，作为一次提交 `例行任务（预发布环境）: `  `chore(staging): back sha-… (auto, pipeline …)`，同时把它读到的那个提交的 id（`last_commit_id`）交给 GitLab。如果 front 的流水线在这之间提交过，GitLab 会**拒绝**，而不是覆盖 front 的那一行，脚本就从新的文件重新开始，最多 3 次。

最后这一点叫作**乐观锁（optimistic lock）**：不等待，不加锁，如果别人更快，就拒绝。

![staging-bump.sh：乐观锁](../diagrams/back-08-optimistic-lock.zh.svg)

这样的提交在 deploy 仓库中的样子（这里是为 front 写的一次提交；back 的提交以同样的方式修改 `back:` 那一行）：

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![一次 bump 提交：staging.yml 中的一行](../img/08-bump-commit.png)

> **速查 — 第 9 步**
> - 🚦 **流水线**：lint → test:unit → image:build → image:scan → staging:bump（只在 dev 上）
> - 🌉 **staging-bump.sh**：读取 `staging.yml`，替换 `back:`，通过 API 提交
> - 🔒 **last_commit_id**：如果 front 先提交了，就拒绝并重试（3 次）
> - ✅ **记住**：back 从不部署；它只是把自己的标签写进 deploy 仓库

---

## 第 10 步 — 日常任务

### 修改一个回答

1. 修改 `src/app.php` 中的代码，例如 `/api/v1/hello` 的消息。
2. 在 `tests/run.php` 中修改或新增期望这个结果的检查。
3. 运行测试（第 11 步练习 1），提交，推送到 `dev`。
4. 用 `python status.py --wait` 跟踪：镜像被构建，预发布环境被更新。

### 修改数据库

1. 新增 `migrations/003_<做什么>.sql`。绝不修改 `001` 或 `002`。
2. 在 `Store.php` 和 `app.php` 中使用新的列；加上测试。
3. 推送到 `dev`。`image:build` 在一个临时 MySQL 上执行迁移；`deploy:staging` 在预发布环境的数据库上执行。当这个发布版本到达某个实验室时，它的部署会在迁移前先备份数据库。

### 接受一种新的文件类型

把它的类型（按 `finfo` 的叫法，例如 `image/webp`）加到 `src/app.php` 的 `ALLOWED_TYPES` 中，在 `tests/run.php` 中加一项检查，并修改 `type_not_allowed` 错误的那句话。

### 在你的电脑上运行 back

见练习 2：一条 `docker run` 命令，不需要安装 PHP。

> **速查 — 第 10 步**
> - ✏️ **修改代码：**`app.php` + `tests/run.php` → 测试 → 推送到 `dev`
> - 🗄️ **修改数据库结构**：新增一个 `migrations/00N_….sql`，绝不修改旧的
> - ✅ **记住**：每次修改都会先自动到达预发布环境

---

## 第 11 步 — 自己动手试试

在 `repos/back` 中的 PowerShell 里运行。

1. **运行单元测试**，在一个 PHP 容器中：
   ```powershell
   docker run --rm -v "${PWD}:/app" -w /app php:8.3.38-cli-alpine php tests/run.php
   ```
   有 60 行以 `ok` 开头。修改某项检查期望的消息，再运行一次，看它显示 `FAIL` 并以退出码 1 结束，然后用 `git checkout tests/run.php` 撤销。
2. **从源代码运行 back**，地址 http://127.0.0.1:8000 ：
   ```powershell
   docker run -d --rm --name back-try -v "${PWD}:/app" -w /app -p 127.0.0.1:8000:8000 php:8.3.38-cli-alpine php -S 0.0.0.0:8000 public/index.php
   ```
   打开 http://127.0.0.1:8000/api/v1/health （`{"status":"ok","version":"dev"}`）和 http://127.0.0.1:8000/api/v1/hello （`"database":{"status":"not_configured"}`）。然后 http://127.0.0.1:8000/api/v1/documents 会回答 `503`，代码是 `no_database`：没有配置数据库，back 如实说明，而不是崩溃。用 `docker stop back-try` 停止它。
3. **询问预发布环境的 back**，在它的容器里：
   ```powershell
   docker exec app-staging-back-1 wget -qO- http://127.0.0.1/api/v1/hello
   ```
   你会看到 `"environment":"staging"`、版本号，以及 `"migrations":2`：两个迁移都已执行。
4. **阅读最近一个镜像的冒烟测试**：在 `devops-lab` 中运行 `python status.py --log back image:build 200 | Select-String "ok |FAIL"`。
5. **阅读一个文件的历史**：`git log --oneline -- src/app.php`。

---

## 第 12 步 — 术语

| 术语 | 含义 | 在这个仓库中 |
| --- | --- | --- |
| API | 回答其他程序请求的程序 | `/api/v1/…` |
| 路由（route） | API 回答的一个地址 + 一个方法 | `GET /api/v1/documents` |
| JSON | 回答所用的文本格式 | `{"status":"ok"}` |
| 环境变量 | 程序启动时交给它的设置 | `DATABASE_URL`、`S3_BUCKET` |
| 预处理语句 | 带 `?` 的 SQL，值分开发送 | `Store.php` |
| 迁移（migration） | 修改数据库结构的一个 SQL 文件，只执行一次 | `migrations/002_…` |
| 对象存储 / 存储桶 / 键 | 文件存放的地方；装文件的容器；一个文件的名字 | MinIO、`app-staging-media`、`documents/…` |
| Signature V4 | S3 请求证明自己是谁发出的方式 | `S3Client::authorization()` |
| 替身（fake） | 测试中代替数据库或存储的对象 | `FakeStore` |
| 冒烟测试（smoke test） | 对正在运行的程序的主要功能快速走一遍 | `bin/smoke.php` |
| 乐观锁 | 只有在你读取之后没人改过时才写入 | `last_commit_id` |

---

## 第 13 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `php: command not found`（或无法识别） | 电脑上没有安装 PHP | 使用第 11 步中的容器命令 |
| 一个小修改之后 `test:unit` 失败 | 某项检查仍然期望旧的行为 | 在同一次提交中更新 `tests/run.php` 中的检查 |
| 在你的电脑上得到 `503 no_database` | 没有 `DATABASE_URL`：back 单独运行时这是正常的 | 只有预发布环境、实验室和[开发环境](DEV.zh.md)有数据库 |
| 一个改了名字的文件得到 `415 type_not_allowed` | 类型从内容中读取，而不是从名字 | 发送一个真正的 PNG、JPEG、GIF、PDF 或文本文件 |
| `413 file_too_large` | 超过 5 MB | 换一个小一点的文件，或者同时修改 `MAX_FILE_BYTES` 和 Dockerfile 中的限制 |
| `DATABASE_URL must look like mysql://…` | 地址格式不对 | 检查协议、主机和数据库名 |
| 一次数据库结构修改在预发布环境中生效，在实验室中却没有 | 修改了一个已合并的迁移：实验室已经用这个名字执行过它 | 撤销这次修改；把改动放进一个新的迁移 |
| `deploy:staging` 中出现 `migration 003_… failed` | SQL 写错了 | 在合并**之前**修改同一个文件；在此期间预发布环境保持它的版本 |
| `staging:bump` 以 `HTTP 401` 失败 | `DEPLOY_REPO_TOKEN` 过期或错误 | [搭建 GitLab](BOOTSTRAP.zh.md)第 14 步 |

---

## 在真实项目中

真实的 back 更大，并且依靠工具：用框架处理路由，用官方 SDK 访问存储，用 PHPUnit 做测试，在流水线中做静态分析，用一个迁移库。这个仓库中的思路可以原样带过去：一个镜像用于所有环境，设置来自环境变量，检查基于内容，先存文件再写记录，预处理语句，永不修改的迁移，以及从快到真实的三个层次的测试。
