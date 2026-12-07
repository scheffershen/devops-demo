-- First table of the demo: one row per visit of the home page.
-- A migration is never edited once merged: to change the schema, add 002_….sql.
CREATE TABLE visits (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    created_at DATETIME NOT NULL
);
