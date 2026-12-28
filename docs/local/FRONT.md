# The front repo: a guided tour

**English** · [中文](FRONT.zh.md) · Back to [the tutorial](TUTORIAL.md)

`repos/front` (project `app-lab/front`) is the lab's **web site**: the pages you open at https://staging.localhost
and https://demo.localhost. It is a small **Node 24** server with no framework and no package to install: two code
files, about 300 lines, plus their tests. It keeps no data of its own: everything it shows, it asks the back. This
guide is a map of the repo: what each file does, how a page and a form travel, why the site is safe against the
usual mistakes, how it is tested, and how a change reaches staging. You need no JavaScript background.

| File or folder | What it holds |
| --- | --- |
| `server.js` | The server: every route, the calls to the back, the forms, the downloads |
| `lib/render.js` | Every HTML page, as functions that return text |
| `tests/render.test.js`, `tests/documents.test.js` | The tests: the pages alone, and the real server against a fake back |
| `package.json` | The commands: `npm start`, `npm test`, `npm run lint`. No dependency |
| `Dockerfile` | The image |
| `.gitlab-ci.yml`, `scripts/staging-bump.sh` | The pipeline ([the pipeline guide](GITLAB-CI.md), Step 3) and its bridge to the deploy repo |
| `.claude/`, `CLAUDE_AGENTS_TUTORIAL.md`, `docs/diagrams/` | Helpers for Claude Code, and their own tutorial (Step 10) |
| `README.md`, `README-zh.md` | A one-page summary: routes, settings, checks, the Claude Code helpers |

![Where the front sits](../diagrams/front-01-where.svg)

**How to read this guide.** Diagrams use the colours of the tutorial (yellow: you or the browser, blue: front and
back, grey: the gateway, green: data, red: a failure). Screenshots show the pages the front builds, with a
**📍 address** above them, the same address in their dark banner, and numbered red boxes on what to click. Each step
ends with a **cheatsheet** box; Steps 13 and 14 gather everything. You can run every command without installing
Node: a container does it.

---

## Step 1 — What the front does

The browser asks the gateway, the gateway passes the request to the front on port 3000, and the front builds an HTML
page. Whenever the page needs data, the front asks the back, on the stack's private network, at the address
`API_BASE` (`http://back/api/v1/` on staging and in the labs). The browser never reaches the back.

| Route | What the front does |
| --- | --- |
| `GET /` | Home page: environment, both versions, the database. Each view records one visit (`POST visits` to the back) |
| `GET /health` | `{"status":"ok","version":"sha-…"}`: the front answers. Used by the Docker health check |
| `GET /versions` | `{"front":…,"back":…,"database":…,"environment":…}`. The deploy jobs read it to check the right pair is live |
| `GET /documents` | The list of documents and the upload form |
| `POST /documents` | Sends the upload form to the back, then redirects |
| `GET /documents/<id>/edit` | The form to change one document |
| `POST /documents/<id>` | Sends the change to the back, then redirects |
| `POST /documents/<id>/delete` | Asks the back to delete, then redirects |
| `GET /documents/<id>/file` | Passes the back's download on to the browser |

Deleting uses `POST`, not `DELETE`: an HTML form can only send `GET` or `POST`. The front turns it into a `DELETE`
for the back.

The home page (`GET /`) on staging: the front's version, the back's version and the database, each asked of the back.

📍 **https://staging.localhost**

![The home page of staging, built by the front](../img/21-staging-site.png)

> **Cheatsheet — step 1**
> - 🖥️ **The front:** pages and forms; no data of its own
> - 🔌 **The back:** asked at `API_BASE`, on the private network; never by the browser
> - ✅ **Remember:** `/versions` is what the deployment checks after every release

---

## Step 2 — The map

```
repos/front/
├── server.js                 the server: routes, calls to the back, forms, downloads
├── lib/render.js             the HTML pages
├── tests/
│   ├── render.test.js        the pages alone (5 tests)
│   └── documents.test.js     the pages, then the real server against a fake back (18 tests)
├── package.json              npm start · npm test · npm run lint
├── Dockerfile
├── .gitlab-ci.yml
├── scripts/staging-bump.sh   writes the new tag in the deploy repo
├── .claude/                  Claude Code: CLAUDE.md, 5 agents and 5 commands, in English and Chinese
├── CLAUDE_AGENTS_TUTORIAL.md how to use them (and .zh.md)
├── docs/diagrams/            the diagrams of that tutorial
├── .gitattributes            LF line endings
└── README.md, README-zh.md
```

Only `server.js` and `lib/render.js` run in production. Everything else is tests, tooling or documentation.

> **Cheatsheet — step 2**
> - ⚙️ **Runs:** `server.js` + `lib/render.js`, nothing else
> - 🧪 **Checks:** `tests/`, `npm run lint`
> - ✅ **Remember:** no dependency: `package.json` lists commands only

---

## Step 3 — Settings read at start

The last lines of `server.js` run only when you start the file (`node server.js`), not when a test loads it:

```js
if (require.main === module) {
  const config = {
    version: process.env.APP_VERSION || 'dev',
    apiBase: process.env.API_BASE || 'http://localhost:8000/api/v1/',
    environment: process.env.APP_ENV || 'local',
    brand: process.env.BRAND_NAME || 'App Lab',
  };
  const port = Number(process.env.PORT || 3000);
  const server = createServer(config);
  server.listen(port, '0.0.0.0', ...);
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}
```

- `process.env` holds the **environment variables**. `A || B` means "A if it is set, otherwise B": without
  settings, the front runs on your PC with a back expected on `localhost:8000`.
- On staging and in the labs, the deploy repo's Compose files give `API_BASE`, `APP_ENV` and `BRAND_NAME`
  ([the deploy repo guide](DEPLOY.md), Step 5). `APP_VERSION` is baked in at build time. So **one image** serves
  staging and every lab.
- `createServer(config)` builds the server from those four values and nothing else. `module.exports` makes it
  available to the tests, which start it with their own settings (Step 8).
- `SIGTERM` is what Docker sends to stop a container: the server finishes the requests in progress, then exits.

![One image, different settings: read once, at start](../diagrams/front-04-one-image.svg)

The same code in the lab `demo`: other `BRAND_NAME`, other `APP_ENV`, other versions. Compare it with the staging home
page of Step 1.

📍 **https://demo.localhost**

![The home page of the lab demo: the same front with other settings](../img/22-prod-site.png)

> **Cheatsheet — step 3**
> - 🌍 **Settings:** `APP_VERSION`, `API_BASE`, `APP_ENV`, `BRAND_NAME`, `PORT`, read at start
> - 🏭 **createServer(config):** the whole front, built from four values; the tests call it too
> - ✅ **Remember:** one image for every environment; only the environment changes

---

## Step 4 — Asking the back

`server.js` has two small helpers to call the back:

```js
async function callBack(path, method = 'GET') {
  try {
    const res = await fetch(new URL(path, apiBase), { method, signal: AbortSignal.timeout(2000) });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}
```

- `fetch` sends an HTTP request; `new URL('hello', apiBase)` builds `http://back/api/v1/hello`.
- `await` waits for the answer without blocking the other visitors.
- `AbortSignal.timeout(2000)`: give up after **2 seconds**.
- Any failure returns `null`. The home page then says "Back: not reachable" instead of crashing: one broken part
  never takes the whole page down.

`backJson()` does the same for the documents, with a 30-second timeout (an upload can take time), and returns the
back's **status and body**, so the front can pass the back's error code on. If the back does not answer at all, the
status is `0` and the front uses its own code, `back_down`.

![When the back does not answer, the page still renders](../diagrams/front-05-back-down.svg)

> **Cheatsheet — step 4**
> - 📡 **callBack:** 2 s, `null` on any failure → the page still renders
> - 📦 **backJson:** 30 s, returns `{status, body}`; `status: 0` = the back is down
> - ✅ **Remember:** the front never crashes because the back is down; it says so

---

## Step 5 — Forms: post, redirect, get

![Sending a form: post, redirect, get](../diagrams/front-02-form.svg)

When you upload a document:

1. The browser sends `POST /documents` with the title and the file (`multipart/form-data`).
2. The front passes the request on to the back **as it is**, without reading or keeping the file:
   ```js
   body: Readable.toWeb(req),
   duplex: 'half',
   ```
   `Readable.toWeb(req)` turns the incoming request into a stream that `fetch` can send; `duplex: 'half'` lets it
   send while it is still receiving. The file flows through the front like water through a pipe: a 5 MB upload never
   sits in the front's memory.
3. The back checks everything (title, size, type: [the back repo guide](BACK.md), Step 4) and answers `201`, or an
   error with a **code** such as `title_required`.
4. The front answers the browser with a **redirect** (`303`) to `/documents?ok=created` or
   `/documents?error=title_required`.
5. The browser loads that address with `GET`, and the page turns the code into a sentence.

This pattern is called **post/redirect/get**. Because the browser ends on a `GET`, reloading the page does not send
the form a second time.

Two details make it safe:

- **Only a code travels in the address**, never a sentence. `lib/render.js` holds the sentences (`MESSAGES`); an
  unknown code shows "Something went wrong.". Nobody can send a link that makes the site display their own text.
- **Too big is refused at the door.** The front reads the request's `Content-Length`. Above `MAX_UPLOAD_BYTES` (5 MB
  plus 64 KB for the form fields), it answers `file_too_large` itself, without bothering the back. It still reads the
  rest of the upload and throws it away (`req.resume()`), because a browser that is cut off mid-upload shows a
  network error instead of the answer.

![An upload: refused at the door, or streamed untouched](../diagrams/front-06-upload-door.svg)

The form these steps start from, with the **Upload** button:

📍 **https://staging.localhost/documents**

![The documents page: the upload form and the list](../img/25-documents.png)

> **Cheatsheet — step 5**
> - 🔁 **POST → 303 → GET:** a reload never sends the form twice
> - 🚰 **Streamed:** the file goes to the back untouched, never held by the front
> - 🏷️ **Codes in the address:** `?ok=created`, `?error=title_required`; the sentences live in `render.js`
> - ✅ **Remember:** the back decides what is valid; the front only refuses what is far too big

---

## Step 6 — Downloads

`GET /documents/<id>/file` asks the back for the file, then passes it on:

- It copies four headers from the back: `content-type`, `content-length`, `content-disposition` (`attachment`: the
  browser saves the file instead of opening it) and `x-content-type-options` (`nosniff`: the browser does not guess
  the type). An uploaded file never runs as a page of the site.
- It streams the body (`Readable.fromWeb(back.body).pipe(res)`), byte for byte, without holding it.
- If the file is gone from the storage, the back says `404` and the front shows "The file is no longer in the
  storage." instead of an empty download.

![A download: the back's headers and bytes, passed on](../diagrams/front-07-download.svg)

> **Cheatsheet — step 6**
> - 📥 **Passed on:** the back's headers and bytes, unchanged
> - 🛡️ **attachment + nosniff:** a file is saved, never run
> - ✅ **Remember:** a missing file is a message, not an empty download

---

## Step 7 — The pages: `lib/render.js`

Each page is a **function that returns text**: `renderPage()` (home), `renderDocuments()` (list and upload form),
`renderEditDocument()`. They use **template literals**, text between back quotes where `${…}` inserts a value:

```js
`<td class="title">${escapeHtml(d.title)}</td>`
```

### `escapeHtml`: the most important function of the front

Every value that comes from outside (a title typed by a user, a file name, even the brand name) goes through
`escapeHtml()`, which turns `<` into `&lt;`, `"` into `&quot;`, and so on. Without it, a document titled
`<script>…</script>` would **run** in every visitor's browser. That attack is called **cross-site scripting (XSS)**.
With it, the title is shown as text. The tests check it.

![escapeHtml: a title is shown, never run](../diagrams/front-08-escape.svg)

### Hooks for the tests

Elements carry stable names: `id="front-version"`, `id="back-down"`, `<tr data-id="7">`, `class="delete"`. The tests
find elements by those, never by their wording or their look, so a change of text or style does not break a test.

### Hints, not rules

`required`, `maxlength="200"` and `accept=".png,.jpg,…"` help the visitor by catching mistakes before sending. They
are **not** a protection: anyone can send a request without a browser. The back checks everything again.

The edit page, built by `renderEditDocument()`: the same hints on the title and the file.

📍 **https://staging.localhost/documents/2/edit**

![The edit page of a document: a new title, and optionally a new file](../img/26-document-edit.png)

> **Cheatsheet — step 7**
> - 📝 **Pages = functions:** data in, HTML text out
> - 🛡️ **escapeHtml everything from outside:** no XSS
> - 🎯 **Stable hooks:** `id`, `data-id`, `class` for the tests
> - ✅ **Remember:** the browser's checks are a courtesy; the back's checks are the rule

---

## Step 8 — The tests

![The tests: the real server, a fake back](../diagrams/front-03-tests.svg)

`npm test` runs `node --test tests/*.test.js`: Node's own test runner, nothing to install. 23 tests, in about half a second:

- **The pages alone** (`render.test.js`, and the start of `documents.test.js`): call a render function with data,
  then check the HTML, for example that `<script>` in a title comes out escaped.
- **The real server against a fake back** (the rest of `documents.test.js`). `startFakeBack(reply)` starts a tiny
  HTTP server that records every call and answers what the test says. `createServer()` starts the real front with
  `API_BASE` pointing to it. The test then sends a request to the front and checks two things: what the front
  answered, and **what the back received**. For example:
  - an upload reaches the back untouched, multipart boundary included, then redirects with a message;
  - a body that is too big is refused by the front, and the fake back receives nothing;
  - a download comes out byte for byte, with `attachment`;
  - when the back is down, the page says so.

`npm run lint` runs `node --check` on the two code files: it only checks the **syntax**. A file can pass the lint
and still be wrong, which is what the tests are for.

> **Cheatsheet — step 8**
> - 🧪 **npm test:** 23 tests, half a second, no browser, no database
> - 🎭 **Fake back:** records what it receives; the test checks both sides
> - 🔎 **npm run lint:** syntax only
> - ✅ **Remember:** add a test with every change of `server.js` or `render.js`

---

## Step 9 — The image and the pipeline

```dockerfile
FROM node:24.24.0-alpine
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} NODE_ENV=production
WORKDIR /app
COPY package.json server.js ./
COPY lib lib
USER node
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1:3000/health || exit 1
CMD ["node", "server.js"]
```

| Line | Meaning |
| --- | --- |
| `FROM node:24.24.0-alpine` | The official Node 24 image, small Alpine build, one exact version ([why](UPDATES.md)) |
| `ARG` / `ENV APP_VERSION` | The version, given at build time; `/health` and `/versions` report it. The only thing baked in |
| `NODE_ENV=production` | The usual signal to Node programs that this is not a developer's PC |
| `COPY package.json server.js ./`, `COPY lib lib` | Only what runs: no tests, no `.claude/`, no documentation |
| `USER node` | Run as the ordinary user `node`, not as `root`: a flaw in the code would get fewer rights |
| `HEALTHCHECK` | Docker asks `/health` every 10 seconds |
| `CMD ["node", "server.js"]` | Start the server |

The pipeline is read line by line in [the pipeline guide](GITLAB-CI.md), Step 3: `lint` → `test:unit` →
`image:build` → `image:scan` → `staging:bump`. `image:build` starts the image once with an `API_BASE` that leads nowhere, and checks
`/health` still answers: the front must never need the back to start. `scripts/staging-bump.sh` is the back's
script with `front:` instead of `back:` ([the back repo guide](BACK.md), Step 9).

> **Cheatsheet — step 9**
> - 📦 **Image:** two files and `lib/`, as user `node`
> - 🚦 **Pipeline:** lint → test:unit → image:build → image:scan → staging:bump (dev only)
> - ✅ **Remember:** the image must start even when the back is unreachable

---

## Step 10 — The Claude Code helpers: `.claude/`

The front repo also carries helpers for **Claude Code**, the AI assistant used in a terminal. They load when a
Claude Code session starts in `repos/front`:

- `.claude/CLAUDE.md`: a short guide to this repo, read at the start of every session.
- Five **agents**, each in English and in Chinese (`-zh`): `security-auditor`, `devops-cicd`, `e2e-test-writer`,
  `design-extractor`, `urs-tracker`, with a **command** to call each one (`/security-audit`, `/e2e-test`…).

How to use them, step by step, is in the repo's own tutorial: `repos/front/CLAUDE_AGENTS_TUTORIAL.md`
([open it](../../repos/front/CLAUDE_AGENTS_TUTORIAL.md); Chinese: `CLAUDE_AGENTS_TUTORIAL.zh.md`).

> **Cheatsheet — step 10**
> - 🤖 **.claude/:** a guide, 5 agents and 5 commands, English and Chinese
> - ✅ **Remember:** they load only in a Claude Code session started in `repos/front`

---

## Step 11 — Everyday tasks

### Change the text of a page

1. Change it in `lib/render.js`.
2. If a test checks that text, update it in the same commit. Prefer checking an `id` over a sentence.
3. Run the tests (Step 12, exercise 1), commit, push on `dev`, and follow it with `python status.py --wait`.

### Show a new message

Add the code and its sentence to `MESSAGES` in `lib/render.js`. A code the back starts sending before the front
knows it shows "Something went wrong." meanwhile: nothing breaks.

### Add a page

Add the route in `server.js`, the page in `lib/render.js`, and a test that runs the server against a fake back
(copy one in `documents.test.js`). If the page needs new data, the back needs a new route first.

### Run the front on your PC

See exercises 2 and 3: one `docker run` command, alone or connected to staging's back.

> **Cheatsheet — step 11**
> - ✏️ **Text:** `render.js` + its test → push on `dev`
> - 💬 **Message:** a code and a sentence in `MESSAGES`
> - ➕ **Page:** route in `server.js` + page in `render.js` + a test with a fake back
> - ✅ **Remember:** escape every value you add to a page

---

## Step 12 — Try it yourself

Run these in PowerShell, in `repos/front`.

1. **Run the lint and the tests**, in a Node container:
   ```powershell
   docker run --rm -v "${PWD}:/app" -w /app node:24.24.0-alpine sh -c "npm run lint && npm test"
   ```
   The summary ends with `# pass 23` and `# fail 0`.
2. **Run the front alone**, on http://127.0.0.1:3000:
   ```powershell
   docker run -d --rm --name front-try -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
   ```
   http://127.0.0.1:3000/ shows "Back: **not reachable**", and http://127.0.0.1:3000/versions answers
   `{"front":"dev","back":null,"database":null,"environment":"local"}`. http://127.0.0.1:3000/documents says "The
   back does not answer". Nothing crashes. Stop it with `docker stop front-try`.
3. **Connect it to staging's back.** Start it on staging's private network, with the same `API_BASE` staging uses:
   ```powershell
   docker run -d --rm --name front-try --network app-staging_internal -e API_BASE=http://back/api/v1/ -v "${PWD}:/app" -w /app -p 127.0.0.1:3000:3000 node:24.24.0-alpine node server.js
   ```
   http://127.0.0.1:3000/versions now shows staging's back version and `"database":"ok"`. Careful: this is
   staging's real back. A view of the home page counts a visit, and an upload goes into staging's bucket. Stop it
   with `docker stop front-try`.
4. **Look under a page.** Open https://staging.localhost/documents, press Ctrl+U to see the HTML, and find the
   `id="document-form"` and `data-id` hooks.
5. **Watch the back's rule win.** Make a ZIP file (in Windows Explorer: right-click any file › **Send to ›
   Compressed (zipped) folder**) and rename it from `.zip` to `.png`. On https://staging.localhost/documents, upload
   it with a title. The browser lets it through (`accept` only looks at the name), the back reads the real type,
   and the page says "Only PNG, JPEG, GIF, PDF and text files are accepted." Look at the address:
   `?error=type_not_allowed`.

---

## Step 13 — Words

| Word | Meaning | In this repo |
| --- | --- | --- |
| Route | One address + one method the server answers | `GET /documents` |
| Environment variable | A setting given to the program when it starts | `API_BASE`, `APP_ENV` |
| `async` / `await` | Wait for an answer without blocking other visitors | `await fetch(…)` |
| Timeout | How long to wait before giving up | 2 s, 30 s |
| Stream | Data passed on piece by piece, never held whole | uploads, downloads |
| Post/redirect/get | Answer a form with a redirect to a page | `303` → `/documents?ok=created` |
| Escaping | Turning `<`, `"`… into harmless text | `escapeHtml()` |
| XSS | Script injected into a page through data | what escaping prevents |
| Fake | A stand-in for the back in tests | `startFakeBack()` |
| Lint | A quick check of the syntax only | `node --check` |

---

## Step 14 — Mistakes every beginner makes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `node` or `npm` not recognized | Node is not installed on the PC | Use the container commands of Step 12 |
| "Back: not reachable" on your PC | No back at `localhost:8000`: expected when the front runs alone | Exercise 3, or ignore it |
| `502` on `/documents` on your PC | The same: no back | The same |
| A test fails after changing a sentence | The test checked the wording | Update the test; prefer checking an `id` |
| The lint passes, the page is still wrong | `node --check` checks syntax only | Run `npm test` |
| A title typed as `<b>Hi</b>` shows the tags instead of bold text | Nothing wrong: the title is shown as text | That is escaping doing its job |
| "The file is too large (5 MB at most)." | The front or the back refused it | A smaller file |
| "Only PNG, JPEG, GIF, PDF and text files are accepted." | The back read the real type of the file | Send a real file of an accepted type |
| The browser warns about the certificate | The lab's own certificate authority | [The tutorial](TUTORIAL.md), lesson 10 |
| "Something went wrong." | The back sent a code the front does not know | Add the code to `MESSAGES` |

---

## In a real project

A real front is built with a framework (Vue, React, Nuxt…), components and a build step, and tested in a real browser
(Playwright, for example). The ideas of this repo carry over unchanged: settings read at start so one image serves
every environment, every outside value escaped, forms answered with a redirect, files streamed and never trusted, the
API's own checks treated as the rule, and tests that run the real code against a fake API.
