"""Draw the flow diagrams of docs/local/TUTORIAL(.zh).md and docs/local/GITLAB-CI(.zh).md as SVG files.

    python docs/diagrams/build.py

Each diagram is described once below, with its English and Chinese labels side by side, and is written twice:
`<name>.svg` (English) and `<name>.zh.svg` (Chinese), next to this script. The diagrams of
repos/front/CLAUDE_AGENTS_TUTORIAL(.zh).md go to repos/front/docs/diagrams/ instead, because that repo is versioned
on its own; they are skipped when that folder does not exist. Edit the description here, never the SVG
files: they are overwritten on every run. No dependency beyond the Python standard library.

The script also warns when a label is probably wider than its box, so a translation that got longer shows up here
instead of in the rendered page.
"""

from __future__ import annotations

import os
import sys
from graphlib import TopologicalSorter
from xml.sax.saxutils import escape

from svg_motion import moving_dot

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------------------------------------------------
# Style

FONT = "'Segoe UI', 'Helvetica Neue', Arial, 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC', sans-serif"
MONO = "Consolas, 'SFMono-Regular', Menlo, 'Microsoft YaHei', monospace"

KINDS = {
    #            fill       stroke     text       dash
    "person":  ("#FFF4D6", "#D49A0F", "#4A3500", None),   # something a person does
    "app":     ("#E7F0FD", "#2F6FDB", "#0F2C5C", None),   # job of the back / front pipeline
    "deploy":  ("#F0EAFD", "#6E49CB", "#2C1A5E", None),   # job of the deploy pipeline
    "store":   ("#E8F5EE", "#2E8B57", "#103B24", None),   # git file, registry, database, bucket
    "env":     ("#DFF5E6", "#1A8F4C", "#0C3D20", None),   # a running site or server
    "infra":   ("#EEF0F3", "#5B6573", "#20262E", None),   # gateway, runner, GitLab itself
    "danger":  ("#FDECEC", "#D0342C", "#6B110C", None),   # failure, refusal
    "skip":    ("#F6F6F7", "#B4B4BB", "#8A8A92", "5 4"),  # job that does not run
}
LANE_FILL, LANE_STROKE, LANE_TEXT = "#FAFAFC", "#E2E2EA", "#5A5A6A"
EDGE = {"default": "#4B5563", "red": "#D0342C", "green": "#1A8F4C", "purple": "#6E49CB"}

SIZE = 14.5      # node label
SUB = 11.5       # node sub-label (monospace)
NOTE = 12.5      # free text


def text_width(s: str, size: float, mono: bool = False) -> float:
    """Rough width in px: enough to catch a label that overflows its box."""
    w = 0.0
    for ch in s:
        if ord(ch) > 0x2E80:        # CJK and full-width punctuation
            w += size * 1.0
        elif mono:
            w += size * 0.6
        elif ch in "il.,:;|'!() ":
            w += size * 0.32
        elif ch.isupper() or ch in "mwMW@":
            w += size * 0.7
        else:
            w += size * 0.54
    return w


# ---------------------------------------------------------------------------------------------------------------------
# Model


def T(en: str, zh: str | None = None):
    """A label in both languages. Code (job names, paths) is the same in both: pass only `en`."""
    return {"en": en, "zh": zh if zh is not None else en}


def tr(v, lang):
    if v is None:
        return None
    if isinstance(v, dict):
        return v[lang]
    return v


class Diagram:
    def __init__(self, name, width, height, title, out=None, animate=True):
        self.name, self.w, self.h, self.title, self.out = name, width, height, title, out
        self.animate = animate
        self.nodes, self.edges, self.lanes, self.notes = {}, [], [], []

    def lane(self, x, y, w, h, title=None, align="left"):
        self.lanes.append((x, y, w, h, title, align))

    def node(self, nid, x, y, w, h, kind, label, sub=None, shape="box"):
        self.nodes[nid] = dict(x=x, y=y, w=w, h=h, kind=kind, label=label, sub=sub, shape=shape)
        return self

    def row(self, y, h, x0, gap, items):
        """items: (id, width, kind, label, sub). Places them left to right."""
        x = x0
        for nid, w, kind, label, sub in items:
            self.node(nid, x, y, w, h, kind, label, sub)
            x += w + gap
        return x - gap

    def edge(self, a, b, sa="r", sb="l", via=(), label=None, color="default", dashed=False, label_at=None, step=None):
        """Set a one-based step for authored sequences. Zero keeps a skipped path still."""
        self.edges.append(dict(a=a, b=b, sa=sa, sb=sb, via=list(via), label=label, color=color, dashed=dashed,
                               label_at=label_at, step=step))

    def note(self, x, y, text, size=NOTE, anchor="start", color="#555", bold=False, italic=False):
        self.notes.append(dict(x=x, y=y, text=text, size=size, anchor=anchor, color=color, bold=bold, italic=italic))

    # -- geometry

    def anchor(self, nid, side):
        n = self.nodes[nid]
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        if isinstance(side, tuple):                 # ("b", 0.3): bottom side, 30 % from the left
            side, f = side
        else:
            f = 0.5
        return {"r": (x + w, y + h * f), "l": (x, y + h * f), "t": (x + w * f, y), "b": (x + w * f, y + h)}[side]

    # -- rendering

    def _edge_steps(self):
        """Walk from inputs to outputs. An authored sequence handles loops and ordered side effects."""
        if not self.animate:
            return [None] * len(self.edges)
        steps = [e["step"] for e in self.edges]
        if any(step is not None for step in steps):
            if None in steps:
                raise ValueError(f"{self.name}: assign a step to every arrow in the sequence")
            return steps
        graph = TopologicalSorter()
        for edge in self.edges:
            graph.add(edge["b"], edge["a"])
        graph.prepare()
        departures = {}
        step = 1
        while graph.is_active():
            ready = graph.get_ready()
            departures.update(dict.fromkeys(ready, step))
            graph.done(*ready)
            step += 1
        return [departures[e["a"]] for e in self.edges]

    def render(self, lang):
        out = []
        a = out.append
        steps = self._edge_steps()
        tour = self.animate and not self.edges
        last_step = len(self.nodes) if tour else max((s for s in steps if s is not None), default=0)
        header = 44 if last_step else 0
        xlink = ' xmlns:xlink="http://www.w3.org/1999/xlink"' if last_step else ""
        a(f'<svg xmlns="http://www.w3.org/2000/svg"{xlink} viewBox="0 {-header} {self.w} {self.h + header}" '
          f'width="{self.w}" height="{self.h + header}" role="img" aria-label="{escape(tr(self.title, lang))}">')
        if self.out:
            a("<!-- Generated by devops-lab/docs/diagrams/build.py: edit the description there, not this file. -->")
        a(f"<title>{escape(tr(self.title, lang))}</title>")
        a("<defs>")
        for cname, c in EDGE.items():
            a(f'<marker id="arrow-{cname}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
              f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>')
        a("</defs>")
        a(f'<rect x="0" y="{-header}" width="{self.w}" height="{self.h + header}" fill="#FFFFFF"/>')
        if last_step:
            a("<style>@media (prefers-reduced-motion: reduce){.dot{display:none}}</style>")
            a(self._text(self.w / 2, -13, tr(self.title, lang), 21, "#20262E", anchor="middle", bold=True))
        if tour:
            # Each box takes a one-second turn. Keep the labels still and fully legible.
            cycle = last_step + 1
            a(f'<style>@media (prefers-reduced-motion: no-preference) {{'
              f'.tour-stop {{ animation: focus {cycle}s linear infinite; animation-delay: var(--delay) }}'
              f'@keyframes focus {{ 0%, {100 / cycle:.3f}%, 100% {{ stroke-width: 1.6 }}'
              f' {20 / cycle:.3f}%, {80 / cycle:.3f}% {{ stroke-width: 5 }} }} }}</style>')

        for x, y, w, h, title, align in self.lanes:
            a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{LANE_FILL}" stroke="{LANE_STROKE}"/>')
            if title:
                tx, anchor = (x + w - 14, "end") if align == "right" else (x + 14, "start")
                a(self._text(tx, y + 22, tr(title, lang), 12.5, LANE_TEXT, anchor=anchor, bold=True))

        for index, e in enumerate(self.edges):
            out.extend(self._edge(e, lang, index, steps[index], last_step + 1))

        for index, (nid, n) in enumerate(self.nodes.items()):
            out.extend(self._node(nid, n, lang, index if tour else None))

        for nt in self.notes:
            a(self._text(nt["x"], nt["y"], tr(nt["text"], lang), nt["size"], nt["color"], anchor=nt["anchor"],
                         bold=nt["bold"], italic=nt["italic"]))
        a("</svg>")
        return "\n".join(out) + "\n"

    def _text(self, x, y, s, size, color, anchor="start", bold=False, italic=False, mono=False, halo=False):
        attrs = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-size="{size}"', f'fill="{color}"',
                 f'font-family="{MONO if mono else FONT}"', f'text-anchor="{anchor}"']
        if bold:
            attrs.append('font-weight="600"')
        if italic:
            attrs.append('font-style="italic"')
        if halo:
            attrs.append('stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round" paint-order="stroke"')
        return f'<text {" ".join(attrs)}>{escape(s)}</text>'

    def _node(self, nid, n, lang, tour_index):
        fill, stroke, color, dash = KINDS[n["kind"]]
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        out = []
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        focus = f' class="tour-stop" style="--delay:{tour_index}s"' if tour_index is not None else ""
        if n["shape"] == "diamond":
            cx, cy = x + w / 2, y + h / 2
            out.append(f'<polygon points="{cx},{y} {x + w},{cy} {cx},{y + h} {x},{cy}" fill="{fill}" '
                       f'stroke="{stroke}" stroke-width="1.6"{dash_attr}{focus}/>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" '
                       f'stroke-width="1.6"{dash_attr}{focus}/>')
        label = tr(n["label"], lang).split("\n")
        sub = tr(n["sub"], lang)
        sub = sub.split("\n") if sub else []
        line_h, sub_h = SIZE * 1.3, SUB * 1.35
        total = len(label) * line_h + len(sub) * sub_h
        ty = y + (h - total) / 2 + SIZE * 0.98
        limit = w * (0.62 if n["shape"] == "diamond" else 1) - 14
        for s in label:
            out.append(self._text(x + w / 2, ty, s, SIZE, color, anchor="middle", bold=True))
            self._check(nid, s, text_width(s, SIZE) * 1.04, limit, lang)
            ty += line_h
        ty += 1
        for s in sub:
            out.append(self._text(x + w / 2, ty - SIZE * 0.98 + SUB * 0.98, s, SUB, color, anchor="middle", mono=True))
            self._check(nid, s, text_width(s, SUB, mono=True), limit, lang)
            ty += sub_h
        return out

    def _check(self, nid, s, width, limit, lang):
        if width > limit:
            print(f"  warning: {self.name} [{lang}] node '{nid}': '{s}' is ~{width:.0f}px for {limit:.0f}px",
                  file=sys.stderr)

    def _edge(self, e, lang, index, step, cycle):
        p0 = self.anchor(e["a"], e["sa"])
        p1 = self.anchor(e["b"], e["sb"])
        pts = [p0, *e["via"], p1]
        # Turn "x only" / "y only" waypoints into right angles: a waypoint may give one coordinate as None.
        fixed = [pts[0]]
        for i, p in enumerate(pts[1:-1], start=1):
            px = p[0] if p[0] is not None else fixed[-1][0]
            py = p[1] if p[1] is not None else fixed[-1][1]
            fixed.append((px, py))
        fixed.append(pts[-1])
        color = EDGE[e["color"]]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in fixed)
        dash = ' stroke-dasharray="6 5"' if e["dashed"] else ""
        edge_id = f"flow-{index}"
        id_attr = f' id="{edge_id}"' if step else ""
        out = [f'<path{id_attr} d="{d}" fill="none" stroke="{color}" stroke-width="1.8"{dash} '
               f'marker-end="url(#arrow-{e["color"]})"/>']
        if step:
            fill = "#2F6FDB" if e["color"] == "default" else color
            out.append(moving_dot(edge_id, fill, (step - 1, step), False, cycle))
        if e["label"]:
            if e["label_at"]:
                lx, ly = e["label_at"]
            else:   # middle of the longest segment
                best = max(range(len(fixed) - 1),
                           key=lambda i: abs(fixed[i + 1][0] - fixed[i][0]) + abs(fixed[i + 1][1] - fixed[i][1]))
                (x0, y0), (x1, y1) = fixed[best], fixed[best + 1]
                lx, ly = (x0 + x1) / 2, (y0 + y1) / 2 - (6 if y0 == y1 else -4)
            for i, s in enumerate(tr(e["label"], lang).split("\n")):
                out.append(self._text(lx, ly + i * 15, s, 12, color, anchor="middle", halo=True, italic=True))
        return out


DIAGRAMS: list[Diagram] = []


def diagram(name, w, h, title, out=None, *, animate=True):
    """out: another folder for the SVG files, relative to this script (for a diagram that belongs to another repo)."""
    d = Diagram(name, w, h, title, out, animate=animate)
    DIAGRAMS.append(d)
    return d


# ---------------------------------------------------------------------------------------------------------------------
# 00 — the whole chain

d = diagram("00-whole-chain", 1240, 640, T("The whole delivery chain", "完整的交付链"))
d.lane(16, 14, 1208, 92, T("1 · YOU", "1 · 你"))
d.node("push", 30, 44, 220, 50, "person", T("git push on dev", "推送到 dev"), "repos/back · repos/front")
d.note(280, 74, T("A commit is all it takes: everything until staging is automatic.",
                  "只需一次提交：直到预发布环境的一切都是自动的。"), italic=True)

d.lane(16, 118, 1208, 128, T("2 · BACK / FRONT PIPELINE  (automatic, each repo)", "2 · BACK / FRONT 流水线（自动，每个仓库各一条）"))
d.row(170, 58, 30, 30, [
    ("lint", 110, "app", "lint", "quality"),
    ("unit", 116, "app", "test:unit", "test"),
    ("build", 130, "app", "image:build", "image"),
    ("scan", 130, "app", "image:scan", "scan"),
    ("bump", 140, "app", "staging:bump", "staging"),
])
d.node("registry", 806, 170, 220, 58, "store", T("Container registry", "容器镜像仓库"), "back:sha-… · front:sha-…")
d.edge("push", "lint", ("b", 0.25), "t", step=1)
d.edge("lint", "unit", step=2)
d.edge("unit", "build", step=3)
d.edge("build", "scan", step=5)
d.edge("scan", "bump", step=6)
d.edge("build", "registry", "t", ("t", 0.3), via=[(None, 158), (872, None)], label=T("docker push", "docker push"),
       label_at=(640, 152), step=4)

d.lane(16, 258, 1208, 150, T("3 · DEPLOY PIPELINE ON main  (automatic)", "3 · main 上的 DEPLOY 流水线（自动）"))
d.row(318, 62, 30, 16, [
    ("stagingyml", 140, "store", T("deploy repo", "deploy 仓库"), "staging.yml"),
    ("validate", 96, "deploy", "validate", None),
    ("prepare", 96, "deploy", "prepare", None),
    ("gateway", 136, "deploy", "gateway:apply", None),
    ("storage", 146, "deploy", "storage:staging", None),
    ("deploystg", 136, "deploy", "deploy:staging", None),
    ("e2e", 120, "deploy", "e2e:staging", None),
])
d.node("stagingsite", 1030, 318, 180, 62, "env", T("Staging", "预发布环境"), "staging.localhost")
d.edge("bump", "stagingyml", "b", "t", via=[(None, 290), (105, None)],
       label=T("commit by pipeline-bot", "pipeline-bot 提交"), label_at=(430, 284), step=7)
for step, (a_, b_) in enumerate([("stagingyml", "validate"), ("validate", "prepare"), ("prepare", "gateway"),
                                  ("gateway", "storage"), ("storage", "deploystg"), ("deploystg", "e2e"),
                                  ("e2e", "stagingsite")], start=8):
    d.edge(a_, b_, step=step)
d.edge("registry", "deploystg", ("b", 0.75), "t", dashed=True, color="green",
       label=T("pulls images", "拉取镜像"), label_at=(950, 296), step=12)

d.lane(16, 420, 1208, 150, T("4 · PRODUCTION  (a person decides)", "4 · 生产环境（由人决定）"))
d.row(480, 62, 30, 22, [
    ("release", 196, "person", T("release + instance.yml", "release 与 instance.yml"), T("merge request", "合并请求")),
    ("click", 150, "person", T("click ▸", "点击 ▸"), "demo:lancer"),
    ("infra", 140, "deploy", "demo:infra", "Terraform"),
    ("socle", 140, "deploy", "demo:socle", "Ansible"),
    ("deployer", 150, "deploy", "demo:deployer", "Ansible"),
])
d.node("demosite", 1030, 480, 180, 62, "env", T("Lab demo", "demo 实验室"), "demo.localhost")
for step, (a_, b_) in enumerate([("release", "click"), ("click", "infra"), ("infra", "socle"),
                                  ("socle", "deployer"), ("deployer", "demosite")], start=15):
    d.edge(a_, b_, step=step)

d.node("gatewaybar", 16, 584, 1208, 42, "infra",
       T("Every request to a site and every SSH connection to a server goes through the gateway (app-gateway)",
         "对站点的每个请求、对服务器的每个 SSH 连接，都经过网关（app-gateway）"))

# ---------------------------------------------------------------------------------------------------------------------
# 01 — the pipeline of an app repo (lesson 1)

d = diagram("01-app-pipeline", 1000, 330, T("The five stages of the back and front pipelines", "back 和 front 流水线的五个阶段"))
d.node("push", 16, 64, 130, 58, "person", T("git push", "git push"), T("on dev", "到 dev"))
x = 198
for sid, stage, job in [("s1", "quality", "lint"), ("s2", "test", "test:unit"), ("s3", "image", "image:build"),
                        ("s4", "scan", "image:scan"), ("s5", "staging", "staging:bump")]:
    d.lane(x, 20, 146, 128, T(f"stage · {stage}", f"阶段 · {stage}"))
    d.node(sid, x + 9, 64, 128, 58, "app", job, None)
    x += 158
d.edge("push", "s1", step=1)
d.edge("s1", "s2", step=2)
d.edge("s2", "s3", step=3)
d.edge("s3", "s4", step=4)
d.edge("s4", "s5", step=5)

d.note(24, 196, T("When a job goes red, the stages after it never start:", "某个作业变红后，它后面的阶段都不会开始："),
       bold=True, color="#333")
d.row(220, 56, 207, 30, [
    ("f1", 128, "app", T("lint ✓", "lint ✓"), None),
    ("f2", 128, "danger", T("test:unit ✗", "test:unit ✗"), None),
    ("f3", 128, "skip", "image:build", T("not started", "未开始")),
    ("f4", 128, "skip", "image:scan", T("not started", "未开始")),
    ("f5", 128, "skip", "staging:bump", T("not started", "未开始")),
])
d.edge("f1", "f2", step=2)
d.edge("f2", "f3", color="red", dashed=True, step=0)
d.edge("f3", "f4", color="red", dashed=True, step=0)
d.edge("f4", "f5", color="red", dashed=True, step=0)
d.note(207, 306, T("No image is pushed, so staging never sees a commit that failed its tests.",
                   "不会推送任何镜像，所以没通过测试的提交永远到不了预发布环境。"), italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 02 — inside image:build (lesson 2)

d = diagram("02-image-build", 1000, 380, T("What image:build does before it pushes", "image:build 在推送之前做了什么"))
d.lane(16, 16, 968, 150, T("job image:build  (one throwaway world per run)", "作业 image:build（每次运行一个一次性环境）"))
d.row(66, 78, 30, 22, [
    ("b1", 140, "app", T("1 · build", "1 · 构建"), "Dockerfile"),
    ("b2", 140, "app", T("2 · throwaway", "2 · 一次性"), "MySQL + MinIO"),
    ("b3", 140, "app", T("3 · migrate", "3 · 迁移"), T("with the new\nimage", "使用新镜像")),
    ("b4", 140, "app", T("4 · start", "4 · 启动"), T("the back", "back")),
    ("b5", 140, "app", T("5 · call it", "5 · 调用"), "/health"),
    ("b6", 140, "app", T("6 · push", "6 · 推送"), "docker push"),
])
for a_, b_ in [("b1", "b2"), ("b2", "b3"), ("b3", "b4"), ("b4", "b5"), ("b5", "b6")]:
    d.edge(a_, b_)
d.node("registry", 760, 220, 210, 62, "store", T("Container registry", "容器镜像仓库"), "back:sha-097ac4b3")
d.edge("b6", "registry", "b", "t", via=[(None, 200), (865, None)], color="green")
d.node("fail", 259, 220, 330, 62, "danger", T("Any step fails → job red", "任一步失败 → 作业变红"),
       T("nothing is pushed", "不推送任何东西"))
d.edge("b3", "fail", "b", "t", color="red", dashed=True)
d.note(30, 330, T("Step 5 answers {\"version\":\"sha-097ac4b3\"}: the image reports the same tag it is pushed under.",
                  "第 5 步返回 {\"version\":\"sha-097ac4b3\"}：镜像报告的版本就是它被推送时的标签。"), italic=True)
d.note(30, 352, T("That exact image runs on staging and later in production. It is never rebuilt.",
                  "预发布环境和之后的生产环境运行的都是这同一个镜像，它不会被重新构建。"), italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 03 — staging:bump, the bridge between repos (lesson 3)

d = diagram("03-staging-bump", 1000, 310, T("staging:bump writes the new tag into the deploy repo", "staging:bump 把新标签写进 deploy 仓库"))
d.node("bback", 24, 40, 190, 62, "app", T("back pipeline", "back 流水线"), "staging:bump")
d.node("bfront", 24, 170, 190, 62, "app", T("front pipeline", "front 流水线"), "staging:bump")
d.node("api", 290, 98, 200, 76, "infra", T("GitLab API", "GitLab API"), "DEPLOY_REPO_TOKEN")
d.node("commit", 560, 90, 210, 92, "store", T("deploy · main", "deploy · main"),
       T("staging.yml: 1 line\nauthor: pipeline-bot", "staging.yml：改 1 行\n作者：pipeline-bot"))
d.node("dpipe", 830, 98, 150, 76, "deploy", T("deploy pipeline", "deploy 流水线"), T("starts", "启动"))
d.edge("bback", "api", "r", ("l", 0.3), via=[(250, None), (None, 120.8)], label=T("new tag", "新标签"), label_at=(250, 70))
d.edge("bfront", "api", "r", ("l", 0.7), via=[(250, None), (None, 151.2)], label=T("new tag", "新标签"), label_at=(250, 222))
d.edge("api", "commit", label=T("commit", "提交"))
d.edge("commit", "dpipe")
d.note(290, 210, T("Both repos bumped at the same moment?", "两个仓库同时写入？"), bold=True, color="#333")
d.note(290, 230, T("The script retries on the newest staging.yml.", "脚本会基于最新的 staging.yml 重试。"), italic=True)
d.note(24, 290, T("Git is the only place that says what runs where.", "“哪里运行什么”只由 Git 说了算。"), bold=True, color="#2E8B57")

# ---------------------------------------------------------------------------------------------------------------------
# 04 — the deploy pipeline for staging (lesson 4)

d = diagram("04-deploy-staging", 1000, 370, T("The deploy pipeline updates and tests staging", "deploy 流水线更新并测试预发布环境"))
d.row(40, 84, 16, 14, [
    ("trig", 118, "store", T("commit\non main", "main 上的\n提交"), "staging.yml"),
    ("v", 120, "deploy", "validate", T("checks repo,\nno server", "检查仓库，\n不碰服务器")),
    ("p", 120, "deploy", "prepare", T("waits for\nboth images", "等待两个\n镜像就绪")),
    ("g", 130, "deploy", "gateway:apply", T("hosts, cert,\nSSH ports", "主机名、证书、\nSSH 端口")),
    ("s", 140, "deploy", "storage:staging", T("bucket, database,\none user each", "存储桶、数据库，\n各有一个用户")),
    ("ds", 140, "deploy", "deploy:staging", T("pull, migrate,\nrestart, check", "拉取、迁移、\n重启、检查")),
    ("e", 128, "deploy", "e2e:staging", T("calls the site\nover HTTPS", "经 HTTPS\n访问站点")),
])
for a_, b_ in [("trig", "v"), ("v", "p"), ("p", "g"), ("g", "s"), ("s", "ds"), ("ds", "e")]:
    d.edge(a_, b_)
d.node("site", 590, 214, 200, 62, "env", T("Staging site", "预发布站点"), "https://staging.localhost")
d.node("envs", 340, 214, 200, 62, "infra", T("Operate ▸ Environments", "Operate ▸ Environments"),
       T("what runs where", "哪里运行什么"))
d.node("tests", 846, 214, 140, 62, "infra", T("Tests tab", "Tests 标签页"), T("e2e report", "e2e 报告"))
d.edge("ds", "site", ("b", 0.4), "t", via=[(None, 180), (690, None)], color="green", label=T("serves", "提供服务"),
       label_at=(640, 176))
d.edge("ds", "envs", ("b", 0.2), "t", via=[(None, 160), (440, None)], label=T("records", "记录"), label_at=(470, 156))
d.edge("e", "tests", ("b", 0.375), "t")
d.note(16, 318, T("Nobody clicks anything: a commit on main of deploy is enough.", "不需要任何人点击：deploy 的 main 上有提交就够了。"),
       italic=True)
d.note(16, 342, T("A red e2e:staging does not roll staging back: the deployment is done, read the report.",
                  "e2e:staging 变红不会回滚预发布环境：部署已经完成，去读报告。"), italic=True, color="#B42318")

# ---------------------------------------------------------------------------------------------------------------------
# 05 — shipping a release to production (lesson 5)

d = diagram("05-release", 1000, 420, T("Production changes only through a release and a click", "生产环境只通过发布和一次点击来改变"))
d.lane(16, 14, 968, 136, T("IN GIT  ·  repo deploy", "在 GIT 中 · deploy 仓库"))
d.row(52, 76, 30, 26, [
    ("stg", 190, "store", "staging.yml", T("tags that passed\nstaging", "在预发布环境\n验证过的标签")),
    ("rel", 190, "store", "releases/1.2.0.yml", T("pins the front +\nback pair", "固定 front +\nback 这一对")),
    ("inst", 200, "store", "instance.yml", "release: 1.2.0"),
    ("mr", 260, "person", T("merge request", "合并请求"), T("validate ✓ → merge", "validate ✓ → 合并")),
])
d.edge("stg", "rel")
d.edge("rel", "inst")
d.edge("inst", "mr")

d.lane(16, 168, 968, 150, T("IN GITLAB  ·  pipeline on main", "在 GITLAB 中 · main 上的流水线"), align="right")
d.row(212, 76, 30, 22, [
    ("click", 160, "person", T("click ▸", "点击 ▸"), "demo:lancer"),
    ("infra", 140, "deploy", "demo:infra", "Terraform"),
    ("socle", 140, "deploy", "demo:socle", "Ansible"),
    ("dep", 150, "deploy", "demo:deployer", "Ansible"),
])
d.node("demo", 778, 212, 190, 76, "env", T("Lab demo", "demo 实验室"), "https://demo.localhost")
d.edge("mr", "click", "b", "t", via=[(None, 160), (110, None)], label=T("pipeline on main", "main 上的流水线"),
       label_at=(470, 156))
for a_, b_ in [("click", "infra"), ("infra", "socle"), ("socle", "dep"), ("dep", "demo")]:
    d.edge(a_, b_)
d.note(16, 350, T("Try first: launch demo:lancer with PLAN_SEULEMENT=1 → Terraform shows the plan and applies nothing.",
                  "先试一下：带 PLAN_SEULEMENT=1 启动 demo:lancer → Terraform 只显示计划，不做任何改动。"), italic=True)
d.note(16, 374, T("Roll back: set release: 1.0.0 again, merge, click ▸. Nothing is rebuilt.",
                  "回滚：重新设置 release: 1.0.0，合并，点击 ▸。不需要重新构建任何东西。"), italic=True)
d.note(16, 398, T("Git says WHAT the lab runs; the click says NOW.", "Git 说明实验室运行“什么”；点击表示“现在”。"),
       bold=True, color="#2E8B57")

# ---------------------------------------------------------------------------------------------------------------------
# 06 — Terraform (lesson 6)

d = diagram("06-terraform", 1000, 380, T("Terraform: plan, check, apply, remember", "Terraform：计划、检查、应用、记住"))
d.node("tf", 24, 40, 200, 70, "store", "main.tf", T("what should exist", "应该存在什么"))
d.node("state", 24, 170, 200, 70, "store", T("state in GitLab", "GitLab 中的 state"), T("what exists now", "现在存在什么"))
d.node("plan", 290, 100, 190, 80, "deploy", T("terraform plan", "terraform plan"), T("3 to add, 0 to change,\n0 to destroy", "3 to add, 0 to change,\n0 to destroy"))
d.node("q", 540, 80, 170, 120, "infra", T("destroys\nsomething?", "要销毁\n东西吗？"), None, shape="diamond")
d.node("apply", 780, 40, 196, 70, "deploy", T("terraform apply", "terraform apply"), T("creates / changes", "创建 / 修改"))
d.node("stop", 780, 170, 196, 80, "danger", T("job stops red", "作业变红停止"),
       T("relaunch with\nPROD_REPLACE_VM=1", "用 PROD_REPLACE_VM=1\n重新启动"))
d.node("real", 780, 290, 196, 64, "env", T("server, bucket, DB", "服务器、存储桶、数据库"),
       T("(container, MinIO,\nshared MySQL)", "（容器、MinIO、\n共享 MySQL）"))
d.edge("tf", "plan", "r", ("l", 0.3), via=[(257, None), (None, 124)], step=1)
d.edge("state", "plan", "r", ("l", 0.7), via=[(257, None), (None, 156)], step=1)
d.edge("plan", "q", step=2)
d.edge("q", "apply", "t", "l", via=[(None, 75)], label=T("no", "否"), color="green", step=3)
d.edge("q", "stop", "b", "l", via=[(None, 210)], label=T("yes", "是"), color="red", step=3)
d.edge("apply", "real", "r", "r", via=[(992, None), (None, 322)], color="green", step=4)
d.edge("real", "state", "l", "b", via=[(124, None)], dashed=True, color="purple",
       label=T("state updated", "state 已更新"), label_at=(470, 316), step=5)
d.note(290, 248, T("Read the Plan: line first.", "先读 Plan: 那一行。"), bold=True, color="#333")
d.note(290, 268, T("Run it twice: the 2nd plan says", "运行两次：第二次的计划显示"), italic=True)
d.note(290, 286, "No changes.", italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 07 — Ansible (lesson 7)

d = diagram("07-ansible", 1000, 380, T("After the click: create, prepare, deploy", "点击之后：创建、准备、部署"))
d.row(30, 70, 24, 50, [
    ("infra", 220, "deploy", "demo:infra", T("Terraform: empty server", "Terraform：空服务器")),
    ("socle", 250, "deploy", "demo:socle", "ansible/socle.yml"),
    ("dep", 260, "deploy", "demo:deployer", "ansible/deployer.yml"),
])
d.edge("infra", "socle", label="SSH")
d.edge("socle", "dep")
d.note(294, 124, T("every task: ok (already right)", "每个任务：ok（已经正确）"), italic=True)
d.note(294, 142, T("or changed (Ansible fixed it)", "或 changed（Ansible 已修正）"), italic=True)
d.lane(16, 168, 968, 132, T("demo:deployer, in this order", "demo:deployer，按这个顺序"))
d.row(206, 66, 30, 16, [
    ("t1", 138, "deploy", T("settings", "配置"), ".env"),
    ("t2", 138, "deploy", T("images", "镜像"), "docker pull"),
    ("t3", 150, "store", T("back up DB", "备份数据库"), T("before migrating", "迁移之前")),
    ("t4", 138, "deploy", T("migrations", "迁移"), "bin/migrate.php"),
    ("t5", 138, "env", T("start", "启动"), T("new version", "新版本")),
    ("t6", 138, "deploy", T("checks", "检查"), "/health"),
])
for a_, b_ in [("t1", "t2"), ("t2", "t3"), ("t3", "t4"), ("t4", "t5"), ("t5", "t6")]:
    d.edge(a_, b_)
d.edge("dep", "t1", "b", "t", via=[(None, 160), (99, None)])
d.note(24, 330, T("Until “start”, the previous version keeps serving the site.", "在“启动”之前，旧版本一直在提供服务。"),
       bold=True, color="#2E8B57")
d.note(24, 354, T("Run demo:lancer twice: the second PLAY RECAP shows changed=0.",
                  "运行两次 demo:lancer：第二次的 PLAY RECAP 显示 changed=0。"), italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 08 — secrets and runners (lesson 8)

d = diagram("08-secrets-runners", 1000, 360, T("Secrets come from GitLab, jobs run on a runner", "密钥来自 GitLab，作业运行在 runner 上"))
d.node("vars", 24, 110, 240, 84, "store", T("CI/CD variables", "CI/CD 变量"),
       T("Settings ▸ CI/CD ▸ Variables\nnever in the repo", "Settings ▸ CI/CD ▸ Variables\n绝不放在仓库里"))
d.node("jmain", 360, 40, 250, 70, "app", T("job on main", "main 上的作业"), T("protected branch", "受保护分支"))
d.node("jfeat", 360, 196, 250, 70, "danger", T("job on a feature branch", "功能分支上的作业"),
       T("no protected variable", "拿不到受保护变量"))
d.node("runner", 706, 110, 270, 84, "infra", T("runner (a machine)", "runner（一台机器）"),
       T("tags: back-runner, front-runner,\nstaging-runner, deploy-runner", "tags: back-runner, front-runner,\nstaging-runner, deploy-runner"))
d.edge("vars", "jmain", "r", "l", via=[(312, None), (None, 75)], color="green", label=T("all variables", "全部变量"),
       label_at=(430, 30))
d.edge("vars", "jfeat", "r", "l", via=[(312, None), (None, 231)], color="red", dashed=True,
       label=T("unprotected only", "仅非受保护变量"), label_at=(440, 290))
d.edge("jmain", "runner", "r", ("l", 0.3), via=[(658, None), (None, 135.2)])
d.edge("jfeat", "runner", "r", ("l", 0.7), via=[(658, None), (None, 168.8)])
d.note(24, 238, "Masked", bold=True, color="#333")
d.note(24, 256, T("→ prints as [MASKED] in logs", "→ 日志中显示为 [MASKED]"), italic=True)
d.note(24, 280, "Protected", bold=True, color="#333")
d.note(24, 298, T("→ only pipelines of main", "→ 只给 main 的流水线"), italic=True)
d.note(24, 322, "File", bold=True, color="#333")
d.note(24, 340, T("→ the job gets a file path", "→ 作业拿到一个文件路径"), italic=True)
d.note(706, 230, T("A job picks a runner by tag:", "作业通过标签选择 runner："), bold=True, color="#333")
d.note(706, 250, "tags: [deploy-runner]", italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 09 — a migration through the chain (lesson 9)

d = diagram("09-migration", 1000, 330, T("One migration file, applied once in every environment", "一个迁移文件，在每个环境中各执行一次"))
d.node("sql", 24, 50, 190, 80, "person", T("new file", "新文件"), "migrations/\n003_….sql")
d.node("m1", 290, 50, 200, 80, "app", "image:build", T("throwaway DB:\n001, 002, 003", "一次性数据库：\n001、002、003"))
d.node("m2", 540, 50, 200, 80, "deploy", "deploy:staging", T("app_staging:\nonly 003", "app_staging：\n只执行 003"))
d.node("m3", 790, 50, 190, 80, "deploy", "demo:deployer", T("app_demo: backup,\nthen 003", "app_demo：\n先备份，再 003"))
d.edge("sql", "m1", label=T("push on dev", "推送到 dev"), label_at=(252, 40))
d.edge("m1", "m2", label="staging:bump", label_at=(515, 40))
d.edge("m2", "m3", label=T("release + ▸", "发布 + ▸"), label_at=(765, 40))
d.node("bad", 290, 186, 200, 62, "danger", T("SQL error", "SQL 错误"), T("job red, no image", "作业变红，无镜像"))
d.edge("m1", "bad", "b", "t", color="red", dashed=True)
d.note(540, 204, T("schema_migrations remembers what ran,", "schema_migrations 记录已执行的迁移，"), italic=True)
d.note(540, 222, T("so each file runs exactly once.", "所以每个文件只执行一次。"), italic=True)
d.note(24, 290, T("Never edit a merged migration: add a new file.", "已合并的迁移绝不修改：新增一个文件。"), bold=True,
       color="#B42318")
d.note(24, 312, T("It must work while the old code still runs: the old version serves during the migration.",
                  "它必须在旧代码仍在运行时也能工作：迁移期间提供服务的是旧版本。"), italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 10 — the gateway (lesson 10)

d = diagram("10-gateway", 1000, 400, T("The gateway: one door for every site and server", "网关：所有站点和服务器的唯一入口"))
rows = [
    ("r1", "https://staging.localhost", "d1", "env", T("staging front", "预发布 front"), T("HTTP on app-edge", "app-edge 上的 HTTP")),
    ("r2", "https://demo.localhost", "d2", "env", T("demo front ×2", "demo front ×2"), T("each copy in turn", "轮流交给每个副本")),
    ("r3", T("http://  (same names)", "http://（同样的名称）"), "d3", "infra", T("redirect to HTTPS", "重定向到 HTTPS"), None),
    ("r4", T("any other name", "其他任何名称"), "d4", "danger", "404", T("No site is published…", "No site is published…")),
    ("r5", "ssh -p 2222", "d5", "env", T("lab server", "实验室服务器"), T("SSH bytes, unread", "SSH 字节，不解读")),
]
y = 30
for rid, req, did, kind, dest, sub in rows:
    d.node(rid, 24, y, 250, 52, "person", req, None)
    d.node(did, 736, y, 240, 52, kind, dest, sub)
    y += 68
d.node("gw", 370, 30, 260, 324, "infra", T("app-gateway", "app-gateway"),
       T("HAProxy\n:80  :443  :2222\n\nstatus page\nlocalhost:8404", "HAProxy\n:80  :443  :2222\n\n状态页\nlocalhost:8404"))
for i, (rid, _, did, *_r) in enumerate(rows):
    yy = 30 + i * 68 + 26
    d.edge(rid, "gw", "r", ("l", (yy - 30) / 324), step=2 * i + 1)
    d.edge("gw", did, ("r", (yy - 30) / 324), "l", color="red" if did == "d4" else "default", step=2 * i + 2)
d.note(24, 382, T("HTTPS ends at the gateway: it is the only place that holds the certificate and its key.",
                  "HTTPS 在网关处终结：只有网关持有证书及其私钥。"), italic=True)

# ---------------------------------------------------------------------------------------------------------------------
# 11 — upload a file (lesson 11)

d = diagram("11-upload", 1000, 430, T("Uploading a document: file in S3, row in MySQL", "上传文档：文件进 S3，记录进 MySQL"))
d.row(36, 70, 24, 40, [
    ("br", 150, "person", T("browser", "浏览器"), T("click Upload", "点击 Upload")),
    ("gw", 150, "infra", T("gateway", "网关"), "HTTPS"),
    ("fr", 190, "app", "front", T("streams the body,\ndoes not read it", "直接转发请求体，\n不读取")),
    ("bk", 330, "app", "back", T("1 · checks title, size, type\n(type read from the content)", "1 · 检查标题、大小、类型\n（类型根据内容判断）")),
])
d.edge("br", "gw", step=1)
d.edge("gw", "fr", step=2)
d.edge("fr", "bk", step=3)
d.node("s3", 594, 170, 180, 76, "store", T("2 · bucket first", "2 · 先写存储桶"), "app-staging-media\ndocuments/<key>")
d.node("db", 794, 170, 180, 76, "store", T("3 · then the row", "3 · 再写记录"), T("MySQL documents", "MySQL documents"))
d.edge("bk", "s3", ("b", 0.3), "t", color="green", step=4)
d.edge("bk", "db", ("b", 0.84), "t", color="green", step=5)
d.note(24, 172, T("Why this order?", "为什么是这个顺序？"), bold=True, color="#333")
d.note(24, 192, T("A row never points to a missing file.", "记录永远不会指向不存在的文件。"), italic=True)
d.note(24, 210, T("Row fails → the back removes the file.", "记录写入失败 → back 删除文件。"), italic=True)
d.note(24, 228, T("New file → new key, then old one removed.", "换新文件 → 先写新键，再删旧文件。"), italic=True)

d.lane(16, 274, 968, 140, T("ONE KEY PER ENVIRONMENT  (proved by storage:staging)", "每个环境一把密钥（由 storage:staging 证明）"))
d.node("key", 40, 318, 200, 70, "infra", T("staging's key", "预发布环境的密钥"), "app-staging")
d.node("ok", 420, 300, 260, 50, "env", "app-staging-media", "200 allowed")
d.node("no", 420, 358, 260, 50, "danger", "app-demo-media", "403 refused")
d.edge("key", "ok", ("r", 0.3), "l", via=[(330, None), (None, 325)], color="green", step=6)
d.edge("key", "no", ("r", 0.7), "l", via=[(330, None), (None, 383)], color="red", dashed=True, step=6)
d.note(710, 330, T("Staging can never read,", "预发布环境永远无法读取"), italic=True)
d.note(710, 348, T("or delete, a lab's files.", "或删除实验室的文件。"), italic=True)


# =====================================================================================================================
# docs/local/GITLAB-CI.md — reading the .gitlab-ci.yml files
# =====================================================================================================================

# ci-01 — how one job runs (step 2)

d = diagram("ci-01-job-run", 1000, 380, T("How one job runs, from start to finish", "一个作业从开始到结束是怎样运行的"))
d.row(40, 76, 20, 18, [
    ("j1", 145, "infra", T("1 · runner", "1 · runner"), T("asks GitLab,\ngets the job", "向 GitLab 领到\n作业")),
    ("j2", 145, "app", T("2 · container", "2 · 容器"), T("new, from\nthe job's image", "用作业的 image\n新建")),
    ("j3", 145, "app", T("3 · copy repo", "3 · 复制仓库"), T("at the\npipeline's commit", "流水线那个\n提交的内容")),
    ("j4", 145, "app", T("4 · script", "4 · script"), T("line by line", "逐行运行")),
    ("j5", 145, "app", T("5 · after_script", "5 · after_script"), T("always, even\nafter a failure", "总会运行，\n失败后也运行")),
    ("j6", 145, "skip", T("6 · thrown away", "6 · 扔掉"), T("the container\nis deleted", "容器被删除")),
])
for a_, b_ in [("j1", "j2"), ("j2", "j3"), ("j3", "j4"), ("j4", "j5"), ("j5", "j6")]:
    d.edge(a_, b_)
d.node("red", 330, 200, 230, 64, "danger", T("a line fails", "某一行失败"), T("the job stops, red", "作业停止，变红"))
d.edge("j4", "red", ("b", 0.2), ("t", 0.904), color="red", dashed=True)
d.lane(600, 176, 384, 150, T("WHAT SURVIVES THE CONTAINER", "容器扔掉后还留下什么"))
d.node("s1", 616, 214, 170, 70, "store", T("pushed image\nor commit", "推送的镜像\n或提交"), None)
d.node("s2", 800, 214, 170, 70, "store", "artifacts", T("files GitLab keeps", "GitLab 保留的文件"))
d.edge("j4", "s1", ("b", 0.8), ("t", 0.055), color="green")
d.note(20, 312, T("Every job starts clean: install its tools in before_script, or pick an image that has them.",
                  "每个作业都从干净的容器开始：在 before_script 中安装工具，或选一个自带工具的镜像。"), italic=True)
d.note(20, 336, T("In the lab the runner shares this PC's Docker with its jobs, so a job can run docker build.",
                  "在实验环境中，runner 把这台电脑的 Docker 共享给作业，所以作业可以运行 docker build。"), italic=True)
d.note(20, 360, T("Seen in GitLab as: one box of the pipeline, and its log.", "在 GitLab 中看到的是：流水线中的一个方框，以及它的日志。"),
       italic=True)

# ci-02 — the workflow rules of the deploy repo (step 5.1)

d = diagram("ci-02-workflow-rules", 1000, 380, T("workflow: rules, tested from the top", "workflow: rules，从上往下检查"))
d.node("ev", 20, 150, 170, 60, "person", T("a push, or a\nmerge request", "一次推送，\n或一个合并请求"), None)
d.node("q1", 225, 125, 200, 110, "infra", T("merge request\nevent?", "合并请求\n事件？"), "rule 1", shape="diamond")
d.node("q2", 465, 125, 200, 110, "infra", T("branch with an\nopen MR?", "分支已有打开的\n合并请求？"), "rule 2", shape="diamond")
d.node("q3", 705, 125, 200, 110, "infra", T("a branch?", "是分支？"), "rule 3", shape="diamond")
d.node("p1", 240, 290, 170, 56, "env", T("pipeline", "有流水线"), None)
d.node("p2", 480, 290, 170, 56, "danger", T("no pipeline", "没有流水线"), "when: never")
d.node("p3", 720, 290, 170, 56, "env", T("pipeline", "有流水线"), None)
d.node("p4", 720, 16, 170, 56, "skip", T("no pipeline", "没有流水线"), T("nothing matched", "没有规则匹配"))
d.edge("ev", "q1")
d.edge("q1", "q2", label=T("no", "否"))
d.edge("q2", "q3", label=T("no", "否"))
d.edge("q1", "p1", "b", "t", label=T("yes", "是"), color="green", label_at=(342, 270))
d.edge("q2", "p2", "b", "t", label=T("yes", "是"), color="red", label_at=(582, 270))
d.edge("q3", "p3", "b", "t", label=T("yes", "是"), color="green", label_at=(822, 270))
d.edge("q3", "p4", "t", "b", label=T("no", "否"), label_at=(822, 102))
d.note(20, 40, T("The first rule that matches decides.", "第一条匹配的规则说了算。"), bold=True, color="#333")
d.note(20, 60, T("No rule matches = no pipeline.", "没有一条匹配 = 没有流水线。"), italic=True)
d.note(20, 372, T("Rule 2 stops one push from giving two identical pipelines (one for the branch, one for its merge request).",
                  "规则 2 防止一次推送产生两条一样的流水线（一条给分支，一条给它的合并请求）。"), italic=True)

# ci-03 — from the file to the pipeline (step 3)

d = diagram("ci-03-file-to-pipeline", 1000, 492, T("From the file to the pipeline: what each block does",
                                                  "从文件到流水线：每一块做什么"))
d.note(30, 28, T("IN .gitlab-ci.yml", "在 .gitlab-ci.yml 中"), bold=True, color=LANE_TEXT, size=12.5)
d.note(560, 28, T("WHAT YOU SEE IN GITLAB", "在 GITLAB 中看到的"), bold=True, color=LANE_TEXT, size=12.5)
blocks = [
    ("workflow:", T("rules for the whole pipeline", "整条流水线的规则"), T("Is there a pipeline at all?", "到底有没有流水线？"),
     T("none for a tag without v", "不以 v 开头的标签没有")),
    ("stages:", "[quality, test, image, scan, staging]", T("The columns, left to right", "各列，从左到右"),
     T("a column waits for the one before", "一列等前一列变绿")),
    ("default: tags:", "[front-runner]", T("Which runner takes the jobs", "由哪个 runner 接作业"),
     "Admin › CI/CD › Runners"),
    ("lint:  image:  script:", T("a job: name, container, commands", "一个作业：名字、容器、命令"),
     T("One box in a column, and its log", "列中的一个方框，以及它的日志"), T("red = the first failing line", "红 = 第一条失败的命令")),
    (T("rules:  (on a job)", "rules:（作业上）"), 'if: $CI_COMMIT_BRANCH == "dev"', T("The box exists only on dev", "这个方框只在 dev 上出现"),
     T("no staging:bump elsewhere", "其他分支没有 staging:bump")),
    ("needs:", '["image:scan"]', T("Starts as soon as that job is green", "那个作业一变绿就开始"),
     T("and receives its artifacts", "并接收它的制品")),
]
y = 46
for i, (code, sub, gl, glsub) in enumerate(blocks):
    d.node(f"f{i}", 20, y, 400, 58, "store", code, sub)
    d.node(f"g{i}", 550, y, 430, 58, "infra", gl, glsub)
    d.edge(f"f{i}", f"g{i}", step=i + 1)
    y += 70
d.note(20, 480, T("The file travels with the code: a branch can try a pipeline change without touching main.",
                  "这个文件跟着代码走：分支上可以试验流水线的修改，而不影响 main。"), italic=True)

# ci-04 — the back's image:build builds a small world (step 4)

d = diagram("ci-04-back-image-build", 1000, 400, T("The back's image:build: a small world, built and destroyed",
                                                  "back 的 image:build：搭起一个小世界，用完拆掉"))
d.node("job", 20, 150, 170, 76, "app", "image:build", T("docker CLI\ncontainer", "docker CLI\n容器"))
d.lane(220, 30, 530, 270, T("1 · PRIVATE NETWORK  back-ci-net-<job id>", "1 · 私有网络 back-ci-net-<作业 id>"))
d.node("db", 246, 72, 220, 64, "store", T("2 · throwaway MySQL", "2 · 临时 MySQL"), "docker/ci.env")
d.node("s3", 506, 72, 220, 64, "store", T("3 · throwaway MinIO", "3 · 临时 MinIO"), T("creates its bucket", "创建自己的存储桶"))
d.node("mig", 246, 196, 220, 84, "app", T("4 · migrate ×2", "4 · 迁移 ×2"),
       T("the image runs\nbin/migrate.php;\n2nd: Nothing to migrate", "由镜像运行\nbin/migrate.php；\n第 2 次：Nothing to migrate"))
d.node("run", 506, 196, 220, 84, "app", T("5 · back + 3 checks", "5 · back + 3 项检查"),
       T("health?db=1&storage=1\na visit is written\nbin/smoke.php", "health?db=1&storage=1\n写入一次访问\nbin/smoke.php"))
d.edge("job", "mig", "r", "l", via=[(206, None), (None, 238)], label=T("starts", "启动"), label_at=(205, 140), step=1)
d.edge("mig", "db", "t", "b", color="green", step=2)
d.edge("run", "db", ("t", 0.15), ("b", 0.85), color="green", dashed=True, step=3)
d.edge("run", "s3", "t", "b", color="green", dashed=True, step=3)
d.node("push", 790, 72, 190, 64, "app", T("6 · docker push", "6 · docker push"), T("only now", "直到这时才推送"))
d.node("reg", 790, 166, 190, 60, "store", T("registry", "镜像仓库"), "back:sha-…")
d.node("clean", 790, 254, 190, 76, "infra", "after_script", T("removes the 3\ncontainers + network", "删除 3 个容器\n和网络"))
d.edge("run", "push", "r", "l", via=[(760, None), (None, 104)], step=4)
d.edge("push", "reg", "b", "t", color="green", step=5)
d.note(790, 350, T("runs even if a step failed", "即使某一步失败也会运行"), italic=True)
d.note(20, 370, T("Never publish an image you have not seen working: it must reach a database and a storage first.",
                  "绝不发布一个没亲眼看到能工作的镜像：它必须先连得上数据库和存储。"), bold=True, color="#2E8B57")

# ci-05 — which deploy jobs exist, and what they pass on (step 5)

d = diagram("ci-05-deploy-jobs", 1000, 420, T("The deploy pipeline: which jobs exist, and what they pass on",
                                             "deploy 流水线：哪些作业存在，它们传递什么"))
d.lane(16, 14, 968, 112, T("ON A MERGE REQUEST OR ANOTHER BRANCH", "在合并请求或其他分支上"))
d.node("v0", 30, 50, 120, 56, "deploy", "validate", T("no rules", "没有 rules"))
d.note(176, 74, T("Only validate: the other jobs carry rules: !reference [.on-main, rules], so they are not created.",
                  "只有 validate：其他作业带着 rules: !reference [.on-main, rules]，所以不会被创建。"), italic=True)
d.note(176, 94, T("A typo is refused before it reaches any server.", "拼写错误在到达任何服务器之前就被挡下。"), italic=True)
d.lane(16, 140, 968, 230, T("ON main", "在 main 上"))
d.row(180, 80, 30, 12, [
    ("v", 120, "deploy", "validate", T("no rules", "没有 rules")),
    ("p", 120, "deploy", "prepare", T("tags.env\n(dotenv)", "tags.env\n（dotenv）")),
    ("g", 120, "deploy", "gateway:apply", "resource_group:\ngateway"),
    ("s", 132, "deploy", "storage:staging", 'entrypoint:\n[""]'),
    ("ds", 120, "deploy", "deploy:staging", "environment:\nstaging"),
    ("e", 120, "deploy", "e2e:staging", T("junit report\nexit 3 = orange", "junit 报告\n退出码 3 = 橙色")),
    ("l", 120, "person", "demo:lancer", "when: manual"),
])
for a_, b_ in [("v", "p"), ("p", "g"), ("g", "s"), ("s", "ds"), ("ds", "e"), ("e", "l")]:
    d.edge(a_, b_)
for target in ("ds", "e"):
    n = d.nodes[target]
    d.edge("p", target, "b", "b", via=[(None, 330), (n["x"] + n["w"] / 2, None)], dashed=True, color="purple")
d.note(400, 324, T("FRONT_TAG, BACK_TAG  (needs: [prepare])", "FRONT_TAG、BACK_TAG（needs: [prepare]）"), italic=True,
       color=EDGE["purple"])
d.note(16, 394, T("deploy:staging and e2e:staging share resource_group: staging, so a deployment and a test of staging",
                  "deploy:staging 和 e2e:staging 共用 resource_group: staging，所以对预发布环境的部署和测试"), italic=True)
d.note(16, 412, T("never run at the same moment.", "永远不会同时进行。"), italic=True)

# ci-06 — ci/labo.yml: a template filled in per lab (step 6)

d = diagram("ci-06-labo-template", 1000, 400, T("ci/labo.yml: one template, one set of jobs per lab", "ci/labo.yml：一个模板，每个实验室一组作业"))
d.node("main", 20, 24, 270, 70, "store", ".gitlab-ci.yml", "include: ci/labo.yml\ninputs: { lab: demo }")
d.node("tpl", 20, 116, 270, 70, "store", "ci/labo.yml", "spec: inputs: lab\n$[[ inputs.lab ]]:lancer …")
d.node("make", 360, 60, 260, 86, "infra", T("pipeline is created", "创建流水线时"),
       T("each $[[ inputs.lab ]]\nbecomes demo, once", "每个 $[[ inputs.lab ]]\n被替换成 demo，只替换一次"))
d.edge("main", "make", "r", ("l", 0.3), via=[(325, None), (None, 85.8)])
d.edge("tpl", "make", "r", ("l", 0.7), via=[(325, None), (None, 120.2)])
d.note(650, 92, T("$[[ inputs.lab ]]: filled in when the pipeline is created", "$[[ inputs.lab ]]：创建流水线时填入"), italic=True)
d.note(650, 112, T("$LAB: an ordinary variable, read while the job runs", "$LAB：普通变量，作业运行时读取"), italic=True)
d.lane(16, 200, 968, 180, T("GENERATED FOR lab = demo  ·  extends: .labo-demo", "为 lab = demo 生成 · extends: .labo-demo"), align="right")
d.row(246, 76, 40, 30, [
    ("lancer", 160, "person", "demo:lancer", "when: manual"),
    ("infra", 150, "deploy", "demo:infra", "Terraform"),
    ("socle", 150, "deploy", "demo:socle", "Ansible"),
    ("dep", 170, "deploy", "demo:deployer", "environment:\naction: start"),
])
d.edge("make", "lancer", "b", "t", via=[(None, 220), (120, None)])
for a_, b_ in [("lancer", "infra"), ("infra", "socle"), ("socle", "dep")]:
    d.edge(a_, b_)
for target in ("infra", "socle", "dep"):
    n = d.nodes[target]
    d.edge("lancer", target, "b", "b", via=[(None, 354), (n["x"] + n["w"] / 2, None)], dashed=True, color="purple")
d.note(290, 372, T("lancer.env reaches each job through needs", "lancer.env 通过 needs 传给每个作业"), italic=True, color=EDGE["purple"])
d.note(790, 270, "resource_group:", bold=True, color="#333")
d.note(790, 288, "prod-demo", italic=True)
d.note(790, 308, T("one run at a time", "同一实验室"), italic=True)
d.note(790, 326, T("for this lab", "一次只运行一个"), italic=True)


# =====================================================================================================================
# README.md — what runs where
# =====================================================================================================================

d = diagram("readme-01-what-runs", 1000, 500, T("How to reach GitLab, staging and the demo lab on this PC",
                                               "如何在本机访问 GitLab、预发布环境和 demo 实验室"))
d.node("you", 20, 190, 150, 76, "person", T("you", "你"), T("browser · git\nssh", "浏览器 · git\nssh"))
d.lane(190, 16, 794, 470, T("THIS PC  ·  everything listens on 127.0.0.1", "这台电脑 · 一切只监听 127.0.0.1"), align="right")
d.node("gitlab", 210, 56, 200, 70, "infra", "GitLab", "localhost:8929\nregistry :5050")
d.node("runner", 210, 150, 200, 60, "infra", "runner", T("runs every job\n4 tags", "运行所有作业\n4 个标签"))
d.node("minio", 210, 262, 200, 70, "store", "MinIO (S3)", T("no web console: mc\none bucket per env", "没有网页控制台：用 mc\n每个环境一个桶"))
d.node("mysql", 210, 352, 200, 72, "store", T("MySQL (shared)", "MySQL（共享）"),
       T("applab-mysql :3307\none database per env", "applab-mysql :3307\n每个环境一个数据库"))
d.node("gw", 450, 146, 170, 210, "infra", "app-gateway",
       T("HAProxy\n:443  :80\n:2222\nstatus :8404", "HAProxy\n:443  :80\n:2222\n状态页 :8404"))
d.lane(650, 40, 320, 128, T("STAGING · staging.localhost", "预发布 · staging.localhost"))
d.row(86, 60, 664, 32, [
    ("sf", 129, "app", "front", None),
    ("sb", 129, "app", "back", None),
])
d.lane(650, 186, 320, 176, T("LAB demo · demo.localhost", "demo 实验室 · demo.localhost"))
d.node("vm", 664, 226, 290, 46, "env", "app-demo-vm", T("the lab's server, SSH", "实验室的服务器，SSH"))
d.row(288, 60, 664, 32, [
    ("df", 129, "app", "front", T("2 copies", "2 个副本")),
    ("db2", 129, "app", "back", T("2 copies", "2 个副本")),
])
d.edge("you", "gitlab", ("r", 0.2), "l", via=[(180, None), (None, 91)], label="git push", label_at=(214, 140))
d.edge("you", "gw", "r", ("l", 0.395), label="HTTPS · SSH", label_at=(310, 220))
d.edge("runner", "gitlab", "t", "b")
d.edge("gw", "sf", ("r", 0.105), "l", via=[(635, None), (None, 116)])
d.edge("gw", "vm", ("r", 0.514), "l")
d.edge("gw", "df", ("r", 0.829), "l")
d.edge("sf", "sb")
d.edge("df", "db2")
d.edge("db2", "minio", ("b", 0.3), "r", via=[(None, 374), (430, None), (None, 297)], dashed=True, color="green",
       label="s3:9000 on app-s3", label_at=(600, 368))
d.edge("db2", "mysql", ("b", 0.7), "r", via=[(None, 388)], dashed=True, color="green",
       label="mysql:3306 on app-db", label_at=(600, 406))
d.note(210, 444, T("app-edge: the private network between the gateway, the sites and the lab's server.",
                   "app-edge：网关、站点和实验室服务器之间的私有网络。"), italic=True)
d.note(210, 462, T("app-s3, app-db: the private networks between the backs and MinIO, MySQL (staging's back too).",
                   "app-s3、app-db：back 与 MinIO、MySQL 之间的私有网络（预发布环境的 back 也在上面）。"), italic=True)
d.note(210, 480, T("One MySQL for every environment: a database and a user each, and a user opens its own database only.",
                   "所有环境共用一个 MySQL：每个环境一个数据库和一个用户，一个用户只能打开自己的数据库。"), italic=True)


# =====================================================================================================================
# repos/front/CLAUDE_AGENTS_TUTORIAL.md — the Claude Code agents and commands (written into the front repo)
# =====================================================================================================================

FRONT = "../../repos/front/docs/diagrams"

# agents-01 — the five helpers (section 1)

d = diagram("agents-01-five-helpers", 1000, 470, T("The five helpers: what you type, who works, what it changes",
                                                  "五个助手：你输入什么、谁来干活、会改什么"), out=FRONT)
for x, text in [(20, T("YOU TYPE", "你输入")), (250, T("AGENT THAT WORKS", "干活的代理")), (490, T("IT READS", "它读取")),
                (770, T("IT CHANGES", "它会改"))]:
    d.note(x, 30, text, bold=True, color=LANE_TEXT, size=12.5)
helpers = [
    ("/security-audit", "security-auditor", T("server.js, lib/render.js,\nDockerfile, the pipeline", "server.js、lib/render.js、\nDockerfile、流水线"),
     "env", T("nothing", "什么都不改"), T("read-only", "只读")),
    ("/urs-tracker", "urs-tracker", T("git and code of\nfront, back, deploy", "front、back、deploy\n的 git 和代码"),
     "env", T("nothing", "什么都不改"), T("read-only", "只读")),
    ("/design-extract", "design-extractor", T("lib/render.js:\n<style> and pages", "lib/render.js：\n<style> 和页面"),
     "infra", T("one prompt file", "一个提示词文件"), "scratchpad/…"),
    ("/e2e-test", "e2e-test-writer", T("the page, and\ntests/documents.test.js", "页面，以及\ntests/documents.test.js"),
     "danger", T("test files", "测试文件"), T("+ maybe an id\nin lib/render.js", "+ 可能在 lib/render.js\n加一个 id")),
    ("/devops-cicd", "devops-cicd", T("pipeline, Dockerfile,\nscripts/, ../deploy", "流水线、Dockerfile、\nscripts/、../deploy"),
     "danger", T("pipeline files", "流水线相关文件"), ".gitlab-ci.yml, Dockerfile,\nscripts/, README.md"),
]
y = 48
for i, (cmd, agent, reads, kind, change, csub) in enumerate(helpers):
    d.node(f"c{i}", 20, y, 200, 62, "person", cmd, None)
    d.node(f"a{i}", 250, y, 210, 62, "app", agent, None)
    d.node(f"r{i}", 490, y, 250, 62, "infra", reads, None)
    d.node(f"x{i}", 770, y, 210, 62, kind, change, csub)
    first_step = 3 * i + 1
    d.edge(f"c{i}", f"a{i}", step=first_step)
    d.edge(f"a{i}", f"r{i}", step=first_step + 1)
    d.edge(f"r{i}", f"x{i}", step=first_step + 2)
    y += 76
d.note(20, 436, T("Green: changes nothing, the safest to try first.  Red: edits files, so commit your work first.",
                  "绿色：什么都不改，最适合第一次尝试。红色：会编辑文件，所以先提交你的工作。"), italic=True)
d.note(20, 458, T("Every command has a -zh twin (/security-audit-zh …): the same job, the report in Chinese.",
                  "每个命令都有一个 -zh 版本（/security-audit-zh …）：做同样的事，报告用中文。"), italic=True)

# agents-02 — from what you type to the report (section 3)

d = diagram("agents-02-call-flow", 1000, 400, T("From what you type to the report, and who decides", "从你输入的内容到报告，以及由谁决定"),
            out=FRONT)
d.node("cmd", 20, 40, 240, 64, "person", T("you type a command", "你输入一个命令"), "/security-audit uploads")
d.node("sent", 20, 140, 240, 72, "person", T("or a sentence", "或一句话"), "Use the security-auditor\nagent to …")
d.node("file", 300, 40, 230, 64, "store", T("command file", "命令文件"), "$ARGUMENTS = uploads")
d.node("claude", 580, 70, 170, 96, "infra", "Claude", T("starts the agent\nand hands it\nthe request", "启动代理，\n把请求\n交给它"))
d.node("agent", 800, 70, 180, 96, "app", "security-auditor", T("own instructions\nown tools\nworks alone", "自己的指令\n自己的工具\n独立工作"))
d.edge("cmd", "file")
d.edge("file", "claude", "r", ("l", 0.25), via=[(555, None), (None, 94)])
d.edge("sent", "claude", "r", ("l", 0.75), via=[(555, None), (None, 142)], label=T("matched by its description",
                                                                                   "按 description 匹配"),
       label_at=(410, 168))
d.edge("claude", "agent")
d.node("report", 800, 240, 180, 64, "store", T("its report", "它的报告"), T("file:line, evidence", "file:line、证据"))
d.node("sum", 580, 240, 170, 64, "infra", T("Claude sums it up", "Claude 做总结"), None)
d.node("q", 330, 224, 200, 96, "infra", T("change or save\nsomething?", "要修改或\n保存东西吗？"), None, shape="diamond")
d.node("you", 20, 240, 240, 64, "person", T("you decide", "由你决定"), T("Claude asks first", "Claude 先问你"))
d.edge("agent", "report", "b", "t")
d.edge("report", "sum", "l", "r")
d.edge("sum", "q", "l", "r")
d.edge("q", "you", "l", "r", label=T("yes", "是"))
d.note(20, 366, T("You do not see each step while the agent works, only that it is running. Nothing is changed behind your back.",
                  "代理工作时你看不到每一步，只看到它在运行。不会有任何改动在你不知情的情况下发生。"), italic=True)
d.note(20, 388, T("Use the command when your request fits its arguments; a sentence when you need to say more.",
                  "请求正好符合参数时用命令；需要说明更多内容时用一句话。"), italic=True)

# agents-03 — how /e2e-test tests a page (section 4)

d = diagram("agents-03-e2e-fake-back", 1000, 360, T("How the front-end test checks a document upload",
                                                   "前端测试如何验证文档上传"), out=FRONT)
d.node("test", 20, 90, 200, 80, "app", T("the test", "测试"), "tests/documents.test.js\nwithFront()")
d.node("front", 390, 90, 220, 80, "app", T("the real front", "真实的前端"), "server.js\ncreateServer()")
d.node("back", 760, 90, 220, 80, "infra", T("a fake back", "假的后端"), T("startFakeBack()\nrecords each request", "startFakeBack()\n记录每个请求"))
d.edge("test", "front", ("r", 0.3), ("l", 0.3), label=T("sends a form", "提交表单"), label_at=(305, 104), step=1)
d.edge("front", "back", ("r", 0.3), ("l", 0.3), label="POST /api/v1/documents", label_at=(685, 104), step=2)
d.edge("back", "front", ("l", 0.7), ("r", 0.7), dashed=True, label="201 Created", label_at=(685, 172), step=3)
d.edge("front", "test", ("l", 0.7), ("r", 0.7), dashed=True, label="303 See Other", label_at=(305, 172), step=4)
d.node("c1", 20, 236, 200, 64, "env", T("check 1", "检查 1"), T("redirect status\nand destination", "重定向状态码和目标地址"))
d.node("c2", 760, 236, 220, 64, "env", T("check 2", "检查 2"), T("the back received\nthe right request", "后端收到了\n正确的请求"))
d.edge("test", "c1", "b", "t", color="green", step=5)
d.edge("back", "c2", "b", "t", color="green", step=6)
d.note(260, 256, T("Both HTTP servers listen on 127.0.0.1.", "两个 HTTP 服务都监听 127.0.0.1。"), bold=True, color="#333")
d.note(260, 276, T("Run the tests with npm test.", "运行 npm test 执行测试。"), italic=True)
d.note(260, 296, T("Checks on the deployed staging: ../deploy/scripts/staging-e2e.sh", "对已部署预发布环境的检查：../deploy/scripts/staging-e2e.sh"),
       italic=True)
d.note(20, 344, T("Tests find elements by a stable id or data-* attribute, never by text or CSS.",
                  "测试通过稳定的 id 或 data-* 属性定位元素，绝不靠文字或 CSS。"), italic=True)

# agents-04 — a safe session (sections 5 and 6)

d = diagram("agents-04-safe-session", 1000, 330, T("A safe session: you stay in control of every change", "安全的一次使用：每一处改动都由你掌控"),
            out=FRONT)
d.row(40, 76, 20, 26, [
    ("s1", 150, "person", T("1 · commit", "1 · 提交"), T("a clean\ngit status", "干净的\ngit 状态")),
    ("s2", 150, "person", T("2 · run", "2 · 运行"), "/security-audit"),
    ("s3", 150, "store", T("3 · read", "3 · 阅读"), T("the report", "报告")),
    ("s4", 150, "person", T("4 · check", "4 · 核对"), T("open the\nfile:line", "打开\nfile:line")),
])
d.node("q", 704, 26, 160, 104, "infra", T("apply it?", "要应用吗？"), None, shape="diamond")
d.node("yes", 884, 46, 106, 64, "env", T("5 · git diff", "5 · git diff"), T("then commit", "然后提交"))
d.node("no", 709, 176, 150, 60, "skip", T("nothing changes", "什么都不变"), None)
for a_, b_ in [("s1", "s2"), ("s2", "s3"), ("s3", "s4"), ("s4", "q")]:
    d.edge(a_, b_)
d.edge("q", "yes", label=T("yes", "是"), color="green", label_at=(880, 38))
d.edge("q", "no", "b", "t", label=T("no", "否"), label_at=(800, 158))
d.note(20, 176, T("Good habits", "好习惯"), bold=True, color="#333")
d.note(20, 198, T("· Say what must not happen: \"Do not change any file\".", "· 说清楚什么不能发生：“Do not change any file”。"), italic=True)
d.note(20, 218, T("· One job per call: a narrow request gets a precise answer.", "· 一次调用只做一件事：范围窄的请求得到精确的回答。"), italic=True)
d.note(20, 238, T("· Agents can be wrong: every finding must point to a file and a line.", "· 代理可能出错：每条发现都必须指向一个文件和一行。"), italic=True)
d.note(20, 258, T("· Never paste a secret (password, token, key) into a request.", "· 绝不要把密钥（密码、令牌、私钥）粘贴到请求里。"), italic=True)
d.note(20, 300, T("Undo what an agent did: git restore <file>.", "撤销代理做的改动：git restore <文件>。"), bold=True, color="#2E8B57")

# agents-05 — where the definitions live (section 8)

d = diagram("agents-05-definitions", 1000, 390, T("Where the definitions live, and how a command finds its agent",
                                                 "定义放在哪里，以及命令怎样找到它的代理"), out=FRONT)
d.lane(16, 16, 440, 356, "repos/front/.claude/")
d.node("guide", 36, 56, 400, 70, "store", "CLAUDE.md", T("the short guide to this repo,\nread by every session", "本仓库的简短指南，\n每个会话都会读取"))
d.node("cmdf", 36, 146, 400, 96, "store", "commands/<name>.md", T("description · argument-hint\na message written in advance\nwith $ARGUMENTS", "description · argument-hint\n一条事先写好的消息，\n含 $ARGUMENTS"))
d.node("agf", 36, 262, 400, 96, "store", "agents/<name>.md", T("name · description · tools · model\nthen the instructions", "name · description · tools · model\n然后是指令"))
d.node("type", 560, 160, 240, 64, "person", T("you type", "你输入"), "/security-audit uploads")
d.node("say", 560, 276, 240, 64, "person", T("you write", "你写"), "Use the security-auditor …")
d.edge("type", "cmdf", "l", ("r", 0.479))
d.edge("cmdf", "agf", ("b", 0.5), ("t", 0.5), dashed=True, color="purple")
d.note(250, 254, 'subagent_type = name', italic=True, color=EDGE["purple"])
d.edge("say", "agf", "l", ("r", 0.479), label=T("description", "description"), label_at=(500, 300))
d.note(560, 60, T("Edit a file, then start a new session:", "改了文件之后，开始一个新会话："), bold=True, color="#333")
d.note(560, 80, T("Claude loads the definitions when it starts.", "Claude 在启动时加载这些定义。"), italic=True)
d.note(560, 110, T("Each file has a -zh twin, which does not follow by itself:", "每个文件都有一个 -zh 版本，它不会自动同步："), bold=True, color="#333")
d.note(560, 130, T("change one language, change the other too.", "改了一种语言，另一种也要改。"), italic=True)
d.note(560, 366, T("In an agent file, tools = what it may use, model = which Claude runs it.",
                   "代理文件中，tools = 它可以用什么，model = 由哪个 Claude 运行。"), italic=True)


# ---------------------------------------------------------------------------------------------------------------------


def main():
    for dg in DIAGRAMS:
        folder = os.path.normpath(os.path.join(HERE, dg.out)) if dg.out else HERE
        if not os.path.isdir(folder):
            print(f"  skipped {dg.name}: {folder} does not exist", file=sys.stderr)
            continue
        for lang, suffix in (("en", ".svg"), ("zh", ".zh.svg")):
            path = os.path.join(folder, dg.name + suffix)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(dg.render(lang))
    print(f"wrote {len(DIAGRAMS) * 2} files")


if __name__ == "__main__":
    main()
