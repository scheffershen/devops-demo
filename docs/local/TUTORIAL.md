# Tutorial: learn the delivery chain with the lab

**English** · [中文](TUTORIAL.zh.md) · [Cheatsheet](CHEATSHEET.md) · [GitLab, page by page](GITLAB.md) · [Reading the pipelines](GITLAB-CI.md) · [The lab's engine](COMPOSE.md) · [Setting up GitLab](BOOTSTRAP.md) · [Watching the pipelines](STATUS.md) · [The deploy repo](DEPLOY.md) · [Checking before deploying](VALIDATE.md) · [Launching a lab](PROD-CHAINE.md) · [The back repo](BACK.md) · [The front repo](FRONT.md) · [The gateway](GATEWAY.md) · [Writing the gateway's configuration](GATEWAY-RENDER.md) · [Bringing the gateway up to date](GATEWAY-APPLY.md) · [The dev environment](DEV.md) · [Scaling the lab](SCALING.md) · [The autoscaler](AUTOSCALE.md) · [Load testing](LOADTEST.md) · [A company GitLab on vSphere](../cloud/GITLAB-VSPHERE.md) · [The lab's sites on vSphere](../cloud/CLOUD.md)

This tutorial follows one change from your keyboard to production, one step per lesson. Each lesson says what to do,
what to look at, and what the same thing looks like in a real project.

The screenshots were taken on this lab on 30 November 2026. Your pipeline numbers, commit hashes and times will differ.

**How to read this tutorial**

- Each lesson starts with an **animated diagram**. Follow the dots along the arrows to trace the flow.
  Yellow: something you do. Blue: a job of the back or front
  pipeline. Purple: a job of the deploy pipeline. Green: something stored or running. Grey: the gateway, the runner,
  GitLab itself. Red: a failure.
- Above each screenshot, a **📍 path** says how to reach the page. The same path is drawn in the dark banner of the
  image, and the **numbered red boxes** show what to click, in order. A number such as `#20` or a commit hash is the
  one of the screenshot: pick your own.
- Each lesson ends with a **cheatsheet** box. All of them, with the commands, the jobs, the words and what to do when
  something breaks, are on one page: [the cheatsheet](CHEATSHEET.md).

The map of everything below:

![The whole delivery chain](../diagrams/00-whole-chain.svg)

**Before you start**

1. Start the lab from the `devops-lab` folder and wait three to five minutes:
   ```powershell
   docker compose up -d
   ```
2. Open http://localhost:8929 and log in as `root`. The password is `GITLAB_ROOT_PASSWORD` in the file `.env`.
3. Open the group **App Lab**. It holds the three repos of the chain.

📍 **App Lab**

![The group with its three projects](../img/01-group.png)

| Repo | Role | In a real project |
| --- | --- | --- |
| `back` | The API (PHP) and its database migrations | `app/back` |
| `front` | The web site (Node) | `app/front` |
| `deploy` | Deployment only: it builds nothing | `app/deploy` |

Your working copies are in `repos/back`, `repos/front` and `repos/deploy`. The first `git push` asks for a login:
user `root`, same password.

---

## Lesson 1 — A repo and its pipeline

**Idea.** A pipeline is the list of jobs GitLab runs for one commit. It is described by the file `.gitlab-ci.yml` at
the root of the repo, so the pipeline is versioned with the code it checks. To read that file line by line, see
[Reading the pipelines](GITLAB-CI.md).

![The five stages of the back and front pipelines](../diagrams/01-app-pipeline.svg)

**Look.** Open the `back` project. `.gitlab-ci.yml` and `Dockerfile` sit at the root, next to the code.

📍 **App Lab › back**

![The back repo](../img/02-back-repo.png)

Then open **Build ▸ Pipelines**. Each line is one commit; each circle is one stage.

📍 **App Lab › back › Build › Pipelines**

![List of the back's pipelines](../img/03-back-pipelines.png)

Click a pipeline number. The back has five stages that run in order: `quality` → `test` → `image` → `scan` → `staging`.
A red job stops the stages after it.

📍 **App Lab › back › Build › Pipelines › #20**

![The back's pipeline, before the scan was added](../img/04-back-pipeline.png)

This picture is older than the stage `scan`, which now stands between `image` and `staging`:
[Know what you ship](UPDATES.md).

**Do it.** Change something visible in the front and push it on `dev`:

```powershell
cd repos/front
git checkout dev
# edit lib/render.js: for example change "Front version:" to "Front build:"
git commit -am "feat: my first change"
git push
```

Open the `front` project ▸ **Build ▸ Pipelines** and watch the four jobs go green one after the other. Keep the tab
open for the next lessons.

**In a real project.** The stages follow the same idea (`quality` → `test` → `image` → `staging`); a real front
usually has more checks (translations, lint, type check, unit tests).

> **Cheatsheet — lesson 1**
> - 📍 **Go to:** App Lab › *repo* › Build › Pipelines › *#number*
> - ⌨️ **Type:** `git checkout dev` → `git commit -am "…"` → `git push`
> - ✅ **Remember:** one commit, one pipeline. A red job stops every stage after it.

---

## Lesson 2 — The image: build once, test it, push it

**Idea.** The job `image:build` turns the commit into a Docker image tagged `sha-<commit>`. That exact image is what
runs on staging and later in production; it is never rebuilt. Before pushing it, the job proves the image works.

![What image:build does before it pushes](../diagrams/02-image-build.svg)

**Look.** Open the job `image:build` of a `back` pipeline. Read the log from top to bottom: it builds the root
`Dockerfile`, starts a throwaway MySQL, runs the migrations with the new image, starts the back, calls it, and only
then pushes.

📍 **App Lab › back › Build › Jobs › image:build**

![Log of image:build: migration applied, health checked, image pushed](../img/05-back-job-image-build.png)

The line `{"status":"ok","version":"sha-097ac4b3","database":{…}}` is the image answering with its own version: the
tag of the image and the version it reports are the same thing.

Then open **Deploy ▸ Container registry** in the `back` project. There is one tag per commit that was built.

📍 **App Lab › back › Deploy › Container registry › back**

![Container registry: one tag per commit](../img/06-registry.png)

**Do it.** In the pipeline of your Lesson 1 change, open `image:build` of the front and find the `docker push` line.
Then find your new tag in the front's container registry.

**Try.** Break a check in `repos/back/tests/run.php`, push on `dev`. `test:unit` goes red, `image:build` never
starts, no image is pushed. Fix it and push again.

**In a real project.** Same job and same tag format. The registry is the one of the company's GitLab, for example
`gitlab.example.com:5050`.

> **Cheatsheet — lesson 2**
> - 📍 **Go to:** App Lab › *repo* › Build › Pipelines › *#number* › `image:build`, then App Lab › *repo* › Deploy ›
>   Container registry
> - 🔎 **Look for:** `applied …` → `{"status":"ok","version":"sha-…"}` → `docker push`
> - ✅ **Remember:** the tag `sha-<commit>` is the version. The same image runs on staging and in production, never
>   rebuilt.

---

## Lesson 3 — The bridge between repos: `staging:bump`

**Idea.** The back and the front do not deploy anything. Their last job, `staging:bump`, writes the new image tag
into the file `staging.yml` of the `deploy` repo. That commit is what starts a deployment. Git is the only place
that says what runs where.

![staging:bump writes the new tag into the deploy repo](../diagrams/03-staging-bump.svg)

**Look.** Open the `deploy` project ▸ **Code ▸ Commits**. The commits named `chore(staging): …` are written by a
bot called `pipeline-bot`, not by a person.

📍 **App Lab › deploy › Code › Commits**

![Commits of the deploy repo: the bot writes the tags](../img/07-deploy-commits.png)

Open one. The whole change is one line of `staging.yml`.

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![A bump commit: one line changed in staging.yml](../img/08-bump-commit.png)

**Do it.** After your Lesson 1 pipeline is green, refresh the commits of `deploy`: there is a new
`chore(staging): front sha-…` commit with your tag.

**Why a bot and a token.** `staging:bump` calls the GitLab API with a token (`DEPLOY_REPO_TOKEN`) that belongs to the
deploy project. The script is `scripts/staging-bump.sh` in the back and the front. It retries if the other repo
bumped at the same moment.

**In a real project.** The same pattern: each app repo writes its new tag into the deployment repo, through a bot.

> **Cheatsheet — lesson 3**
> - 📍 **Go to:** App Lab › deploy › Code › Commits
> - 🔎 **Look for:** commits `chore(staging): back|front sha-…` by `pipeline-bot`, each changing one line of
>   `staging.yml`
> - ✅ **Remember:** app repos never deploy. They write a tag into the deploy repo, and git says what runs where.

---

## Lesson 4 — Staging deploys itself

**Idea.** A commit on `main` of `deploy` starts the deploy pipeline. Its first six stages update the gateway and staging's storage,
deploy staging and test it, with nobody clicking anything.

![The deploy pipeline updates and tests staging](../diagrams/04-deploy-staging.svg)

**Look.** Open the `deploy` project ▸ **Build ▸ Pipelines** and click the latest one.

📍 **App Lab › deploy › Build › Pipelines › #49**

![The deploy pipeline: staging on the left, production on the right](../img/09-deploy-pipeline.png)

| Job | What it does |
| --- | --- |
| `validate` | Checks of the repo that touch no server: tags well formed, never `latest`, Compose files valid, each lab complete, gateway configuration accepted by HAProxy |
| `prepare` | Reads `staging.yml` and waits until both images exist in the registry |
| `gateway:apply` | Makes the gateway match the repo: host names, certificate, SSH ports ([lesson 10](#lesson-10--the-gateway-one-door-for-every-site)) |
| `storage:staging` | Makes staging's data storage match `terraform/staging`: S3 bucket, user, policy, and MySQL database, user, grant ([lesson 11](#lesson-11--files-in-s3-one-bucket-per-environment)) |
| `deploy:staging` | Pulls the images, migrates the database, restarts what changed, checks the versions |
| `e2e:staging` | Calls the deployed site like a user would: through the gateway, over HTTPS |

Open `deploy:staging`. The log is split in four titled steps; when a job fails, the last title names the step that
broke.

📍 **App Lab › deploy › Build › Jobs › deploy:staging**

![Log of deploy:staging](../img/10-deploy-staging-log.png)

The **Tests** tab of the pipeline shows the result of `e2e:staging`.

📍 **App Lab › deploy › Build › Pipelines › #49 › Tests**

![Tests tab: the smoke tests of staging](../img/11-tests-report.png)

**Operate ▸ Environments** shows what was deployed last on each environment, and by whom.

📍 **App Lab › deploy › Operate › Environments**

![Environments: staging and prod-demo](../img/12-environments.png)

**Do it.** Once the deploy pipeline of your change is green, open https://staging.localhost. It shows your new
front version. Open https://demo.localhost too: production did not move. The first time, the browser warns about the
certificate: choose **Advanced ▸ Continue** (lesson 10 explains why, and how to remove the warning).

📍 **https://staging.localhost**

![The staging site](../img/21-staging-site.png)

**Good to know.**

- A red `e2e:staging` does not roll staging back: the deployment is already done, you read the report.
- Two pushes close together give two deploy pipelines, and the second can replace the pair before the first one
  ran its checks. The first `e2e:staging` then ends with an orange warning ("passed with warnings"), not a
  failure: its pair is no longer on staging, so there is nothing to judge. Read the checks of the newer pipeline.
- Staging's database is `app_staging` on the lab's shared MySQL. The back reaches it as `mysql:3306` on the private
  network `app-db`, with a user that can open that database only.

**In a real project.** Same four jobs. Staging is a real server with its own address, for example
`https://staging.example.com`, and the e2e job runs a full browser test suite (Playwright, for example).

> **Cheatsheet — lesson 4**
> - 📍 **Go to:** App Lab › deploy › Build › Pipelines › *#number* (jobs and the Tests tab), and App Lab › deploy ›
>   Operate › Environments
> - 🌐 **Check:** https://staging.localhost changed, https://demo.localhost did not
> - ✅ **Remember:** a red `e2e:staging` does not roll back, read the report. An orange "passed with warnings" means
>   a newer pipeline took over.

---

## Lesson 5 — Production waits for a person

**Idea.** Production never changes because of a commit. A person first says in git *what* a lab must run, then
clicks one button to say *now*.

![Production changes only through a release and a click](../diagrams/05-release.svg)

**What decides the version.** Two files in `deploy`:

- `releases/1.0.0.yml` pins a front + back pair that was validated on staging. A release never changes once written.
- `clients/demo/instance.yml` has the line `release: 1.0.0`. That line is what the lab runs.

**Look.** In a deploy pipeline on `main`, the column `prod` holds the job `demo:lancer` with a ▸ button. The
column `prod:demo` holds the three jobs that will run after the click.

📍 **App Lab › deploy › Build › Pipelines › #32**

![The manual button demo:lancer](../img/13-pipeline-manual-button.png)

Click the job name (not the ▸) to open it. Under **Variables** you can pass options for this one launch.
`PLAN_SEULEMENT=1` means: show what Terraform would do, apply nothing.

📍 **App Lab › deploy › Build › Jobs › demo:lancer**

![Running demo:lancer with PLAN_SEULEMENT=1](../img/14-lancer-run-with-variables.png)

**Do it: ship your change to production.**

1. Get the tags staging runs now:
   ```powershell
   cd repos/deploy
   git checkout main
   git pull
   Get-Content staging.yml
   ```
2. Create `releases/1.2.0.yml` with those two tags (copy the format of `releases/1.0.0.yml`), and set
   `release: 1.2.0` in `clients/demo/instance.yml`.
3. Send it through a merge request, as in a real project:
   ```powershell
   git checkout -b release-1.2.0
   git add -A
   git commit -m "release: 1.2.0 for the demo lab"
   git push -u origin release-1.2.0
   ```
   GitLab prints a link to create the merge request. Open it, wait for the `validate` job, then merge.
4. In the pipeline that starts on `main`, first run `demo:lancer` with `PLAN_SEULEMENT=1` and read the log of
   `demo:infra`. Then start a new pipeline (**Build ▸ Pipelines ▸ New pipeline**) and click ▸ on `demo:lancer`
   for real.
5. Open https://demo.localhost: the lab now shows the new versions.

**Roll back.** Set `release: 1.0.0` again, merge, click ▸. Nothing is rebuilt: the old images are still in the
registry.

**In a real project.** Same files and same button, one per client lab: `<lab>:lancer` (for example `acme:lancer`).

> **Cheatsheet — lesson 5**
> - 📍 **Go to:** App Lab › deploy › Build › Pipelines › *#number* › ▸ of `demo:lancer` (column `prod`)
> - 📝 **Write:** `releases/x.y.z.yml` and `release: x.y.z` in `clients/demo/instance.yml`, through a merge request
> - 🧪 **Safe first:** `PLAN_SEULEMENT=1` (click the job's name › Variables)
> - ↩️ **Roll back:** set the previous release again, merge, click ▸

---

## Lesson 6 — Infrastructure as code: Terraform

**Idea.** The lab's server, its storage bucket and its database are not created by hand. They are described in
`terraform/instances/labo/main.tf`, and Terraform makes reality match the description. It first shows a **plan**,
then **applies** it.

![Terraform: plan, check, apply, remember](../diagrams/06-terraform.svg)

**Look.** Open a job `demo:infra` whose plan had something to add. The plan lists what will be added; the apply
creates it.

📍 **App Lab › deploy › Build › Jobs › demo:infra**

![Log of demo:infra: plan, then apply](../img/15-infra-log.png)

`Plan: 3 to add, 0 to change, 0 to destroy` is the line to read before anything else. The script then repeats it in
plain words, and refuses to apply a plan that destroys something unless you launched with `PROD_REPLACE_VM=1`.

In this run the lab already existed and received its database: the 3 things are the database, its user and the
user's rights. A lab created from nothing has **9**: the image and the server, the bucket with its user, its policy
and the link between them, and those 3. Most runs have nothing to add and say `No changes`.

Terraform remembers what it created in a **state**. Here the state is stored in GitLab: **Operate ▸ Terraform
states**.

📍 **App Lab › deploy › Operate › Terraform states**

![Terraform state of the demo lab, stored in GitLab](../img/18-terraform-states.png)

**Do it.** Without changing anything, start a new pipeline on `main`, click ▸ on `demo:lancer` there, and open
`demo:infra`: it says `No changes. Your infrastructure matches the configuration.` Running it twice is safe.

**Try.** Build the server's template under a new name:
`docker build -t applab/vm-template:24.04-r2 --label rev=2 images/vm-template`. Set `vm_template` to that name in
`clients/demo/instance.yml`, merge, click ▸. The plan wants to replace the server (`2 to add, 2 to destroy`), so
`demo:infra` stops red. To accept it, start a new pipeline and run `demo:lancer` there with `PROD_REPLACE_VM=1`:
a click in the same pipeline does not restart a job that has failed.

**In a real project.** Terraform creates a real VM on a hypervisor such as VMware vSphere, and a bucket and a DNS
record at a cloud provider. Here it creates a container that behaves like a server, a bucket in MinIO and a database in the shared MySQL. The plan / apply / state logic is the same.

> **Cheatsheet — lesson 6**
> - 📍 **Go to:** the job `demo:infra`, then App Lab › deploy › Operate › Terraform states
> - 🔎 **Read first:** `Plan: x to add, y to change, z to destroy`
> - 🛑 **A plan that destroys** stops the job. `PROD_REPLACE_VM=1`, in a new pipeline, only if you mean it.
> - ✅ **Remember:** a second run says `No changes.`

---

## Lesson 7 — Configuration as code: Ansible

**Idea.** Terraform creates the empty server. Ansible then logs in by SSH and configures it, from a list of tasks
called a playbook. Each task describes a result ("this package is installed"), so a second run changes nothing.

![After the click: create, prepare, deploy](../diagrams/07-ansible.svg)

**Look.** `demo:socle` prepares the server (`ansible/socle.yml`). Each task ends with `ok` (already right) or
`changed` (Ansible fixed it). The last line, `PLAY RECAP`, sums it up.

📍 **App Lab › deploy › Build › Jobs › demo:socle**

![Log of demo:socle: the server is prepared](../img/16-socle-log.png)

`demo:deployer` puts the release on the server (`ansible/deployer.yml`): settings, images, backup, migrations,
start, checks. The start runs as many copies of the front and of the back as `replicas` in
`clients/demo/instance.yml` says: two for the lab `demo`.

📍 **App Lab › deploy › Build › Jobs › demo:deployer**

![Log of demo:deployer: backup, migration, start, checks](../img/17-deployer-log.png)

Read the order of the tasks: the database is backed up **before** the migration, and the site is restarted only
after the migration succeeded. Until then the previous version keeps serving. (In this run no migration was
pending, so the backup and the migration say `skipping`.)

📍 **https://demo.localhost**

![The production site of the demo lab](../img/22-prod-site.png)

**Do it.** Log in to the server and look at what Ansible left there:

```powershell
ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1
```
```bash
cat /etc/motd
sudo ls -la /opt/app /opt/app/backups
```

Port `2222` belongs to the gateway, which forwards it to the server (lesson 10). If ssh says the host key changed,
the server was replaced since your last login: forget the old key with `ssh-keygen -R "[127.0.0.1]:2222"`.

If Windows answers `bad permissions` for the key, the key file is readable by other accounts of the PC. Make it
yours only, then try again: `icacls secrets\lab_ssh_key /inheritance:r /grant:r "$($env:USERNAME):F"`.

**Try.** Run `demo:lancer` twice and compare the `PLAY RECAP` of `demo:socle`: the second run shows `changed=0`.

**In a real project.** Same three jobs after the click: `<lab>:infra` → `<lab>:socle` → `<lab>:deployer`. A real
socle also sets up the firewall, log rotation, backups and monitoring.

> **Cheatsheet — lesson 7**
> - 📍 **Go to:** the jobs `demo:socle` and `demo:deployer`
> - 🔎 **Look for:** `ok` or `changed` on each task, `PLAY RECAP` at the end, and in the deployer the backup before
>   the migration
> - ⌨️ **Type:** `ssh -i secrets/lab_ssh_key -p 2222 deploy@127.0.0.1`
> - ✅ **Remember:** a second run shows `changed=0`

---

## Lesson 8 — Secrets and runners

**Idea.** Passwords and keys are never in a repo. They are CI/CD variables stored in GitLab, given to jobs when
they run. And jobs do not run "in GitLab": they run on a machine called a runner.

![Secrets come from GitLab, jobs run on a runner](../diagrams/08-secrets-runners.svg)

**Look.** `deploy` project ▸ **Settings ▸ CI/CD ▸ Variables**.

📍 **App Lab › deploy › Settings › CI/CD › Variables**

![CI/CD variables of the deploy project](../img/19-variables.png)

| Label | Meaning |
| --- | --- |
| **Masked** | The value is replaced by `[MASKED]` if it ever appears in a job log |
| **Protected** | Only pipelines of protected branches (here `main`) receive it; a feature branch cannot read it |
| **File** | The job receives a path to a file holding the value (used for the SSH key) |

Each environment has its own database password: `STAGING_DB_PASSWORD` for staging, `PROD_DEMO_DB_PASSWORD` for the
demo lab. `MYSQL_ROOT_PASSWORD` is the shared MySQL's root password: only Terraform uses it, to create each
environment's database and user.

**Admin ▸ CI/CD ▸ Runners** shows the machine that executes the jobs. A job picks a runner by tag
(`tags: [back-runner]` in `.gitlab-ci.yml`).

📍 **Admin › CI/CD › Runners**

![The lab's runner and its four tags](../img/20-runner.png)

**In a real project.** Usually several runners on several machines: one per app repo (`back-runner`,
`front-runner`), one on the staging server (`staging-runner`) and a protected one for production (`deploy-runner`),
the only one allowed to touch it. The lab has one runner that carries the four tags.

> **Cheatsheet — lesson 8**
> - 📍 **Go to:** App Lab › deploy › Settings › CI/CD › Variables, and Admin › CI/CD › Runners
> - 🔐 **Labels:** Masked = hidden in logs · Protected = `main` only · File = the job gets a path
> - ✅ **Remember:** never a secret in git. A job picks its runner by `tags:`.

---

## Lesson 9 — A database change, end to end

**Idea.** A schema change is code too. It is a new SQL file in `repos/back/migrations/`, applied by the pipeline in
every environment, in the same order, exactly once.

![One migration file, applied once in every environment](../diagrams/09-migration.svg)

**One server, one database and one user per environment.** The lab has one MySQL server, `applab-mysql`, like a
managed database service. Each environment has its own database on it (`app_dev`, `app_staging`, `app_demo`) and a
user of the same name that can open that database only: staging's back can never read the lab's rows. The backs
reach it as `mysql:3306` on the private network `app-db`. The backup that `demo:deployer` takes before a migration
is a `mysqldump` run in a throwaway MySQL client container on that network, with the lab's own user and its
password in the environment (never on a command line); the file lands in `/opt/app/backups/` on the lab's server.

**Do it.**

1. Create `repos/back/migrations/003_add_visit_source.sql`:
   ```sql
   ALTER TABLE visits ADD COLUMN source VARCHAR(50) NULL;
   ```
2. Commit on `dev` and push.
3. Follow the migration through the chain:

| Where | What to look for |
| --- | --- |
| `image:build` of the back | `applied 001_create_visits`, `applied 002_create_documents`, then `applied 003_add_visit_source`, on the job's throwaway database |
| `deploy:staging` of the deploy repo | Step `2/4 migrations`: only `applied 003_add_visit_source` |
| `demo:deployer`, after a new release and the click | `Back up the database before migrating`, then `applied 003_add_visit_source` |

4. Check the result in staging's database:
   ```powershell
   docker exec -it applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "DESCRIBE visits; SELECT * FROM schema_migrations"'
   ```

**Try.** Push a migration with a SQL error. `image:build` goes red, no image is pushed, and staging never sees it.

**Rules to remember.** Never edit a migration that was merged: add a new file. A migration must work while the old
version of the code is still running, because the old version serves the site during the migration.

**In a real project.** The framework's migration tool does this job (Doctrine migrations with Symfony, for example),
and the backup taken before a migration is often called `pre-migrate`.

> **Cheatsheet — lesson 9**
> - 📝 **Write:** a new file `repos/back/migrations/00N_….sql`, commit on `dev`, push
> - 🔎 **Look for:** `image:build` applies them all, `deploy:staging` only the new one, `demo:deployer` backs up then
>   applies the new one
> - ✅ **Remember:** never edit a merged migration. It must work while the old code still runs.

---

## Lesson 10 — The gateway: one door for every site

**Idea.** Servers are not reached directly. In front of them stands one machine that receives every request and
decides where it goes: a firewall or a reverse proxy. In the lab it is the container `app-gateway`, which runs
HAProxy. Staging, the lab's site and the lab's server publish no port of their own. To read its configuration line
by line, see [The gateway: a guided tour](GATEWAY.md).

![The gateway: one door for every site and server](../diagrams/10-gateway.svg)

| You ask | The gateway |
| --- | --- |
| `https://staging.localhost` | Ends HTTPS and passes the request to the staging front |
| `https://demo.localhost` | Does the same for the lab `demo`, sharing the requests between the copies of its front |
| The same names over `http://` | Redirects to HTTPS |
| Any other name | Answers 404 |
| Port `2222` | Forwards SSH to the lab's server, without being able to read it |

**Look.** The gateway's configuration is code, like the rest. `scripts/gateway-render.sh` writes it from two
things: the variable `STAGING_HOST` of `.gitlab-ci.yml`, and the lines `host` and `ssh_port` of each
`clients/<lab>/instance.yml`. The job `gateway:apply` applies it in five titled steps.

📍 **App Lab › deploy › Build › Jobs › gateway:apply**

![Log of gateway:apply: nothing to change](../img/23-gateway-log.png)

Read `certificate: kept`, `configuration: unchanged` and `Nothing changed.`: like Terraform and Ansible, the job
describes a result, so a second run changes nothing. When something did change, HAProxy first checks the new file,
and a file it refuses never replaces the current one.

Open http://localhost:8404, the gateway's status page. Each block is a route. A green line is a copy
of the site that answers; a brown line (`MAINT`) is an empty place, kept for one more copy.

📍 **http://localhost:8404**

![Status page of the gateway](../img/24-gateway-status.png)

**Why the browser warns you.** HTTPS needs a certificate, and a certificate is trusted only when a known authority
signed it. The lab has its own authority, created for this lab only: its certificate is `secrets/gateway_ca.crt`,
and the pipeline holds its key in a protected CI/CD variable to sign the gateway's certificate. Your browser does
not know that authority. To make it trusted by Chrome and Edge for your Windows account:

```powershell
certutil -addstore -user Root secrets\gateway_ca.crt
```

To undo it: `certutil -delstore -user Root "App Lab local CA"`.

**Do it.**

1. Keep the status page open and stop the staging front: `docker stop app-staging-front-1`. Within seconds the line
   `staging` turns red and https://staging.localhost answers 503. https://demo.localhost still works: one site
   down does not take the other with it. Start it again: `docker start app-staging-front-1`.
2. Read what the gateway saw: `docker logs --tail 20 app-gateway`. Each request is one line, with the route taken
   and the status answered.
3. Ask for a name the gateway does not know: open https://localhost. It answers
   `No site is published under this name.`

**Try.** Change `ssh_port` to `2223` in `clients/demo/instance.yml` and merge. `gateway:apply` replaces the gateway
container, because the ports a container publishes are fixed when it is created. The server is not touched:
`ssh -p 2223` reaches the same machine. Put `2222` back afterwards.

**Good to know.**

- The sites behind the gateway speak plain HTTP, on a private network (`app-edge`). HTTPS ends at the gateway,
  which is the only place that holds the certificate and its key.
- For SSH the gateway only carries the bytes. The login still happens between your key and the server.
- A site's front can run as several copies. Each site is a line `server-template front 8 …`: up to eight slots,
  filled with every copy Docker's DNS knows, and the requests go to each in turn. The lab `demo` runs two copies, so
  the status page shows `front1` and `front2` up and the empty slots as `MAINT (resolution)`. More in
  [Scaling the lab](SCALING.md).
- Names ending in `.localhost` always lead to your own PC in a browser, so the lab needs no DNS.

**In a real project.** The door is a firewall in front of the servers, often with HAProxy on it (pfSense, for
example). The names are real DNS records, the certificates come from a public authority and are renewed
automatically, and the firewall's rules are frequently still changed by hand in its web interface: applying them
from a pipeline, as here, is the less common and the safer way.

> **Cheatsheet — lesson 10**
> - 🌐 **Open:** http://localhost:8404 (status page), and `docker logs --tail 20 app-gateway`
> - 🔎 **Look for:** in `gateway:apply`, `certificate: kept`, `configuration: unchanged`, `Nothing changed.`
> - 🔐 **Trust HTTPS once:** `certutil -addstore -user Root secrets\gateway_ca.crt`
> - ✅ **Remember:** one door. The sites and the server publish no port of their own.

---

## Lesson 11 — Files in S3: one bucket per environment

**Idea.** A file is not stored in the database. The database keeps a row about it (title, name, type, size, and the
key of the object), and the file goes to an **object storage**, S3. Each environment has its own bucket and its own
key, and the key opens that bucket only: staging can never read, or delete, a lab's files.

![Uploading a document: file in S3, row in MySQL](../diagrams/11-upload.svg)

**Look.** Open https://staging.localhost and follow **Documents**. Upload a file with a title: it appears in the
list, and you can download it, edit it (title, or a new file) and delete it.

📍 **https://staging.localhost/documents**

![The documents page: the upload form and the list](../img/25-documents.png)

📍 **https://staging.localhost/documents/2/edit**

![Editing a document: a new title, and optionally a new file](../img/26-document-edit.png)

What happens when you click **Upload** is the diagram at the top of this lesson. The bucket is MinIO, reached as
`s3:9000` on the private network `app-s3`; the shared MySQL is reached as `mysql:3306` on another one, `app-db`.

The order matters. The file goes first: a row never points to a file that is not there. If the row cannot be
written, the back removes the file again. A new file is written under a new key before the old one is removed, so
a failure in the middle leaves the document readable.

**Where it is built.** One Terraform module, `terraform/modules/storage`, describes the storage of one environment:
a bucket, a user, and a policy that allows that user `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject` and
`s3:ListBucket` on that bucket and nothing else. Two places use it:

| Environment | Job | Terraform root | State in GitLab |
| --- | --- | --- | --- |
| Staging | `storage:staging`, in every pipeline of `main` | `terraform/staging` | `staging` |
| Lab `demo` | `demo:infra`, after the click | `terraform/instances/labo` | `demo` |

The bucket of the lab existed before the module. A `moved` block in `terraform/instances/labo/main.tf` tells Terraform
it is the same bucket at a new address, so the plan said `has moved` and `3 to add, 0 to destroy`, not "destroy the
bucket and create another one".

The same jobs also create the environment's database, with a second module, `terraform/modules/database`: a MySQL
database, a user, and a grant on that database only.

**The key.** Its secret is a CI/CD variable of the deploy project (`STAGING_S3_SECRET`, `PROD_DEMO_S3_SECRET`).
Terraform gives it to the user; `deploy:staging` and `demo:deployer` give it to the back as `S3_SECRET_KEY`. The back
signs every request with it (AWS Signature V4, written by hand in `repos/back/src/S3Client.php`: about forty lines,
no SDK).

**Do it.**

1. Upload a file on https://staging.localhost/documents.
2. List the bucket: `docker exec applab-minio mc ls --recursive local/app-staging-media` (this MinIO build has no
   web console; `mc` is its command line, inside the container). The file is under `documents/`, with a random
   name: the original name is in the database.
3. Look at the row: `docker exec applab-mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" app_staging -e "SELECT * FROM documents"'`.
4. Open the log of `storage:staging`. Its last step proves the isolation with the key itself:
   `app-staging -> app-staging-media : 200 (allowed)` and `app-staging -> app-demo-media : 403 (refused)`, then the
   same for the database: `app_staging -> database app_staging : allowed` and
   `app_staging -> database app_demo : refused`.

   📍 **App Lab › deploy › Build › Jobs › storage:staging**

   ![Log of storage:staging: nothing to change, then the isolation proof](../img/27-storage-log.png)

**Try.** Delete the object with `docker exec applab-minio mc rm local/app-staging-media/documents/<name>` and click
**Download**: the site says the file is no longer in the storage. Upload a `.php` file renamed `.txt`: it is refused, because the type is read from the content.

**Good to know.**

- `image:build` of the back starts a throwaway MinIO next to the image, and `bin/smoke.php` walks through the whole
  API before the image is pushed. `e2e:staging` does it again on staging, through the gateway, and checks that the
  object really is in staging's bucket, then gone after the delete.
- A download is always an attachment with `X-Content-Type-Options: nosniff`: an uploaded file can never run as a
  page of the site.
- The lab has no virus scan, no quota per user and no login: anyone who reaches the site can upload.

**In a real project.** The buckets are at a cloud provider (S3, or an S3-compatible service), each environment has its
own access key, and the key is rotated. The back uses the provider's SDK instead of a hand-written client, often
lets the browser upload straight to the bucket with a short-lived signed URL, and keeps backups or versioning of
the bucket.

> **Cheatsheet — lesson 11**
> - 🌐 **Open:** https://staging.localhost/documents, then list the bucket with
>   `docker exec applab-minio mc ls --recursive local/app-staging-media`
> - 🔎 **Look for:** in `storage:staging`, `200 (allowed)` on its own bucket and `403 (refused)` on the lab's
> - ✅ **Remember:** the file goes to the bucket first, then the row to MySQL. One key per environment.

---

## The whole chain on one page

![The whole delivery chain](../diagrams/00-whole-chain.svg)

Everything to keep at hand while you practise (addresses, where each page is, commands, jobs, words, what to do
when something breaks) is in [the cheatsheet](CHEATSHEET.md).

## From the lab to a real project

| In the lab | In a real project |
| --- | --- |
| http://localhost:8929 | The company's GitLab, for example `gitlab.example.com` |
| `localhost:5050` | Its container registry, for example `gitlab.example.com:5050` |
| Staging on https://staging.localhost | A staging server, for example `https://staging.example.com` |
| Lab `demo` on https://demo.localhost | One server per client lab, for example `https://acme.example.com` |
| The container `app-gateway`, set by `gateway:apply` | A firewall with a reverse proxy in front of the servers |
| A certificate authority made for the lab | A public certificate authority |
| `demo:lancer` | `<lab>:lancer`, one button per lab |
| Container made by the Docker provider | VM made by the hypervisor's provider (VMware vSphere, for example) |
| MinIO bucket and user per environment | A bucket and an access key per environment at a cloud provider |
| One shared MySQL, one database and one user per environment | A managed database service, or a database server per environment |
| `autoscale.py` adds and removes copies of a lab | An orchestrator (Kubernetes, a cloud provider's autoscaling) |
| `bin/migrate.php` | The framework's migration tool |
| One runner with four tags | Several runners on separate machines |

More things to try are in the exercises of [the lab's README](../../README.md).
