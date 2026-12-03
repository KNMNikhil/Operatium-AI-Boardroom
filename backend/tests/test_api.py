from app.db import supabase_client


def test_root(client):
    assert "Operatium" in client.get("/").json()["message"]


def test_health_reports_redis_state(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["redis_connected"] is False


def test_create_startup_validates_payload(client):
    res = client.post("/api/startups", json={"name": "A", "description": "short", "industry": "SaaS"})
    assert res.status_code == 422


def test_three_long_industries_are_accepted(client):
    res = client.post("/api/startups", json={
        "name": "Acme",
        "description": "A sufficiently long description",
        "industry": "Enterprise Software, Media & Entertainment, Developer Tools",
    })
    assert res.status_code == 200


def test_unknown_ids_return_404(client):
    missing = "0" * 36
    assert client.get(f"/api/startups/{missing}").status_code == 404
    assert client.get(f"/api/meetings/{missing}").status_code == 404
    assert client.post(f"/api/meetings/{missing}/report").status_code == 404
    assert client.delete(f"/api/startups/{missing}").status_code == 404


def test_missing_configuration_is_explained(client, monkeypatch):
    monkeypatch.setattr(supabase_client, "_client", None)
    monkeypatch.setattr(supabase_client, "SUPABASE_URL", "")
    res = client.get("/api/startups", headers={"Origin": "http://localhost:5173"})
    assert res.status_code == 503
    assert "Supabase is not configured" in res.json()["detail"]
    assert res.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_classification(client):
    res = client.post("/api/startups/classify", json={"description": "Budgeting for teenagers"})
    assert res.json() == {"primary": "FinTech", "secondary": "EdTech", "tertiary": ""}


def test_classification_failure_is_not_reported_as_other(client, llm, monkeypatch):
    monkeypatch.setattr(llm, "reply", lambda messages: "no idea")
    assert client.post("/api/startups/classify", json={"description": "Budgeting app"}).status_code == 503
