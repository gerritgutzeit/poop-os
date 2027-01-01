CREATE TABLE IF NOT EXISTS poop_events (
    id TEXT PRIMARY KEY,
    latitude REAL NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude REAL NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    accuracy_m REAL CHECK (accuracy_m IS NULL OR accuracy_m >= 0),
    occurred_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('ios_shortcut', 'manual'))
);

CREATE INDEX IF NOT EXISTS idx_poop_events_occurred_at ON poop_events (occurred_at);

CREATE TABLE IF NOT EXISTS sync_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    revision INTEGER NOT NULL
);

INSERT OR IGNORE INTO sync_state (id, revision) VALUES (1, 0);
