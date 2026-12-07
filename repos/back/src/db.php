<?php

declare(strict_types=1);

/**
 * Opens the MySQL connection described by DATABASE_URL, e.g. mysql://user:password@db:3306/app
 * (same variable as the real back). The password must be URL-encoded if it has special characters.
 */
function db_connect(array $env): PDO
{
    $url = $env['DATABASE_URL'] ?? '';
    $parts = parse_url($url);
    if ($parts === false || ($parts['scheme'] ?? '') !== 'mysql' || empty($parts['host']) || empty($parts['path'])) {
        throw new RuntimeException('DATABASE_URL must look like mysql://user:password@host:3306/database');
    }

    $dsn = sprintf(
        'mysql:host=%s;port=%d;dbname=%s;charset=utf8mb4',
        $parts['host'],
        $parts['port'] ?? 3306,
        ltrim($parts['path'], '/'),
    );

    return new PDO($dsn, urldecode($parts['user'] ?? ''), urldecode($parts['pass'] ?? ''), [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_TIMEOUT => 3,
    ]);
}
