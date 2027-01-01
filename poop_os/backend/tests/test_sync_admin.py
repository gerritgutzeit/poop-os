import httpx
import pytest
from fastapi.testclient import TestClient

from relay.server import Mailbox, create_app
from tests.conftest import auth
from tests.test_sync_host import BASE, BOX, HOST, URL, add_peer, host

ADMIN = "/v1/admin/households"
A, B = "a" * 64, "b" * 64


def test_relay_requires_both_credentials_and_local_grant(tmp_path):
    path = tmp_path / "relay.db"
    db = Mailbox(path)
    client = TestClient(create_app(db))
    token, other = db.issue(A), db.issue(B)

    def call(bearer, secret, action="list", key=None, owner=A):
        return client.post(
            ADMIN,
            json=dict(action=action, key=key, owner=owner),
            headers={**auth(bearer), "X-Poop-Admin": secret},
        )

    assert call(token, "unknown").status_code == 403
    secret = db.delegate(A)
    assert secret.encode() not in path.read_bytes()
    assert client.post(ADMIN).status_code == 401
    assert (
        client.post(
            ADMIN, content=b"x" * 1025, headers={**auth(token), "X-Poop-Admin": secret}
        ).status_code
        == 413
    )
    assert call(token, "").status_code == 403
    assert call("invalid", secret).status_code == 401
    assert call(other, secret).status_code == 403
    assert call(other, secret, owner=B).status_code == 403
    assert call(token, secret, owner=B).status_code == 403
    assert call(token, secret, "rotate", A).status_code == 403
    assert call(token, secret, "revoke", A).status_code == 403
    assert call(token, secret, "admin", B).status_code == 422
    assert call(token, secret, "rotate", "../").status_code == 422
    assert call(token, secret, "rotate", B).headers["cache-control"] == "no-store"
    with pytest.raises(ValueError):
        db.delegate("f" * 64)
    assert call(token, secret).status_code == 200
    replacement = Mailbox(path).delegate(A)
    assert call(token, secret).status_code == 403
    assert call(token, replacement).status_code == 200
    db.delegate()
    assert call(token, replacement).status_code == 403
    assert client.get(BOX, headers=auth(token)).status_code == 200
    replacement = db.delegate(A)
    db.revoke(A)
    assert call(db.issue(A), replacement).status_code == 403
    for private in (
        Mailbox(tmp_path / "local", local_key=A),
        Mailbox(tmp_path / "static", allowed={}),
    ):
        assert TestClient(create_app(private)).post(ADMIN).status_code == 404


def test_external_admin_ingress(tmp_path, clock, monkeypatch):
    cfg = dict(
        relay_host_url="", relay_url=URL, manager="owner", enforce_ingress_acl=True
    )
    _, setup = host(tmp_path, clock, **cfg)
    db = Mailbox(tmp_path / "external.db")
    token = db.issue(setup.key)
    secret = db.delegate(setup.key)
    cfg["relay_token"] = token
    relay = TestClient(create_app(db))

    def send(url, *, json, headers, trust_env, follow_redirects, timeout):
        assert url == URL + ADMIN and not trust_env and not follow_redirects
        return relay.post(ADMIN, headers=headers, json=json)

    monkeypatch.setattr(httpx, "post", send)
    app, sync = host(tmp_path, clock, relay_admin_token=secret, **cfg)
    _, friend = host(tmp_path / "friend", clock)
    endpoint = HOST + "/households/" + friend.key
    for method, path in (("GET", BASE), ("POST", endpoint), ("DELETE", endpoint)):
        assert (
            app.request(
                method, path, headers={"X-Remote-User-Id": "viewer"}
            ).status_code
            == 403
        )
    app.headers["X-Remote-User-Id"] = "owner"
    assert app.get(BASE).json()["server"] == dict(
        mode="admin", url=URL, members=[], enabled=True
    )
    assert app.post(endpoint).status_code == 404
    assert app.put(HOST, json={"enabled": False}).status_code == 409
    assert app.delete(HOST + "/households/" + sync.key).status_code == 403
    add_peer(app, friend.key)
    policy = {"peer": friend.key, "dog": "main", "continuous": True}
    assert app.post(BASE + "/shares", json=policy).status_code == 403
    invite = app.post(endpoint)
    assert invite.status_code == 200 and invite.headers["cache-control"] == "no-store"
    first = invite.json()["token"]
    assert invite.json() == dict(key=friend.key, url=URL, token=first)
    assert app.post(endpoint).status_code == 409
    assert relay.get(BOX, headers=auth(first)).json() == []
    state = app.get(BASE)
    assert state.json()["outgoing"] == []
    assert state.json()["server"]["members"][0]["last_used"]
    for hidden in (secret, token, first, "token_hash"):
        assert hidden not in state.text
    assert app.delete(BASE + "/peers/" + friend.key).status_code == 409
    second = app.post(endpoint + "?rotate=true").json()["token"]
    assert relay.get(BOX, headers=auth(first)).status_code == 401
    assert relay.get(BOX, headers=auth(second)).status_code == 200
    assert app.post(BASE + "/shares", json=policy).status_code == 200
    assert app.delete(endpoint).status_code == 204
    assert relay.get(BOX, headers=auth(second)).status_code == 401
    assert app.get(BASE).json()["outgoing"] == []
    assert app.delete(BASE + "/peers/" + friend.key).status_code == 204
    db.delegate()
    state = app.get(BASE).json()
    assert (
        state["configured"]
        and state["server"]["error"]
        and not state["server"]["enabled"]
    )

    def offline(*a, **kw):
        raise httpx.ReadTimeout("internal details")

    monkeypatch.setattr(httpx, "post", offline)
    assert "internal details" not in app.get(BASE).text
    assert app.delete(endpoint).status_code == 502
    plain, _ = host(tmp_path, clock, **cfg)
    plain.headers["X-Remote-User-Id"] = "owner"
    assert plain.get(BASE).json()["server"]["mode"] == "client"
    assert plain.post(endpoint).status_code == 409
    assert plain.delete(endpoint).status_code == 409
