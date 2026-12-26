CREATE TABLE IF NOT EXISTS player_blocks (
    blocker TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    blocked TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    created_at BIGINT NOT NULL,
    PRIMARY KEY (blocker, blocked),
    CHECK (blocker <> blocked)
);
CREATE INDEX IF NOT EXISTS player_blocks_blocked ON player_blocks(blocked);
