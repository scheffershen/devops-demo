"""Draw the diagrams of docs/local/FRONT(.zh).md, with the style and helpers of build.py.

    python docs/diagrams/front_diagrams.py

Kept apart from build.py so the two can be edited at the same time; it can be folded into build.py later (move the
definitions below into it and delete this file). Writes front-*.svg and front-*.zh.svg next to this script.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (registers build.py's own diagrams on import; they are dropped just below)
from build import T  # noqa: E402

build.DIAGRAMS.clear()
diagram = build.diagram


# =====================================================================================================================
# FRONT.md — where the front sits
# =====================================================================================================================

d = diagram("front-01-where", 1000, 300, T("Where the front sits", "front 在哪里"))
d.node("browser", 20, 100, 150, 80, "person", T("browser", "浏览器"), "https://…localhost")
d.node("gw", 210, 100, 150, 80, "infra", "app-gateway", T("HTTPS, by name\n→ front :3000", "HTTPS，按名字\n→ front :3000"))
d.node("front", 400, 70, 260, 140, "app", "front · server.js",
       T("pages (lib/render.js)\nforms → redirects\ndownloads passed on\nno data of its own",
         "页面（lib/render.js）\n表单 → 重定向\n转交下载\n自己不保存数据"))
d.node("back", 700, 100, 130, 80, "app", "back", "API_BASE\n/api/v1/…")
d.node("data", 860, 100, 120, 80, "store", T("MySQL · S3", "MySQL · S3"), T("the data", "数据"))
d.edge("browser", "gw")
d.edge("gw", "front")
d.edge("front", "back")
d.edge("back", "data")
d.note(20, 260, T("The browser sees HTML only. The back is on the stack's private network: only the front can reach it.",
                  "浏览器只看到 HTML。back 在这组容器的私有网络上：只有 front 能访问它。"), italic=True)


# =====================================================================================================================
# FRONT.md — a form: post, redirect, get
# =====================================================================================================================

d = diagram("front-02-form", 1000, 330, T("Sending a form: post, redirect, get", "提交一个表单：提交、重定向、获取"))
d.row(40, 96, 20, 24, [
    ("f1", 220, "person", T("1  POST /documents", "1  POST /documents"),
     T("title + file\nmultipart/form-data", "标题 + 文件\nmultipart/form-data")),
    ("f2", 220, "app", T("2  front streams it", "2  front 原样转发"),
     T("to POST /api/v1/documents\nnever reads the file", "到 POST /api/v1/documents\n从不读取文件")),
    ("f3", 220, "app", T("3  back answers", "3  back 回答"), T("201, or 400 + a code\nsuch as title_required", "201，或 400 + 一个代码\n例如 title_required")),
    ("f4", 220, "app", T("4  front: 303", "4  front：303"),
     T("/documents?ok=created\n/documents?error=<code>", "/documents?ok=created\n/documents?error=<code>")),
])
d.edge("f1", "f2")
d.edge("f2", "f3")
d.edge("f3", "f4")
d.node("f5", 508, 190, 220, 80, "person", T("5  GET /documents", "5  GET /documents"),
       T("the page turns the code\ninto a sentence", "页面把代码\n变成一句话"))
d.edge("f4", "f5", "b", "r", via=[(None, 230)])
d.note(20, 210, T("Reloading the page after step 5 does not send", "第 5 步之后刷新页面，"), italic=True)
d.note(20, 230, T("the form again: the browser is on a GET.", "不会再次提交表单：浏览器在一个 GET 上。"), italic=True)
d.note(20, 250, T("Only a code travels in the address, never text.", "地址里只传代码，从不传文字。"), italic=True)


# =====================================================================================================================
# FRONT.md — the tests: the real server against a fake back
# =====================================================================================================================

d = diagram("front-03-tests", 1000, 260, T("The tests: the real server, a fake back", "测试：真实的服务器，假的 back"))
d.node("test", 20, 60, 220, 110, "person", T("a test", "一个测试"),
       T("node --test\nsends a request,\nchecks the answer", "node --test\n发送一个请求，\n检查回答"))
d.node("srv", 300, 60, 260, 110, "app", "createServer(config)",
       T("the real front,\non a free port,\nAPI_BASE = the fake", "真实的 front，\n在一个空闲端口上，\nAPI_BASE = 替身"))
d.node("fake", 620, 60, 260, 110, "store", "startFakeBack(reply)",
       T("a tiny HTTP server:\nrecords each call,\nanswers what the test says", "一个很小的 HTTP 服务器：\n记录每次调用，\n按测试的要求回答"))
d.edge("test", "srv", ("r", 0.35), ("l", 0.35), label=T("request", "请求"), step=1)
d.edge("srv", "test", ("l", 0.7), ("r", 0.7), label=T("answer", "回答"), step=4)
d.edge("srv", "fake", ("r", 0.35), ("l", 0.35), step=2)
d.edge("fake", "srv", ("l", 0.7), ("r", 0.7), step=3)
d.note(20, 210, T("23 tests in half a second: no browser, no database, no network. The test can also read what the fake back received.",
                  "23 个测试，半秒钟：没有浏览器，没有数据库，没有网络。测试还能读取假 back 收到了什么。"), italic=True)


# =====================================================================================================================
# FRONT.md — step 3: one image, three sets of settings
# =====================================================================================================================

d = diagram("front-04-one-image", 1000, 380, T("One image, different settings: read once, at start", "一个镜像，不同的设置：启动时读取一次"))
d.node("img", 20, 140, 220, 84, "infra", T("the front image", "front 镜像"), T("APP_VERSION baked in,\nnothing else", "只写入了\nAPP_VERSION"))
d.node("pc", 520, 30, 320, 76, "infra", T("your PC, no settings", "你的电脑，不设置任何值"), "API_BASE localhost:8000\nAPP_ENV local")
d.node("stg", 520, 140, 320, 76, "env", T("staging", "预发布环境"), "API_BASE http://back/api/v1/\nAPP_ENV staging")
d.node("lab", 520, 250, 320, 76, "env", T("lab demo", "demo 实验室"), "BRAND_NAME Demo Lab\nAPP_ENV production")
d.edge("img", "pc", "r", "l", via=[(470, None), (None, 68)], label="node server.js", label_at=(355, 174))
d.edge("img", "stg", "r", "l", via=[(470, None), (None, 178)])
d.edge("img", "lab", "r", "l", via=[(470, None), (None, 288)])
d.note(860, 170, T("given by the", "由 deploy 仓库的"), italic=True)
d.note(860, 188, T("deploy repo's", "Compose 文件"), italic=True)
d.note(860, 206, T("Compose files", "提供"), italic=True)
d.note(20, 350, T("process.env is read once at start: A || B means A if it is set, otherwise B.", "process.env 在启动时读取一次：A || B 表示“如果设置了 A 就用 A，否则用 B”。"),
       italic=True)
d.note(20, 370, T("createServer(config) builds the whole front from four values; the tests call it with their own.",
                  "createServer(config) 用四个值搭建整个 front；测试用它们自己的值调用它。"), italic=True)

# =====================================================================================================================
# FRONT.md — step 4: when the back does not answer
# =====================================================================================================================

d = diagram("front-05-back-down", 1000, 330, T("When the back does not answer, the page still renders", "back 不回应时，页面照样显示"))
d.node("page", 20, 60, 170, 70, "person", "GET /", T("the home page", "首页"))
d.node("call", 230, 60, 200, 70, "app", "callBack()", T("fetch, 2 s timeout", "fetch，2 秒超时"))
d.node("q", 470, 40, 170, 110, "infra", T("answered\nin time?", "按时\n回应了？"), None, shape="diamond")
d.node("ok", 690, 20, 290, 60, "env", T("JSON → the page shows it", "JSON → 页面显示它"), None)
d.node("no", 690, 110, 290, 70, "infra", "null", T("\"Back: not reachable\";\nthe rest of the page renders", "“Back: not reachable”；\n页面的其他部分照常显示"))
d.edge("page", "call")
d.edge("call", "q")
d.edge("q", "ok", "r", "l", via=[(665, None), (None, 50)], color="green", label=T("yes", "是"), label_at=(677, 84))
d.edge("q", "no", "r", "l", via=[(665, None), (None, 145)], color="red", dashed=True, label=T("no", "否"), label_at=(677, 124))
d.node("bj", 230, 214, 200, 76, "app", "backJson()", T("documents, 30 s\nreturns {status, body}", "文档，30 秒\n返回 {status, body}"))
d.node("s0", 470, 214, 220, 76, "danger", T("status 0", "status 0"), T("no answer at all\n→ code back_down", "完全没有回应\n→ 代码 back_down"))
d.node("msg", 730, 214, 250, 76, "infra", T("the page says", "页面显示"), T("\"The back does\nnot answer\"", "“The back does\nnot answer”"))
d.edge("bj", "s0", color="red", dashed=True)
d.edge("s0", "msg")
d.note(20, 240, T("One broken part never", "一个部分坏了，"), bold=True, color="#2E8B57")
d.note(20, 260, T("takes the page down.", "不会拖垮整个页面。"), bold=True, color="#2E8B57")

# =====================================================================================================================
# FRONT.md — step 5: refused at the door, or streamed
# =====================================================================================================================

d = diagram("front-06-upload-door", 1000, 330, T("An upload: refused at the door, or streamed untouched", "一次上传：在门口拒绝，或原样转发"))
d.node("req", 20, 110, 180, 70, "person", "POST /documents", "Content-Length")
d.node("q", 240, 90, 230, 110, "infra", T("too big?", "太大？"), "> MAX_UPLOAD_BYTES", shape="diamond")
d.node("no", 530, 20, 290, 84, "danger", "303 ?error=file_too_large",
       T("req.resume(): the rest is\nread and thrown away", "req.resume()：剩下的内容\n被读完并丢弃"))
d.node("st", 530, 170, 220, 84, "app", T("streamed to the back", "原样转发给 back"), "Readable.toWeb(req)\nduplex: 'half'")
d.node("bk", 790, 170, 190, 84, "app", "back", T("checks title,\nsize, type", "检查标题、\n大小、类型"))
d.edge("req", "q")
d.edge("q", "no", "r", "l", via=[(505, None), (None, 62)], color="red", label=T("yes", "是"), label_at=(517, 120))
d.edge("q", "st", "r", "l", via=[(505, None), (None, 212)], color="green", label=T("no", "否"), label_at=(517, 175))
d.edge("st", "bk")
d.note(840, 52, T("the back receives", "back 什么都"), italic=True)
d.note(840, 70, T("nothing", "收不到"), italic=True)
d.note(20, 296, T("The front never holds the file: a 5 MB upload flows through it like water through a pipe.",
                  "front 从不保存文件：5 MB 的上传像水流过管道一样穿过它。"), italic=True)
d.note(20, 316, T("MAX_UPLOAD_BYTES = 5 MB + 64 KB for the form fields. The back decides what is valid.",
                  "MAX_UPLOAD_BYTES = 5 MB + 表单字段的 64 KB。什么是合法的，由 back 决定。"), italic=True)

# =====================================================================================================================
# FRONT.md — step 6: a download
# =====================================================================================================================

d = diagram("front-07-download", 1000, 330, T("A download: the back's headers and bytes, passed on", "一次下载：原样转交 back 的响应头和字节"))
d.node("br", 20, 60, 200, 70, "person", T("browser", "浏览器"), "GET /documents/7/file")
d.node("fr", 260, 60, 160, 70, "app", "front", T("asks the back", "向 back 请求"))
d.node("bk", 460, 60, 170, 70, "app", "back", T("the file, from\nthe bucket", "来自存储桶\n的文件"))
d.node("hd", 670, 34, 310, 122, "store", T("4 headers copied", "复制 4 个响应头"),
       "content-type\ncontent-length\ncontent-disposition: attachment\nx-content-type-options: nosniff")
d.node("save", 670, 196, 310, 64, "env", T("the browser saves the file", "浏览器保存这个文件"), T("it never runs it", "从不运行它"))
d.node("gone", 430, 196, 210, 76, "danger", T("404: file gone", "404：文件不在了"), T("\"The file is no longer\nin the storage.\"", "“The file is no longer\nin the storage.”"))
d.edge("br", "fr")
d.edge("fr", "bk")
d.edge("bk", "hd", label=T("answer", "回应"), label_at=(650, 86))
d.edge("hd", "save", "b", "t", color="green")
d.edge("bk", "gone", ("b", 0.5), "t", color="red", dashed=True)
d.note(20, 300, T("The body is streamed byte for byte (Readable.fromWeb … pipe): the front never holds the file.",
                  "内容逐字节流式转交（Readable.fromWeb … pipe）：front 从不保存文件。"), italic=True)

# =====================================================================================================================
# FRONT.md — step 7: escaping
# =====================================================================================================================

d = diagram("front-08-escape", 1000, 300, T("escapeHtml: a title is shown, never run", "escapeHtml：标题被显示，而不是被执行"))
d.node("in", 20, 50, 270, 80, "store", T("a title typed by a user", "用户输入的标题"), "<script>alert(1)</script>")
d.node("esc", 340, 50, 220, 80, "app", "escapeHtml()", '< → &lt;    " → &quot;')
d.node("out", 610, 50, 370, 80, "env", T("shown as text", "作为文字显示"), T("&lt;script&gt;… in the HTML:\nevery visitor sees the title, harmless", "HTML 中是 &lt;script&gt;…：\n每个访客看到的只是标题，无害"))
d.edge("in", "esc")
d.edge("esc", "out", color="green")
d.node("xss", 340, 186, 400, 70, "danger", T("without escapeHtml: the script runs", "没有 escapeHtml：脚本会被执行"),
       T("in every visitor's browser (XSS)", "在每个访客的浏览器中（XSS）"))
d.edge("in", "xss", "b", "l", via=[(None, 221)], color="red", dashed=True)
d.note(20, 284, T("Every value from outside goes through escapeHtml: titles, file names, even the brand name. The tests check it.",
                  "每个来自外部的值都要经过 escapeHtml：标题、文件名，甚至品牌名。测试会检查这一点。"), italic=True)


if __name__ == "__main__":
    build.main()
