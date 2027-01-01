import json
import time

from app.constants import AVAILABILITY_TOPIC, BIRTH_TOPIC, DISCOVERY_TOPIC, STATE_LAST, STATE_TODAY, STATE_TOTAL
from app.mqtt import MqttRuntime, discovery_payload, parse_mqtt_service
from tests.conftest import make_settings


class FakeClient:
    def __init__(self) -> None:
        self.published = []
        self.subscribed = []
        self.will = None
        self.delays = None
        self.username = None
        self.on_connect = None
        self.on_message = None
        self.on_disconnect = None

    def will_set(self, topic, payload, qos=0, retain=True):
        self.will = (topic, payload, retain)

    def username_pw_set(self, username, password):
        self.username = username

    def reconnect_delay_set(self, min_delay, max_delay):
        self.delays = (min_delay, max_delay)

    def publish(self, topic, payload, qos=0, retain=True):
        self.published.append((topic, payload, retain))

    def subscribe(self, topic):
        self.subscribed.append(topic)


def test_discovery_payload_has_three_sensors_and_no_hours():
    payload = discovery_payload()
    assert payload["dev"]["ids"] == "hanni_poop_map"
    assert payload["o"]["name"] == "hanni_poop_map"
    components = payload["cmps"]
    assert set(components) == {"last_poop", "count_today", "count_total"}
    assert components["last_poop"]["dev_cla"] == "timestamp"
    assert components["last_poop"]["default_entity_id"] == "sensor.hanni_last_poop"
    assert components["count_today"]["default_entity_id"] == "sensor.hanni_poop_count_today"
    assert components["count_total"]["default_entity_id"] == "sensor.hanni_poop_count_total"
    assert "hours" not in json.dumps(payload)


def test_parse_mqtt_service():
    parsed = parse_mqtt_service(
        {
            "result": "ok",
            "data": {
                "host": "core-mosquitto",
                "port": 1883,
                "username": "addons",
                "password": "secret",
                "ssl": False,
            },
        }
    )
    assert parsed is not None
    assert parsed.host == "core-mosquitto"
    assert parsed.username == "addons"
    assert parse_mqtt_service({"result": "error"}) is None


def test_runtime_publishes_retained_state_and_recovers(tmp_path):
    settings = make_settings(tmp_path, mqtt_host="mosquitto", mqtt_port=1883, mqtt_username="addons")
    runtime = MqttRuntime(settings, random_delay=lambda: 0)
    runtime.set_snapshot(lambda: {"last_poop": "2026-11-17T08:30:00+00:00", "count_today": 2, "count_total": 9})
    client = FakeClient()
    runtime.start(client)
    assert runtime.state() == "disconnected"
    assert client.will == (AVAILABILITY_TOPIC, "offline", True)
    assert client.delays == (1, 60)
    assert client.username == "addons"

    runtime.handle_connect(0)
    assert runtime.state() == "connected"
    assert BIRTH_TOPIC in client.subscribed
    topics = [item[0] for item in client.published]
    assert DISCOVERY_TOPIC in topics
    assert AVAILABILITY_TOPIC in topics
    assert STATE_LAST in topics
    assert STATE_TODAY in topics
    assert STATE_TOTAL in topics
    assert all(item[2] for item in client.published)
    last = next(item[1] for item in client.published if item[0] == STATE_LAST)
    assert last == "2026-11-17T08:30:00+00:00"

    runtime.handle_disconnect()
    assert runtime.state() == "disconnected"
    before = len(client.published)
    runtime.publish_states()
    assert len(client.published) == before

    runtime.handle_connect(0)
    assert len(client.published) > before
    runtime.handle_message(BIRTH_TOPIC, b"online")
    time.sleep(0.05)
    assert len(client.published) > before + 1


def test_mqtt_stays_disabled_without_broker(tmp_path):
    runtime = MqttRuntime(make_settings(tmp_path))
    runtime.start()
    assert runtime.state() == "disabled"
    runtime.publish_states()
