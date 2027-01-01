"""Manager-only profile lifecycle. No destructive operation runs on a guest listener."""

import time

from fastapi import Depends, Request, Response
from pydantic import BaseModel, ConfigDict, StrictBool

from .errors import AppError
from .profiles import Named, require


class Status(BaseModel):
    model_config = ConfigDict(extra="forbid")
    active: StrictBool


def routes(app, root, admin):
    db = root.repository.database
    private = [Depends(admin)]

    @app.get("/api/v2/dogs", dependencies=private)
    def overview():
        with db.connect() as c:
            return [
                dict(row)
                for row in c.execute(
                    """
                SELECT d.id,d.name,i.since,
                    (SELECT count(*) FROM poop_events WHERE dog=d.id) AS entries,
                    (SELECT max(occurred_at) FROM poop_events WHERE dog=d.id) AS latest,
                    (SELECT count(*) FROM quick_devices q LEFT JOIN grants g ON q.grant_id=g.id
                     WHERE q.dog=d.id AND q.revoked_at IS NULL AND (q.paired_at IS NOT NULL OR q.expires_at>:now)
                     AND (q.grant_id IS NULL OR (g.revoked=0 AND g.expires>:now))) AS devices,
                    (SELECT count(*) FROM grants g LEFT JOIN friend_access f ON f.grant_id=g.id
                     WHERE g.revoked=0 AND g.expires>:now AND (
                      g.dog=d.id OR (d.id='main' AND f.share_main AND g.dog IN (SELECT id FROM active_dogs))
                      OR EXISTS (SELECT 1 FROM guest_dogs x WHERE x.dog=d.id AND x.grant_id=g.id))) AS guests,
                    (SELECT count(*) FROM shares WHERE dog=d.id AND (revoked=0 OR pending IS NOT NULL)) AS shares,
                    (SELECT g.label FROM grants g LEFT JOIN friend_access f ON f.grant_id=g.id
                     LEFT JOIN guest_dogs x ON x.grant_id=g.id
                     WHERE (f.grant_id IS NOT NULL AND g.dog=d.id) OR x.dog=d.id LIMIT 1) AS guest,
                    (SELECT count(*) FROM guest_dogs x JOIN grants g ON x.grant_id=g.id WHERE g.dog=d.id) AS dependents
                FROM dogs d LEFT JOIN inactive_dogs i ON i.dog=d.id
                ORDER BY i.since IS NOT NULL,d.id!='main',d.rowid""",
                    {"now": int(time.time())},
                )
            ]

    @app.patch("/api/v2/dogs/{dog}/status", dependencies=private, status_code=204)
    def status(dog: str, payload: Status, request: Request):
        require(dog != "main")
        # A pause waits for any ongoing sync and does not discard unsent shares.
        with request.app.state.sync.lock, db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            require(c.execute("SELECT id FROM dogs WHERE id=?", (dog,)).fetchone(), 404)
            if payload.active:
                c.execute("DELETE FROM inactive_dogs WHERE dog=?", (dog,))
            else:
                c.execute(
                    "INSERT OR IGNORE INTO inactive_dogs(dog,since) VALUES(?,?)",
                    (dog, int(time.time())),
                )
        root._sync_mqtt()
        return Response(status_code=204)

    @app.delete("/api/v2/dogs/{dog}", dependencies=private, status_code=204)
    def delete(dog: str, payload: Named, request: Request):
        require(dog != "main")
        with request.app.state.sync.lock, db.connect() as c, c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute(
                "SELECT d.name,i.since FROM dogs d LEFT JOIN inactive_dogs i ON i.dog=d.id WHERE d.id=?",
                (dog,),
            ).fetchone()
            require(row, 404)
            if row["since"] is None or row["name"] != payload.name:
                raise AppError(
                    "confirm",
                    "Erst deaktivieren und den aktuellen Namen bestätigen.",
                    409,
                )
            if c.execute(
                "SELECT 1 FROM shares WHERE dog=? AND (revoked=0 OR pending IS NOT NULL)",
                (dog,),
            ).fetchone():
                raise AppError(
                    "shared",
                    "Zuerst ausgehende Freigaben widerrufen und übertragen.",
                    409,
                )
            if c.execute(
                "SELECT 1 FROM guest_dogs x JOIN grants g ON x.grant_id=g.id WHERE g.dog=?",
                (dog,),
            ).fetchone():
                raise AppError(
                    "linked", "Andere Hunde hängen an diesem Gastzugang.", 409
                )
            # Never cascade a deletion from a guest's dog to the parent grant or sibling profiles.
            c.execute(
                "DELETE FROM quick_receipts WHERE device IN (SELECT id FROM quick_devices WHERE dog=?)",
                (dog,),
            )
            c.execute("DELETE FROM quick_devices WHERE dog=?", (dog,))
            c.execute("DELETE FROM poop_events WHERE dog=?", (dog,))
            c.execute("DELETE FROM shares WHERE dog=?", (dog,))
            c.execute("DELETE FROM guest_dogs WHERE dog=?", (dog,))
            c.execute(
                "DELETE FROM friend_access WHERE grant_id IN (SELECT id FROM grants WHERE dog=?)",
                (dog,),
            )
            c.execute("DELETE FROM grants WHERE dog=?", (dog,))
            c.execute("DELETE FROM dogs WHERE id=?", (dog,))
            c.execute("UPDATE sync_state SET revision=revision+1 WHERE id=1")
        # Keep published until MQTT has sent empty retained discovery and state messages.
        root._sync_mqtt()
        return Response(status_code=204)
