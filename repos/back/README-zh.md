# back（演示）

[English](README.md) · **中文**

一个很小的 PHP 8.3 API，在本地 DevOps 实验环境中代替真实的 back。没有框架，没有依赖。它掌管数据：MySQL 中的记录，以及该环境 S3 存储桶中的文件。调用它的是 front；浏览器从不调用它。

## 路由

| 路由 | 回答 |
| --- | --- |
| `GET /api/v1/health` | `{"status":"ok","version":"sha-…"}`：进程在响应 |
| `GET /api/v1/health?db=1&storage=1` | 同上，并说明数据库（已迁移）和存储桶是否有响应；没有则返回 `503` |
| `GET /api/v1/hello` | 消息、环境、品牌名、版本、数据库的状态 |
| `POST /api/v1/visits` | 记录一次访问，返回总数 |
| `GET /api/v1/documents` | 文档列表，最新的在前 |
| `POST /api/v1/documents` | 创建一个文档：一个 `title` 和一个 `file`（multipart 表单） |
| `GET /api/v1/documents/<id>` | 一个文档 |
| `POST` 或 `PUT /api/v1/documents/<id>` | 修改它的标题、文件，或两者 |
| `DELETE /api/v1/documents/<id>` | 删除它，连同文件 |
| `GET /api/v1/documents/<id>/file` | 下载文件（总是 `attachment`、`nosniff`） |

错误的形式是 `{"status":"error","code":"title_required","message":"…"}`：程序读取 `code`。

上传：标题 1 到 200 个字符，文件最大 5 MB，PNG、JPEG、GIF、PDF 或纯文本。类型从文件内容中读取，从不看文件名。

## 设置（环境变量，启动时读取）

| 变量 | 例子 | 没有它时 |
| --- | --- | --- |
| `DATABASE_URL` | `mysql://app:secret@db:3306/app` | API 照样回答，数据库相关的路由回答 `no_database` |
| `S3_ENDPOINT`、`S3_BUCKET`、`S3_ACCESS_KEY`、`S3_SECRET_KEY` | `http://s3:9000`、`app-staging-media`…… | 文件相关的路由回答 `no_storage` |
| `APP_ENV`、`BRAND_NAME` | `staging`、`App Lab (staging)` | `local`、`App Lab` |
| `APP_VERSION` | `sha-4627c4cb` | `dev`（在镜像构建时设置） |

一个镜像为所有环境服务：代码中没有任何关于预发布环境或实验室的东西。

## 数据库

数据库结构的修改是 `migrations/` 中的 SQL 文件，由 `php bin/migrate.php` 按文件名顺序执行，并记录在表 `schema_migrations` 中。`php bin/migrate.php --pending` 打印缺少几个，什么都不改变。部署时会先用新镜像执行迁移，再启动它。**绝不修改已合并的迁移：新增下一个编号。**

## 检查

```powershell
# 单元测试（没有数据库，没有存储），不需要安装 PHP：
docker run --rm -v "${PWD}:/app" -w /app php:8.3.38-cli-alpine php tests/run.php

# 在 http://127.0.0.1:8000 运行 API（没有数据库：它会如实说明，而不是出错）：
docker run -d --rm --name back-try -v "${PWD}:/app" -w /app -p 127.0.0.1:8000:8000 php:8.3.38-cli-alpine php -S 0.0.0.0:8000 public/index.php
```

如果安装了 PHP：`php tests/run.php` 和 `php -S localhost:8000 public/index.php`。

流水线（`.gitlab-ci.yml`）依次运行 `lint` → `test:unit` → `image:build`（让镜像对接一个临时的 MySQL 和 MinIO：执行两次迁移，然后 `bin/smoke.php` 走一遍文档 API）→ `image:scan`（没有已知的、已有修复的严重漏洞）→ 在 `dev` 上运行 `staging:bump`，把新标签写进 deploy 仓库的 `staging.yml`。

在实验环境中，这个仓库的分步导览在 `devops-lab/docs/local/BACK.zh.md`。
