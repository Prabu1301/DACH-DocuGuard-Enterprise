from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_rbac_denies_unauthorized_department():
    res = client.post(
        "/query",
        headers={"X-Department": "finance", "X-User-Role": "employee"},
        json={"query": "What is the vacation policy?", "mode": "live"},
    )
    assert res.status_code == 403


def test_hr_grounded_query():
    res = client.post(
        "/query",
        headers={"X-Department": "hr", "X-User-Role": "employee"},
        json={"query": "How many vacation days do DACH employees get?", "mode": "live"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "AUTO_APPROVED_GROUNDED"
    assert data["top_similarity_score"] >= 0.42
    assert len(data["citations"]) >= 1


def test_shadow_mode_hides_answer():
    res = client.post(
        "/query",
        headers={"X-Department": "legal", "X-User-Role": "employee"},
        json={"query": "What is the confidence threshold?", "mode": "shadow"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "shadow"
    assert data["citations"] == []
    assert data["n8n_agent_routing"]["requires_human_signoff"] is True


def test_admin_ingest_endpoint():
    res = client.post("/ingest", headers={"X-User-Role": "admin"})
    assert res.status_code == 200
    counts = res.json()["chunks_per_department"]
    assert counts["hr"] > 0 and counts["legal"] > 0 and counts["it"] > 0