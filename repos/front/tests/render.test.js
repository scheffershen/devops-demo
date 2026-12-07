'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { renderPage } = require('../lib/render');

test('shows both versions when the back answers', () => {
  const html = renderPage({
    frontVersion: 'sha-aaaaaaaa',
    back: { version: 'sha-bbbbbbbb', message: 'Hello from the back' },
    environment: 'staging',
    brand: 'Demo',
  });
  assert.match(html, /Front build: <code id="front-version">sha-aaaaaaaa</);
  assert.match(html, /id="back-version">sha-bbbbbbbb</);
  assert.match(html, /id="environment">staging</);
});

test('says the back is not reachable instead of crashing', () => {
  const html = renderPage({ frontVersion: 'dev', back: null, environment: 'local', brand: 'Demo' });
  assert.match(html, /id="back-down"/);
});

test('shows the visits counted by the database', () => {
  const back = { version: 'sha-bbbbbbbb', message: 'Hello', database: { status: 'ok', visits: 7, migrations: 1 } };
  const html = renderPage({ frontVersion: 'dev', back, environment: 'staging', brand: 'Demo' });
  assert.match(html, /id="database">ok</);
  assert.match(html, /id="visits">7</);
});

test('says when the back has no database, or is too old to report one', () => {
  const noDb = { version: 'x', message: 'Hello', database: { status: 'not_configured' } };
  assert.match(renderPage({ frontVersion: 'dev', back: noDb, environment: 'local', brand: 'Demo' }), /id="database">not_configured</);
  const oldBack = { version: 'x', message: 'Hello' };
  assert.match(renderPage({ frontVersion: 'dev', back: oldBack, environment: 'local', brand: 'Demo' }), /id="database">unknown</);
});

test('escapes HTML coming from configuration', () => {
  const html = renderPage({ frontVersion: 'dev', back: null, environment: 'local', brand: '<script>x</script>' });
  assert.ok(!html.includes('<script>x</script>'));
});
