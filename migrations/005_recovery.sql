ALTER TABLE player_accounts ADD COLUMN recovery_hash TEXT;
ALTER TABLE player_accounts ADD COLUMN auth_version INTEGER NOT NULL DEFAULT 1;
