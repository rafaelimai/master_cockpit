from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import ModelConfig, Settings


def test_registry_and_request_id(tmp_path):
    settings = Settings(database_path=tmp_path / "cockpit.db", services=[], models=[ModelConfig(id="qwen-local", provider="llama_cpp")])
    response = TestClient(create_app(settings)).get("/v1/model-registry", headers={"X-Request-ID": "harness-1"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "harness-1"
    assert response.json()["data"][0]["id"] == "qwen-local"
