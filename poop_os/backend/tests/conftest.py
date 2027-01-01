from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Database
from app.http import create_external_app, create_ingress_app
from app.repository import Repository
from app.service import Clock, Service


class FrozenClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


class FakeMqtt:
    def __init__(self) -> None:
        self.calls = 0
        self.fail = False
        self._state = "connected"

    def publish_states(self) -> None:
        self.calls += 1
        if self.fail:
            raise RuntimeError("broker down")

    def state(self) -> str:
        return self._state


def make_settings(tmp_path, **overrides) -> Settings:
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    values = dict(
        data_dir=data,
        database_path=data / "hanni_poop_map.db",
        timezone="Europe/Berlin",
        log_level="warning",
        api_token="test-token",
        ingress_port=8099,
        external_port=8765,
        supervisor_token=None,
        static_dir=None,
        enforce_ingress_acl=False,
        host_port=None,
        mqtt_host=None,
        mqtt_port=None,
        mqtt_username=None,
        mqtt_password=None,
        mqtt_ssl=False,
    )
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def clock():
    return FrozenClock(datetime(2026, 11, 17, 12, 0, tzinfo=timezone.utc))


@pytest.fixture
def world(tmp_path, clock):
    settings = make_settings(tmp_path)
    database = Database(settings.database_path)
    repository = Repository(database)
    mqtt = FakeMqtt()
    service = Service(settings, repository, mqtt, clock)
    return {
        "settings": settings,
        "database": database,
        "repository": repository,
        "mqtt": mqtt,
        "service": service,
        "ingress": TestClient(create_ingress_app(settings, service)),
        "external": TestClient(create_external_app(settings, service)),
        "clock": clock,
    }


def event_body(**overrides):
    body = {
        "id": str(uuid4()),
        "latitude": 53.5511,
        "longitude": 9.9937,
        "accuracy_m": 8.5,
        "occurred_at": "2026-11-17T08:30:00Z",
        "source": "ios_shortcut",
    }
    body.update(overrides)
    return body


def auth(token="test-token"):
    return {"Authorization": f"Bearer {token}"}
