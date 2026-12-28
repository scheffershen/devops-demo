# back (demo)

**English** · [中文](README-zh.md)

Tiny PHP 8.3 API that stands in for the real back in the local DevOps lab. No framework, no dependency. It owns the
data: rows in MySQL, files in the environment's S3 bucket. The front calls it; the browser never does.

## Routes

| Route | Answer |
| --- | --- |
| `GET /api/v1/health` | `{"status":"ok","version":"sha-…"}`: the process answers |
| `GET /api/v1/health?db=1&storage=1` | The same, and whether the database (migrated) and the bucket answer; `503` if not |
| `GET /api/v1/hello` | Message, environment, brand, version, state of the database |
| `POST /api/v1/visits` | Records one visit, returns the count |
| `GET /api/v1/documents` | The documents, newest first |
| `POST /api/v1/documents` | Creates one: a `title` and a `file` (multipart form) |
| `GET /api/v1/documents/<id>` | One document |
| `POST` or `PUT /api/v1/documents/<id>` | Changes its title, its file, or both |
| `DELETE /api/v1/documents/<id>` | Deletes it, file included |
| `GET /api/v1/documents/<id>/file` | Downloads the file (always `attachment`, `nosniff`) |

Errors look like `{"status":"error","code":"title_required","message":"…"}`: programs read `code`.

Uploads: a title of 1 to 200 characters, a file of 5 MB at most, PNG, JPEG, GIF, PDF or plain text. The type is read
from the file's content, never from its name.

## Settings (environment variables, read at start)

| Variable | Example | Without it |
| --- | --- | --- |
| `DATABASE_URL` | `mysql://app:secret@db:3306/app` | The API answers, database routes say `no_database` |
| `S3_ENDPOINT`, `S3_BUCKET`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` | `http://s3:9000`, `app-staging-media`, … | File routes say `no_storage` |
| `APP_ENV`, `BRAND_NAME` | `staging`, `App Lab (staging)` | `local`, `App Lab` |
| `APP_VERSION` | `sha-4627c4cb` | `dev` (set at build time in the image) |

One image serves every environment: nothing about staging or a lab is in the code.

## Database

Schema changes are SQL files in `migrations/`, applied in name order by `php bin/migrate.php` and recorded in the
table `schema_migrations`. `php bin/migrate.php --pending` prints how many are missing and changes nothing. The
deployment runs the migrations with the new image before starting it. **Never edit a merged migration: add the next
number.**

## Checks

```powershell
# unit tests (no database, no storage), without installing PHP:
docker run --rm -v "${PWD}:/app" -w /app php:8.3.38-cli-alpine php tests/run.php

# run the API on http://127.0.0.1:8000 (no database: it says so instead of failing):
docker run -d --rm --name back-try -v "${PWD}:/app" -w /app -p 127.0.0.1:8000:8000 php:8.3.38-cli-alpine php -S 0.0.0.0:8000 public/index.php
```

With PHP installed: `php tests/run.php` and `php -S localhost:8000 public/index.php`.

The pipeline (`.gitlab-ci.yml`) runs `lint` → `test:unit` → `image:build` (the image against a throwaway MySQL and
MinIO: migrations twice, then `bin/smoke.php` walks through the documents API) → `image:scan` (no known critical
fault that has a repair) → `staging:bump` on `dev`, which writes
the new tag in `staging.yml` of the deploy repo.

In the lab, a step-by-step tour of this repo is in `devops-lab/docs/local/BACK.md`.
