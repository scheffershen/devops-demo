# Cheatsheet: the lab on one page

**English** · [中文](CHEATSHEET.zh.md) · Back to [the tutorial](TUTORIAL.md) · [GitLab, page by page](GITLAB.md) · [Reading the pipelines](GITLAB-CI.md) · [The lab's engine](COMPOSE.md) · [Setting up GitLab](BOOTSTRAP.md) · [Watching the pipelines](STATUS.md) · [The deploy repo](DEPLOY.md) · [Checking before deploying](VALIDATE.md) · [Launching a lab](PROD-CHAINE.md) · [The back repo](BACK.md) · [The front repo](FRONT.md) · [The gateway](GATEWAY.md) · [Writing the gateway's configuration](GATEWAY-RENDER.md) · [Bringing the gateway up to date](GATEWAY-APPLY.md) · [The dev environment](DEV.md) · [Scaling the lab](SCALING.md) · [The autoscaler](AUTOSCALE.md) · [Load testing](LOADTEST.md) · [A company GitLab on vSphere](../cloud/GITLAB-VSPHERE.md) · [The lab's sites on vSphere](../cloud/CLOUD.md)

Keep this page open next to GitLab. Each table answers one question: *where is it*, *what do I type*, *what does
this job do*, *what does this word mean*, *what went wrong*.

![The whole delivery chain](../diagrams/00-whole-chain.svg)

**Colours used in the diagrams.** Yellow: something a person does. Blue: a job of the back or front pipeline.
Purple: a job of the deploy pipeline. Green: something stored or running (a file in git, an image, a site).
Grey: the gateway, the runner, GitLab itself. Red: a failure or a refusal.

**In the screenshots.** The dark banner on top gives the path to the page (📍 App Lab › back › Build › Pipelines).
The red boxes show what to click, in the order of their numbers.

**On this page.** 1 addresses · 2 where in GitLab · 3 commands · 4 the jobs · 5 words · 6 when something goes wrong ·
7 three rules. Sections 1 to 4 and 6 end with a **Keep in mind** box: the three lines to remember if you read
nothing else.

---

## 1. Addresses

| What | Address | Login |
| --- | --- | --- |
| GitLab | http://localhost:8929 | `root` / `GITLAB_ROOT_PASSWORD` in `.env` |
| Container registry | `localhost:5050` | same as GitLab |
| Staging | https://staging.localhost | none |
| Lab `demo` (production) | https://demo.localhost | none |
| Gateway status page | http://localhost:8404 | none, read-only |
| MinIO files (S3), no web console | `docker exec applab-minio mc ls --recursive local/app-staging-media` | none, `mc` runs inside the container |
| SSH to the lab's server | `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1` | the key file |
| Shared MySQL: `app_dev`, `app_staging`, `app_demo` | `127.0.0.1:3307`, or `docker exec -it applab-mysql mysql -uroot -p` | `root` / `MYSQL_ROOT_PASSWORD` in `.env` |
| Dev stack: the site, from `repos/front` | http://localhost:3000 | none ([DEV.md](DEV.md)) |
| Dev stack: the back, directly | http://localhost:8000/api/v1/health?db=1&storage=1 | none |

The first time, the browser warns about the certificate of `*.localhost`: **Advanced ▸ Continue**, or trust the lab's
authority once (see section 3).

![Which door for what: every address of the lab](../diagrams/cheat-01-doors.svg)

The gateway's status page: one block per site, a green line per copy that answers, a brown line (`MAINT`) per empty
place.

📍 **http://localhost:8404**

![The gateway status page](../img/24-gateway-status.png)

> **Keep in mind — addresses**
> - 🚪 **One door for the sites:** `*.localhost` and SSH go through `app-gateway`; GitLab is on `:8929`
> - 💻 **Your PC first:** the dev stack on http://localhost:3000, started in `repos/`
> - ✅ **Remember:** everything listens on `127.0.0.1`; nothing is reachable from another machine

## 2. Where is it in GitLab

Every path starts from the group **App Lab** (http://localhost:8929/app-lab). Each page, with a marked screenshot:
[GitLab, page by page](GITLAB.md).

![Where is it in GitLab: the left menu, as a map](../diagrams/cheat-02-gitlab-map.svg)

| I want to see… | Path | Lesson |
| --- | --- | --- |
| The three repos | 📍 App Lab | — |
| The pipelines of a repo | 📍 App Lab › *repo* › Build › Pipelines | 1 |
| The jobs of one pipeline | 📍 … › Build › Pipelines › *#number* (click the number) | 1 |
| The log of a job | click the job's name in the pipeline, or 📍 … › Build › Jobs › *job* | 2 |
| The images that were built | 📍 App Lab › *repo* › Deploy › Container registry | 2 |
| What the bot wrote | 📍 App Lab › deploy › Code › Commits | 3 |
| The e2e report | 📍 … › Build › Pipelines › *#number* › Tests | 4 |
| What runs where, and who deployed it | 📍 App Lab › deploy › Operate › Environments | 4 |
| The ▸ button to ship to production | 📍 App Lab › deploy › Build › Pipelines › *#number* (column `prod`) | 5 |
| Launch with options (`PLAN_SEULEMENT=1`) | click the name `demo:lancer` (not the ▸) › Variables; after a look, a new pipeline to apply | 5 |
| Start a pipeline by hand | 📍 App Lab › deploy › Build › Pipelines › **New pipeline** | 5 |
| Terraform's memory | 📍 App Lab › deploy › Operate › Terraform states | 6 |
| Secrets | 📍 App Lab › deploy › Settings › CI/CD › Variables | 8 |
| The machine that runs the jobs | 📍 Admin › CI/CD › Runners (**Admin** button, top right) | 8 |

The four pages you open most, with the clicks to reach them:

📍 **App Lab › back › Build › Pipelines**

![The pipelines of a repo](../img/03-back-pipelines.png)

📍 **App Lab › deploy › Build › Pipelines › #32**: the ▸ of `demo:lancer` ships to production

![The manual button demo:lancer](../img/13-pipeline-manual-button.png)

📍 **App Lab › deploy › Operate › Environments**

![What runs where: staging and prod-demo](../img/12-environments.png)

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![The CI/CD variables of the deploy project](../img/19-variables.png)

> **Keep in mind — GitLab**
> - 🧭 **Build** for pipelines and logs · **Operate** for what runs where · **Settings › CI/CD** for secrets
> - 🔢 **Click the number** of a pipeline to see its jobs; click a job's name for its log
> - ✅ **Remember:** the ▸ of `demo:lancer` is the only button that changes production

## 3. Commands

![A change, from your editor to production: one command per step](../diagrams/cheat-04-everyday.svg)

**Start and stop the lab** (from the `devops-lab` folder):

```powershell
docker compose up -d        # start; GitLab needs 3 to 5 minutes
docker compose stop         # stop; nothing is lost
python status.py            # latest pipelines and their jobs, from the terminal
python status.py --wait     # same, until nothing is running
```

**Try a change on your PC first** (from `repos/`, the dev stack of [DEV.md](DEV.md)):

```powershell
docker compose up -d mysql minio                      # first, in devops-lab/: the shared MySQL and MinIO
python bootstrap.py dev                               # then, in devops-lab/: app_dev and app-dev-media (safe to run again)
cd repos
docker compose up -d                                  # front and back, database app_dev, bucket app-dev-media; http://localhost:3000
docker compose exec back php tests/run.php            # the back's tests, in its container
docker compose exec front node --test tests/*.test.js # the front's tests
docker compose logs -f front back                     # follow the logs; Ctrl+C stops following
docker compose down                                   # stop; the dev data stays in the shared MySQL and MinIO
```

**Send a change to staging** (back or front):

```powershell
cd repos/front
git checkout dev
git pull
# edit, then:
git commit -am "feat: what changed"
git push                    # the first time: user root, password from .env
```

**Ship a release to production** (deploy repo):

```powershell
cd repos/deploy
git checkout main
git pull
Get-Content staging.yml                     # the two tags staging runs now
# write releases/1.2.0.yml and set "release: 1.2.0" in clients/demo/instance.yml
git checkout -b release-1.2.0
git add -A
git commit -m "release: 1.2.0 for the demo lab"
git push -u origin release-1.2.0            # open the printed link, wait for validate, merge
python status.py --play deploy demo:lancer  # same as clicking ▸ (add PLAN_SEULEMENT=1 to only plan)
```

**Look inside** the environments:

```powershell
docker ps                                            # what is running
docker logs --tail 20 app-gateway                    # what the gateway saw, one line per request
docker exec -it applab-mysql mysql -uroot -p        # a SQL prompt on the shared MySQL (root password in .env)
docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM schema_migrations"'
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1   # the lab's server
python status.py --log deploy demo:infra             # end of a job log
```

**Fix the PC side**:

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt            # trust the lab's HTTPS
certutil -delstore -user Root "App Lab local CA"                # undo
ssh-keygen -R "[127.0.0.1]:2222"                                # the server was replaced: forget its old key
icacls secrets\lab_ssh_key /inheritance:r /grant:r "$($env:USERNAME):F"   # "bad permissions" on the key
```

**Watch the lab grow under load** (from `devops-lab/`, two terminals; see [Scaling the lab](SCALING.md)):

```powershell
python autoscale.py --once                   # the lab's requests/s, its copies up, what it would do; changes nothing
python autoscale.py                          # adds and removes copies of the lab demo's front and back; Ctrl+C stops
python loadtest.py --workers 4 --seconds 60  # load on https://demo.localhost/documents, through the gateway
```

> **Keep in mind — commands**
> - 📁 **Where you are matters:** `devops-lab/` = the lab · `repos/` = the dev stack · `repos/<repo>` = git
> - 🚀 **Staging:** a push on `dev` · **production:** a release file, a merge request, then ▸
> - ✅ **Remember:** `docker compose down -v` deletes data: in `devops-lab/` that is all of GitLab, and every
>   environment's database in the shared MySQL

## 4. The jobs, and what to read in their log

**Back and front** (`.gitlab-ci.yml` of `repos/back` and `repos/front`; runs on every push, and `staging:bump` only on
`dev`):

| Job | Stage | What it does | Read in the log | If it is red |
| --- | --- | --- | --- | --- |
| `lint` | quality | Checks the syntax | the file and line named | fix that line, push again |
| `test:unit` | test | Runs the unit tests | the test that failed | nothing after it runs: no image |
| `image:build` | image | Builds the image, starts it with a throwaway database, migrates, calls it, then pushes `sha-<commit>` | `applied …`, `{"status":"ok","version":"sha-…"}`, `docker push` | the image is not pushed; staging keeps the old one |
| `image:scan` | scan | Looks for known faults in that image ([guide](UPDATES.md)) | the table of faults: package, version, repaired version | staging keeps the old one; take a newer base image |
| `staging:bump` | staging | Writes the new tag into `staging.yml` of `deploy`, as `pipeline-bot` | the commit it made | the deploy repo did not get the tag; rerun the job |

![The five stages of the back and front pipelines](../diagrams/01-app-pipeline.svg)

What a green `image:build` log looks like:

📍 **App Lab › back › Build › Jobs › image:build**

![Log of image:build: migration applied, health checked, image pushed](../img/05-back-job-image-build.png)

**Deploy** (`.gitlab-ci.yml` of `repos/deploy`; `validate` runs on every branch and merge request, the other jobs on
`main` only):

| Job | What it does | Read in the log | If it is red |
| --- | --- | --- | --- |
| `validate` | Checks the repo without touching a server | the file and rule it names | fix the file; nothing else ran |
| `prepare` | Waits until both images of `staging.yml` exist | the two tags | an image is missing: look at the app's `image:build` |
| `gateway:apply` | Makes the gateway match the repo | `certificate: kept`, `configuration: unchanged` | HAProxy refused the new file; the old one still serves |
| `storage:staging` | Makes staging's bucket and database, each with its own user, match Terraform | `200 (allowed)`, `403 (refused)`, then `database app_staging : allowed`, `database app_demo : refused` | read the plan; the isolation proof failed |
| `deploy:staging` | Pulls, migrates, restarts, checks | the last of the 4 titled steps | that step broke; staging may be half updated |
| `e2e:staging` | Calls the site through the gateway, like a user | Tests tab | read the report; staging is **not** rolled back |
| `demo:lancer` | Manual: the ▸ that says "now" | the variables it was launched with | — |
| `demo:infra` | Terraform: the lab's server, bucket and database | `Plan: x to add, y to change, z to destroy` | it wants to destroy something: only if you mean it, a new pipeline and `demo:lancer` with `PROD_REPLACE_VM=1` |
| `demo:socle` | Ansible: prepares the server | `PLAY RECAP … changed=` | the task named above the error |
| `demo:deployer` | Ansible: backup, migrate, start, check | `Back up the database…`, `applied …` | the previous version still serves until the start step |

![The deploy pipeline updates and tests staging](../diagrams/04-deploy-staging.svg)

> **Keep in mind — jobs**
> - 🔴 **A red job stops the stages after it:** nothing half-built goes further
> - 📜 **Read the end of the log first:** it names the file, the test or the step
> - ✅ **Remember:** what already runs keeps running; a red job never breaks staging or production by itself

## 5. Words

| Word | Meaning here |
| --- | --- |
| **Pipeline** | The list of jobs GitLab runs for one commit, described in `.gitlab-ci.yml` |
| **Stage** | A column of the pipeline. Stages run in order; a red job stops the stages after it |
| **Job** | One step (`lint`, `image:build`…). Its log is what you read when something breaks |
| **Runner** | The machine that executes the jobs. A job picks it by tag (`tags: [deploy-runner]`) |
| **Image** | The packaged app (Docker). Built once, then the same image runs everywhere |
| **Tag** (of an image) | Its name, `sha-<commit>`. Never `latest` |
| **Registry** | Where images are stored, `localhost:5050` |
| **Bump** | The commit that writes a new tag into `staging.yml` |
| **Staging** | The test copy of the site, updated automatically |
| **Release** | A file `releases/x.y.z.yml` pinning one front + back pair. Never changed once written |
| **Lab / instance** | One production site for one client, described in `clients/<lab>/instance.yml` |
| **Merge request (MR)** | A request to bring a branch into `main`, reviewed before it is merged |
| **Masked / Protected** | A variable hidden in logs / given only to pipelines of `main` |
| **Terraform plan / apply / state** | What it would do / doing it / its memory of what exists |
| **Ansible playbook / task** | A list of tasks / one result to reach (`ok` = already right, `changed` = fixed) |
| **Idempotent** | Running it twice changes nothing the second time |
| **Gateway** | The one door in front of every site and server (HAProxy in `app-gateway`) |
| **Bucket / object / key** | A storage space in S3 / a file in it / its name, or the secret that opens the bucket |
| **Migration** | A SQL file that changes the database, applied once per environment, never edited |
| **Dev stack** | The app run on your PC from `repos/back` and `repos/front`, with its own database and bucket in the shared MySQL and MinIO |
| **Shared MySQL** | One MySQL server, `applab-mysql`, with one database and one user per environment; a user opens its own database only |
| **Copy (replica)** | One more container of the same front or back. The gateway shares the requests between the copies |
| **Bind mount** | A folder of your PC seen inside a container without a copy: why a change shows at once |

## 6. When something goes wrong

![Something is wrong: four questions, in order](../diagrams/cheat-03-what-broke.svg)

| What you see | Probable cause | What to do |
| --- | --- | --- |
| http://localhost:8929 does not answer | GitLab is still starting | wait 3 to 5 minutes after `docker compose up -d` |
| `git push` asks for a password | first push from this folder | user `root`, password `GITLAB_ROOT_PASSWORD` from `.env` |
| A pipeline stays "pending" | the runner is not running | 📍 Admin › CI/CD › Runners: is it online? |
| `test:unit` red, nothing after it | a test failed | read the test name in the log, fix, push |
| No new `chore(staging)` commit in deploy | `staging:bump` did not run or failed | open the app's pipeline, look at its last job |
| `e2e:staging` orange "passed with warnings" | a newer pipeline replaced the pair before the checks | read the checks of the newer pipeline |
| Staging site answers 503 | its front or back is stopped | http://localhost:8404 shows which line is red; `docker start …` |
| Browser warns about the certificate | the lab's authority is not trusted | **Advanced ▸ Continue**, or `certutil` (section 3) |
| `demo:infra` red with "destroy" in the plan | the change would replace the server | read the plan; only if intended, a new pipeline and `demo:lancer` with `PROD_REPLACE_VM=1` |
| ssh: "host key changed" | the lab's server was replaced | `ssh-keygen -R "[127.0.0.1]:2222"` |
| ssh: "bad permissions" | the key file is readable by others | the `icacls` line of section 3 |
| Production did not change after merging | merging says *what*, not *now* | click ▸ on `demo:lancer` |
| http://localhost:3000 does not answer | the dev stack is not started, the shared MySQL or MinIO is stopped, `app_dev` was never created, or `migrate` failed | in `devops-lab/`: `docker compose up -d mysql minio` and `python bootstrap.py dev`; in `repos/`: `docker compose ps -a`, then `docker compose logs migrate` |
| A change does not show on http://localhost:3000 | the front restarts about 1 s after the save | wait a second and reload; `docker compose logs front` shows `change seen` |

> **Keep in mind — when something goes wrong**
> - ❓ **Four questions in order:** GitLab up? a job red? the site up? the right version?
> - 🔎 **Look before you act:** the job's log, http://localhost:8404, `docker ps`
> - ✅ **Remember:** a failed step leaves the old version serving; fix, then push or click again

## 7. Three rules

1. **Never a secret in git.** Passwords and keys are CI/CD variables (📍 App Lab › deploy › Settings › CI/CD › Variables).
2. **Build once.** The image tested by `image:build` is the one staging and production run. Nothing is rebuilt to ship
   or to roll back.
3. **Git says what runs where.** `staging.yml` for staging, `releases/` and `clients/<lab>/instance.yml` for production.
   To change an environment, change a file.
