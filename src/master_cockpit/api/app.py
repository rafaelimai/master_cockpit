import os
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from master_cockpit.config import Settings, default_settings
from master_cockpit.storage.database import connect, migrate
from master_cockpit.storage.repository import create_job, create_lease, get_job, heartbeat_lease
from master_cockpit.storage.repository import cancel_job
from master_cockpit.providers import ProviderRegistry
from master_cockpit.services.health import check_endpoint
from master_cockpit.telemetry.hardware import hardware_snapshot


bearer = HTTPBearer(auto_error=False)


class JobSubmission(BaseModel):
    job_type: str = Field(min_length=1, max_length=80)
    provider: str = Field(min_length=1, max_length=80)
    parameters: dict = Field(default_factory=dict)
    priority: str = "normal"
    idempotency_key: str = Field(min_length=1, max_length=200)


class LeaseRequest(BaseModel):
    owner_id: str = Field(min_length=1, max_length=200)
    resource: str = Field(min_length=1, max_length=200)
    ttl_seconds: int = Field(default=60, ge=5, le=3600)


def create_app(settings: Settings | None = None, token: str | None = None) -> FastAPI:
    config = settings or default_settings()
    expected_token = token if token is not None else os.getenv("COCKPIT_API_TOKEN")
    if config.database_path:
        migrate(config.database_path)
    app = FastAPI(title="Master Cockpit API", version="0.1.0")
    providers = ProviderRegistry()

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or f"req_{uuid4().hex}"
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        except HTTPException as error:
            response = JSONResponse(status_code=error.status_code, content={"error": error.detail})
        response.headers["X-Request-ID"] = request_id
        return response

    def require_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> None:
        if expected_token is None:
            return
        if credentials is None or credentials.scheme.lower() != "bearer" or credentials.credentials != expected_token:
            raise HTTPException(status_code=401, detail={"code": "invalid_token", "message": "Token inválido"})

    @app.get("/health")
    def health(request: Request) -> dict:
        return {"status": "ok", "service": "master-cockpit", "api_version": "1", "ready": True, "request_id": request.state.request_id}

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

    @app.get("/v1/model-registry", dependencies=[Depends(require_token)])
    def model_registry(request: Request) -> dict:
        return {"data": [{**model.model_dump(), "activation_state": "inactive", "effective": False} for model in config.models], "request_id": request.state.request_id}

    @app.get("/v1/models", dependencies=[Depends(require_token)])
    def openai_models(request: Request) -> dict:
        return {"object": "list", "data": [{"id": model.id, "object": "model", "owned_by": "master-cockpit", "created": 0} for model in config.models], "request_id": request.state.request_id}

    @app.post("/v1/jobs", status_code=202, dependencies=[Depends(require_token)])
    def submit_job(payload: JobSubmission) -> dict:
        with connect(config.database_path) as connection:
            existing = connection.execute("SELECT id FROM jobs WHERE idempotency_key = ?", (payload.idempotency_key,)).fetchone()
            if existing:
                return {"job_id": existing["id"], "status": "QUEUED", "deduplicated": True}
            job_id = str(uuid4())
            job = create_job(connection, job_id, payload.model_dump())
            return {"job_id": job["id"], "status": job["status"], "created_at": job["created_at"]}

    @app.get("/v1/inference/providers", dependencies=[Depends(require_token)])
    def provider_capabilities() -> list[dict]:
        return providers.capabilities()

    @app.post("/v1/inference/jobs", status_code=202, dependencies=[Depends(require_token)])
    def submit_inference(payload: JobSubmission) -> dict:
        provider = providers.get(payload.provider)
        if provider is None:
            raise HTTPException(status_code=404, detail={"code": "provider_not_found", "message": "Provider não encontrado"})
        return submit_job(payload)

    @app.get("/v1/jobs/{job_id}", dependencies=[Depends(require_token)])
    def read_job(job_id: str) -> dict:
        with connect(config.database_path) as connection:
            job = get_job(connection, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail={"code": "job_not_found", "message": "Job não encontrado"})
        return job

    @app.get("/v1/inference/jobs/{job_id}", dependencies=[Depends(require_token)])
    def read_inference(job_id: str) -> dict:
        return read_job(job_id)

    @app.post("/v1/inference/jobs/{job_id}/cancel", dependencies=[Depends(require_token)])
    def cancel_inference(job_id: str) -> dict:
        with connect(config.database_path) as connection:
            job = cancel_job(connection, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail={"code": "job_not_found", "message": "Job não encontrado"})
        return {"job_id": job_id, "status": job["status"]}

    @app.post("/v1/leases", status_code=201, dependencies=[Depends(require_token)])
    def acquire_lease(payload: LeaseRequest) -> dict:
        with connect(config.database_path) as connection:
            try:
                return create_lease(connection, payload.owner_id, payload.resource, payload.ttl_seconds)
            except ValueError:
                raise HTTPException(status_code=409, detail={"code": "lease_conflict", "message": "Recurso já possui lease"})

    @app.post("/v1/leases/{lease_id}/heartbeat", dependencies=[Depends(require_token)])
    def renew_lease(lease_id: str, payload: LeaseRequest) -> dict:
        with connect(config.database_path) as connection:
            lease = heartbeat_lease(connection, lease_id, payload.ttl_seconds)
        if lease is None:
            raise HTTPException(status_code=404, detail={"code": "lease_not_found", "message": "Lease não encontrada"})
        return lease

    @app.delete("/v1/leases/{lease_id}", status_code=204, dependencies=[Depends(require_token)])
    def release_lease(lease_id: str) -> None:
        with connect(config.database_path) as connection:
            connection.execute("DELETE FROM leases WHERE id = ?", (lease_id,))
            connection.commit()

    return app


app = create_app()


def run() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765)

