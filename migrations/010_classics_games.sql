CREATE TABLE IF NOT EXISTS classics_rooms (
    code TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS classics_room_expiry ON classics_rooms(expires_at);
