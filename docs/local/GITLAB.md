# GitLab, page by page

**English** · [中文](GITLAB.zh.md) · Back to [the tutorial](TUTORIAL.md)

GitLab, at http://localhost:8929, is where the lab's three repos live. It runs their pipelines, stores their images,
remembers what runs where and keeps the secrets. This guide visits its pages one by one, in the order a newcomer
meets them: what each page is for, how to get there, what to look at, and what **not** to click. Every screenshot
comes from this lab. You need no GitLab background. What the pipelines themselves do is in
[Reading the pipelines](GITLAB-CI.md); this guide is about the screens.

| Part | Pages |
| --- | --- |
| Getting in | 1 Sign in · 2 Home · 3 The top bar |
| The code | 4 The group · 5 A project · 6 Files · 7 Commits · 8 Branches · 9 Merge requests |
| The pipelines | 10 Pipelines · 11 A job and its log · 12 Run by hand · 13 The pipeline editor · 14 The test report |
| What was delivered | 15 The container registry · 16 Environments · 17 Terraform states |
| Settings and people | 18 CI/CD variables · 19 Protected branches · 20 Members · 21 The Admin area and the runner |
| On one page | 22 Cheatsheet · 23 Words · 24 Mistakes every beginner makes |

![Your first ten minutes in GitLab: one route, ten pages](../diagrams/gl-01-first-tour.svg)

**How to read this guide.** Each screenshot has a dark banner with a **📍 path**: the clicks that lead to the page,
from the left menu or the page before. Numbered red boxes show what to click, in order. On a page you only look at,
the numbers are a legend, explained under the picture. Each page ends with a **cheatsheet** box. GitLab's menus are in
English, so page names stay in English. Diagrams use the colours of the tutorial (yellow: you, grey: GitLab itself,
blue: code and pipelines, purple: the deploy repo, green: what runs).

---

## Getting in

### Page 1 — Sign in

http://localhost:8929 opens on the sign-in page.

📍 **http://localhost:8929**

![The GitLab sign-in page](../img/30-gitlab-sign-in.png)

1. **Username**: `root`, the lab's administrator.
2. **Password**: the value of `GITLAB_ROOT_PASSWORD` in the `.env` file of `devops-lab`. Never paste it anywhere else.
3. **Sign in**.

The first start of GitLab takes 3 to 5 minutes: until then, the address does not answer or shows a 502 page.

> **Cheatsheet — page 1**
> - 🔑 **root** + `GITLAB_ROOT_PASSWORD` from `.env`
> - ⏳ **No answer, or 502:** GitLab is still starting
> - ✅ **Remember:** the password stays in `.env`; it never goes into git, a chat or a screenshot

### Page 2 — Home

After signing in, GitLab shows **Your work › Home**: what needs your attention, and the latest activity.

📍 **Your work › Home**

![Home: your work](../img/31-gitlab-home.png)

1. **Projects** lists every project you can open. The lab has three, in the group **App Lab**.

**Follow the latest updates**, at the bottom, shows the latest pushes: here, a push to `main` of `deploy`. The yellow
banner on top is a message for the administrator about a GitLab setting: leave it alone, it does not concern the
lab's work. The GitLab logo, top left, always brings you back here.

> **Cheatsheet — page 2**
> - 🏠 **Home:** your to-do items, your merge requests, the latest pushes
> - 📂 **Projects:** the way to the three repos
> - ✅ **Remember:** the logo, top left, is the way home from any page

### Page 3 — The top bar

The same bar sits on top of every page. Here on the group **App Lab**:

📍 **App Lab**

![The top bar and the group page](../img/32-gitlab-top-bar.png)

1. **Search or go to…**: type a few letters of a project, a page or a file. The shortcut is `/`.
2. **+**: create something new (a project, a merge request, a snippet).
3. **Your counters**: work items, merge requests and to-do items assigned to you.
4. **Admin**: the Admin area, for the whole GitLab (page 21). Only an administrator sees it.
5. **Your avatar**: your profile, your preferences, **Sign out**.
6. A project of the group: click its name to open it.

![Every GitLab page has the same four parts](../diagrams/gl-02-page-anatomy.svg)

Below the top bar, every page has the same layout: the **left menu**, the **breadcrumb** (`App Lab / front /
Pipelines`: click any part to go back up) and the page itself. The dark button of a page is its main action; the ⋮
button holds the rest.

> **Cheatsheet — page 3**
> - 🔎 **/** opens the search from anywhere
> - 🧭 **The breadcrumb** takes you back up: page → project → group
> - ✅ **Remember:** the dark button is the main action of a page; read it before you click

---

## The code

### Page 4 — The group App Lab

A **group** gathers projects and the people who work on them. The lab has one group, **App Lab**
(http://localhost:8929/app-lab), with three projects.

📍 **App Lab**

![The group App Lab and its three projects](../img/01-group.png)

1. **App Lab**, in the left menu: the group's own page.

![What GitLab holds: one instance, one group, three projects](../diagrams/gl-03-what-it-holds.svg)

| Project | What it holds |
| --- | --- |
| `back` | The API, in PHP ([the back repo guide](BACK.md)) |
| `front` | The site, in Node ([the front repo guide](FRONT.md)) |
| `deploy` | What runs where, and the jobs that make it happen ([the deploy repo guide](DEPLOY.md)) |

A fourth project, `updates`, came after these pictures: it holds the bot that proposes newer versions
([Know what you ship](UPDATES.md)).

What the group sets applies to its three projects: its **members** (page 20) and its **CI/CD variables**, such as
`DEPLOY_REPO_TOKEN`, which the back and the front use to write into the deploy repo (page 18).

> **Cheatsheet — page 4**
> - 👥 **Group App Lab:** three projects, one per repo
> - 🔗 **http://localhost:8929/app-lab** is the starting point of every path in the lab's guides
> - ✅ **Remember:** what is set on the group (members, variables) applies to every project in it

### Page 5 — A project's home

Click a project's name. Its home page shows its files, its latest commit and a summary.

📍 **App Lab › front**

![The home page of the project front](../img/33-gitlab-project.png)

1. **The branch** you are looking at (`main` here). Click it to see another branch, such as `dev`.
2. **Code**: the addresses to `git clone` the repo. The lab's repos are already cloned in `repos/`.
3. **History**: the commits that changed what you see (page 7).
4. **Create merge request**: GitLab noticed a recent push to `dev` and offers to merge it (page 9).

The green tick next to the latest commit is the result of its pipeline: green passed, red failed, blue running.
Click it to open the pipeline (page 10). The left menu now shows the project's sections; the pinned items at the top
(Members, Branches, Merge requests, Pipelines) are shortcuts.

The back's project looks the same:

📍 **App Lab › back**

![The home page of the project back](../img/02-back-repo.png)

1. **back**, in the group page or in the search.

> **Cheatsheet — page 5**
> - 🌿 **The branch button** switches what you see: `main`, `dev`…
> - ✅/❌ **The tick next to a commit** is its pipeline; click it
> - ✅ **Remember:** the pinned items of the left menu are the shortcuts you use every day

### Page 6 — Files, and the Edit button

Click a folder to open it, a file to read it.

📍 **App Lab › front › Code › Repository › server.js**

![A file of the project front](../img/34-gitlab-file.png)

1. **Code**, in the left menu, opens the code section.
2. **Repository**: the files, as a tree on the left.
3. **server.js**: the file, with line numbers. Click a line number to get a link to that line.
4. **Edit**: changes the file in the browser and **commits** it. In the lab, change files in `repos/` with your
   editor instead: that is where you test before you push ([the dev environment](DEV.md)).

**Blame**, above the file, shows who last changed each line, and in which commit.

> **Cheatsheet — page 6**
> - 📄 **Code › Repository:** the files, on the branch chosen at the top
> - 🔗 **A line number** gives a link to share
> - ✅ **Remember:** **Edit** commits for real; in the lab, edit in `repos/` and push

### Page 7 — Commits

A **commit** is one saved change, with its author, its message and its diff.

📍 **App Lab › deploy › Code › Commits**

![The commits of the project deploy](../img/07-deploy-commits.png)

1. **Code**.
2. **Commits**: the newest first. In `deploy`, the commits named `chore(staging): …` are written by `pipeline-bot`,
   the robot of `staging:bump` ([lesson 3 of the tutorial](TUTORIAL.md)).

Click a commit to see what it changed, line by line: red lines removed, green lines added.

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![One commit: the new image tag written into staging.yml](../img/08-bump-commit.png)

1. **Code**.
2. **Commits**.
3. **The commit**: here, the bot changed one line of `staging.yml`, the image tag staging must run.

> **Cheatsheet — page 7**
> - 📜 **Code › Commits:** every change, newest first, with its author
> - 🤖 **pipeline-bot** writes the `chore(staging)` commits of `deploy`
> - ✅ **Remember:** red = removed, green = added; the short hash (`4683e69f`) names a commit everywhere

### Page 8 — Branches

A **branch** is a line of work. The back and the front have `main` and `dev`; a push to `dev` updates staging.

📍 **App Lab › front › Branches**

![The branches of the project front](../img/35-gitlab-branches.png)

1. **Branches**, a pinned item of the left menu (also under **Code**).
2. **New** on the branch `dev`: start a merge request from it (page 9).
3. **protected**: `main` is protected (page 19). **default** means it is the branch a clone starts on.

The ✅ on each row is the pipeline of the branch's latest commit. `0 | 10` means `dev` is 0 commits behind `main` and
10 ahead.

> **Cheatsheet — page 8**
> - 🌿 **Branches:** `main` (protected, default) and `dev` (pushed to staging)
> - 🔢 **behind | ahead:** how far a branch is from `main`
> - ✅ **Remember:** create branches with git in `repos/`; this page is for looking

### Page 9 — Merge requests

A **merge request** (MR) asks to bring a branch into another one, usually into `main`. Others can read the changes,
comment, and see the pipeline before anyone clicks **Merge**.

![A merge request: from a branch to main](../diagrams/gl-04-merge-request.svg)

**Code › Merge requests** lists them; the lab has none open right now. **New merge request** (or the **Create merge
request** button of page 5) opens the form:

📍 **App Lab › front › Merge requests › New merge request**

![The form of a new merge request](../img/36-gitlab-new-mr.png)

1. **From `dev` into `main`**: the two branches. **Change branches** picks others.
2. **Title**: GitLab proposes the latest commit's message. Write what the change does.
3. **Assignee**: who takes care of it. **Reviewer**, just below, is who should read it.

At the bottom, **Create merge request** creates it (nothing is merged yet). The merge request then has tabs:
**Overview** (the discussion and the pipeline), **Commits**, **Pipelines**, **Changes** (the diff). Click **Merge** only
once the pipeline is green: GitLab blocks the button on a red pipeline only when the project turns on **Pipelines must
succeed** (Settings › Merge requests), so the rule is yours to keep.

In the lab, a release of the deploy repo goes through a merge request: the `validate` job runs on it, then you merge
([the deploy repo guide](DEPLOY.md)). Merging says *what* runs; the ▸ of `demo:lancer` says *now* (page 12).

> **Cheatsheet — page 9**
> - 🔀 **Merge request:** from a branch into `main`, with its diff, its pipeline and its discussion
> - 🟢 **Merge** only once the pipeline is green
> - ✅ **Remember:** creating a merge request changes nothing; **Merge** does

---

## The pipelines

### Page 10 — Pipelines

A **pipeline** is the list of jobs GitLab runs for one commit. Each project has its own.

📍 **App Lab › back › Build › Pipelines**

![The pipelines of the project back](../img/03-back-pipelines.png)

1. **Build**, in the left menu.
2. **Pipelines**: the newest first, each with its status (**passed**, **failed**, **running**, **canceled**,
   **skipped**), its number, its branch and commit, and one small circle per stage.

Click the number of a pipeline to see its jobs:

📍 **App Lab › back › Build › Pipelines › #20**

![One pipeline of the back: its stages and jobs](../img/04-back-pipeline.png)

1. **Build**.
2. **Pipelines**.
3. **#20**: the pipeline. Its columns are the **stages**, run left to right; each box is a **job**.

The deploy pipeline is wider, with its manual jobs at the end:

📍 **App Lab › deploy › Build › Pipelines › #49**

![One pipeline of the deploy repo](../img/09-deploy-pipeline.png)

1. **Build**.
2. **Pipelines**, in the breadcrumb.
3. **#49**.

> **Cheatsheet — page 10**
> - 🚦 **Build › Pipelines:** one line per commit; ✅ passed, ❌ failed, 🔵 running
> - 🔢 **Click the number** for the stages and jobs
> - ✅ **Remember:** a red job stops the stages after it; nothing half-built goes further

### Page 11 — A job and its log

Click a job, in a pipeline or in **Build › Jobs**, to read its **log**: every command it ran and what it printed.

📍 **App Lab › back › Build › Jobs › image:build**

![The log of image:build](../img/05-back-job-image-build.png)

1. **Build**.
2. **Jobs**: every job of the project, newest first.
3. **image:build**: the job. Its log fills the page; the panel on the right gives its duration, its runner, its
   commit and its pipeline.

Read a log **from the end**: the last lines say whether it passed and, if not, which command failed. The buttons on
top of the log can **Retry** the job (run it again) or **Cancel** it. Retry is harmless on a test job, but on a
deploy job it deploys again.

The log of a deploy job, for comparison:

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![The log of deploy:staging](../img/10-deploy-staging-log.png)

1. **Build**.
2. **Jobs**.
3. **deploy:staging**: its four titled steps; the last one shown is where it stopped.

> **Cheatsheet — page 11**
> - 📜 **A job's log:** read the last lines first
> - 🔁 **Retry** runs it again: harmless for tests, a new deployment for a deploy job
> - ✅ **Remember:** `python status.py --log <repo> <job>` shows the same log in the terminal ([STATUS.md](STATUS.md))

### Page 12 — Running a pipeline or a job by hand

**New pipeline** runs the project's pipeline on a branch, without a push:

📍 **App Lab › deploy › Build › Pipelines › New pipeline**

![The form to run a new pipeline](../img/37-gitlab-new-pipeline.png)

1. **The branch**.
2. **Variable key**, and 3. **Variable value**: optional settings for this run only.
4. **New pipeline**: starts it. On `deploy`, a pipeline on `main` updates the gateway and staging: only click it if
   that is what you want.

A **manual job** waits for a click. In the deploy pipeline, `demo:lancer` is the button that ships to production:

📍 **App Lab › deploy › Build › Pipelines › #32**

![The manual button of demo:lancer](../img/13-pipeline-manual-button.png)

1. **Build**.
2. **Pipelines**.
3. **#32**.
4. **▸** of `demo:lancer`: runs it now, with no options.

To run it with options, click its **name** instead of the ▸:

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![Running demo:lancer with variables](../img/14-lancer-run-with-variables.png)

1. **Build**.
2. **Jobs**.
3. **demo:lancer**.
4. **Variables**: for example `PLAN_SEULEMENT` = `1` to only plan, without changing anything
   ([lesson 5 of the tutorial](TUTORIAL.md)).

> **Cheatsheet — page 12**
> - ▶️ **New pipeline:** a branch, optional variables, then the button
> - 🚀 **The ▸ of demo:lancer** ships to production; its name opens the form with variables
> - ✅ **Remember:** these are the buttons that change things; read twice before clicking

### Page 13 — The pipeline editor

The pipeline is described by the file `.gitlab-ci.yml`. The **pipeline editor** shows it, checks it, and draws it.

📍 **App Lab › front › Build › Pipeline editor**

![The pipeline editor of the front](../img/38-gitlab-ci-editor.png)

1. **Build**.
2. **Pipeline editor**.
3. **Pipeline syntax is correct**: GitLab read the file and found no error. A mistake shows here in red, with the line.
4. **Validate**: simulates a pipeline without running it. **Visualize** draws the stages and jobs.

**Edit** changes the file in the browser, and **Commit changes**, at the bottom, commits it to the branch, which starts
a pipeline. In the lab, use the editor to read and check; change `.gitlab-ci.yml` in `repos/` and push. What each line
means is in [Reading the pipelines](GITLAB-CI.md).

> **Cheatsheet — page 13**
> - 🧩 **Build › Pipeline editor:** `.gitlab-ci.yml`, checked as you read
> - 🔍 **Validate / Visualize:** simulate or draw, without running anything
> - ✅ **Remember:** **Commit changes** commits for real and starts a pipeline

### Page 14 — The test report

Jobs can publish their test results. GitLab gathers them in the pipeline's **Tests** tab.

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![The test report of a deploy pipeline](../img/11-tests-report.png)

1. **Build**.
2. **Pipelines**.
3. **#49**.
4. **Tests**: one line per test suite. Click one to see each test, and the message of a failed one.

In the lab, the report comes from `e2e:staging`, which calls staging through the gateway like a user
([lesson 4 of the tutorial](TUTORIAL.md)).

> **Cheatsheet — page 14**
> - 🧪 **Pipeline › Tests:** passed, failed and skipped tests, by suite
> - ✅ **Remember:** a failed test names itself here; the job's log has the details

---

## What was delivered

### Page 15 — The container registry

The **registry** stores the images the pipelines build. Each image is tagged `sha-<commit>`.

📍 **App Lab › back › Deploy › Container registry › back**

![The images of the back](../img/06-registry.png)

1. **Deploy**, in the left menu.
2. **Container registry**.
3. **back**: the image repository. Open it for its tags.

An image is built once, by `image:build`, and the same tag then runs on staging and in production. The registry
also answers at `localhost:5050` for `docker pull` ([lesson 2 of the tutorial](TUTORIAL.md)).

> **Cheatsheet — page 15**
> - 📦 **Deploy › Container registry:** the images, tagged `sha-<commit>`
> - ✅ **Remember:** never `latest`; deleting a tag can break an environment that still runs it

### Page 16 — Environments

An **environment** is a place where the app runs: `staging`, `prod-demo`. GitLab remembers which commit was deployed
there, when, and by which job.

📍 **App Lab › deploy › Operate › Environments**

![The environments of the deploy repo](../img/12-environments.png)

1. **Operate**.
2. **Environments**: one line per environment, with its latest deployment and a link to the site.

> **Cheatsheet — page 16**
> - 🌍 **Operate › Environments:** what runs where, since when, deployed by which job
> - ✅ **Remember:** this page shows; the files of the deploy repo decide ([DEPLOY.md](DEPLOY.md))

### Page 17 — Terraform states

Terraform keeps a **state**: its memory of what it created (the lab's server, its bucket). GitLab stores it.

📍 **App Lab › deploy › Operate › Terraform states**

![The Terraform states of the deploy repo](../img/18-terraform-states.png)

1. **Operate**.
2. **Terraform states**: one state per lab, with the job that last changed it.

The ⋮ menu of a state can lock it or remove it. Do neither by hand: a removed state makes Terraform forget what
exists ([lesson 6 of the tutorial](TUTORIAL.md)).

> **Cheatsheet — page 17**
> - 🗂️ **Operate › Terraform states:** Terraform's memory, one per lab
> - ✅ **Remember:** never remove a state by hand

---

## Settings and people

### Page 18 — CI/CD variables

Passwords, keys and tokens are never in git: they are **CI/CD variables**, given to the jobs when they run.

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![The CI/CD variables of the deploy project](../img/19-variables.png)

1. **Settings**.
2. **CI/CD**, then expand **Variables**.

Each variable has flags: **Masked** (hidden in job logs), **Protected** (given only to pipelines of protected
branches such as `main`), **Expanded**. **Group variables (inherited)**, lower on the page, come from the group App
Lab, such as `DEPLOY_REPO_TOKEN` ([setting up GitLab](BOOTSTRAP.md)). The values stay hidden until someone clicks
**Reveal values**: never do that on a shared screen.

> **Cheatsheet — page 18**
> - 🔐 **Settings › CI/CD › Variables:** the secrets of the jobs; group variables apply to all three projects
> - 🙈 **Masked:** hidden in logs · **Protected:** only for `main`
> - ✅ **Remember:** never reveal values on a shared screen; never copy one into git

### Page 19 — Protected branches

A **protected branch** cannot be pushed to, merged into or deleted by just anyone.

📍 **App Lab › front › Settings › Repository › Protected branches**

![The protected branches of the front](../img/40-gitlab-protected-branches.png)

1. **Settings**, then **Repository**.
2. **Protected branches**: click its title to expand it.
3. **main**, the default branch, is protected.
4. **Allowed to merge**: Maintainers.
5. **Allowed to push and merge**: Maintainers. The switch below it, **Allowed to force push**, is off: nobody can
   rewrite `main`'s history.

That is why the protected CI/CD variables (page 18) are given only to pipelines of `main`: only Maintainers can put
code there.

> **Cheatsheet — page 19**
> - 🛡️ **Settings › Repository › Protected branches:** who may merge, push, force push
> - ✅ **Remember:** `main` is protected in every project; **Unprotect** is not a fix

### Page 20 — Members

**Members** lists who can open a project, and with which **role**.

📍 **App Lab › front › Manage › Members**

![The members of the front](../img/39-gitlab-members.png)

1. **Members**, a pinned item (also under **Manage**).
2. **Role**: `root` is **Owner**, inherited from the group App Lab.
3. **Invite members**: adds someone, with a role and an end date.

| Role | Can, in short |
| --- | --- |
| Guest, Reporter | Read, and comment |
| Developer | Push to unprotected branches, run pipelines |
| Maintainer | Also push and merge to protected branches, change most settings |
| Owner | Everything, including deleting the project |

> **Cheatsheet — page 20**
> - 👤 **Manage › Members:** who, with which role, until when
> - ✅ **Remember:** give the smallest role that does the job

### Page 21 — The Admin area and the runner

**Admin**, in the top bar, opens the settings of the whole GitLab, beyond any group or project. Only an
administrator sees it.

📍 **Admin › Dashboard**

![The Admin area](../img/41-gitlab-admin.png)

1. **Users**: every account. The lab has `root` (Administrator), `pipeline-bot`, and two accounts GitLab makes
   itself.
2. **CI/CD**: the runners, under **CI/CD › Runners**.

The **runner** is the machine that executes the jobs, here the container `applab-runner`:

📍 **Admin › CI/CD › Runners**

![The runner of the lab](../img/20-runner.png)

1. **Admin**.
2. **CI/CD**.
3. **Runners**: the lab's runner, its tags, and whether it is **online**. A pipeline stuck on **pending** usually
   means the runner is offline ([lesson 8 of the tutorial](TUTORIAL.md)).

> **Cheatsheet — page 21**
> - 🛠️ **Admin:** users, runners and settings of the whole GitLab
> - 🏃 **Admin › CI/CD › Runners:** online? pipelines pending = look here
> - ✅ **Remember:** change Admin settings only when a guide says so

---

## Page 22 — Cheatsheet: every page on one table

| I want to… | Page | 📍 Path |
| --- | --- | --- |
| Sign in | 1 | http://localhost:8929, `root` |
| Find a project or a page | 3 | `/`, then type |
| Open the three repos | 4 | App Lab |
| Read a file | 6 | *project* › Code › Repository |
| See who changed what | 7 | *project* › Code › Commits |
| See the branches | 8 | *project* › Branches |
| Propose a change to `main` | 9 | *project* › Merge requests › New merge request |
| See the pipelines | 10 | *project* › Build › Pipelines |
| Read a job's log | 11 | *project* › Build › Jobs › *job* |
| Run a pipeline without a push | 12 | *project* › Build › Pipelines › New pipeline |
| Ship to production | 12 | deploy › Build › Pipelines › *#number* › ▸ `demo:lancer` |
| Check `.gitlab-ci.yml` | 13 | *project* › Build › Pipeline editor › Validate |
| Read the test report | 14 | *pipeline* › Tests |
| See the images | 15 | *project* › Deploy › Container registry |
| See what runs where | 16 | deploy › Operate › Environments |
| See Terraform's memory | 17 | deploy › Operate › Terraform states |
| See the secrets' names | 18 | *project* › Settings › CI/CD › Variables |
| See who may push to `main` | 19 | *project* › Settings › Repository › Protected branches |
| See who has access | 20 | *project* › Manage › Members |
| Check the runner | 21 | Admin › CI/CD › Runners |

**The buttons that change something**: Edit (6, 13), Create merge request and Merge (9), Retry (11), New pipeline
and ▸ (12), Reveal values (18), Unprotect (19), Invite members (20). Everything else only shows.

---

## Page 23 — Words

| Word | Meaning | Page |
| --- | --- | --- |
| Instance | One GitLab installation: here, the container `applab-gitlab` | 21 |
| Group | Projects and people together: App Lab | 4 |
| Project | One git repo, with its pipelines, registry and settings | 5 |
| Branch | A line of work: `main`, `dev` | 8 |
| Commit | One saved change, named by a short hash | 7 |
| Merge request (MR) | A request to bring a branch into another one | 9 |
| Pipeline | The jobs run for one commit, in stages | 10 |
| Job | One step of a pipeline, with its log | 11 |
| Manual job | A job that waits for a click: `demo:lancer` | 12 |
| Registry | Where the images are stored | 15 |
| Environment | A place where the app runs: `staging`, `prod-demo` | 16 |
| CI/CD variable | A setting or secret given to the jobs | 18 |
| Protected branch | A branch only some roles may change | 19 |
| Role | What a member may do: Guest to Owner | 20 |
| Runner | The machine that executes the jobs | 21 |

---

## Page 24 — Mistakes every beginner makes

| What you see | Cause | What to do |
| --- | --- | --- |
| http://localhost:8929 does not answer, or shows 502 | GitLab is still starting | Wait 3 to 5 minutes after `docker compose up -d` |
| A link to a project shows "404" or the sign-in page | You are signed out; private projects are hidden | Sign in (page 1) |
| A menu item is not where the guide says | Its section is folded | Click the section name (**Build**, **Code**…) to unfold it |
| The left menu is gone | The window is narrow, or the menu is collapsed | Widen the window, or **Collapse sidebar** again at the bottom left |
| A pipeline stays **pending** | The runner is offline | Admin › CI/CD › Runners (page 21) |
| A push to `main` is refused | `main` is protected | Push to a branch and open a merge request (page 9) |
| **Merge** is greyed out | The MR is a draft, its pipeline is still running, or the project requires a green pipeline | Mark it ready, wait, or fix the red job (page 11) |
| A Retry deployed again | Retry reruns the job, deploy jobs included | Expected: Retry a deploy job only on purpose |
| A change made with **Edit** started a pipeline | Edit commits to the branch | Expected; in the lab, edit in `repos/` instead |
| The yellow banner on Home or in the Admin area | A message for the administrator about a GitLab setting | Leave it; it does not concern the lab's work |

---

## In a real project

A real GitLab holds many groups and subgroups, and people sign in with the company's account (SSO) instead of a
shared `root`. Merge requests need approvals before **Merge**, protected branches and environments decide who may
deploy where, and the runners are shared machines with their own tags. The pages stay the same ones: Code for the
history, Build for the pipelines, Deploy and Operate for what was delivered, Settings for the secrets and the rules.
Once you know where each page is, any GitLab feels familiar.
