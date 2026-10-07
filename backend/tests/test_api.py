from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    res = client.get("/")
    assert res.status_code == 200
    assert "Operatium" in res.json()["message"]


def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "Operatium API"


def test_metrics_shape():
    res = client.get("/api/metrics")
    assert res.status_code == 200
    assert "uptime_seconds" in res.json()


def test_create_startup_validates_payload():
    res = client.post("/api/startups", json={"name": "A", "description": "short", "industry": "SaaS"})
    assert res.status_code == 422
