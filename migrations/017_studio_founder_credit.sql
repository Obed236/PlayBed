CREATE TABLE IF NOT EXISTS studio_founder_credit (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    display_name TEXT NOT NULL CHECK (LENGTH(display_name) <= 64),
    published INTEGER NOT NULL DEFAULT 0 CHECK (published IN (0, 1)),
    CHECK (published = 0 OR LENGTH(display_name) > 0)
);
