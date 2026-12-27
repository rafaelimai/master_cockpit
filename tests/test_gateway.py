from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import Settings


def test_gateway_rejects_unknown_provider(tmp_path):
    client = TestClient(create_app(Settings(database_path=tmp_path / "cockpit.db", services=[])))
    payload = {"job_type": "chat_completion", "provider": "unknown", "idempotency_key": "x"}
    assert client.post("/v1/inference/jobs", json=payload).status_code == 404


def test_gateway_submission_and_cancel(tmp_path):
    client = TestClient(create_app(Settings(database_path=tmp_path / "cockpit.db", services=[])))
    payload = {"job_type": "chat_completion", "provider": "llama_cpp", "idempotency_key": "x"}
    response = client.post("/v1/inference/jobs", json=payload)
    assert response.status_code == 202
    job_id = response.json()["job_id"]
    assert client.post(f"/v1/inference/jobs/{job_id}/cancel").json()["status"] == "CANCEL_REQUESTED"
