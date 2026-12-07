'use strict';

const http = require('node:http');
const { Readable } = require('node:stream');
const { renderPage, renderDocuments, renderEditDocument } = require('./lib/render');

/** Biggest upload the front lets through (a little above the back's 5 MB: the form fields come on top). */
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024 + 64 * 1024;

/**
 * The front server. Everything it needs is passed in `config`, read from the environment at START (never baked
 * into the image): the same image serves staging and every lab.
 */
function createServer(config) {
  const { version, apiBase, environment, brand } = config;

  async function callBack(path, method = 'GET') {
    try {
      const res = await fetch(new URL(path, apiBase), { method, signal: AbortSignal.timeout(2000) });
      return res.ok ? await res.json() : null;
    } catch {
      return null;
    }
  }

  const fetchBack = () => callBack('hello');

  function json(res, status, body) {
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(body));
  }

  function html(res, status, body) {
    res.writeHead(status, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(body);
  }

  function redirect(res, location) {
    res.writeHead(303, { Location: location });
    res.end();
  }

  /** The back's answer as {status, body}; {status: 0} when it does not answer at all. */
  async function backJson(path, init = {}) {
    try {
      const res = await fetch(new URL(path, apiBase), { signal: AbortSignal.timeout(30000), ...init });
      const body = await res.json().catch(() => null);
      return { status: res.status, body };
    } catch {
      return { status: 0, body: null };
    }
  }

  /** Where to go after a form: back to the list with a message CODE (never text coming from outside). */
  const done = (res, kind, code, to = '/documents') => redirect(res, `${to}?${kind}=${encodeURIComponent(code)}`);

  /**
   * A form with a file goes to the back untouched: the front streams the request body through, with its
   * multipart boundary, and never holds the file in memory or reads it.
   */
  async function forwardForm(req, res, backPath, okCode, failTo) {
    const length = Number(req.headers['content-length'] || 0);
    if (!length || length > MAX_UPLOAD_BYTES) {
      req.resume(); // drain what the browser sends, so it can read our answer
      return done(res, 'error', length ? 'file_too_large' : 'upload_failed', failTo);
    }
    const { status, body } = await backJson(backPath, {
      method: 'POST',
      headers: { 'content-type': req.headers['content-type'] || '', 'content-length': String(length) },
      body: Readable.toWeb(req),
      duplex: 'half',
    });
    if (status === 0) return done(res, 'error', 'back_down', failTo);
    if (status >= 200 && status < 300) return done(res, 'ok', okCode);
    return done(res, 'error', (body && body.code) || 'upload_failed', failTo);
  }

  async function documentsPage(res, query) {
    const { status, body } = await backJson('documents');
    return html(res, status === 200 ? 200 : 502, renderDocuments({
      brand,
      documents: status === 200 ? body.documents : null,
      ok: query.get('ok'),
      error: query.get('error') || (status === 200 ? null : status === 0 ? 'back_down' : (body && body.code) || 'back_down'),
    }));
  }

  return http.createServer(async (req, res) => {
    const url = new URL(req.url, 'http://localhost');
    const path = url.pathname;

    if (path === '/health') return json(res, 200, { status: 'ok', version });
    if (path === '/versions') {
      const back = await fetchBack();
      const database = back && back.database ? back.database.status : null;
      return json(res, 200, { front: version, back: back ? back.version : null, database, environment });
    }
    if (path === '/') {
      // Each view of the home page is recorded in the database by the back; a failure here never breaks the page.
      await callBack('visits', 'POST');
      const back = await fetchBack();
      return html(res, 200, renderPage({ frontVersion: version, back, environment, brand }));
    }

    // ── Documents: list + create, edit, delete, download ────────────────────────────────
    if (path === '/documents' && req.method === 'GET') return documentsPage(res, url.searchParams);
    if (path === '/documents' && req.method === 'POST') return forwardForm(req, res, 'documents', 'created', '/documents');

    const m = path.match(/^\/documents\/(\d+)(?:\/(edit|delete|file))?$/);
    if (m) {
      const id = m[1];
      const action = m[2];
      if (!action && req.method === 'POST') return forwardForm(req, res, `documents/${id}`, 'updated', `/documents/${id}/edit`);
      if (action === 'edit' && req.method === 'GET') {
        const { status, body } = await backJson(`documents/${id}`);
        if (status === 404) return html(res, 404, renderEditDocument({ brand, document: null, error: null }));
        if (status !== 200) return done(res, 'error', 'back_down');
        return html(res, 200, renderEditDocument({ brand, document: body.document, error: url.searchParams.get('error'), ok: url.searchParams.get('ok') }));
      }
      if (action === 'delete' && req.method === 'POST') {
        req.resume();
        const { status, body } = await backJson(`documents/${id}`, { method: 'DELETE' });
        if (status === 200) return done(res, 'ok', 'deleted');
        return done(res, 'error', status === 0 ? 'back_down' : (body && body.code) || 'back_down');
      }
      if (action === 'file' && req.method === 'GET') {
        try {
          const back = await fetch(new URL(`documents/${id}/file`, apiBase), { signal: AbortSignal.timeout(30000) });
          if (!back.ok) return done(res, 'error', back.status === 404 ? 'file_missing' : 'back_down');
          // The back already says "attachment" and "nosniff": they are passed on as they are.
          const headers = {};
          for (const name of ['content-type', 'content-disposition', 'content-length', 'x-content-type-options']) {
            if (back.headers.has(name)) headers[name] = back.headers.get(name);
          }
          res.writeHead(200, headers);
          return Readable.fromWeb(back.body).pipe(res);
        } catch {
          return done(res, 'error', 'back_down');
        }
      }
    }

    return json(res, 404, { status: 'error', message: 'Not found' });
  });
}

module.exports = { createServer, MAX_UPLOAD_BYTES };

if (require.main === module) {
  const config = {
    version: process.env.APP_VERSION || 'dev',
    apiBase: process.env.API_BASE || 'http://localhost:8000/api/v1/',
    environment: process.env.APP_ENV || 'local',
    brand: process.env.BRAND_NAME || 'App Lab',
  };
  const port = Number(process.env.PORT || 3000);
  const server = createServer(config);
  server.listen(port, '0.0.0.0', () => console.log(`front ${config.version} listening on ${port}, API_BASE=${config.apiBase}`));
  process.on('SIGTERM', () => server.close(() => process.exit(0)));
}
