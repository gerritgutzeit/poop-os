CREATE TABLE dogs(id TEXT PRIMARY KEY, name TEXT NOT NULL);
INSERT INTO dogs VALUES('main','Hanni');
CREATE TABLE grants(
 id TEXT PRIMARY KEY, dog TEXT NOT NULL REFERENCES dogs(id), label TEXT NOT NULL,
 access TEXT NOT NULL, editor INTEGER NOT NULL, writer TEXT UNIQUE, reader TEXT UNIQUE,
 expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0
);
ALTER TABLE poop_events RENAME TO old_events;
CREATE TABLE poop_events(
 id TEXT NOT NULL,
 latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 accuracy_m REAL CHECK(accuracy_m>=0),
 occurred_at TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 source TEXT NOT NULL CHECK(source IN ('ios_shortcut','manual')),
 dog TEXT NOT NULL REFERENCES dogs(id), author TEXT REFERENCES grants(id),
 PRIMARY KEY(dog,id)
);
INSERT INTO poop_events SELECT *, 'main', NULL FROM old_events;
DROP TABLE old_events;
CREATE INDEX events_by_dog ON poop_events(dog,occurred_at);
CREATE TABLE identity(id INTEGER PRIMARY KEY CHECK(id=1), secret BLOB NOT NULL);
CREATE TABLE peers(id TEXT PRIMARY KEY, label TEXT NOT NULL);
CREATE TABLE shares(
 id TEXT PRIMARY KEY, peer TEXT NOT NULL REFERENCES peers(id), dog TEXT NOT NULL REFERENCES dogs(id),
 policy TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0, pending TEXT, fingerprint TEXT, sent_at INTEGER,
 revoked INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE received(
 id TEXT PRIMARY KEY, peer TEXT NOT NULL REFERENCES peers(id), revision INTEGER NOT NULL,
 data TEXT, etag TEXT, sensors INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE published(id TEXT PRIMARY KEY);
