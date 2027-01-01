-- One dedicated managed dog per invitation. The read key can be rotated independently.
CREATE TABLE friend_access (
    grant_id TEXT PRIMARY KEY REFERENCES grants(id),
    share_main INTEGER NOT NULL DEFAULT 0 CHECK(share_main IN (0,1)),
    api_hash TEXT UNIQUE
);
