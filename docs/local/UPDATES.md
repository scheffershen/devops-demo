# Know what you ship: pin, scan, update

**English** · [中文](UPDATES.zh.md) · Back to [the tutorial](TUTORIAL.md)

> **What was run, in December 2026.** The front's pipeline and the bot ran on a small throwaway GitLab: the scan was red
> on Node 20, green on Node 24.24.0, and the bot opened three merge requests. On 28 December, the pipelines of
> the back and of the front ran on the lab's own GitLab, on a branch, then on `dev`: the scans were green, and only then
> did staging get the new images. The same day the bot ran there too, started with ▶ from its weekly schedule: seven merge
> requests. Five were green; PHP 8.6 for the back was red at the unit tests; the bot's own new version has no pipeline to
> try it. **Not seen yet:** the schedule starting by itself.

Your image holds much more than your code: a small Linux, a language, their packages. You did not write them, but you
ship them. This guide gives the lab three habits:

| Habit | Question it answers | Where in the lab |
| --- | --- | --- |
| **Pin** | What exactly did I build from? | the `FROM` and `image:` lines of `front` and `back` |
| **Scan** | Does my image hold a fault that is already known? | the job `image:scan`, in both pipelines |
| **Update** | Is there a newer version, and does it work with my code? | the project `updates`, once a week |

They need each other. A pin alone grows old. A scan alone tells you about a fault, but does not repair it. A bot alone
proposes changes that nobody checks.

---

## Step 1 — Pin: write the whole version

```dockerfile
FROM node:20-alpine         # moves: "the newest Node 20", another one next month
FROM node:24.24.0-alpine    # stays: this version
```

A short tag is a label that its owner moves. Build the same commit twice, a month apart, and you may get two different
images. A full version builds from the same version each time, and a change of version becomes a commit: you can read
it, try it, and undo it.

Write the same version everywhere it is used. For the front, that is two files:

| File | Lines |
| --- | --- |
| `repos/front/Dockerfile` | `FROM node:24.24.0-alpine` |
| `repos/front/.gitlab-ci.yml` | `image: node:24.24.0-alpine`, in `lint` and in `test:unit` |

If the tests ran on one version and the image on another, a green pipeline would prove nothing about the image.

**Why Node 24.** Node 20 no longer receives repairs: its last version is `20.20.2`. When a fault is found in it, no
newer `20` will fix it. Node 24 changes one thing for the tests: after `node --test`, it wants files, not a folder. So
`package.json` says `node --test tests/*.test.js`.

**One step further: the digest.** A tag, even a full one, can still be moved by whoever owns the image. A **digest**
cannot: it is computed from the content.

```yaml
name: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
```

Docker uses the digest; the tag is there for you to read. The lab does this for the scanner and for the bot: they are
other people's programs, and they run inside your pipeline.

> **Cheatsheet — step 1**
> - 📌 **Pin:** three numbers, `24.24.0-alpine`, not `24-alpine`, never `latest`
> - 🔁 **The same version** in the `Dockerfile` and in the jobs that test
> - 🔒 **Digest:** `name:tag@sha256:…` for the tools that run in your pipeline

---

## Step 2 — Scan: the job `image:scan`

```yaml
stages: [quality, test, image, scan, staging]

image:scan:
  stage: scan
  image:
    name: aquasec/trivy:0.77.0@sha256:…
    entrypoint: [""]
  variables:
    TRIVY_USERNAME: $CI_REGISTRY_USER
    TRIVY_PASSWORD: $CI_REGISTRY_PASSWORD
    TRIVY_CACHE_DIR: /cache/trivy
    TRIVY_NO_PROGRESS: "true"
    TRIVY_TIMEOUT: 30m
  script:
    - trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "$CI_REGISTRY_IMAGE:sha-$CI_COMMIT_SHORT_SHA"
```

[Trivy](https://trivy.dev/) lists the packages inside the image, then compares them with a public list of known faults.
Each fault has a name, `CVE-` and two numbers.

- `entrypoint: [""]`: the image normally starts Trivy by itself. Emptied, it lets GitLab run the `script` instead.
- `TRIVY_USERNAME`, `TRIVY_PASSWORD`: how to read the registry. GitLab creates both values for each job.
- `--exit-code 1`: without it, Trivy prints what it finds and the job stays green.
- `--severity CRITICAL`: the worst faults only. Start there. Add `HIGH` once this is quiet.
- `--ignore-unfixed`: only the faults that already have a repair. The others you can do nothing about today.
- `TRIVY_CACHE_DIR`: where the list of faults is kept. The runner keeps the folder `/cache` from one job to the next, so
  only the first scan waits for the download. It keeps one folder per project, and another for the protected branches:
  each has its own first scan and its own list. A list takes about 2 GB: too much for GitLab's own `cache:`, which
  would zip it and unzip it in every job. In the lab's run, on a slow line, that first download took about nine minutes
  for each project, and the scan itself a few seconds.
- `TRIVY_TIMEOUT`: Trivy gives up after 5 minutes, and the download counts. On a slow line the job would turn red with
  no fault found.

### The gate: `needs`

```yaml
staging:bump:
  needs: ["image:scan"]
```

This line decides whether the scan protects anything. It used to say `image:build`. `needs` lets a job start before
its column: with the old line, staging would have received the image while the scan was still running, or after it
failed.

### What a red scan stops, and what it does not

| After a red scan | |
| --- | --- |
| The image | is in the registry: `image:build` pushed it before the scan |
| Staging | does not move: it keeps the version it has |
| Production | does not move either: it only receives what a person chose |

### What to do when it is red

1. Read the report: the package, the version you have, the version that repairs it.
2. Most of the time, the package belongs to the base image. Take a newer base, in the `Dockerfile` **and** in the jobs.
3. Push. The tests say whether your code accepts it, the scan says whether the fault is gone.

If you must ship before that, a file `.trivyignore` at the root of the repo silences one fault, until a date you choose:

```text
# the reason, and who decided
CVE-0000-0000 exp:2027-01-31
```

### Two real answers

| Image | Scanned | The job | What it said |
| --- | --- | --- | --- |
| the front on `node:20.20.2-alpine` | 26 December 2026 | 🔴 red | `Total: 2 (CRITICAL: 2)`: `tar` 6.2.1, repaired in 7.5.19, and `cross-spawn` 7.0.3, repaired in 7.1.0. Both are inside `npm`, so in the base image |
| the back on `php:8.3.38-cli-alpine` | 28 December 2026 | 🟢 green | 41 packages, no critical fault. 12 less serious ones, 3 of them `HIGH`, all in the base image |

**Green is not "safe".** It means: no *known*, *critical* fault that *has a repair*, *today*. The list grows every
day, so an image that has not changed can be green on Monday and red on Friday.

**The scanner does not see PHP or Node themselves.** It reads the lists of packages: Alpine's, and those of `npm`. In
these two images, the programs `php` and `node` are in neither list. A fault in PHP itself would leave the scan green. For
those two, the pin and the bot of Step 3 do the work, and the news of [PHP](https://www.php.net/) and of
[Node](https://nodejs.org/en/blog/vulnerability) tell you when to hurry.

> **Cheatsheet — step 2**
> - 🔎 **The job:** after `image`, before `staging`; red = a critical fault with a repair
> - 🚦 **The gate:** `staging:bump` needs `image:scan`, not `image:build`
> - 🩹 **The repair:** nearly always a newer base image
> - 🙈 **Not seen:** PHP and Node themselves; follow their releases

---

## Step 3 — Update: the project `updates`

[Renovate](https://docs.renovatebot.com/) reads the versions in your files, asks the registries for newer ones, and
opens a merge request for each. It has its own small project, `App Lab › updates`: one job, no code.

| File | What it says |
| --- | --- |
| `repos/updates/.gitlab-ci.yml` | run Renovate, by the schedule or by hand, on these three repos |
| `renovate.json`, in each of the three repos | which files to read there, and which branch to propose to |

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:recommended"],
  "baseBranchPatterns": ["dev"],
  "enabledManagers": ["dockerfile", "gitlabci"],
  "minimumReleaseAge": "3 days",
  "prHourlyLimit": 0
}
```

- `baseBranchPatterns`: propose to `dev`, the branch of staging. Production stays a separate decision.
- `enabledManagers`: read the `Dockerfile` and `.gitlab-ci.yml`, nothing else.
- `minimumReleaseAge`: leave a new version alone for three days. A bad or stolen release is often noticed and
  withdrawn in its first days.
- `prHourlyLimit`: by default, two merge requests an hour at most. `0` removes the limit: once a week, you want them all.

Renovate reads `renovate.json` on the repo's **default** branch, `main`. A file that is only on `dev` is not seen.

### Set it up, once

The bot needs a key of its own. **You create it**, not a script, and it never goes in a file or a chat.

1. 📍 **App Lab › Settings › Access tokens › Add new token.** Name `updates`, role **Developer**, scope **api**, and an
   expiry date. Copy it: GitLab shows it once. The role Developer can open a merge request, but cannot push to `main`.
2. 📍 **App Lab › updates › Settings › CI/CD › Variables › Add variable.** Key `RENOVATE_TOKEN`, the token as value.
   Under **Visibility**, choose **Masked and hidden**, and tick **Protect variable**.
3. 📍 **App Lab › updates › Build › Pipeline schedules › New schedule.** Every Monday at 6:00, that is `0 6 * * 1`, on
   `main`.
4. Try it now: on the schedule's row, press ▶.

**A green job does not prove that a request was opened.** When Docker Hub does not answer, the bot cannot read the date
of a release, so it proposes nothing, and its job still ends green. Look at the merge requests, not at the colour.

The lab's PC must be on, with GitLab and the runner started, at the hour of the schedule.

### Read a proposal

The merge request says which version goes, which one comes, and in which files. Its branch has its own pipeline, like
any other: checks, image, scan. `staging:bump` is not in it: that job is for `dev` only. So a green pipeline says nothing
about the `alpine` image, which only that job uses: after that merge, look at `staging:bump` on `dev`. The bot's own
image, in `updates`, is not tried either: after that merge, start the schedule once with ▶.

| The pipeline | What you do |
| --- | --- |
| 🟢 green | read what changes, then merge into `dev`: staging receives it |
| 🔴 red | nothing is broken: `dev` has not moved. Read the red job, repair your code on that branch, or close the request |

A closed request is not opened again for the same version.

**What it does not see.** Images named inside a `script`, such as `mysql:8.4.13` in the back's `image:build`, and those of
the lab's `compose.yml`, which is not in one of these repos. Update these by hand.

> **Cheatsheet — step 3**
> - 🤖 **The bot proposes, the tests judge, you decide**
> - 🔑 **Its key:** a group token, role Developer, scope `api`, in a masked and protected variable
> - 📅 **When:** Build › Pipeline schedules; by hand with ▶

---

## Step 4 — The same on GitHub

The scan is the same job in another language. The updates need no project: GitHub has its own bot, Dependabot.

`.github/workflows/front.yml`, a job between the image and staging:

```yaml
  image-scan:
    needs: image-build
    runs-on: ubuntu-latest
    permissions:
      packages: read
    container:
      image: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
    env:
      TRIVY_USERNAME: ${{ github.actor }}
      TRIVY_PASSWORD: ${{ secrets.GITHUB_TOKEN }}
    steps:
      - run: |      # sh, not bash: the scanner's image has no bash
          name="$(echo "$GITHUB_REPOSITORY" | tr 'A-Z' 'a-z')"
          tag="sha-$(echo "$GITHUB_SHA" | cut -c1-8)"
          trivy image --exit-code 1 --severity CRITICAL --ignore-unfixed "ghcr.io/$name:$tag"
```

`.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: docker
    directory: /
    schedule:
      interval: weekly
```

---

## Step 5 — Try it yourself

1. **See what you ship.** `docker history node:24.24.0-alpine`: which line is the heaviest?
2. **Open the gate by mistake.** On a branch, put `needs: ["image:build"]` back in `staging:bump`. Which job can now
   start before the scan ends? Do not merge it.
3. **Make the bot work.** On `dev`, write the version before the newest one in the front's `Dockerfile` and in its two
   jobs. Press ▶ on the schedule. Which files does the merge request change?

## In a real project

Teams often scan the images already in production too, every night: they do not change, but the list does. They add
`HIGH`, keep the list of what each image holds (an **SBOM**), and let the bot merge by itself the smallest updates,
once their tests are good enough to be trusted.
