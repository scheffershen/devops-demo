"""Add a location banner and numbered click markers to the tutorial screenshots.

docs/img/raw/ holds the untouched screenshots. This script reads each one, adds a
banner above it (a pin and the path to the screen, as breadcrumbs) and red numbered
boxes around what the reader clicks to get there, and writes the result to
docs/img/<same name>.png, the file the tutorials link to.

Rerun it after changing a spec below or replacing a raw screenshot:

    python docs/img/annotate.py

It needs Pillow and the Segoe UI fonts of Windows. The output depends only on the
raw files and this script, so a rerun gives the same images.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"

FONT = "C:/Windows/Fonts/segoeui.ttf"
FONT_BOLD = "C:/Windows/Fonts/segoeuib.ttf"

BANNER_BG = (0x2B, 0x23, 0x50)
CRUMB = (0xE6, 0xE1, 0xF5)
CRUMB_LAST = (0xFF, 0xFF, 0xFF)
SEPARATOR = (0x9D, 0x91, 0xC9)
MARK = (0xE5, 0x48, 0x4D)
WHITE = (0xFF, 0xFF, 0xFF)
SEP = " \u203a "  # " › "

# Reference width: a 1280-wide screenshot gets the base sizes below.
BASE_WIDTH = 1280
BANNER_H = 50
FONT_SIZE = 21
STROKE = 3
BADGE_R = 11


def side(cy):
    """Box around an item of GitLab's expanded left sidebar, centred on y = cy.

    Its badge sits inside the box, over the item's chevron, so it stays in the sidebar.
    """
    return (6, cy - 13, 234, cy + 13, "ri")


# Collapsed sidebar (icons only): the highlighted Build icon.
BUILD_ICON = (6, 264, 38, 294)

# Each box: (x0, y0, x1, y1, badge) in pixels of the raw screenshot. The badge
# side is r (right), l (left), t (top) or b (bottom) of the box, or ri (inside, at
# the right end).
# Boxes are numbered in the order of the list: the order of the clicks.
SPECS = {
    "01-group": (["App Lab"], [
        side(105),                               # App Lab (sidebar)
    ]),
    "02-back-repo": (["App Lab", "back"], [
        side(105),                               # back (sidebar)
    ]),
    "03-back-pipelines": (["App Lab", "back", "Build", "Pipelines"], [
        side(465),                               # Build
        side(291),                               # Pipelines
    ]),
    "04-back-pipeline": (["App Lab", "back", "Build", "Pipelines", "#20"], [
        side(465),                               # Build
        side(291),                               # Pipelines
        (247, 92, 313, 132, "r"),                # #20
    ]),
    "05-back-job-image-build": (["App Lab", "back", "Build", "Jobs", "image:build"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 424, 114, "r"),                # image:build
    ]),
    "06-registry": (["App Lab", "back", "Deploy", "Container registry", "back"], [
        side(525),                               # Deploy
        side(644),                               # Container registry
        (247, 100, 324, 140, "l"),               # back (image repository)
    ]),
    "07-deploy-commits": (["App Lab", "deploy", "Code", "Commits"], [
        side(435),                               # Code
        side(554),                               # Commits
    ]),
    "08-bump-commit": (["App Lab", "deploy", "Code", "Commits", "4683e69f"], [
        side(435),                               # Code
        side(554),                               # Commits
        (247, 158, 990, 200, "r"),               # the commit
    ]),
    "09-deploy-pipeline": (["App Lab", "deploy", "Build", "Pipelines", "#49"], [
        BUILD_ICON + ("r",),                     # Build
        (178, 58, 241, 82, "t"),                 # Pipelines (breadcrumb)
        (51, 92, 119, 131, "r"),                 # #49
    ]),
    "10-deploy-staging-log": (["App Lab", "deploy", "Build", "Jobs", "deploy:staging"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 446, 114, "r"),                # deploy:staging
    ]),
    "11-tests-report": (["App Lab", "deploy", "Build", "Pipelines", "#49", "Tests"], [
        BUILD_ICON + ("r",),                     # Build
        (178, 58, 241, 82, "t"),                 # Pipelines (breadcrumb)
        (51, 92, 119, 131, "r"),                 # #49
        (222, 287, 317, 326, "r"),               # Tests tab
    ]),
    "12-environments": (["App Lab", "deploy", "Operate", "Environments"], [
        side(555),                               # Operate
        side(584),                               # Environments
    ]),
    "13-pipeline-manual-button": (["App Lab", "deploy", "Build", "Pipelines", "#32"], [
        BUILD_ICON + ("r",),                     # Build
        (178, 58, 241, 82, "t"),                 # Pipelines (breadcrumb)
        (51, 92, 119, 131, "r"),                 # #32
        (1452, 460, 1488, 496, "r"),             # ▸ of demo:lancer
    ]),
    "14-lancer-run-with-variables": (["App Lab", "deploy", "Build", "Jobs", "demo:lancer"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (247, 92, 426, 132, "r"),                # demo:lancer
        (250, 463, 380, 493, "r"),               # Variables
    ]),
    "15-infra-log": (["App Lab", "deploy", "Build", "Jobs", "demo:infra"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 418, 114, "r"),                # demo:infra
    ]),
    "16-socle-log": (["App Lab", "deploy", "Build", "Jobs", "demo:socle"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 424, 114, "r"),                # demo:socle
    ]),
    "17-deployer-log": (["App Lab", "deploy", "Build", "Jobs", "demo:deployer"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 447, 114, "r"),                # demo:deployer
    ]),
    "18-terraform-states": (["App Lab", "deploy", "Operate", "Terraform states"], [
        side(555),                               # Operate
        side(644),                               # Terraform states
    ]),
    "19-variables": (["App Lab", "deploy", "Settings", "CI/CD", "Variables"], [
        side(645),                               # Settings
        (374, 58, 470, 82, "r"),                 # CI/CD Settings (breadcrumb)
    ]),
    "20-runner": (["Admin", "CI/CD", "Runners"], [
        (1139, 5, 1233, 43, "b"),                # Admin
        side(166),                               # CI/CD
        side(195),                               # Runners
    ]),
    "21-staging-site": (["https://staging.localhost"], []),
    "22-prod-site": (["https://demo.localhost"], []),
    "23-gateway-log": (["App Lab", "deploy", "Build", "Jobs", "gateway:apply"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 443, 114, "r"),                # gateway:apply
    ]),
    "24-gateway-status": (["http://localhost:8404"], []),
    "25-documents": (["https://staging.localhost/documents"], [
        (316, 268, 382, 297, "r"),               # Upload
    ]),
    "26-document-edit": (["https://staging.localhost/documents/2/edit"], []),
    "27-storage-log": (["App Lab", "deploy", "Build", "Jobs", "storage:staging"], [
        side(465),                               # Build
        side(524),                               # Jobs
        (333, 88, 451, 114, "r"),                # storage:staging
    ]),
    "28-dev-home": (["http://localhost:3000"], []),
    "29-dev-documents": (["http://localhost:3000/documents"], [
        (316, 214, 382, 244, "r"),               # Upload
    ]),
    # GitLab, page by page (docs/local/GITLAB.md). Numbers on a page without a click order are a legend.
    "30-gitlab-sign-in": (["http://localhost:8929"], [
        (405, 230, 875, 266, "l"),               # Username
        (405, 302, 875, 338, "l"),               # Password
        (405, 402, 875, 438, "l"),               # Sign in
    ]),
    "31-gitlab-home": (["Your work", "Home"], [
        side(135),                               # Projects
    ]),
    "32-gitlab-top-bar": (["App Lab"], [
        (413, 6, 871, 42, "b"),                  # Search or go to
        (946, 10, 974, 38, "b"),                 # + (create)
        (1002, 8, 1132, 40, "b"),                # your counters
        (1141, 6, 1233, 42, "b"),                # Admin
        (1238, 6, 1274, 42, "b"),                # your avatar
        (346, 426, 386, 448, "r"),               # front
    ]),
    "33-gitlab-project": (["App Lab", "front"], [
        (251, 234, 351, 268, "b"),               # branch
        (803, 233, 885, 268, "t"),               # Code (clone)
        (834, 295, 912, 331, "b"),               # History
        (284, 137, 450, 164, "r"),               # Create merge request
    ]),
    "34-gitlab-file": (["App Lab", "front", "Code", "Repository", "server.js"], [
        side(433),                               # Code
        side(493),                               # Repository
        (255, 426, 555, 462, "r"),               # server.js
        (1136, 132, 1206, 166, "b"),             # Edit
    ]),
    "35-gitlab-branches": (["App Lab", "front", "Branches"], [
        side(231),                               # Branches (pinned)
        (1057, 275, 1135, 309, "b"),             # New merge request from dev
        (383, 335, 454, 357, "b"),               # protected
    ]),
    "36-gitlab-new-mr": (["App Lab", "front", "Merge requests", "New merge request"], [
        (289, 144, 396, 170, "r"),               # From dev into main
        (251, 210, 1246, 246, "r"),              # Title
        (251, 645, 505, 680, "r"),               # Assignee
    ]),
    "37-gitlab-new-pipeline": (["App Lab", "deploy", "Build", "Pipelines", "New pipeline"], [
        (251, 169, 330, 204, "r"),               # branch
        (511, 379, 763, 415, "b"),               # Variable key
        (771, 379, 1246, 415, "b"),              # Variable value
        (251, 503, 367, 539, "r"),               # New pipeline
    ]),
    "38-gitlab-ci-editor": (["App Lab", "front", "Build", "Pipeline editor"], [
        side(464),                               # Build
        side(553),                               # Pipeline editor
        (256, 204, 1242, 242, "r"),              # Pipeline syntax is correct
        (390, 256, 470, 292, "b"),               # Validate
    ]),
    "39-gitlab-members": (["App Lab", "front", "Manage", "Members"], [
        side(171),                               # Members (pinned)
        (1178, 436, 1232, 462, "l"),             # Owner
        (1115, 93, 1246, 129, "b"),              # Invite members
    ]),
    "40-gitlab-protected-branches": (["App Lab", "front", "Settings", "Repository", "Protected branches"], [
        side(644),                               # Settings
        (260, 136, 520, 168, "r"),               # Protected branches
        (1098, 447, 1194, 472, "l"),             # main (default)
        (312, 501, 1194, 537, "r"),              # Allowed to merge
        (312, 566, 1194, 602, "r"),              # Allowed to push and merge
    ]),
    "41-gitlab-admin": (["Admin", "Dashboard"], [
        side(195),                               # Users
        side(345),                               # CI/CD (Runners)
    ]),
    "42-dev-health": (["http://localhost:8000/api/v1/health?db=1&storage=1"], [
        (224, 29, 514, 53, "b"),                 # database: ok, 2 migrations
        (593, 29, 792, 53, "b"),                 # storage: ok
    ]),
    "43-dev-edit": (["http://localhost:3000/documents/3/edit"], [
        (350, 190, 534, 218, "r"),               # Title
        (450, 222, 634, 249, "r"),               # New file (optional)
        (316, 252, 370, 280, "r"),               # Save
    ]),
    "44-dev-error": (["http://localhost:3000/documents?error=type_not_allowed"], [
        (316, 151, 964, 195, "r"),               # the message
    ]),
}


def draw_pin(d, x, cy, h):
    """A map pin of height h, its left edge at x, vertically centred on cy."""
    r = h * 0.32
    cx = x + r
    head_cy = cy - h / 2 + r
    tip = (cx, cy + h / 2)
    # The tangent points of the tail on the circle, so head and tail join smoothly.
    d.polygon([(cx - r * 0.86, head_cy + r * 0.5), (cx + r * 0.86, head_cy + r * 0.5), tip], fill=MARK)
    d.ellipse([cx - r, head_cy - r, cx + r, head_cy + r], fill=MARK)
    ri = r * 0.42
    d.ellipse([cx - ri, head_cy - ri, cx + ri, head_cy + ri], fill=BANNER_BG)
    return 2 * r


def banner(width, crumbs):
    s = width / BASE_WIDTH
    h = round(BANNER_H * s)
    pad = round(16 * s)
    size = round(FONT_SIZE * s)
    pin_h = h * 0.52
    pin_w = pin_h * 0.64
    gap = round(10 * s)
    # Shrink the font if the path does not fit on one line.
    while True:
        reg = ImageFont.truetype(FONT, size)
        bold = ImageFont.truetype(FONT_BOLD, size)
        parts = []
        for i, c in enumerate(crumbs):
            last = i == len(crumbs) - 1
            parts.append((c, bold if last else reg, CRUMB_LAST if last else CRUMB))
            if not last:
                parts.append((SEP, reg, SEPARATOR))
        total = sum(f.getlength(t) for t, f, _ in parts)
        if pad + pin_w + gap + total + pad <= width or size <= 8:
            break
        size -= 1
    img = Image.new("RGB", (width, h), BANNER_BG)
    d = ImageDraw.Draw(img)
    cy = h / 2
    draw_pin(d, pad, cy, pin_h)
    x = pad + pin_w + gap
    for text, f, color in parts:
        d.text((x, cy), text, font=f, fill=color, anchor="lm")
        x += f.getlength(text)
    return img


def mark(d, n, box, k):
    x0, y0, x1, y1, side_ = box
    stroke = max(2, round(STROKE * k))
    d.rounded_rectangle([x0, y0, x1, y1], radius=round(5 * k), outline=MARK, width=stroke)
    r = BADGE_R * k
    g = 2 * k
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if side_ == "r":
        cx = x1 + r + g
    elif side_ == "ri":
        cx = x1 - r - 3 * g
    elif side_ == "l":
        cx = x0 - r - g
    elif side_ == "t":
        cy = y0 - r - g
    elif side_ == "b":
        cy = y1 + r + g
    else:
        raise ValueError(side_)
    border = max(1, round(1.5 * k))
    d.ellipse([cx - r - border, cy - r - border, cx + r + border, cy + r + border], fill=WHITE)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=MARK)
    f = ImageFont.truetype(FONT_BOLD, round(14 * k))
    d.text((cx, cy), str(n), font=f, fill=WHITE, anchor="mm")


def render(name, crumbs, boxes):
    shot = Image.open(RAW / f"{name}.png").convert("RGB")
    w, h = shot.size
    top = banner(w, crumbs)
    # Markers keep about the same size on screen: a wide screenshot is shown
    # scaled down, so its markers are drawn a little larger.
    k = min(max(w / BASE_WIDTH, 1.0), 1.5)
    d = ImageDraw.Draw(shot)
    for n, box in enumerate(boxes, 1):
        mark(d, n, box, k)
    out = Image.new("RGB", (w, h + top.height), BANNER_BG)
    out.paste(top, (0, 0))
    out.paste(shot, (0, top.height))
    out.save(HERE / f"{name}.png", optimize=True)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    raws = sorted(p.stem for p in RAW.glob("*.png"))
    missing = [n for n in raws if n not in SPECS]
    if missing:
        raise SystemExit(f"no spec for: {', '.join(missing)}")
    for name, (crumbs, boxes) in SPECS.items():
        render(name, crumbs, boxes)
        print(f"{name}.png  {SEP.join(crumbs)}  ({len(boxes)} marks)")


if __name__ == "__main__":
    main()
