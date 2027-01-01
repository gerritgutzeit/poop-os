CREATE TABLE quick_devices (
    id TEXT PRIMARY KEY,
    dog TEXT NOT NULL REFERENCES dogs(id),
    grant_id TEXT REFERENCES grants(id),
    name TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    paired_at INTEGER,
    last_used INTEGER,
    revoked_at INTEGER,
    pairing_hash TEXT UNIQUE,
    token_hash TEXT UNIQUE,
    CHECK (pairing_hash IS NULL OR token_hash IS NULL)
);
CREATE INDEX quick_devices_by_dog ON quick_devices(dog,grant_id);
-- Keep receipts across owner edits/deletions: a delayed retry must never recreate an event.
CREATE TABLE quick_receipts (
    device TEXT NOT NULL REFERENCES quick_devices(id),
    event_id TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    PRIMARY KEY (device,event_id)
);
