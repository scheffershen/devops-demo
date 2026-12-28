# front (demo)

**English** · [中文](README-zh.md)

Tiny Node 24 server that stands in for the real front in the local DevOps lab. No framework, no dependency. It builds
the HTML pages and keeps no data of its own: it asks the back, at `API_BASE`, on the stack's private network.

## Routes

| Route | What it does |
| --- | --- |
| `GET /` | Environment, both versions, the database's visits and migrations (each view records one visit) |
| `GET /health` | `{"status":"ok","version":"sha-…"}`, used by the Docker health check |
| `GET /versions` | `{"front":"…","back":"…","database":"ok","environment":"…"}`, used by the deploy checks |
| `GET /documents` | The documents and the upload form (a title and a file) |
| `POST /documents` | Streams the form to the back untouched, then redirects to `/documents?ok=…` or `?error=<code>` |
| `GET /documents/<id>/edit` | The form to change a title or replace the file |
| `POST /documents/<id>` | Sends the change, then redirects |
| `POST /documents/<id>/delete` | Asks the back to delete, then redirects |
| `GET /documents/<id>/file` | Passes the back's download on, with its `attachment` and `nosniff` headers |

Only a message **code** travels in the address; `lib/render.js` turns it into a sentence. Every value shown in a page
goes through `escapeHtml`. The back decides what an upload may be; the front only refuses a body above 5 MB plus the
form fields.

## Settings (environment variables, read at start)

| Variable | Default | Meaning |
| --- | --- | --- |
| `API_BASE` | `http://localhost:8000/api/v1/` | Where the back is |
| `APP_ENV` | `local` | Name of the environment shown on the page |
| `BRAND_NAME` | `App Lab` | Name shown on the page |
| `PORT` | `3000` | Port to listen on |
| `APP_VERSION` | `dev` | Set at build time in the image |

One image serves every environment: nothing about staging or a lab is baked in.

## Checks

```powershell
# lint (syntax) and the 23 tests, without installing Node:
docker run --rm -v "${PWD}:/app" -w /app node:24.24.0-alpine sh -c "npm run lint && npm test"

# run the front on http://127.0.0.1:3000 (no back: the pages say so instead of failing):
docker run -d --rm --name front-try -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
```

With Node installed: `npm run lint`, `npm test`, `npm start`. The tests run the real server against a fake back
(`tests/documents.test.js`): no browser, no database.

The pipeline (`.gitlab-ci.yml`) runs `lint` → `test:unit` → `image:build` (the image must answer `/health` with no back)
→ `image:scan` (no known critical fault that has a repair) → `staging:bump` on `dev`, which writes the new tag in `staging.yml` of the deploy repo.

## Claude Code helpers

`.claude/` holds a short guide (`CLAUDE.md`) and five agents with their commands, in English and Chinese. How to use
them: [CLAUDE_AGENTS_TUTORIAL.md](CLAUDE_AGENTS_TUTORIAL.md).

In the lab, a step-by-step tour of this repo is in `devops-lab/docs/local/FRONT.md`.
