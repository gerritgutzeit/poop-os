"""One-time setup and write-only, dog-scoped credentials for Quick Log."""

from __future__ import annotations

import re
import secrets
import sqlite3
import time
from uuid import uuid4

from fastapi import Depends, Request, Response
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool

from .db import require_active
from .errors import AppError
from .profiles import Named, digest, manager, origin, require, scoped
from .schemas import LocatedEvent
from .timeutil import to_utc_iso

PAIR_SECONDS = 600
DOWNLOAD = "POOP-OS-Quick-Log.shortcut"
DOWNLOAD_EN = "POOP-OS-Quick-Log-EN.shortcut"
LOG_PATH = "/api/v2/quick-log/events"
MAX_QUEUE = 65536


def disable_grant_devices(c, grant_id, dog=None):
    c.execute(
        """UPDATE quick_devices SET pairing_hash=NULL,token_hash=NULL,revoked_at=?
        WHERE grant_id=? AND revoked_at IS NULL AND (? IS NULL OR dog=?)""",
        (int(time.time()), grant_id, dog, dog),
    )


def bearer(request, prefix):
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    require(
        scheme.lower() == "bearer"
        and re.fullmatch(prefix + r"[A-Za-z0-9_-]{43}", value),
        401,
    )
    return digest(value)


def active(c, column, value, now):
    # column is chosen by the server, never by the client.
    row = c.execute(
        f"""SELECT q.* FROM quick_devices q
      LEFT JOIN grants g ON q.grant_id=g.id
      WHERE q.{column}=? AND q.revoked_at IS NULL AND q.dog IN (SELECT id FROM active_dogs)
      AND (q.grant_id IS NULL OR (g.revoked=0 AND g.expires>? AND
        ((g.dog=q.dog AND g.editor=1) OR EXISTS(SELECT 1 FROM guest_dogs x WHERE x.dog=q.dog AND x.grant_id=g.id))))""",
        (value, now),
    ).fetchone()
    require(row, 401)
    return row


def decode_queue(data, service):
    # Apple Shortcuts renders numeric variables in the local decimal format.
    events = []
    try:
        for line in data.decode("utf-8-sig").splitlines():
            if line.strip() in {"", "QL1"}:
                continue
            eid, when, latitude, longitude = line.strip().split("|")
            event = LocatedEvent(
                id=eid,
                occurred_at=when,
                latitude=latitude.replace(",", "."),
                longitude=longitude.replace(",", "."),
                source="ios_shortcut",
            )
            events.append(
                (
                    str(event.id),
                    service._checked_time(event.occurred_at),
                    round(event.latitude, 7),
                    round(event.longitude, 7),
                )
            )
    except (ValueError, OverflowError) as exc:
        raise AppError("invalid", "Ungültige Quick-Log-Daten.", 400) from exc
    if not events:
        raise AppError("empty", "Keine Einträge.", 400)
    return events


def store_batch(root, token_hash, data):
    stamp = to_utc_iso(root.clock.now())
    created = 0
    with root.repository.database.connect() as c, c:
        c.execute("BEGIN IMMEDIATE")
        now = int(time.time())
        d = active(c, "token_hash", token_hash, now)
        events = decode_queue(data, root)
        for eid, occurred, lat, lon in events:
            fingerprint = digest(f"{occurred}|{lat}|{lon}")
            receipt = c.execute(
                "SELECT payload_hash FROM quick_receipts WHERE device=? AND event_id=?",
                (d["id"], eid),
            ).fetchone()
            if receipt:
                if receipt[0] != fingerprint:
                    raise AppError("conflict", "Eintrags-ID bereits verwendet.", 409)
                continue
            try:
                c.execute(
                    """INSERT INTO poop_events
                    (id,latitude,longitude,occurred_at,created_at,updated_at,source,dog,author)
                    VALUES(?,?,?,?,?,?,'ios_shortcut',?,?)""",
                    (eid, lat, lon, occurred, stamp, stamp, d["dog"], d["grant_id"]),
                )
            except sqlite3.IntegrityError as exc:
                raise AppError(
                    "conflict", "Eintrags-ID bereits verwendet.", 409
                ) from exc
            c.execute(
                "INSERT INTO quick_receipts VALUES(?,?,?)", (d["id"], eid, fingerprint)
            )
            created += 1
        c.execute("UPDATE quick_devices SET last_used=? WHERE id=?", (now, d["id"]))
        if created:
            c.execute(
                "UPDATE sync_state SET revision=revision+? WHERE id=1", (created,)
            )
    if created:
        root._sync_mqtt()
    return PlainTextResponse("QL_OK")


def issue_code(c, url, dog, grant_id, name, *, lifetime=PAIR_SECONDS):
    """Create a dog-scoped code inside the caller’s write transaction."""
    require(url)
    require_active(c, dog)
    key = uuid4().hex
    code = "p1_" + secrets.token_urlsafe(32)
    now = int(time.time())
    expires = now + lifetime
    if grant_id:
        g = c.execute(
            """SELECT expires FROM grants WHERE id=? AND revoked=0 AND expires>? AND
            ((dog=? AND editor=1) OR EXISTS(SELECT 1 FROM guest_dogs x WHERE x.dog=? AND x.grant_id=grants.id))""",
            (grant_id, now, dog, dog),
        ).fetchone()
        require(g)
        expires = min(expires, g["expires"])
    count = c.execute(
        """SELECT COUNT(*) FROM quick_devices WHERE dog=? AND grant_id IS ?
      AND revoked_at IS NULL AND (paired_at IS NOT NULL OR expires_at>?)""",
        (dog, grant_id, now),
    ).fetchone()[0]
    if count >= 20:
        raise AppError("limit", "Zuerst ein Gerät widerrufen.", 409)
    c.execute(
        """INSERT INTO quick_devices(id,dog,grant_id,name,created_at,expires_at,pairing_hash)
                 VALUES(?,?,?,?,?,?,?)""",
        (key, dog, grant_id, name, now, expires, digest(code)),
    )
    return {
        "id": key,
        "code": f"QL1 {url} {code}",
        "expires_at": expires,
        "now": now,
    }


def routes(app, root, guest, gate):
    db = root.repository.database
    url = origin(root.settings.public_url)

    grant = Depends(gate)

    def access(dog: str, request: Request, g=grant):
        if guest:
            require(g and g["editor"] and not g["posting"] and g["dog"] == dog)
        else:
            require(manager(request, root.settings))
        scoped(root, dog)
        return g["id"] if g else None

    path = "/api/v2/dogs/{dog}/devices"
    scope = Depends(access)

    @app.get(path)
    def devices(dog: str, grant_id=scope):
        now = int(time.time())
        with db.connect() as c:
            items = [
                dict(row)
                for row in c.execute(
                    """SELECT q.id,q.name,q.created_at,q.paired_at,
                q.last_used,q.expires_at,q.revoked_at,g.label AS guest,
                CASE WHEN q.revoked_at IS NOT NULL OR g.revoked=1 THEN 'revoked'
                     WHEN g.expires<=? OR (q.paired_at IS NULL AND q.expires_at<=?) THEN 'expired'
                     WHEN q.paired_at IS NULL THEN 'pending' ELSE 'active' END AS status
                FROM quick_devices q LEFT JOIN grants g ON q.grant_id=g.id
                WHERE q.dog=? AND (? IS NULL OR q.grant_id=?) ORDER BY q.rowid DESC""",
                    (now, now, dog, grant_id, grant_id),
                )
            ]
        return {"items": items, "enabled": bool(url), "now": now}

    @app.post(path, status_code=201)
    def issue(dog: str, payload: Named, grant_id=scope):
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            return issue_code(c, url, dog, grant_id, payload.name)

    @app.delete(path + "/{key}", status_code=204)
    def revoke(dog: str, key: str, grant_id=scope):
        with db.connect() as c, c:
            require(
                c.execute(
                    """UPDATE quick_devices SET pairing_hash=NULL,token_hash=NULL,revoked_at=COALESCE(revoked_at,?)
                 WHERE id=? AND dog=? AND (? IS NULL OR grant_id=?)""",
                    (int(time.time()), key, dog, grant_id, grant_id),
                ).rowcount,
                404,
            )
        return Response(status_code=204)

    if not guest or not url:
        return

    @app.post("/api/v2/quick-log/pair")
    def pair(request: Request):
        credential = bearer(request, "p1_")
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            now = int(time.time())
            d = active(c, "pairing_hash", credential, now)
            require(d["expires_at"] > now, 401)
            token = "d1_" + secrets.token_urlsafe(32)
            c.execute(
                "UPDATE quick_devices SET pairing_hash=NULL,paired_at=?,token_hash=? WHERE id=?",
                (now, digest(token), d["id"]),
            )
        return PlainTextResponse(token)

    @app.post(LOG_PATH)
    async def upload(request: Request):
        credential = bearer(request, "d1_")
        return await run_in_threadpool(
            store_batch, root, credential, await request.body()
        )
