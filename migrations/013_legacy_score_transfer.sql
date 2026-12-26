ALTER TABLE scores ADD COLUMN legacy_transfer_id TEXT;
ALTER TABLE scores ADD COLUMN legacy_transfer_owner TEXT;
CREATE TABLE IF NOT EXISTS legacy_score_transfers (
    id TEXT PRIMARY KEY,
    source_pseudo TEXT NOT NULL,
    target_handle TEXT NOT NULL,
    transferred_count INTEGER NOT NULL,
    transferred_points BIGINT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS scores_legacy_transfer ON scores(legacy_transfer_id);
