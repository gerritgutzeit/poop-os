-- Entries logged afterwards may have no known place. SQLite cannot drop NOT NULL, so rebuild the table.
ALTER TABLE poop_events RENAME TO old_events;
CREATE TABLE poop_events(
 id TEXT NOT NULL,
 latitude REAL CHECK(latitude BETWEEN -90 AND 90),
 longitude REAL CHECK(longitude BETWEEN -180 AND 180),
 accuracy_m REAL CHECK(accuracy_m>=0),
 occurred_at TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 source TEXT NOT NULL CHECK(source IN ('ios_shortcut','manual')),
 dog TEXT NOT NULL REFERENCES dogs(id), author TEXT REFERENCES grants(id),
 PRIMARY KEY(dog,id),
 CHECK((latitude IS NULL)=(longitude IS NULL))
);
INSERT INTO poop_events(id,latitude,longitude,accuracy_m,occurred_at,created_at,updated_at,source,dog,author)
 SELECT id,latitude,longitude,accuracy_m,occurred_at,created_at,updated_at,source,dog,author FROM old_events;
DROP TABLE old_events;
CREATE INDEX events_by_dog ON poop_events(dog,occurred_at);
