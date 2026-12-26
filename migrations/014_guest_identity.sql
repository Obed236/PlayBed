CREATE TABLE IF NOT EXISTS guest_players (
    id TEXT PRIMARY KEY,
    pseudo TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    expires_at BIGINT NOT NULL,
    claimed_handle TEXT,
    claimed_at BIGINT
);
CREATE INDEX IF NOT EXISTS guest_players_expiration ON guest_players(expires_at);
CREATE TABLE IF NOT EXISTS guest_scores (
    guest_id TEXT NOT NULL REFERENCES guest_players(id) ON DELETE CASCADE,
    result_id TEXT NOT NULL,
    game TEXT NOT NULL,
    points INTEGER NOT NULL CHECK (points BETWEEN 0 AND 10000),
    created_at TEXT NOT NULL,
    PRIMARY KEY (guest_id, result_id)
);
CREATE INDEX IF NOT EXISTS guest_scores_recent ON guest_scores(guest_id, created_at);
