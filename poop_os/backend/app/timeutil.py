from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_utc_iso(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("timezone required")
    normalized = value.astimezone(timezone.utc).replace(microsecond=0)
    return normalized.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def parse_iso(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise ValueError("timezone required")
    return parsed.astimezone(timezone.utc)


def ensure_zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("Europe/Berlin")


def local_day_start(now: datetime, zone: ZoneInfo, days_back: int = 0) -> datetime:
    local = now.astimezone(zone)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if days_back:
        start = start - timedelta(days=days_back)
    return start.astimezone(timezone.utc)


def seconds_until_next_local_midnight(now: datetime, zone: ZoneInfo) -> float:
    local = now.astimezone(zone)
    next_date = (local + timedelta(days=1)).date()
    target = datetime(next_date.year, next_date.month, next_date.day, tzinfo=zone)
    return max(1.0, (target - local).total_seconds())
