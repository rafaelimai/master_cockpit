from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import ModelConfig, Settings


def test_model_activation_is_idempotent(tmp_path):
    settings = Settings(database_path=tmp_path / "cockpit.db", services=[], models=[ModelConfig(id="qwen", revision="r1", provider="llama_cpp")])
    client = TestClient(create_app(settings))
    payload = {"model_id": "qwen", "revision": "r1", "idempotency_key": "activate-1"}
    first = client.post("/v1/model-activations", json=payload)
    second = client.post("/v1/model-activations", json=payload)
    assert first.status_code == 202
    assert second.json()["operation_id"] == first.json()["operation_id"]
    operation = client.get(f"/v1/operations/{first.json()['operation_id']}")
    assert operation.json()["status"] == "queued"
