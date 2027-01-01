import json
from dataclasses import replace

import httpx
from fastapi.testclient import TestClient

from app.http import create_ingress_app
from app.mqtt import publish_profiles
from tests.conftest import auth, event_body
from tests.test_profiles import house
from tests.test_quick_log import LOG, PAIR, issue, line, pair

DOGS = "/api/v2/dogs"
PROFILES = "/api/v2/profiles"


def toggle(client, path, active=False):
    return client.patch(path + "/status", json={"active": active}).status_code


def remove(client, path, name):
    return client.request("DELETE", path, json={"name": name}).status_code


def test_manager_and_main_protection(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    cfg = replace(sync.root.settings, manager="owner", enforce_ingress_acl=True)
    other = TestClient(
        create_ingress_app(cfg, sync.root), headers={"X-Remote-User-Id": "other"}
    )
    dog = local.post(DOGS, json={"name": "Milo"}).json()["id"]
    path = DOGS + "/" + dog
    grant = local.post(path + "/grants", json={"name": "Guest"}).json()
    guest.headers.update(auth(grant["reader"]))
    for client in (other, guest):
        assert client.get(DOGS).status_code in (403, 404, 405)
        assert toggle(client, path) in (403, 404, 405)
        assert remove(client, path, "Milo") in (403, 404, 405)
    assert toggle(local, DOGS + "/main") == 403
    assert remove(local, DOGS + "/main", "Milo") == 403
    assert toggle(local, DOGS + "/missing") == 404
    assert remove(local, path, "Milo") == 409
    assert local.patch(path + "/status", json={"active": "no"}).status_code >= 400
    assert local.get(DOGS).json()[1]["since"] is None


def test_pause_restore_and_delete_friend(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    local.post(
        "/api/v2/onboarding", json={"name": "Milo", "language": "en"}
    ).raise_for_status()
    grant = local.post(
        "/api/v2/friends", json={"name": "Ada", "dog_name": "Bruno"}
    ).json()
    reader, api = auth(grant["reader"]), auth(grant["api_reader"])
    dog = grant["dog"]
    path = DOGS + "/" + dog
    phone = pair(guest, issue(guest, path + "/devices", reader))
    assert guest.post(LOG, headers=phone, content=line()).text == "QL_OK"
    code = issue(local, path + "/devices")["code"].split()[2]
    topic = "homeassistant/device/poop_os_" + dog + "/config"

    def publish():
        out = {}
        publish_profiles(sync.root, out.__setitem__)
        return out

    before = publish()
    assert toggle(local, path) == 204
    assert toggle(local, path) == 204
    row = local.get(DOGS).json()[1]
    assert row["entries"] == 1 and row["latest"] and row["since"]
    assert row["guest"] == "Ada" and row["guests"] == 1 and row["devices"] == 2
    assert [p["id"] for p in local.get(PROFILES).json()["dogs"]] == ["main"]
    assert local.get(path + "/data").status_code == 404
    assert local.get(path + "/export.json").status_code == 200
    assert local.post(path + "/events", json=event_body()).status_code == 404
    for headers in reader, api:
        assert guest.get(PROFILES, headers=headers).status_code == 401
        assert guest.get(path + "/events", headers=headers).status_code == 401
    assert guest.post(LOG, headers=phone, content=line()).status_code == 401
    assert guest.post(PAIR, headers=auth(code), content="QL1").status_code == 401
    paused = publish()
    assert paused[json.loads(paused[topic])["avty_t"]] == "offline"
    assert "poop_os/" + dog + "/count_total" not in paused
    assert toggle(local, path, True) == 204
    assert publish()[topic] == before[topic]
    assert guest.get(path + "/data", headers=api).json()["stats"]["count_total"] == 1
    assert guest.post(LOG, headers=phone, content=line()).text == "QL_OK"
    assert local.patch(path, json={"name": "Bobby"}).status_code == 204
    assert toggle(local, path) == 204
    assert remove(local, path, "Bruno") == 409
    assert remove(local, path, "Bobby") == 204
    assert publish()[topic] == ""
    assert [d["id"] for d in local.get(DOGS).json()] == ["main"]
    assert guest.post(LOG, headers=phone, content=line()).status_code == 401
    assert guest.get(PROFILES, headers=api).status_code == 401
    with sync.db.connect() as c:
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
        for table in (
            "quick_devices",
            "quick_receipts",
            "grants",
            "friend_access",
            "inactive_dogs",
            "poop_events",
        ):
            assert not c.execute("SELECT * FROM " + table).fetchall()


def test_linked_profiles_are_independent(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    parent = DOGS + "/" + local.post(DOGS, json={"name": "Max"}).json()["id"]
    grant = local.post(
        parent + "/grants", json={"name": "Guest", "dog_limit": 2}
    ).json()
    guest.headers.update(auth(grant["reader"]))
    child, sibling = [
        DOGS + "/" + guest.post(DOGS, json={"name": n}).json()["id"] for n in ("A", "B")
    ]
    guest.post(sibling + "/events", json=event_body()).raise_for_status()
    assert toggle(local, parent) == 204
    assert remove(local, parent, "Max") == 409
    assert guest.get(parent + "/data").status_code == 404
    assert toggle(local, child) == 204
    assert guest.patch(child, json={"name": "New"}).status_code == 404
    profiles = guest.get(PROFILES).json()
    assert [d["name"] for d in profiles["dogs"]] == ["B"]
    assert profiles["dog_count"] == 2
    assert guest.post(DOGS, json={"name": "No free slot"}).status_code == 403
    assert local.get("/api/v2/grants").json()[0]["paused"] == "Max"
    assert remove(local, child, "A") == 204
    assert guest.get(sibling + "/data").json()["stats"]["count_total"] == 1
    assert guest.get(PROFILES).json()["dog_count"] == 1
    assert toggle(local, parent, True) == 204
    assert guest.get(parent + "/data").status_code == 200


def test_pause_skips_sync_but_allows_revocation(tmp_path, clock):
    local, _, sync = house(tmp_path / "a", clock)
    _, _, peer = house(tmp_path / "b", clock)
    dog = local.post(DOGS, json={"name": "Max"}).json()["id"]
    path = DOGS + "/" + dog
    base = "/api/v2/sync"
    local.post(
        base + "/peers", json={"key": peer.key, "name": "Other"}
    ).raise_for_status()
    channel = local.post(
        base + "/shares", json={"dog": dog, "peer": peer.key, "continuous": True}
    ).json()["id"]
    assert toggle(local, path) == 204
    assert remove(local, path, "Max") == 409
    sent = []

    def exchange(req):
        if req.method == "PUT":
            sent.append(req.content)
        return httpx.Response(200, json=[])

    with httpx.Client(
        transport=httpx.MockTransport(exchange), base_url="https://relay.example.org"
    ) as relay:
        sync.exchange(relay)
        assert not sent
        local.delete(base + "/shares/" + channel).raise_for_status()
        assert remove(local, path, "Max") == 409
        sync.exchange(relay)
    assert len(sent) == 1
    assert remove(local, path, "Max") == 204


def test_revoking_during_pause_keeps_access_closed(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    path = DOGS + "/" + local.post(DOGS, json={"name": "Rex"}).json()["id"]
    grant = local.post(path + "/grants", json={"name": "Ben"}).json()
    guest.headers.update(auth(grant["reader"]))
    assert guest.get(path + "/data").status_code == 200
    assert toggle(local, path) == 204
    grant_path = "/api/v2/grants/" + grant["id"]
    assert local.post(grant_path + "/renew").status_code == 404
    assert local.delete(grant_path).status_code == 204
    assert toggle(local, path, True) == 204
    assert guest.get(path + "/data").status_code == 401
    assert local.get(DOGS).json()[1]["guests"] == 0
