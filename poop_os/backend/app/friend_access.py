"""Manager-issued, single-dog guest accounts and independent read credentials."""

import secrets
import time
from typing import Literal
from uuid import uuid4

from fastapi import Depends, Response
from pydantic import BaseModel, ConfigDict, Field

from . import quick_log, signer
from .errors import AppError
from .profiles import Named, digest, origin, require


class Sharing(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    share_main: bool


class Invitation(Named):
    share_main: bool = Field(False, strict=True)
    dog_name: str = Field(min_length=1, max_length=48)
    days: int = Field(default=365, ge=1, le=365, strict=True)


def is_friend(c, key):
    return c.execute("SELECT 1 FROM friend_access WHERE grant_id=?", (key,)).fetchone()


def active(c, key):
    grant = c.execute(
        """SELECT g.* FROM grants g JOIN friend_access f ON f.grant_id=g.id
           WHERE g.id=? AND g.dog IN (SELECT id FROM active_dogs) AND g.revoked=0 AND g.expires>?""",
        (key, int(time.time())),
    ).fetchone()
    require(grant, 404)
    return grant


def read_key(c, key):
    token = "r1_" + secrets.token_urlsafe(32)
    c.execute(
        "UPDATE friend_access SET api_hash=? WHERE grant_id=?", (digest(token), key)
    )
    return token


def credentials(c, key, reader):
    g = active(c, key)
    return dict(
        id=key,
        dog=g["dog"],
        expires=g["expires"],
        reader=reader,
        api_reader=read_key(c, key),
    )


def renew(c, grant, reader):
    c.execute(
        "UPDATE grants SET reader=?,expires=? WHERE id=?",
        (digest(reader), int(time.time()) + 90 * 86400, grant["id"]),
    )
    return credentials(c, grant["id"], reader)


def routes(app, root, admin):
    db = root.repository.database
    settings = root.settings
    url = origin(settings.public_url)
    private = [Depends(admin)]

    @app.post("/api/v2/friends", status_code=201, dependencies=private)
    def create(payload: Invitation):
        require(url and db.installation()["ready"])
        dog, key = uuid4().hex, uuid4().hex
        reader = secrets.token_urlsafe(32)
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO dogs(id,name) VALUES(?,?)", (dog, payload.dog_name))
            c.execute(
                """INSERT INTO grants(id,dog,label,access,editor,reader,expires)
                         VALUES(?,?,?,'all',1,?,?)""",
                (
                    key,
                    dog,
                    payload.name,
                    digest(reader),
                    int(time.time()) + payload.days * 86400,
                ),
            )
            c.execute(
                "INSERT INTO friend_access(grant_id,share_main) VALUES(?,?)",
                (key, payload.share_main),
            )
            result = credentials(c, key, reader)
        root._sync_mqtt()
        return result

    @app.patch("/api/v2/friends/{key}", status_code=204, dependencies=private)
    def sharing(key: str, payload: Sharing):
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            active(c, key)
            c.execute(
                "UPDATE friend_access SET share_main=? WHERE grant_id=?",
                (payload.share_main, key),
            )
        return Response(status_code=204)

    @app.post("/api/v2/friends/{key}/read-key", dependencies=private)
    def rotate_api(key: str):
        require(url)
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            active(c, key)
            return {"api_reader": read_key(c, key)}

    @app.post("/api/v2/friends/{key}/shortcut", dependencies=private)
    def shortcut(key: str, language: Literal["de", "en"]):
        require(url and signer.configured(settings))
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            grant = active(c, key)
            device = quick_log.issue_code(
                c, url, grant["dog"], key, "Quick Log · iPhone", lifetime=86400
            )
        # Never hold a SQLite write lock while the Mac is signing.
        try:
            content = signer.sign(settings, device["code"], language)
        except (OSError, ValueError, TimeoutError) as exc:
            with db.connect() as c, c:
                c.execute(
                    """UPDATE quick_devices SET pairing_hash=NULL,token_hash=NULL,revoked_at=?
                    WHERE id=?""",
                    (int(time.time()), device["id"]),
                )
            raise AppError(
                "signer",
                "Signieren fehlgeschlagen. Prüfe den Mac und versuche es erneut.",
                502,
            ) from exc
        with db.connect() as c:
            now = int(time.time())
            row = quick_log.active(
                c, "pairing_hash", digest(device["code"].split()[-1]), now
            )
            require(row["expires_at"] > now, 409)
        return Response(
            content,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": 'attachment; filename="Quick-Log.shortcut"',
                "X-Pair-Expires": str(device["expires_at"]),
                "X-Device-Id": device["id"],
            },
        )
