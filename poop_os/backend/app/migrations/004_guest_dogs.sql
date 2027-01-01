ALTER TABLE grants ADD COLUMN dog_limit INTEGER NOT NULL DEFAULT 0 CHECK(dog_limit BETWEEN 0 AND 10);
CREATE TABLE guest_dogs (
    dog TEXT PRIMARY KEY REFERENCES dogs(id),
    grant_id TEXT NOT NULL REFERENCES grants(id)
);
CREATE INDEX guest_dogs_by_grant ON guest_dogs(grant_id);
