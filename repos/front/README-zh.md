# front（演示）

[English](README.md) · **中文**

一个很小的 Node 24 服务器，在本地 DevOps 实验环境中代替真实的 front。没有框架，没有依赖。它生成 HTML 页面，自己不保存任何数据：它通过这组容器的私有网络，在 `API_BASE` 询问 back。

## 路由

| 路由 | 它做什么 |
| --- | --- |
| `GET /` | 环境、两个版本号、数据库中的访问次数和迁移数（每次浏览记录一次访问） |
| `GET /health` | `{"status":"ok","version":"sha-…"}`，供 Docker 健康检查使用 |
| `GET /versions` | `{"front":"…","back":"…","database":"ok","environment":"…"}`，供部署检查使用 |
| `GET /documents` | 文档列表和上传表单（一个标题和一个文件） |
| `POST /documents` | 把表单原样以流的方式交给 back，然后重定向到 `/documents?ok=…` 或 `?error=<代码>` |
| `GET /documents/<id>/edit` | 修改标题或替换文件的表单 |
| `POST /documents/<id>` | 发送修改，然后重定向 |
| `POST /documents/<id>/delete` | 请 back 删除，然后重定向 |
| `GET /documents/<id>/file` | 转交 back 的下载，带上它的 `attachment` 和 `nosniff` 响应头 |

地址中只传提示**代码**；`lib/render.js` 把它变成一句话。页面上显示的每个值都要经过 `escapeHtml`。上传的内容是否有效由 back 决定；front 只拒绝超过 5 MB 加上表单字段大小的请求体。

## 设置（环境变量，启动时读取）

| 变量 | 默认值 | 含义 |
| --- | --- | --- |
| `API_BASE` | `http://localhost:8000/api/v1/` | back 在哪里 |
| `APP_ENV` | `local` | 页面上显示的环境名 |
| `BRAND_NAME` | `App Lab` | 页面上显示的名字 |
| `PORT` | `3000` | 监听的端口 |
| `APP_VERSION` | `dev` | 在镜像构建时设置 |

一个镜像为所有环境服务：没有任何关于预发布环境或实验室的东西被写进镜像。

## 检查

```powershell
# lint（语法）和 23 个测试，不需要安装 Node：
docker run --rm -v "${PWD}:/app" -w /app node:24.24.0-alpine sh -c "npm run lint && npm test"

# 在 http://127.0.0.1:3000 运行 front（没有 back：页面会如实说明，而不是出错）：
docker run -d --rm --name front-try -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
```

如果安装了 Node：`npm run lint`、`npm test`、`npm start`。测试让真实的服务器对接一个假的 back（`tests/documents.test.js`）：不需要浏览器，不需要数据库。

流水线（`.gitlab-ci.yml`）依次运行 `lint` → `test:unit` → `image:build`（镜像在没有 back 的情况下也必须回应 `/health`）→ `image:scan`（没有已知的、已有修复的严重漏洞）→ 在 `dev` 上运行 `staging:bump`，把新标签写进 deploy 仓库的 `staging.yml`。

## Claude Code 助手

`.claude/` 中有一份简短指南（`CLAUDE.md`）和五个代理及其命令，英文和中文都有。怎么使用它们：[CLAUDE_AGENTS_TUTORIAL.zh.md](CLAUDE_AGENTS_TUTORIAL.zh.md)。

在实验环境中，这个仓库的分步导览在 `devops-lab/docs/local/FRONT.zh.md`。
