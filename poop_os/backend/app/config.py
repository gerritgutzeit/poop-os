from __future__ import annotations

import json
import logging
import os
import secrets

import httpx
from dataclasses import dataclass
from pathlib import Path

from .constants import EXTERNAL_PORT, INGRESS_PORT
from .timeutil import ensure_zone

logger = logging.getLogger("poop_os")
SUPERVISOR_SOCKET = Path("/run/supervisor/api/supervisor.sock")


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    database_path: Path
    timezone: str
    log_level: str
    api_token: str
    ingress_port: int
    external_port: int
    supervisor_token: str | None
    static_dir: Path | None
    enforce_ingress_acl: bool
    host_port: int | None
    mqtt_host: str | None
    mqtt_port: int | None
    mqtt_username: str | None
    mqtt_password: str | None
    mqtt_ssl: bool
    manager: str = ""
    public_url: str = ""
    relay_host_url: str = ""
    relay_url: str = ""
    relay_token: str = ""
    relay_admin_token: str = ""


def _option(name, default=None):
    return os.environ.get("POOP_OS_" + name, os.environ.get("HANNI_" + name, default))


def database_file(data_dir: Path) -> Path:
    legacy = data_dir / "hanni_poop_map.db"
    current = data_dir / "poop_os.db"
    if legacy.exists() and current.exists():
        raise RuntimeError(
            "Two journals found. Back up the data directory and choose one before starting."
        )
    return legacy if legacy.exists() else current


def load_settings() -> Settings:
    if _option("DATA_DIR"):
        data_dir = Path(_option("DATA_DIR"))
    elif Path("/data").is_dir():
        data_dir = Path("/data")
    else:
        data_dir = Path.cwd() / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    options = _read_options(data_dir / "options.json")
    timezone_name = str(
        options.get("timezone") or _option("TIMEZONE") or "Europe/Berlin"
    )
    zone = ensure_zone(timezone_name)
    timezone_name = getattr(zone, "key", timezone_name)

    log_level = str(options.get("log_level") or _option("LOG_LEVEL") or "info").lower()
    if log_level not in {"debug", "info", "warning", "error"}:
        log_level = "info"

    option_token = options.get("api_token")
    if isinstance(option_token, str) and option_token.strip():
        api_token = option_token.strip()
    else:
        api_token = _load_or_create_token(data_dir / "api_token")

    supervisor_token = os.environ.get("SUPERVISOR_TOKEN") or None
    static_env = _option("STATIC_DIR")
    static_dir = Path(static_env) if static_env else None
    host_port = _read_host_port(supervisor_token, EXTERNAL_PORT)

    mqtt_host = _option("MQTT_HOST") or None
    mqtt_port_raw = _option("MQTT_PORT")
    return Settings(
        manager=options.get("manager_user_id") or "",
        public_url=(options.get("public_url") or "").rstrip("/"),
        relay_host_url=(options.get("relay_host_url") or "").strip().rstrip("/"),
        relay_url=(options.get("relay_url") or "").rstrip("/"),
        relay_token=options.get("relay_token") or "",
        relay_admin_token=(options.get("relay_admin_token") or "").strip(),
        data_dir=data_dir,
        database_path=database_file(data_dir),
        timezone=timezone_name,
        log_level=log_level,
        api_token=api_token,
        ingress_port=int(_option("INGRESS_PORT", INGRESS_PORT)),
        external_port=int(_option("EXTERNAL_PORT", EXTERNAL_PORT)),
        supervisor_token=supervisor_token,
        static_dir=static_dir,
        enforce_ingress_acl=bool(supervisor_token) or data_dir == Path("/data"),
        host_port=host_port,
        mqtt_host=mqtt_host,
        mqtt_port=int(mqtt_port_raw) if mqtt_port_raw else None,
        mqtt_username=_option("MQTT_USERNAME") or None,
        mqtt_password=_option("MQTT_PASSWORD") or None,
        mqtt_ssl=_option("MQTT_SSL", "").lower() in {"1", "true", "yes"},
    )


def _read_options(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        logger.warning("options.json ist kein gültiges JSON")
        return {}
    return data if isinstance(data, dict) else {}


def _load_or_create_token(path: Path) -> str:
    if path.is_file():
        existing = path.read_text(encoding="utf-8").strip()
        if existing:
            return existing
    token = secrets.token_urlsafe(32)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    logger.info("API-Schlüssel wurde erzeugt und gespeichert")
    return token


def _read_host_port(supervisor_token: str | None, container_port: int) -> int | None:
    if not supervisor_token and not SUPERVISOR_SOCKET.is_socket():
        return None
    payload = supervisor_json("/addons/self/info", supervisor_token)
    if not payload:
        return None
    data = payload.get("data", payload)
    network = data.get("network") if isinstance(data, dict) else None
    if not isinstance(network, dict):
        return None
    value = network.get(f"{container_port}/tcp")
    if value in (None, "", 0, "0", "null"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def supervisor_json(path: str, token: str | None) -> dict | None:
    # Supervisor identifies the calling app by its private socket on newer HA OS.
    # Older installations still require the token on the supervisor network.
    try:
        if SUPERVISOR_SOCKET.is_socket():
            transport = httpx.HTTPTransport(uds=str(SUPERVISOR_SOCKET))
            with httpx.Client(
                transport=transport, timeout=5, trust_env=False
            ) as client:
                response = client.get("http://localhost" + path)
        elif token:
            response = httpx.get(
                "http://supervisor" + path,
                headers={"Authorization": "Bearer " + token},
                timeout=5,
                trust_env=False,
            )
        else:
            return None
        payload = response.raise_for_status().json()
        return payload if isinstance(payload, dict) else None
    except (httpx.HTTPError, OSError, ValueError):
        return None
