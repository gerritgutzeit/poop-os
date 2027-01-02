from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from .db import Database, require_active


@dataclass(frozen=True)
class Event:
    id: str
    latitude: float | None
    longitude: float | None
    accuracy_m: float | None
    occurred_at: str
    created_at: str
    updated_at: str
    source: str
    author: str | None = None

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "accuracy_m": self.accuracy_m,
            "occurred_at": self.occurred_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "source": self.source,
        }


def _row_to_event(row: sqlite3.Row) -> Event:
    return Event(
        id=row["id"],
        latitude=row["latitude"],
        longitude=row["longitude"],
        accuracy_m=row["accuracy_m"],
        occurred_at=row["occurred_at"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        source=row["source"],
        author=row["author"],
    )


class Repository:
    def __init__(
        self, database: Database, dog: str = "main", author: str | None = None
    ) -> None:
        self.dog = dog
        self.author = author
        self.database = database

    def ping(self) -> None:
        with self.database.connect() as connection:
            connection.execute("SELECT 1").fetchone()

    def get(self, event_id: str) -> Event | None:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM poop_events WHERE dog = ? AND id = ?",
                (
                    self.dog,
                    event_id,
                ),
            ).fetchone()
        return _row_to_event(row) if row else None

    def insert_or_existing(self, event: Event) -> tuple[str, Event]:
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            require_active(connection, self.dog)
            try:
                row = connection.execute(
                    "SELECT * FROM poop_events WHERE dog = ? AND id = ?",
                    (
                        self.dog,
                        event.id,
                    ),
                ).fetchone()
                if row and self.author and row["author"] != self.author:
                    from .errors import AppError

                    raise AppError("conflict", "ID vergeben.", 409)
                if row:
                    connection.rollback()
                    return "existing", _row_to_event(row)
                connection.execute(
                    """
                    INSERT INTO poop_events (
                        id, latitude, longitude, accuracy_m,
                        occurred_at, created_at, updated_at, source, dog, author
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event.id,
                        event.latitude,
                        event.longitude,
                        event.accuracy_m,
                        event.occurred_at,
                        event.created_at,
                        event.updated_at,
                        event.source,
                        self.dog,
                        self.author,
                    ),
                )
                _bump(connection)
                connection.commit()
            except sqlite3.IntegrityError:
                connection.rollback()
                row = connection.execute(
                    "SELECT * FROM poop_events WHERE dog = ? AND id = ?",
                    (
                        self.dog,
                        event.id,
                    ),
                ).fetchone()
                if row and self.author and row["author"] != self.author:
                    from .errors import AppError

                    raise AppError("conflict", "ID vergeben.", 409)
                if row:
                    return "existing", _row_to_event(row)
                raise
        return "created", event

    def list_events(
        self,
        start: str | None = None,
        end: str | None = None,
        limit: int = 10000,
        offset: int = 0,
        author: str | None = None,
    ) -> list[Event]:
        clauses: list[str] = ["dog=?"]
        params: list[object] = [self.dog]
        if author is not None:
            clauses.append("author=?")
            params.append(author)
        if start is not None:
            clauses.append("occurred_at >= ?")
            params.append(start)
        if end is not None:
            clauses.append("occurred_at <= ?")
            params.append(end)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit, offset])
        with self.database.connect() as connection:
            rows = connection.execute(
                f"""
                SELECT * FROM poop_events
                {where}
                ORDER BY occurred_at DESC, created_at DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                params,
            ).fetchall()
        return [_row_to_event(row) for row in rows]

    def list_all_chronological(self) -> list[Event]:
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM poop_events WHERE dog=?
                ORDER BY occurred_at ASC, created_at ASC, id ASC
                """,
                (self.dog,),
            ).fetchall()
        return [_row_to_event(row) for row in rows]

    def update(
        self,
        event_id: str,
        latitude: float | None,
        longitude: float | None,
        accuracy_m: float | None,
        occurred_at: str,
        updated_at: str,
    ) -> Event | None:
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            require_active(connection, self.dog)
            cursor = connection.execute(
                """
                UPDATE poop_events
                SET latitude = ?, longitude = ?, accuracy_m = ?,
                    occurred_at = ?, updated_at = ?
                WHERE dog = ? AND id = ? AND (? IS NULL OR author=?)
                """,
                (
                    latitude,
                    longitude,
                    accuracy_m,
                    occurred_at,
                    updated_at,
                    self.dog,
                    event_id,
                    self.author,
                    self.author,
                ),
            )
            if cursor.rowcount == 0:
                connection.rollback()
                return None
            _bump(connection)
            connection.commit()
            row = connection.execute(
                "SELECT * FROM poop_events WHERE dog = ? AND id = ?",
                (
                    self.dog,
                    event_id,
                ),
            ).fetchone()
        return _row_to_event(row) if row else None

    def delete(self, event_id: str) -> bool:
        with self.database.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            require_active(connection, self.dog)
            cursor = connection.execute(
                "DELETE FROM poop_events WHERE dog=? AND id=? AND (? IS NULL OR author=?)",
                (self.dog, event_id, self.author, self.author),
            )
            if cursor.rowcount == 0:
                connection.rollback()
                return False
            _bump(connection)
            connection.commit()
        return True

    def latest(self, author: str | None = None) -> Event | None:
        rows = self.list_events(limit=1, author=author)
        return rows[0] if rows else None

    def count_since(self, start_iso: str | None, author: str | None = None) -> int:
        where, params = self._since(start_iso or "", author)
        with self.database.connect() as connection:
            row = connection.execute(
                f"SELECT COUNT(*) AS n FROM poop_events WHERE {where}", params
            ).fetchone()
        return int(row["n"])

    def times_since(self, start_iso: str, author: str | None = None) -> list[str]:
        where, params = self._since(start_iso, author)
        with self.database.connect() as connection:
            rows = connection.execute(
                f"SELECT occurred_at FROM poop_events WHERE {where}", params
            ).fetchall()
        return [row["occurred_at"] for row in rows]

    def _since(self, start_iso: str, author: str | None) -> tuple[str, tuple]:
        # Without an author the index on dog and time answers the query on its own.
        if author is None:
            return "dog=? AND occurred_at>=?", (self.dog, start_iso)
        return "dog=? AND occurred_at>=? AND author=?", (self.dog, start_iso, author)

    def revision(self) -> str:
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT MAX(updated_at) AS updated, COUNT(*) AS n FROM poop_events WHERE dog=?",
                (self.dog,),
            ).fetchone()
            state = connection.execute(
                "SELECT revision FROM sync_state WHERE id = 1"
            ).fetchone()
        sequence = int(state["revision"]) if state else 0
        return f"{row['updated'] or '0'}:{row['n']}:{sequence}"


def _bump(connection) -> None:
    connection.execute("UPDATE sync_state SET revision = revision + 1 WHERE id = 1")
