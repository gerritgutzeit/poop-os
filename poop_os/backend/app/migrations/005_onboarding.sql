-- Existing databases keep their MQTT identity even when their journal is empty.
CREATE TABLE installation (
    id INTEGER PRIMARY KEY CHECK(id=1),
    legacy INTEGER NOT NULL CHECK(legacy IN (0,1)),
    ready INTEGER NOT NULL CHECK(ready IN (0,1)),
    language TEXT NOT NULL CHECK(language IN ('de','en'))
);
INSERT INTO installation VALUES(1,1,1,'de');
