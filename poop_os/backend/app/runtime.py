from __future__ import annotations

import asyncio
import logging

import uvicorn

from .config import Settings, load_settings
from .db import Database
from .errors import DatabaseCorruptError
from .profiles import origin
from .http import create_guest_app, create_external_app, create_ingress_app
from .mqtt import MqttRuntime
from .repository import Repository
from .service import Service
from .timeutil import ensure_zone, seconds_until_next_local_midnight, utc_now

logger = logging.getLogger("poop_os")


def configure_logging(settings: Settings) -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def build_context(settings: Settings | None = None):
    settings = settings or load_settings()
    configure_logging(settings)
    try:
        database = Database(settings.database_path)
    except DatabaseCorruptError:
        logger.error("Datenbankprüfung fehlgeschlagen")
        raise SystemExit(1) from None
    repository = Repository(database)
    mqtt = MqttRuntime(settings)
    service = Service(settings, repository, mqtt)
    mqtt.profiles = service
    mqtt.set_snapshot(service.mqtt_snapshot)
    ingress = create_ingress_app(settings, service)
    external = create_external_app(settings, service)
    return settings, service, mqtt, ingress, external


async def _midnight(settings: Settings, mqtt: MqttRuntime) -> None:
    zone = ensure_zone(settings.timezone)
    while True:
        delay = seconds_until_next_local_midnight(utc_now(), zone)
        await asyncio.sleep(delay + 1)
        try:
            mqtt.publish_states()
        except Exception:
            logger.warning("Mitternachtsaktualisierung fehlgeschlagen")


async def serve(settings: Settings, mqtt: MqttRuntime, ingress, external) -> None:
    mqtt.start()
    bind = "0.0.0.0" if settings.enforce_ingress_acl else "127.0.0.1"
    ingress_server = uvicorn.Server(
        uvicorn.Config(
            ingress,
            host=bind,
            proxy_headers=False,
            port=settings.ingress_port,
            access_log=False,
            log_level=settings.log_level,
        )
    )
    external_server = uvicorn.Server(
        uvicorn.Config(
            external,
            host=bind,
            proxy_headers=False,
            port=settings.external_port,
            access_log=False,
            log_level=settings.log_level,
        )
    )
    external_server.install_signal_handlers = lambda: None

    servers = [ingress_server, external_server]
    if origin(settings.public_url):
        guest = uvicorn.Server(
            uvicorn.Config(
                create_guest_app(settings, mqtt.profiles),
                host=bind,
                port=8766,
                proxy_headers=False,
                access_log=False,
                log_level=settings.log_level,
            )
        )
        servers.append(guest)

    if ingress.state.sync.mail is not None:
        from relay.server import create_app

        relay = uvicorn.Server(
            uvicorn.Config(
                create_app(ingress.state.sync.mail),
                host=bind,
                port=8787,
                proxy_headers=False,
                access_log=False,
                log_level=settings.log_level,
            )
        )
        relay.install_signal_handlers = lambda: None
        servers.append(relay)

    async def loop():
        while True:
            await asyncio.to_thread(ingress.state.sync.tick)
            await asyncio.sleep(60)

    async def propagate() -> None:
        while not any(s.should_exit for s in servers):
            await asyncio.sleep(0.2)
        for s in servers:
            s.should_exit = True

    sync_task = asyncio.create_task(loop())
    midnight_task = asyncio.create_task(_midnight(settings, mqtt))
    try:
        await asyncio.gather(*(s.serve() for s in servers), propagate())
    finally:
        sync_task.cancel()
        midnight_task.cancel()
        mqtt.stop()


def main() -> None:
    settings, _service, mqtt, ingress, external = build_context()
    asyncio.run(serve(settings, mqtt, ingress, external))
