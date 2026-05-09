from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader

from server.app.api.device_routes import router as device_router
from server.app.api.event_routes import router as event_router
from server.app.api.firmware_routes import router as firmware_router
from server.app.api.simulator_routes import router as simulator_router
from server.app.core.config import Settings
from server.app.core.logging import configure_logging
from server.app.services.device_service import DeviceService
from server.app.services.event_service import EventService
from server.app.services.firmware_service import FirmwareService
from server.app.services.simulator_service import SimulatorService

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    app = FastAPI(title="OTA A/B Simulator", version="0.1.0")
    settings = settings or Settings.from_env()
    settings.ensure_dirs()

    app.state.settings = settings
    app.state.firmware_service = FirmwareService(settings.firmware_repo, settings.data_dir)
    app.state.event_service = EventService(settings.data_dir)
    app.state.device_service = DeviceService(settings.data_dir)
    app.state.simulator_service = SimulatorService(
        firmware_service=app.state.firmware_service,
        server_url=settings.public_base_url,
    )

    app.include_router(firmware_router)
    app.include_router(event_router)
    app.include_router(device_router)
    app.include_router(simulator_router)

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse(url="/console")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/dashboard", response_class=HTMLResponse)
    def dashboard(request: Request) -> HTMLResponse:
        latest = request.app.state.firmware_service.latest_manifest()
        firmware = request.app.state.firmware_service.summaries()
        events = request.app.state.event_service.recent(limit=25)
        devices = request.app.state.device_service.list_devices()
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {
                "request": request,
                "latest": latest,
                "firmware": firmware,
                "events": events,
                "devices": devices,
            },
        )

    @app.get("/console", response_class=HTMLResponse)
    def console(request: Request) -> HTMLResponse:
        status = app.state.simulator_service.get_full_status()
        return templates.TemplateResponse(
            request,
            "console.html",
            {
                "request": request,
                "status": status,
            },
        )

    return app


app = create_app()
