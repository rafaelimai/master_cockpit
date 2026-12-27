from fastapi import FastAPI

from master_cockpit.config import Settings, default_settings
from master_cockpit.services.health import check_endpoint
from master_cockpit.telemetry.hardware import hardware_snapshot


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or default_settings()
    app = FastAPI(title="Master Cockpit API", version="0.1.0")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "ready": True}

    @app.get("/v1/hardware")
    def hardware() -> dict:
        return hardware_snapshot()

    @app.get("/v1/services")
    def services() -> list[dict]:
        return [
            {
                "id": service.id,
                "display_name": service.display_name,
                "ownership": "managed" if service.managed else "observed",
                "endpoint": service.endpoint,
                "readiness": check_endpoint(service.endpoint),
            }
            for service in config.services
        ]

    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)

