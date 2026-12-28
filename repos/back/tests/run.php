<?php

declare(strict_types=1);

// Tiny test runner with no dependency: exit code 1 if any check fails.
// Unit tests never touch a real database: the Store is replaced by the fake below.
// The real MySQL is exercised by the job image:build, which starts one next to the image.
require __DIR__ . '/../src/app.php';
require __DIR__ . '/../src/S3Client.php';

$failed = 0;
function check(string $name, bool $ok): void
{
    global $failed;
    echo ($ok ? 'ok   ' : 'FAIL ') . $name . PHP_EOL;
    if (!$ok) {
        $failed++;
    }
}

final class FakeStore
{
    public int $visits = 0;
    /** @var array<int, array<string, mixed>> */
    public array $documents = [];
    private int $nextId = 1;
    public bool $failOnAdd = false;

    public function visits(): int
    {
        return $this->visits;
    }

    public function addVisit(): void
    {
        $this->visits++;
    }

    public function migrations(): int
    {
        return 1;
    }

    public function documents(): array
    {
        return array_reverse(array_values($this->documents));
    }

    public function document(int $id): ?array
    {
        return $this->documents[$id] ?? null;
    }

    public function addDocument(string $title, string $fileName, string $contentType, int $size, string $key): int
    {
        if ($this->failOnAdd) {
            throw new RuntimeException('SQLSTATE[HY000] disk full');
        }
        $id = $this->nextId++;
        $this->documents[$id] = ['id' => $id, 'title' => $title, 'file_name' => $fileName, 'content_type' => $contentType, 'size' => $size,
            's3_key' => $key, 'created_at' => '2026-11-30 10:00:00', 'updated_at' => '2026-11-30 10:00:00'];

        return $id;
    }

    public function updateDocument(int $id, string $title, ?array $file = null): void
    {
        $this->documents[$id]['title'] = $title;
        if ($file !== null) {
            $this->documents[$id]['file_name'] = $file['name'];
            $this->documents[$id]['content_type'] = $file['type'];
            $this->documents[$id]['size'] = $file['size'];
            $this->documents[$id]['s3_key'] = $file['key'];
        }
    }

    public function deleteDocument(int $id): void
    {
        unset($this->documents[$id]);
    }
}

/** The bucket, in memory. */
final class FakeStorage
{
    /** @var array<string, array{0: string, 1: string}> */
    public array $objects = [];
    public bool $down = false;

    private function guard(): void
    {
        if ($this->down) {
            throw new StorageException('storage does not answer');
        }
    }

    public function put(string $key, string $body, string $type): void
    {
        $this->guard();
        $this->objects[$key] = [$body, $type];
    }

    public function get(string $key): array
    {
        $this->guard();

        return $this->objects[$key] ?? throw new ObjectNotFound();
    }

    public function delete(string $key): void
    {
        $this->guard();
        unset($this->objects[$key]);
    }

    public function ping(): void
    {
        $this->guard();
    }
}

/** A file as PHP receives it in $_FILES: a real temporary file. */
function upload(string $content, string $name): array
{
    $tmp = tempnam(sys_get_temp_dir(), 'up');
    file_put_contents($tmp, $content);

    return ['name' => $name, 'tmp_name' => $tmp, 'error' => UPLOAD_ERR_OK, 'size' => strlen($content)];
}

$store = new FakeStore();
$working = static fn (): FakeStore => $store;
$broken = static function (): never {
    throw new RuntimeException('SQLSTATE[HY000] [2002] connection refused to db:3306 as app');
};

// ── Without a database ──────────────────────────────────────────────────────────────────
[$status, $body] = handle('GET', '/api/v1/health', [], ['APP_VERSION' => 'sha-12345678']);
check('health answers 200', $status === 200);
check('health reports the image version', $body['version'] === 'sha-12345678');

[$status, $body] = handle('GET', '/api/v1/hello', [], ['APP_ENV' => 'staging', 'BRAND_NAME' => 'Demo']);
check('hello answers 200', $status === 200);
check('hello reads the environment at runtime', $body['environment'] === 'staging' && $body['brand'] === 'Demo');
check('hello says dev without APP_VERSION', $body['version'] === 'dev');
check('hello still answers when no database is configured', $body['database']['status'] === 'not_configured');

[$status] = handle('GET', '/api/v1/health', ['db' => '1'], []);
check('health?db=1 answers 503 when no database is configured', $status === 503);

[$status] = handle('POST', '/api/v1/visits', [], []);
check('recording a visit answers 503 when no database is configured', $status === 503);

// ── With a working database ─────────────────────────────────────────────────────────────
[$status, $body] = handle('GET', '/api/v1/health', ['db' => '1'], [], $working);
check('health?db=1 answers 200 with a database', $status === 200 && $body['database']['status'] === 'ok');

[$status, $body] = handle('POST', '/api/v1/visits', [], [], $working);
check('recording a visit answers 201 and counts it', $status === 201 && $body['visits'] === 1);

[, $body] = handle('GET', '/api/v1/hello', [], [], $working);
check('hello reports visits and migrations', $body['database']['visits'] === 1 && $body['database']['migrations'] === 1);

[$status] = handle('GET', '/api/v1/visits', [], [], $working);
check('visits cannot be recorded with GET', $status === 404);

// ── With a database that does not answer ────────────────────────────────────────────────
[$status, $body] = handle('GET', '/api/v1/health', ['db' => '1'], [], $broken);
check('health?db=1 answers 503 when the database is down', $status === 503);
check('the driver error is never returned to the client', !str_contains(json_encode($body), 'SQLSTATE'));

[$status, $body] = handle('GET', '/api/v1/hello', [], [], $broken);
check('hello still answers when the database is down', $status === 200 && $body['database']['status'] === 'error');

[$status] = handle('GET', '/nope', [], []);
check('unknown path answers 404', $status === 404);


// ── Documents: a title and a file, in the database and in the bucket ────────────────────
$db = new FakeStore();
$bucket = new FakeStorage();
$withDb = static fn (): FakeStore => $db;
$withBucket = static fn (): FakeStorage => $bucket;
$png = base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==');
$call = static function (string $method, string $path, array $request = []) use ($withDb, $withBucket): array {
    return handle($method, $path, [], [], $withDb, $withBucket, $request);
};

[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => '  Logo  '], 'file' => upload($png, 'logo.png')]);
check('creating a document answers 201', $status === 201);
check('the title is trimmed and the name and type are kept', $body['document']['title'] === 'Logo' && $body['document']['fileName'] === 'logo.png' && $body['document']['contentType'] === 'image/png');
check('the file is in the bucket, once', count($bucket->objects) === 1 && array_values($bucket->objects)[0][0] === $png);
check('the storage key is never returned', !str_contains(json_encode($body), 'documents/') && !array_key_exists('s3_key', $body['document']));
$id = $body['document']['id'];

[$status, $body] = $call('GET', '/api/v1/documents');
check('the list shows the document', $status === 200 && count($body['documents']) === 1 && $body['documents'][0]['id'] === $id);

[$status, $body] = $call('GET', "/api/v1/documents/$id");
check('one document can be read', $status === 200 && $body['document']['title'] === 'Logo');

[$status, $body] = $call('GET', "/api/v1/documents/$id/file");
check('the file comes back as it was sent', $status === 200 && $body instanceof Download && $body->content === $png && $body->name === 'logo.png' && $body->type === 'image/png');

[$status] = $call('POST', "/api/v1/documents/$id", ['fields' => ['title' => 'New title']]);
check('the title can be changed without a new file', $status === 200 && $db->documents[$id]['title'] === 'New title' && count($bucket->objects) === 1);

$oldKey = $db->documents[$id]['s3_key'];
[$status, $body] = $call('POST', "/api/v1/documents/$id", ['fields' => [], 'file' => upload('plain text', 'notes.txt')]);
check('a new file replaces the old one', $status === 200 && $body['document']['fileName'] === 'notes.txt' && $body['document']['title'] === 'New title');
check('the old file is removed from the bucket', count($bucket->objects) === 1 && !isset($bucket->objects[$oldKey]));

[$status] = $call('PUT', "/api/v1/documents/$id", ['fields' => ['title' => 'Json title']]);
check('PUT changes the title too', $status === 200 && $db->documents[$id]['title'] === 'Json title');

// Accents and Chinese: characters are counted, not bytes
[$status, $body] = $call('POST', "/api/v1/documents/$id", ['fields' => ['title' => str_repeat('é', 200)], 'file' => upload('text', str_repeat('文', 300))]);
check('a title of 200 accented letters is accepted', $status === 200 && $body['document']['title'] === str_repeat('é', 200));
check('a long file name is cut at 255 characters', $body['document']['fileName'] === str_repeat('文', 255));
[$status, $body] = $call('POST', "/api/v1/documents/$id", ['fields' => [], 'file' => upload('text', "caf\xE9.txt")]);
check('a file name of damaged text keeps what can be read', $status === 200 && $body['document']['fileName'] === 'caf?.txt');

[$status] = $call('DELETE', "/api/v1/documents/$id");
check('deleting answers 200', $status === 200);
check('deleting removes the row and the file', $db->documents === [] && $bucket->objects === []);
[$status] = $call('GET', "/api/v1/documents/$id");
check('a deleted document answers 404', $status === 404);

// What the API refuses
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => ''], 'file' => upload($png, 'a.png')]);
check('an empty title is refused', $status === 400 && $body['code'] === 'title_required');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => str_repeat('x', 201)], 'file' => upload($png, 'a.png')]);
check('a title over 200 characters is refused', $status === 400 && $body['code'] === 'title_too_long');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => str_repeat('é', 201)], 'file' => upload($png, 'a.png')]);
check('a title over 200 accented letters is refused', $status === 400 && $body['code'] === 'title_too_long');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => "ab\xC3\x28"], 'file' => upload($png, 'a.png')]);
check('a title of damaged text is refused', $status === 400 && $body['code'] === 'title_invalid');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'No file']]);
check('a document without a file is refused', $status === 400 && $body['code'] === 'file_required');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Script'], 'file' => upload("<?php echo 1;\n", 'run.php')]);
check('a type that is not allowed is refused, whatever the name says', $status === 415 && $body['code'] === 'type_not_allowed');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Big'], 'file' => upload(str_repeat('a', MAX_FILE_BYTES + 1), 'big.txt')]);
check('a file over 5 MB is refused', $status === 413 && $body['code'] === 'file_too_large');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Big'], 'too_large' => true]);
check('a body that PHP dropped for its size is reported as too large', $status === 413 && $body['code'] === 'file_too_large');
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Empty'], 'file' => upload('', 'empty.txt')]);
check('an empty file is refused', $status === 400 && $body['code'] === 'file_empty');
check('nothing refused was stored', $db->documents === [] && $bucket->objects === []);

[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Path'], 'file' => upload('hello world', '../../etc/passwd.txt')]);
check('a file name is reduced to its last part', $status === 201 && $body['document']['fileName'] === 'passwd.txt');
$call('DELETE', '/api/v1/documents/' . $body['document']['id']);

[$status] = $call('GET', '/api/v1/documents/999');
check('an unknown document answers 404', $status === 404);
[$status] = $call('DELETE', '/api/v1/documents');
check('the collection cannot be deleted', $status === 404);

// A failure on one side never leaves the other side inconsistent
$db->failOnAdd = true;
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Db down'], 'file' => upload($png, 'a.png')]);
check('a database failure answers 503 without the driver text', $status === 503 && !str_contains(json_encode($body), 'SQLSTATE'));
check('the file written before the failure is removed again', $bucket->objects === []);
$db->failOnAdd = false;

$bucket->down = true;
[$status, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Bucket down'], 'file' => upload($png, 'a.png')]);
check('a storage failure answers 502 and writes no row', $status === 502 && $body['code'] === 'storage_unavailable' && $db->documents === []);
$bucket->down = false;
[, $body] = $call('POST', '/api/v1/documents', ['fields' => ['title' => 'Keep'], 'file' => upload($png, 'a.png')]);
$keepId = $body['document']['id'];
$bucket->down = true;
[$status] = $call('DELETE', "/api/v1/documents/$keepId");
check('a delete the bucket refuses keeps the row', $status === 502 && isset($db->documents[$keepId]));
$bucket->down = false;

[$status, $body] = handle('GET', '/api/v1/documents', [], [], null, $withBucket);
check('documents answer 503 when no database is configured', $status === 503 && $body['code'] === 'no_database');
[$status, $body] = handle('POST', '/api/v1/documents', [], [], $withDb, null, ['fields' => ['title' => 'x'], 'file' => upload($png, 'a.png')]);
check('uploading answers 503 when no storage is configured', $status === 503 && $body['code'] === 'no_storage');
[$status] = handle('GET', '/api/v1/documents', [], [], $withDb, null);
check('the list still works without a storage', $status === 200);

// Health of the storage
[$status, $body] = handle('GET', '/api/v1/health', ['storage' => '1'], [], null, $withBucket);
check('health?storage=1 answers 200 with a reachable bucket', $status === 200 && $body['storage']['status'] === 'ok');
$bucket->down = true;
[$status, $body] = handle('GET', '/api/v1/health', ['storage' => '1'], [], null, $withBucket);
check('health?storage=1 answers 503 when the bucket does not answer', $status === 503 && $body['storage']['status'] === 'error');
$bucket->down = false;
[$status, $body] = handle('GET', '/api/v1/health', ['db' => '1', 'storage' => '1'], [], $withDb, null);
check('health?storage=1 answers 503 when no storage is configured', $status === 503 && $body['storage']['status'] === 'not_configured');
[$status, $body] = handle('GET', '/api/v1/health', ['db' => '1', 'storage' => '1'], [], $withDb, $withBucket);
check('health with both checks answers 200 when both work', $status === 200 && $body['database']['status'] === 'ok' && $body['storage']['status'] === 'ok');

// The S3 signature (Signature V4), against the example published in the AWS documentation
check('the signing key matches the AWS example',
    bin2hex(S3Client::signingKey('wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY', '20150830', 'us-east-1', 'iam')) === 'c4afb1cc5771d871763a393e44b703571b55cc28424d1a5e86da6ed3c154a4b9');
check('storage is not configured without its settings', S3Client::fromEnv(['S3_BUCKET' => 'b']) === null);
check('storage is configured with all four settings', S3Client::fromEnv(['S3_ENDPOINT' => 'http://s3:9000', 'S3_BUCKET' => 'b', 'S3_ACCESS_KEY' => 'k', 'S3_SECRET_KEY' => 's']) instanceof S3Client);

exit($failed === 0 ? 0 : 1);
