"""Guest grants scope a shared profile and independently owned guest dogs."""

from __future__ import annotations

import hashlib
import secrets
import time
from typing import Literal
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import Depends, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .db import require_active
from .errors import AppError
from .repository import Repository
from .schemas import CreateEvent, PatchEvent
from .service import Service


class Named(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=48)


class FirstProfile(Named):
    language: Literal["de", "en"]


class Rights(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dog_limit: int = Field(default=0, ge=0, le=10, strict=True)
    access: Literal["stats", "own", "all"] = "own"
    editor: bool = True


class Grant(Named, Rights):
    days: int = Field(default=90, ge=1, le=365)


def origin(url):
    try:
        u = urlsplit(url)
        if (
            u.scheme == "https"
            and u.hostname
            and not (
                u.username
                or u.password
                or u.query
                or u.fragment
                or u.path
                or "\\" in url
            )
        ):
            return url
    except ValueError:
        pass
    return ""


def manager(request, settings):
    if not settings.enforce_ingress_acl:
        return True
    return bool(
        settings.manager and request.headers.get("X-Remote-User-Id") == settings.manager
    )


def require(ok, code=403):
    if not ok:
        raise AppError(
            "denied",
            {
                401: "Schlüssel fehlt, ist abgelaufen oder ungültig.",
                404: "Nicht gefunden.",
            }.get(code, "Keine Berechtigung."),
            code,
        )


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def scoped(root, dog, author=None, *, include_inactive=False):
    db = root.repository.database
    with db.connect() as c:
        if include_inactive:
            require(c.execute("SELECT id FROM dogs WHERE id=?", (dog,)).fetchone(), 404)
        else:
            require_active(c, dog)
    return Service(root.settings, Repository(db, dog, author), root.mqtt, root.clock)


def routes(app, root, guest=False):
    from . import dog_admin, friend_access, signer

    settings = root.settings
    db = root.repository.database

    def gate(request: Request):
        if not guest:
            return None
        kind, _, token = request.headers.get("authorization", "").partition(" ")
        require(kind.lower() == "bearer" and token and origin(settings.public_url), 401)
        with db.connect() as c:
            grant = c.execute(
                """SELECT g.*, (SELECT count(*) FROM guest_dogs WHERE grant_id=g.id) AS dog_count,
                          g.writer=:hash AS posting, f.grant_id IS NOT NULL AS friend,
                          f.share_main, f.api_hash=:hash AS api_only
                   FROM grants g LEFT JOIN friend_access f ON f.grant_id=g.id
                   WHERE (g.writer=:hash OR g.reader=:hash OR f.api_hash=:hash)
                     AND (g.dog IN (SELECT id FROM active_dogs) OR EXISTS (
                          SELECT 1 FROM guest_dogs x JOIN active_dogs a ON x.dog=a.id WHERE x.grant_id=g.id))
                     AND g.revoked=0 AND g.expires>:now""",
                {"hash": digest(token), "now": int(time.time())},
            ).fetchone()
        require(grant, 401)
        if grant["posting"]:
            require(
                request.method == "POST"
                and request.url.path == f"/api/v2/dogs/{grant['dog']}/events"
            )
        grant = dict(grant)
        if grant["api_only"]:
            require(
                request.method == "GET"
                and request.url.path
                in {
                    "/api/v2/profiles",
                    f"/api/v2/dogs/{grant['dog']}/events",
                    f"/api/v2/dogs/{grant['dog']}/data",
                    f"/api/v2/dogs/{grant['dog']}/stats",
                }
            )
            grant["editor"] = False
        grant["managed"] = bool(grant["friend"] and not grant["api_only"])
        dog = request.path_params.get("dog")
        if dog == "main" and grant["share_main"] and not grant["api_only"]:
            grant.update(dog=dog, editor=False, access="all", managed=False)
        elif dog and dog != grant["dog"]:
            with db.connect() as c:
                owned = c.execute(
                    "SELECT 1 FROM guest_dogs WHERE grant_id=? AND dog=?",
                    (grant["id"], dog),
                ).fetchone()
            if owned:
                grant.update(dog=dog, editor=True, access="all", managed=True)
        return grant

    def admin(request: Request):
        require(not guest and manager(request, settings))

    def dog_service(dog: str, request: Request, g=Depends(gate)):
        if g:
            require(g["dog"] == dog, 404)
            if request.method != "GET":
                require(g["editor"])
        elif dog != "main" or request.method != "GET":
            admin(request)
        # On their own profile the guest may correct host-entered events as well.
        author = g["id"] if g else None
        if g and g.get("managed") and request.method in ("PATCH", "DELETE"):
            author = None
        return scoped(root, dog, author)

    @app.get("/api/v2/profiles")
    def profiles(request: Request, g=Depends(gate)):
        owner = not guest and manager(request, settings)
        installation = db.installation()
        if not guest and not owner:
            # Show only setup metadata and the requester's own ID before enrolment.
            require(not installation["ready"])
        with db.connect() as c:
            dogs = [
                dict(d)
                for d in c.execute(
                    "SELECT * FROM dogs WHERE (? OR id=?) AND id IN (SELECT id FROM active_dogs) ORDER BY rowid",
                    (owner, g["dog"] if g else "main"),
                )
            ]
            if g:
                if dogs:
                    dogs[0].update(
                        editor=bool(g["editor"]),
                        access=g["access"],
                        managed=g["managed"],
                    )
                if g["share_main"] and not g["api_only"]:
                    main = c.execute(
                        "SELECT id,name FROM dogs WHERE id='main'"
                    ).fetchone()
                    dogs.append(dict(main, managed=False, editor=False, access="all"))
                for row in c.execute(
                    "SELECT d.* FROM dogs d JOIN guest_dogs x ON x.dog=d.id WHERE x.grant_id=? AND d.id IN (SELECT id FROM active_dogs) ORDER BY d.rowid",
                    (g["id"],),
                ):
                    dogs.append(dict(row, managed=True, editor=True, access="all"))
                require(dogs, 401)
        return dict(
            onboarding=not guest and not installation["ready"],
            language=installation["language"],
            timezone=settings.timezone,
            has_manager=bool(settings.manager) or owner,
            relay_ready=owner and request.app.state.sync.mode in ("host", "client"),
            dogs=dogs if guest or owner else [],
            dog_limit=g["dog_limit"] if g else 0,
            dog_count=g["dog_count"] if g else 0,
            manager=owner,
            friend=bool(g and g["friend"]),
            signer_ready=owner and signer.configured(settings),
            guest=guest,
            editor=bool(g["editor"]) if g else owner,
            access=g["access"] if g else "all",
            public_url=origin(settings.public_url) if owner else "",
            user_id=request.headers.get("X-Remote-User-Id", "") if not guest else "",
        )

    @app.get("/api/v2/dogs/{dog}/data")
    def data(
        request: Request, s=Depends(dog_service), g=Depends(gate), revision: str = ""
    ):
        stats = s.stats()
        if not g and revision == stats["revision"]:
            return {"stats": stats}
        events = s.repository.list_all_chronological()
        if g and g["access"] == "own":
            events = [e for e in events if e.author == g["id"]]
            stats = summary(events, s)
        if g and g["access"] == "stats":
            events = []
            stats["last_poop"] = None
        if g:
            stats.pop("revision", None)
        return dict(
            stats=stats,
            rights=dict(
                editor=bool(g["editor"]), access=g["access"], dog_limit=g["dog_limit"]
            )
            if g
            else None,
            events=[
                dict(
                    e.as_dict(),
                    editable=bool(
                        g["editor"] and (g.get("managed") or g["id"] == e.author)
                    )
                    if g
                    else manager(request, settings),
                )
                for e in reversed(events)
            ],
        )

    @app.get("/api/v2/dogs/{dog}/stats")
    def daily(
        s=Depends(dog_service),
        g=Depends(gate),
        days: int = Query(30, ge=1, le=90),
    ):
        result = s.daily(days, g["id"] if g and g["access"] == "own" else None)
        if g:
            result["stats"].pop("revision", None)
            if g["access"] == "stats":
                result["stats"]["last_poop"] = None
        return result

    @app.get("/api/v2/dogs/{dog}/events")
    def recent(
        s=Depends(dog_service),
        g=Depends(gate),
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0, le=2147483647),
    ):
        require(not g or g["access"] != "stats")
        rows = s.repository.list_events(
            limit=limit + 1,
            offset=offset,
            author=g["id"] if g and g["access"] == "own" else None,
        )
        return {
            "events": [row.as_dict() for row in rows[:limit]],
            "next_offset": offset + limit if len(rows) > limit else None,
        }

    @app.post("/api/v2/dogs/{dog}/events")
    def add(payload: CreateEvent, s=Depends(dog_service)):
        status, _ = s.create(payload, {"manual", "ios_shortcut"})
        return JSONResponse(
            {"status": status, "id": str(payload.id)},
            status_code={"created": 201, "duplicate": 200, "conflict": 409}[status],
        )

    @app.patch("/api/v2/dogs/{dog}/events/{event_id}")
    def patch(event_id: str, payload: PatchEvent, s=Depends(dog_service)):
        s.patch(event_id, payload, payload.model_fields_set)
        return Response(status_code=204)

    @app.delete("/api/v2/dogs/{dog}/events/{event_id}")
    def remove(event_id: str, s=Depends(dog_service)):
        s.delete(event_id)
        return Response(status_code=204)

    from . import quick_log

    quick_log.routes(app, root, guest, gate)

    if guest:

        @app.post("/api/v2/dogs")
        def add_guest_dog(payload: Named, g=Depends(gate)):
            dog = uuid4().hex
            with db.connect() as c, c:
                c.execute("BEGIN IMMEDIATE")
                row = c.execute(
                    """SELECT dog_limit,(SELECT count(*) FROM guest_dogs WHERE grant_id=grants.id) AS used
                    FROM grants WHERE id=? AND reader=? AND revoked=0 AND expires>?""",
                    (g["id"], g["reader"], int(time.time())),
                ).fetchone()
                require(row and row["used"] < row["dog_limit"])
                c.execute("INSERT INTO dogs VALUES(?,?)", (dog, payload.name))
                c.execute("INSERT INTO guest_dogs VALUES(?,?)", (dog, g["id"]))
            root._sync_mqtt()
            return {"id": dog}

        @app.patch("/api/v2/dogs/{dog}", status_code=204)
        def rename_guest_dog(dog: str, payload: Named, g=Depends(gate)):
            require(g.get("managed"))
            with db.connect() as c, c:
                c.execute("BEGIN IMMEDIATE")
                require_active(c, dog)
                require(
                    c.execute(
                        "UPDATE dogs SET name=? WHERE id=? AND (id IN (SELECT dog FROM guest_dogs WHERE grant_id=?) OR id IN (SELECT dog FROM grants JOIN friend_access ON grant_id=id WHERE grant_id=? AND revoked=0))",
                        (payload.name, dog, g["id"], g["id"]),
                    ).rowcount,
                    404,
                )
            root._sync_mqtt()
            return Response(status_code=204)

        return

    friend_access.routes(app, root, admin)
    dog_admin.routes(app, root, admin)

    @app.post("/api/v2/onboarding", dependencies=[Depends(admin)], status_code=204)
    def onboard(payload: FirstProfile):
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute(
                "UPDATE installation SET ready=1,language=? WHERE id=1 AND ready=0 AND legacy=0",
                (payload.language,),
            ).rowcount:
                raise AppError(
                    "already_setup", "Die Einrichtung ist bereits abgeschlossen.", 409
                )
            c.execute("UPDATE dogs SET name=? WHERE id='main'", (payload.name,))
        root._sync_mqtt()
        return Response(status_code=204)

    @app.get("/api/v2/dogs/{dog}/export.{fmt}", dependencies=[Depends(admin)])
    def export(dog: str, fmt: Literal["csv", "json"]):
        s = scoped(root, dog, include_inactive=True)
        headers = {
            "Content-Disposition": f'attachment; filename="poop-map-{dog}.{fmt}"'
        }
        if fmt == "csv":
            return Response(s.export_csv(), headers=headers, media_type="text/csv")
        return JSONResponse(s.export_json(), headers=headers)

    @app.post("/api/v2/dogs", dependencies=[Depends(admin)])
    def create_dog(payload: Named):
        dog = uuid4().hex
        with db.connect() as c, c:
            c.execute("INSERT INTO dogs VALUES(?,?)", (dog, payload.name))
        root._sync_mqtt()
        return {"id": dog}

    @app.patch("/api/v2/dogs/{dog}", dependencies=[Depends(admin)])
    def rename(dog: str, payload: Named):
        with db.connect() as c, c:
            require(
                c.execute(
                    "UPDATE dogs SET name=? WHERE id=?", (payload.name, dog)
                ).rowcount,
                404,
            )
        root._sync_mqtt()
        return Response(status_code=204)

    @app.get("/api/v2/grants", dependencies=[Depends(admin)])
    def grants():
        with db.connect() as c:
            return [
                dict(g)
                for g in c.execute(
                    """SELECT g.id,g.dog,g.label,g.access,g.editor,g.expires,g.dog_limit,
                         f.grant_id IS NOT NULL AS friend, f.share_main,
                         (SELECT name FROM dogs WHERE id=g.dog AND id IN (SELECT dog FROM inactive_dogs)) AS paused,
                         (SELECT count(*) FROM guest_dogs WHERE grant_id=g.id) AS used
                       FROM grants g LEFT JOIN friend_access f ON f.grant_id=g.id
                       WHERE g.revoked=0 ORDER BY g.rowid DESC"""
                )
            ]

    @app.post("/api/v2/dogs/{dog}/grants", dependencies=[Depends(admin)])
    def issue(dog: str, payload: Grant):
        require(origin(settings.public_url))
        scoped(root, dog)
        key = uuid4().hex
        reader = secrets.token_urlsafe(32)
        editor = payload.editor and payload.access != "stats"
        writer = secrets.token_urlsafe(32) if editor else None
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            require_active(c, dog)
            c.execute(
                """INSERT INTO grants(id,dog,label,access,editor,reader,writer,expires,dog_limit)
                VALUES(?,?,?,?,?,?,?,?,?)""",
                (
                    key,
                    dog,
                    payload.name,
                    payload.access,
                    editor,
                    digest(reader),
                    digest(writer) if writer else None,
                    int(time.time()) + payload.days * 86400,
                    payload.dog_limit,
                ),
            )
        return {
            "id": key,
            "reader": reader,
            "writer": writer,
            "url": settings.public_url + "/api/v2/dogs/" + dog,
        }

    @app.patch("/api/v2/grants/{key}", dependencies=[Depends(admin)], status_code=204)
    def permissions(key: str, payload: Rights):
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            grant = c.execute(
                "SELECT dog,access,editor,dog_limit FROM grants WHERE id=? AND revoked=0",
                (key,),
            ).fetchone()
            require(grant, 404)
            require(not friend_access.is_friend(c, key))
            updated = dict(grant) | payload.model_dump(exclude_unset=True)
            editor = updated["editor"] and updated["access"] != "stats"
            if not editor:
                quick_log.disable_grant_devices(c, key, grant["dog"])
            c.execute(
                """UPDATE grants SET access=?,editor=?,dog_limit=?,writer=CASE WHEN ? THEN writer ELSE NULL END WHERE id=?""",
                (updated["access"], editor, updated["dog_limit"], editor, key),
            )
        return Response(status_code=204)

    @app.post("/api/v2/grants/{key}/renew", dependencies=[Depends(admin)])
    def rotate(key: str):
        reader = secrets.token_urlsafe(32)
        with db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            grant = c.execute(
                "SELECT * FROM grants WHERE id=? AND revoked=0", (key,)
            ).fetchone()
            require(grant, 404)
            require_active(c, grant["dog"])
            quick_log.disable_grant_devices(c, key)
            if friend_access.is_friend(c, key):
                return friend_access.renew(c, grant, reader)
            writer = secrets.token_urlsafe(32) if grant["editor"] else None
            c.execute(
                "UPDATE grants SET reader=?,writer=?,expires=? WHERE id=?",
                (
                    digest(reader),
                    digest(writer) if writer else None,
                    int(time.time()) + 90 * 86400,
                    key,
                ),
            )
        return {
            "id": key,
            "reader": reader,
            "writer": writer,
            "url": settings.public_url + "/api/v2/dogs/" + grant["dog"],
        }

    @app.delete("/api/v2/grants/{key}", dependencies=[Depends(admin)])
    def revoke(key: str):
        with db.connect() as c, c:
            quick_log.disable_grant_devices(c, key)
            c.execute("UPDATE friend_access SET api_hash=NULL WHERE grant_id=?", (key,))
            c.execute(
                "UPDATE grants SET revoked=1,writer=NULL,reader=NULL WHERE id=?", (key,)
            )
        return Response(status_code=204)


def summary(events, s):
    from .timeutil import local_day_start, to_utc_iso

    now = s.clock.now()

    def count(days):
        start = to_utc_iso(local_day_start(now, s.zone, days - 1))
        return sum(e.occurred_at >= start for e in events)

    return dict(
        count_total=len(events),
        count_today=count(1),
        count_7d=count(7),
        count_30d=count(30),
        timezone=s.settings.timezone,
        server_time=to_utc_iso(now),
        last_poop=events[-1].as_dict() if events else None,
    )
