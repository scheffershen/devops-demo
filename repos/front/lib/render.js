'use strict';

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

/** Builds the home page. `back` is the JSON of GET /api/v1/hello, or null when the back does not answer. */
function renderPage({ frontVersion, back, environment, brand }) {
  const backLine = back
    ? `<li>Back version: <code id="back-version">${escapeHtml(back.version)}</code> — ${escapeHtml(back.message)}</li>`
    : '<li>Back: <strong id="back-down">not reachable</strong></li>';
  return `${head(brand)}
<h1>${escapeHtml(brand)}</h1>
<ul>
<li>Environment: <code id="environment">${escapeHtml(environment)}</code></li>
<li>Front build: <code id="front-version">${escapeHtml(frontVersion)}</code></li>
${backLine}
${databaseLine(back)}
</ul>
<p><a id="documents-link" href="/documents">Documents</a> — upload a file with a title; it is stored in the database and in this environment's S3 bucket.</p>
</body>
</html>
`;
}

/** Line about the database, as the back reports it. Nothing when the back itself does not answer. */
function databaseLine(back) {
  if (!back) return '';
  const db = back.database;
  if (db && db.status === 'ok') {
    return `<li>Database: <code id="database">ok</code> — <span id="visits">${escapeHtml(db.visits)}</span> visit(s) recorded, ${escapeHtml(db.migrations)} migration(s) applied</li>`;
  }
  // An older back has no `database` key at all: say so instead of pretending.
  return `<li>Database: <strong id="database">${escapeHtml(db ? db.status : 'unknown')}</strong></li>`;
}

function head(brand) {
  return `<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>${escapeHtml(brand)}</title>
<style>body{font-family:system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem}code{background:#eee;padding:.1rem .3rem;border-radius:.2rem}table{border-collapse:collapse;width:100%;margin-top:1.5rem}td,th{border-bottom:1px solid #ddd;padding:.4rem;text-align:left}form label{display:block;margin:.5rem 0}form.inline{display:inline}.ok{background:#e6f4ea;padding:.5rem}.error{background:#fdecea;padding:.5rem}</style>
</head>
<body>`;
}

/** Messages for the codes the back and the front put in the address after a form. Unknown codes get a neutral text. */
const MESSAGES = {
  ok: { created: 'Document saved.', updated: 'Document updated.', deleted: 'Document deleted.' },
  error: {
    title_required: 'The title is required.',
    title_too_long: 'The title is too long (200 characters at most).',
    title_invalid: 'The title holds characters that cannot be read.',
    file_required: 'Choose a file.',
    file_empty: 'The file is empty.',
    file_too_large: 'The file is too large (5 MB at most).',
    type_not_allowed: 'Only PNG, JPEG, GIF, PDF and text files are accepted.',
    upload_failed: 'The upload failed, try again.',
    file_missing: 'The file is no longer in the storage.',
    no_storage: 'This environment has no storage configured.',
    storage_unavailable: 'The storage does not answer, try again later.',
    no_database: 'This environment has no database configured.',
    database_unavailable: 'The database does not answer, try again later.',
    back_down: 'The back does not answer, try again later.',
    not_found: 'No such document.',
  },
};

function banner(kind, code) {
  if (!code) return '';
  const text = MESSAGES[kind][code] || (kind === 'ok' ? 'Done.' : 'Something went wrong.');
  return `<p class="${kind}" id="${kind === 'ok' ? 'message' : 'error'}" data-code="${escapeHtml(code)}">${escapeHtml(text)}</p>`;
}

function formatSize(bytes) {
  const n = Number(bytes);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

const FILE_ACCEPT = '.png,.jpg,.jpeg,.gif,.pdf,.txt';

/** The documents page: the list and the form to add one. `documents` is null when the back could not be read. */
function renderDocuments({ brand, documents, ok, error }) {
  const rows = (documents || []).map((d) => `<tr data-id="${escapeHtml(d.id)}">
<td>${escapeHtml(d.id)}</td>
<td class="title">${escapeHtml(d.title)}</td>
<td>${escapeHtml(d.fileName)}</td>
<td>${escapeHtml(formatSize(d.size))}</td>
<td><a class="download" href="/documents/${escapeHtml(d.id)}/file">Download</a>
<a class="edit" href="/documents/${escapeHtml(d.id)}/edit">Edit</a>
<form method="post" action="/documents/${escapeHtml(d.id)}/delete" class="inline" onsubmit="return confirm('Delete this document?')"><button type="submit" class="delete">Delete</button></form></td>
</tr>`).join('\n');
  const list = documents === null
    ? ''
    : documents.length === 0
      ? '<p id="empty">No document yet.</p>'
      : `<table id="documents">
<thead><tr><th>#</th><th>Title</th><th>File</th><th>Size</th><th></th></tr></thead>
<tbody>
${rows}
</tbody>
</table>`;
  return `${head(brand)}
<p><a href="/">&larr; Home</a></p>
<h1>Documents</h1>
${banner('ok', ok)}${banner('error', error)}
<form id="document-form" method="post" action="/documents" enctype="multipart/form-data">
<label>Title <input type="text" name="title" maxlength="200" required></label>
<label>File <input type="file" name="file" accept="${FILE_ACCEPT}" required></label>
<button type="submit">Upload</button>
</form>
${list}
</body>
</html>
`;
}

/** The form to change a document: its title, and optionally a new file. `document` is null when it does not exist. */
function renderEditDocument({ brand, document, error, ok }) {
  if (!document) {
    return `${head(brand)}
<p><a href="/documents">&larr; Documents</a></p>
<h1>No such document</h1>
</body>
</html>
`;
  }
  return `${head(brand)}
<p><a href="/documents">&larr; Documents</a></p>
<h1>Edit document ${escapeHtml(document.id)}</h1>
${banner('ok', ok)}${banner('error', error)}
<p>Current file: <code id="current-file">${escapeHtml(document.fileName)}</code> (${escapeHtml(formatSize(document.size))}) —
<a class="download" href="/documents/${escapeHtml(document.id)}/file">Download</a></p>
<form id="document-form" method="post" action="/documents/${escapeHtml(document.id)}" enctype="multipart/form-data">
<label>Title <input type="text" name="title" maxlength="200" required value="${escapeHtml(document.title)}"></label>
<label>New file (optional) <input type="file" name="file" accept="${FILE_ACCEPT}"></label>
<button type="submit">Save</button>
</form>
</body>
</html>
`;
}

module.exports = { renderPage, renderDocuments, renderEditDocument, formatSize, escapeHtml };
