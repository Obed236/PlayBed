CREATE TABLE IF NOT EXISTS party_rooms (
    code TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS party_expiry ON party_rooms (expires_at);
