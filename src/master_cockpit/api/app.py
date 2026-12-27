import os
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from master_cockpit.config import Settings, default_settings
from master_cockpit.storage.database import migrate
from master_cockpit.services.health import check_endpoint
from master_cockpit.telemetry.hardware import hardware_snapshot


bearer = HTTPBearer(auto_error=False)


def create_app(settings: Settings | None = None, token: str | None = None) -> FastAPI:
    config = settings or default_settings()
    expected_token = token if token is not None else os.getenv("COCKPIT_API_TOKEN")
    if config.database_path:
        migrate(config.database_path)
    app = FastAPI(title="Master Cockpit API", version="0.1.0")

    def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> None:
        if expected_token is None:
            return
        if credentials is None or credentials.scheme.lower() != "bearer" or credentials.credentials != expected_token:
            raise HTTPException(status_code=401, detail={"code": "invalid_token", "message": "Token inválido"})

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "ready": True}

    @app.get("/v1/hardware", dependencies=[Depends(require_token)])
    def hardware() -> dict:
        return hardware_snapshot()

    @app.get("/v1/services", dependencies=[Depends(require_token)])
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

