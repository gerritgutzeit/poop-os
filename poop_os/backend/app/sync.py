"""Opt-in, single-writer snapshots. Only the owning household can publish a dog."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import Depends, Request, Response
from nacl.encoding import Base64Encoder
from nacl.public import Box, PrivateKey, PublicKey
from pydantic import BaseModel, ConfigDict, Field

from relay.server import Mailbox

from .errors import AppError
from .profiles import Named, digest, manager, origin, require, scoped


def relay_origin(value):
    if not origin(value) or any(c.isspace() for c in value):
        return ""
    try:
        # Validate ports and compare canonical origins (including default :443).
        url = httpx.URL(value)
        if (url.port is not None and not 1 <= url.port <= 65535) or "@" in value:
            return ""
        return str(url).rstrip("/")
    except (httpx.InvalidURL, ValueError):
        return ""


class Peer(Named):
    key: str = Field(pattern="^[0-9a-f]{64}$")


class Member(BaseModel):
    key: str = Field(pattern="^[0-9a-f]{64}$")
    created: int
    last_used: int | None


class ServerSwitch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    enabled: bool


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stats: bool = True
    last: bool = False
    map: Literal["off", "coarse", "exact"] = "off"
    continuous: bool = False


class Share(Policy):
    peer: str
    dog: str


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    version: Literal[1]
    sender: str
    recipient: str
    channel: str
    revision: int = Field(gt=0)
    sent: int
    revoked: bool
    name: str = Field(max_length=48)
    policy: Policy
    counts: dict[Literal["count_7d", "count_30d", "count_total", "count_today"], int]
    last: str | None
    points: list[tuple[float, float]] = Field(max_length=25000)


class Sync:
    def __init__(self, root):
        self.root = root
        self.db = root.repository.database
        self.lock = threading.Lock()
        cfg = root.settings
        self.url = relay_origin(cfg.relay_url)
        self.token = cfg.relay_token
        self.host_url = relay_origin(cfg.relay_host_url)
        self.mail = None
        self.mode = "off"
        if cfg.relay_host_url:
            # Never silently redirect messages away from an existing external relay.
            self.mode = (
                "host"
                if self.host_url
                and not (cfg.relay_url or self.token)
                and self.host_url != relay_origin(cfg.public_url)
                and (cfg.manager or not cfg.enforce_ingress_acl)
                else "invalid"
            )
        elif cfg.relay_url or self.token:
            self.mode = "client" if self.url and self.token else "invalid"
        self.remote_admin = self.mode == "client" and bool(cfg.relay_admin_token)
        self.last_ok = None
        with self.db.connect() as c, c:
            c.execute(
                "INSERT OR IGNORE INTO identity VALUES(1,?)",
                (bytes(PrivateKey.generate()),),
            )
            self.private = PrivateKey(
                c.execute("SELECT secret FROM identity").fetchone()[0]
            )
        self.key = bytes(self.private.public_key).hex()
        if self.mode == "host":
            self.mail = Mailbox(cfg.data_dir / "poop-sync.db", local_key=self.key)
        self.status = self.initial_status()

    @property
    def configured(self):
        return self.mode == "client" or bool(self.mail and self.mail.enabled())

    def initial_status(self):
        if self.mode == "invalid":
            return "Serverkonfiguration prüfen"
        if self.mail and not self.mail.enabled():
            return "Serverfreigabe aus"
        return "Bereit" if self.configured else "Nicht eingerichtet"

    def remote(self, action, key=None):
        require(self.remote_admin, 409)
        require(key != self.key)
        try:
            reply = httpx.post(
                self.url + "/v1/admin/households",
                headers={
                    "Authorization": "Bearer " + self.token,
                    "X-Poop-Admin": self.root.settings.relay_admin_token,
                },
                json={"owner": self.key, "action": action, "key": key},
                trust_env=False,
                follow_redirects=False,
                timeout=5,
            )
            if reply.status_code in (401, 403):
                raise AppError(
                    "admin", "Verwaltungsschlüssel oder Serverzugang prüfen.", 403
                )
            if reply.status_code == 409:
                raise AppError(
                    "membership", "Serverzugang prüfen. Maximal 32 Haushalte.", 409
                )
            result = reply.raise_for_status().json()
            if action == "list":
                rows = [
                    Member.model_validate(row).model_dump() for row in result["members"]
                ]
                if not any(row["key"] == self.key for row in rows):
                    raise ValueError()
                return [row for row in rows if row["key"] != self.key]
            if action == "revoke":
                if result["revoked"] != key:
                    raise ValueError()
                return
            token = result["token"]
            if (
                not isinstance(token, str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", token)
                or token in (self.token, self.root.settings.relay_admin_token)
            ):
                raise ValueError()
            return token
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            raise AppError(
                "relay_admin",
                "Serververwaltung nicht erreichbar. Bitte aktualisieren und den letzten Vorgang prüfen.",
                502,
            ) from exc

    def managed_members(self):
        if self.mail:
            return self.mail.members()
        return self.remote("list") if self.remote_admin else []

    def server_info(self):
        if self.remote_admin:
            try:
                members = self.managed_members()
            except AppError as exc:
                return dict(
                    mode="admin",
                    url=self.url,
                    enabled=False,
                    members=[],
                    error=exc.message,
                )
            return dict(mode="admin", url=self.url, enabled=True, members=members)
        return dict(
            mode=self.mode,
            url=self.host_url
            if self.mail
            else self.url
            if self.mode == "client"
            else "",
            enabled=bool(self.mail and self.mail.enabled()),
            members=self.mail.members() if self.mail else [],
        )

    def check_member(self, peer):
        if self.mail or self.remote_admin:
            require(
                (not self.mail or self.mail.enabled())
                and any(m["key"] == peer for m in self.managed_members())
            )

    def box(self, peer):
        return Box(self.private, PublicKey(bytes.fromhex(peer)))

    def snapshot(self, row):
        policy = Policy.model_validate_json(row["policy"])
        revoked = bool(row["revoked"])
        with self.db.connect() as c:
            name = c.execute(
                "SELECT name FROM dogs WHERE id=?", (row["dog"],)
            ).fetchone()[0]
        s = scoped(self.root, row["dog"], include_inactive=revoked)
        info = s.stats()
        counts = (
            {k: v for k, v in info.items() if k.startswith("count_")}
            if policy.stats and not revoked
            else {}
        )
        points = []
        if policy.map != "off" and not revoked:
            digits = 2 if policy.map == "coarse" else 7
            # No timestamps, UUIDs, insertion order, source or ownership on the shared map.
            points = sorted(
                (round(e.latitude, digits), round(e.longitude, digits))
                for e in s.repository.list_all_chronological()
                if e.latitude is not None
            )
        return Snapshot(
            version=1,
            sender=self.key,
            recipient=row["peer"],
            channel=row["id"],
            revision=row["revision"] + 1,
            sent=int(time.time()),
            revoked=revoked,
            name="" if revoked else name,
            policy=policy,
            counts=counts,
            last=info["last_poop"]["occurred_at"]
            if policy.last and info["last_poop"] and not revoked
            else None,
            points=points,
        )

    def queue(self, key):
        with self.db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT * FROM shares WHERE id=?", (key,)).fetchone()
            require(row, 404)
            snap = self.snapshot(row)
            fingerprint = digest(snap.model_dump_json(exclude={"sent", "revision"}))
            if row["fingerprint"] == fingerprint and (
                row["pending"] or time.time() - (row["sent_at"] or 0) < 86400
            ):
                return
            envelope = (
                self.box(row["peer"])
                .encrypt(snap.model_dump_json().encode(), encoder=Base64Encoder)
                .decode()
            )
            if len(envelope) > 2_000_000:
                raise AppError("limit", "Zu viele Kartenpunkte.", 413)
            c.execute(
                "UPDATE shares SET pending=?,revision=?,fingerprint=? WHERE id=?",
                (envelope, snap.revision, fingerprint, key),
            )

    def receive(self, peer, channel, body):
        msg = Snapshot.model_validate_json(
            self.box(peer).decrypt(body, encoder=Base64Encoder)
        )
        require(
            msg.sender == peer and msg.channel == channel and msg.recipient == self.key
        )
        require(0 <= time.time() - msg.sent + 300 <= 31 * 86400 + 300)
        with self.db.connect() as c, c:
            c.execute(
                """INSERT INTO received(id,peer,revision,data,etag) VALUES(?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET revision=excluded.revision,data=excluded.data,etag=excluded.etag
                WHERE received.peer=excluded.peer AND received.revision<excluded.revision AND received.data IS NOT NULL""",
                (
                    channel,
                    peer,
                    msg.revision,
                    None if msg.revoked else msg.model_dump_json(),
                    digest(body.decode()),
                ),
            )

    def exchange(self, client):

        with self.db.connect() as c:
            rows = c.execute(
                "SELECT * FROM shares WHERE (revoked=0 AND dog IN (SELECT id FROM active_dogs)) OR (revoked=1 AND pending IS NOT NULL)"
            ).fetchall()
            peers = {r[0] for r in c.execute("SELECT id FROM peers")}
            seen = {r[0]: r[1] for r in c.execute("SELECT id,etag FROM received")}
        if client is None:
            _, items = self.mail.index(None)
        else:
            response = client.get("/v1/boxes").raise_for_status()
            if response.headers.get("X-Poop-Household", self.key) != self.key:
                raise ValueError("Token assigned to another household")
            items = response.json()
        errors = 0
        for row in rows:
            try:
                key = row["id"]
                if not row["revoked"] and json.loads(row["policy"])["continuous"]:
                    self.queue(key)
                with self.db.connect() as c:
                    payload = c.execute(
                        "SELECT pending FROM shares WHERE id=?", (key,)
                    ).fetchone()[0]
                if not payload:
                    continue
                if client is None:
                    self.mail.put(row["peer"], key, payload, None)
                else:
                    client.put(
                        f"/v1/boxes/{row['peer']}/{key}", content=payload
                    ).raise_for_status()
                with self.db.connect() as c, c:
                    c.execute(
                        "UPDATE shares SET sent_at=?,pending=NULL WHERE id=? AND pending=?",
                        (int(time.time()), key, payload),
                    )
            except Exception:
                errors += 1
        for item in items:
            peer, key = item["sender"], item["channel"]
            if (
                peer not in peers
                or not re.fullmatch("[a-f0-9]{32}", key)
                or seen.get(key) == item["etag"]
            ):
                continue
            try:
                body = (
                    self.mail.get(peer, key, None)
                    if client is None
                    else client.get(f"/v1/boxes/{peer}/{key}")
                    .raise_for_status()
                    .content
                )
                if len(body) > 2_000_000:
                    raise ValueError()
                self.receive(peer, key, body)
            except Exception:
                errors += 1
        if errors:
            raise ValueError("Incomplete exchange")

    def tick(self):
        if not self.configured or not self.lock.acquire(False):
            return
        try:
            self.status = "Synchronisiere …"
            if self.mail:
                self.exchange(None)
            else:
                with httpx.Client(
                    base_url=self.url,
                    headers={"Authorization": "Bearer " + self.token},
                    timeout=8,
                    trust_env=False,
                ) as client:
                    self.exchange(client)
            self.status = "Synchronisiert"
            self.last_ok = int(time.time())
        except Exception:
            self.status = "Übertragung unvollständig · erneuter Versuch in 60 s"
            logging.getLogger("poop_os").warning("Sync incomplete")
        finally:
            self.lock.release()
            self.root._sync_mqtt()

    def routes(self, app):
        from fastapi import APIRouter

        def owner(request: Request):
            require(manager(request, self.root.settings))

        r = APIRouter(prefix="/api/v2/sync", dependencies=[Depends(owner)])

        @r.get("")
        def view():
            with self.db.connect() as c:
                peers = [dict(p) for p in c.execute("SELECT * FROM peers")]
                outgoing = [
                    {**dict(s), "policy": json.loads(s["policy"])}
                    for s in c.execute(
                        "SELECT s.id,s.dog,d.name,peer,policy,sent_at,revoked,pending IS NOT NULL AS queued FROM shares s JOIN dogs d ON d.id=s.dog WHERE revoked=0 OR pending IS NOT NULL"
                    )
                ]
                incoming = [
                    dict(
                        id=x["id"], sensors=bool(x["sensors"]), **json.loads(x["data"])
                    )
                    for x in c.execute("SELECT * FROM received WHERE data IS NOT NULL")
                ]
            return dict(
                key=self.key,
                status=self.status,
                last_ok=self.last_ok,
                peers=peers,
                outgoing=outgoing,
                incoming=incoming,
                configured=self.configured,
                server=self.server_info(),
            )

        @r.put("/server", status_code=204)
        def switch_server(payload: ServerSwitch):
            require(self.mail, 409)
            with self.lock:
                self.mail.set_enabled(payload.enabled)
                self.status = self.initial_status()
                self.last_ok = None
            return Response(status_code=204)

        @r.post("/server/households/{key}")
        def issue_access(key: str, rotate: bool = False):
            with self.lock:
                require(self.remote_admin or (self.mail and self.mail.enabled()), 409)
                with self.db.connect() as c:
                    require(
                        c.execute("SELECT id FROM peers WHERE id=?", (key,)).fetchone(),
                        404,
                    )
                try:
                    token = (
                        self.mail.issue(key, rotate=rotate)
                        if self.mail
                        else self.remote("rotate" if rotate else "invite", key)
                    )
                except ValueError as exc:
                    raise AppError(
                        "membership", "Serverzugang prüfen. Maximal 32 Haushalte.", 409
                    ) from exc
            return {
                "token": token,
                "url": self.host_url if self.mail else self.url,
                "key": key,
            }

        @r.delete("/server/households/{key}", status_code=204)
        def revoke_access(key: str):
            require(self.mail or self.remote_admin, 409)
            with self.lock:
                try:
                    if self.mail:
                        self.mail.revoke(key)
                    else:
                        self.remote("revoke", key)
                except ValueError as exc:
                    raise AppError("missing", "Nicht gefunden.", 404) from exc
                # A later re-invitation must not resume any previous outgoing share.
                with self.db.connect() as c, c:
                    c.execute(
                        "UPDATE shares SET revoked=1,pending=NULL WHERE peer=?", (key,)
                    )
            return Response(status_code=204)

        @r.post("/peers")
        def trust(peer: Peer):
            require(peer.key != self.key)
            try:
                self.box(peer.key)
            except Exception:
                raise AppError("invalid", "Ungültiger Schlüssel.", 400)
            with self.db.connect() as c, c:
                c.execute(
                    "INSERT INTO peers VALUES(?,?) ON CONFLICT(id) DO UPDATE SET label=excluded.label",
                    (peer.key, peer.name),
                )
            return Response(status_code=204)

        @r.post("/shares")
        def share(p: Share):
            with self.lock:
                self.check_member(p.peer)
                return create_share(p)

        def create_share(p: Share):
            require(p.stats or p.last or p.map != "off")
            scoped(self.root, p.dog)
            key = uuid4().hex
            with self.db.connect() as c, c:
                require(
                    c.execute("SELECT 1 FROM peers WHERE id=?", (p.peer,)).fetchone(),
                    404,
                )
                c.execute(
                    "INSERT INTO shares(id,peer,dog,policy) VALUES(?,?,?,?)",
                    (key, p.peer, p.dog, p.model_dump_json(exclude={"dog", "peer"})),
                )
            try:
                self.queue(key)
            except Exception:
                with self.db.connect() as c, c:
                    c.execute("DELETE FROM shares WHERE id=? AND revision=0", (key,))
                raise
            return {"id": key}

        @r.delete("/shares/{key}")
        def revoke(key: str):
            with self.lock:
                with self.db.connect() as c, c:
                    require(
                        c.execute(
                            "UPDATE shares SET revoked=1,pending=NULL WHERE id=?",
                            (key,),
                        ).rowcount,
                        404,
                    )
                self.queue(key)
            return Response(status_code=204)

        @r.delete("/peers/{key}")
        def forget(key: str):
            with self.lock:
                if any(m["key"] == key for m in self.managed_members()):
                    raise AppError(
                        "membership", "Zuerst den Serverzugang sperren.", 409
                    )
                with self.db.connect() as c, c:
                    if c.execute(
                        "SELECT 1 FROM shares WHERE peer=? AND (revoked=0 OR pending IS NOT NULL)",
                        (key,),
                    ).fetchone():
                        raise AppError(
                            "active",
                            "Zuerst ausgehende Freigaben widerrufen und übertragen.",
                            409,
                        )
                    c.execute("DELETE FROM received WHERE peer=?", (key,))
                    c.execute("DELETE FROM shares WHERE peer=?", (key,))
                    c.execute("DELETE FROM peers WHERE id=?", (key,))
            self.root._sync_mqtt()
            return Response(status_code=204)

        @r.put("/incoming/{key}/sensors")
        def sensors(key: str, enabled: bool):
            with self.db.connect() as c, c:
                require(
                    c.execute(
                        "UPDATE received SET sensors=? WHERE id=? AND data IS NOT NULL",
                        (enabled, key),
                    ).rowcount,
                    404,
                )
            self.root._sync_mqtt()
            return Response(status_code=204)

        @r.post("/run")
        def run():
            self.tick()
            return view()

        app.include_router(r)
