CREATE TABLE IF NOT EXISTS studio_creator_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    display_label TEXT NOT NULL CHECK (LENGTH(display_label) <= 64),
    bio TEXT NOT NULL CHECK (LENGTH(bio) <= 500)
);
