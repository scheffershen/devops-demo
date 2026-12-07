<?php

declare(strict_types=1);

require __DIR__ . '/../src/app.php';
require __DIR__ . '/../src/db.php';
require __DIR__ . '/../src/Store.php';
require __DIR__ . '/../src/S3Client.php';

$env = getenv();
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';

// Each connection is opened only by the routes that need it, and only if it is configured.
$connect = ($env['DATABASE_URL'] ?? '') !== '' ? static fn (): Store => new Store(db_connect($env)) : null;
$s3 = S3Client::fromEnv($env);
$storage = $s3 !== null ? static fn (): S3Client => $s3 : null;

// The form fields: multipart/form-data and urlencoded arrive in $_POST, a JSON body is decoded here.
$fields = $_POST;
if (str_starts_with($_SERVER['CONTENT_TYPE'] ?? '', 'application/json')) {
    $decoded = json_decode((string) file_get_contents('php://input'), true);
    $fields = is_array($decoded) ? $decoded : [];
}
$request = [
    'fields' => $fields,
    'file' => $_FILES['file'] ?? null,
    // PHP drops the whole body when it is bigger than post_max_size: no field, no file, but a Content-Length.
    'too_large' => $method === 'POST' && $_POST === [] && $_FILES === [] && (int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 0
        && str_starts_with($_SERVER['CONTENT_TYPE'] ?? '', 'multipart/form-data'),
];

[$status, $body] = handle($method, $path, $_GET, $env, $connect, $storage, $request);

http_response_code($status);
if ($body instanceof Download) {
    // Always a download, never displayed by the browser: an uploaded file must not run as a page of this site.
    header('Content-Type: ' . $body->type);
    header('Content-Disposition: attachment; filename="' . addcslashes($body->name, '"\\') . '"; filename*=UTF-8\'\'' . rawurlencode($body->name));
    header('X-Content-Type-Options: nosniff');
    header('Content-Length: ' . strlen($body->content));
    echo $body->content;

    return;
}
header('Content-Type: application/json');
echo json_encode($body);
