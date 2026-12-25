CREATE TABLE IF NOT EXISTS ludo_rooms (
    code TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS ludo_expiration ON ludo_rooms(expires_at);
