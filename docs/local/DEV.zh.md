# 开发环境：导览

[English](DEV.md) · **中文** · 返回[教程](TUTORIAL.zh.md)

`repos/docker-compose.yml` 在**你的电脑上、直接从源码文件夹**启动演示应用：你修改 `repos/back` 或 `repos/front` 里的一个文件，刷新页面，就能看到变化。不用提交，不用流水线，也不用构建镜像。它的数据放在实验环境共用的服务上，和预发布环境一样：数据库 `app_dev` 在共用的 MySQL 上，存储桶 `app-dev-media` 在共用的 MinIO 中，各自有一个只能打开它们、打不开别的东西的用户。它不改变 GitLab、预发布环境和 demo 实验室的任何东西。本指南逐块阅读这个文件，然后展示日常工作：运行测试、添加迁移、查看数据、停止和重置。除了[实验环境的引擎](COMPOSE.zh.md)第 1 步之外，你不需要任何 Docker 基础。

| 文件或文件夹 | 存放什么 |
| --- | --- |
| `repos/docker-compose.yml` | 开发环境：三个服务，其中一个是一次性的（`migrate`），没有卷。开头几行列出了常用命令 |
| `devops-lab/bootstrap.py` | 在共用服务上一次性创建开发环境的数据库和存储桶：`python bootstrap.py dev` |
| `repos/back/` | API 的代码，挂载进容器 `back` 和 `migrate`（[back 仓库指南](BACK.zh.md)） |
| `repos/front/` | 网站的代码，挂载进容器 `front`（[front 仓库指南](FRONT.zh.md)） |
| `repos/back/Dockerfile` | `back` 和 `migrate` 的镜像，开发环境只构建一次 |

这个文件放在 `repos/` 里，挨着三个仓库，但不属于其中任何一个；而 `repos/` 也不受实验环境仓库的版本管理（`.gitignore`）。它只存在于你的电脑上。第 13 步完整列出了它，方便你在另一台电脑上重新写出来。

![开发环境：你的文件夹，在容器里运行](../diagrams/dev-01-what-runs.zh.svg)

**怎么读这份指南。** 流程图使用教程的配色（黄色：你，蓝色：front 和 back，绿色：数据和运行中的站点，灰色：工具，红色：失败）。截图展示开发环境的网站：上方有一行 **📍 地址**，图片的深色横条里画着同样的地址，带编号的红框标出要点击的地方。每一步都以一个**速查**框结束，第 14 步把它们汇总在一页上。除非步骤里另有说明，所有命令都在 `repos/` 中的 PowerShell 里运行。

---

## 第 1 步 — 开发环境是什么

预发布环境和实验室运行的是**镜像**：代码由流水线复制进镜像，修改代码意味着一次提交、一次推送和几分钟的等待。开发环境运行的是**同样的代码，直接来自你的文件夹**。容器看到的就是你磁盘上此刻的文件。

| | 开发环境 | 预发布环境 | demo 实验室 |
| --- | --- | --- | --- |
| 由谁启动 | 你：在 `repos/` 中运行 `docker compose up -d` | `deploy:staging`，每次推送到 `dev` 之后 | `demo:lancer`，手动 |
| 代码 | 你的文件夹 `repos/back`、`repos/front` | 镜像 `sha-<commit>` | 某个发布文件里的镜像 |
| 修改何时可见 | 下一次刷新（front：大约 1 秒后） | 流水线之后，2 到 3 分钟 | 新的发布之后 |
| 地址 | http://localhost:3000 | https://staging.localhost | https://demo.localhost |
| 数据库、存储 | `app_dev` 和 `app-dev-media`，在共用的 MySQL 和 MinIO 上 | `app_staging` 和 `app-staging-media`，在同样的服务上 | `app_demo` 和 `app-demo-media`，在同样的服务上 |
| 设置 | 假的值，写在文件里；没有 root 密码 | `.env` 和 CI/CD 变量 | Ansible，来自 CI/CD 变量 |

它是在提交之前**试一试**修改的地方。预发布环境仍然是**证明**修改的地方：你推送之后，流水线照样运行测试并构建真正的镜像。

> **速查 — 第 1 步**
> - 💻 **开发环境**：你的文件夹，在容器里运行，只监听 `127.0.0.1`
> - 🚀 **预发布环境**：流水线构建的镜像；每次推送之后仍然是证明
> - ✅ **记住**：开发环境用来试，预发布环境用来证明；开发环境不改变实验环境的任何东西

---

## 第 2 步 — 启动它

开发环境把数据放在实验环境共用的 MySQL 和 MinIO 上，所以它们必须先运行，并且在它们上面建好开发环境的数据库和存储桶。在 `devops-lab/`（实验环境自己的 `compose.yml` 所在的文件夹，[实验环境的引擎](COMPOSE.zh.md)）中：

```powershell
docker compose up -d mysql minio
python bootstrap.py dev
```

第一行在共用服务停止时启动它们（通常它们已经在运行）。第二行创建数据库 `app_dev`、存储桶 `app-dev-media` 和它们的用户（不存在时才创建），并打印两次 `ready`（第 4 步）。两行都可以放心地再次运行：在新电脑上、重置开发数据之后，或者拿不准的时候，都需要它们。

然后在 `repos/` 中：

```powershell
docker compose up -d
```

第一次运行时，Docker 会下载 `node` 并构建 back 的镜像：大约一分钟。然后各个服务**按顺序**启动，每一个都等前一个（有删节）：

```
 Container app-dev-migrate-1 Started
 Container app-dev-migrate-1 Exited
 Container app-dev-back-1 Started
 Container app-dev-back-1 Healthy
 Container app-dev-front-1 Started
```

![docker compose up：每个服务都等前一个](../diagrams/dev-02-start-order.zh.svg)

`migrate` 显示 `Exited`：这正是它的工作。它把数据库还没有的迁移应用上去，然后停止（第 5 步）。用 `docker compose ps -a` 检查这组容器（`-a` 也会列出已经停止的服务）：

```
SERVICE   STATE     STATUS
back      running   Up About a minute (healthy)
front     running   Up About a minute
migrate   exited    Exited (0) About a minute ago
```

`Exited (0)` 表示成功：0 是一个程序顺利结束时的退出码。然后打开网站。版本号显示 `dev`：没有任何地方设置 `APP_VERSION`，所以使用代码自己的默认值。

📍 **http://localhost:3000**

![开发环境的首页](../img/28-dev-home.png)

| 地址 | 谁在回答 |
| --- | --- |
| http://localhost:3000 | front：网站 |
| http://localhost:8000/api/v1/health?db=1&storage=1 | 直接访问 back：`{"status":"ok",…,"database":{"status":"ok",…},"storage":{"status":"ok"}}` |
| `127.0.0.1:3307` | 实验环境共用的 MySQL，不属于开发环境：给 SQL 客户端用，用户 `app_dev`，密码 `dev-password`，数据库 `app_dev` |
| `127.0.0.1:9000` | 实验环境共用的 MinIO 的 S3 API：给 S3 工具用，key `app-dev`，secret `dev-secret-key`，存储桶 `app-dev-media` |

开发环境自己只发布 3000 和 8000 两个端口。

在浏览器里打开 back 的健康检查回答，是证明整条链路都正常的最快办法：

📍 **http://localhost:8000/api/v1/health?db=1&storage=1**

![back 的健康检查回答：数据库和存储都正常](../img/42-dev-health.png)

1. **database**：`ok`，已应用 2 个迁移：`bootstrap.py dev` 创建了 `app_dev`，`migrate` 填好了它，back 能打开它。
2. **storage**：`ok`：`bootstrap.py dev` 创建了 `app-dev-media`，back 能用自己的 key 打开它。

`?db=1&storage=1` 让 back 检查这两项；不带它们时，back 只说明自己在响应。如果这里出现 `"status":"error"`，它会指出哪一项失败了：在 `devops-lab/` 中再运行一次 `python bootstrap.py dev`，并去看 `docker compose logs migrate`。

> **速查 — 第 2 步**
> - 🧰 **之前**：在 `devops-lab/` 中运行 `docker compose up -d mysql minio`，然后 `python bootstrap.py dev`
> - ▶️ **启动**：在 `repos/` 中运行 `docker compose up -d`；第一次大约一分钟
> - 🔎 **检查**：`docker compose ps -a`：`back` 和 `front` 为 `running`；`migrate` 为 `Exited (0)`
> - 🌐 **打开**：http://localhost:3000 · back 在 http://localhost:8000/api/v1/health
> - ✅ **记住**：`migrate` 停止是正常的；非零的退出码则不正常（第 5 步）

---

## 第 3 步 — 文件的地图

```yaml
name: app-dev                       # 项目：容器 app-dev-*，网络 app-dev_default

x-db-url: &db-url mysql://app_dev:dev-password@mysql:3306/app_dev

services:
  migrate:   …                      # 迁移，运行一次
  back:      …                      # API
  front:     …                      # 网站

networks:
  default:                          # 这组容器自己的网络
  db:  …                            # app-db，共用 MySQL 的网络（external）
  s3:  …                            # app-s3，共用 MinIO 的网络（external）
```

- **`name: app-dev`** 给每个容器加上前缀 `app-dev-`，并给这组容器一个自己的网络 `app-dev_default`。在这个网络上，front 在 `back` 找到 back，和预发布环境完全一样。
- **`x-db-url: &db-url …`** 是一个 YAML **锚点**：一个值只写一次，并起一个名字。下面的 `*db-url` 在 `migrate` 和 `back` 中重复使用它，所以两者对数据库地址的理解永远不会不一致。Compose 会忽略以 `x-` 开头的键：它们只是用来存放这样的值。
- **`networks:`** 加上实验环境共用服务的两个网络 `app-db` 和 `app-s3`，并写明 `external: true`：开发环境使用它们，但从不创建或删除它们（[实验环境的引擎](COMPOSE.zh.md)第 8 步）。在这两个网络上，back 在 `mysql` 找到 MySQL，在 `s3` 找到 MinIO，名字和预发布环境一样。
- **没有 `volumes:`**：这组容器自己不保存任何数据。数据库在共用 MySQL 的卷里，文件在共用 MinIO 的卷里，你的代码留在 `repos/` 中。

这些设置和预发布环境使用的一样，名字也一样：back 用 `DATABASE_URL`、`S3_ENDPOINT`、`S3_BUCKET`、`S3_ACCESS_KEY`、`S3_SECRET_KEY`；front 用 `API_BASE`、`APP_ENV`、`BRAND_NAME`、`PORT`。只有它们的值不同。代码分辨不出自己运行在开发环境中，除了通过 `APP_ENV`，而它只是把它显示出来。

> **速查 — 第 3 步**
> - 🗺️ **三个服务**：`migrate`、`back`、`front`；没有卷；两个外部网络
> - ⚓ **`&db-url` / `*db-url`**：一个值，写一次，用两次
> - ✅ **记住**：设置名和预发布环境相同；只有值不同

---

## 第 4 步 — 数据库和存储：由 `bootstrap.py` 创建

开发环境没有自己的 MySQL 和 MinIO：它和预发布环境、各个实验室一样，使用实验环境共用的那两个（`applab-mysql`、`applab-minio`，[实验环境的引擎](COMPOSE.zh.md)第 6 步和第 7 步）。它在那里需要的东西，一个数据库和一个存储桶以及它们的用户，不是由开发环境创建的：由 `devops-lab/bootstrap.py` 创建，就像 Terraform 为预发布环境和各个实验室所做的那样。

![共用服务，各自的门：开发环境只能打开自己的数据](../diagrams/dev-06-own-door.zh.svg)

共用服务器并不意味着共用数据：每个环境都有自己的数据库和存储桶，以及自己的用户和 key，它们打不开别的任何东西。

`python bootstrap.py dev`（在 `devops-lab/` 中）用 `docker exec` 在共用容器**里面**运行两组命令（[搭建 GitLab](BOOTSTRAP.zh.md)第 8 步）。在 MySQL 中，以 `root` 身份：

```sql
CREATE DATABASE IF NOT EXISTS app_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'app_dev'@'%' IDENTIFIED BY 'dev-password';
GRANT ALL ON app_dev.* TO 'app_dev'@'%';
```

| 行 | 含义 |
| --- | --- |
| `CREATE DATABASE IF NOT EXISTS app_dev` | 数据库，只在它不存在时创建 |
| `CREATE USER IF NOT EXISTS 'app_dev'@'%'` | 用户 `app_dev`，密码 `dev-password`，允许从任何容器连接（`%`） |
| `GRANT ALL ON app_dev.*` | 这个用户在 `app_dev` 中什么都能做，在其他数据库中什么都不能做 |

在 MinIO 中，用它的命令行工具 `mc`，以别名 `local`（root 登录）：

```sh
mc mb --ignore-existing local/app-dev-media
mc admin policy create local app-dev-media /tmp/app-dev-media.json
mc admin user add local app-dev dev-secret-key
mc admin policy attach local app-dev-media --user app-dev
```

- `mc mb --ignore-existing`：创建存储桶，已经存在时就不创建。
- 策略 `app-dev-media`：列出存储桶 `app-dev-media`，读取、写入和删除其中的文件；别的什么都不行。
- `mc admin user add`：用户 `app-dev`（它的 access key），secret 为 `dev-secret-key`。
- `mc admin policy attach … --user app-dev`：把策略交给这个用户。

它会打印：

```
Dev environment (database app_dev, bucket app-dev-media)
  database app_dev and user app_dev: ready
  bucket app-dev-media and user app-dev: ready
```

**再运行一次：什么都不会改变。** 每一行要么写着“不存在时才做”（`IF NOT EXISTS`、`--ignore-existing`），要么把同样的值再设置一次。一条可以运行任意多次、结果都相同的命令，叫做**幂等**的。如果共用的 MySQL 停止了或还在启动，它会打印 `skipped`，并说明要启动什么。

**为什么放在 `bootstrap.py` 里，而不是开发环境里？** 创建数据库、存储桶或用户是管理员的工作：需要共用服务的 root 登录。`docker exec` 使用容器本来就持有的登录（`applab-mysql` 里面的 `MYSQL_ROOT_PASSWORD`，`applab-minio` 里面的别名 `local`），所以没有任何密码经过这个脚本，开发环境也从来看不到密码：back 和 front 只拿到开发环境的用户和 key。真实项目就是这样做的：由管理员，或者像预发布环境那样由 Terraform，一次性创建开发数据库，开发者只拿到它的用户。

**为什么 `dev-password` 和 `dev-secret-key` 是明文？** 它们是假的值，就像 back 流水线使用的那些（`back/docker/ci.env`）。这个用户只能打开 `app_dev`，这个 key 只能打开 `app-dev-media`，两者都不保存真实数据。永远不要把 `.env` 或 GitLab 里的值复制到开发环境的文件中。

> **速查 — 第 4 步**
> - 🐬 **数据库**：共用 MySQL 上的 `app_dev`，用户 `app_dev`（`dev-password`），由 `python bootstrap.py dev` 创建
> - 🪣 **存储桶**：`app-dev-media`，用户 `app-dev`（`dev-secret-key`），以及只开放这个存储桶的策略
> - 🔑 **root 登录**：只在共用容器里面使用；开发环境从来看不到它们
> - ✅ **记住**：`bootstrap.py dev` 是幂等的：想运行多少次都可以

---

## 第 5 步 — 迁移，运行一次

```yaml
  migrate:
    build: ./back
    image: app-dev-back
    command: ["php", "bin/migrate.php"]
    environment:
      DATABASE_URL: *db-url
    volumes:
      - ./back:/app
    networks: [db]
    restart: "no"
```

- **`build: ./back` + `image: app-dev-back`**：构建 `back/Dockerfile`，把结果命名为 `app-dev-back`。服务 `back` 使用同一个名字但没有 `build:`，所以镜像只为两者构建**一次**。
- **`command`** 用[back 仓库指南](BACK.zh.md)第 5 步中的迁移脚本，替换镜像自己的命令（启动网页服务器）。它按文件名顺序应用 `back/migrations/` 中数据库还没见过的 SQL 文件，然后退出：一切顺利时退出码为 `0`，出错时为 `1` 或 `2`。
- **没有 `depends_on`**：数据库 `app_dev` 和它的用户已经存在（第 4 步）。如果它们不存在，脚本会等数据库大约 45 秒，然后以 `the database does not answer.` 和退出码 2 停止。
- **`networks: [db]`**：只有数据库的网络，它在那里访问 `mysql:3306`。
- **`restart: "no"`**：运行结束的脚本不会被重启。

它在每次 `docker compose up -d` 时都会运行；没有新内容时，它会说 `Nothing to migrate: the database is up to date (2 applied).`。back 会等它：

```yaml
    depends_on:
      migrate:
        condition: service_completed_successfully
```

`service_completed_successfully` 的意思是“已经以退出码 0 停止”。如果一个迁移失败，`docker compose up -d` 会停下并显示 `service "migrate" didn't complete successfully: exit 1`，`docker compose logs migrate` 会说明是哪个文件、为什么失败。全新启动时，back 和 front **不会**启动。如果它们已经在运行，它们会继续运行，用的是旧的表结构：先修好迁移再继续。这就是预发布环境和实验室的规则，规模小一些而已：新代码从不在旧的表结构上启动。

> **速查 — 第 5 步**
> - 🧱 **migrate**：`php bin/migrate.php`，然后退出；每次 `up -d` 都会运行
> - 🔗 **back 会等** `migrate`：`service_completed_successfully` = 退出码 0
> - ✅ **记住**：迁移失败会中止启动；去看 `docker compose logs migrate`

---

## 第 6 步 — back：你的文件夹盖在镜像之上

```yaml
  back:
    image: app-dev-back
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      DATABASE_URL: *db-url
      S3_ENDPOINT: http://s3:9000
      S3_BUCKET: app-dev-media
      S3_ACCESS_KEY: app-dev
      S3_SECRET_KEY: dev-secret-key
    volumes:
      - ./back:/app
    ports:
      - "127.0.0.1:8000:80"
    depends_on: …                   # migrate (Step 5)
    networks: [default, db, s3]
```

![back：你的文件夹，挂载在镜像之上](../diagrams/dev-03-back-mount.zh.svg)

镜像在 `/app` 中已经有一份代码副本，是构建时做的。**`./back:/app`** 把你的文件夹 `repos/back` 挂载到同一个位置：容器现在看到的是你的文件，副本被遮在下面。这叫做**绑定挂载**（bind mount）：没有复制，同一批文件从两边看。

镜像仍然提供其他一切：PHP 8.3、`pdo_mysql` 扩展、健康检查，以及在 80 端口启动 PHP 网页服务器的命令。这个服务器**每个请求**都会读取 PHP 文件，所以 `back/src` 中的修改在下一个请求就生效，不用重启。

**`networks: [default, db, s3]`**：back 是唯一同时在这三个网络上的服务。在 `default` 上 front 访问它；在 `app-db` 上它用 `mysql:3306`（写在 `DATABASE_URL` 中）访问共用的 MySQL；在 `app-s3` 上它用 `http://s3:9000` 访问共用的 MinIO。这些就是预发布环境的 back 使用的地址：在网络内部，服务用它自己的端口访问，不管它在你的电脑上发布成什么。`127.0.0.1:8000:80` 把 back 发布到你的电脑上，给 `curl` 和浏览器用；front 不需要它。

什么时候需要重新构建镜像？只有 `back/Dockerfile` 改变时，比如新的 PHP 扩展：`docker compose up -d --build`。

> **速查 — 第 6 步**
> - 📂 **./back:/app**：你的文件夹盖在镜像的副本之上
> - ⚡ **立即生效**：PHP 每个请求都读取文件；不用重启
> - 🔁 **重新构建**：只在 `back/Dockerfile` 改动之后：`docker compose up -d --build`
> - ✅ **记住**：在网络内部，服务之间用它们自己的端口通信（`mysql:3306`、`s3:9000`、`back:80`）

---

## 第 7 步 — front：一个让它重启的循环

```yaml
  front:
    image: node:24.24.0-alpine
    init: true
    working_dir: /app
    command:
      - sh
      - -c
      - |
        snap() { find . \( -name .git -o -name node_modules \) -prune -o -name '*.js' -type f -exec stat -c '%n %Y' {} + | md5sum; }
        while :; do
          node server.js & pid=$$!
          s=$$(snap)
          while [ "$$(snap)" = "$$s" ]; do sleep 1; done
          echo "change seen, restarting the front"
          kill $$pid; wait $$pid
        done
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      API_BASE: http://back/api/v1/
      PORT: "3000"
    volumes:
      - ./front:/app
```

front 没有需要安装的依赖，所以它运行在普通的 `node:24.24.0-alpine` 镜像上，你的文件夹挂载在 `/app`。和 PHP 不同，Node 只在启动时读取 `server.js` 和 `lib/render.js` **一次**：要看到修改，front 必须重启。

Node 有一个专门的参数 `node --watch`，每当有**文件事件**时就重启。它在这里不起作用：Docker Desktop 不会把 Windows 文件夹的文件事件传进 Linux 容器。文件在容器里确实变了，但没有人收到通知。所以命令是一个自己去查看的小 shell 循环：

![front 自己重启：一个比较文件时间的循环](../diagrams/dev-04-front-watch.zh.svg)

| 行 | 含义 |
| --- | --- |
| `snap() { … }` | 一个函数：每个 `.js` 文件的名字和修改时间（跳过 `.git` 和 `node_modules`），由 `md5sum` 变成一个简短的指纹 |
| `node server.js & pid=$!` | 在后台启动 front，记下它的进程号 |
| `s=$(snap)` | 启动时的指纹 |
| `while [ "$(snap)" = "$s" ]; do sleep 1; done` | 每秒重新计算一次指纹；不一样时就离开这个循环 |
| `kill $pid; wait $pid` | 停止 front，等它完全退出。外层的 `while :` 会再次启动它 |
| `$$` | 同样是留给容器里的 shell 的普通 `$`，不是给 Compose 的 |
| `init: true` | 在循环前面放一个很小的 init 进程。这样 `docker compose stop` 会立刻停止循环和 Node，而不是等 10 秒 |

`docker compose logs front` 显示每一次重启：

```
front-1  | front dev listening on 3000, API_BASE=http://back/api/v1/
front-1  | change seen, restarting the front
front-1  | front dev listening on 3000, API_BASE=http://back/api/v1/
```

`API_BASE: http://back/api/v1/` 是预发布环境使用的值：front 在这组容器的网络上用服务名询问 back。front 会等 back 健康之后才启动。

> **速查 — 第 7 步**
> - 🔄 **循环**：每秒计算一次 `.js` 文件的指纹 → 变了就重启 Node
> - 🚫 **node --watch**：Windows 文件夹的文件事件进不了容器
> - 🛑 **init: true**：快速、干净地停止
> - ✅ **记住**：保存后大约 1 秒修改生效；刷新页面

---

## 第 8 步 — 日常工作

### 修改代码，看到效果

1. 修改 `repos/front/lib/render.js`（一段文字）或 `repos/back/src/app.php`（一个回答），然后保存。
2. 刷新 http://localhost:3000 或 back 的地址。back 立即生效；front 大约一秒后生效。
3. 一切正常后：运行测试（见下文），在 `dev` 上提交，推送。流水线会在预发布环境上证明它。

要做什么，取决于你改的是哪个文件：

![我改了一个文件：怎样才能看到效果？](../diagrams/dev-07-after-a-change.zh.svg)

文档页面端到端都能用：一次上传经过 front 到达 back，进入存储桶 `app-dev-media`，并写入数据库 `app_dev` 的 `documents` 表。

📍 **http://localhost:3000/documents**

![开发环境的文档页面](../img/29-dev-documents.png)

### 试试表单：back 的检查

在文档页面的某一行上点击 **Edit**：

📍 **http://localhost:3000/documents/3/edit**

![一个文档的编辑页面](../img/43-dev-edit.png)

1. **Title**：修改标题，最多 200 个字符。
2. **New file (optional)**：留空就保留原文件，选择一个文件就替换它。
3. **Save**：front 把表单交给 back，back 检查它并回答；页面带着一条消息回来。

发送一个 back 会拒绝的东西，比如一个从 `.zip` 改名为 `.png` 的文件（[front 仓库指南](FRONT.zh.md)第 12 步练习 5）。back 读取真实的类型，拒绝它，front 显示它的消息：

📍 **http://localhost:3000/documents?error=type_not_allowed**

![back 拒绝了这个文件：文档页面上的消息](../img/44-dev-error.png)

1. **消息**：地址里只传一个代码（`?error=type_not_allowed`）；句子来自 `front/lib/render.js`。这和预发布环境运行的是同一个检查、同一份代码：开发环境拒绝的东西，预发布环境也会拒绝。

### 在运行中的容器里运行测试

`docker compose exec <服务> <命令>` 在一个运行中的容器里执行命令，使用它的文件和设置：

```powershell
docker compose exec back php tests/run.php
```
```powershell
docker compose exec front node --test tests/*.test.js
```

back 每项检查打印一行，每行以 `ok` 开头（共 55 行）；front 的结尾是 `# pass 23` 和 `# fail 0`。容器里运行的是 Node 24，所以即使你的电脑上是别的 Node 版本，甚至没有 Node，也能运行。

back 的**冒烟测试**对开发数据库和存储桶走一遍完整的文档 API，结束后会自己清理：

```powershell
docker compose exec back php bin/smoke.php
```

它的结尾是 `Everything works.`。

### 添加一个迁移

1. 添加 `repos/back/migrations/003_<内容>.sql`。
2. 运行 `docker compose up -d`：`migrate` 会再次运行并应用它。或者只运行迁移：`docker compose run --rm migrate`。
3. `docker compose logs migrate` 显示应用了什么。

### 查看数据

数据在实验环境共用的服务上，所以要通过它们的容器 `applab-mysql` 和 `applab-minio`，以开发环境的用户身份查看。数据库 `app_dev` 中的行（密码 `dev-password`）：

```powershell
docker exec -it applab-mysql mysql -u app_dev -p app_dev
```

在 `mysql>` 提示符下输入 `SELECT id, title, file_name FROM documents;`，然后输入 `exit`。用户 `app_dev` 只看得到自己的数据库：`USE app_staging;` 会回答 `Access denied`。

存储桶 `app-dev-media` 中的文件，用 MinIO 的命令行工具 `mc`，它在实验环境的 MinIO 容器里以 `local` 这个名字认识这个 MinIO：

```powershell
docker exec applab-minio mc ls --recursive local/app-dev-media
```

```
[2026-12-01 11:03:42 UTC]    82B STANDARD documents/2dc97db4f1efb6595d1145abb4d6e5ab
[2026-12-01 11:03:42 UTC]  14KiB STANDARD documents/a679bf7c3c178286e149a2c98091dd99
```

如果 `mc` 回答说不认识 `local`，就用容器里已有的 root 登录信息设置一次：`docker exec applab-minio sh -c 'mc alias set local http://127.0.0.1:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"'`。

文件的名字是随机的：原始文件名存在表里，和[back 仓库指南](BACK.zh.md)第 4 步一样。

### 查看日志

```powershell
docker compose logs -f front back
```

`-f` 持续显示新的日志行；Ctrl+C 只是停止显示，不会停止这组容器。

> **速查 — 第 8 步**
> - ✏️ **修改**：保存 → 刷新；一切正常后在 `dev` 上提交
> - 🧪 **测试**：`docker compose exec back php tests/run.php` · `docker compose exec front node --test tests/*.test.js`
> - 🧱 **迁移**：在 `back/migrations/` 中新建文件 → `docker compose up -d`
> - 🔎 **数据**：行用 `docker exec -it applab-mysql mysql -u app_dev -p app_dev` · 文件用 `docker exec applab-minio mc ls --recursive local/app-dev-media`
> - ✅ **记住**：`exec` 在容器里运行：和这组容器相同的 Node、相同的 PHP、相同的设置

---

## 第 9 步 — 停止、重置、重新构建

![每个命令保留什么](../diagrams/dev-05-lifecycle.zh.svg)

```powershell
docker compose stop
```
```powershell
docker compose down
```
```powershell
docker exec -it applab-mysql mysql -uroot -p -e "DROP DATABASE app_dev"
docker exec applab-minio mc rm --recursive --force local/app-dev-media
python ..\bootstrap.py dev
docker compose up -d
```

- `stop` 停止容器；`docker compose up -d`（或 `start`）让它们原样重新启动。
- `down` 删除容器和这组容器的网络 `app-dev_default`。数据留在原处，在共用的服务上：下一次 `up -d` 会看到同样的文档。
- **重置**（第三块）：以 `root` 身份删除数据库 `app_dev`（它会要求输入 `devops-lab/.env` 中的密码 `MYSQL_ROOT_PASSWORD`），然后清空存储桶 `app-dev-media`（`mc rm --recursive --force` 删除其中的文件，保留存储桶本身）。`python ..\bootstrap.py dev` 重新创建数据库（脚本在上一级文件夹 `devops-lab/` 中），然后 `up -d` 填好表结构（`migrate`），并看到一个空存储桶。当开发数据处于你不想要的状态时使用它。
- `down -v` 不会比 `down` 多删除任何东西：这组容器没有卷。
- `up -d --build` 重新构建 back 的镜像，在 `back/Dockerfile` 改动之后使用。

它们都不会碰你的代码、预发布环境或 demo 实验室：开发环境的容器以 `app-dev` 开头，它的数据库是 `app_dev`，存储桶是 `app-dev-media`。永远不要在 `devops-lab/` 中运行 `docker compose down -v`：在那里它会删除共用的卷，连同每个环境的数据。

> **速查 — 第 9 步**
> - ⏸️ **stop**：全部保留 · **down**：容器删除，数据保留（在共用的服务上）
> - 🧹 **重置**：以 root 身份 `DROP DATABASE app_dev`，`mc rm --recursive --force local/app-dev-media`，`bootstrap.py dev`，`up -d`
> - 🔁 **up -d --build**：只在 `back/Dockerfile` 改动之后
> - ✅ **记住**：你的代码从不在卷里；这里的任何命令都不会让它丢失

---

## 第 10 步 — 自己动手试试

在 `repos/` 中的 PowerShell 里运行，开发环境要先启动。

1. **看 back 立即变化。** 在 `repos/back/src/app.php` 中，找到简单健康检查回答（第一个）里的 `'status' => 'ok'`，改成 `'ok-live'`。打开 http://localhost:8000/api/v1/health ：它立刻显示 `"status":"ok-live"`。再改回去。
2. **看 front 重启。** 在 `repos/front/lib/render.js` 中，把 `<h1>Documents</h1>` 改成 `<h1>Documents (live)</h1>`。运行 `docker compose logs front`：出现一行 `change seen`。刷新 http://localhost:3000/documents 。再改回去。
3. **上传，然后找到文件两次。** 在 http://localhost:3000/documents 上传一个小文本文件。用第 8 步的 `mysql` 命令找到它的行，用 `mc` 命令找到它的文件。
4. **故意弄坏一个迁移。** 添加 `repos/back/migrations/999_broken.sql`，内容为 `THIS IS NOT SQL;`，然后运行 `docker compose up -d`。它会停下并显示 `service "migrate" didn't complete successfully: exit 1`；`docker compose logs migrate` 的结尾是 `migration 999_broken failed: SQLSTATE[42000]: Syntax error…`，`docker compose ps -a` 显示 `migrate` 为 `Exited (1)`。删除这个文件，再运行一次 `docker compose up -d`：一切恢复正常。
5. **重置。** 执行第 9 步的重置。`bootstrap.py dev` 对重新创建的数据库显示 `ready`，文档页面是空的，`docker compose logs migrate` 显示两个迁移又被应用了一次。
6. **敲敲邻居的门。** 运行 `docker exec -it applab-mysql mysql -u app_dev -p app_staging`（密码 `dev-password`）。它回答 `ERROR 1044 (42000): Access denied for user 'app_dev'@'%' to database 'app_staging'`：开发环境的用户只能打开自己的数据库。

---

## 第 11 步 — 术语

| 术语 | 含义 | 在这个文件中 |
| --- | --- | --- |
| 绑定挂载（bind mount） | 在容器里看到你电脑上的一个文件夹，不做复制 | `./back:/app`、`./front:/app` |
| 卷（volume） | 由 Docker 管理、重启后仍然保留的存储位置 | 这里没有：数据在共用的 `applab_mysql_data` 和 `applab_minio_data` 中 |
| 健康检查 | Docker 运行的一条命令，用来知道一个服务是否就绪 | back 的 `/api/v1/health`，来自它的镜像 |
| `depends_on` + `condition` | 等另一个服务健康或顺利结束之后，才启动这个服务 | `service_healthy`、`service_completed_successfully` |
| 退出码 | 程序停止时返回的数字；0 表示成功 | `migrate`：`Exited (0)` |
| 一次性服务 | 完成工作后就停止的服务 | `migrate` |
| 幂等 | 可以运行任意多次，结果都相同 | `bootstrap.py dev`：`CREATE … IF NOT EXISTS`、`mc mb --ignore-existing` |
| 外部网络 | 由另一个 Compose 文件创建、用 `external: true` 加入的网络 | `app-db`、`app-s3` |
| YAML 锚点 | 一个值写一次（`&name`），再重复使用（`*name`） | `&db-url` |
| `$$` | 一个交给容器的普通 `$`，Compose 不读取它 | `$$!`、`$$(snap)` |
| 文件事件 | 系统告诉程序“这个文件变了” | `node --watch` 等待的东西 |
| `exec` | 在运行中的容器里执行命令 | `docker compose exec back php tests/run.php` |

---

## 第 12 步 — 每个初学者都会犯的错误

| 现象 | 原因 | 解决办法 |
| --- | --- | --- |
| `no configuration file provided: not found` | 命令在一个没有 Compose 文件的文件夹里运行 | `cd repos`，或者加上 `-f repos/docker-compose.yml` |
| `docker compose ps` 列出了 `applab-gitlab`、runner、MinIO 和 MySQL | 命令在 `devops-lab/` 中运行：那是实验环境自己的 `compose.yml` | 先 `cd repos`。永远不要在那里运行 `down -v`：它会删除 GitLab 的数据（[实验环境的引擎](COMPOSE.zh.md)） |
| 3000 或 8000 端口报 `port is already allocated` | 电脑上有别的程序占用了这个端口（front 指南里遗留的 `front-try`……） | 停掉它，或者修改文件里端口左边的数字 |
| `network app-db declared as external, but could not be found` | 实验环境的共用服务从未启动过，或者已被删除 | 在 `devops-lab/` 中运行 `docker compose up -d mysql minio` 和 `python bootstrap.py dev`，然后在这里运行 `docker compose up -d` |
| `service "migrate" didn't complete successfully: exit 2`，它的日志以 `the database does not answer.` 结束 | 数据库 `app_dev` 或它的用户不存在（新电脑，或者重置之后没有运行 `bootstrap.py dev`），或者共用的 MySQL 停止了 | 在 `devops-lab/` 中运行 `docker compose up -d mysql minio`、`python bootstrap.py dev`；然后在这里运行 `docker compose up -d` |
| `service "migrate" didn't complete successfully: exit 1` | 一个迁移失败了 | `docker compose logs migrate`，修好 SQL 文件，`docker compose up -d` |
| back 的健康检查显示 `"storage":{"status":"error"}` | 存储桶 `app-dev-media` 或用户 `app-dev` 不存在，或者 MinIO 停止了 | 在 `devops-lab/` 中运行 `docker compose up -d minio`、`python bootstrap.py dev` |
| 修改 `render.js` 后看不到变化 | front 在保存后大约 1 秒才重启，而浏览器在你刷新之前一直显示旧页面 | 等一秒，刷新；`docker compose logs front` 会显示 `change seen` |
| 修改 `back/Dockerfile` 后看不到变化 | 镜像只构建一次 | `docker compose up -d --build` |
| 上传的文档不见了 | 开发数据被重置了（第 9 步），或者有人在 `devops-lab/` 中运行了 `docker compose down -v`，它会删除共用的卷 | 重置之后这是正常的；永远不要在 `devops-lab/` 中运行 `down -v` |
| http://localhost:9001 或 MinIO 控制台打不开 | 这个 MinIO 版本没有网页控制台 | `docker exec applab-minio mc ls --recursive local/app-dev-media` |
| `npm test` 在你的电脑上失败，在容器里却通过 | 你的电脑运行的是较旧的 Node（20），在 Windows 上它不认识 `tests/*.test.js` | 在容器里运行测试（第 8 步） |
| 开发网站显示了预发布环境的数据 | 不可能：开发环境的用户只能打开 `app_dev`，开发环境的 key 只能打开 `app-dev-media` | 检查地址：http://localhost:3000 ，而不是 https://staging.localhost |

---

## 第 13 步 — 完整的文件

`repos/docker-compose.yml`，即实验环境中的样子。它不在任何仓库里：从这里复制它，就能在另一台电脑上、挨着 `back` 和 `front` 的克隆启动一个开发环境，前提是那里也有一份实验环境：它需要实验环境共用的 MySQL 和 MinIO 正在运行，并且已经用 `python bootstrap.py dev` 创建了开发环境的数据库和存储桶。文件里的注释是英文的，和实验环境的其他文件一样。

```yaml
# Development environment of the demo app: the front and the back run from their source folders (edit a file, see
# the change). Their data lives on the lab's shared services, like staging's and the lab demo's: the database app_dev
# on the shared MySQL (applab-mysql) and the bucket app-dev-media in the shared MinIO (applab-minio), each with its own
# user that can open nothing else. It changes nothing of GitLab, staging or the lab demo.
#
#   Before:  in devops-lab/, docker compose up -d mysql minio   (the shared services)
#            then python bootstrap.py dev                     (creates app_dev and app-dev-media; safe to run again)
#   Start:   docker compose up -d                 (in repos/)
#   Open:    http://localhost:3000                the front
#            http://localhost:8000/api/v1/health  the back, directly
#   Files:   docker exec applab-minio mc ls --recursive local/app-dev-media   (the alias local is ready in that container)
#   Logs:    docker compose logs -f front back
#   Stop:    docker compose down                  (the data stays on the shared services)
#   Reset:   drop the database app_dev, empty the bucket app-dev-media, run python bootstrap.py dev (see docs/local/DEV.md)
#
# Dummy values for the dev user and key (dev-password, dev-secret-key): this stack is local and holds no real data.
# It never sees a root password: the database, the bucket and their users are made by devops-lab/bootstrap.py.
name: app-dev

x-db-url: &db-url mysql://app_dev:dev-password@mysql:3306/app_dev

services:
  # Applies the pending migrations of back/migrations, then stops. Runs again at every `docker compose up`,
  # and does nothing when the database is up to date.
  migrate:
    build: ./back
    image: app-dev-back
    command: ["php", "bin/migrate.php"]
    environment:
      DATABASE_URL: *db-url
    volumes:
      - ./back:/app
    networks: [db]
    restart: "no"

  # The back, from back/ (the image of back/Dockerfile, with the source folder mounted over it). PHP reads the files at
  # every request: a change in back/src is live at once, no restart.
  back:
    image: app-dev-back
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      DATABASE_URL: *db-url
      S3_ENDPOINT: http://s3:9000
      S3_BUCKET: app-dev-media
      S3_ACCESS_KEY: app-dev
      S3_SECRET_KEY: dev-secret-key
    volumes:
      - ./back:/app
    ports:
      - "127.0.0.1:8000:80"
    depends_on:
      migrate:
        condition: service_completed_successfully
    networks: [default, db, s3]

  # The front, from front/ (no dependency to install). It asks the back on this stack's network, like on staging.
  # It restarts by itself about a second after a .js file changes. `node --watch` would not see the change: Docker
  # Desktop does not pass the file events of a Windows folder into the container, so this loop compares file times.
  front:
    image: node:24.24.0-alpine
    init: true
    working_dir: /app
    command:
      - sh
      - -c
      - |
        snap() { find . \( -name .git -o -name node_modules \) -prune -o -name '*.js' -type f -exec stat -c '%n %Y' {} + | md5sum; }
        while :; do
          node server.js & pid=$$!
          s=$$(snap)
          while [ "$$(snap)" = "$$s" ]; do sleep 1; done
          echo "change seen, restarting the front"
          kill $$pid; wait $$pid
        done
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      API_BASE: http://back/api/v1/
      PORT: "3000"
    volumes:
      - ./front:/app
    ports:
      - "127.0.0.1:3000:3000"
    depends_on:
      back:
        condition: service_healthy

networks:
  default:
  # The shared services' private networks, created by devops-lab/compose.yml.
  db:
    name: app-db
    external: true
  s3:
    name: app-s3
    external: true
```

---

## 第 14 步 — 一页看懂开发环境

**地址**

| 是什么 | 在哪里 |
| --- | --- |
| 网站 | http://localhost:3000 |
| back 及其健康检查 | http://localhost:8000/api/v1/health?db=1&storage=1 |
| 开发数据库 | 共用 MySQL 上的 `app_dev`，`127.0.0.1:3307`，用户 `app_dev` / `dev-password` |
| 开发存储桶 | 共用 MinIO 中的 `app-dev-media`，`127.0.0.1:9000`，key `app-dev` / `dev-secret-key` |

**命令**（除非另有说明，都在 `repos/` 中运行）

| 我想…… | 命令 |
| --- | --- |
| 启动共用服务并创建开发数据（一次，在 `devops-lab/` 中） | `docker compose up -d mysql minio` · `python bootstrap.py dev` |
| 启动开发环境 | `docker compose up -d` |
| 看正在运行什么 | `docker compose ps -a` |
| 持续查看日志 | `docker compose logs -f front back` |
| 运行测试 | `docker compose exec back php tests/run.php` · `docker compose exec front node --test tests/*.test.js` |
| 走一遍 API | `docker compose exec back php bin/smoke.php` |
| 应用一个新迁移 | `docker compose up -d`（或 `docker compose run --rm migrate`） |
| 改了 Dockerfile 之后重新构建 | `docker compose up -d --build` |
| 查看数据行 | `docker exec -it applab-mysql mysql -u app_dev -p app_dev` |
| 查看文件 | `docker exec applab-minio mc ls --recursive local/app-dev-media` |
| 停止，保留一切 | `docker compose stop` |
| 删除容器，保留数据 | `docker compose down` |
| 从空数据开始 | 第 9 步的重置 |

**修改之后**（第 8 步）：PHP → 刷新 · `.js` → 等 1 秒再刷新 · 迁移 → `up -d` · Dockerfile → `up -d --build` · `docker-compose.yml` → `up -d`。

> **速查 — 开发环境的三条规则**
> - 🧪 **在这里试，在预发布环境证明**：开发环境是给你用的；流水线才是证明
> - 🚪 **它自己的门**：用户 `app_dev`，key `app-dev`；它永远碰不到预发布环境或实验室的数据
> - ✅ **记住**：永远不要在 `devops-lab/` 中运行 `docker compose down -v`；在 `repos/` 中它不会比 `down` 多删除任何东西

---

## 在真实项目中

真实的团队会把这个文件**放进一个仓库**：如果 front 和 back 在一起，就放在应用自己的仓库里；或者放在一个小的 `dev-env` 仓库里，由它克隆其他仓库，让每个开发者用一条命令启动同样的一组容器。它通常还会加上一个邮件捕获工具、一个假的身份提供方，或者启动时加载的种子数据，以及一个 `.env.example`，列出每个开发者可以修改的少数几个值。这个文件里的思路原封不动地适用：和预发布环境、生产环境相同的设置名，代码挂载而不是复制，应用启动前先运行迁移，用健康检查按顺序启动，假的密钥从不离开电脑，在共用服务上有自己的数据库和存储桶，以及一种快速重置数据的方法。
