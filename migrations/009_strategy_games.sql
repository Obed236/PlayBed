CREATE TABLE IF NOT EXISTS strategy_rooms (
    code TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS strategy_room_expiry ON strategy_rooms(expires_at);
CREATE TABLE IF NOT EXISTS strategy_limits (
    bucket TEXT PRIMARY KEY,
    window_start BIGINT NOT NULL,
    hits INTEGER NOT NULL
);
