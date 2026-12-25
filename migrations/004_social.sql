CREATE TABLE IF NOT EXISTS player_accounts (
    handle TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    avatar INTEGER NOT NULL CHECK (avatar BETWEEN 0 AND 5)
);
CREATE TABLE IF NOT EXISTS friendships (
    first_handle TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    second_handle TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    sender TEXT NOT NULL,
    accepted INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (first_handle, second_handle),
    CHECK (first_handle <> second_handle)
);
CREATE INDEX IF NOT EXISTS friends_second ON friendships(second_handle);
CREATE TABLE IF NOT EXISTS party_invites (
    recipient TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    sender TEXT NOT NULL REFERENCES player_accounts(handle) ON DELETE CASCADE,
    code TEXT NOT NULL,
    PRIMARY KEY (recipient, sender)
);
