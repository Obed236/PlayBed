CREATE TABLE IF NOT EXISTS primary_admin_credential (
    slot INTEGER PRIMARY KEY CHECK (slot = 1),
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL
);
