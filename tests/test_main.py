from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_crud_flow():
    r = client.post("/tasks", json={"title": "write report"})
    assert r.status_code == 201
    tid = r.json()["id"]
    assert client.get(f"/tasks/{tid}").json()["title"] == "write report"
    assert client.put(f"/tasks/{tid}", json={"title": "write report", "done": True}).json()["done"] is True
    assert any(t["id"] == tid for t in client.get("/tasks").json())
    assert client.delete(f"/tasks/{tid}").status_code == 204
    assert client.get(f"/tasks/{tid}").status_code == 404


def test_validation_error():
    assert client.post("/tasks", json={"title": ""}).status_code == 422


def test_metrics_exposed():
    client.get("/health")
    body = client.get("/metrics").text
    assert "http_requests_total" in body and "http_request_duration_seconds" in body


def test_ready():
    assert client.get("/ready").json() == {"status": "ready"}