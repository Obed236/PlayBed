CREATE TABLE IF NOT EXISTS ludo_chat (
    code TEXT PRIMARY KEY REFERENCES ludo_rooms(code) ON DELETE CASCADE,
    state TEXT NOT NULL,
    expires_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS ludo_chat_expiration ON ludo_chat(expires_at);
