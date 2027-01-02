from __future__ import annotations

import hmac
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from relay.server import RequestBudget

from .config import Settings
from .constants import MAX_BODY_BYTES, SUPERVISOR_IP
from .errors import AppError
from .profiles import manager, require, routes
from .quick_log import DOWNLOAD, DOWNLOAD_EN, LOG_PATH, MAX_QUEUE
from .schemas import LocatedEvent, PatchEvent
from .service import Service

logger = logging.getLogger("poop_os")


def error_body(code: str, message: str, details: list | None = None) -> dict:
    error = {"code": code, "message": message}
    if details:
        error["details"] = details
    return {"error": error}


class IngressGuard(BaseHTTPMiddleware):
    def __init__(self, app, enabled: bool) -> None:
        super().__init__(app)
        self.enabled = enabled

    async def dispatch(self, request: Request, call_next):
        if not self.enabled or request.url.path == "/api/v1/health":
            return await call_next(request)
        host = request.client.host if request.client else ""
        if host != SUPERVISOR_IP:
            return JSONResponse(
                status_code=403,
                content=error_body("forbidden", "Nur Ingress ist erlaubt."),
            )
        return await call_next(request)


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PATCH", "PUT"}:
            return await self.app(scope, receive, send)
        limit = MAX_QUEUE if scope["path"] == LOG_PATH else MAX_BODY_BYTES
        body = bytearray()
        while True:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            body.extend(msg.get("body", b""))
            if len(body) > limit:
                return await JSONResponse(
                    status_code=413,
                    content=error_body("payload_too_large", "Anfrage ist zu groß."),
                )(scope, receive, send)
            if not msg.get("more_body"):
                break
        first = True

        async def replay():
            nonlocal first
            if first:
                first = False
                return {"type": "http.request", "body": bytes(body)}
            return await receive()

        await self.app(scope, replay, send)


def _install_errors(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status, content=error_body(exc.code, exc.message)
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_request: Request, exc: RequestValidationError):
        names: list[str] = []
        for item in exc.errors():
            parts = [str(part) for part in item.get("loc", ()) if part != "body"]
            if parts:
                names.append(parts[-1])
        return JSONResponse(
            status_code=400,
            content=error_body(
                "validation_error", "Die Anfrage ist ungültig.", sorted(set(names))
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_request: Request, exc: Exception):
        logger.error("Unerwarteter Fehler: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=error_body(
                "internal_error", "Die Anfrage konnte nicht verarbeitet werden."
            ),
        )


def _require_token(settings: Settings, request: Request) -> None:
    header = request.headers.get("authorization", "")
    scheme, _, token = header.partition(" ")
    presented = token.strip()
    expected = settings.api_token
    if scheme.lower() != "bearer" or not expected or not presented:
        raise AppError("unauthorized", "API-Schlüssel ungültig.", 401)
    if not hmac.compare_digest(presented, expected):
        raise AppError("unauthorized", "API-Schlüssel ungültig.", 401)


def _create_response(status: str, event) -> JSONResponse:
    code = {"created": 201, "duplicate": 200, "conflict": 409}[status]
    if code == 409:
        return JSONResponse(status_code=409, content={"status": status})
    return JSONResponse(
        status_code=code, content={"status": status, "event": event.as_dict()}
    )


def _health_response(service: Service) -> JSONResponse:
    payload = service.health()
    if payload is None:
        return JSONResponse(
            status_code=503,
            content=error_body("unavailable", "Die Datenbank ist nicht erreichbar."),
        )
    return JSONResponse(status_code=200, content=payload)


def create_external_app(settings: Settings, service: Service) -> FastAPI:
    app = FastAPI(
        title="POOP / OS Shortcut", docs_url=None, redoc_url=None, openapi_url=None
    )
    _install_errors(app)
    app.add_middleware(BodyLimit)
    app.add_middleware(RequestBudget, limit=600)

    @app.get("/api/v1/health")
    def health():
        return _health_response(service)

    @app.post("/api/v1/poops")
    def create_poop(payload: LocatedEvent, request: Request):
        _require_token(settings, request)
        status, event = service.create(payload, {"ios_shortcut"})
        logger.info("extern %s %s", status, event.id)
        return _create_response(status, event)

    @app.api_route(
        "/{path:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
    )
    def hidden(path: str):
        return JSONResponse(
            status_code=404, content=error_body("not_found", "Nicht gefunden.")
        )

    return app


def create_ingress_app(settings: Settings, service: Service) -> FastAPI:
    app = FastAPI(title="POOP / OS", docs_url=None, redoc_url=None, openapi_url=None)
    _install_errors(app)
    app.add_middleware(IngressGuard, enabled=settings.enforce_ingress_acl)

    @app.get("/api/v1/health")
    def health():
        return _health_response(service)

    @app.get("/api/v1/setup")
    def setup(request: Request):
        require(manager(request, settings))
        return service.setup()

    @app.get("/api/v1/stats")
    def stats():
        return service.stats()

    @app.get("/api/v1/poops")
    def list_poops(
        start: str | None = None, end: str | None = None, limit: int = 10000
    ):
        events = service.list_events(start, end, limit)
        return {"events": [event.as_dict() for event in events]}

    @app.get("/api/v1/poops/{event_id}")
    def get_poop(event_id: str):
        return service.get(event_id).as_dict()

    @app.post("/api/v1/poops")
    def create_poop(payload: LocatedEvent):
        status, event = service.create(payload, {"ios_shortcut", "manual"})
        logger.info("ingress %s %s", status, event.id)
        return _create_response(status, event)

    @app.patch("/api/v1/poops/{event_id}")
    def patch_poop(event_id: str, payload: PatchEvent):
        return service.patch(event_id, payload, set(payload.model_fields_set)).as_dict()

    @app.delete("/api/v1/poops/{event_id}", status_code=204)
    def delete_poop(event_id: str):
        service.delete(event_id)
        return Response(status_code=204)

    @app.get("/api/v1/export.json")
    def export_json():
        return service.export_json()

    @app.get("/api/v1/export.csv")
    def export_csv():
        from fastapi.responses import Response

        return Response(
            content=service.export_csv(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename=poop-map.csv"},
        )

    routes(app, service)
    from .sync import Sync

    app.state.sync = Sync(service)
    app.state.sync.routes(app)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        path = request.url.path
        if (
            path.startswith("/api/")
            and path not in {"/api/v1/health", "/api/v2/profiles"}
            and not manager(request, settings)
        ):
            return JSONResponse(error_body("denied", "Keine Berechtigung."), 403)
        if (
            request.method not in {"GET", "HEAD"}
            and request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({}, 403)
        result = await call_next(request)
        result.headers["Cache-Control"] = "no-store"
        return result

    _mount_frontend(app, settings.static_dir)
    return app


def _mount_frontend(app: FastAPI, static_dir) -> None:
    def shortcut(filename):
        require(static_dir and (static_dir / filename).is_file(), 404)
        return FileResponse(
            static_dir / filename,
            media_type="application/octet-stream",
            filename=filename,
        )

    @app.get("/quick-log.shortcut")
    def download():
        return shortcut(DOWNLOAD)

    @app.get("/quick-log-en.shortcut")
    def download_en():
        return shortcut(DOWNLOAD_EN)

    if static_dir is None or not (static_dir / "index.html").is_file():
        return
    assets = static_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

    @app.get("/third-party.txt")
    def notices():
        return FileResponse(static_dir / "third-party.txt", media_type="text/plain")

    index = static_dir / "index.html"

    @app.get("/api-docs")
    @app.get("/")
    def frontend():
        return FileResponse(index)


def create_guest_app(settings: Settings, service: Service):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    _install_errors(app)
    routes(app, service, guest=True)
    app.add_middleware(BodyLimit)
    app.add_middleware(RequestBudget, limit=600)

    @app.middleware("http")
    async def privacy(request: Request, call_next):
        result = await call_next(request)
        result.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; worker-src blob:; img-src 'self' data: blob: https://*.openfreemap.org; connect-src 'self' https://*.openfreemap.org; frame-ancestors 'none'",
            }
        )
        return result

    _mount_frontend(app, settings.static_dir)
    return app
