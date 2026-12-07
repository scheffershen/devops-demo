<?php

declare(strict_types=1);

// Walks through the whole documents API of a RUNNING back, against its real database and its real bucket:
// create, list, read, download, change the title, replace the file, delete. Leaves nothing behind.
//
//   php bin/smoke.php http://127.0.0.1        (default)
//
// Used by the job image:build (inside the container under test). Exit code 0 = everything works, 1 = a step failed.

$base = rtrim($argv[1] ?? 'http://127.0.0.1', '/') . '/api/v1';
$failed = 0;

function step(string $name, bool $ok, string $detail = ''): void
{
    global $failed;
    echo ($ok ? 'ok   ' : 'FAIL ') . $name . ($ok || $detail === '' ? '' : " ($detail)") . PHP_EOL;
    if (!$ok) {
        $failed++;
    }
}

/** @return array{0: int, 1: string} status and body */
function call(string $method, string $url, ?array $post = null): array
{
    $curl = curl_init($url);
    curl_setopt_array($curl, [CURLOPT_CUSTOMREQUEST => $method, CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 20]);
    if ($post !== null) {
        curl_setopt($curl, CURLOPT_POSTFIELDS, $post); // an array = multipart/form-data, like a browser form
    }
    $body = (string) curl_exec($curl);
    $status = (int) curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
    curl_close($curl);

    return [$status, $body];
}

function file_to_send(string $content, string $name, string $type): CURLFile
{
    $tmp = tempnam(sys_get_temp_dir(), 'smoke');
    file_put_contents($tmp, $content);

    return new CURLFile($tmp, $type, $name);
}

[$status, $body] = call('GET', "$base/health?db=1&storage=1");
step('the back reaches its database and its bucket', $status === 200, "$status $body");
if ($status !== 200) {
    exit(1);
}

$first = "first version of the file\n";
[$status, $body] = call('POST', "$base/documents", ['title' => 'Smoke test', 'file' => file_to_send($first, 'first.txt', 'text/plain')]);
$id = json_decode($body, true)['document']['id'] ?? 0;
step('a document is created (database row + file in the bucket)', $status === 201 && $id > 0, "$status $body");

[$status, $body] = call('GET', "$base/documents");
$ids = array_column(json_decode($body, true)['documents'] ?? [], 'id');
step('the list shows it', $status === 200 && in_array($id, $ids, true));

[$status, $body] = call('GET', "$base/documents/$id/file");
step('the file comes back from the bucket exactly as it was sent', $status === 200 && $body === $first);

[$status, $body] = call('POST', "$base/documents/$id", ['title' => 'Smoke test, renamed']);
step('the title can be changed', $status === 200 && (json_decode($body, true)['document']['title'] ?? '') === 'Smoke test, renamed');

$second = "second version of the file, a bit longer\n";
[$status] = call('POST', "$base/documents/$id", ['file' => file_to_send($second, 'second.txt', 'text/plain')]);
[, $body] = call('GET', "$base/documents/$id/file");
step('a new file replaces the old one', $status === 200 && $body === $second);

[$status, $body] = call('POST', "$base/documents", ['title' => 'Not allowed', 'file' => file_to_send("<?php echo 1;\n", 'run.php', 'application/x-php')]);
step('a file type that is not allowed is refused', $status === 415, "$status $body");

[$status] = call('DELETE', "$base/documents/$id");
step('the document is deleted', $status === 200);
[$status] = call('GET', "$base/documents/$id");
step('it is gone from the database', $status === 404);

echo $failed === 0 ? "Everything works.\n" : "$failed step(s) failed.\n";
exit($failed === 0 ? 0 : 1);
