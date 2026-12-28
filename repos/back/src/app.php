<?php

declare(strict_types=1);

/** A file to send back as is (not JSON). */
final class Download
{
    public function __construct(public readonly string $content, public readonly string $type, public readonly string $name)
    {
    }
}

/** Biggest file accepted, in bytes. The server limits (php -d upload_max_filesize) are set a little higher in the Dockerfile. */
const MAX_FILE_BYTES = 5 * 1024 * 1024;

/** The only types accepted. The type is read from the file's content, never from what the browser claims. */
const ALLOWED_TYPES = ['image/png', 'image/jpeg', 'image/gif', 'application/pdf', 'text/plain'];

/**
 * The whole API of the demo back. Returns [HTTP status, body]; the body is an array (sent as JSON) or a Download.
 * Kept as a pure function so tests/run.php can call it without a web server, a database or a storage:
 *   $connect  returns a Store (src/Store.php), or is null when no database is configured
 *   $storage  returns an S3Client (src/S3Client.php), or is null when no storage is configured
 *   $request  ['fields' => text fields, 'file' => the "file" entry of $_FILES or null, 'too_large' => bool]
 */
function handle(string $method, string $path, array $query, array $env, ?callable $connect = null, ?callable $storage = null, array $request = []): array
{
    $version = $env['APP_VERSION'] ?? 'dev';

    if ($path === '/api/v1/health') {
        // Plain health = "the process answers". ?db=1 / ?storage=1 = "and it reaches its database / its bucket".
        $wantDb = ($query['db'] ?? '') === '1';
        $wantStorage = ($query['storage'] ?? '') === '1';
        if (!$wantDb && !$wantStorage) {
            return [200, ['status' => 'ok', 'version' => $version]];
        }
        $body = ['status' => 'ok', 'version' => $version];
        if ($wantDb) {
            $body['database'] = database_report($connect);
        }
        if ($wantStorage) {
            $body['storage'] = storage_report($storage);
        }
        $ok = ($body['database']['status'] ?? 'ok') === 'ok' && ($body['storage']['status'] ?? 'ok') === 'ok';
        $body['status'] = $ok ? 'ok' : 'error';

        return [$ok ? 200 : 503, $body];
    }

    if ($path === '/api/v1/hello') {
        return [200, [
            'message' => 'Hello from the back (second version)',
            'environment' => $env['APP_ENV'] ?? 'local',
            'brand' => $env['BRAND_NAME'] ?? 'App Lab',
            'version' => $version,
            'database' => database_report($connect),
        ]];
    }

    if ($path === '/api/v1/visits' && $method === 'POST') {
        if ($connect === null) {
            return [503, ['status' => 'error', 'message' => 'No database configured']];
        }
        try {
            $store = $connect();
            $store->addVisit();

            return [201, ['visits' => $store->visits()]];
        } catch (Throwable) {
            return [503, ['status' => 'error', 'message' => 'Database unavailable']];
        }
    }

    if (preg_match('#^/api/v1/documents(?:/(\d+))?(/file)?$#', $path, $m) === 1) {
        return handle_documents($method, isset($m[1]) && $m[1] !== '' ? (int) $m[1] : null, ($m[2] ?? '') === '/file', $connect, $storage, $request);
    }

    return error_body(404, 'not_found', 'Not found');
}

/** [status, {status: error, code, message}]. The code is stable and meant for programs; the message for people. */
function error_body(int $status, string $code, string $message): array
{
    return [$status, ['status' => 'error', 'code' => $code, 'message' => $message]];
}

/**
 * State of the database as the API reports it. The error text is never returned:
 * a driver message can contain the host, the user or the database name.
 */
function database_report(?callable $connect): array
{
    if ($connect === null) {
        return ['status' => 'not_configured'];
    }
    try {
        $store = $connect();

        return ['status' => 'ok', 'migrations' => $store->migrations(), 'visits' => $store->visits()];
    } catch (Throwable) {
        return ['status' => 'error'];
    }
}

/** State of the storage: can this environment's key reach its bucket? */
function storage_report(?callable $storage): array
{
    if ($storage === null) {
        return ['status' => 'not_configured'];
    }
    try {
        $storage()->ping();

        return ['status' => 'ok'];
    } catch (Throwable) {
        return ['status' => 'error'];
    }
}

// ── Documents: a title and a file. The row goes to the database, the file to the bucket. ──────────────

/** What the API shows of a row: never the storage key. */
function public_document(array $row): array
{
    return [
        'id' => (int) $row['id'],
        'title' => $row['title'],
        'fileName' => $row['file_name'],
        'contentType' => $row['content_type'],
        'size' => (int) $row['size'],
        'createdAt' => $row['created_at'],
        'updatedAt' => $row['updated_at'],
    ];
}

function handle_documents(string $method, ?int $id, bool $file, ?callable $connect, ?callable $storage, array $request): array
{
    if ($connect === null) {
        return error_body(503, 'no_database', 'No database configured');
    }

    // The routes of this resource: list, create, read, update, delete, download.
    $route = match (true) {
        $id === null && $method === 'GET' => 'list',
        $id === null && $method === 'POST' => 'create',
        $id !== null && !$file && $method === 'GET' => 'read',
        $id !== null && !$file && ($method === 'POST' || $method === 'PUT') => 'update',
        $id !== null && !$file && $method === 'DELETE' => 'delete',
        $id !== null && $file && $method === 'GET' => 'download',
        default => null,
    };
    if ($route === null) {
        return error_body(404, 'not_found', 'Not found');
    }
    // PHP dropped a body bigger than post_max_size: nothing else of the request can be read, so say that first.
    if (!empty($request['too_large']) && ($route === 'create' || $route === 'update')) {
        return error_body(413, 'file_too_large', 'The file is too large (5 MB at most)');
    }
    // Everything but reading the list or one row needs the bucket (an update may not, see below).
    if ($storage === null && in_array($route, ['create', 'delete', 'download'], true)) {
        return error_body(503, 'no_storage', 'No storage configured');
    }

    try {
        $store = $connect();
    } catch (Throwable) {
        return error_body(503, 'database_unavailable', 'Database unavailable');
    }

    try {
        if ($route === 'list') {
            return [200, ['documents' => array_map('public_document', $store->documents())]];
        }
        if ($route === 'create') {
            return create_document($store, $storage, $request);
        }
        $row = $store->document($id);
        if ($row === null) {
            return error_body(404, 'not_found', 'No such document');
        }
        return match ($route) {
            'read' => [200, ['document' => public_document($row)]],
            'update' => update_document($store, $storage, $row, $request),
            'delete' => delete_document($store, $storage, $row),
            'download' => download_document($storage, $row),
        };
    } catch (StorageException) {
        return error_body(502, 'storage_unavailable', 'Storage unavailable');
    } catch (Throwable) {
        return error_body(503, 'database_unavailable', 'Database unavailable');
    }
}

const TITLE_MESSAGES = [
    'title_required' => 'The title is required',
    'title_too_long' => 'The title is too long (200 characters at most)',
    'title_invalid' => 'The title holds characters that cannot be read',
];

/** The title sent by the form, trimmed; [title, error code]. */
function read_title(array $request, bool $required): array
{
    $fields = $request['fields'] ?? [];
    if (!array_key_exists('title', $fields)) {
        return $required ? [null, 'title_required'] : [null, null];
    }
    $title = is_string($fields['title']) ? trim($fields['title']) : '';
    if ($title === '') {
        return [null, 'title_required'];
    }
    if (preg_match('//u', $title) !== 1) {
        return [null, 'title_invalid']; // damaged text: its characters cannot be counted
    }
    // iconv, not mbstring: the official PHP 8.6 image no longer has mbstring.
    if (iconv_strlen($title, 'UTF-8') > 200) {
        return [null, 'title_too_long'];
    }

    return [$title, null];
}

/**
 * The uploaded file, checked. Returns [data|null, error|null] where data = name, type, size, content.
 * [null, null] means no file was sent; an error is [status, code, message].
 */
function read_upload(array $request): array
{
    if (!empty($request['too_large'])) {
        return [null, [413, 'file_too_large', 'The file is too large (5 MB at most)']];
    }
    $upload = $request['file'] ?? null;
    if (!is_array($upload) || ($upload['error'] ?? UPLOAD_ERR_NO_FILE) === UPLOAD_ERR_NO_FILE) {
        return [null, null];
    }
    if (in_array($upload['error'], [UPLOAD_ERR_INI_SIZE, UPLOAD_ERR_FORM_SIZE], true)) {
        return [null, [413, 'file_too_large', 'The file is too large (5 MB at most)']];
    }
    if ($upload['error'] !== UPLOAD_ERR_OK) {
        return [null, [400, 'upload_failed', 'The upload failed, try again']];
    }
    $size = (int) filesize($upload['tmp_name']);
    if ($size > MAX_FILE_BYTES) {
        return [null, [413, 'file_too_large', 'The file is too large (5 MB at most)']];
    }
    if ($size === 0) {
        return [null, [400, 'file_empty', 'The file is empty']];
    }
    $type = (string) (new finfo(FILEINFO_MIME_TYPE))->file($upload['tmp_name']);
    if (!in_array($type, ALLOWED_TYPES, true)) {
        return [null, [415, 'type_not_allowed', 'Only PNG, JPEG, GIF, PDF and text files are accepted']];
    }
    $name = preg_replace('/[\x00-\x1F\x7F\/\\\\]/', '', basename(str_replace('\\', '/', (string) ($upload['name'] ?? '')))) ?? '';
    if (preg_match('//u', $name) !== 1) {
        $name = preg_replace('/[^\x20-\x7E]/', '?', $name) ?? ''; // damaged text: keep what can be read
    }
    $name = iconv_substr($name, 0, 255, 'UTF-8');

    return [['name' => $name !== '' ? $name : 'file', 'type' => $type, 'size' => $size, 'content' => (string) file_get_contents($upload['tmp_name'])], null];
}

function new_key(): string
{
    return 'documents/' . bin2hex(random_bytes(16));
}

function create_document(object $store, callable $storage, array $request): array
{
    [$title, $titleError] = read_title($request, true);
    if ($titleError !== null) {
        return error_body(400, $titleError, TITLE_MESSAGES[$titleError]);
    }
    [$upload, $uploadError] = read_upload($request);
    if ($uploadError !== null) {
        return error_body(...$uploadError);
    }
    if ($upload === null) {
        return error_body(400, 'file_required', 'The file is required');
    }

    // The file goes first: a row must never point to a file that is not there.
    $s3 = $storage();
    $key = new_key();
    $s3->put($key, $upload['content'], $upload['type']);
    try {
        $id = $store->addDocument($title, $upload['name'], $upload['type'], $upload['size'], $key);
    } catch (Throwable $e) {
        // The row could not be written: do not leave the file orphaned in the bucket.
        try {
            $s3->delete($key);
        } catch (Throwable) {
        }
        throw $e;
    }

    return [201, ['document' => public_document($store->document($id))]];
}

function update_document(object $store, ?callable $storage, array $row, array $request): array
{
    [$title, $titleError] = read_title($request, false);
    if ($titleError !== null) {
        return error_body(400, $titleError, TITLE_MESSAGES[$titleError]);
    }
    [$upload, $uploadError] = read_upload($request);
    if ($uploadError !== null) {
        return error_body(...$uploadError);
    }
    $title ??= $row['title']; // no title sent: keep the current one
    if ($upload === null) {
        $store->updateDocument((int) $row['id'], $title);

        return [200, ['document' => public_document($store->document((int) $row['id']))]];
    }
    if ($storage === null) {
        return error_body(503, 'no_storage', 'No storage configured');
    }

    // New file: written under a NEW key, then the row is switched, then the old file is removed.
    // A failure at any point leaves the document readable with its old file.
    $s3 = $storage();
    $key = new_key();
    $s3->put($key, $upload['content'], $upload['type']);
    try {
        $store->updateDocument((int) $row['id'], $title, ['name' => $upload['name'], 'type' => $upload['type'], 'size' => $upload['size'], 'key' => $key]);
    } catch (Throwable $e) {
        try {
            $s3->delete($key);
        } catch (Throwable) {
        }
        throw $e;
    }
    try {
        $s3->delete($row['s3_key']);
    } catch (Throwable) {
        // The document is right; one orphan file is left behind, which is the lesser evil.
    }

    return [200, ['document' => public_document($store->document((int) $row['id']))]];
}

function delete_document(object $store, callable $storage, array $row): array
{
    // File first: if the bucket refuses, the row stays and the user can try again.
    $storage()->delete($row['s3_key']);
    $store->deleteDocument((int) $row['id']);

    return [200, ['deleted' => (int) $row['id']]];
}

function download_document(callable $storage, array $row): array
{
    try {
        [$content] = $storage()->get($row['s3_key']);
    } catch (ObjectNotFound) {
        return error_body(404, 'file_missing', 'The file is no longer in the storage');
    }

    return [200, new Download($content, $row['content_type'], $row['file_name'])];
}
