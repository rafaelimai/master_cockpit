from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import Settings


def test_job_submission_is_idempotent(tmp_path):
    settings = Settings(database_path=tmp_path / "cockpit.db", services=[])
    client = TestClient(create_app(settings))
    payload = {"job_type": "image_generation", "provider": "comfyui", "idempotency_key": "shot-1"}
    first = client.post("/v1/jobs", json=payload)
    second = client.post("/v1/jobs", json=payload)
    assert first.status_code == 202
    assert second.json()["job_id"] == first.json()["job_id"]
    assert second.json()["deduplicated"] is True
