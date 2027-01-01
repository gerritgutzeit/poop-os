"""Poop Sync mailbox shared by the standalone container and Home Assistant.

Standalone relays may delegate membership management to one household.
"""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from collections import deque
from contextlib import contextmanager
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from fastapi import Depends, FastAPI, HTTPException, Path, Request, Response
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

KEY = r"^[a-f0-9]{64}$"
CHANNEL = r"^[a-f0-9]{32}$"
Key = Annotated[str, Path(pattern=KEY)]
Channel = Annotated[str, Path(pattern=CHANNEL)]
LIMIT = 2_000_000
RETENTION = 31 * 86400
MAX_CHANNELS = 64
MAX_HOUSEHOLDS = 32


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class AdminCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["list", "invite", "rotate", "revoke"]
    owner: str = Field(pattern=KEY)
    key: str | None = Field(default=None, pattern=KEY)


class Mailbox:
    def __init__(self, path, *, local_key=None, allowed=None):
        self.path = path
        self.local_key = local_key
        self.static = allowed
        with self.connect() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS boxes(
                    sender TEXT, recipient TEXT, channel TEXT, envelope TEXT, updated INTEGER,
                    PRIMARY KEY(sender,recipient,channel));
                CREATE INDEX IF NOT EXISTS mailbox_recipient ON boxes(recipient);
                CREATE INDEX IF NOT EXISTS mailbox_updated ON boxes(updated);
                CREATE TABLE IF NOT EXISTS households(
                    key TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL, created INTEGER NOT NULL,
                    last_used INTEGER);
                CREATE TABLE IF NOT EXISTS administrator(
                    id INTEGER PRIMARY KEY CHECK(id=1), key TEXT NOT NULL, token_hash TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS hosting(
                    id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL);
                INSERT OR IGNORE INTO hosting VALUES(1,0);
            """)
            # Upgrade original standalone databases in place. Compute each digest
            # once, so polling never needs to re-read every encrypted payload.
            c.execute("BEGIN IMMEDIATE")
            if "etag" not in {r["name"] for r in c.execute("PRAGMA table_info(boxes)")}:
                c.execute("ALTER TABLE boxes ADD COLUMN etag TEXT")
            self._expire(c)
            for rowid, envelope in c.execute(
                "SELECT rowid, envelope FROM boxes WHERE etag IS NULL"
            ):
                c.execute(
                    "UPDATE boxes SET etag=? WHERE rowid=?", (digest(envelope), rowid)
                )

    @contextmanager
    def connect(self, write=False):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                if write:
                    db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def set_enabled(self, enabled):
        with self.connect(True) as c:
            c.execute("UPDATE hosting SET enabled=? WHERE id=1", (int(enabled),))

    def enabled(self, c=None):
        if not self.local_key:
            return True
        if c is None:
            with self.connect() as db:
                return self.enabled(db)
        return bool(c.execute("SELECT enabled FROM hosting WHERE id=1").fetchone()[0])

    def members(self):
        with self.connect() as c:
            return self._members(c)

    @staticmethod
    def _members(c):
        return [
            dict(row)
            for row in c.execute(
                "SELECT key,created,last_used FROM households ORDER BY created,key"
            )
        ]

    def _add(self, c, key, token_hash):
        if (
            not re.fullmatch(KEY, key)
            or key == self.local_key
            or not re.fullmatch(KEY, token_hash)
        ):
            raise ValueError("Invalid household")
        if c.execute("SELECT COUNT(*) FROM households").fetchone()[0] >= MAX_HOUSEHOLDS:
            raise ValueError("Household limit reached")
        try:
            c.execute(
                "INSERT INTO households VALUES(?,?,?,NULL)",
                (key, token_hash, int(time.time())),
            )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Household or token already registered") from exc

    def import_allowlist(self, items):
        with self.connect(True) as c:
            for key, token_hash in items.items():
                self._add(c, key, token_hash)

    def issue(self, key, rotate=False):
        with self.connect(True) as c:
            return self._issue(c, key, rotate)

    def _issue(self, c, key, rotate):
        token = secrets.token_urlsafe(32)
        if rotate:
            if not c.execute(
                "UPDATE households SET token_hash=?,last_used=NULL WHERE key=?",
                (digest(token), key),
            ).rowcount:
                raise ValueError("Unknown household")
        else:
            self._add(c, key, digest(token))
        return token

    def revoke(self, key):
        with self.connect(True) as c:
            self._revoke(c, key)

    @staticmethod
    def _revoke(c, key):
        if not c.execute("DELETE FROM households WHERE key=?", (key,)).rowcount:
            raise ValueError("Unknown household")
        c.execute("DELETE FROM administrator WHERE key=?", (key,))
        c.execute("DELETE FROM boxes WHERE sender=? OR recipient=?", (key, key))

    def delegate(self, key=None):
        """Local CLI only. Replacing the single grant invalidates the previous secret."""
        with self.connect(True) as c:
            if key is None:
                c.execute("DELETE FROM administrator")
                return
            if self.local_key or self.static is not None or not self._member(c, key):
                raise ValueError("Expected a registered standalone household")
            secret = secrets.token_urlsafe(32)
            c.execute(
                "INSERT OR REPLACE INTO administrator VALUES(1,?,?)",
                (key, digest(secret)),
            )
            return secret

    def manage(self, command, credential, secret):
        # Serialize authorization and mutation with CLI revocations and rotations.
        with self.connect(True) as c:
            owner = self._actor(c, credential)
            grant = c.execute(
                "SELECT token_hash FROM administrator WHERE key=?", (owner,)
            ).fetchone()
            if (
                owner != command.owner
                or not grant
                or not secrets.compare_digest(grant[0], digest(secret))
            ):
                raise HTTPException(403)
            key = command.key
            if command.action == "list":
                return {"members": self._members(c)}
            if not key or key == owner:
                raise HTTPException(403)
            try:
                if command.action == "revoke":
                    self._revoke(c, key)
                    return {"revoked": key}
                return {"token": self._issue(c, key, command.action == "rotate")}
            except ValueError as exc:
                raise HTTPException(409) from exc

    def _member(self, c, key):
        if key == self.local_key:
            return True
        if self.static is not None:
            return key in self.static
        return bool(
            c.execute("SELECT 1 FROM households WHERE key=?", (key,)).fetchone()
        )

    def _actor(self, c, credential):
        if not self.enabled(c):
            raise HTTPException(503)
        # Only in-process calls omit the credential. The HTTP dependency always
        # supplies a token digest, never the trusted local household identity.
        if credential is None and self.local_key:
            return self.local_key
        if self.static is not None:
            for peer, key in self.static.items():
                if secrets.compare_digest(key, credential):
                    return peer
        else:
            row = c.execute(
                "SELECT key,last_used FROM households WHERE token_hash=?", (credential,)
            ).fetchone()
            if row:
                now = int(time.time())
                if (row["last_used"] or 0) < now - 30:
                    c.execute(
                        "UPDATE households SET last_used=? WHERE key=?",
                        (now, row["key"]),
                    )
                return row["key"]
        raise HTTPException(401)

    def check(self, credential):
        with self.connect(True) as c:
            return self._actor(c, credential)

    @staticmethod
    def _expire(c):
        c.execute("DELETE FROM boxes WHERE updated<?", (int(time.time()) - RETENTION,))

    def put(self, recipient, channel, envelope, credential):
        if not envelope or not envelope.isascii():
            raise HTTPException(400)
        if len(envelope) > LIMIT:
            raise HTTPException(413)
        with self.connect(True) as c:
            sender = self._actor(c, credential)
            if sender == recipient or not self._member(c, recipient):
                raise HTTPException(404)
            self._expire(c)
            if (
                c.execute(
                    "SELECT COUNT(*) FROM boxes WHERE recipient=? AND sender=? AND channel!=?",
                    (recipient, sender, channel),
                ).fetchone()[0]
                >= MAX_CHANNELS
            ):
                raise HTTPException(429)
            c.execute(
                "INSERT OR REPLACE INTO boxes(sender,recipient,channel,envelope,updated,etag) VALUES(?,?,?,?,?,?)",
                (
                    sender,
                    recipient,
                    channel,
                    envelope,
                    int(time.time()),
                    digest(envelope),
                ),
            )

    def index(self, credential):
        with self.connect(True) as c:
            recipient = self._actor(c, credential)
            self._expire(c)
            result = [
                dict(sender=s, channel=k, etag=e)
                for s, k, e in c.execute(
                    "SELECT sender,channel,etag FROM boxes WHERE recipient=?",
                    (recipient,),
                )
                if self._member(c, s)
            ]
            return recipient, result

    def get(self, sender, channel, credential):
        with self.connect(True) as c:
            recipient = self._actor(c, credential)
            row = c.execute(
                "SELECT envelope FROM boxes WHERE sender=? AND recipient=? AND channel=? AND updated>?",
                (sender, recipient, channel, int(time.time()) - RETENTION),
            ).fetchone()
            if not row or not self._member(c, sender):
                raise HTTPException(404)
            return row[0].encode()


class RequestBudget:
    """Bound API load per listener. Never use client-supplied forwarding headers."""

    def __init__(self, app, limit):
        self.app = app
        self.limit = limit
        self.times = deque()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith(("/api/", "/v1/")):
            now = time.monotonic()
            while self.times and self.times[0] <= now - 60:
                self.times.popleft()
            if len(self.times) >= self.limit:
                reply = JSONResponse(
                    {
                        "error": {
                            "code": "rate_limit",
                            "message": "Anfragelimit erreicht. Bitte in einer Minute erneut versuchen.",
                        }
                    },
                    status_code=429,
                    headers={"Retry-After": "60", "Cache-Control": "no-store"},
                )
                return await reply(scope, receive, send)
            self.times.append(now)
        await self.app(scope, receive, send)


def create_app(mail):
    app = FastAPI(
        openapi_url=None, docs_url=None, redoc_url=None, redirect_slashes=False
    )

    app.add_middleware(RequestBudget, limit=2400)

    def auth(request: Request):
        kind, _, token = request.headers.get("authorization", "").partition(" ")
        if kind.lower() != "bearer" or not token or len(token) > 256:
            raise HTTPException(401)
        return digest(token)

    if mail.local_key is None and mail.static is None:

        @app.post("/v1/admin/households")
        async def manage(
            request: Request,
            response: Response,
            credential=Depends(auth),
        ):
            secret = request.headers.get("X-Poop-Admin", "")
            if not secret or len(secret) > 256:
                raise HTTPException(403)
            raw = bytearray()
            async for part in request.stream():
                if len(raw) + len(part) > 1024:
                    raise HTTPException(413)
                raw.extend(part)
            try:
                command = AdminCommand.model_validate_json(raw)
            except ValueError as exc:
                raise HTTPException(422) from exc
            response.headers["Cache-Control"] = "no-store"
            return await run_in_threadpool(mail.manage, command, credential, secret)

    @app.put("/v1/boxes/{recipient}/{channel}")
    async def put(
        recipient: Key, channel: Channel, request: Request, credential=Depends(auth)
    ):
        await run_in_threadpool(mail.check, credential)
        raw = bytearray()
        async for part in request.stream():
            if len(raw) + len(part) > LIMIT:
                raise HTTPException(413)
            raw.extend(part)
        if not raw.isascii():
            raise HTTPException(400)
        await run_in_threadpool(mail.put, recipient, channel, raw.decode(), credential)
        return Response(status_code=204)

    @app.get("/v1/boxes")
    def index(response: Response, credential=Depends(auth)):
        recipient, items = mail.index(credential)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Poop-Household"] = recipient
        return items

    @app.get("/v1/boxes/{sender}/{channel}")
    def get(sender: Key, channel: Channel, credential=Depends(auth)):
        return Response(
            mail.get(sender, channel, credential),
            media_type="text/plain",
            headers={"Cache-Control": "no-store"},
        )

    return app


def create(path, allowed):
    """Compatibility for callers supplying a fixed allowlist."""
    return create_app(Mailbox(path, allowed=allowed))


def production():
    path = os.getenv("RELAY_DB", "/data/relay.db")
    if os.getenv("ALLOWLIST"):
        with open(os.environ["ALLOWLIST"]) as f:
            return create(path, json.load(f))
    return create_app(Mailbox(path))
