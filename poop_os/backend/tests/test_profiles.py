import importlib.util
import sqlite3
from pathlib import Path
from uuid import uuid4

import nacl.exceptions
import pytest
from app.db import Database
from app.http import create_guest_app, create_ingress_app
from app.mqtt import publish_profiles
from app.profiles import digest
from app.repository import Repository
from app.service import Service
from fastapi.testclient import TestClient
from tests.conftest import FakeMqtt, auth, event_body, make_settings


def house(path, clock):
    path.mkdir()
    cfg = make_settings(path, public_url="https://guest.example.org")
    s = Service(cfg, Repository(Database(cfg.database_path)), FakeMqtt(), clock)
    app = create_ingress_app(cfg, s)
    return TestClient(app), TestClient(create_guest_app(cfg, s)), app.state.sync


def test_upgrade(tmp_path):
    p = tmp_path / "old.db"
    with sqlite3.connect(p) as c:
        c.executescript(
            (Path(__file__).parents[1] / "app/migrations/001_init.sql").read_text()
        )
        c.executescript(
            "CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT); INSERT INTO schema_migrations VALUES(1,'x');"
        )
        c.execute(
            "INSERT INTO poop_events VALUES(?,?,?,?,?,?,?,?)",
            (str(uuid4()), 10, 20, None, "2026", "2026", "2026", "manual"),
        )
    assert Repository(Database(p)).latest().latitude == 10
    assert Repository(Database(p)).count_since(None) == 1


def test_guests(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    root = "/api/v2/dogs"
    d = local.post(root, json={"name": "Bruno"}).json()["id"]
    path = root + "/" + d

    def issue(n, **kw):
        return local.post(path + "/grants", json={"name": n, **kw}).json()

    key = issue("Cousin")
    w, r = auth(key["writer"]), auth(key["reader"])
    other = auth(issue("Partner", access="all")["reader"])
    body = event_body()
    assert guest.get("/api/v1/setup", headers=r).status_code == 404
    assert guest.get(path + "/data").status_code == 401
    assert guest.get(root + "/main/data", headers=r).status_code == 404
    assert guest.get(path + "/data", headers=w).status_code == 403
    assert guest.post(path + "/events", headers=w, json=body).status_code == 201
    assert guest.post(path + "/events", headers=w, json=body).status_code == 200
    assert guest.post(path + "/events", headers=other, json=body).status_code == 409
    assert local.get("/api/v1/stats").json()["count_total"] == 0
    assert guest.get(path + "/data", headers=r).json()["stats"]["count_total"] == 1
    assert (
        guest.get(path + "/data", headers=other).json()["events"][0]["editable"]
        is False
    )
    stats = issue("Leser", access="stats")
    assert not stats["writer"]
    assert (
        "latitude" not in guest.get(path + "/data", headers=auth(stats["reader"])).text
    )
    uri = path + "/events/" + body["id"]
    assert guest.delete(uri, headers=other).status_code == 404
    assert guest.patch(uri, headers=other, json={"accuracy_m": 3}).status_code == 404
    assert guest.patch(uri, headers=r, json={"accuracy_m": 3}).status_code == 204
    assert guest.delete(uri, headers=r).status_code == 204
    local.delete("/api/v2/grants/" + key["id"])
    assert guest.get(path + "/data", headers=r).status_code == 401
    assert guest.post(path + "/events", headers=w, json=body).status_code == 401


def test_sync(tmp_path, clock):
    spec = importlib.util.spec_from_file_location(
        "relay", Path(__file__).parents[2] / "relay/server.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    a, _, sa = house(tmp_path / "a", clock)
    b, _, sb = house(tmp_path / "b", clock)
    relay = mod.create(
        tmp_path / "relay.db", {sa.key: digest("a"), sb.key: digest("b")}
    )
    ca, cb = TestClient(relay, headers=auth("a")), TestClient(relay, headers=auth("b"))
    assert TestClient(relay).get("/v1/boxes").status_code == 401
    base = "/api/v2/sync"
    for client, key in [(a, sb.key), (b, sa.key)]:
        assert (
            client.post(base + "/peers", json={"key": key, "name": "Home"}).status_code
            == 204
        )
    a.post("/api/v1/poops", json=event_body())
    chan = a.post(base + "/shares", json={"dog": "main", "peer": sb.key}).json()["id"]
    sa.exchange(ca)
    wire = cb.get("/v1/boxes/" + sa.key + "/" + chan).content
    assert b"Hanni" not in wire
    with pytest.raises(nacl.exceptions.CryptoError):
        sb.receive(sa.key, chan, b"AAAA" + wire[4:])
    sb.exchange(cb)

    def incoming():
        return b.get(base).json()["incoming"]

    item = incoming()[0]
    assert (
        item["counts"]["count_total"] == 1 and not item["last"] and not item["points"]
    )
    assert b.get("/api/v1/stats").json()["count_total"] == 0
    published = {}
    publish_profiles(sb.root, published.__setitem__)
    assert not published
    b.put(base + "/incoming/" + chan + "/sensors?enabled=true")
    publish_profiles(sb.root, published.__setitem__)
    assert "count_total" in str(published)
    a.delete(base + "/shares/" + chan)
    sa.exchange(ca)
    sb.exchange(cb)
    sb.receive(sa.key, chan, wire)
    assert not incoming()
    publish_profiles(sb.root, published.__setitem__)
    assert not any(published.values())
    a.post(
        base + "/shares",
        json={
            "dog": "main",
            "peer": sb.key,
            "stats": False,
            "map": "coarse",
            "continuous": True,
        },
    )
    sa.exchange(ca)
    sb.exchange(cb)
    assert incoming()[0]["points"] == [[53.55, 9.99]]
    a.post("/api/v1/poops", json=event_body())
    sa.exchange(ca)
    sb.exchange(cb)
    assert len(incoming()[0]["points"]) == 2 and not incoming()[0]["counts"]


def test_manager_and_rotation(tmp_path, clock):
    cfg = make_settings(
        tmp_path,
        public_url="https://guest.example.org",
        manager="owner",
        enforce_ingress_acl=True,
    )
    s = Service(cfg, Repository(Database(cfg.database_path)), FakeMqtt(), clock)
    app = create_ingress_app(cfg, s)
    local = TestClient(app, client=("172.30.32.2", 1234))
    guest = TestClient(create_guest_app(cfg, s))
    headers = {"X-Remote-User-Id": "owner"}
    assert local.get("/api/v2/sync").status_code == 403
    assert local.get("/api/v2/profiles", headers=headers).json()["manager"]
    assert local.get("/api/v1/setup", headers=headers).status_code == 200
    assert local.post("/api/v2/dogs", json={"name": "Bruno"}).status_code == 403
    assert (
        local.post("/api/v2/dogs", json={"name": "Bruno"}, headers=headers).status_code
        == 200
    )
    old = local.post(
        "/api/v2/dogs/main/grants", json={"name": "Gast"}, headers=headers
    ).json()
    assert (
        guest.post(
            "/api/v2/dogs/main/events", headers=auth(old["writer"]), json=event_body()
        ).status_code
        == 201
    )
    new = local.post("/api/v2/grants/" + old["id"] + "/renew", headers=headers).json()
    assert guest.get("/api/v2/profiles", headers=auth(old["reader"])).status_code == 401
    assert guest.get("/api/v2/dogs/main/data", headers=auth(new["reader"])).json()[
        "events"
    ][0]["editable"]
    assert (
        guest.get(
            "/api/v2/dogs/main/export.json", headers=auth(new["reader"])
        ).status_code
        == 404
    )
    assert local.get("/api/v2/dogs/main/export.csv", headers=headers).status_code == 200
    assert (
        guest.post(
            "/api/v2/dogs/main/events", headers=auth(new["writer"]), content="x" * 5000
        ).status_code
        == 413
    )


def test_private_supervisor_socket(tmp_path, monkeypatch):
    from app import config
    import socket, threading

    path = tmp_path / "supervisor.sock"
    monkeypatch.setattr(config, "SUPERVISOR_SOCKET", path)
    listener = socket.socket(socket.AF_UNIX)
    listener.bind(str(path))
    listener.listen()
    listener.settimeout(4)
    requests = []

    def respond():
        with listener:
            conn, _ = listener.accept()
            with conn:
                requests.append(conn.recv(4096))
                data = b'{"data":{"network":{"8765/tcp":8765}}}'
                conn.sendall(
                    b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: "
                    + str(len(data)).encode()
                    + b"\r\n\r\n"
                    + data
                )

    t = threading.Thread(target=respond)
    t.start()
    assert config._read_host_port("must-not-be-sent", 8765) == 8765
    t.join()
    assert b"authorization" not in requests[0].lower()
