CREATE INDEX IF NOT EXISTS idx_scores_pseudo_date ON scores (pseudo, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scores_game_date ON scores (game, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scores_date ON scores (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON web_sessions (expires_at);
