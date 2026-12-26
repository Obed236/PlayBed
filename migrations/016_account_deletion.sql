CREATE TABLE IF NOT EXISTS deleted_player_handles (
    handle_digest TEXT PRIMARY KEY,
    completed_day TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deleted_game_totals (
    game TEXT PRIMARY KEY,
    games_played BIGINT NOT NULL,
    total_points BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS account_erasure_key (
    slot INTEGER PRIMARY KEY CHECK (slot = 1),
    key_value TEXT NOT NULL
);
