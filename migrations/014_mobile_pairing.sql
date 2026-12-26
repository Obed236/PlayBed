CREATE TABLE IF NOT EXISTS mobile_pairings (
    challenge TEXT PRIMARY KEY,
    expires_at BIGINT NOT NULL,
    handle TEXT,
    auth_version INTEGER
);
CREATE INDEX IF NOT EXISTS mobile_pairing_expiry ON mobile_pairings(expires_at);
