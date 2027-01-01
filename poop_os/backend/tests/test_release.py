from pathlib import Path
import sqlite3

import pytest
from app.config import load_settings
from app.db import Database
from fastapi import FastAPI
from fastapi.testclient import TestClient
from relay.server import RequestBudget


def test_new_database_and_legacy_location(tmp_path, monkeypatch):
    monkeypatch.setenv("POOP_OS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("HANNI_DATA_DIR", str(tmp_path / "unused"))
    monkeypatch.delenv("SUPERVISOR_TOKEN", raising=False)
    current = tmp_path / "poop_os.db"
    previous = tmp_path / "hanni_poop_map.db"
    assert load_settings().database_path == current
    fresh = Database(current)
    assert dict(fresh.installation()) == dict(id=1, ready=0, legacy=0, language="en")
    with sqlite3.connect(previous) as old:
        old.executescript(
            (Path(__file__).parents[1] / "app/migrations/001_init.sql").read_text()
        )
        old.executescript(
            "CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT); INSERT INTO schema_migrations VALUES(1,'x');"
        )
    with pytest.raises(RuntimeError, match="Two journals"):
        load_settings()
    current.rename(tmp_path / "other.db")
    assert load_settings().database_path == previous
    assert Database(previous).installation()["legacy"]
    assert not current.exists()


def test_public_api_budget(monkeypatch):
    app = FastAPI()
    app.add_middleware(RequestBudget, limit=2)
    client = TestClient(app)
    assert client.get("/v1/example").status_code == 404
    assert client.get("/api/v2/profiles").status_code == 404
    response = client.get("/v1/example", headers={"X-Forwarded-For": "192.0.2.1"})
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
    assert client.get("/").status_code == 404
