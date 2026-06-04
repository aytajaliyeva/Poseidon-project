from fastapi.testclient import TestClient

from poseidon.main import app


def test_home():
    client = TestClient(app)

    response = client.get("/")

    assert response.status_code == 200