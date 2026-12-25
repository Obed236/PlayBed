ALTER TABLE scores ADD COLUMN guest_owner TEXT;
CREATE INDEX IF NOT EXISTS scores_guest_owner ON scores(guest_owner);
CREATE TABLE IF NOT EXISTS account_wallets (
    handle TEXT PRIMARY KEY REFERENCES player_accounts(handle) ON DELETE CASCADE,
    player_token TEXT NOT NULL UNIQUE REFERENCES versus_wallets(player_token)
);
