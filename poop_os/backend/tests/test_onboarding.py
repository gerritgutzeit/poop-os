import hashlib
import json
import plistlib
import runpy
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
from app.constants import (
    AVAILABILITY_TOPIC,
    DISCOVERY_TOPIC,
    STATE_LAST,
    STATE_TODAY,
    STATE_TOTAL,
    SUPERVISOR_IP,
)
from app.db import Database
from app.http import create_guest_app, create_ingress_app
from app.mqtt import PROFILE_AVAILABILITY, MqttRuntime
from app.repository import Repository
from app.service import Service
from fastapi.testclient import TestClient
from tests.conftest import make_settings
from tests.test_mqtt import FakeClient

SETUP = "/api/v2/onboarding"
PROFILES = "/api/v2/profiles"
FIRST = {"name": "Milo", "language": "en"}


def setup_app(cfg, clock):
    runtime = MqttRuntime(cfg)
    service = Service(cfg, Repository(Database(cfg.database_path)), runtime, clock)
    runtime.profiles = service
    runtime.set_snapshot(service.mqtt_snapshot)
    broker = FakeClient()
    runtime.start(broker)
    runtime.handle_connect(0)
    return TestClient(create_ingress_app(cfg, service)), broker


def test_manager_only(world, clock):
    cfg = replace(world["settings"], manager="owner", enforce_ingress_acl=True)
    service = Service(cfg, world["repository"], world["mqtt"], clock)
    client = TestClient(create_ingress_app(cfg, service), client=(SUPERVISOR_IP, 1234))
    reader = {"X-Remote-User-Id": "reader"}
    assert client.get(PROFILES, headers=reader).json()["onboarding"]
    assert client.get(PROFILES, headers=reader).json()["dogs"] == []
    assert client.post(SETUP, json=FIRST, headers=reader).status_code == 403
    assert client.post(SETUP, json=FIRST).status_code == 403
    assert (
        TestClient(create_guest_app(cfg, service)).post(SETUP, json=FIRST).status_code
        == 404
    )
    assert world["external"].post(SETUP, json=FIRST).status_code == 404
    owner = {"X-Remote-User-Id": "owner"}
    for extra in [{"language": "fr"}, {"name": " "}, {"manager": "x"}]:
        assert client.post(SETUP, json=FIRST | extra, headers=owner).status_code == 400
    assert client.post(SETUP, json=FIRST, headers=owner).status_code == 204
    assert client.get(PROFILES, headers=reader).status_code == 403
    for route in [
        "/api/v1/poops",
        "/api/v1/export.csv",
        "/api/v2/dogs/main/data",
        "/api/v2/sync",
    ]:
        assert client.get(route, headers=reader).status_code == 403
        assert client.get(route, headers=owner).status_code == 200


def test_concurrent_setup(world):
    local = world["ingress"]
    with ThreadPoolExecutor(3) as pool:
        result = list(
            pool.map(
                lambda name: local.post(SETUP, json=dict(FIRST, name=name)),
                ["A", "B", "C"],
            )
        )
    assert sorted(x.status_code for x in result) == [204, 409, 409]
    winner = next(i for i, r in enumerate(result) if r.status_code == 204)
    assert local.get(PROFILES).json()["dogs"] == [{"id": "main", "name": "ABC"[winner]}]


@pytest.mark.parametrize("language", ["de", "en"])
def test_new_profile_and_mqtt(tmp_path, clock, language):
    cfg = make_settings(tmp_path, mqtt_host="localhost")
    client, broker = setup_app(cfg, clock)
    assert client.get(PROFILES).json()["onboarding"]
    assert broker.will == (PROFILE_AVAILABILITY, "offline", True)
    assert not any(topic.endswith("/config") for topic, _, _ in broker.published)
    client, broker = setup_app(cfg, clock)
    assert client.get(PROFILES).json()["onboarding"]
    assert client.post(SETUP, json=dict(FIRST, language=language)).status_code == 204
    topic = "homeassistant/device/poop_os_main/config"

    def payload():
        assert "hanni" not in repr(broker.published).lower()
        return json.loads([v for k, v, _ in broker.published if k == topic][-1])

    before = payload()
    assert before["dev"]["name"] == "Milo"
    assert before["cmps"]["count_today"]["name"] == (
        "Today" if language == "en" else "Heute"
    )
    assert set(before["cmps"]) == {"last_poop", "count_total", "count_today"}
    assert client.patch("/api/v2/dogs/main", json={"name": "Bella"}).status_code == 204
    after = payload()
    assert after["dev"]["name"] == "Bella" and before["cmps"] == after["cmps"]
    client, broker = setup_app(cfg, clock)
    profile = client.get(PROFILES).json()
    assert not profile["onboarding"] and profile["language"] == language
    assert profile["dogs"] == [{"id": "main", "name": "Bella"}]
    assert client.post(SETUP, json=FIRST).status_code == 409
    assert payload() == after


@pytest.mark.parametrize("filled", [False, True])
def test_040_upgrade_keeps_profile_and_entities(tmp_path, clock, filled):
    cfg = make_settings(tmp_path, mqtt_host="localhost")
    folder = Path(__file__).parents[1] / "app/migrations"
    with sqlite3.connect(cfg.database_path) as c:
        c.execute(
            "CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT)"
        )
        for n in range(1, 5):
            c.executescript(next(folder.glob(f"{n:03d}_*.sql")).read_text())
            c.execute("INSERT INTO schema_migrations VALUES(?, 'old')", (n,))
        if filled:
            c.execute(
                "INSERT INTO poop_events(id,latitude,longitude,occurred_at,created_at,updated_at,source,dog) VALUES('a',1,2,'2026-03-04T15:00:00+00:00','x','x','manual','main')"
            )
        c.execute("INSERT INTO dogs VALUES('two','Max')")
        c.execute(
            "INSERT INTO quick_devices(id,dog,name,created_at,expires_at,paired_at,token_hash) VALUES('phone','main','iPhone',1,2,1,'test')"
        )
    client, broker = setup_app(cfg, clock)
    result = client.get(PROFILES).json()
    assert not result["onboarding"] and result["language"] == "de"
    assert result["dogs"] == [
        {"id": "main", "name": "Hanni"},
        {"id": "two", "name": "Max"},
    ]
    assert client.post(SETUP, json=FIRST).status_code == 409
    assert (
        client.get("/api/v2/dogs/main/devices").json()["items"][0]["status"] == "active"
    )
    data = {topic: value for topic, value, _ in broker.published}
    assert broker.will == (AVAILABILITY_TOPIC, "offline", True)
    assert data[STATE_TOTAL] == str(int(filled))
    assert STATE_LAST in data and STATE_TODAY in data
    assert "homeassistant/device/poop_os_main/config" not in data
    discovery = json.loads(data[DISCOVERY_TOPIC])
    assert discovery["dev"]["ids"] == "hanni_poop_map"
    assert {v["default_entity_id"] for v in discovery["cmps"].values()} == {
        "sensor.hanni_last_poop",
        "sensor.hanni_poop_count_today",
        "sensor.hanni_poop_count_total",
    }


def test_english_shortcut(world):
    root = Path(__file__).parents[2]
    source = root / "shortcuts"
    signed = (root / "frontend/public/POOP-OS-Quick-Log-EN.shortcut").read_bytes()
    checks = json.loads((source / "checksums.json").read_text())
    workflow = runpy.run_path(str(source / "build_quick_log.py"))["build"]("en")
    assert (
        hashlib.sha256(plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY)).hexdigest()
        == checks["template_en"]
    )
    assert (
        signed.startswith(b"AEA1")
        and hashlib.sha256(signed).hexdigest() == checks["signed_en"]
    )
    settings = replace(world["settings"], static_dir=root / "frontend/public")
    for create in (create_guest_app, create_ingress_app):
        c = TestClient(create(settings, world["service"]))
        assert c.get("/quick-log-en.shortcut").content == signed
