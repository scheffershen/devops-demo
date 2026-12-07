-- Documents: one row per uploaded file. The file itself lives in the S3 bucket of the environment, under s3_key;
-- the database keeps what the pages need to list it (title, original name, type, size).
-- A migration is never edited once merged: to change the schema, add 003_….sql.
CREATE TABLE documents (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    size BIGINT UNSIGNED NOT NULL,
    s3_key VARCHAR(255) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL
);
