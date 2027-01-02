import csv
import io
import sqlite3
from pathlib import Path

import pytest

from app.db import Database
from app.mqtt import publish_profiles
from tests.conftest import auth, event_body
from tests.test_friends import accounts  # noqa: F401
from tests.test_profiles import house

HOST = "/api/v2/dogs/main"
EVENTS = HOST + "/events"
MIGRATIONS = Path(__file__).parents[1] / "app/migrations"


def unplaced(**overrides):
    body = event_body(source="manual", **overrides)
    for field in ("latitude", "longitude", "accuracy_m"):
        if field not in overrides:
            del body[field]
    return body


def stored(client):
    return client.get(HOST + "/data").json()["events"]


@pytest.mark.parametrize(
    "fields", [{}, {"latitude": None, "longitude": None, "accuracy_m": None}]
)
def test_create_and_retry_without_location(accounts, fields):
    local, _, _ = accounts
    body = unplaced(**fields)
    assert local.post(EVENTS, json=body).status_code == 201
    retry = local.post(EVENTS, json=body)
    assert retry.status_code == 200 and retry.json()["status"] == "duplicate"
    placed = body | {"latitude": 1, "longitude": 2}
    assert local.post(EVENTS, json=placed).status_code == 409
    [event] = stored(local)
    assert [event[k] for k in ("latitude", "longitude", "accuracy_m")] == [None] * 3
    assert local.get(EVENTS).json()["events"][0]["latitude"] is None
    stats = local.get(HOST + "/stats").json()
    assert stats["stats"]["count_total"] == stats["days"][-1]["count"] == 1
    assert stats["stats"]["last_poop"]["latitude"] is None


def test_located_entry_does_not_match_one_without(accounts):
    local, _, _ = accounts
    body = event_body(source="manual", accuracy_m=None)
    assert local.post(EVENTS, json=body).status_code == 201
    bare = {k: body[k] for k in ("id", "occurred_at", "source")}
    assert local.post(EVENTS, json=bare).status_code == 409


@pytest.mark.parametrize(
    "fields",
    [
        {"latitude": 1},
        {"longitude": 1},
        {"latitude": 1, "longitude": None},
        {"latitude": None, "longitude": 1},
        {"accuracy_m": 5},
        {"latitude": None, "longitude": None, "accuracy_m": 0},
        {"latitude": 91, "longitude": 1},
    ],
)
def test_incomplete_location_is_rejected(accounts, fields):
    local, _, _ = accounts
    response = local.post(EVENTS, json=unplaced(**fields))
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert stored(local) == []


def test_add_location_later(accounts):
    local, _, _ = accounts
    body = unplaced()
    local.post(EVENTS, json=body)
    uri = EVENTS + "/" + body["id"]

    def patch(**fields):
        return local.patch(uri, json=fields).status_code

    assert patch(accuracy_m=5) == 400
    assert patch(latitude=1) == 400
    assert patch(latitude=1, longitude=None) == 400
    assert patch(latitude=None, longitude=1) == 400
    assert patch(occurred_at="2026-11-17T07:00:00Z") == 204
    assert stored(local)[0]["latitude"] is None
    assert patch(latitude=12.5, longitude=-30.25, accuracy_m=5) == 204
    event = stored(local)[0]
    assert (event["latitude"], event["longitude"]) == (12.5, -30.25)
    assert event["accuracy_m"] == 5
    assert patch(latitude=None, longitude=None) == 204
    assert stored(local)[0]["latitude"] == 12.5
    assert patch(latitude=None, longitude=1) == 400


def test_guest_write_key(accounts):
    local, guest, _ = accounts
    grant = local.post(HOST + "/grants", json={"name": "G"}).json()
    body = unplaced()
    for status in (201, 200):
        response = guest.post(EVENTS, json=body, headers=auth(grant["writer"]))
        assert response.status_code == status


def test_older_write_api_still_needs_a_place(world):
    body = unplaced()
    body["source"] = "ios_shortcut"
    path = "/api/v1/poops"
    assert world["external"].post(path, json=body, headers=auth()).status_code == 400
    assert world["ingress"].post(path, json=body).status_code == 400


def test_exports(accounts):
    local, _, _ = accounts
    local.post(EVENTS, json=unplaced())
    assert local.get(HOST + "/export.json").json()[0]["longitude"] is None
    [row] = csv.DictReader(io.StringIO(local.get(HOST + "/export.csv").text))
    assert row["latitude"] == row["longitude"] == row["accuracy_m"] == ""
    assert row["occurred_at"] == "2026-11-17T08:30:00+00:00"


@pytest.mark.parametrize("precision", ["coarse", "exact"])
def test_sync_counts_but_does_not_map(tmp_path, clock, precision):
    a, _, sa = house(tmp_path / "a", clock)
    _, _, sb = house(tmp_path / "b", clock)
    a.post("/api/v2/sync/peers", json={"key": sb.key, "name": "Home"})
    a.post(EVENTS, json=unplaced())
    a.post(EVENTS, json=event_body(latitude=10.5, longitude=20.5))
    share = {"dog": "main", "peer": sb.key, "map": precision}
    key = a.post("/api/v2/sync/shares", json=share).json()["id"]
    with sa.db.connect() as c:
        row = c.execute("SELECT * FROM shares WHERE id=?", (key,)).fetchone()
    snapshot = sa.snapshot(row)
    assert snapshot.points == [(10.5, 20.5)]
    assert snapshot.counts["count_total"] == 2


def test_mqtt_uses_time_and_count(accounts):
    local, _, sync = accounts
    local.post(EVENTS, json=unplaced())
    published = {}
    publish_profiles(sync.root, published.__setitem__)
    assert published["poop_os/main/last_poop"] == "2026-11-17T08:30:00+00:00"
    assert published["poop_os/main/count_total"] == "1"


def test_upgrade_keeps_a_filled_journal(tmp_path):
    path = tmp_path / "old.db"
    when = "2026-03-04T15:00:00+00:00"
    with sqlite3.connect(path) as c:
        c.execute(
            "CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT)"
        )
        for sql in sorted(MIGRATIONS.glob("*.sql"))[:7]:
            c.executescript(sql.read_text())
            c.execute("INSERT INTO schema_migrations VALUES(?,'old')", (int(sql.name[:3]),))
        c.execute("INSERT INTO dogs VALUES('second','Second')")
        c.execute(
            "INSERT INTO grants(id,dog,label,access,editor,expires) VALUES('g','second','G','own',1,1)"
        )
        for i in range(500):
            dog, author = ("second", "g") if i % 2 else ("main", None)
            row = (
                f"id{i // 2}",  # the same IDs exist once per dog
                i / 10,
                -i / 10,
                None if i % 3 else i / 2,
                when,
                "created",
                f"updated{i}",
                "manual" if i % 5 else "ios_shortcut",
                dog,
                author,
            )
            c.execute("INSERT INTO poop_events VALUES(?,?,?,?,?,?,?,?,?,?)", row)
        c.execute("UPDATE sync_state SET revision=77")
        before = c.execute("SELECT * FROM poop_events ORDER BY dog,id").fetchall()
        columns = c.execute("PRAGMA table_info(poop_events)").fetchall()
    c.close()

    for _ in range(2):  # the second start must not change anything
        database = Database(path)
    assert database.migration_versions() == list(range(1, 9))
    with database.connect() as c:
        rows = [tuple(r) for r in c.execute("SELECT * FROM poop_events ORDER BY dog,id")]
        assert rows == before and len(rows) == 500
        after = [tuple(r) for r in c.execute("PRAGMA table_info(poop_events)")]
        # Only NOT NULL on the two coordinates differs. Names, types and primary key stay.
        assert after == [
            (*r[:3], 0, *r[4:]) if r[1] in ("latitude", "longitude") else r
            for r in columns
        ]
        indexes = [r["name"] for r in c.execute("PRAGMA index_list(poop_events)")]
        assert "events_by_dog" in indexes
        assert {r["table"] for r in c.execute("PRAGMA foreign_key_list(poop_events)")} == {
            "dogs",
            "grants",
        }
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
        assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='old_events'").fetchone()
        assert c.execute("SELECT revision FROM sync_state").fetchone()[0] == 77

        def insert(key, lat, lon, accuracy=None, source="manual", dog="main", author=None):
            c.execute(
                "INSERT INTO poop_events VALUES(?,?,?,?,?,?,?,?,?,?)",
                (key, lat, lon, accuracy, when, "c", "u", source, dog, author),
            )

        for broken in (
            {"lat": 1, "lon": None},
            {"lat": None, "lon": 1},
            {"lat": 91, "lon": 1},
            {"lat": 1, "lon": -181},
            {"lat": 1, "lon": 1, "accuracy": -1},
            {"lat": 1, "lon": 1, "source": "other"},
            {"lat": 1, "lon": 1, "dog": "missing"},
            {"lat": 1, "lon": 1, "author": "missing"},
        ):
            with pytest.raises(sqlite3.IntegrityError):
                insert("new", **broken)
        with pytest.raises(sqlite3.IntegrityError):
            insert("id0", 1, 1)
        insert("new", None, None)


def test_failed_upgrade_leaves_the_old_table(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    Database(path)
    with sqlite3.connect(path) as c:
        # Bring back the schema before 008 with one row, then block the copy.
        c.executescript("DROP TABLE poop_events; DELETE FROM schema_migrations WHERE version=8;")
        old = (MIGRATIONS / "002_profiles.sql").read_text()
        start = old.index("CREATE TABLE poop_events(")
        c.executescript(old[start : old.index(");", start) + 2])
        c.execute(
            "INSERT INTO poop_events VALUES('a',1,2,NULL,'t','t','t','manual','main',NULL)"
        )
        c.execute("CREATE TABLE events_by_dog(x)")  # the index name is taken, so 008 fails last
    c.close()
    with pytest.raises(Exception):
        Database(path)
    with sqlite3.connect(path) as c:
        assert c.execute("SELECT id FROM poop_events").fetchall() == [("a",)]
        assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='old_events'").fetchone()
        c.execute("DROP TABLE events_by_dog")
    c.close()
    assert Database(path).migration_versions()[-1] == 8
