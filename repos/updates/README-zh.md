# updates：提议新版本的机器人

[English](README.md) · **中文**

这个项目只有一个作业。它运行 [Renovate](https://docs.renovatebot.com/)：一个免费的程序，读取 `front`、`back` 和本项目文件里
写的版本，向公共镜像仓库查询有没有更新的版本，并为每个新版本打开一个**合并请求**。它从不自己合并：由你合并，或者关闭。

| 文件 | 作用 |
| --- | --- |
| `.gitlab-ci.yml` | 作业 `renovate`：由定时计划启动，或手动启动。推送不会启动任何东西 |
| `renovate.json` | 本项目自己的规则：Renovate 也更新它自己的版本 |

`front` 和 `back` 的根目录各有自己的 `renovate.json`。没有这个文件的仓库，机器人不会碰。

## 只需做一次的准备

1. **一个令牌**，由你自己创建：**App Lab › Settings › Access tokens**，角色 **Developer**，范围（scope）**api**。
2. 本项目里的**一个变量**，**Settings › CI/CD › Variables**：键名 `RENOVATE_TOKEN`，**masked** 且 **protected**。
   绝不要把令牌写进文件。
3. **一个定时计划**：**Build › Pipeline schedules**，例如每周一 6:00，在 `main` 上。

完整步骤，以及负责评判每个提议的扫描：[知道你交付的是什么](../../docs/local/UPDATES.zh.md)。
