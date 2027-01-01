from __future__ import annotations

import json
import logging
import random
import threading
from dataclasses import dataclass

from .config import Settings, supervisor_json, SUPERVISOR_SOCKET
from .constants import (
    APP_VERSION,
    AVAILABILITY_TOPIC,
    BIRTH_TOPIC,
    DISCOVERY_TOPIC,
    STATE_LAST,
    STATE_TODAY,
    STATE_TOTAL,
)

logger = logging.getLogger("poop_os")
PROFILE_AVAILABILITY = "poop_os/availability"


@dataclass(frozen=True)
class MqttConfig:
    host: str
    port: int
    username: str | None
    password: str | None
    ssl: bool


def parse_mqtt_service(payload: dict) -> MqttConfig | None:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    if not isinstance(data, dict) or not data.get("host"):
        return None
    return MqttConfig(
        host=str(data["host"]),
        port=int(data.get("port") or 1883),
        username=data.get("username") or None,
        password=data.get("password") or None,
        ssl=bool(data.get("ssl")),
    )


def discovery_payload() -> dict:
    return {
        "dev": {
            "ids": "hanni_poop_map",
            "name": "Hanni Poop Map",
            "mf": "Hanni Poop Map",
            "mdl": "Poop Map",
            "sw": APP_VERSION,
        },
        "o": {"name": "hanni_poop_map", "sw": APP_VERSION},
        "avty_t": AVAILABILITY_TOPIC,
        "pl_avail": "online",
        "pl_not_avail": "offline",
        "cmps": {
            "last_poop": {
                "p": "sensor",
                "name": "Letztes Geschäft",
                "uniq_id": "hanni_poop_map_last_poop",
                "default_entity_id": "sensor.hanni_last_poop",
                "stat_t": STATE_LAST,
                "dev_cla": "timestamp",
                "ic": "mdi:clock-outline",
            },
            "count_today": {
                "p": "sensor",
                "name": "Geschäfte heute",
                "uniq_id": "hanni_poop_map_count_today",
                "default_entity_id": "sensor.hanni_poop_count_today",
                "stat_t": STATE_TODAY,
                "ic": "mdi:counter",
            },
            "count_total": {
                "p": "sensor",
                "name": "Geschäfte gesamt",
                "uniq_id": "hanni_poop_map_count_total",
                "default_entity_id": "sensor.hanni_poop_count_total",
                "stat_t": STATE_TOTAL,
                "ic": "mdi:counter",
            },
        },
    }


def resolve_mqtt_config(settings: Settings) -> MqttConfig | None:
    if settings.supervisor_token or SUPERVISOR_SOCKET.is_socket():
        payload = supervisor_json("/services/mqtt", settings.supervisor_token)
        return parse_mqtt_service(payload) if payload else None
    if settings.mqtt_host:
        return MqttConfig(
            host=settings.mqtt_host,
            port=settings.mqtt_port or 1883,
            username=settings.mqtt_username,
            password=settings.mqtt_password,
            ssl=settings.mqtt_ssl,
        )
    return None


def _reason_ok(reason_code) -> bool:
    if isinstance(reason_code, int):
        return reason_code == 0
    value = getattr(reason_code, "value", None)
    if value is not None:
        try:
            return int(value) == 0
        except (TypeError, ValueError):
            return False
    return not getattr(reason_code, "is_failure", True)


class MqttRuntime:
    def __init__(self, settings: Settings, random_delay=None) -> None:
        self.settings = settings
        self.profiles = None
        self._legacy = True
        self._availability = AVAILABILITY_TOPIC
        self._snapshot = lambda: {"last_poop": "", "count_today": 0, "count_total": 0}
        self._random = random_delay or (lambda: random.uniform(0, 2))
        self._lock = threading.Lock()
        self._client = None
        self._config: MqttConfig | None = None
        self._connected = False
        self._dirty = False
        self._status = "disconnected"
        self._loop = False

    def set_snapshot(self, snapshot) -> None:
        self._snapshot = snapshot

    def state(self) -> str:
        return self._status

    def start(self, client=None) -> None:
        if self.profiles:
            self._legacy = bool(
                self.profiles.repository.database.installation()["legacy"]
            )
            self._availability = (
                AVAILABILITY_TOPIC if self._legacy else PROFILE_AVAILABILITY
            )
        self._config = resolve_mqtt_config(self.settings)
        if self._config is None:
            self._status = "disabled"
            logger.info("MQTT ist deaktiviert")
            return
        if client is None:
            client = self._build_client(self._config)
            self._loop = True
        self._bind(client, self._config)
        self._client = client
        self._status = "disconnected"
        if self._loop:
            client.connect_async(self._config.host, self._config.port)
            client.loop_start()
            logger.info("MQTT-Verbindung zu %s wird aufgebaut", self._config.host)

    def stop(self) -> None:
        client = self._client
        if client is None or not self._loop:
            return
        try:
            client.publish(self._availability, "offline", qos=0, retain=True)
            client.loop_stop()
            client.disconnect()
        except Exception:
            logger.info("MQTT-Verbindung wurde beendet")

    def publish_states(self) -> None:
        if self._status == "disabled":
            return
        with self._lock:
            if not self._connected or self._client is None:
                self._dirty = True
                return
            try:
                self._emit_states()
            except Exception:
                self._dirty = True
                raise
            self._dirty = False

    def republish_all(self) -> None:
        with self._lock:
            if not self._connected or self._client is None:
                self._dirty = True
                return
            if self._legacy:
                self._publish(DISCOVERY_TOPIC, json.dumps(discovery_payload()))
            self._publish(self._availability, "online")
            self._emit_states()
            self._dirty = False

    def handle_connect(self, reason_code) -> None:
        if not _reason_ok(reason_code):
            with self._lock:
                self._connected = False
                self._status = "disconnected"
                self._dirty = True
            return
        with self._lock:
            self._connected = True
            self._status = "connected"
            client = self._client
        if client is not None:
            client.subscribe(BIRTH_TOPIC)
        self.republish_all()

    def handle_disconnect(self) -> None:
        with self._lock:
            self._connected = False
            self._status = "disconnected"
            self._dirty = True

    def handle_message(self, topic: str, payload: bytes) -> None:
        if topic != BIRTH_TOPIC:
            return
        if payload.decode("utf-8", "ignore") != "online":
            return
        delay = self._random()
        timer = threading.Timer(delay, self._republish_safe)
        timer.daemon = True
        timer.start()

    def _republish_safe(self) -> None:
        try:
            self.republish_all()
        except Exception:
            logger.warning("MQTT-Neuveröffentlichung nach Birth fehlgeschlagen")

    def _emit_states(self) -> None:
        if self._legacy:
            snapshot = self._snapshot()
            self._publish(STATE_LAST, snapshot["last_poop"])
            self._publish(STATE_TODAY, str(snapshot["count_today"]))
            self._publish(STATE_TOTAL, str(snapshot["count_total"]))
        if self.profiles:
            publish_profiles(self.profiles, self._publish)

    def _publish(self, topic: str, payload: str) -> None:
        if self._client is None:
            raise RuntimeError("mqtt client missing")
        self._client.publish(topic, payload, qos=0, retain=True)

    def _bind(self, client, config: MqttConfig) -> None:
        client.will_set(self._availability, "offline", qos=0, retain=True)
        if config.username:
            client.username_pw_set(config.username, config.password)
        client.reconnect_delay_set(min_delay=1, max_delay=60)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message

    def _build_client(self, config: MqttConfig):
        import paho.mqtt.client as mqtt

        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="hanni_poop_map" if self._legacy else "poop_os",
            protocol=mqtt.MQTTv311,
        )
        if config.ssl:
            client.tls_set()
        return client

    def _on_connect(
        self, client, userdata, flags, reason_code, properties=None
    ) -> None:
        self.handle_connect(reason_code)

    def _on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties=None
    ) -> None:
        self.handle_disconnect()

    def _on_message(self, client, userdata, message) -> None:
        payload = (
            message.payload
            if isinstance(message.payload, bytes)
            else str(message.payload).encode()
        )
        self.handle_message(message.topic, payload)


def publish_profiles(root, publish):
    """Keep legacy Hanni discovery untouched. Foreign dogs require explicit opt-in."""
    from .profiles import scoped

    db = root.repository.database
    installation = db.installation()
    publish_main = bool(installation["ready"] and not installation["legacy"])
    with db.connect() as c:
        paused = {row[0] for row in c.execute("SELECT dog FROM inactive_dogs")}
        desired = {
            d["id"]: (
                d["name"],
                scoped(root, d["id"], include_inactive=True).mqtt_snapshot(),
            )
            for d in c.execute(
                "SELECT * FROM dogs WHERE id!='main' OR ?", (publish_main,)
            )
        }
        for item in c.execute(
            "SELECT id,data FROM received WHERE data IS NOT NULL AND sensors=1"
        ):
            data = json.loads(item["data"])
            values = dict(data["counts"])
            if data["policy"]["last"]:
                values["last_poop"] = data["last"] or ""
            if values:
                desired["shared_" + item["id"]] = (data["name"] + " · Sync", values)
        known = {x[0] for x in c.execute("SELECT id FROM published")}
    names = {
        "count_7d": "7 Tage",
        "count_30d": "30 Tage",
        "count_today": "Heute",
        "count_total": "Gesamt",
        "last_poop": "Zuletzt",
    }
    if installation["language"] == "en":
        names = {
            "count_7d": "7 days",
            "count_30d": "30 days",
            "count_today": "Today",
            "count_total": "Total",
            "last_poop": "Last entry",
        }
    if paused:
        publish("poop_os/paused/availability", "offline")
    for key in known | desired.keys():
        uid = "poop_os_" + key
        topic = f"homeassistant/device/{uid}/config"
        if key not in desired:
            publish(topic, "")
            for k in names:
                publish(f"poop_os/{key}/{k}", "")
            continue
        name, values = desired[key]
        payload = {
            "dev": {
                "ids": uid,
                "name": name,
                "mf": "POOP / OS",
                "mdl": "Poop Map",
                "sw": APP_VERSION,
            },
            "o": {"name": "poop_os", "sw": APP_VERSION},
            "avty_t": AVAILABILITY_TOPIC
            if installation["legacy"]
            else PROFILE_AVAILABILITY,
            "pl_avail": "online",
            "pl_not_avail": "offline",
            "cmps": {},
        }
        if key in paused:
            payload["avty_t"] = "poop_os/paused/availability"
        for k, v in values.items():
            state = f"poop_os/{key}/{k}"
            part = {
                "p": "sensor",
                "uniq_id": uid + "_" + k,
                "name": names[k],
                "stat_t": state,
            }
            if key == "main":
                part["default_entity_id"] = "sensor.poop_os_main_" + k
            if k == "last_poop":
                part["dev_cla"] = "timestamp"
            payload["cmps"][k] = part
            if key not in paused:
                publish(state, str(v))
        publish(topic, json.dumps(payload))
    with db.connect() as c, c:
        c.execute("DELETE FROM published")
        c.executemany("INSERT INTO published VALUES(?)", [(k,) for k in desired])
