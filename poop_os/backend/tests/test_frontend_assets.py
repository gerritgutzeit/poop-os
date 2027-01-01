import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.applications import Starlette
from starlette.routing import Mount

from app.db import Database
from app.http import create_ingress_app
from app.repository import Repository
from app.service import Service
from tests.conftest import FakeMqtt, make_settings


def test_frontend_assets_stay_relative_under_ingress_prefix(tmp_path):
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    index = dist / "index.html"
    if not index.is_file():
        pytest.skip("frontend build is not present")
    html = index.read_text(encoding="utf-8")
    assert 'src="/' not in html
    assert 'href="/' not in html
    match = re.search(r"\./assets/(index-[^\"']+\.js)", html)
    assert match
    settings = make_settings(tmp_path, static_dir=dist)
    service = Service(settings, Repository(Database(settings.database_path)), FakeMqtt())
    app = create_ingress_app(settings, service)
    proxy = Starlette(routes=[Mount("/api/hassio_ingress/token", app=app)])
    client = TestClient(proxy)
    page = client.get("/api/hassio_ingress/token/")
    assert page.status_code == 200
    assert "./assets/" in page.text
    asset = client.get(f"/api/hassio_ingress/token/assets/{match.group(1)}")
    assert asset.status_code == 200
    assert "function" in asset.text or "const" in asset.text or asset.headers["content-type"].startswith("text/javascript")
