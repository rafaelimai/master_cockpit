import os
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from master_cockpit.config import Settings, default_settings
from master_cockpit.storage.database import connect, migrate
from master_cockpit.storage.repository import create_job, get_job
from master_cockpit.services.health import check_endpoint
from master_cockpit.telemetry.hardware import hardware_snapshot


bearer = HTTPBearer(auto_error=False)


class JobSubmission(BaseModel):
    job_type: str = Field(min_length=1, max_length=80)
    provider: str = Field(min_length=1, max_length=80)
    parameters: dict = Field(default_factory=dict)
    priority: str = "normal"
    idempotency_key: str = Field(min_length=1, max_length=200)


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

    @app.post("/v1/jobs", status_code=202, dependencies=[Depends(require_token)])
    def submit_job(payload: JobSubmission) -> dict:
        with connect(config.database_path) as connection:
            existing = connection.execute("SELECT id FROM jobs WHERE idempotency_key = ?", (payload.idempotency_key,)).fetchone()
            if existing:
                return {"job_id": existing["id"], "status": "QUEUED", "deduplicated": True}
            job_id = str(uuid4())
            job = create_job(connection, job_id, payload.model_dump())
            return {"job_id": job["id"], "status": job["status"], "created_at": job["created_at"]}

    @app.get("/v1/jobs/{job_id}", dependencies=[Depends(require_token)])
    def read_job(job_id: str) -> dict:
        with connect(config.database_path) as connection:
            job = get_job(connection, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail={"code": "job_not_found", "message": "Job não encontrado"})
        return job

    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)

