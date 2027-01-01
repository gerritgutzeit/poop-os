from concurrent.futures import ThreadPoolExecutor

from tests.conftest import auth, event_body
from tests.test_profiles import house
from tests.test_quick_log import LOG, issue, line, pair


def test_guest_dogs(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    dogs = "/api/v2/dogs"
    main = dogs + "/main"
    seed = event_body()
    assert local.post(main + "/events", json=seed).status_code == 201
    grant = local.post(
        main + "/grants",
        json={"name": "Test", "access": "all", "editor": False, "dog_limit": 1},
    ).json()
    key = auth(grant["reader"])
    other = auth(local.post(main + "/grants", json={"name": "Other"}).json()["reader"])
    other_dog = local.post(dogs, json={"name": "Hidden"}).json()["id"]
    assert guest.post(dogs, headers=other, json={"name": "Blocked"}).status_code == 403
    assert not grant["writer"]
    (event,) = guest.get(main + "/data", headers=key).json()["events"]
    assert event["id"] == seed["id"] and not event["editable"]
    assert (
        guest.post(main + "/events", json=event_body(), headers=key).status_code == 403
    )
    assert guest.delete(main + "/events/" + seed["id"], headers=key).status_code == 403
    assert (
        guest.patch(
            main + "/events/" + seed["id"], json={"accuracy_m": 3}, headers=key
        ).status_code
        == 403
    )
    assert guest.patch(main, headers=key, json={"name": "Blocked"}).status_code == 403
    assert (
        guest.post(main + "/devices", headers=key, json={"name": "Blocked"}).status_code
        == 403
    )
    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(
                lambda _: guest.post(dogs, json={"name": "Bruno"}, headers=key),
                range(3),
            )
        )
    assert sorted(r.status_code for r in results) == [200, 403, 403]
    dog = next(r.json()["id"] for r in results if r.status_code == 200)
    mine = dogs + "/" + dog
    profiles = guest.get("/api/v2/profiles", headers=key).json()["dogs"]
    assert [p["id"] for p in profiles] == ["main", dog]
    assert (
        not profiles[0]["editor"] and profiles[1]["managed"] and profiles[1]["editor"]
    )
    assert guest.get(dogs + "/" + other_dog + "/data", headers=key).status_code == 404
    assert guest.get(mine + "/data", headers=other).status_code == 404
    assert guest.patch(mine, headers=other, json={"name": "Blocked"}).status_code == 403
    assert guest.patch(mine, headers=key, json={"name": "Max"}).status_code == 204
    assert (
        guest.post(mine + "/events", headers=key, json=event_body()).status_code == 201
    )
    host = event_body()
    assert local.post(mine + "/events", json=host).status_code == 201
    assert (
        guest.patch(
            mine + "/events/" + host["id"], headers=key, json={"accuracy_m": 3}
        ).status_code
        == 204
    )
    assert guest.delete(mine + "/events/" + host["id"], headers=key).status_code == 204
    device = pair(guest, issue(guest, mine + "/devices", key))
    uri = "/api/v2/grants/" + grant["id"]
    assert (
        local.patch(
            uri, json={"access": "stats", "editor": False, "dog_limit": 0}
        ).status_code
        == 204
    )
    assert guest.get(main + "/data", headers=key).json()["events"] == []
    assert guest.post(LOG, headers=device, content=line()).text == "QL_OK"
    assert len(guest.get(mine + "/data", headers=key).json()["events"]) == 2
    new = local.post(uri + "/renew").json()
    assert guest.post(LOG, headers=device, content=line()).status_code == 401
    assert guest.get(mine + "/data", headers=key).status_code == 401
    key = auth(new["reader"])
    assert guest.get(mine + "/data", headers=key).status_code == 200
    assert local.delete(uri).status_code == 204
    assert guest.get(mine + "/data", headers=key).status_code == 401
    assert len(local.get(mine + "/data").json()["events"]) == 2


def test_rights_downgrade(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    main = "/api/v2/dogs/main"
    grant = local.post(main + "/grants", json={"name": "Test"}).json()
    key = auth(grant["reader"])
    device = pair(guest, issue(guest, main + "/devices", key))
    uri = "/api/v2/grants/" + grant["id"]
    assert guest.patch(uri, headers=key, json={"dog_limit": 2}).status_code == 404
    assert (
        local.patch(
            uri, json={"access": "all", "editor": False, "dog_limit": 1}
        ).status_code
        == 204
    )
    assert guest.post(LOG, headers=device, content=line()).status_code == 401
    assert (
        guest.post(
            main + "/events", headers=auth(grant["writer"]), json=event_body()
        ).status_code
        == 401
    )
    assert (
        guest.post("/api/v2/dogs", headers=key, json={"name": "Rex"}).status_code == 200
    )


def test_quota_only_keeps_read_only(tmp_path, clock):
    local, guest, _ = house(tmp_path / "a", clock)
    grant = local.post(
        "/api/v2/dogs/main/grants",
        json={"name": "Test", "access": "all", "editor": False},
    ).json()
    assert (
        local.patch("/api/v2/grants/" + grant["id"], json={"dog_limit": 1}).status_code
        == 204
    )
    data = guest.get("/api/v2/profiles", headers=auth(grant["reader"])).json()
    assert data["dog_limit"] == 1 and not data["editor"] and data["access"] == "all"
