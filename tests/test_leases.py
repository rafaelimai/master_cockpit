from fastapi.testclient import TestClient

from master_cockpit.api.app import create_app
from master_cockpit.config import Settings


def test_lease_conflict_and_heartbeat(tmp_path):
    client = TestClient(create_app(Settings(database_path=tmp_path / "cockpit.db", services=[])))
    payload = {"owner_id": "test", "resource": "gpu:0", "ttl_seconds": 30}
    response = client.post("/v1/leases", json=payload)
    assert response.status_code == 201
    lease_id = response.json()["id"]
    assert client.post("/v1/leases", json=payload).status_code == 409
    assert client.post(f"/v1/leases/{lease_id}/heartbeat", json=payload).status_code == 200
    assert client.delete(f"/v1/leases/{lease_id}").status_code == 204
