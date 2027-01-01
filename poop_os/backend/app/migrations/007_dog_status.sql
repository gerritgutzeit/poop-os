-- Existing profiles stay active. Keeping status separate preserves the profile wire format.
CREATE TABLE inactive_dogs (
    dog TEXT PRIMARY KEY NOT NULL REFERENCES dogs(id) ON DELETE CASCADE CHECK(dog != 'main'),
    since INTEGER NOT NULL
);
CREATE VIEW active_dogs AS SELECT id,name FROM dogs WHERE id NOT IN (SELECT dog FROM inactive_dogs);
