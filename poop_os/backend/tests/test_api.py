import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.errors import DatabaseCorruptError
from app.http import create_ingress_app
from app.repository import Repository
from app.schemas import CreateEvent
from app.service import Service
from app.timeutil import seconds_until_next_local_midnight
from tests.conftest import FakeMqtt, FrozenClock, auth, event_body, make_settings


def test_migration_and_quick_check(tmp_path):
    database = Database(tmp_path / "fresh.db")
    assert database.migration_versions() == [1, 2, 3, 4, 5, 6, 7, 8]
    assert database.quick_check() is True


def test_corrupt_database_is_rejected(tmp_path):
    path = tmp_path / "broken.db"
    path.write_bytes(b"this is not a sqlite database")
    with pytest.raises(DatabaseCorruptError):
        Database(path)


def test_create_duplicate_and_conflict(world):
    external = world["external"]
    body = event_body()
    created = external.post("/api/v1/poops", json=body, headers=auth())
    assert created.status_code == 201
    assert created.json()["status"] == "created"
    assert created.json()["event"]["id"] == body["id"]
    assert created.json()["event"]["occurred_at"] == "2026-11-17T08:30:00+00:00"

    again = external.post("/api/v1/poops", json=body, headers=auth())
    assert again.status_code == 200
    assert again.json()["status"] == "duplicate"
    assert again.json()["event"]["latitude"] == created.json()["event"]["latitude"]

    changed = dict(body)
    changed["latitude"] = 53.552
    conflict = external.post("/api/v1/poops", json=changed, headers=auth())
    assert conflict.status_code == 409
    assert conflict.json()["status"] == "conflict"
    assert "event" not in conflict.json()

    listed = world["ingress"].get("/api/v1/poops")
    assert listed.status_code == 200
    assert len(listed.json()["events"]) == 1


def test_validation_bounds(world):
    external = world["external"]
    cases = [
        event_body(latitude=95),
        event_body(longitude=181),
        event_body(id="not-a-uuid"),
        event_body(occurred_at="2026-11-17T08:30:00"),
        event_body(occurred_at="2023-12-31T23:00:00Z"),
        event_body(occurred_at="2026-11-17T12:20:00Z"),
        event_body(source="manual"),
        event_body(accuracy_m=-1),
    ]
    for body in cases:
        response = external.post("/api/v1/poops", json=body, headers=auth())
        assert response.status_code == 400, body
        assert response.json()["error"]["code"] == "validation_error"
        assert "53.5511" not in response.text


def test_future_within_skew_is_accepted(world):
    soon = (world["clock"].now() + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    response = world["external"].post(
        "/api/v1/poops",
        json=event_body(occurred_at=soon),
        headers=auth(),
    )
    assert response.status_code == 201


def test_auth_and_body_limit(world):
    external = world["external"]
    missing = external.post("/api/v1/poops", json=event_body())
    assert missing.status_code == 401
    wrong = external.post("/api/v1/poops", json=event_body(), headers=auth("nope"))
    assert wrong.status_code == 401
    huge = {"id": str(uuid4()), "blob": "x" * 5000}
    limited = external.post("/api/v1/poops", json=huge, headers=auth())
    assert limited.status_code == 413


def test_external_surface_is_write_only(world):
    external = world["external"]
    body = event_body()
    assert external.post("/api/v1/poops", json=body, headers=auth()).status_code == 201
    assert external.get("/api/v1/poops").status_code == 404
    assert external.get(f"/api/v1/poops/{body['id']}").status_code == 404
    assert external.patch(f"/api/v1/poops/{body['id']}", json={"latitude": 1, "longitude": 2}).status_code == 404
    assert external.delete(f"/api/v1/poops/{body['id']}").status_code == 404
    assert external.get("/api/v1/export.json").status_code == 404
    assert external.get("/api/v1/export.csv").status_code == 404
    assert external.get("/api/v1/setup").status_code == 404
    assert external.get("/api/v1/stats").status_code == 404
    health = external.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "database": "ok", "mqtt": "connected"}
    assert "latitude" not in health.text


def test_parallel_same_uuid_is_one_row(world):
    payload = CreateEvent.model_validate(event_body())

    def send():
        return world["service"].create(payload, {"ios_shortcut"})

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: send(), range(8)))
    statuses = sorted(status for status, _event in results)
    assert statuses[0] == "created"
    assert statuses[1:] == ["duplicate"] * 7
    assert len(world["repository"].list_events()) == 1


def test_parallel_conflict_keeps_one_row(world):
    base = event_body()

    def send(index):
        body = dict(base)
        body["latitude"] = 53.5 + index / 1000
        payload = CreateEvent.model_validate(body)
        return world["service"].create(payload, {"ios_shortcut"})

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(send, range(6)))
    assert sum(1 for status, _event in results if status == "created") == 1
    assert all(status in {"created", "conflict"} for status, _event in results)
    assert len(world["repository"].list_events()) == 1


def test_last_event_follows_occurred_at(world):
    service = world["service"]
    earlier_insert = Service(
        world["settings"],
        world["repository"],
        world["mqtt"],
        FrozenClock(datetime(2026, 11, 17, 11, 0, tzinfo=timezone.utc)),
    )
    first = event_body(occurred_at="2026-11-17T10:00:00Z")
    second = event_body(occurred_at="2026-11-17T07:00:00Z")
    earlier_insert.create(CreateEvent.model_validate(first), {"ios_shortcut"})
    service.create(CreateEvent.model_validate(second), {"ios_shortcut"})
    stats = service.stats()
    assert stats["last_poop"]["occurred_at"] == "2026-11-17T10:00:00+00:00"
    assert stats["last_poop"]["id"] == first["id"]


def test_today_across_dst(world):
    service = world["service"]
    spring_now = datetime(2026, 3, 29, 12, 0, tzinfo=timezone.utc)
    service.clock = FrozenClock(spring_now)
    spring_rows = [
        "2026-03-28T22:30:00Z",
        "2026-03-28T23:30:00Z",
        "2026-03-29T01:30:00Z",
    ]
    for occurred in spring_rows:
        service.create(
            CreateEvent.model_validate(event_body(occurred_at=occurred)),
            {"ios_shortcut"},
        )
    stats = service.stats()
    assert stats["count_today"] == 2
    assert stats["count_total"] == 3

    fall_now = datetime(2026, 10, 25, 12, 0, tzinfo=timezone.utc)
    service.clock = FrozenClock(fall_now)
    for occurred in (
        "2026-10-24T21:30:00Z",
        "2026-10-24T22:30:00Z",
        "2026-10-25T00:30:00Z",
        "2026-10-25T01:30:00Z",
    ):
        service.create(
            CreateEvent.model_validate(event_body(occurred_at=occurred)),
            {"ios_shortcut"},
        )
    stats = service.stats()
    assert stats["count_today"] == 3
    assert stats["count_total"] == 7


def test_patch_and_delete_recompute_stats(world):
    ingress = world["ingress"]
    created = ingress.post("/api/v1/poops", json=event_body(source="manual", occurred_at="2026-11-17T08:00:00Z"))
    assert created.status_code == 201
    event_id = created.json()["event"]["id"]
    other = ingress.post("/api/v1/poops", json=event_body(source="manual", occurred_at="2026-11-16T08:00:00Z"))
    assert other.status_code == 201
    before = ingress.get("/api/v1/stats").json()
    assert before["count_today"] == 1
    assert before["count_total"] == 2

    patched = ingress.patch(
        f"/api/v1/poops/{event_id}",
        json={"occurred_at": "2026-11-15T09:00:00+01:00", "accuracy_m": None},
    )
    assert patched.status_code == 200
    after_patch = ingress.get("/api/v1/stats").json()
    assert after_patch["count_today"] == 0
    assert after_patch["last_poop"]["id"] == other.json()["event"]["id"]
    assert after_patch["revision"] != before["revision"]

    removed = ingress.delete(f"/api/v1/poops/{other.json()['event']['id']}")
    assert removed.status_code == 204
    assert removed.content == b""
    final = ingress.get("/api/v1/stats").json()
    assert final["count_total"] == 1
    assert final["last_poop"]["occurred_at"] == "2026-11-15T08:00:00+00:00"


def test_mqtt_failure_keeps_the_row(world):
    world["mqtt"].fail = True
    response = world["external"].post("/api/v1/poops", json=event_body(), headers=auth())
    assert response.status_code == 201
    assert world["mqtt"].calls == 1
    assert len(world["repository"].list_events()) == 1


def test_export_contains_coordinates_and_timestamps(world):
    body = event_body(latitude=53.55111234, longitude=9.99371234, accuracy_m=8.54)
    assert world["ingress"].post("/api/v1/poops", json=body).status_code == 201
    exported = world["ingress"].get("/api/v1/export.json")
    assert exported.status_code == 200
    row = exported.json()[0]
    assert row["latitude"] == round(53.55111234, 7)
    assert row["longitude"] == round(9.99371234, 7)
    assert row["occurred_at"] == "2026-11-17T08:30:00+00:00"
    assert row["accuracy_m"] == 8.5
    csv_export = world["ingress"].get("/api/v1/export.csv")
    assert csv_export.status_code == 200
    assert "latitude,longitude" in csv_export.text
    assert "53.5511123" in csv_export.text
    assert "2026-11-17T08:30:00+00:00" in csv_export.text


def test_ingress_acl_allows_only_supervisor(tmp_path, clock):
    settings = make_settings(tmp_path, supervisor_token="supervisor-secret", enforce_ingress_acl=True)
    database = Database(settings.database_path)
    service = Service(settings, Repository(database), FakeMqtt(), clock)
    app = create_ingress_app(settings, service)
    outsider = TestClient(app, client=("172.30.33.5", 1234))
    assert outsider.get("/api/v1/stats").status_code == 403
    assert outsider.get("/api/v1/health").status_code == 200
    supervisor = TestClient(app, client=("172.30.32.2", 1234))
    assert supervisor.get("/api/v1/stats").status_code == 403
    setup = supervisor.get("/api/v1/setup")
    assert setup.status_code == 403


def test_health_503_when_database_fails(world):
    class Broken:
        def ping(self):
            import sqlite3

            raise sqlite3.OperationalError("disk I/O")

        def list_events(self, *args, **kwargs):
            raise sqlite3.OperationalError("disk I/O")

    world["service"].repository = Broken()
    response = world["external"].get("/api/v1/health")
    assert response.status_code == 503


def test_database_error_on_create_returns_500(world):
    import sqlite3

    class BrokenRepo:
        def insert_or_existing(self, event):
            raise sqlite3.OperationalError("locked")

    world["service"].repository = BrokenRepo()
    response = world["external"].post("/api/v1/poops", json=event_body(), headers=auth())
    assert response.status_code == 500
    assert "locked" not in response.text


def test_example_shortcut_payload_is_accepted():
    example = json.loads(Path(__file__).resolve().parents[2].joinpath("shortcuts/example-event.json").read_text())
    parsed = CreateEvent.model_validate(example)
    assert str(parsed.id) == example["id"]
    assert parsed.source == "ios_shortcut"


def test_midnight_span_uses_zoneinfo():
    zone = ZoneInfo("Europe/Berlin")
    now = datetime(2026, 3, 29, 0, 30, tzinfo=zone)
    target = datetime(2026, 3, 30, 0, 0, tzinfo=zone)
    assert seconds_until_next_local_midnight(now, zone) == pytest.approx((target - now).total_seconds(), abs=1)


def test_token_file_is_created_when_option_is_empty(tmp_path, monkeypatch):
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
    monkeypatch.setenv("HANNI_DATA_DIR", str(tmp_path))
    from app.config import load_settings

    first = load_settings()
    assert (tmp_path / "api_token").is_file()
    second = load_settings()
    assert first.api_token == second.api_token
    assert first.timezone == "Europe/Berlin"
