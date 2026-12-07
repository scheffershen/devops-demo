"""Draw the diagrams of docs/local/BACK(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/back_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes back-*.svg and back-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# BACK.md — the path of one request through the code
# =====================================================================================================================

d = diagram("back-01-request", 1000, 360, T("The path of one request through the back", "一个请求在 back 中走过的路"))
d.node("front", 20, 140, 150, 74, "app", "front", T("or wget, curl", "或 wget、curl"))
d.node("index", 210, 120, 220, 114, "infra", "public/index.php",
       T("reads the environment\nprepares the request\nsends the answer", "读取环境变量\n准备请求\n发送回应"))
d.node("app", 470, 120, 220, 114, "deploy", "src/app.php", T("handle(): picks the route,\nchecks, decides", "handle()：选择路由、\n检查、决定"))
d.node("store", 740, 40, 240, 74, "store", "src/Store.php", T("SQL → MySQL", "SQL → MySQL"))
d.node("s3", 740, 140, 240, 74, "store", "src/S3Client.php", T("signed HTTP → the bucket", "签名的 HTTP → 存储桶"))
d.node("db", 740, 240, 240, 74, "store", "src/db.php", T("DATABASE_URL → connection", "DATABASE_URL → 连接"))
d.edge("front", "index", label="HTTP")
d.edge("index", "app")
d.edge("app", "store", ("r", 0.2), "l", via=[(715, None), (None, 77)])
d.edge("app", "s3", "r", "l")
d.edge("store", "db", ("r", 0.5), ("r", 0.5), via=[(995, None)], dashed=True)
d.note(20, 300, T("handle() returns [status, body]: JSON, or a file to download.",
                  "handle() 返回 [状态码, 内容]：JSON，或者一个要下载的文件。"), italic=True)
d.note(20, 320, T("Without DATABASE_URL or S3_*, the back still answers and says \"not_configured\".",
                  "没有 DATABASE_URL 或 S3_* 时，back 仍然会回应，并报告 “not_configured”。"), italic=True)


# =====================================================================================================================
# BACK.md — the order of operations of an upload
# =====================================================================================================================

d = diagram("back-02-upload-order", 1000, 300,
            T("Uploading a document: the file first, then the row", "上传一个文档：先存文件，再写记录"))
d.row(40, 96, 20, 24, [
    ("u1", 220, "person", T("1  check", "1  检查"),
     T("title: 1–200 characters\nfile: 1 byte–5 MB\ntype read from the content", "标题：1–200 个字符\n文件：1 字节–5 MB\n类型从内容中读取")),
    ("u2", 220, "store", T("2  put the file", "2  存入文件"), T("bucket, under a new\nrandom key documents/…", "存储桶，使用一个新的\n随机键 documents/…")),
    ("u3", 220, "store", T("3  insert the row", "3  插入记录"), T("title, name, type,\nsize, key", "标题、文件名、类型、\n大小、键")),
    ("u4", 220, "env", "201", T("the document,\nwithout its key", "文档，\n不含它的键")),
])
d.edge("u1", "u2")
d.edge("u2", "u3")
d.edge("u3", "u4")
d.node("undo", 508, 186, 220, 64, "danger", T("the row failed?", "记录写入失败？"), T("delete the file again", "再把文件删掉"))
d.edge("u3", "undo", "b", "t", color="red")
d.note(20, 210, T("A row must never point to a file that is not there.", "一条记录绝不能指向一个不存在的文件。"), italic=True)
d.note(20, 230, T("Replace: new key → switch the row → delete the old file.", "替换：新键 → 切换记录 → 删除旧文件。"), italic=True)
d.note(20, 250, T("Delete: the file first, then the row.", "删除：先删文件，再删记录。"), italic=True)


# =====================================================================================================================
# BACK.md — three levels of tests
# =====================================================================================================================

d = diagram("back-03-three-levels", 1000, 250, T("Three levels of checks, from fast to real", "三个层次的检查，从快到真实"))
d.row(40, 130, 20, 30, [
    ("t1", 300, "app", T("1  tests/run.php", "1  tests/run.php"),
     T("job test:unit · about a second\nfake database, fake storage\nevery rule of the API",
       "作业 test:unit · 约一秒\n假的数据库、假的存储\nAPI 的每条规则")),
    ("t2", 300, "app", T("2  bin/smoke.php", "2  bin/smoke.php"),
     T("job image:build · the built image\nthrowaway MySQL + MinIO\nmigrate twice, then the whole API",
       "作业 image:build · 构建好的镜像\n临时 MySQL + MinIO\n迁移两次，然后走一遍整个 API")),
    ("t3", 300, "deploy", T("3  staging", "3  预发布环境"),
     T("deploy:staging · e2e:staging\nreal database, real bucket\nthrough the gateway, like a visitor",
       "deploy:staging · e2e:staging\n真实数据库、真实存储桶\n像访客一样经过网关")),
])
d.edge("t1", "t2")
d.edge("t2", "t3")
d.note(20, 210, T("Each level catches what the one before cannot see; a red level stops the chain.",
                  "每一层都能发现前一层看不到的问题；任何一层变红，链就会停下。"), italic=True)


# =====================================================================================================================
# BACK.md — step 4: the checks of an upload
# =====================================================================================================================

d = diagram("back-04-checks", 1000, 330, T("The checks of an upload, before anything is stored", "上传时的检查，在存入任何东西之前"))
d.node("in", 20, 50, 150, 72, "person", "POST", "/api/v1/documents")
d.row(50, 72, 190, 20, [
    ("c1", 140, "infra", T("title", "标题"), T("1–200 characters", "1–200 个字符")),
    ("c2", 140, "infra", T("file present", "有文件"), T("on create", "创建时")),
    ("c3", 140, "infra", T("size", "大小"), T("1 byte–5 MB", "1 字节–5 MB")),
    ("c4", 140, "infra", T("type", "类型"), T("from the content\n(finfo)", "从内容判断\n（finfo）")),
])
d.node("ok", 830, 50, 150, 72, "env", T("accepted", "通过"), T("→ file, then row", "→ 先文件，后记录"))
for a_, b_ in [("in", "c1"), ("c1", "c2"), ("c2", "c3"), ("c3", "c4"), ("c4", "ok")]:
    d.edge(a_, b_)
errors = [("c1", T("title_required\ntitle_too_long", "title_required\ntitle_too_long")), ("c2", "file_required"),
          ("c3", T("file_empty\nfile_too_large\n(413)", "file_empty\nfile_too_large\n(413)")),
          ("c4", T("type_not_allowed\n(415)", "type_not_allowed\n(415)"))]
for i, (cid, codes) in enumerate(errors):
    n = d.nodes[cid]
    d.node(f"e{i}", n["x"], 186, 140, 76, "danger", T("refused", "拒绝"), codes)
    d.edge(cid, f"e{i}", "b", "t", color="red", dashed=True, label=T("no", "否") if i == 0 else None, label_at=(272, 158))
d.note(20, 296, T("A .png that is really a script is refused: the type is never taken from the name or from the browser.",
                  "一个其实是脚本的 .png 会被拒绝：类型绝不取自文件名或浏览器的说法。"), italic=True)
d.note(20, 316, T("The file name is cleaned (no path, no control characters), never refused.", "文件名会被清理（去掉路径和控制字符），但不会被拒绝。"),
       italic=True)

# =====================================================================================================================
# BACK.md — step 4: replacing and deleting a file
# =====================================================================================================================

d = diagram("back-05-replace-delete", 1000, 340, T("Replacing and deleting: an order that always leaves something readable",
                                                  "替换和删除：始终留下可读内容的顺序"))
d.lane(16, 16, 968, 140, T("REPLACE THE FILE", "替换文件"))
d.row(60, 72, 36, 30, [
    ("r1", 200, "store", T("1 · put the new file", "1 · 存入新文件"), T("under a NEW key", "使用一个新的键")),
    ("r2", 200, "store", T("2 · switch the row", "2 · 切换记录"), T("to the new key", "指向新的键")),
    ("r3", 200, "store", T("3 · delete the old file", "3 · 删除旧文件"), None),
])
d.edge("r1", "r2")
d.edge("r2", "r3")
d.note(730, 92, T("Until step 2, the document", "在第 2 步之前，文档"), italic=True)
d.note(730, 112, T("still has its old file.", "仍然拥有旧文件。"), italic=True)
d.lane(16, 172, 968, 150, T("DELETE", "删除"))
d.node("d1", 36, 212, 200, 64, "store", T("1 · delete the file", "1 · 删除文件"), None)
d.node("d2", 266, 212, 200, 64, "store", T("2 · delete the row", "2 · 删除记录"), None)
d.node("no", 496, 212, 260, 72, "danger", T("the bucket refuses", "存储桶拒绝"), T("the row stays:\nthe user can try again", "记录保留：\n用户可以再试一次"))
d.edge("d1", "d2", color="green")
d.edge("d1", "no", "b", "b", via=[(None, 302), (626, None)], color="red", dashed=True, label=T("refused", "被拒绝"),
       label_at=(380, 298))

# =====================================================================================================================
# BACK.md — step 5: migrations
# =====================================================================================================================

d = diagram("back-06-migrations", 1000, 380, T("bin/migrate.php: each file once, in name order", "bin/migrate.php：每个文件执行一次，按名字顺序"))
d.node("files", 20, 60, 230, 76, "store", "migrations/", "001_create_visits.sql\n002_create_documents.sql")
d.row(60, 76, 290, 20, [
    ("m1", 180, "deploy", T("1 · wait for MySQL", "1 · 等待 MySQL"), T("up to 90 s", "最多 90 秒")),
    ("m2", 180, "deploy", T("2 · read", "2 · 读取"), "schema_migrations"),
    ("m3", 180, "deploy", T("3 · apply missing", "3 · 执行缺少的"), T("in name order,\nrecord each one", "按名字顺序，\n逐个记录")),
])
d.node("exit", 690, 190, 180, 76, "infra", T("exit code", "退出码"), T("0 done · 1 failed\n2 no database", "0 完成 · 1 失败\n2 没有数据库"))
d.node("pend", 290, 190, 220, 76, "deploy", "--pending", T("counts, changes nothing\n→ a lab backs up first", "只计数，不做任何改变\n→ 实验室先备份"))
d.edge("files", "m1")
d.edge("m1", "m2")
d.edge("m2", "m3")
d.edge("m3", "exit", "b", "t")
d.edge("m2", "pend", "b", "t", via=[(None, 166), (400, None)], dashed=True)
d.node("bad", 20, 296, 420, 64, "danger", T("edit 002 after it was merged?", "合并之后修改 002？"),
       T("already recorded → skipped: the databases disagree", "已经记录过 → 被跳过：各数据库不一致"))
d.note(470, 322, T("To change the schema again: add 003_….sql.", "要再次修改表结构：新增 003_….sql。"), bold=True, color="#2E8B57")
d.note(470, 344, T("The deployment stops on any exit code but 0.", "退出码不是 0 时，部署就会停止。"), italic=True)

# =====================================================================================================================
# BACK.md — step 6: a signed S3 request
# =====================================================================================================================

d = diagram("back-07-signature", 1000, 330, T("A signed S3 request: the secret key never travels", "签名的 S3 请求：密钥本身从不传输"))
d.node("req", 20, 40, 220, 76, "store", T("the request", "请求"), T("method, path, headers,\nbody hash", "方法、路径、请求头、\n内容哈希"))
d.node("key", 20, 140, 220, 76, "store", T("the secret key", "密钥"), T("S3_SECRET_KEY\n(stays in the back)", "S3_SECRET_KEY\n（留在 back 中）"))
d.node("date", 20, 240, 220, 60, "store", T("the date", "日期"), "x-amz-date")
d.node("sig", 300, 122, 200, 96, "deploy", "Signature V4", T("HMAC-SHA256,\nstep by step", "HMAC-SHA256，\n逐步计算"))
d.node("sent", 560, 132, 200, 76, "app", T("request + signature", "请求 + 签名"), T("Authorization header", "Authorization 请求头"))
d.node("ok", 800, 50, 180, 76, "env", T("200 allowed", "200 允许"), T("MinIO computed\nthe same signature", "MinIO 算出了\n同样的签名"))
d.node("ko", 800, 214, 180, 76, "danger", T("403 refused", "403 拒绝"), T("wrong key, or\nchanged on the way", "密钥不对，或请求\n在途中被改动"))
for src in ("req", "key", "date"):
    d.edge(src, "sig", "r", "l", via=[(270, None), (None, 170)])
d.edge("sig", "sent")
d.edge("sent", "ok", "r", "l", via=[(780, None), (None, 88)], color="green")
d.edge("sent", "ko", "r", "l", via=[(780, None), (None, 252)], color="red", dashed=True)
d.note(300, 280, T("Only the signature travels, never the key.", "只有签名在网络上传输，密钥从不传输。"), bold=True, color="#2E8B57")
d.note(300, 302, T("The same client works with MinIO and with any S3-compatible storage.", "同一个客户端可用于 MinIO 和任何兼容 S3 的存储。"),
       italic=True)

# =====================================================================================================================
# BACK.md — step 9: the optimistic lock of staging-bump.sh
# =====================================================================================================================

d = diagram("back-08-optimistic-lock", 1000, 340, T("staging-bump.sh: an optimistic lock", "staging-bump.sh：乐观锁"))
d.node("r1", 20, 70, 200, 84, "app", T("1 · read staging.yml", "1 · 读取 staging.yml"), T("through the API;\nremember last_commit_id", "通过 API；\n记下 last_commit_id"))
d.node("q0", 240, 57, 190, 110, "infra", T("back: tag\nup to date?", "back: 标签\n已是最新？"), None, shape="diamond")
d.node("done", 255, 214, 160, 56, "skip", T("stop", "停止"), T("nothing to do", "无事可做"))
d.node("r2", 458, 70, 170, 84, "app", T("2 · replace", "2 · 替换"), T("the back: line", "back: 这一行"))
d.node("r3", 650, 70, 160, 84, "app", T("3 · commit", "3 · 提交"), T("with that\nlast_commit_id", "带上那个\nlast_commit_id"))
d.node("q", 835, 57, 145, 110, "infra", T("still the\nsame?", "仍然\n相同？"), None, shape="diamond")
d.node("ok", 830, 214, 150, 66, "env", T("committed", "已提交"), "chore(staging):\nback sha-…")
d.edge("r1", "q0", step=1)
d.edge("q0", "done", "b", "t", label=T("yes", "是"), label_at=(350, 196), step=2)
d.edge("q0", "r2", label=T("no", "否"), label_at=(444, 104), step=2)
d.edge("r2", "r3", step=3)
d.edge("r3", "q", step=4)
d.edge("q", "ok", "b", "t", color="green", label=T("yes", "是"), label_at=(925, 196), step=5)
d.edge("q", "r1", "t", "t", via=[(None, 32), (120, None)], color="red", dashed=True,
       label=T("no: the front committed first → read again (3 tries at most)", "否：front 先提交了 → 重新读取（最多 3 次）"),
       label_at=(520, 26), step=5)
d.note(20, 316, T("No waiting and no locking: GitLab refuses the commit when someone else was faster.",
                  "不等待也不加锁：如果别人更快，GitLab 就拒绝这次提交。"), italic=True)


if __name__ == "__main__":
    build.main()
