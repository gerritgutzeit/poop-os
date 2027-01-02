import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
from app.http import create_guest_app, create_ingress_app
from app.quick_log import DOWNLOAD, MAX_QUEUE
from fastapi.testclient import TestClient
from tests.conftest import auth
from tests.test_profiles import house

DEVICES = "/api/v2/dogs/main/devices"
PAIR = "/api/v2/quick-log/pair"
LOG = "/api/v2/quick-log/events"
DATA = "/api/v2/dogs/main/data"
NAME = {"name": "My iPhone"}


def line():
    return f"{uuid4()}|2026-11-17T09:30:00+01:00|52,1234567|13.98"


def issue(client, path=DEVICES, headers=None):
    r = client.post(path, headers=headers, json=NAME)
    assert r.status_code == 201
    d = r.json()
    assert d["code"].startswith("QL1 https://guest.example.org p1_")
    assert r.headers["cache-control"] == "no-store"
    assert 0 < d["expires_at"] - d["now"] <= 600
    return d


def pair(guest, d):
    r = guest.post(PAIR, headers=auth(d["code"].split()[2]), content="QL1")
    assert r.status_code == 200 and re.fullmatch("d1_[A-Za-z0-9_-]{43}", r.text)
    assert r.headers["cache-control"] == "no-store"
    return auth(r.text)


def test_quick_setup(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    d = issue(local)
    secret = d["code"].split()[2]
    assert local.post(PAIR, headers=auth(secret)).status_code == 404
    assert guest.post(LOG, headers=auth(secret), content=line()).status_code == 401
    assert guest.get(DEVICES, headers=auth(secret)).status_code == 401
    with ThreadPoolExecutor(4) as pool:
        results = list(
            pool.map(lambda _: guest.post(PAIR, headers=auth(secret)), range(4))
        )
    assert sorted(r.status_code for r in results) == [200, 401, 401, 401]
    token = next(r.text for r in results if r.status_code == 200)
    key = auth(token)
    assert guest.post(PAIR, headers=key).status_code == 401
    assert local.get(DATA).json()["events"] == []
    for path in [DEVICES, DATA, "/api/v2/profiles"]:
        assert guest.get(path, headers=key).status_code == 401
    listing = local.get(DEVICES)
    assert secret not in listing.text and token not in listing.text
    device = listing.json()["items"][0]
    assert device["status"] == "active" and not device["last_used"]
    with sync.db.connect() as c:
        row = dict(c.execute("select * from quick_devices").fetchone())
        assert (
            row["pairing_hash"] is None
            and token not in str(row)
            and secret not in str(row)
        )
    other = pair(guest, issue(local))
    assert local.delete(DEVICES + "/" + d["id"]).status_code == 204
    assert guest.post(LOG, headers=key, content=line()).status_code == 401
    assert guest.post(LOG, headers=other, content=line()).text == "QL_OK"
    devices = local.get(DEVICES).json()["items"]
    assert devices[1]["status"] == "revoked"
    assert devices[0]["status"] == "active" and devices[0]["last_used"]


def test_pending(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    d = issue(local)
    with sync.db.connect() as c, c:
        c.execute("UPDATE quick_devices SET expires_at=1")
    assert guest.post(PAIR, headers=auth(d["code"].split()[2])).status_code == 401
    assert local.get(DEVICES).json()["items"][0]["status"] == "expired"
    d = issue(local)
    assert local.delete(DEVICES + "/" + d["id"]).status_code == 204
    assert guest.post(PAIR, headers=auth(d["code"].split()[2])).status_code == 401
    assert local.post(DEVICES, json={"name": "  "}).status_code == 400
    for _ in range(20):
        issue(local)
    assert local.post(DEVICES, json=NAME).status_code == 409


def test_queue(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    key = pair(guest, issue(local))

    def post(body):
        return guest.post(LOG, content=body, headers=key)

    a, b, c = line(), line(), line()
    payload = "QL1\r\n" + a + "\n" + b
    for bad in [
        "",
        "QL1",
        b"\xff",
        a + "|main",
        a.replace("52,", "100,"),
        a.rsplit("|", 2)[0] + "||",
        a.rsplit("|", 1)[0] + "|",
        a.rsplit("|", 2)[0],
        a.replace("+01:00", ""),
        a.replace("2026", "2029"),
    ]:
        assert post(bad).status_code == 400
    assert post("x" * (MAX_QUEUE + 1)).status_code == 413
    assert post(payload + "\ninvalid").status_code == 400
    assert local.get(DATA).json()["events"] == []
    before = local.get(DATA).json()["stats"]["revision"]
    assert post(payload).text == "QL_OK"
    assert post(payload).text == "QL_OK"
    assert post(c + "\n" + a.replace("13.98", "14.50")).status_code == 409
    data = local.get(DATA).json()
    assert len(data["events"]) == 2 and data["stats"]["revision"] != before
    assert data["events"][0]["latitude"] == 52.1234567
    assert data["events"][0]["source"] == "ios_shortcut"
    assert (
        local.delete("/api/v2/dogs/main/events/" + a.split("|")[0]).status_code == 204
    )
    assert post(payload).text == "QL_OK"
    assert len(local.get(DATA).json()["events"]) == 1
    assert post("\n".join(line() for _ in range(70))).text == "QL_OK"
    assert len(local.get(DATA).json()["events"]) == 71


@pytest.mark.parametrize("end", ["revoke", "renew", "expire"])
def test_scoped_guest(tmp_path, clock, end):
    local, guest, sync = house(tmp_path / "a", clock)
    dog = local.post("/api/v2/dogs", json={"name": "Bruno"}).json()["id"]
    path = "/api/v2/dogs/" + dog

    def grant(**kw):
        return local.post(path + "/grants", json={"name": "Test", **kw}).json()

    g = grant()
    manage = auth(g["reader"])
    alt = auth(grant()["reader"])
    devices = path + "/devices"
    for h in [
        auth(g["writer"]),
        auth(grant(editor=False)["reader"]),
        auth(grant(access="stats")["reader"]),
    ]:
        assert guest.post(devices, headers=h, json=NAME).status_code == 403
    assert guest.post(DEVICES, headers=manage, json=NAME).status_code == 403
    owner = issue(local, devices)
    d = issue(guest, devices, manage)
    assert len(guest.get(devices, headers=manage).json()["items"]) == 1
    assert guest.get(devices, headers=alt).json()["items"] == []
    assert guest.delete(devices + "/" + d["id"], headers=alt).status_code == 404
    assert guest.delete(devices + "/" + owner["id"], headers=manage).status_code == 404
    key = pair(guest, d)
    assert guest.post(LOG, headers=key, content=line()).text == "QL_OK"
    assert local.get(DATA).json()["events"] == []
    assert guest.get(path + "/data", headers=alt).json()["events"] == []
    assert guest.get(path + "/data", headers=manage).json()["events"][0]["editable"]
    pending = issue(guest, devices, manage)
    uri = "/api/v2/grants/" + g["id"]
    if end == "expire":
        with sync.db.connect() as c, c:
            c.execute("UPDATE grants SET expires=1 WHERE id=?", (g["id"],))
    elif end == "renew":
        assert local.post(uri + "/renew").status_code == 200
    else:
        assert local.delete(uri).status_code == 204
    assert guest.post(LOG, headers=key, content=line()).status_code == 401
    assert guest.post(PAIR, headers=auth(pending["code"].split()[2])).status_code == 401
    rows = local.get(devices).json()["items"]
    assert [r["status"] for r in rows] == [
        "expired" if end == "expire" else "revoked"
    ] * 2 + ["pending"]


def test_download_and_disabled(world):
    static = Path(__file__).parents[2] / "frontend/public"
    settings = replace(world["settings"], static_dir=static)
    for create in (create_guest_app, create_ingress_app):
        c = TestClient(create(settings, world["service"]))
        data = c.get("/quick-log.shortcut")
        assert (
            data.content.startswith(b"AEA1")
            and data.content == (static / DOWNLOAD).read_bytes()
        )
        assert DOWNLOAD in data.headers["content-disposition"]
        assert c.post(PAIR).status_code == 404
    assert world["ingress"].get(DEVICES).json()["enabled"] is False
    assert world["ingress"].post(DEVICES, json=NAME).status_code == 403
    assert world["external"].get("/quick-log.shortcut").status_code == 404
    assert world["external"].post(LOG).status_code == 404


def test_ingress_manager_only(world):
    from app.constants import SUPERVISOR_IP
    from app.service import Service

    cfg = replace(
        world["settings"],
        public_url="https://guest.example.org",
        manager="admin",
        enforce_ingress_acl=True,
    )
    s = Service(cfg, world["repository"], world["mqtt"], world["clock"])
    app = create_ingress_app(cfg, s)
    local = TestClient(app, client=(SUPERVISOR_IP, 8130))
    reader = {"X-Remote-User-Id": "viewer"}
    d = issue(local, headers={"X-Remote-User-Id": "admin"})
    assert local.get(DEVICES, headers=reader).status_code == 403
    assert local.post(DEVICES, json=NAME, headers=reader).status_code == 403
    assert local.delete(DEVICES + "/" + d["id"], headers=reader).status_code == 403
    assert local.get(DEVICES).status_code == 403
    assert (
        TestClient(app).get(DEVICES, headers={"X-Remote-User-Id": "admin"}).status_code
        == 403
    )


def test_generic_template():
    import hashlib
    import json
    import plistlib
    import runpy

    root = Path(__file__).parents[2]
    directory = root / "shortcuts"
    workflow = runpy.run_path(str(directory / "build_quick_log.py"))["build"]()
    answers = workflow["WFWorkflowImportQuestions"]
    assert (
        len(answers) == 1
        and answers[0]["ActionIndex"] == 0
        and not answers[0]["DefaultValue"]
    )
    assert (
        workflow["WFWorkflowActions"][0]["WFWorkflowActionParameters"][
            answers[0]["ParameterKey"]
        ]
        == ""
    )
    assert not re.search(
        r"https?://[a-zA-Z0-9]|[pd]1_[a-zA-Z0-9_-]{43}", repr(workflow)
    )
    serialized = plistlib.dumps(workflow, fmt=plistlib.FMT_BINARY)
    hashes = json.loads((directory / "checksums.json").read_text())
    assert hashes["template"] == hashlib.sha256(serialized).hexdigest()
    assert (
        hashes["signed"]
        == hashlib.sha256(
            (root / "frontend/public" / DOWNLOAD).read_bytes()
        ).hexdigest()
    )
