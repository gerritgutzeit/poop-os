import hashlib
import sqlite3
import time
from pathlib import Path

import pytest
from app.constants import SUPERVISOR_IP
from app.db import Database
from app.http import create_external_app, create_guest_app, create_ingress_app
from app.repository import Repository
from app.service import Service
from fastapi.testclient import TestClient
from tests.conftest import FakeMqtt, auth, event_body, make_settings
from tests.test_profiles import house

from relay.server import LIMIT, Mailbox, create_app

BASE = "/api/v2/sync"
HOST = BASE + "/server"
BOX = "/v1/boxes"
URL = "https://sync.example.org"


def host(path, clock, **kw):
    path.mkdir(exist_ok=True)
    cfg = make_settings(
        path, **{"public_url": "https://guest.example.org", "relay_host_url": URL, **kw}
    )
    root = Service(cfg, Repository(Database(cfg.database_path)), FakeMqtt(), clock)
    app = create_ingress_app(cfg, root)
    return TestClient(app, client=(SUPERVISOR_IP, 8192)), app.state.sync


def add_peer(client, key):
    assert (
        client.post(BASE + "/peers", json={"name": "Test", "key": key}).status_code
        == 204
    )


def server_switch(client, enabled=True):
    assert client.put(HOST, json={"enabled": enabled}).status_code == 204


@pytest.mark.parametrize(
    ("config", "mode"),
    [
        ({"relay_host_url": ""}, "off"),
        ({"relay_host_url": "", "relay_url": URL, "relay_token": "a"}, "client"),
        ({"relay_url": URL, "relay_token": "a"}, "invalid"),
        ({"relay_host_url": "http://sync.example.org"}, "invalid"),
        ({"relay_host_url": "https://guest.example.org:443"}, "invalid"),
        ({"relay_host_url": "https://sync.example.org:wrong"}, "invalid"),
        ({"relay_host_url": "https://sync.example.org:65536"}, "invalid"),
        ({"relay_host_url": "https://sync.example.org/guest"}, "invalid"),
        ({"relay_host_url": "https://user:pw@example.org"}, "invalid"),
        ({"enforce_ingress_acl": True}, "invalid"),
    ],
)
def test_host_requires_explicit_configuration(tmp_path, clock, config, mode):
    client, sync = host(tmp_path, clock, **config)
    assert sync.mode == mode and sync.mail is None
    assert not (tmp_path / "data/poop-sync.db").exists()
    assert client.put(HOST, json={"enabled": True}).status_code in (403, 409)


def test_admin_isolation(tmp_path, clock):
    client, sync = host(tmp_path, clock, manager="owner", enforce_ingress_acl=True)
    relay = TestClient(create_app(sync.mail))
    cfg = sync.root.settings
    for test in (
        TestClient(create_guest_app(cfg, sync.root)),
        TestClient(create_external_app(cfg, sync.root)),
        relay,
    ):
        assert test.put(HOST, json={"enabled": True}).status_code == 404
        assert test.get(BASE).status_code == 404
        assert test.post(HOST + "/households/" + "a" * 64).status_code == 404
    assert client.get(BOX).status_code == 404
    for path in (
        "/",
        "/openapi.json",
        "/docs",
        "/api/v1/setup",
        "/quick-log.shortcut",
        "/api/v2/profiles",
    ):
        assert relay.get(path).status_code == 404
    assert (
        client.put(
            HOST, json={"enabled": True}, headers={"X-Remote-User-Id": "viewer"}
        ).status_code
        == 403
    )
    client.headers["X-Remote-User-Id"] = "owner"
    assert (
        client.put(
            HOST, json={"enabled": True}, headers={"Sec-Fetch-Site": "cross-site"}
        ).status_code
        == 403
    )
    assert client.get(BASE).json()["server"] == {
        "mode": "host",
        "enabled": False,
        "url": URL,
        "members": [],
    }
    server_switch(client)
    assert client.post(HOST + "/households/" + "b" * 64).status_code == 404
    assert relay.get(BOX).status_code == 401


def test_local_and_remote_households(tmp_path, clock):
    a, sa = host(tmp_path / "a", clock)
    b, _, sb = house(tmp_path / "b", clock)
    add_peer(a, sb.key)
    add_peer(b, sa.key)
    endpoint = HOST + "/households/" + sb.key
    assert a.post(endpoint).status_code == 409
    server_switch(a)
    policy = {
        "peer": sb.key,
        "dog": "main",
        "continuous": True,
        "last": True,
        "map": "coarse",
    }
    assert a.post(BASE + "/shares", json=policy).status_code == 403
    invite = a.post(endpoint)
    assert invite.headers["cache-control"] == "no-store" and invite.json()["url"] == URL
    token = invite.json()["token"]
    assert (
        token not in a.get(BASE).text
        and token.encode() not in Path(sa.mail.path).read_bytes()
    )
    assert a.post(endpoint).status_code == 409
    assert a.delete(BASE + "/peers/" + sb.key).status_code == 409
    # The host, enablement and credential survive a real restart.
    a, again = host(tmp_path / "a", clock)
    assert again.key == sa.key and again.configured
    sa = again
    relay = TestClient(create_app(sa.mail), headers=auth(token))
    assert relay.get(BOX).json() == []
    assert relay.get(BOX).headers["x-poop-household"] == sb.key
    assert a.get(BASE).json()["server"]["members"][0]["last_used"]
    assert a.post("/api/v1/poops", json=event_body()).status_code == 201
    assert a.get(BASE).json()["outgoing"] == []
    channel = a.post(BASE + "/shares", json=policy).json()["id"]
    a.post(BASE + "/run")
    assert a.get(BASE).json()["last_ok"]
    wire = relay.get(f"{BOX}/{sa.key}/{channel}").content
    assert len(wire) > 100 and b"53.55" not in wire
    sb.exchange(relay)
    data = b.get(BASE).json()["incoming"][0]
    assert (
        data["points"] == [[53.55, 9.99]]
        and data["last"]
        and data["counts"]["count_total"] == 1
    )
    assert b.get("/api/v1/stats").json()["count_total"] == 0
    assert (
        b.post(BASE + "/shares", json={"peer": sa.key, "dog": "main"}).status_code
        == 200
    )
    sb.exchange(relay)
    sa.tick()
    assert a.get(BASE).json()["incoming"][0]["counts"]["count_total"] == 0
    server_switch(a, False)
    assert relay.get(BOX).status_code == 503
    a.post("/api/v1/poops", json=event_body())
    sa.tick()
    assert b.get(BASE).json()["incoming"][0]["counts"]["count_total"] == 1
    server_switch(a)
    new = a.post(endpoint + "?rotate=true").json()["token"]
    assert token != new and relay.get(BOX).status_code == 401
    relay.headers.update(auth(new))
    sa.tick()
    sb.exchange(relay)
    assert b.get(BASE).json()["incoming"][0]["counts"]["count_total"] == 2
    assert a.delete(BASE + "/shares/" + channel).status_code == 204
    sa.tick()
    sb.exchange(relay)
    assert not b.get(BASE).json()["incoming"]
    assert a.post(BASE + "/shares", json=policy).status_code == 200
    sa.tick()
    assert a.delete(endpoint).status_code == 204
    assert relay.get(BOX).status_code == 401
    assert not a.get(BASE).json()["outgoing"]
    with sqlite3.connect(sa.mail.path) as c:
        assert c.execute("SELECT COUNT(*) FROM boxes").fetchone()[0] == 0
    relay.headers.update(auth(a.post(endpoint).json()["token"]))
    sa.tick()
    assert relay.get(BOX).json() == []


def test_container_access_and_limits(tmp_path):
    mail = Mailbox(tmp_path / "messages.db")
    a, b, c = "a" * 64, "b" * 64, "c" * 64
    aa, bb, cc = [
        TestClient(create_app(mail), headers=auth(mail.issue(x))) for x in (a, b, c)
    ]
    channel = "1" * 32
    path = f"{BOX}/{b}/{channel}"
    assert aa.put(path, content=b"").status_code == 400
    assert aa.put(path, content=b"x" * (LIMIT + 1)).status_code == 413
    assert aa.put(path, content=b"message").status_code == 204
    assert cc.get(f"{BOX}/{a}/{channel}").status_code == 404
    assert bb.get(f"{BOX}/{a}/{channel}").content == b"message"
    assert bb.put(path, content=b"no").status_code == 404
    assert aa.get(BOX).json() == []
    with sqlite3.connect(mail.path) as db:
        db.execute("UPDATE boxes SET updated=0")
    assert not bb.get(BOX).json()


def test_standalone_upgrade_preserves_post_and_token(tmp_path):
    path = tmp_path / "relay.db"
    a, b, channel = "1" * 64, "2" * 64, "a" * 32
    with sqlite3.connect(path) as old:
        old.execute(
            "CREATE TABLE boxes(sender TEXT, recipient TEXT, channel TEXT, envelope TEXT, updated INTEGER, PRIMARY KEY(sender,recipient,channel))"
        )
        old.execute(
            "INSERT INTO boxes VALUES(?,?,?,?,?)",
            (a, b, channel, "legacy", int(time.time())),
        )
    hashed = hashlib.sha256(b"old-token").hexdigest()
    mail = Mailbox(path)
    mail.import_allowlist({a: "b" * 64, b: hashed})
    mail = Mailbox(path)
    assert mail.index(hashed) == (
        b,
        [dict(sender=a, channel=channel, etag=hashlib.sha256(b"legacy").hexdigest())],
    )
    assert mail.get(a, channel, hashed) == b"legacy"
