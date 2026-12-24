CREATE TABLE IF NOT EXISTS av_rooms (
    code TEXT PRIMARY KEY,
    creator_token TEXT NOT NULL,
    status TEXT NOT NULL,
    turn_index INTEGER NOT NULL,
    current_kind TEXT,
    current_prompt TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS av_players (
    player_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    name TEXT NOT NULL,
    is_adult INTEGER NOT NULL,
    player_order INTEGER NOT NULL,
    joined_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS av_answers (
    room_code TEXT PRIMARY KEY,
    player_token TEXT NOT NULL,
    player_name TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    response_text TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS av_used_prompts (
    room_code TEXT NOT NULL,
    prompt TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS av_preferences (
    player_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    daring INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_accounts (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'admin',
    permissions_json TEXT NOT NULL DEFAULT '[]',
    active INTEGER NOT NULL DEFAULT 1,
    created_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_logs (
    id TEXT PRIMARY KEY,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_av_overrides (
    source_key TEXT PRIMARY KEY,
    bucket TEXT NOT NULL,
    source_index INTEGER NOT NULL,
    prompt TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_av_custom (
    id TEXT PRIMARY KEY,
    bucket TEXT NOT NULL,
    prompt TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_player_links (
    admin_key TEXT PRIMARY KEY,
    player_pseudo TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_question_overrides (
    source_key TEXT PRIMARY KEY,
    game TEXT NOT NULL,
    source_index INTEGER NOT NULL,
    question TEXT NOT NULL,
    options_json TEXT,
    answer TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_game_overrides (
    slug TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    emoji TEXT NOT NULL,
    tag TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_announcements (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    kind TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    starts_at TEXT,
    ends_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_player_notes (
    pseudo TEXT PRIMARY KEY,
    note TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_reports (
    id TEXT PRIMARY KEY,
    reporter_pseudo TEXT,
    target_type TEXT,
    target_value TEXT,
    reason TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS admin_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_blocked_pseudos (
    pseudo TEXT PRIMARY KEY,
    reason TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_questions (
    id TEXT PRIMARY KEY,
    game TEXT NOT NULL,
    question TEXT NOT NULL,
    options_json TEXT,
    answer TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scores (
    pseudo TEXT NOT NULL,
    game TEXT NOT NULL,
    points INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS im_rooms (
    code TEXT PRIMARY KEY,
    creator_token TEXT NOT NULL,
    visibility TEXT NOT NULL,
    status TEXT NOT NULL,
    max_players INTEGER NOT NULL,
    impostor_count INTEGER NOT NULL,
    round_no INTEGER NOT NULL,
    secret_word TEXT,
    category TEXT,
    winner TEXT,
    result_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS im_players (
    player_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT,
    alive INTEGER NOT NULL,
    player_order INTEGER NOT NULL,
    joined_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS im_clues (
    clue_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    round_no INTEGER NOT NULL,
    player_token TEXT NOT NULL,
    clue TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS im_votes (
    vote_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    round_no INTEGER NOT NULL,
    voter_token TEXT NOT NULL,
    target_token TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS im_messages (
    message_token TEXT PRIMARY KEY,
    room_code TEXT NOT NULL,
    player_token TEXT NOT NULL,
    name TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS security_rate_limits (
    bucket_key TEXT PRIMARY KEY,
    window_start INTEGER NOT NULL,
    hits INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS web_sessions (
    sid TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_report_decisions (
    report_id TEXT PRIMARY KEY,
    admin_message TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS versus_wallets (
    player_token TEXT PRIMARY KEY,
    pseudo TEXT NOT NULL,
    balance INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS versus_matches (
    id TEXT PRIMARY KEY,
    game TEXT NOT NULL,
    creator_token TEXT NOT NULL,
    creator_name TEXT NOT NULL,
    opponent_token TEXT,
    opponent_name TEXT,
    stake INTEGER NOT NULL,
    status TEXT NOT NULL,
    creator_score INTEGER,
    opponent_score INTEGER,
    winner_name TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    finished_at TEXT
);
