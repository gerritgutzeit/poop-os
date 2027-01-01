import plistlib
import time
from pathlib import Path

import pytest

from app import signer
from app.profiles import digest
from tests.conftest import auth, event_body
from tests.test_profiles import house
from tests.test_quick_log import LOG, PAIR, line, pair

FRIENDS = "/api/v2/friends"
PROFILES = "/api/v2/profiles"
DOGS = "/api/v2/dogs"
GRANTS = "/api/v2/grants/"
HOST = DOGS + "/main"
BODY = {"name": "Ada", "dog_name": "Bobby"}


def create(local, **extra):
    r = local.post(FRIENDS, json=BODY | extra)
    assert r.status_code == 201
    assert r.headers["cache-control"] == "no-store"
    return r.json()


@pytest.fixture
def accounts(tmp_path, clock):
    local, guest, sync = house(tmp_path / "a", clock)
    assert (
        local.post(
            "/api/v2/onboarding", json={"name": "Private", "language": "en"}
        ).status_code
        == 204
    )
    return local, guest, sync


def test_private_by_default(accounts):
    local, guest, sync = accounts
    assert guest.post(FRIENDS, json=BODY).status_code == 404
    assert local.post(FRIENDS, json=BODY | {"dog": "main"}).status_code == 400
    assert local.post(FRIENDS, json=BODY | {"dog_name": " "}).status_code == 400
    assert len(local.get(PROFILES).json()["dogs"]) == 1
    grant = create(local)
    key = auth(grant["reader"])
    read = auth(grant["api_reader"])
    path = DOGS + "/" + grant["dog"]
    for token in key, read:
        me = guest.get(PROFILES, headers=token).json()
        assert [d["id"] for d in me["dogs"]] == [grant["dog"]]
        assert me["dogs"][0]["managed"] == (token == key)
        assert me["editor"] == (token == key)
        assert guest.get(HOST + "/data", headers=token).status_code in (403, 404)
        assert guest.post(DOGS, json={"name": "No"}, headers=token).status_code == 403
    assert guest.patch(path, json={"name": "Ben"}, headers=key).status_code == 204
    assert guest.get(PROFILES, headers=read).json()["dogs"][0]["name"] == "Ben"
    seed = event_body()
    assert local.post(path + "/events", json=seed).status_code == 201
    assert (
        guest.get(path + "/data", headers=read).json()["events"][0]["editable"] is False
    )
    assert (
        guest.get(path + "/data", headers=key).json()["events"][0]["editable"] is True
    )
    assert guest.get(path + "/devices", headers=read).status_code == 403
    assert (
        guest.post(path + "/events", headers=read, json=event_body()).status_code == 403
    )
    assert guest.delete(path + "/events/" + seed["id"], headers=read).status_code == 403
    assert guest.delete(path + "/events/" + seed["id"], headers=key).status_code == 204
    assert local.patch(GRANTS + grant["id"], json={"dog_limit": 1}).status_code == 403
    with sync.db.connect() as c:
        assert c.execute("SELECT api_hash FROM friend_access").fetchone()[0] == digest(
            grant["api_reader"]
        )
    assert grant["reader"] not in local.get(GRANTS.rstrip("/")).text


def test_optional_host_access(accounts):
    local, guest, _ = accounts
    grant = create(local, share_main=True)
    key, read = auth(grant["reader"]), auth(grant["api_reader"])
    path = FRIENDS + "/" + grant["id"]
    assert len(guest.get(PROFILES, headers=key).json()["dogs"]) == 2
    assert len(guest.get(PROFILES, headers=read).json()["dogs"]) == 1
    assert guest.get(HOST + "/events", headers=read).status_code == 403
    assert guest.get(HOST + "/data", headers=key).status_code == 200
    assert guest.patch(HOST, json={"name": "No"}, headers=key).status_code == 403
    assert (
        guest.post(HOST + "/devices", json={"name": "No"}, headers=key).status_code
        == 403
    )
    assert (
        guest.post(HOST + "/events", json=event_body(), headers=key).status_code == 403
    )
    assert guest.patch(path, json={"share_main": True}, headers=key).status_code == 404
    assert local.patch(path, json={"share_main": False}).status_code == 204
    assert guest.get(HOST + "/data", headers=key).status_code == 404


def test_pagination_and_old_permissions(accounts):
    local, guest, _ = accounts
    events = HOST + "/events"
    stats = auth(
        local.post(HOST + "/grants", json={"name": "S", "access": "stats"}).json()[
            "reader"
        ]
    )
    own = auth(
        local.post(HOST + "/grants", json={"name": "O", "access": "own"}).json()[
            "reader"
        ]
    )
    assert guest.get(events, headers=stats).status_code == 403
    assert guest.get(events + "?limit=101", headers=own).status_code == 400
    assert guest.get(events + "?offset=-1", headers=own).status_code == 400
    for i in range(4):
        body = event_body(occurred_at=f"2026-11-17T0{i}:00:00Z")
        if i == 2:
            assert local.post(events, json=body).status_code == 201
        else:
            assert guest.post(events, json=body, headers=own).status_code == 201
    first = guest.get(events + "?limit=2", headers=own).json()
    last = guest.get(events + "?limit=2&offset=2", headers=own).json()
    assert first["next_offset"] == 2 and last["next_offset"] is None
    assert [r["occurred_at"][11:13] for r in first["events"] + last["events"]] == [
        "03",
        "01",
        "00",
    ]


def test_friend_shortcut_and_rotation(accounts, monkeypatch):
    local, guest, _sync = accounts
    grant = create(local)
    key, read = auth(grant["reader"]), auth(grant["api_reader"])
    path = FRIENDS + "/" + grant["id"]
    dog = DOGS + "/" + grant["dog"]
    url = path + "/shortcut?language=de"
    assert guest.post(url, headers=key).status_code == 404
    assert local.post(url).status_code == 403
    monkeypatch.setattr(signer, "configured", lambda s: True)
    codes = []

    def sign(s, code, lang):
        codes.append(code)
        if len(codes) == 1:
            raise TimeoutError
        return b"AEA1test"

    monkeypatch.setattr(signer, "sign", sign)
    assert local.post(url).status_code == 502
    assert guest.post(PAIR, headers=auth(codes[0].split()[-1])).status_code == 401
    signed = local.post(url)
    assert (
        signed.content == b"AEA1test" and signed.headers["cache-control"] == "no-store"
    )
    assert 86350 < int(signed.headers["X-Pair-Expires"]) - time.time() <= 86400
    phone = pair(guest, {"code": codes[-1]})
    assert guest.post(PAIR, headers=auth(codes[-1].split()[-1])).status_code == 401
    new = auth(local.post(path + "/read-key").json()["api_reader"])
    assert guest.get(dog + "/data", headers=read).status_code == 401
    assert guest.post(LOG, headers=phone, content=line()).text == "QL_OK"
    assert len(guest.get(dog + "/events", headers=new).json()["events"]) == 1
    assert guest.get(dog + "/data", headers=key).json()["stats"]["count_total"] == 1
    assert local.get(HOST + "/data").json()["events"] == []
    renewed = local.post(GRANTS + grant["id"] + "/renew").json()
    for old in (new, key):
        assert guest.get(PROFILES, headers=old).status_code == 401
    assert guest.post(LOG, headers=phone, content=line()).status_code == 401
    assert guest.get(PROFILES, headers=auth(renewed["api_reader"])).status_code == 200
    assert local.delete(GRANTS + grant["id"]).status_code == 204
    for name in ("reader", "api_reader"):
        assert guest.get(PROFILES, headers=auth(renewed[name])).status_code == 401
    assert local.post(path + "/read-key").status_code == 404
    assert local.post(url).status_code == 404
    assert len(local.get(dog + "/data").json()["events"]) == 1


def test_expiry(accounts):
    local, guest, sync = accounts
    grant = create(local, days=1)
    with sync.db.connect() as c, c:
        c.execute("UPDATE grants SET expires=0 WHERE id=?", (grant["id"],))
    for name in ("reader", "api_reader"):
        assert guest.get(PROFILES, headers=auth(grant[name])).status_code == 401


def test_mac_template(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[2] / "shortcuts"))
    from sign_friend import personalized

    origin = "https://guest.example.org"
    code = "QL1 " + origin + " p1_" + "a" * 43
    req = {"code": code, "language": "de"}
    for language in ("de", "en"):
        workflow = plistlib.loads(personalized(req | {"language": language}, origin))
        assert not workflow.get("WFWorkflowImportQuestions")
        assert (
            workflow["WFWorkflowActions"][0]["WFWorkflowActionParameters"][
                "WFTextActionText"
            ]
            == code
        )
    for wrong in ({"code": "bad"}, {"language": "xx"}, {"template": "other"}):
        with pytest.raises(ValueError):
            personalized(req | wrong, origin)
    with pytest.raises(ValueError):
        personalized(req, "https://other.example.org")


def test_guest_docs_are_public_without_credentials(tmp_path, clock):
    from dataclasses import replace
    from fastapi.testclient import TestClient
    from app.http import create_guest_app
    from tests.conftest import make_settings
    from tests.test_onboarding import setup_app

    cfg = replace(
        make_settings(tmp_path),
        public_url="https://guest.example.org",
        static_dir=tmp_path,
    )
    (tmp_path / "index.html").write_text("<html>static client</html>")
    admin, _ = setup_app(cfg, clock)
    guest = TestClient(create_guest_app(cfg, admin.app.state.sync.root))
    response = guest.get("/api-docs")
    assert response.status_code == 200 and response.text == "<html>static client</html>"
    assert response.headers["cache-control"] == "no-store"
    assert guest.get(PROFILES).status_code == 401
    assert guest.get("/openapi.json").status_code == 404


def test_signer_sends_no_long_lived_secrets(accounts, monkeypatch):
    from types import SimpleNamespace
    import json

    local, _, sync = accounts
    folder = sync.root.settings.data_dir / "shortcut-signer"
    folder.mkdir()
    (folder / "config.json").write_text('{"host":"mac.local","user":"signer"}')
    (folder / "known_hosts").touch()
    (folder / "identity").touch()
    grant = create(local)
    assert local.get(PROFILES).json()["signer_ready"]

    def ssh(args, **kwargs):
        assert "-oStrictHostKeyChecking=yes" in args
        assert args[-1] == "poop-os-sign-v1"
        assert not any("p1_" in a for a in args)
        request = json.loads(kwargs["input"])
        assert set(request) == {"code", "language"}
        assert request["language"] == "en" and request["code"].startswith(
            "QL1 https://guest.example.org p1_"
        )
        for field in ("api_reader", "reader"):
            assert grant[field] not in request["code"]
        return SimpleNamespace(returncode=0, stdout=b"AEA1" + b"x" * 2048)

    monkeypatch.setattr(signer.subprocess, "run", ssh)
    assert (
        local.post(FRIENDS + "/" + grant["id"] + "/shortcut?language=en").status_code
        == 200
    )
