<?php

declare(strict_types=1);

/** Everything the API reads or writes in the database. tests/run.php replaces it with an in-memory fake. */
final class Store
{
    public function __construct(private readonly PDO $pdo)
    {
    }

    public function visits(): int
    {
        return (int) $this->pdo->query('SELECT COUNT(*) FROM visits')->fetchColumn();
    }

    public function addVisit(): void
    {
        $this->pdo->exec('INSERT INTO visits (created_at) VALUES (NOW())');
    }

    /** Number of migrations applied (table written by bin/migrate.php). */
    public function migrations(): int
    {
        return (int) $this->pdo->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn();
    }

    // ── Documents ────────────────────────────────────────────────────────────────────────

    /** @return list<array<string, mixed>> newest first */
    public function documents(): array
    {
        return $this->pdo->query('SELECT * FROM documents ORDER BY id DESC')->fetchAll(PDO::FETCH_ASSOC);
    }

    /** @return array<string, mixed>|null */
    public function document(int $id): ?array
    {
        $statement = $this->pdo->prepare('SELECT * FROM documents WHERE id = ?');
        $statement->execute([$id]);
        $row = $statement->fetch(PDO::FETCH_ASSOC);

        return $row === false ? null : $row;
    }

    public function addDocument(string $title, string $fileName, string $contentType, int $size, string $key): int
    {
        $statement = $this->pdo->prepare(
            'INSERT INTO documents (title, file_name, content_type, size, s3_key, created_at, updated_at) VALUES (?, ?, ?, ?, ?, NOW(), NOW())',
        );
        $statement->execute([$title, $fileName, $contentType, $size, $key]);

        return (int) $this->pdo->lastInsertId();
    }

    /** Changes the title; when $file is given (name, type, size, key) it replaces the file's data too. */
    public function updateDocument(int $id, string $title, ?array $file = null): void
    {
        if ($file === null) {
            $this->pdo->prepare('UPDATE documents SET title = ?, updated_at = NOW() WHERE id = ?')->execute([$title, $id]);

            return;
        }
        $this->pdo->prepare(
            'UPDATE documents SET title = ?, file_name = ?, content_type = ?, size = ?, s3_key = ?, updated_at = NOW() WHERE id = ?',
        )->execute([$title, $file['name'], $file['type'], $file['size'], $file['key'], $id]);
    }

    public function deleteDocument(int $id): void
    {
        $this->pdo->prepare('DELETE FROM documents WHERE id = ?')->execute([$id]);
    }
}
