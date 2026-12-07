# Tutorial: using the Claude Code agents and commands of this repo

**English** · [中文](CLAUDE_AGENTS_TUTORIAL.zh.md)

This repo ships five ready-made helpers for Claude Code in the folder `.claude/`. This tutorial explains what they
are, how to call them, and what to expect back. It assumes you have never used an agent or a slash command.

**How to read it.** Diagrams show each idea (yellow: something you do, blue: an agent, green: a file or a result,
grey: Claude or a tool, red: a helper that edits files). A **📍** line says where to type or where a file is. Each
section ends with a **cheatsheet** box, and [section 9](#9-cheatsheet-on-one-page) puts them all on one page.

## 1. The two words to know

| Word | What it is | Where it lives |
| --- | --- | --- |
| **Agent** | A specialist with its own instructions and its own limited set of tools. Claude hands it one job; it works on its own and comes back with a report. | `.claude/agents/<name>.md` |
| **Command** | A shortcut you type, starting with `/`. Each command here does one thing: it reads your arguments and launches the matching agent. | `.claude/commands/<name>.md` |

So a command is the button, and the agent is the worker behind it.

| You type | Agent that works | What it does | Does it change files? |
| --- | --- | --- | --- |
| `/security-audit` | `security-auditor` | Looks for security problems in `server.js`, `lib/render.js`, the Dockerfile and the pipeline | No, read-only |
| `/urs-tracker` | `urs-tracker` | Compares what was built (front, back and deploy repos) with a list of requirements (a CSV) | No, read-only |
| `/design-extract` | `design-extractor` | Reads the look of the pages (the CSS and structure in `lib/render.js`) and writes a prompt you can paste into Claude to get a matching design | Writes one prompt file only |
| `/e2e-test` | `e2e-test-writer` | Writes end-to-end tests for a page: the real server against a fake back | Yes: test files, sometimes an `id` in `lib/render.js` |
| `/devops-cicd` | `devops-cicd` | Helps with the GitLab pipeline and the image, and explains each choice | Yes: `.gitlab-ci.yml`, `Dockerfile`, `scripts/`, `README.md` |

![The five helpers: what you type, who works, what it changes](docs/diagrams/agents-01-five-helpers.svg)

> **Cheatsheet — the two words**
> - 🧩 **Command** = `.claude/commands/<name>.md`, the button you type · **agent** = `.claude/agents/<name>.md`, the
>   worker behind it
> - 🟢 **Change nothing:** `/security-audit`, `/urs-tracker` · 🔴 **edit files:** `/e2e-test`, `/devops-cicd`
> - ✅ **Remember:** add `-zh` to any command to get the Chinese version

## 2. Before you start

1. **Open Claude Code in this folder** (`repos/front`). Claude only sees the `.claude/` folder of the project it was
   opened in.
2. **Check the commands are there.** Type `/` in the message box: the five names above should be in the list. In the
   terminal version, `/agents` also lists the five agents.
3. **Commit your work first** if you are about to use `/e2e-test` or `/devops-cicd`. They edit files, and a clean
   git state makes it easy to see and undo what they did (`git diff`, `git restore`).

Two things specific to this checkout:

- The `.claude/` folder is committed with the repo, so a teammate who clones it gets these helpers too. Each one also
  has a Chinese version, named with a `-zh` suffix (see the [Chinese tutorial](CLAUDE_AGENTS_TUTORIAL.zh.md)).
- The definitions fit this demo repo: a small Node server with no dependency (`server.js`, `lib/render.js`,
  `tests/`). `/urs-tracker` and `/devops-cicd` also read the two repos next to it, `../back` and `../deploy`, when a
  question goes beyond the front. `.claude/CLAUDE.md` gives every session the short guide to this repo.

> **Cheatsheet — before you start**
> - 📍 **Open:** Claude Code in `repos/front` › message box › type `/` (in the terminal, `/agents` lists the agents)
> - ⌨️ **Before an editing helper:** `git status` shows nothing to commit
> - ✅ **Remember:** a new or changed definition needs a new session

## 3. Two ways to call an agent

**With its command.** Type the command, then its arguments on the same line:

```
/security-audit auth
```

**With a plain sentence.** Name the agent and say what you want:

```
Use the security-auditor agent to check how file uploads are handled.
```

Use the command when your request fits its arguments: it is shorter and always passes them the same way. Use a
sentence when you need to explain more than the arguments allow.

Either way, the same thing happens:

1. Claude starts the agent and gives it your request.
2. The agent works on its own. You do not see every step, only that it is running.
3. The agent returns a report. Claude sums it up for you.
4. If something could be changed or saved, Claude **asks you first**. Nothing is applied behind your back.

![From what you type to the report, and who decides](docs/diagrams/agents-02-call-flow.svg)

> **Cheatsheet — calling an agent**
> - ⌨️ **Command:** `/security-audit uploads` · **sentence:** `Use the security-auditor agent to …`
> - 🔁 **Then:** the agent works alone → a report → Claude sums it up → Claude asks before any change
> - ✅ **Remember:** you approve every change

## 4. The five helpers, one by one

### `/security-audit` — find security problems

```
/security-audit [area]
```

| Argument | Meaning | If you leave it out |
| --- | --- | --- |
| `area` | The part to look at, for example `uploads`, `downloads`, `redirects`, `headers`, `pipeline` | The whole repo is audited |

Examples:

```
/security-audit
/security-audit uploads
```

**What you get.** A list of findings, each with a severity (🔴 serious, 🟠 medium, 🟡 minor), the exact file and
line, how it could be abused, and a fix. The report ends with a section of broader advice, for cases where the
right answer is to change an approach and not one line. It knows the lab's deliberate limits (no login, so anyone
can upload) and reports them once, as advice, not as a pile of findings.

**What it changes.** Nothing. This agent cannot edit files, which makes it the safest one to try first.

**Good to know.** The report is in English; `/security-audit-zh` gives it in Chinese. The real checks on uploads
(type, size) are in the back (`../back`): the agent may read them to confirm a point, but its findings are about
this repo.

> **Cheatsheet — `/security-audit`**
> - ⌨️ `/security-audit` · `/security-audit uploads` · in Chinese: `/security-audit-zh`
> - 📍 **Reads:** `server.js`, `lib/render.js`, `Dockerfile`, `.gitlab-ci.yml` · **writes:** nothing
> - 🔎 **Read:** the 🔴 findings first, and open each `file:line`

### `/urs-tracker` — measure progress against the requirements

"URS" means *User Requirement Specifications*: the list of what the application must do.

```
/urs-tracker <csv_path> [since] [until] [scope]
```

| Argument | Meaning | If you leave it out |
| --- | --- | --- |
| `csv_path` | Path of the CSV file that lists the requirements. **Required.** | Claude asks you for it |
| `since` | Start date of the period, for example `2026-06-12` | 7 days ago |
| `until` | End date of the period | Today |
| `scope` | A theme to limit the check to, for example `documents` | Everything |

Example:

```
/urs-tracker scratchpad/urs.csv 2026-06-12 2026-06-19
```

**What you get.** A recap of what was done in the period (from git), then one line per requirement with a status
(✅ done, 🟡 partial, ⛔ not done, ❔ unclear), the evidence (a commit, a file and line, a route) and any caveat.
It ends with a percentage and a list of points to watch. A requirement about stored files or deployment is judged in
`../back` or `../deploy`, and the evidence names the repo.

**What it changes.** Nothing.

**Good to know.**

- Put the CSV **inside the repo** (for example in `scratchpad/`) and give that path: it is the simplest. Any path
  Claude can read works too.
- The report is in English; `/urs-tracker-zh` gives it in Chinese.
- A requirement marked ✅ means the agent found the code for it. It does not mean someone tested it by hand.

> **Cheatsheet — `/urs-tracker`**
> - ⌨️ `/urs-tracker scratchpad/urs.csv 2026-06-12 2026-06-19` · in Chinese: `/urs-tracker-zh`
> - 📍 **Reads:** the CSV, and the git history and code of `.`, `../back`, `../deploy` · **writes:** nothing
> - 🔎 **Read:** ⛔ and 🟡 first; ✅ means the code was found, not that someone tested it

### `/design-extract` — turn the real design into a prompt

```
/design-extract [target] [output_path] [scope]
```

| Argument | Meaning | If you leave it out |
| --- | --- | --- |
| `target` | What you want Claude to design afterwards, for example `"user list page"` | A general prompt you can reuse |
| `output_path` | Where to write the prompt | `scratchpad/claude-design-prompt.md` |
| `scope` | Limit the extraction: `pages`, `forms`, `tables`, `messages` | Everything |

Example:

```
/design-extract "user list page" scratchpad/users-prompt.md tables
```

**What you get.** One Markdown file holding a complete prompt: page width, font, the few colors the CSS defines,
how forms, tables and messages are built, and the wording of the messages. Paste it into Claude when you ask for a
mock-up, and the result follows the real look of the app. The agent also lists what it could not find in the code,
under "Assumptions / to confirm".

**What it changes.** Only the output file. It never edits the application code.

**Good to know.** The agent is forbidden to guess: every value in the prompt comes from a line it read. This demo
has almost no design (one `<style>` block, the browser's default buttons and inputs), so expect a short prompt that
says so: that is an honest result, not a failure.

> **Cheatsheet — `/design-extract`**
> - ⌨️ `/design-extract "user list page" scratchpad/users-prompt.md tables` · in Chinese: `/design-extract-zh`
> - 📍 **Reads:** `lib/render.js` · **writes:** one prompt file (by default `scratchpad/claude-design-prompt.md`)
> - 🔎 **Read:** "Assumptions / to confirm" before you use the prompt

### `/e2e-test` — write end-to-end tests for a page

The upload test starts the **real** front (`server.js`) and a **fake back** on local HTTP ports.
It posts a form to the front, checks the `303` response and its `Location` header, then inspects the multipart
request the fake back recorded.

![The upload form travels through the front to the fake back, and the test checks the redirect and the recorded request](docs/diagrams/agents-03-e2e-fake-back.svg)

```
/e2e-test <target> [scope]
```

| Argument | Meaning | If you leave it out |
| --- | --- | --- |
| `target` | The page or route to test, for example `/documents` or `/documents/:id/edit`. **Required.** | Claude asks you for it |
| `scope` | `list`, `create`, `modify`, `delete`, `download`, `errors`, or several separated by commas | Every flow of the page |

Examples:

```
/e2e-test /documents
/e2e-test /documents delete,download
```

**What you get.** Tests in `tests/<page>.test.js`, built on the helpers of `tests/documents.test.js`
(`startFakeBack`, `withFront`, `form`), and a report: files created, what each test covers, what was left out and
why, and the result of `npm test`.

**What it changes.** It adds test files. It may also add a stable `id` or `data-*` attribute to `lib/render.js`,
because tests must find elements by a stable hook, never by text or CSS. It never changes what the server does.

**Good to know.**

- The agent always runs `npm test` at the end: these tests take about a second and need nothing running.
- Checks against the deployed staging (the real back, database and bucket) live in `../deploy/scripts/staging-e2e.sh`.
  The agent proposes lines for it but does not edit that repo.
- Read the new tests before you commit them. A test that passes for the wrong reason is worse than no test.

> **Cheatsheet — `/e2e-test`**
> - ⌨️ `/e2e-test /documents` · `/e2e-test /documents delete,download` · in Chinese: `/e2e-test-zh`
> - 📍 **Writes:** `tests/<page>.test.js`, maybe an `id` in `lib/render.js` · **runs:** `npm test`
> - 🔎 **Read:** the new tests before you commit them

### `/devops-cicd` — pipeline and Docker, explained

```
/devops-cicd [task]
```

| Argument | Meaning | If you leave it out |
| --- | --- | --- |
| `task` | What you want, in your own words | The agent reviews the pipeline and the Docker files, and proposes next steps |

Examples:

```
/devops-cicd
/devops-cicd audit the .gitlab-ci.yml
/devops-cicd which values should be CI/CD variables
```

**What you get.** An explanation written for a beginner: for each change, the reason and the meaning of every
pipeline keyword it introduces. When it edits a file, it explains the diff.

**What it changes.** It may edit `.gitlab-ci.yml`, the `Dockerfile`, `scripts/` and `README.md`. It knows the whole
chain (this repo builds the image; the deploy repo puts it on staging and the labs) and proposes changes to the deploy
repo without making them.

**What it never does.**

- It never pushes, never deploys and never starts a pipeline job. It prepares; a person pushes.
- It never writes a secret into a tracked file. Passwords and tokens belong in GitLab ▸ Settings ▸ CI/CD ▸
  Variables.

**Good to know.** Ask for one thing at a time. The agent is told to change one stage at a time, so that a broken
pipeline is easy to trace back to one change.

> **Cheatsheet — `/devops-cicd`**
> - ⌨️ `/devops-cicd` · `/devops-cicd audit the .gitlab-ci.yml` · in Chinese: `/devops-cicd-zh`
> - 📍 **Writes:** `.gitlab-ci.yml`, `Dockerfile`, `scripts/`, `README.md` · **never:** pushes, deploys, writes a secret
> - 🔐 **Secrets go to:** 📍 App Lab › front › Settings › CI/CD › Variables in GitLab

## 5. A first session, step by step

This takes about fifteen minutes and changes nothing in the repo.

1. Open Claude Code in `repos/front` and type:
   ```
   /security-audit
   ```
2. Wait for the report. Read one finding in full: open the file at the line it gives and check that the problem
   is really there.
3. Claude asks whether you want to apply a fix or save the report. Answer **no** this time.
4. Ask a follow-up in plain words, for example: `Explain finding F2 as if I had never heard of XSS.`
5. Now try a question without a command:
   ```
   Use the devops-cicd agent to explain what each job of .gitlab-ci.yml does. Do not change any file.
   ```

You have now used both ways of calling an agent, and seen that you stay in control of every change.

![A safe session: you stay in control of every change](docs/diagrams/agents-04-safe-session.svg)

## 6. Good habits

- **Check the evidence.** Every finding should point to a file and a line. Open it. Agents can be wrong, and they
  can be right about the line and wrong about the conclusion.
- **Say what must not happen.** "Do not change any file" or "only look at `lib/`" are valid instructions and are
  respected.
- **One job per call.** A narrow request gets a precise answer; "check everything and fix it" gets a vague one.
- **Review before you commit.** Run `git diff` after any agent that edits files.
- **Never paste a secret** (password, token, key) into a request.
- **Cost.** All five agents are set to the most capable model (`model: opus`), which is also the most expensive.
  A full audit of a large code base is not free; give an area when you can.

## 7. When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The command is not in the `/` list | Claude Code was opened in another folder, or the session started before `.claude/` existed | Open it in `repos/front` and start a new session |
| The agent talks about files this repo does not have | The session started before the agents were updated, or a copy from another project is open | Start a new session in `repos/front` |
| `/urs-tracker` cannot read the CSV | Wrong path, or a file Claude is not allowed to read | Copy the file into the repo and give that path |
| `npm test` fails after `/e2e-test` | A new test is wrong, or it found a real bug | Read the failing test and the agent's report; ask it to fix the test, never the server, unless the bug is real |
| The report is not in your language | The English agents answer in English, the `-zh` ones in Chinese | Use the other command, or add "answer in …" to your request |
| The agent did more than you wanted | The request was too open | Undo with `git restore`, then ask again with a narrower request |

## 8. Reading and changing a definition

Both kinds of file are plain Markdown, so you can read exactly what an agent is told to do.

![Where the definitions live, and how a command finds its agent](docs/diagrams/agents-05-definitions.svg)

**An agent file** starts with a header, then the instructions:

```markdown
---
name: security-auditor
description: When Claude should use this agent. Claude reads this line to decide.
tools: Read, Grep, Glob, Bash
model: opus
---

# ROLE
You are a …
```

- `tools` is the list of what the agent may use. `security-auditor` and `urs-tracker` have no `Edit` or `Write`,
  and their instructions forbid changing files. They do have `Bash` (to run `git log`, `grep` and the like), which
  could write a file in theory, so "read-only" rests on the instructions as well as on the tool list.
- `description` matters: it is how Claude decides, on its own, that a request is a job for this agent.

**A command file** is a message written in advance:

```markdown
---
description: One line shown in the list of commands
argument-hint: "[area]"
---

Launch the **security-auditor** agent …
Scope: `$ARGUMENTS`
```

`$ARGUMENTS` is replaced by whatever you type after the command.

To add your own, copy an existing file, rename it, and edit it. Start a new session so Claude loads it. A good
first one is a command with no agent at all, for example `.claude/commands/explain.md`:

```markdown
---
description: Explain a file to a newcomer
argument-hint: "<file path>"
---

Read `$ARGUMENTS` and explain, for someone new to the project: what the file is for, what calls it, and the one
thing to be careful with when changing it. Do not change any file.
```

Then type `/explain server.js`.

> **Cheatsheet — the definitions**
> - 📍 **Files:** `.claude/agents/<name>.md`, `.claude/commands/<name>.md`, `.claude/CLAUDE.md`
> - 🔗 **The link:** a command's `subagent_type` is the agent's `name`
> - ✅ **Remember:** edit, then start a new session; change the `-zh` twin too

## 9. Cheatsheet on one page

📍 **Where:** Claude Code opened in `repos/front`, message box. Add `-zh` to any command for the Chinese version.

| Command | Arguments | Example | Reads | Changes |
| --- | --- | --- | --- | --- |
| `/security-audit` | `[area]` | `/security-audit uploads` | `server.js`, `lib/render.js`, `Dockerfile`, pipeline | Nothing |
| `/urs-tracker` | `<csv_path> [since] [until] [scope]` | `/urs-tracker scratchpad/urs.csv 2026-06-12` | the CSV, git and code of front, back, deploy | Nothing |
| `/design-extract` | `[target] [output_path] [scope]` | `/design-extract "user list page"` | `lib/render.js` | One prompt file |
| `/e2e-test` | `<target> [scope]` | `/e2e-test /documents delete` | the page, `tests/documents.test.js` | Test files, maybe an `id` |
| `/devops-cicd` | `[task]` | `/devops-cicd audit the .gitlab-ci.yml` | pipeline, `Dockerfile`, `scripts/`, `../deploy` | Pipeline files, `README.md` |

| I want to… | Do this |
| --- | --- |
| See the commands | Type `/` in the message box |
| Call an agent without its command | `Use the <agent> agent to …` |
| Forbid changes | Add "Do not change any file." to the request |
| See what an agent changed | `git diff` |
| Undo it | `git restore <file>` |
| Load a new or changed definition | Start a new session |
| Get the report in the other language | Use the command with or without `-zh` |
