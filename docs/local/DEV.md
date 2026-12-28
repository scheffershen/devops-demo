# The dev environment: a guided tour

**English** · [中文](DEV.zh.md) · Back to [the tutorial](TUTORIAL.md)

`repos/docker-compose.yml` starts the demo app **on your PC, from its source folders**: you change a file in
`repos/back` or `repos/front`, reload the page, and see the change. No commit, no pipeline, no image to build.
Its data lives on the lab's shared services, like staging's: the database `app_dev` on the shared MySQL and the
bucket `app-dev-media` in the shared MinIO, each with a user of its own that can open nothing else. It changes
nothing of GitLab, staging or the lab demo. This guide reads the file block by block, then shows the everyday work:
running the tests, adding a migration, looking at the data, stopping and resetting. You need no Docker background
beyond [the lab's engine](COMPOSE.md), Step 1.

| File or folder | What it holds |
| --- | --- |
| `repos/docker-compose.yml` | The dev stack: three services, one of them a one-shot (`migrate`), and no volume. Its first lines list the commands |
| `devops-lab/bootstrap.py` | Makes, once, the dev stack's database and bucket on the shared services: `python bootstrap.py dev` |
| `repos/back/` | The API's code, mounted into the containers `back` and `migrate` ([the back repo guide](BACK.md)) |
| `repos/front/` | The site's code, mounted into the container `front` ([the front repo guide](FRONT.md)) |
| `repos/back/Dockerfile` | The image of `back` and `migrate`, built once by the dev stack |

The file sits in `repos/`, next to the three repos but in none of them, and `repos/` is not versioned by the lab
(`.gitignore`). It stays on your PC only. Step 13 prints it whole, so you can write it again on another PC.

![The dev stack: your folders, run in containers](../diagrams/dev-01-what-runs.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you, blue: front and back, green: data
and running sites, grey: tools, red: a failure). Screenshots show the dev site, with a **📍 address** above them, the
same address in their dark banner, and numbered red boxes on what to click. Each step ends with a **cheatsheet**
box, and Step 14 gathers them on one page. Run every command in PowerShell, in `repos/`, unless the step says
otherwise.

---

## Step 1 — What the dev stack is

Staging and the labs run **images**: the code is copied into an image by a pipeline, and changing it means a commit,
a push and a few minutes. The dev stack runs the **same code straight from your folders**. The containers see your
files as they are on disk, at every moment.

| | Dev stack | Staging | Lab demo |
| --- | --- | --- | --- |
| Started by | you: `docker compose up -d` in `repos/` | `deploy:staging`, after every push on `dev` | `demo:lancer`, by hand |
| The code | your folders `repos/back`, `repos/front` | images `sha-<commit>` | images of a release file |
| A change shows | at the next reload (front: about 1 s) | after the pipeline, 2 to 3 min | after a new release |
| Address | http://localhost:3000 | https://staging.localhost | https://demo.localhost |
| Database, storage | `app_dev` and `app-dev-media`, on the shared MySQL and MinIO | `app_staging` and `app-staging-media`, on the same | `app_demo` and `app-demo-media`, on the same |
| Settings | dummy values, in the file; no root password | `.env` and CI/CD variables | Ansible, from CI/CD variables |

It is the place to **try** a change before you commit it. Staging stays the place where a change is **proved**: the
pipeline still runs the tests and builds the real image after your push.

> **Cheatsheet — step 1**
> - 💻 **Dev stack:** your folders, run in containers, on `127.0.0.1` only
> - 🚀 **Staging:** images built by the pipeline; still the proof after every push
> - ✅ **Remember:** dev is for trying, staging for proving; the dev stack changes nothing of the lab

---

## Step 2 — Start it

The dev stack keeps its data on the lab's shared MySQL and MinIO, so they must run first, with the dev database and
bucket made on them. In `devops-lab/` (the folder of the lab's own `compose.yml`, [the lab's engine](COMPOSE.md)):

```powershell
docker compose up -d mysql minio
python bootstrap.py dev
```

The first line starts the shared services if they are stopped (they usually run). The second creates the database
`app_dev`, the bucket `app-dev-media` and their users, if they are missing, and prints `ready` twice (Step 4). Both
are safe to run again: you need them on a new PC, after a reset of the dev data, or when in doubt.

Then, in `repos/`:

```powershell
docker compose up -d
```

The first time, Docker downloads `node` and builds the back's image: about a minute. Then the services start **in
order**, each one waiting for the one before (shortened):

```
 Container app-dev-migrate-1 Started
 Container app-dev-migrate-1 Exited
 Container app-dev-back-1 Started
 Container app-dev-back-1 Healthy
 Container app-dev-front-1 Started
```

![docker compose up: each service waits for the one before](../diagrams/dev-02-start-order.svg)

`migrate` says `Exited`: that is its job. It applies the database's new migrations, then stops (Step 5). Check the
stack with `docker compose ps -a` (`-a` also lists the services that have stopped):

```
SERVICE   STATE     STATUS
back      running   Up About a minute (healthy)
front     running   Up About a minute
migrate   exited    Exited (0) About a minute ago
```

`Exited (0)` is a success: 0 is the exit code of a program that went well. Then open the site. The versions say
`dev`: nothing set `APP_VERSION`, so the code's own default is used.

📍 **http://localhost:3000**

![The home page of the dev stack](../img/28-dev-home.png)

| Address | What answers |
| --- | --- |
| http://localhost:3000 | The front: the site |
| http://localhost:8000/api/v1/health?db=1&storage=1 | The back, directly: `{"status":"ok",…,"database":{"status":"ok",…},"storage":{"status":"ok"}}` |
| `127.0.0.1:3307` | The lab's shared MySQL, not the dev stack's: for a SQL client, user `app_dev`, password `dev-password`, database `app_dev` |
| `127.0.0.1:9000` | The S3 API of the lab's shared MinIO: for an S3 tool, key `app-dev`, secret `dev-secret-key`, bucket `app-dev-media` |

The dev stack itself publishes only 3000 and 8000.

The back's health answer, opened in the browser, is the quickest proof that the whole chain works:

📍 **http://localhost:8000/api/v1/health?db=1&storage=1**

![The back's health answer: database and storage ok](../img/42-dev-health.png)

1. **database**: `ok`, with 2 migrations applied: `bootstrap.py dev` made `app_dev`, `migrate` filled it, and the
   back opens it.
2. **storage**: `ok`: `bootstrap.py dev` made `app-dev-media`, and the back opens it with its key.

`?db=1&storage=1` asks the back to check both; without them, it only says it answers. A `"status":"error"` there
names what fails: run `python bootstrap.py dev` again in `devops-lab/`, and look at `docker compose logs migrate`.

> **Cheatsheet — step 2**
> - 🧰 **Before:** in `devops-lab/`, `docker compose up -d mysql minio`, then `python bootstrap.py dev`
> - ▶️ **Start:** `docker compose up -d` in `repos/`; about a minute the first time
> - 🔎 **Check:** `docker compose ps -a`: `back` and `front` `running`; `migrate` `Exited (0)`
> - 🌐 **Open:** http://localhost:3000 · the back at http://localhost:8000/api/v1/health
> - ✅ **Remember:** `migrate` stopping is normal; a non-zero exit is not (Step 5)

---

## Step 3 — The map of the file

```yaml
name: app-dev                       # the project: containers app-dev-*, network app-dev_default

x-db-url: &db-url mysql://app_dev:dev-password@mysql:3306/app_dev

services:
  migrate:   …                      # the migrations, once
  back:      …                      # the API
  front:     …                      # the site

networks:
  default:                          # the stack's own network
  db:  …                            # app-db, the shared MySQL's network (external)
  s3:  …                            # app-s3, the shared MinIO's network (external)
```

- **`name: app-dev`** gives every container the prefix `app-dev-` and the stack its own network, `app-dev_default`.
  On that network the front finds the back at `back`, exactly like on staging.
- **`x-db-url: &db-url …`** is a YAML **anchor**: a value written once, under a name. `*db-url` repeats it below, in
  `migrate` and in `back`, so the two can never disagree on the database address. Compose ignores keys that start
  with `x-`: they exist only to hold such values.
- **`networks:`** adds the two networks of the lab's shared services, `app-db` and `app-s3`, with
  `external: true`: the dev stack uses them and never creates or deletes them ([the lab's engine](COMPOSE.md),
  Step 8). On them the back finds MySQL at `mysql` and MinIO at `s3`, the same names as on staging.
- **No `volumes:`**: the stack keeps no data of its own. The database lives in the shared MySQL's volume, the files
  in the shared MinIO's, and your code stays in `repos/`.

The settings are the ones staging uses, with the same names: `DATABASE_URL`, `S3_ENDPOINT`, `S3_BUCKET`,
`S3_ACCESS_KEY`, `S3_SECRET_KEY` for the back; `API_BASE`, `APP_ENV`, `BRAND_NAME`, `PORT` for the front. Only their
values differ. The code cannot tell it runs in dev, except by `APP_ENV`, which it only shows.

> **Cheatsheet — step 3**
> - 🗺️ **Three services:** `migrate`, `back`, `front`; no volume; two external networks
> - ⚓ **`&db-url` / `*db-url`:** one value, written once, used twice
> - ✅ **Remember:** same setting names as staging; only the values change

---

## Step 4 — The database and the storage: made by `bootstrap.py`

The dev stack has no MySQL and no MinIO of its own: it uses the lab's shared ones (`applab-mysql`, `applab-minio`,
[the lab's engine](COMPOSE.md), Steps 6 and 7), like staging and the labs. What it needs there, a database and a
bucket with their users, is not made by the dev stack: `devops-lab/bootstrap.py` makes it, like Terraform does for
staging and the labs.

![Shared services, separate doors: the dev stack opens its own data only](../diagrams/dev-06-own-door.svg)

Sharing the servers does not mean sharing the data: each environment has its own database and bucket, and its own
user and key that open nothing else.

`python bootstrap.py dev` (in `devops-lab/`) runs two commands, with `docker exec`, **inside** the shared containers
([Setting up GitLab](BOOTSTRAP.md), Step 8). In MySQL, as `root`:

```sql
CREATE DATABASE IF NOT EXISTS app_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'app_dev'@'%' IDENTIFIED BY 'dev-password';
GRANT ALL ON app_dev.* TO 'app_dev'@'%';
```

| Line | Meaning |
| --- | --- |
| `CREATE DATABASE IF NOT EXISTS app_dev` | The database, only when it is missing |
| `CREATE USER IF NOT EXISTS 'app_dev'@'%'` | The user `app_dev`, password `dev-password`, allowed from any container (`%`) |
| `GRANT ALL ON app_dev.*` | The user can do everything in `app_dev`, and nothing in any other database |

In MinIO, with `mc`, its command line, logged in as root under the alias `local`:

```sh
mc mb --ignore-existing local/app-dev-media
mc admin policy create local app-dev-media /tmp/app-dev-media.json
mc admin user add local app-dev dev-secret-key
mc admin policy attach local app-dev-media --user app-dev
```

- `mc mb --ignore-existing`: create the bucket, unless it exists.
- the policy `app-dev-media`: list the bucket `app-dev-media`, and read, write and delete its files; nothing else.
- `mc admin user add`: the user `app-dev` (its access key), secret `dev-secret-key`.
- `mc admin policy attach … --user app-dev`: give the policy to the user.

It prints:

```
Dev environment (database app_dev, bucket app-dev-media)
  database app_dev and user app_dev: ready
  bucket app-dev-media and user app-dev: ready
```

**Run it again: nothing changes.** Every line says "if missing" (`IF NOT EXISTS`, `--ignore-existing`), or sets the
same value again. A command that can run any number of times with the same result is called **idempotent**. If the
shared MySQL is stopped or still starting, it prints `skipped` and says what to start.

**Why in `bootstrap.py`, and not in the dev stack?** Creating a database, a bucket or a user is an administrator's
job: it needs the shared services' root logins. `docker exec` uses the logins the containers already hold
(`MYSQL_ROOT_PASSWORD` inside `applab-mysql`, the alias `local` inside `applab-minio`), so no password passes through
the script, and the dev stack never sees one: the back and the front get only the dev user and key. That is how a
real project works: an administrator, or Terraform as for staging, creates the dev database once, and the developer
gets only its user.

**Why `dev-password` and `dev-secret-key` in clear?** They are dummy values, like the ones the back's pipeline uses
(`back/docker/ci.env`). The user opens only `app_dev`, the key only `app-dev-media`, and neither holds real data.
Never copy a value from `.env` or from GitLab into the dev stack's file.

> **Cheatsheet — step 4**
> - 🐬 **Database:** `app_dev`, user `app_dev` (`dev-password`), on the shared MySQL, made by `python bootstrap.py dev`
> - 🪣 **Bucket:** `app-dev-media`, user `app-dev` (`dev-secret-key`), a policy for that bucket only
> - 🔑 **Root logins:** used inside the shared containers only; the dev stack never sees them
> - ✅ **Remember:** `bootstrap.py dev` is idempotent: run it as often as you like

---

## Step 5 — The migrations, once

```yaml
  migrate:
    build: ./back
    image: app-dev-back
    command: ["php", "bin/migrate.php"]
    environment:
      DATABASE_URL: *db-url
    volumes:
      - ./back:/app
    networks: [db]
    restart: "no"
```

- **`build: ./back` + `image: app-dev-back`**: build `back/Dockerfile` and call the result `app-dev-back`. The service
  `back` uses the same name without `build:`, so the image is built **once** for both.
- **`command`** replaces the image's own (which starts the web server) with the migration script of
  [the back repo guide](BACK.md), Step 5. It applies the SQL files of `back/migrations/` that the database has not
  seen yet, in name order, then exits: `0` when all went well, `1` or `2` when something failed.
- **No `depends_on`**: the database `app_dev` and its user exist already (Step 4). If they do not, the script waits
  for the database about 45 seconds, then stops with `the database does not answer.` and exit code 2.
- **`networks: [db]`**: only the database's network, where it reaches `mysql:3306`.
- **`restart: "no"`**: a finished script is not restarted.

It runs at every `docker compose up -d` and says `Nothing to migrate: the database is up to date (2 applied).` when
there is nothing new. The back waits for it:

```yaml
    depends_on:
      migrate:
        condition: service_completed_successfully
```

`service_completed_successfully` means "has stopped with exit code 0". If a migration fails, `docker compose up -d`
stops with `service "migrate" didn't complete successfully: exit 1`, and `docker compose logs migrate` says which file
failed and why. On a fresh start, the back and the front do **not** start. If they were already running, they keep
running, on the old schema: fix the migration before you go on. It is the rule of staging and the labs, on a small
scale: the new code never starts on an old schema.

> **Cheatsheet — step 5**
> - 🧱 **migrate:** `php bin/migrate.php`, then exits; runs at every `up -d`
> - 🔗 **The back waits** for `migrate`: `service_completed_successfully` = exit code 0
> - ✅ **Remember:** a failed migration stops the start; read `docker compose logs migrate`

---

## Step 6 — The back: your folder over the image

```yaml
  back:
    image: app-dev-back
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      DATABASE_URL: *db-url
      S3_ENDPOINT: http://s3:9000
      S3_BUCKET: app-dev-media
      S3_ACCESS_KEY: app-dev
      S3_SECRET_KEY: dev-secret-key
    volumes:
      - ./back:/app
    ports:
      - "127.0.0.1:8000:80"
    depends_on: …                   # migrate (Step 5)
    networks: [default, db, s3]
```

![The back: your folder, mounted over the image](../diagrams/dev-03-back-mount.svg)

The image already holds a copy of the code in `/app`, made when it was built. **`./back:/app`** mounts your folder
`repos/back` at the same place: the container now sees your files, and the copy is hidden under them. This is a
**bind mount**: no copy, the same files seen from two sides.

The image still brings everything else: PHP 8.3, the `pdo_mysql` extension, the health check, and the command that
starts PHP's web server on port 80. That server reads the PHP files **at every request**, so a change in `back/src`
is live at the next request, with no restart.

**`networks: [default, db, s3]`**: the back is the only service on all three networks. On `default` the front reaches
it; on `app-db` it reaches the shared MySQL as `mysql:3306` (in `DATABASE_URL`); on `app-s3` it reaches the shared
MinIO as `http://s3:9000`. These are the addresses staging's back uses: inside a network, a service is reached on
its own port, whatever is published on your PC. `127.0.0.1:8000:80` publishes the back on your PC, for `curl` and
the browser; the front does not need it.

When does the image need building again? Only when `back/Dockerfile` changes, for example a new PHP extension:
`docker compose up -d --build`.

> **Cheatsheet — step 6**
> - 📂 **./back:/app:** your folder over the image's copy
> - ⚡ **Live:** PHP reads the files at every request; no restart
> - 🔁 **Rebuild:** only after a change of `back/Dockerfile`: `docker compose up -d --build`
> - ✅ **Remember:** inside a network, services talk on their own ports (`mysql:3306`, `s3:9000`, `back:80`)

---

## Step 7 — The front: a loop that restarts it

```yaml
  front:
    image: node:24.24.0-alpine
    init: true
    working_dir: /app
    command:
      - sh
      - -c
      - |
        snap() { find . \( -name .git -o -name node_modules \) -prune -o -name '*.js' -type f -exec stat -c '%n %Y' {} + | md5sum; }
        while :; do
          node server.js & pid=$$!
          s=$$(snap)
          while [ "$$(snap)" = "$$s" ]; do sleep 1; done
          echo "change seen, restarting the front"
          kill $$pid; wait $$pid
        done
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      API_BASE: http://back/api/v1/
      PORT: "3000"
    volumes:
      - ./front:/app
```

The front has no dependency to install, so it runs on the plain `node:24.24.0-alpine` image with your folder mounted at
`/app`. Unlike PHP, Node reads `server.js` and `lib/render.js` **once**, at start: to see a change, the front has to
restart.

Node has a flag for that, `node --watch`, which restarts on every **file event**. It does not work here: Docker
Desktop does not pass the file events of a Windows folder into a Linux container. The file changes inside the
container, but nobody is told. So the command is a small shell loop that looks for itself:

![The front restarts by itself: a loop that compares file times](../diagrams/dev-04-front-watch.svg)

| Line | Meaning |
| --- | --- |
| `snap() { … }` | A function: the name and modification time of every `.js` file (`.git` and `node_modules` skipped), turned into one short fingerprint by `md5sum` |
| `node server.js & pid=$!` | Start the front in the background and keep its process number |
| `s=$(snap)` | The fingerprint at start |
| `while [ "$(snap)" = "$s" ]; do sleep 1; done` | Every second, take the fingerprint again; leave the loop when it differs |
| `kill $pid; wait $pid` | Stop the front and wait until it is gone. The outer `while :` starts it again |
| `$$` | Again a plain `$` for the shell inside the container, not for Compose |
| `init: true` | A tiny init process in front of the loop. `docker compose stop` then stops the loop and Node at once, instead of waiting 10 s |

`docker compose logs front` shows each restart:

```
front-1  | front dev listening on 3000, API_BASE=http://back/api/v1/
front-1  | change seen, restarting the front
front-1  | front dev listening on 3000, API_BASE=http://back/api/v1/
```

`API_BASE: http://back/api/v1/` is the value staging uses: the front asks the back by its service name, on the
stack's network. The front waits for the back to be healthy before it starts.

> **Cheatsheet — step 7**
> - 🔄 **The loop:** fingerprint of the `.js` files every second → restart Node when it changes
> - 🚫 **node --watch:** no file events from a Windows folder into a container
> - 🛑 **init: true:** a quick, clean stop
> - ✅ **Remember:** a change shows about 1 s after you save; reload the page

---

## Step 8 — Everyday work

### Change some code, see it

1. Change `repos/front/lib/render.js` (a text) or `repos/back/src/app.php` (an answer), and save.
2. Reload http://localhost:3000 or the back's address. The back is live at once; the front after about a second.
3. When it works: run the tests (below), commit on `dev`, push. The pipeline proves it on staging.

What to do depends on the file you changed:

![I changed a file: what do I do to see it?](../diagrams/dev-07-after-a-change.svg)

The documents page works end to end: an upload goes through the front to the back, into the bucket `app-dev-media`
and into the table `documents` of the database `app_dev`.

📍 **http://localhost:3000/documents**

![The documents page of the dev stack](../img/29-dev-documents.png)

### Try the forms: the back's checks

Click **Edit** on a row of the documents page:

📍 **http://localhost:3000/documents/3/edit**

![The edit page of a document](../img/43-dev-edit.png)

1. **Title**: change it, up to 200 characters.
2. **New file (optional)**: leave it empty to keep the file, or choose one to replace it.
3. **Save**: the front passes the form to the back, which checks it and answers; the page comes back with a message.

Send something the back refuses, for example a file renamed from `.zip` to `.png` ([the front repo guide](FRONT.md),
Step 12, exercise 5). The back reads the real type, refuses it, and the front shows its message:

📍 **http://localhost:3000/documents?error=type_not_allowed**

![The back refused the file: the message on the documents page](../img/44-dev-error.png)

1. **The message**: only a code travels in the address (`?error=type_not_allowed`); the sentence comes from
   `front/lib/render.js`. It is the same check staging runs, from the same code: what the dev stack refuses, staging
   refuses too.

### Run the tests in the running containers

`docker compose exec <service> <command>` runs a command inside a running container, with its files and settings:

```powershell
docker compose exec back php tests/run.php
```
```powershell
docker compose exec front node --test tests/*.test.js
```

The back prints one line per check, each starting with `ok` (55 of them); the front ends with `# pass 23` and
`# fail 0`. Node 24 runs in the container, so it works even if your PC has another Node, or none.

The back's **smoke test** walks through the whole documents API against the dev database and bucket, and cleans up
after itself:

```powershell
docker compose exec back php bin/smoke.php
```

It ends with `Everything works.`

### Add a migration

1. Add `repos/back/migrations/003_<what>.sql`.
2. Run `docker compose up -d`: `migrate` runs again and applies it. Or run only the migration:
   `docker compose run --rm migrate`.
3. `docker compose logs migrate` shows what was applied.

### Look at the data

The data is on the lab's shared services, so you look at it through their containers, `applab-mysql` and
`applab-minio`, as the dev user. The rows, in the database `app_dev` (password `dev-password`):

```powershell
docker exec -it applab-mysql mysql -u app_dev -p app_dev
```

At the `mysql>` prompt, type `SELECT id, title, file_name FROM documents;`, then `exit`. The user `app_dev` sees
only its own database: `USE app_staging;` answers `Access denied`.

The files, in the bucket `app-dev-media`, with `mc`, MinIO's command line, which knows the lab's MinIO under the
name `local` inside its container:

```powershell
docker exec applab-minio mc ls --recursive local/app-dev-media
```

```
[2026-12-01 11:03:42 UTC]    82B STANDARD documents/2dc97db4f1efb6595d1145abb4d6e5ab
[2026-12-01 11:03:42 UTC]  14KiB STANDARD documents/a679bf7c3c178286e149a2c98091dd99
```

If `mc` answers that `local` is unknown, set it once, with the root login the container already holds:
`docker exec applab-minio sh -c 'mc alias set local http://127.0.0.1:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"'`.

The files have random names: the original name is in the table, as in [the back repo guide](BACK.md), Step 4.

### Read the logs

```powershell
docker compose logs -f front back
```

`-f` follows the new lines; Ctrl+C stops following, not the stack.

> **Cheatsheet — step 8**
> - ✏️ **Change:** save → reload; commit on `dev` when it works
> - 🧪 **Tests:** `docker compose exec back php tests/run.php` · `docker compose exec front node --test tests/*.test.js`
> - 🧱 **Migration:** new file in `back/migrations/` → `docker compose up -d`
> - 🔎 **Data:** `docker exec -it applab-mysql mysql -u app_dev -p app_dev` for the rows ·
>   `docker exec applab-minio mc ls --recursive local/app-dev-media` for the files
> - ✅ **Remember:** `exec` runs in the container: same Node, same PHP, same settings as the stack

---

## Step 9 — Stop, reset, rebuild

![What each command keeps](../diagrams/dev-05-lifecycle.svg)

```powershell
docker compose stop
```
```powershell
docker compose down
```
```powershell
docker exec -it applab-mysql mysql -uroot -p -e "DROP DATABASE app_dev"
docker exec applab-minio mc rm --recursive --force local/app-dev-media
python ..\bootstrap.py dev
docker compose up -d
```

- `stop` stops the containers; `docker compose up -d` (or `start`) starts them again, as they were.
- `down` removes the containers and the stack's network `app-dev_default`. The data stays where it is, on the
  shared services: the next `up -d` finds the same documents.
- **Reset** (the third block): drop the database `app_dev` as `root` (it asks for the password
  `MYSQL_ROOT_PASSWORD` of `devops-lab/.env`), then empty the bucket `app-dev-media` (`mc rm --recursive --force`
  deletes its files and keeps the bucket). `python ..\bootstrap.py dev` creates the database again (the script is
  one folder up, in `devops-lab/`), then `up -d` fills it with the tables (`migrate`) and finds an empty bucket. Use
  it when the dev data is in a state you no longer want.
- `down -v` deletes nothing more than `down`: the stack has no volume.
- `up -d --build` builds the back's image again, after a change of `back/Dockerfile`.

None of them touches your code, staging or the lab demo: the dev stack's containers start with `app-dev`, its
database is `app_dev` and its bucket `app-dev-media`. Never run `docker compose down -v` in `devops-lab/`: there it
deletes the shared volumes, and every environment's data with them.

> **Cheatsheet — step 9**
> - ⏸️ **stop:** all kept · **down:** containers gone, data kept (on the shared services)
> - 🧹 **Reset:** `DROP DATABASE app_dev` as root, `mc rm --recursive --force local/app-dev-media`, `bootstrap.py dev`, `up -d`
> - 🔁 **up -d --build:** after a change of `back/Dockerfile` only
> - ✅ **Remember:** your code is never in a volume; nothing here can lose it

---

## Step 10 — Try it yourself

Run these in PowerShell, in `repos/`, with the stack started.

1. **See the back change live.** In `repos/back/src/app.php`, find `'status' => 'ok'` in the plain health answer
   (the first one) and make it `'ok-live'`. Open http://localhost:8000/api/v1/health: it says `"status":"ok-live"`
   at once. Put it back.
2. **See the front restart.** In `repos/front/lib/render.js`, change `<h1>Documents</h1>` to
   `<h1>Documents (live)</h1>`. Run `docker compose logs front`: a `change seen` line appears. Reload
   http://localhost:3000/documents. Put it back.
3. **Upload, then find the file twice.** Upload a small text file on http://localhost:3000/documents. Find its row
   with the `mysql` command of Step 8 and its file with the `mc` command.
4. **Break a migration on purpose.** Add `repos/back/migrations/999_broken.sql` containing `THIS IS NOT SQL;`, then
   run `docker compose up -d`. It stops with `service "migrate" didn't complete successfully: exit 1`;
   `docker compose logs migrate` ends with `migration 999_broken failed: SQLSTATE[42000]: Syntax error…`, and
   `docker compose ps -a` shows `migrate` as `Exited (1)`. Delete the file and run `docker compose up -d` again: all
   is well.
5. **Reset.** Run the reset of Step 9. `bootstrap.py dev` says `ready` for the database it made again, the
   documents page is empty, and `docker compose logs migrate` shows the two migrations applied again.
6. **Knock on a neighbour's door.** Run `docker exec -it applab-mysql mysql -u app_dev -p app_staging` (password
   `dev-password`). It answers `ERROR 1044 (42000): Access denied for user 'app_dev'@'%' to database 'app_staging'`:
   the dev user opens its own database only.

---

## Step 11 — Words

| Word | Meaning | In this file |
| --- | --- | --- |
| Bind mount | A folder of your PC seen inside a container, without a copy | `./back:/app`, `./front:/app` |
| Volume | A storage place managed by Docker that survives restarts | none here: the data is in the shared `applab_mysql_data` and `applab_minio_data` |
| Health check | A command Docker runs to know a service is ready | the back's `/api/v1/health`, from its image |
| `depends_on` + `condition` | Start a service only once another is healthy, or has finished well | `service_healthy`, `service_completed_successfully` |
| Exit code | The number a program returns when it stops; 0 means success | `migrate`: `Exited (0)` |
| One-shot service | A service that does its job and stops | `migrate` |
| Idempotent | Can run any number of times with the same result | `bootstrap.py dev`: `CREATE … IF NOT EXISTS`, `mc mb --ignore-existing` |
| External network | A network made by another Compose file, joined with `external: true` | `app-db`, `app-s3` |
| YAML anchor | A value written once (`&name`) and repeated (`*name`) | `&db-url` |
| `$$` | A plain `$` passed to the container, not read by Compose | `$$!`, `$$(snap)` |
| File event | The system telling a program "this file changed" | what `node --watch` waits for |
| `exec` | Run a command in a running container | `docker compose exec back php tests/run.php` |

---

## Step 12 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `no configuration file provided: not found` | The command ran in a folder with no Compose file | `cd repos`, or add `-f repos/docker-compose.yml` |
| `docker compose ps` lists `applab-gitlab`, the runner, MinIO and MySQL | The command ran in `devops-lab/`: that is the lab's own `compose.yml` | `cd repos` first. Never `down -v` there: it deletes GitLab's data ([the lab's engine](COMPOSE.md)) |
| `port is already allocated` on 3000 or 8000 | Something else on your PC uses that port (an old `front-try` of the front guide…) | Stop it, or change the left number of the port in the file |
| `network app-db declared as external, but could not be found` | The lab's shared services were never started, or were removed | In `devops-lab/`: `docker compose up -d mysql minio` and `python bootstrap.py dev`, then `docker compose up -d` here |
| `service "migrate" didn't complete successfully: exit 2`, and its log ends with `the database does not answer.` | The database `app_dev` or its user does not exist (a new PC, a reset without `bootstrap.py dev`), or the shared MySQL is stopped | In `devops-lab/`: `docker compose up -d mysql minio`, `python bootstrap.py dev`; then `docker compose up -d` here |
| `service "migrate" didn't complete successfully: exit 1` | A migration failed | `docker compose logs migrate`, fix the SQL file, `docker compose up -d` |
| The back's health says `"storage":{"status":"error"}` | The bucket `app-dev-media` or the user `app-dev` does not exist, or MinIO is stopped | In `devops-lab/`: `docker compose up -d minio`, `python bootstrap.py dev` |
| A change of `render.js` does not show | The front restarts about 1 s after the save, and the browser shows the old page until you reload | Wait a second, reload; `docker compose logs front` shows `change seen` |
| A change of `back/Dockerfile` does not show | The image is built once | `docker compose up -d --build` |
| The documents you uploaded are gone | The dev data was reset (Step 9), or someone ran `docker compose down -v` in `devops-lab/`, which deletes the shared volumes | Expected after a reset; never `down -v` in `devops-lab/` |
| http://localhost:9001 or a MinIO console does not answer | This MinIO build has no web console | `docker exec applab-minio mc ls --recursive local/app-dev-media` |
| `npm test` fails on your PC, but not in the container | Your PC runs an older Node (20) that does not understand `tests/*.test.js` on Windows | Run the tests in the container (Step 8) |
| The dev site shows staging's data | It cannot: the dev user opens only `app_dev`, the dev key only `app-dev-media` | Check the address: http://localhost:3000, not https://staging.localhost |

---

## Step 13 — The whole file

`repos/docker-compose.yml`, as it is in the lab. It is not in any repo: copy it from here to start a dev stack on
another PC, next to clones of `back` and `front`, inside a copy of the lab: it needs the lab's shared MySQL and MinIO
running, with the dev database and bucket made by `python bootstrap.py dev`.

```yaml
# Development environment of the demo app: the front and the back run from their source folders (edit a file, see
# the change). Their data lives on the lab's shared services, like staging's and the lab demo's: the database app_dev
# on the shared MySQL (applab-mysql) and the bucket app-dev-media in the shared MinIO (applab-minio), each with its own
# user that can open nothing else. It changes nothing of GitLab, staging or the lab demo.
#
#   Before:  in devops-lab/, docker compose up -d mysql minio   (the shared services)
#            then python bootstrap.py dev                     (creates app_dev and app-dev-media; safe to run again)
#   Start:   docker compose up -d                 (in repos/)
#   Open:    http://localhost:3000                the front
#            http://localhost:8000/api/v1/health  the back, directly
#   Files:   docker exec applab-minio mc ls --recursive local/app-dev-media   (the alias local is ready in that container)
#   Logs:    docker compose logs -f front back
#   Stop:    docker compose down                  (the data stays on the shared services)
#   Reset:   drop the database app_dev, empty the bucket app-dev-media, run python bootstrap.py dev (see docs/local/DEV.md)
#
# Dummy values for the dev user and key (dev-password, dev-secret-key): this stack is local and holds no real data.
# It never sees a root password: the database, the bucket and their users are made by devops-lab/bootstrap.py.
name: app-dev

x-db-url: &db-url mysql://app_dev:dev-password@mysql:3306/app_dev

services:
  # Applies the pending migrations of back/migrations, then stops. Runs again at every `docker compose up`,
  # and does nothing when the database is up to date.
  migrate:
    build: ./back
    image: app-dev-back
    command: ["php", "bin/migrate.php"]
    environment:
      DATABASE_URL: *db-url
    volumes:
      - ./back:/app
    networks: [db]
    restart: "no"

  # The back, from back/ (the image of back/Dockerfile, with the source folder mounted over it). PHP reads the files at
  # every request: a change in back/src is live at once, no restart.
  back:
    image: app-dev-back
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      DATABASE_URL: *db-url
      S3_ENDPOINT: http://s3:9000
      S3_BUCKET: app-dev-media
      S3_ACCESS_KEY: app-dev
      S3_SECRET_KEY: dev-secret-key
    volumes:
      - ./back:/app
    ports:
      - "127.0.0.1:8000:80"
    depends_on:
      migrate:
        condition: service_completed_successfully
    networks: [default, db, s3]

  # The front, from front/ (no dependency to install). It asks the back on this stack's network, like on staging.
  # It restarts by itself about a second after a .js file changes. `node --watch` would not see the change: Docker
  # Desktop does not pass the file events of a Windows folder into the container, so this loop compares file times.
  front:
    image: node:24.24.0-alpine
    init: true
    working_dir: /app
    command:
      - sh
      - -c
      - |
        snap() { find . \( -name .git -o -name node_modules \) -prune -o -name '*.js' -type f -exec stat -c '%n %Y' {} + | md5sum; }
        while :; do
          node server.js & pid=$$!
          s=$$(snap)
          while [ "$$(snap)" = "$$s" ]; do sleep 1; done
          echo "change seen, restarting the front"
          kill $$pid; wait $$pid
        done
    environment:
      APP_ENV: dev
      BRAND_NAME: App Lab (dev)
      API_BASE: http://back/api/v1/
      PORT: "3000"
    volumes:
      - ./front:/app
    ports:
      - "127.0.0.1:3000:3000"
    depends_on:
      back:
        condition: service_healthy

networks:
  default:
  # The shared services' private networks, created by devops-lab/compose.yml.
  db:
    name: app-db
    external: true
  s3:
    name: app-s3
    external: true
```

---

## Step 14 — The dev stack on one page

**Addresses**

| What | Where |
| --- | --- |
| The site | http://localhost:3000 |
| The back, and its health | http://localhost:8000/api/v1/health?db=1&storage=1 |
| The dev database | `app_dev` on the shared MySQL, `127.0.0.1:3307`, user `app_dev` / `dev-password` |
| The dev bucket | `app-dev-media` in the shared MinIO, `127.0.0.1:9000`, key `app-dev` / `dev-secret-key` |

**Commands** (in `repos/`, unless said otherwise)

| I want to… | Command |
| --- | --- |
| Start the shared services and make the dev data (once, in `devops-lab/`) | `docker compose up -d mysql minio` · `python bootstrap.py dev` |
| Start the dev stack | `docker compose up -d` |
| See what runs | `docker compose ps -a` |
| Follow the logs | `docker compose logs -f front back` |
| Run the tests | `docker compose exec back php tests/run.php` · `docker compose exec front node --test tests/*.test.js` |
| Walk through the API | `docker compose exec back php bin/smoke.php` |
| Apply a new migration | `docker compose up -d` (or `docker compose run --rm migrate`) |
| Rebuild after a Dockerfile change | `docker compose up -d --build` |
| See the rows | `docker exec -it applab-mysql mysql -u app_dev -p app_dev` |
| See the files | `docker exec applab-minio mc ls --recursive local/app-dev-media` |
| Stop, keeping everything | `docker compose stop` |
| Remove the containers, keeping the data | `docker compose down` |
| Start from empty data | the reset of Step 9 |

**After a change** (Step 8): PHP → reload · `.js` → wait 1 s, reload · migration → `up -d` · Dockerfile →
`up -d --build` · `docker-compose.yml` → `up -d`.

> **Cheatsheet — the three rules of the dev stack**
> - 🧪 **Try here, prove on staging:** the dev stack is for you; the pipeline is the proof
> - 🚪 **Its own door:** user `app_dev`, key `app-dev`; it can never touch staging's or the lab's data
> - ✅ **Remember:** never `docker compose down -v` in `devops-lab/`; in `repos/` it deletes nothing more than `down`

---

## In a real project

A real team keeps this file **in a repo**: in the app's own repo when front and back live together, or in a small
`dev-env` repo that clones the others, so every developer starts the same stack with one command. It often adds a
mail catcher, a fake identity provider, or seed data loaded at start, and a `.env.example` for the few values each
developer may change. The ideas of this file carry over unchanged: the same setting names as staging and production,
the code mounted rather than copied, migrations run before the app starts, health checks to start things in order,
dummy secrets that never leave the PC, a database and a bucket of its own on shared services, and a quick way to
reset the data.
