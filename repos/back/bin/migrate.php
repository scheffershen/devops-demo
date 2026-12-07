<?php

declare(strict_types=1);

// Applies the SQL files of migrations/ that the database has not received yet, in file-name order.
// Each applied file is recorded in the table schema_migrations, so running it again does nothing.
//
//   php bin/migrate.php             apply what is pending
//   php bin/migrate.php --pending   print the NUMBER of pending migrations on stdout, change nothing
//
// The deployment runs it in a throwaway container of the NEW image, before the new back starts.
// Exit codes: 0 done, 1 a migration failed, 2 no database configured or unreachable.

require __DIR__ . '/../src/db.php';

$env = getenv();
$onlyCount = in_array('--pending', $argv, true);

if (($env['DATABASE_URL'] ?? '') === '') {
    fwrite(STDERR, "DATABASE_URL is not set: nothing to migrate.\n");
    exit(2);
}

// The database container may still be starting: wait for it (up to 90 s).
$pdo = null;
for ($try = 1; $try <= 45; $try++) {
    try {
        $pdo = db_connect($env);
        break;
    } catch (Throwable) {
        fwrite(STDERR, "waiting for the database ($try/45)\n");
        sleep(2);
    }
}
if ($pdo === null) {
    fwrite(STDERR, "the database does not answer.\n");
    exit(2);
}

// A database that never received a migration has no schema_migrations table yet: nothing is applied.
try {
    $applied = $pdo->query('SELECT version FROM schema_migrations')->fetchAll(PDO::FETCH_COLUMN);
} catch (PDOException) {
    $applied = [];
}

$files = glob(__DIR__ . '/../migrations/*.sql') ?: [];
sort($files);
$pending = array_values(array_filter($files, static fn (string $f): bool => !in_array(basename($f, '.sql'), $applied, true)));

if ($onlyCount) {
    echo count($pending) . PHP_EOL;
    exit(0);
}

if ($pending === []) {
    echo 'Nothing to migrate: the database is up to date (' . count($applied) . " applied).\n";
    exit(0);
}

$pdo->exec('CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(191) NOT NULL PRIMARY KEY, applied_at DATETIME NOT NULL)');

foreach ($pending as $file) {
    $version = basename($file, '.sql');
    try {
        // One statement per ";" at the end of a line.
        foreach (preg_split('/;\s*(\r?\n|$)/', (string) file_get_contents($file)) as $statement) {
            if (trim($statement) !== '') {
                $pdo->exec($statement);
            }
        }
        $record = $pdo->prepare('INSERT INTO schema_migrations (version, applied_at) VALUES (?, NOW())');
        $record->execute([$version]);
        echo "applied $version\n";
    } catch (Throwable $e) {
        fwrite(STDERR, "migration $version failed: " . $e->getMessage() . "\n");
        exit(1);
    }
}
echo count($pending) . " migration(s) applied.\n";
