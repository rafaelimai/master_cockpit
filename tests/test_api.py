from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import ServiceConfig, Settings


def test_health_is_ready():
    client = TestClient(create_app(Settings(services=[])))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "master-cockpit"
    assert response.json()["api_version"] == "1"
    assert response.json()["ready"] is True
    assert response.json()["request_id"]


def test_services_expose_unavailable_endpoint_without_failing_api():
    settings = Settings(services=[ServiceConfig(id="test", display_name="Test", endpoint="http://127.0.0.1:1")])
    response = TestClient(create_app(settings)).get("/v1/services")
    assert response.status_code == 200
    assert response.json()[0]["readiness"]["status"] == "unavailable"


def test_token_is_required_when_configured():
    client = TestClient(create_app(Settings(services=[]), token="secret"))
    assert client.get("/v1/hardware").status_code == 401
    response = client.get("/v1/hardware", headers={"Authorization": "Bearer secret"})
    assert response.status_code == 200
    assert response.json()["request_id"]


def test_errors_have_structured_envelope_and_request_id():
    client = TestClient(create_app(Settings(services=[]), token="secret"))
    response = client.get("/v1/hardware", headers={"X-Request-ID": "test-request"})
    assert response.status_code == 401
    assert response.headers["X-Request-ID"] == "test-request"
    assert response.json()["error"] == {
        "code": "invalid_token",
        "message": "Token inválido",
        "retryable": False,
        "request_id": "test-request",
    }


def test_validation_errors_are_structured():
    client = TestClient(create_app(Settings(services=[])))
    response = client.post("/v1/jobs", json={"provider": "x"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert response.json()["error"]["request_id"]

