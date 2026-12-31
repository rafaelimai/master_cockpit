from fastapi.testclient import TestClient
from unittest.mock import patch

from master_cockpit.api.app import create_app
from master_cockpit.config import ModelConfig, Settings


@patch("master_cockpit.providers.base.requests.get")
def test_model_activation_is_idempotent(mock_get, tmp_path):
    mock_get.return_value.status_code = 200
    mock_get.return_value.raise_for_status.return_value = None
    mock_get.return_value.json.return_value = {"data": [{"id": "qwen"}]}
    settings = Settings(database_path=tmp_path / "cockpit.db", services=[], models=[ModelConfig(id="qwen", revision="r1", provider="llama_cpp")])
    client = TestClient(create_app(settings))
    payload = {"model_id": "qwen", "revision": "r1", "idempotency_key": "activate-1"}
    first = client.post("/v1/model-activations", json=payload)
    second = client.post("/v1/model-activations", json=payload)
    assert first.status_code == 202
    assert second.json()["operation_id"] == first.json()["operation_id"]
    operation = client.get(f"/v1/operations/{first.json()['operation_id']}")
    assert operation.json()["status"] == "queued"


@patch("master_cockpit.providers.base.requests.get")
def test_model_activation_rejects_model_not_served(mock_get, tmp_path):
    mock_get.return_value.status_code = 200
    mock_get.return_value.raise_for_status.return_value = None
    mock_get.return_value.json.return_value = {"data": [{"id": "other-model"}]}
    settings = Settings(database_path=tmp_path / "cockpit.db", services=[],
                        models=[ModelConfig(id="qwen", revision="r1", provider="llama_cpp")])
    client = TestClient(create_app(settings))

    response = client.post("/v1/model-activations", json={
        "model_id": "qwen", "revision": "r1", "idempotency_key": "activate-1"
    })

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "MODEL_NOT_SERVING"
