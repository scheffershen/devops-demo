'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const { renderDocuments, renderEditDocument, formatSize } = require('../lib/render');
const { createServer, MAX_UPLOAD_BYTES } = require('../server');

const doc = { id: 7, title: 'Logo <b>', fileName: 'logo.png', contentType: 'image/png', size: 2048, createdAt: 'x', updatedAt: 'x' };

// ── The pages ───────────────────────────────────────────────────────────────────────────

test('lists the documents with their actions, and escapes what the database holds', () => {
  const page = renderDocuments({ brand: 'Demo', documents: [doc] });
  assert.match(page, /data-id="7"/);
  assert.match(page, /Logo &lt;b&gt;/);
  assert.ok(!page.includes('Logo <b>'));
  assert.match(page, /href="\/documents\/7\/file"/);
  assert.match(page, /href="\/documents\/7\/edit"/);
  assert.match(page, /action="\/documents\/7\/delete"/);
  assert.match(page, /2\.0 KB/);
});

test('the upload form sends a title and a file as multipart', () => {
  const page = renderDocuments({ brand: 'Demo', documents: [] });
  assert.match(page, /<form id="document-form" method="post" action="\/documents" enctype="multipart\/form-data">/);
  assert.match(page, /name="title"[^>]*required/);
  assert.match(page, /type="file" name="file"[^>]*required/);
  assert.match(page, /id="empty"/);
});

test('shows a message for a known code, and a neutral one for an unknown code', () => {
  assert.match(renderDocuments({ brand: 'D', documents: [], ok: 'created' }), /id="message"[^>]*>Document saved\./);
  assert.match(renderDocuments({ brand: 'D', documents: [], error: 'file_too_large' }), /id="error"[^>]*>The file is too large/);
  const unknown = renderDocuments({ brand: 'D', documents: [], error: '<script>alert(1)</script>' });
  assert.ok(!unknown.includes('<script>alert(1)</script>'));
  assert.match(unknown, /Something went wrong\./);
});

test('shows no table when the back could not be read', () => {
  const page = renderDocuments({ brand: 'D', documents: null, error: 'back_down' });
  assert.ok(!page.includes('<table'));
  assert.ok(!page.includes('id="empty"'));
  assert.match(page, /The back does not answer/);
});

test('the edit page fills the form and makes the new file optional', () => {
  const page = renderEditDocument({ brand: 'D', document: doc });
  assert.match(page, /value="Logo &lt;b&gt;"/);
  assert.match(page, /id="current-file">logo\.png</);
  assert.ok(!/type="file"[^>]*required/.test(page));
  assert.match(renderEditDocument({ brand: 'D', document: null }), /No such document/);
});

test('formats sizes', () => {
  assert.equal(formatSize(12), '12 B');
  assert.equal(formatSize(2048), '2.0 KB');
  assert.equal(formatSize(3 * 1024 * 1024), '3.0 MB');
});

// ── The server, against a fake back ─────────────────────────────────────────────────────

/** A fake back that records what it receives and answers with a canned reply per request. */
function startFakeBack(reply) {
  const calls = [];
  const server = http.createServer((req, res) => {
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      const call = { method: req.method, url: req.url, headers: req.headers, body: Buffer.concat(chunks) };
      calls.push(call);
      const { status, body, headers } = reply(call);
      res.writeHead(status, headers || { 'Content-Type': 'application/json' });
      res.end(typeof body === 'string' || Buffer.isBuffer(body) ? body : JSON.stringify(body));
    });
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve({ server, calls, base: `http://127.0.0.1:${server.address().port}/api/v1/` })));
}

async function withFront(reply, run) {
  const back = await startFakeBack(reply);
  const front = createServer({ version: 'sha-test', apiBase: back.base, environment: 'test', brand: 'Demo' });
  await new Promise((resolve) => front.listen(0, '127.0.0.1', resolve));
  const url = `http://127.0.0.1:${front.address().port}`;
  try {
    await run({ url, calls: back.calls });
  } finally {
    front.close();
    back.server.close();
  }
}

const form = (title, content, name = 'a.txt') => {
  const data = new FormData();
  data.set('title', title);
  data.set('file', new Blob([content], { type: 'text/plain' }), name);
  return data;
};

test('the documents page shows what the back lists', async () => {
  await withFront(() => ({ status: 200, body: { documents: [doc] } }), async ({ url }) => {
    const res = await fetch(`${url}/documents`);
    assert.equal(res.status, 200);
    assert.match(await res.text(), /data-id="7"/);
  });
});

test('the documents page says so when the back is down', async () => {
  await withFront(() => ({ status: 503, body: { code: 'database_unavailable' } }), async ({ url }) => {
    const res = await fetch(`${url}/documents`);
    assert.equal(res.status, 502);
    assert.match(await res.text(), /The database does not answer/);
  });
});

test('an upload reaches the back untouched, with its multipart boundary, then redirects with a message', async () => {
  await withFront(() => ({ status: 201, body: { document: doc } }), async ({ url, calls }) => {
    const res = await fetch(`${url}/documents`, { method: 'POST', body: form('My file', 'hello file'), redirect: 'manual' });
    assert.equal(res.status, 303);
    assert.equal(res.headers.get('location'), '/documents?ok=created');
    assert.equal(calls.length, 1);
    assert.equal(calls[0].method, 'POST');
    assert.equal(calls[0].url, '/api/v1/documents');
    assert.match(calls[0].headers['content-type'], /^multipart\/form-data; boundary=/);
    const text = calls[0].body.toString();
    assert.match(text, /name="title"\r\n\r\nMy file/);
    assert.match(text, /filename="a\.txt"/);
    assert.match(text, /hello file/);
  });
});

test('the back refusing an upload comes back to the form as a message code', async () => {
  await withFront(() => ({ status: 415, body: { code: 'type_not_allowed' } }), async ({ url }) => {
    const res = await fetch(`${url}/documents`, { method: 'POST', body: form('x', 'y'), redirect: 'manual' });
    assert.equal(res.status, 303);
    assert.equal(res.headers.get('location'), '/documents?error=type_not_allowed');
  });
});

test('a body that is too big is refused by the front, without bothering the back', async () => {
  await withFront(() => ({ status: 201, body: {} }), async ({ url, calls }) => {
    const big = form('big', Buffer.alloc(MAX_UPLOAD_BYTES + 1024, 97));
    const res = await fetch(`${url}/documents`, { method: 'POST', body: big, redirect: 'manual' });
    assert.equal(res.status, 303);
    assert.equal(res.headers.get('location'), '/documents?error=file_too_large');
    assert.equal(calls.length, 0);
  });
});

test('an upload while the back is down says so', async () => {
  const front = createServer({ version: 'x', apiBase: 'http://127.0.0.1:9/api/v1/', environment: 'test', brand: 'Demo' });
  await new Promise((resolve) => front.listen(0, '127.0.0.1', resolve));
  try {
    const res = await fetch(`http://127.0.0.1:${front.address().port}/documents`, { method: 'POST', body: form('x', 'y'), redirect: 'manual' });
    assert.equal(res.headers.get('location'), '/documents?error=back_down');
  } finally {
    front.close();
  }
});

test('editing sends the form to that document, and a failure returns to its edit page', async () => {
  await withFront((call) => (call.method === 'POST' && call.url === '/api/v1/documents/7' ? { status: 400, body: { code: 'title_required' } } : { status: 404, body: {} }), async ({ url, calls }) => {
    const res = await fetch(`${url}/documents/7`, { method: 'POST', body: form('', 'y'), redirect: 'manual' });
    assert.equal(res.status, 303);
    assert.equal(res.headers.get('location'), '/documents/7/edit?error=title_required');
    assert.equal(calls[0].url, '/api/v1/documents/7');
  });
});

test('deleting asks the back to delete, then goes back to the list', async () => {
  await withFront(() => ({ status: 200, body: { deleted: 7 } }), async ({ url, calls }) => {
    const res = await fetch(`${url}/documents/7/delete`, { method: 'POST', redirect: 'manual' });
    assert.equal(res.headers.get('location'), '/documents?ok=deleted');
    assert.equal(calls[0].method, 'DELETE');
    assert.equal(calls[0].url, '/api/v1/documents/7');
  });
});

test('the edit page of a document that does not exist answers 404', async () => {
  await withFront(() => ({ status: 404, body: { code: 'not_found' } }), async ({ url }) => {
    const res = await fetch(`${url}/documents/99/edit`);
    assert.equal(res.status, 404);
  });
});

test('a download is passed on as an attachment, byte for byte', async () => {
  const content = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x00, 0xff, 0x10]);
  await withFront(() => ({
    status: 200,
    body: content,
    headers: { 'Content-Type': 'image/png', 'Content-Disposition': 'attachment; filename="logo.png"', 'X-Content-Type-Options': 'nosniff', 'Content-Length': String(content.length) },
  }), async ({ url }) => {
    const res = await fetch(`${url}/documents/7/file`);
    assert.equal(res.status, 200);
    assert.equal(res.headers.get('content-type'), 'image/png');
    assert.match(res.headers.get('content-disposition'), /^attachment/);
    assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
    assert.deepEqual(Buffer.from(await res.arrayBuffer()), content);
  });
});

test('a file that disappeared from the storage is reported, not shown as an empty download', async () => {
  await withFront(() => ({ status: 404, body: { code: 'file_missing' } }), async ({ url }) => {
    const res = await fetch(`${url}/documents/7/file`, { redirect: 'manual' });
    assert.equal(res.status, 303);
    assert.equal(res.headers.get('location'), '/documents?error=file_missing');
  });
});

test('only the documented methods work on documents', async () => {
  await withFront(() => ({ status: 200, body: {} }), async ({ url }) => {
    assert.equal((await fetch(`${url}/documents/7/delete`)).status, 404);
    assert.equal((await fetch(`${url}/documents`, { method: 'DELETE' })).status, 404);
  });
});
