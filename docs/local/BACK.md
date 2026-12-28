# The back repo: a guided tour

**English** · [中文](BACK.zh.md) · Back to [the tutorial](TUTORIAL.md)

`repos/back` (project `app-lab/back`) is the lab's **API**: a small program that answers HTTP requests with JSON. It
owns the data: the rows in MySQL and the files in the S3 bucket. It is written in **PHP 8.3**, with no framework and
no package to install: 16 files, about 1,300 lines. This guide is a map of the repo: what each file does, how a
request travels through the code, how the data stays consistent, how it is tested, and how a change reaches staging.
You need no PHP background.

| File or folder | What it holds |
| --- | --- |
| `public/index.php` | The entry point: turns an HTTP request into a call to `handle()`, and its answer into HTTP |
| `src/app.php` | The whole API: routes, checks, decisions |
| `src/Store.php`, `src/db.php` | Everything said to MySQL, and how to connect |
| `src/S3Client.php` | Everything said to the S3 bucket |
| `migrations/` | The database schema, one SQL file per change |
| `bin/migrate.php` | Applies the pending migrations |
| `bin/smoke.php` | Walks through the documents API of a running back |
| `tests/run.php` | The unit tests |
| `Dockerfile`, `docker/ci.env` | The image, and the dummy values of its test in the pipeline |
| `.gitlab-ci.yml`, `scripts/staging-bump.sh` | The pipeline ([the pipeline guide](GITLAB-CI.md), Step 4) and its bridge to the deploy repo |
| `README.md`, `README-zh.md` | A one-page summary: routes, settings, migrations, checks |

![The path of one request through the back](../diagrams/back-01-request.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (blue: back/front, grey: the entry point,
purple: the decisions, green: data, red: a failure). Screenshots show what the back's work looks like in GitLab and
on the site, with a **📍 path** above them, the same path in their dark banner, and numbered red boxes on what to
click. Each step ends with a **cheatsheet** box; Steps 12 and 13 gather everything. You can run every command
without installing PHP: a container does it.

---

## Step 1 — What the back does

The browser never talks to the back. It talks to the front, and the front asks the back, on the private network of
the stack, at `http://back/api/v1/`. The back's answers are **JSON**, except a download, which is the file itself.

| Route | What it answers |
| --- | --- |
| `GET /api/v1/health` | `{"status":"ok","version":"sha-…"}`: the process answers |
| `GET /api/v1/health?db=1&storage=1` | The same, plus whether it reaches its database and its bucket. `503` if not |
| `GET /api/v1/hello` | A message, the environment, the brand, the version, the state of the database |
| `POST /api/v1/visits` | Records one visit, returns the count |
| `GET /api/v1/documents` | The list of documents, newest first |
| `POST /api/v1/documents` | Creates one: a title and a file (a form, `multipart/form-data`) |
| `GET /api/v1/documents/<id>` | One document |
| `POST` or `PUT /api/v1/documents/<id>` | Changes its title, its file, or both |
| `DELETE /api/v1/documents/<id>` | Deletes it, file included |
| `GET /api/v1/documents/<id>/file` | Downloads its file |

An error always has the same shape: `{"status":"error","code":"title_required","message":"The title is required"}`.
The `code` is stable and meant for programs; the front turns it into a sentence. The `message` is for people.

What a visitor sees is the front's page; every action on it (upload, list, download, rename, delete) is one call to
the routes above.

📍 **https://staging.localhost/documents**

![The documents page of staging: each action is a call to the back](../img/25-documents.png)

> **Cheatsheet — step 1**
> - 🔌 **Who calls it:** the front, at `http://back/api/v1/`; never the browser
> - 📦 **Answers:** JSON, or the file for a download
> - ⚠️ **Errors:** `{status, code, message}`; programs read `code`
> - ✅ **Remember:** `/health?db=1&storage=1` says whether the back reaches its data

---

## Step 2 — The map

```
repos/back/
├── public/index.php            entry point: HTTP in, HTTP out
├── src/
│   ├── app.php                 the API: handle() and the documents functions
│   ├── Store.php               every SQL query
│   ├── db.php                  opens the MySQL connection from DATABASE_URL
│   └── S3Client.php            a small S3 client, written by hand
├── migrations/
│   ├── 001_create_visits.sql
│   └── 002_create_documents.sql
├── bin/
│   ├── migrate.php             applies the pending migrations
│   └── smoke.php               walks through the documents API of a running back
├── tests/run.php               the unit tests (no database, no storage)
├── docker/ci.env               dummy values for the test of image:build
├── scripts/staging-bump.sh     writes the new tag in the deploy repo
├── Dockerfile
├── .gitlab-ci.yml
├── .gitattributes              LF line endings
└── README.md, README-zh.md
```

The code is split by **what it talks to**: `index.php` talks HTTP, `app.php` decides, `Store.php` talks to MySQL,
`S3Client.php` talks to the bucket. That split is what makes the unit tests possible (Step 7).

> **Cheatsheet — step 2**
> - 🧭 **src/:** the application · **bin/:** commands for the deployment · **tests/:** the tests
> - ✅ **Remember:** one file per thing it talks to: HTTP, MySQL, S3

---

## Step 3 — One request, from start to end: `public/index.php`

`php -S` (PHP's built-in web server, started by the Dockerfile) sends every request to `public/index.php`. The file
does four things:

```php
$env = getenv();
$connect = ($env['DATABASE_URL'] ?? '') !== '' ? static fn (): Store => new Store(db_connect($env)) : null;
$s3 = S3Client::fromEnv($env);
$storage = $s3 !== null ? static fn (): S3Client => $s3 : null;
```

1. **Read the environment.** `getenv()` returns the environment variables: `DATABASE_URL`, `S3_*`, `APP_ENV`,
   `APP_VERSION`… This is how one image serves staging and every lab: nothing about an environment is in the code.
2. **Prepare the connections, without opening them.** `static fn (): Store => …` is a small **function kept for
   later**: the database is reached only by the routes that need it. `/health` never waits for MySQL. If
   `DATABASE_URL` is empty, `$connect` is `null`, and the API says `not_configured` instead of failing.
3. **Read the request.** Form fields come from `$_POST`, a JSON body is decoded, and the uploaded file comes from
   `$_FILES['file']`. One special case, `too_large`: when a body is bigger than PHP's `post_max_size`, PHP drops it
   **entirely**, and the API would only see a missing title. The script spots that case so the answer can be "file
   too large".
4. **Call `handle()` and send its answer.** JSON in general. For a download, the headers make it **always a
   download** (`Content-Disposition: attachment`) and stop the browser from guessing the type
   (`X-Content-Type-Options: nosniff`): an uploaded file must never run as a page of the site.

> **Cheatsheet — step 3**
> - 🌍 **Environment in, code unchanged:** `getenv()` → one image for every environment
> - 💤 **Connections kept for later:** a route opens the database only if it needs it
> - 📏 **too_large:** PHP drops an oversized body whole; the script detects it
> - ✅ **Remember:** a download is always `attachment` + `nosniff`

---

## Step 4 — The API: `src/app.php`

```php
function handle(string $method, string $path, array $query, array $env, ?callable $connect = null,
                ?callable $storage = null, array $request = []): array
```

`handle()` receives everything it needs as **parameters** and returns `[HTTP status, body]`. It reads no global,
opens no socket by itself. That is why the tests can call it directly, with fakes (Step 7).

It compares the path with each route in turn; `/api/v1/documents…` goes to `handle_documents()`, which picks one of
six actions with a `match` (list, create, read, update, delete, download), then runs it.

### The checks, before anything is stored

| Check | Rule | Error code |
| --- | --- | --- |
| Title | Required on create, 1 to 200 characters after trimming | `title_required`, `title_too_long`, `title_invalid` (damaged text) |
| File present | Required on create, optional on update | `file_required` |
| Size | 1 byte to 5 MB (`MAX_FILE_BYTES`) | `file_empty`, `file_too_large` |
| Type | PNG, JPEG, GIF, PDF or plain text (`ALLOWED_TYPES`), **read from the file's content** with `finfo` | `type_not_allowed` |
| Name | Path and control characters removed, 255 characters at most | (cleaned, never refused) |

The type is never taken from the file name or from what the browser claims: a `.png` that is really a script is
refused.

![The checks of an upload, before anything is stored](../diagrams/back-04-checks.svg)

### The order of operations

![Uploading a document: the file first, then the row](../diagrams/back-02-upload-order.svg)

A document lives in two places: its row in MySQL and its file in the bucket. They cannot be changed in one single
step, so the code chooses an order where a failure always leaves something **readable**:

- **Create:** the file first, under a new random key (`documents/` + 32 hexadecimal characters), then the row. If
  the row fails, the file is deleted again: a row never points to a missing file.
- **Replace the file:** the new file under a **new** key, then the row is switched to it, then the old file is
  deleted. Until the switch, the document still has its old file.
- **Delete:** the file first, then the row. If the bucket refuses, the row stays and the user can try again.

![Replacing and deleting: an order that always leaves something readable](../diagrams/back-05-replace-delete.svg)

### What the API never shows

- `public_document()` builds what the API returns for a document: id, title, name, type, size, dates. The
  **storage key** is left out: nobody can guess a key or fetch a file around the API.
- `database_report()` answers `{"status":"error"}` without the error's text: a driver message can contain the
  host, the user or the database name.

> **Cheatsheet — step 4**
> - 🧪 **handle():** parameters in, `[status, body]` out; nothing hidden, so it can be tested
> - 🔍 **Type:** read from the content (`finfo`), never from the name
> - 🔁 **Order:** file first, then row; replace = new key, switch, delete old
> - ✅ **Remember:** the storage key and the database errors never leave the back

---

## Step 5 — The database: `db.php`, `Store.php`, `migrations/`

### Connecting

`src/db.php` turns `DATABASE_URL` (for example `mysql://app_staging:secret@mysql:3306/app_staging`) into a
connection, with a 3-second timeout. If the address is malformed, it says what it should look like.

### Asking

`src/Store.php` holds **every** SQL query of the back, one method each: `visits()`, `addDocument()`,
`updateDocument()`… Values never go into the SQL text itself:

```php
$statement = $this->pdo->prepare('SELECT * FROM documents WHERE id = ?');
$statement->execute([$id]);
```

The `?` is filled in by the database driver, separately from the SQL. That is a **prepared statement**: whatever
a user types as a title, it can never become SQL. (The opposite mistake has a name: SQL injection.)

### Changing the schema: migrations

A **migration** is one SQL file that changes the schema. They are applied in file-name order:

```
migrations/001_create_visits.sql
migrations/002_create_documents.sql
```

`bin/migrate.php`:

1. Waits for the database, up to 90 seconds (it may still be starting).
2. Reads the table `schema_migrations`, which lists what was already applied.
3. Applies each missing file, in order, and records it.
4. `php bin/migrate.php --pending` only prints how many are missing, and changes nothing. The lab's deployment uses
   it to decide whether to back up first ([the deploy repo guide](DEPLOY.md), Step 6).

Exit codes: `0` done, `1` a migration failed, `2` no database. The deployment stops on anything but `0`.

**The rule: never edit a migration once it is merged.** The table remembers file **names**: an edited `002` would be
seen as already applied and skipped everywhere it ran before, so the databases would disagree. To change the schema
again, add `003_….sql`.

![bin/migrate.php: each file once, in name order](../diagrams/back-06-migrations.svg)

> **Cheatsheet — step 5**
> - 🔗 **DATABASE_URL:** `mysql://user:password@host:3306/name`
> - 🛡️ **Prepared statements:** `?` in the SQL, values apart → no SQL injection
> - 🪜 **Migrations:** applied in name order, recorded in `schema_migrations`
> - ✅ **Remember:** never edit a merged migration; add the next number

---

## Step 6 — The storage: `src/S3Client.php`

The back talks to the bucket with a client of 160 lines, written by hand, instead of a library of thousands. It does
four things: `put` (store a file), `get` (read it), `delete`, and `ping` (can this key reach its bucket?).

- `S3Client::fromEnv()` reads four variables: `S3_ENDPOINT` (for example `http://s3:9000`), `S3_BUCKET`,
  `S3_ACCESS_KEY`, `S3_SECRET_KEY`. If one is missing, there is no client and the API says `no_storage`.
- Each request is **signed**: a value computed from the secret key, the date and the request (AWS **Signature V4**),
  so the storage knows who asks and that nobody changed the request on the way. The secret key itself is never sent.
- The client speaks to **any S3-compatible storage**: MinIO in the lab, a cloud provider in a real project.
- Its errors never contain the address or a key. The API turns them into `502 storage_unavailable`.

![A signed S3 request: the secret key never travels](../diagrams/back-07-signature.svg)

Each environment has its own bucket and its own key, and that key opens that bucket only
([the deploy repo guide](DEPLOY.md), Step 7).

> **Cheatsheet — step 6**
> - 🪣 **Four actions:** put · get · delete · ping
> - ✍️ **Signed requests:** Signature V4; the secret never travels
> - ✅ **Remember:** no `S3_*` variables → `no_storage`, not a crash

---

## Step 7 — Three levels of tests

![Three levels of checks, from fast to real](../diagrams/back-03-three-levels.svg)

1. **`tests/run.php`: the unit tests** (job `test:unit`). A tiny runner with no dependency: each check prints
   `ok` or `FAIL`, and any `FAIL` makes the exit code 1. The database is replaced by `FakeStore`, an in-memory copy
   that can also be told to fail (`failOnAdd`), and the storage by a fake too. So the tests can check the **failure
   paths** of Step 4: what happens if the row cannot be written after the file was stored? 60 checks, in about a
   second.
2. **`bin/smoke.php`: the built image** (job `image:build`). The job starts the image next to a throwaway MySQL and a
   throwaway MinIO, runs the migrations twice (the second time must find nothing to do), then `smoke.php` walks
   through the documents API: create, list, read, download, rename, replace the file, delete. It leaves nothing
   behind.
3. **Staging** (deploy pipeline). `deploy:staging` checks the back reaches its real database and bucket;
   `e2e:staging` uploads a document through the gateway, like a visitor.

Each level catches what the one before cannot see. A unit test cannot find a missing PHP extension in the image; the
smoke test cannot find a wrong password on staging.

Level 2 in GitLab: the log of `image:build`, with the migrations, the health check and the push.

📍 **App Lab › back › Build › Jobs › image:build**

![The log of image:build: level 2 of the checks](../img/05-back-job-image-build.png)

> **Cheatsheet — step 7**
> - ⚡ **tests/run.php:** fakes, about a second, every rule and every failure path
> - 🧪 **smoke.php:** the real image, a real MySQL and MinIO, the whole API
> - 🌐 **staging:** the real environment, from outside
> - ✅ **Remember:** add a check in `tests/run.php` with every change of `app.php`

---

## Step 8 — The image: `Dockerfile`

```dockerfile
FROM php:8.3.38-cli-alpine
RUN docker-php-ext-install pdo_mysql
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
WORKDIR /app
COPY public public
COPY src src
COPY bin bin
COPY migrations migrations
ENV PHP_CLI_SERVER_WORKERS=4
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/api/v1/health || exit 1
CMD ["php", "-d", "upload_max_filesize=6M", "-d", "post_max_size=7M", "-d", "display_errors=0", "-d", "log_errors=1", "-S", "0.0.0.0:80", "public/index.php"]
```

| Line | Meaning |
| --- | --- |
| `FROM php:8.3.38-cli-alpine` | Start from the official PHP 8.3 image, small Alpine build |
| `RUN docker-php-ext-install pdo_mysql` | Add the MySQL driver |
| `ARG` / `ENV APP_VERSION` | The version, given at build time (`sha-…`); `/health` reports it. The **only** thing baked in |
| `COPY …` | Four folders only: `tests/`, `scripts/` and `docker/` stay out of the image |
| `PHP_CLI_SERVER_WORKERS=4` | Four requests at a time: a long upload does not block `/health` |
| `HEALTHCHECK` | Docker asks `/health` every 10 seconds and marks the container `healthy` or not |
| `CMD … -d upload_max_filesize=6M -d post_max_size=7M` | PHP's own limits, a little above the API's 5 MB, so the API is the one that answers "too large" |
| `-d display_errors=0 -d log_errors=1` | A PHP warning goes to the log, never into an answer |

The same image also runs `php bin/migrate.php` and `php bin/smoke.php`: the deployment uses the image itself, so the
migrations are always those of the version being deployed.

`docker/ci.env` holds **dummy** values (`ci-password`, `ci-secret-key`…) for the throwaway MySQL and MinIO of
`image:build`. They are not secrets: those containers live a few minutes, on a private network.

Once the checks pass, the image is pushed under its tag `sha-<commit>`, one per commit:

📍 **App Lab › back › Deploy › Container registry › back**

![The registry of back: one tag per commit that was built](../img/06-registry.png)

> **Cheatsheet — step 8**
> - 🏷️ **Baked in:** the version only; everything else comes from the environment
> - 🚪 **Kept out:** `tests/`, `scripts/`, `docker/`
> - 📏 **Limits:** PHP 6–7 MB, API 5 MB → the API answers "too large"
> - ✅ **Remember:** the same image serves, migrates and tests itself

---

## Step 9 — From a push to staging: the pipeline and `staging-bump.sh`

The pipeline is read line by line in [the pipeline guide](GITLAB-CI.md), Step 4: `lint` → `test:unit` →
`image:build` → `image:scan` → `staging:bump`, the last one on `dev` only.

📍 **App Lab › back › Build › Pipelines › #20**

![A pipeline of back on dev, before the scan was added](../img/04-back-pipeline.png)

This picture is older than `image:scan`: today a box `scan` stands between `image` and `staging`
([Know what you ship](UPDATES.md)).

`scripts/staging-bump.sh` is the bridge to the deploy repo. It:

1. Reads `staging.yml` from the deploy repo through the GitLab API, with the token `DEPLOY_REPO_TOKEN`.
2. Replaces the `back:` line with the new tag. If the line is already right, it stops: nothing to do.
3. Writes the file back as a commit `chore(staging): back sha-… (auto, pipeline …)`, giving GitLab the id of the
   commit it read (`last_commit_id`). If the front's pipeline committed in between, GitLab **refuses** instead of
   overwriting the front's line, and the script starts again from the new file, up to 3 times.

That last point is called an **optimistic lock**: no waiting, no locking, and a refusal when someone else was
faster.

![staging-bump.sh: an optimistic lock](../diagrams/back-08-optimistic-lock.svg)

What such a commit looks like in the deploy repo (here one written for the front; the back's changes the `back:`
line the same way):

📍 **App Lab › deploy › Code › Commits › 4683e69f**

![A bump commit: one line of staging.yml](../img/08-bump-commit.png)

> **Cheatsheet — step 9**
> - 🚦 **Pipeline:** lint → test:unit → image:build → image:scan → staging:bump (dev only)
> - 🌉 **staging-bump.sh:** read `staging.yml`, replace `back:`, commit through the API
> - 🔒 **last_commit_id:** if the front committed first, refuse and retry (3 times)
> - ✅ **Remember:** the back never deploys; it only writes its tag in the deploy repo

---

## Step 10 — Everyday tasks

### Change an answer

1. Change the code in `src/app.php`, for example the message of `/api/v1/hello`.
2. Change or add the check in `tests/run.php` that expects it.
3. Run the tests (Step 11, exercise 1), commit, push on `dev`.
4. Follow it with `python status.py --wait`: the image is built, staging is updated.

### Change the database

1. Add `migrations/003_<what>.sql`. Never edit `001` or `002`.
2. Use the new column in `Store.php` and `app.php`; add tests.
3. Push on `dev`. `image:build` runs the migrations on a throwaway MySQL; `deploy:staging` runs them on staging's.
   When the release reaches a lab, its deployment backs the database up before migrating.

### Accept a new type of file

Add its type to `ALLOWED_TYPES` in `src/app.php` (as `finfo` names it, for example `image/webp`), add a check in
`tests/run.php`, and change the sentence of the `type_not_allowed` error.

### Run the back on your PC

See exercise 2: one `docker run` command, no PHP to install.

> **Cheatsheet — step 10**
> - ✏️ **Code change:** `app.php` + `tests/run.php` → tests → push on `dev`
> - 🗄️ **Schema change:** a new `migrations/00N_….sql`, never an edit
> - ✅ **Remember:** every change goes to staging first, by itself

---

## Step 11 — Try it yourself

Run these in PowerShell, in `repos/back`.

1. **Run the unit tests**, in a PHP container:
   ```powershell
   docker run --rm -v "${PWD}:/app" -w /app php:8.3.38-cli-alpine php tests/run.php
   ```
   60 lines start with `ok`. Change the expected message of one check, run again, watch it say `FAIL` and end with
   exit code 1, then undo with `git checkout tests/run.php`.
2. **Run the back from its source**, on http://127.0.0.1:8000:
   ```powershell
   docker run -d --rm --name back-try -v "${PWD}:/app" -w /app -p 127.0.0.1:8000:8000 php:8.3.38-cli-alpine php -S 0.0.0.0:8000 public/index.php
   ```
   Open http://127.0.0.1:8000/api/v1/health (`{"status":"ok","version":"dev"}`) and
   http://127.0.0.1:8000/api/v1/hello (`"database":{"status":"not_configured"}`). Then
   http://127.0.0.1:8000/api/v1/documents answers `503` with the code `no_database`: no database is configured, and
   the back says so instead of crashing. Stop it with `docker stop back-try`.
3. **Ask staging's back**, inside its container:
   ```powershell
   docker exec app-staging-back-1 wget -qO- http://127.0.0.1/api/v1/hello
   ```
   You see `"environment":"staging"`, the version, and `"migrations":2`: both migrations are applied.
4. **Read the smoke test** of the last image: from `devops-lab`, run
   `python status.py --log back image:build 200 | Select-String "ok |FAIL"`.
5. **Read the history of a file**: `git log --oneline -- src/app.php`.

---

## Step 12 — Words

| Word | Meaning | In this repo |
| --- | --- | --- |
| API | A program that answers requests from other programs | `/api/v1/…` |
| Route | One address + one method the API answers | `GET /api/v1/documents` |
| JSON | The text format of the answers | `{"status":"ok"}` |
| Environment variable | A setting given to the program when it starts | `DATABASE_URL`, `S3_BUCKET` |
| Prepared statement | SQL with `?`, values sent apart | `Store.php` |
| Migration | One SQL file that changes the schema, applied once | `migrations/002_…` |
| Object storage / bucket / key | Where files go; a container of files; the name of one file | MinIO, `app-staging-media`, `documents/…` |
| Signature V4 | How an S3 request proves who sent it | `S3Client::authorization()` |
| Fake | A stand-in for a database or a storage in tests | `FakeStore` |
| Smoke test | A quick walk through the main features of a running program | `bin/smoke.php` |
| Optimistic lock | Write only if nobody changed it since you read it | `last_commit_id` |

---

## Step 13 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `php: command not found` (or not recognized) | PHP is not installed on the PC | Use the container commands of Step 11 |
| `test:unit` fails after a small change | A check still expects the old behaviour | Update the check in `tests/run.php`, in the same commit |
| `503 no_database` on your PC | No `DATABASE_URL`: expected when the back runs alone | Only staging, the labs and [the dev stack](DEV.md) have a database |
| `415 type_not_allowed` for a renamed file | The type is read from the content, not the name | Send a real PNG, JPEG, GIF, PDF or text file |
| `413 file_too_large` | Bigger than 5 MB | A smaller file, or change `MAX_FILE_BYTES` and the Dockerfile limits together |
| `DATABASE_URL must look like mysql://…` | A malformed address | Check the scheme, the host and the database name |
| A schema change works on staging but not on a lab | A merged migration was edited: the lab had already applied it under that name | Revert the edit; put the change in a new migration |
| `migration 003_… failed` in `deploy:staging` | The SQL is wrong | Fix it in the same file **before** it is merged; staging keeps its version meanwhile |
| `staging:bump` fails with `HTTP 401` | `DEPLOY_REPO_TOKEN` expired or wrong | [Setting up GitLab](BOOTSTRAP.md), Step 14 |

---

## In a real project

A real back is bigger and leans on tools: a framework for the routes, an official SDK for the storage, PHPUnit for
the tests, static analysis in the pipeline, a migration library. The ideas of this repo carry over unchanged: one
image for every environment, settings from the environment, the checks done on the content, the file stored before
its row, prepared statements, migrations that are never edited, and tests at three levels, from fast to real.
