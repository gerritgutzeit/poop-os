from __future__ import annotations

import csv
import io
import logging
import sqlite3
from bisect import bisect_right
from datetime import datetime, timedelta

from .config import Settings
from .errors import AppError
from .repository import Event, Repository
from .schemas import CreateEvent, PatchEvent
from .timeutil import ensure_zone, local_day_start, to_utc_iso

logger = logging.getLogger("poop_os")


class Clock:
    def now(self) -> datetime:
        from .timeutil import utc_now

        return utc_now()


def normalize_accuracy(value: float | None) -> float | None:
    if value is None:
        return None
    return round(float(value), 1)


def normalize_coordinate(value: float | None) -> float | None:
    return None if value is None else round(value, 7)


def check_location(
    latitude: float | None, longitude: float | None, accuracy: float | None
) -> None:
    if (latitude is None) != (longitude is None):
        raise AppError(
            "validation_error", "Breiten- und Längengrad nur gemeinsam angeben.", 400
        )
    if latitude is None and accuracy is not None:
        raise AppError("validation_error", "Genauigkeit nur mit Ort angeben.", 400)


def same_event(stored: Event, incoming: Event) -> bool:
    return (
        normalize_coordinate(stored.latitude) == incoming.latitude
        and normalize_coordinate(stored.longitude) == incoming.longitude
        and stored.occurred_at == incoming.occurred_at
        and normalize_accuracy(stored.accuracy_m) == incoming.accuracy_m
        and stored.source == incoming.source
    )


class Service:
    def __init__(self, settings: Settings, repository: Repository, mqtt, clock: Clock | None = None) -> None:
        self.settings = settings
        self.repository = repository
        self.mqtt = mqtt
        self.clock = clock or Clock()
        self.zone = ensure_zone(settings.timezone)

    def create(self, payload: CreateEvent, allowed_sources: set[str]) -> tuple[str, Event]:
        if payload.source not in allowed_sources:
            raise AppError("validation_error", "Quelle nicht erlaubt.", 400)
        check_location(payload.latitude, payload.longitude, payload.accuracy_m)
        occurred = self._checked_time(payload.occurred_at)
        now = to_utc_iso(self.clock.now())
        incoming = Event(
            id=str(payload.id).lower(),
            latitude=normalize_coordinate(payload.latitude),
            longitude=normalize_coordinate(payload.longitude),
            accuracy_m=normalize_accuracy(payload.accuracy_m),
            occurred_at=occurred,
            created_at=now,
            updated_at=now,
            source=payload.source,
        )
        try:
            status, stored = self.repository.insert_or_existing(incoming)
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc
        if status == "created":
            logger.info("Ereignis created %s", incoming.id)
            self._sync_mqtt()
            return "created", stored
        if same_event(stored, incoming):
            logger.info("Ereignis duplicate %s", incoming.id)
            return "duplicate", stored
        logger.info("Ereignis conflict %s", incoming.id)
        return "conflict", stored

    def list_events(self, start: str | None, end: str | None, limit: int) -> list[Event]:
        bounded = min(max(limit, 1), 10000)
        try:
            start_iso = to_utc_iso(self._parse_bound(start)) if start else None
            end_iso = to_utc_iso(self._parse_bound(end)) if end else None
            return self.repository.list_events(start_iso, end_iso, bounded)
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc

    def get(self, event_id: str) -> Event:
        self._require_uuid(event_id)
        try:
            event = self.repository.get(event_id.lower())
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc
        if event is None:
            raise AppError("not_found", "Ereignis nicht gefunden.", 404)
        return event

    def patch(self, event_id: str, payload: PatchEvent, fields: set[str]) -> Event:
        current = self.get(event_id)
        if not fields:
            raise AppError("validation_error", "Keine Änderung angegeben.", 400)
        lat_set = "latitude" in fields
        lon_set = "longitude" in fields
        if lat_set != lon_set:
            raise AppError(
                "validation_error",
                "Breiten- und Längengrad nur gemeinsam ändern.",
                400,
            )
        # Two null values leave the place unchanged, as they always have.
        latitude, longitude = current.latitude, current.longitude
        if payload.latitude is not None or payload.longitude is not None:
            latitude = normalize_coordinate(payload.latitude)
            longitude = normalize_coordinate(payload.longitude)
        if "accuracy_m" in fields:
            accuracy = normalize_accuracy(payload.accuracy_m)
        else:
            accuracy = current.accuracy_m
        check_location(latitude, longitude, accuracy)
        if "occurred_at" in fields and payload.occurred_at is not None:
            occurred = self._checked_time(payload.occurred_at)
        else:
            occurred = current.occurred_at
        updated = to_utc_iso(self.clock.now())
        try:
            stored = self.repository.update(
                current.id, latitude, longitude, accuracy, occurred, updated
            )
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc
        if stored is None:
            raise AppError("not_found", "Ereignis nicht gefunden.", 404)
        logger.info("Ereignis updated %s", current.id)
        self._sync_mqtt()
        return stored

    def delete(self, event_id: str) -> None:
        current = self.get(event_id)
        try:
            deleted = self.repository.delete(current.id)
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc
        if not deleted:
            raise AppError("not_found", "Ereignis nicht gefunden.", 404)
        logger.info("Ereignis deleted %s", current.id)
        self._sync_mqtt()

    def stats(self, author: str | None = None, now: datetime | None = None) -> dict:
        now = now or self.clock.now()
        try:
            latest = self.repository.latest(author)
            today = to_utc_iso(local_day_start(now, self.zone, 0))
            week = to_utc_iso(local_day_start(now, self.zone, 6))
            month = to_utc_iso(local_day_start(now, self.zone, 29))
            return {
                "last_poop": latest.as_dict() if latest else None,
                "count_today": self.repository.count_since(today, author),
                "count_total": self.repository.count_since(None, author),
                "count_7d": self.repository.count_since(week, author),
                "count_30d": self.repository.count_since(month, author),
                "timezone": self.settings.timezone,
                "server_time": to_utc_iso(now),
                "revision": self.repository.revision(),
            }
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc

    def daily(self, days: int, author: str | None = None) -> dict:
        now = self.clock.now()
        today = now.astimezone(self.zone).date()
        backwards = range(days - 1, -1, -1)
        # Local midnights, so a day lasts 23 or 25 hours when the clocks change.
        starts = [to_utc_iso(local_day_start(now, self.zone, n)) for n in backwards]
        counts = [0] * days
        stats = self.stats(author, now)
        try:
            for occurred in self.repository.times_since(starts[0], author):
                counts[bisect_right(starts, occurred) - 1] += 1
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc
        return {
            "stats": stats,
            "days": [
                {"date": (today - timedelta(days=n)).isoformat(), "count": count}
                for n, count in zip(backwards, counts)
            ],
        }

    def mqtt_snapshot(self) -> dict:
        data = self.stats()
        last = data["last_poop"]["occurred_at"] if data["last_poop"] else ""
        return {
            "last_poop": last,
            "count_today": data["count_today"],
            "count_total": data["count_total"],
        }

    def export_json(self) -> list[dict]:
        try:
            return [event.as_dict() for event in self.repository.list_all_chronological()]
        except sqlite3.Error as exc:
            raise AppError("database_error", "Die Datenbank ist nicht erreichbar.", 500) from exc

    def export_csv(self) -> str:
        events = self.export_json()
        buffer = io.StringIO()
        fieldnames = [
            "id",
            "latitude",
            "longitude",
            "accuracy_m",
            "occurred_at",
            "created_at",
            "updated_at",
            "source",
        ]
        writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for event in events:
            writer.writerow(event)
        return buffer.getvalue()

    def health(self) -> dict | None:
        try:
            self.repository.ping()
        except sqlite3.Error:
            return None
        return {
            "status": "ok",
            "database": "ok",
            "mqtt": self.mqtt.state(),
        }

    def setup(self) -> dict:
        host_port = self.settings.host_port
        return {
            "api_token": self.settings.api_token,
            "external_port": self.settings.external_port,
            "host_port": host_port,
            "host_port_enabled": host_port is not None,
            "timezone": self.settings.timezone,
            "post_path": "/api/v1/poops",
        }

    def _sync_mqtt(self) -> None:
        try:
            self.mqtt.publish_states()
        except Exception:
            logger.warning("MQTT-Synchronisierung fehlgeschlagen, Ereignis bleibt gespeichert")

    def _checked_time(self, value: datetime) -> str:
        from datetime import timezone

        occurred = value.astimezone(timezone.utc)
        now = self.clock.now().astimezone(timezone.utc)
        if occurred > now + timedelta(minutes=15):
            raise AppError("validation_error", "Zeitpunkt liegt zu weit in der Zukunft.", 400)
        if occurred < datetime(2024, 1, 1, tzinfo=timezone.utc):
            raise AppError("validation_error", "Zeitpunkt liegt vor 2024.", 400)
        return to_utc_iso(occurred)

    def _parse_bound(self, value: str) -> datetime:
        from .timeutil import parse_iso

        try:
            return parse_iso(value)
        except ValueError as exc:
            raise AppError("validation_error", "Ungültiger Zeitraum.", 400) from exc

    def _require_uuid(self, value: str) -> None:
        from uuid import UUID

        try:
            UUID(value)
        except ValueError as exc:
            raise AppError("validation_error", "Ungültige ID.", 400) from exc
