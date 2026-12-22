"""Build an HTML version of every Chinese guide of docs/cloud, docs/local and docs/project.

    python docs/html/build_html.py              # the guides as they are on disk
    python docs/html/build_html.py --ref HEAD   # the guides as git has them committed

Needs markdown-it-py (pip install markdown-it-py). Reads docs/cloud/*.zh.md, docs/local/*.zh.md and docs/project/*.zh.md
and writes, next to this script:

    cloud/<NAME>.zh.html    one page per guide of docs/cloud
    local/<NAME>.zh.html    one page per guide of docs/local
    project/<NAME>.zh.html  one page per guide of docs/project
    index.html              the list of every page

A folder that is missing, or has no Chinese guide, is skipped and left out of index.html.

The pages need no server and no network: open index.html in a browser. Links between Chinese guides lead to their
HTML page; images and diagrams are read from docs/img and docs/diagrams; any other link (an English guide, a file of the
repo) leads to the file itself. Run it again after changing a guide: the pages are rebuilt from scratch.
"""

import html
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import unquote

from markdown_it import MarkdownIt

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
FOLDERS = ("cloud", "local", "project")
REPO = os.path.dirname(DOCS)
REF = None  # set by --ref: read the guides from this git commit instead of the disk
FOLDER_TITLES = {"cloud": "云端：vSphere 上的实验环境（docs/cloud）", "local": "本地：你电脑上的实验环境（docs/local）",
                 "project": "真实的项目：写给初学者的 EuroAcademy V4（docs/project）"}


# ---------------------------------------------------------------------------------------------------------------------
# Headings: the same ids as GitHub, so that the links written for GitHub keep working
# ---------------------------------------------------------------------------------------------------------------------

def slug(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def heading_plugin(md: MarkdownIt) -> None:
    def add_ids(state):
        seen: dict[str, int] = {}
        tokens = state.tokens
        for i, tok in enumerate(tokens):
            if tok.type != "heading_open":
                continue
            inline = tokens[i + 1]
            text = "".join(c.content for c in (inline.children or []) if c.type in ("text", "code_inline"))
            base = slug(text)
            n = seen.get(base, 0)
            seen[base] = n + 1
            tok.attrSet("id", base if n == 0 else f"{base}-{n}")
            tok.meta["text"] = text

    md.core.ruler.push("heading_ids", add_ids)


# ---------------------------------------------------------------------------------------------------------------------
# Links: a Chinese guide becomes its page; anything else stays the file it was
# ---------------------------------------------------------------------------------------------------------------------

def html_path_for(md_path: str) -> str | None:
    """The page built from a Markdown file, or None when that file gets no page."""
    rel = os.path.relpath(md_path, DOCS).replace("\\", "/")
    m = re.fullmatch(r"(cloud|local|project)/([^/]+)\.zh\.md", rel)
    return os.path.join(HERE, m.group(1), m.group(2) + ".zh.html") if m else None


def rewrite(target: str, src_md: str, out_html: str) -> str:
    if not target or target.startswith(("#", "http://", "https://", "mailto:")) or "://" in target:
        return target
    path, sep, frag = target.partition("#")
    resolved = os.path.normpath(os.path.join(os.path.dirname(src_md), path))
    page = html_path_for(resolved)
    dest = page if page else resolved
    rel = os.path.relpath(dest, os.path.dirname(out_html)).replace("\\", "/")
    return rel + (sep + frag if sep else "")


# ---------------------------------------------------------------------------------------------------------------------
# One page
# ---------------------------------------------------------------------------------------------------------------------

CSS = """
:root { --fg:#1f2328; --muted:#59636e; --line:#d1d9e0; --soft:#f6f8fa; --accent:#0969da; --quote:#eef6ff; }
* { box-sizing: border-box; }
html { scroll-padding-top: 16px; }
body { margin: 0; color: var(--fg); background: #fff; line-height: 1.75; font-size: 16px;
  font-family: -apple-system, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC",
  "Helvetica Neue", Arial, sans-serif; }
.layout { display: flex; max-width: 1400px; margin: 0 auto; }
nav.toc { position: sticky; top: 0; align-self: flex-start; width: 270px; flex: none; max-height: 100vh; overflow: auto;
  padding: 24px 16px 24px 24px; font-size: 14px; border-right: 1px solid var(--line); }
nav.toc .home { display: block; margin-bottom: 12px; font-weight: 600; }
nav.toc ol { list-style: none; margin: 0; padding: 0; }
nav.toc li { margin: 4px 0; line-height: 1.45; }
nav.toc a { color: var(--muted); text-decoration: none; }
nav.toc a:hover { color: var(--accent); }
main { flex: 1; min-width: 0; padding: 24px 48px 64px; max-width: 1100px; }
h1, h2, h3, h4 { line-height: 1.35; margin: 1.6em 0 .6em; }
h1 { font-size: 2em; margin-top: .4em; padding-bottom: .3em; border-bottom: 1px solid var(--line); }
h2 { font-size: 1.5em; padding-bottom: .3em; border-bottom: 1px solid var(--line); }
h3 { font-size: 1.25em; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
p, ul, ol, blockquote, pre, .table { margin: 0 0 1em; }
code { font-family: Consolas, "SFMono-Regular", Menlo, "Microsoft YaHei", monospace; font-size: .88em;
  background: rgba(175,184,193,.2); padding: .15em .35em; border-radius: 5px; }
pre { background: var(--soft); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; overflow: auto;
  line-height: 1.5; }
pre code { background: none; padding: 0; font-size: .86em; }
blockquote { margin-left: 0; padding: 10px 16px; background: var(--quote); border-left: 4px solid var(--accent);
  border-radius: 0 8px 8px 0; }
blockquote > :last-child { margin-bottom: 0; }
.table { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; font-size: .95em; }
th, td { border: 1px solid var(--line); padding: 6px 12px; vertical-align: top; text-align: left; }
th { background: var(--soft); font-weight: 600; }
tr:nth-child(2n) td { background: #fbfcfd; }
img { max-width: 100%; height: auto; }
p > img:only-child { display: block; margin: 8px auto; border: 1px solid var(--line); border-radius: 10px; }
hr { border: 0; border-top: 1px solid var(--line); margin: 2em 0; }
footer { margin-top: 3em; color: var(--muted); font-size: 13px; }
@media (max-width: 900px) { nav.toc { display: none; } main { padding: 16px 20px 48px; } }
@media print { nav.toc { display: none; } main { max-width: none; padding: 0; } a { color: inherit; } }
"""

PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<div class="layout">
<nav class="toc"><a class="home" href="{home}">← 全部指南</a>
<ol>
{toc}
</ol>
</nav>
<main>
{body}
<footer>由 <code>{source}</code> 生成。请修改 Markdown 文件，然后重新运行 <code>python docs/html/build_html.py</code>。</footer>
</main>
</div>
</body>
</html>
"""


def make_md() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    heading_plugin(md)
    return md


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", REPO, *args], check=True, capture_output=True).stdout.decode("utf-8")


def read_source(src: str) -> str:
    if REF is None:
        return open(src, encoding="utf-8").read()
    return git("show", f"{REF}:" + os.path.relpath(src, REPO).replace("\\", "/")).replace("\r\n", "\n")


def list_sources(folder: str) -> list[str]:
    if REF is None:
        path = os.path.join(DOCS, folder)
        return sorted(os.listdir(path)) if os.path.isdir(path) else []
    return sorted(git("ls-tree", "--name-only", REF, f"docs/{folder}/").split())


def render(md: MarkdownIt, src: str, out: str) -> tuple[str, str]:
    text = read_source(src)
    tokens = md.parse(text)
    title, toc = os.path.basename(src), []
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            if tok.tag == "h1" and title == os.path.basename(src):
                title = tok.meta["text"]
            elif tok.tag == "h2":
                toc.append(f'<li><a href="#{html.escape(tok.attrGet("id"))}">{html.escape(tok.meta["text"])}</a></li>')
        if tok.type == "inline":
            for child in tok.children or []:
                if child.type == "link_open":
                    child.attrSet("href", rewrite(child.attrGet("href"), src, out))
                    if "://" in child.attrGet("href"):
                        child.attrSet("target", "_blank")
                        child.attrSet("rel", "noopener")
                elif child.type == "image":
                    child.attrSet("src", rewrite(child.attrGet("src"), src, out))
                    child.attrSet("loading", "lazy")
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table"><table>').replace("</table>", "</table></div>")
    page = PAGE.format(
        title=html.escape(title),
        css=CSS,
        home=os.path.relpath(os.path.join(HERE, "index.html"), os.path.dirname(out)).replace("\\", "/"),
        toc="\n".join(toc),
        body=body,
        source=os.path.relpath(src, os.path.dirname(DOCS)).replace("\\", "/"),
    )
    return title, page


def write(path: str, content: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------------------------------------------------------------
# The index
# ---------------------------------------------------------------------------------------------------------------------

INDEX = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DevOps 实验环境：全部中文指南</title>
<style>{css}
main {{ margin: 0 auto; }}
ul.guides {{ columns: 2; column-gap: 40px; padding-left: 1.2em; }}
ul.guides li {{ break-inside: avoid; margin: 4px 0; }}
ul.guides small {{ color: var(--muted); margin-left: .4em; }}
@media (max-width: 900px) {{ ul.guides {{ columns: 1; }} }}
</style>
</head>
<body>
<main>
<h1>DevOps 实验环境：全部中文指南</h1>
<p>每一页都由 <code>docs/</code> 里的一个 <code>.zh.md</code> 文件生成。入口：<a href="{readme}">README-zh.md</a>。</p>
{sections}
<footer>请修改 Markdown 文件，然后重新运行 <code>python docs/html/build_html.py</code>。</footer>
</main>
</body>
</html>
"""


# ---------------------------------------------------------------------------------------------------------------------
# A check: every link to a page and every anchor must exist
# ---------------------------------------------------------------------------------------------------------------------

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs = set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append(a[key])


def check(pages: list[str]) -> int:
    parsed = {}
    for p in pages:
        parser = Links()
        parser.feed(open(p, encoding="utf-8").read())
        parsed[os.path.normpath(p)] = parser
    bad = 0
    for p, parser in parsed.items():
        for ref in parser.refs:
            if "://" in ref or ref.startswith("mailto:"):
                continue
            path, _, frag = unquote(ref).partition("#")
            target = os.path.normpath(os.path.join(os.path.dirname(p), path)) if path else p
            if not os.path.exists(target):
                print(f"  missing  {os.path.relpath(p, HERE)}: {ref}", file=sys.stderr)
                bad += 1
            elif frag and target in parsed and frag not in parsed[target].ids:
                print(f"  anchor   {os.path.relpath(p, HERE)}: {ref}", file=sys.stderr)
                bad += 1
    return bad


def main() -> int:
    global REF
    if sys.argv[1:2] == ["--ref"] and len(sys.argv) == 3:
        REF = sys.argv[2]
    elif sys.argv[1:]:
        print("usage: build_html.py [--ref <commit>]", file=sys.stderr)
        return 2
    md = make_md()
    sections, pages = [], []
    for folder in FOLDERS:
        items = []
        for name in (os.path.basename(n) for n in list_sources(folder)):
            if not name.endswith(".zh.md"):
                continue
            src = os.path.join(DOCS, folder, name)
            out = html_path_for(src)
            title, page = render(md, src, out)
            write(out, page)
            pages.append(out)
            href = f"{folder}/{os.path.basename(out)}"
            items.append(f'<li><a href="{href}">{html.escape(title)}</a><small>{name}</small></li>')
        if not items:
            print(f"skipped docs/{folder}: no Chinese guide there")
            continue
        sections.append(f"<h2>{FOLDER_TITLES[folder]}</h2>\n<ul class=\"guides\">\n" + "\n".join(items) + "\n</ul>")
    index = os.path.join(HERE, "index.html")
    readme = os.path.relpath(os.path.join(os.path.dirname(DOCS), "README-zh.md"), HERE).replace("\\", "/")
    write(index, INDEX.format(css=CSS, readme=readme, sections="\n".join(sections)))
    pages.append(index)
    bad = check(pages)
    print(f"wrote {len(pages)} pages, {bad} broken link(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
