from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .errors import AppError, DatabaseCorruptError
from .timeutil import to_utc_iso, utc_now


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.migrate()
            healthy = self.quick_check()
        except sqlite3.DatabaseError as exc:
            raise DatabaseCorruptError(str(path)) from exc
        if not healthy:
            raise DatabaseCorruptError(str(path))

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")
            yield connection
        finally:
            connection.close()

    def migrate(self) -> None:
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            fresh = not connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1"
            ).fetchone()
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=NORMAL")
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
            connection.commit()
            applied = {
                row[0]
                for row in connection.execute("SELECT version FROM schema_migrations")
            }
            folder = Path(__file__).resolve().parent / "migrations"
            for sql_path in sorted(folder.glob("*.sql")):
                version = int(sql_path.name.split("_", 1)[0])
                if version in applied:
                    continue
                connection.executescript(
                    "BEGIN IMMEDIATE;\n" + sql_path.read_text(encoding="utf-8")
                )
                if version == 5 and fresh:
                    connection.execute(
                        "UPDATE installation SET legacy=0, ready=0, language='en'"
                    )
                    connection.execute("UPDATE dogs SET name='Dog' WHERE id='main'")
                connection.execute(
                    "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                    (version, to_utc_iso(utc_now())),
                )
                connection.commit()
        finally:
            connection.close()

    def installation(self):
        with self.connect() as c:
            return c.execute("SELECT * FROM installation WHERE id=1").fetchone()

    def quick_check(self) -> bool:
        with self.connect() as connection:
            row = connection.execute("PRAGMA quick_check").fetchone()
            return bool(row and row[0] == "ok")

    def migration_versions(self) -> list[int]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            ).fetchall()
        return [row[0] for row in rows]


def require_active(c, dog):
    if not c.execute("SELECT 1 FROM active_dogs WHERE id=?", (dog,)).fetchone():
        raise AppError("inactive", "Profil inaktiv oder nicht gefunden.", 404)
